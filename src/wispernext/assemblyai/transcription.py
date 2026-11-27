"""EU-only asynchronous recognition with bounded polling and remote cleanup."""

import logging
import re
import time
from collections.abc import Callable
from typing import Any

import httpx

from wispernext.application.transcription import ProviderFailureCode, TranscriptionProviderError
from wispernext.infrastructure.secrets import SecretValue

_LOG = logging.getLogger(__name__)


class AssemblyAITranscriptionTransport:
    """Submit once; never retry billable POSTs or silently switch providers."""

    def __init__(
        self,
        client: httpx.Client,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        max_wait: float = 120,
    ) -> None:
        self._client = client
        self._clock = clock
        self._sleep = sleep
        self._max_wait = max_wait

    def close(self) -> None:
        self._client.close()

    def _payload(self, response: httpx.Response) -> dict[str, Any]:
        if response.is_error:
            code = {
                401: ProviderFailureCode.AUTHENTICATION,
                403: ProviderFailureCode.PERMISSION_DENIED,
                429: ProviderFailureCode.RATE_LIMITED,
            }.get(
                response.status_code,
                ProviderFailureCode.UNAVAILABLE
                if response.status_code >= 500
                else ProviderFailureCode.INVALID_REQUEST,
            )
            raise TranscriptionProviderError(code)
        if not response.is_success:
            raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
        payload = response.json()
        if not isinstance(payload, dict):
            raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
        return payload

    def transcribe(
        self, wav_bytes: bytes, *, model: str, language: str | None, prompt: str | None
    ) -> str:
        job_id: str | None = None
        try:
            upload = self._payload(
                self._client.post(
                    "/v2/upload",
                    content=wav_bytes,
                    headers={"content-type": "application/octet-stream"},
                )
            ).get("upload_url")
            if not isinstance(upload, str) or not upload.startswith("https://"):
                raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
            # Do not send Whisper hints or enable paid translation/analysis add-ons.
            options: dict[str, Any] = {
                "audio_url": upload,
                "speech_models": ["universal-2"],
                "punctuate": True,
                "format_text": True,
            }
            if language is None:
                options["language_detection"] = True
            else:
                options["language_code"] = language
            created = self._payload(self._client.post("/v2/transcript", json=options))
            identifier = created.get("id")
            if not isinstance(identifier, str) or not re.fullmatch(
                r"[A-Za-z0-9-]{1,128}", identifier
            ):
                raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
            job_id = identifier
            deadline = self._clock() + self._max_wait
            transient_failures = 0
            while self._clock() < deadline:
                response = self._client.get(
                    f"/v2/transcript/{job_id}", timeout=min(15, deadline - self._clock())
                )
                if response.status_code in (429, 502, 503, 504) and transient_failures < 2:
                    transient_failures += 1
                    self._sleep(min(3, max(0, deadline - self._clock())))
                    continue
                result = self._payload(response)
                status = result.get("status")
                if status == "completed":
                    text = result.get("text")
                    if not isinstance(text, str):
                        raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
                    return text.strip()
                if status == "error":
                    raise TranscriptionProviderError(ProviderFailureCode.UNAVAILABLE)
                if status not in ("queued", "processing"):
                    raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
                self._sleep(min(1, max(0, deadline - self._clock())))
            raise TranscriptionProviderError(ProviderFailureCode.TIMEOUT)
        except httpx.TimeoutException:
            raise TranscriptionProviderError(ProviderFailureCode.TIMEOUT) from None
        except httpx.RequestError:
            raise TranscriptionProviderError(ProviderFailureCode.UNAVAILABLE) from None
        except ValueError:
            raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT) from None
        finally:
            if job_id is not None:
                try:
                    response = self._client.delete(f"/v2/transcript/{job_id}", timeout=10)
                    if not response.is_success:
                        _LOG.warning("AssemblyAI remote cleanup was not confirmed.")
                except httpx.RequestError:
                    # Cleanup must not discard successfully recognized speech.
                    _LOG.warning("AssemblyAI remote cleanup request failed.")


class AssemblyAITranscriptionTransportFactory:
    """Resolve the secret lazily and restrict requests to the EU endpoint."""

    def create(self, api_key: SecretValue) -> AssemblyAITranscriptionTransport:
        return AssemblyAITranscriptionTransport(
            httpx.Client(
                base_url="https://api.eu.assemblyai.com",
                headers={"authorization": api_key.reveal()},
                timeout=httpx.Timeout(45, connect=5, write=20),
                follow_redirects=False,
                transport=httpx.HTTPTransport(retries=0),
            )
        )
