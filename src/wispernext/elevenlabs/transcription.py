"""Bounded Scribe audio adapter; Groq text processing remains a separate stage."""

import httpx

from wispernext.application.transcription import ProviderFailureCode, TranscriptionProviderError
from wispernext.infrastructure.secrets import SecretValue


class ElevenLabsTranscriptionTransport:
    """Make one bounded transcription request without automatic billable retries."""

    def __init__(self, client: httpx.Client, *, clean_speech: bool = False) -> None:
        self._client = client
        self._clean_speech = clean_speech

    def close(self) -> None:
        self._client.close()

    def transcribe(
        self, wav_bytes: bytes, *, model: str, language: str | None, prompt: str | None
    ) -> str:
        # Whisper prompts are not Scribe prompts. No keyterms or editing add-ons are enabled.
        data = {
            "model_id": model,
            "diarize": "false",
            "tag_audio_events": "false",
            "timestamps_granularity": "none",
            "no_verbatim": "true" if self._clean_speech else "false",
        }
        if language is not None:
            data["language_code"] = language
        try:
            response = self._client.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                data=data,
                files={"file": ("dictation.wav", wav_bytes, "audio/wav")},
            )
            if response.is_error:
                missing_permission = False
                if response.status_code == 401:
                    try:
                        error = response.json()
                    except ValueError:
                        error = None
                    detail = error.get("detail") if isinstance(error, dict) else None
                    missing_permission = (
                        isinstance(detail, dict) and detail.get("status") == "missing_permissions"
                    )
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
                if missing_permission:
                    code = ProviderFailureCode.PERMISSION_DENIED
                raise TranscriptionProviderError(code)
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("text"), str):
                raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT)
            return str(payload["text"]).strip()
        except httpx.TimeoutException:
            raise TranscriptionProviderError(ProviderFailureCode.TIMEOUT) from None
        except httpx.RequestError:
            raise TranscriptionProviderError(ProviderFailureCode.UNAVAILABLE) from None
        except ValueError:
            raise TranscriptionProviderError(ProviderFailureCode.INVALID_OUTPUT) from None


class ElevenLabsTranscriptionTransportFactory:
    """Create a short-lived HTTP client only when selected valid audio is ready."""

    def create(self, api_key: SecretValue) -> ElevenLabsTranscriptionTransport:
        return ElevenLabsTranscriptionTransport(
            httpx.Client(
                headers={"xi-api-key": api_key.reveal()},
                timeout=httpx.Timeout(60, connect=5, write=20),
                follow_redirects=False,
                transport=httpx.HTTPTransport(retries=0),
            ),
            clean_speech=True,
        )
