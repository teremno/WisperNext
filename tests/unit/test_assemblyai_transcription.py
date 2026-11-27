import json
from unittest.mock import Mock

import httpx
import pytest

from wispernext.application.transcription import ProviderFailureCode, TranscriptionProviderError
from wispernext.assemblyai.transcription import AssemblyAITranscriptionTransport
from wispernext.infrastructure.assemblyai_credentials import get_assemblyai_key
from wispernext.infrastructure.secrets import SecretValue


def test_desktop_factory_uses_the_separate_key_and_eu_endpoint(monkeypatch):
    from wispernext.assemblyai.transcription import AssemblyAITranscriptionTransportFactory

    def handler(request):
        assert request.url.host == "api.eu.assemblyai.com"
        assert request.headers["authorization"] == "fake-key"
        if request.url.path == "/v2/upload":
            return httpx.Response(200, json={"upload_url": "https://cdn.example/audio"})
        if request.method == "POST":
            return httpx.Response(200, json={"id": "test-job"})
        return httpx.Response(200, json={"status": "completed", "text": "test"})

    def mock_transport(*, retries):
        assert retries == 0
        return httpx.MockTransport(handler)

    monkeypatch.setattr(httpx, "HTTPTransport", mock_transport)
    transport = AssemblyAITranscriptionTransportFactory().create(SecretValue("fake-key"))
    try:
        assert (
            transport.transcribe(b"wav", model="universal-2", language="uk", prompt=None) == "test"
        )
    finally:
        transport.close()


@pytest.mark.parametrize("failure", list(ProviderFailureCode))
def test_assemblyai_user_error_identifies_the_selected_provider(failure):
    from wispernext.application.controller import _transcription_error
    from wispernext.application.transcription import TranscriptionFailureCode
    from wispernext.infrastructure.config import TranscriptionProvider

    error = _transcription_error(
        TranscriptionFailureCode(failure.value), TranscriptionProvider.ASSEMBLYAI
    )
    assert "AssemblyAI" in error.user_message
    assert "Groq" not in error.user_message


@pytest.mark.parametrize("language", ["uk", None])
def test_eu_upload_poll_and_cleanup_without_translation_or_whisper_hints(language):
    requests = []
    polls = 0

    def handler(request):
        nonlocal polls
        requests.append(request)
        assert request.url.host == "api.eu.assemblyai.com"
        if request.url.path == "/v2/upload":
            assert request.content == b"wav"
            return httpx.Response(200, json={"upload_url": "https://cdn.example/audio"})
        if request.method == "POST":
            options = json.loads(request.content)
            assert options["speech_models"] == ["universal-2"]
            assert options.get("language_code") == language
            assert options.get("language_detection") == (True if language is None else None)
            assert "speech_understanding" not in options and "prompt" not in options
            return httpx.Response(200, json={"id": "test-job"})
        if request.method == "DELETE":
            return httpx.Response(200, json={})
        polls += 1
        return httpx.Response(
            200,
            json=(
                {"status": "processing"}
                if polls == 1
                else {"status": "completed", "text": " Test speech. "}
            ),
        )

    with httpx.Client(
        base_url="https://api.eu.assemblyai.com", transport=httpx.MockTransport(handler)
    ) as client:
        result = AssemblyAITranscriptionTransport(client, sleep=lambda _: None).transcribe(
            b"wav", model="ignored", language=language, prompt="private hint"
        )
    assert result == "Test speech."
    assert [r.method for r in requests] == ["POST", "POST", "GET", "GET", "DELETE"]


@pytest.mark.parametrize(
    "status,code",
    [
        (401, ProviderFailureCode.AUTHENTICATION),
        (403, ProviderFailureCode.PERMISSION_DENIED),
        (429, ProviderFailureCode.RATE_LIMITED),
        (500, ProviderFailureCode.UNAVAILABLE),
        (422, ProviderFailureCode.INVALID_REQUEST),
    ],
)
def test_failure_is_private_and_billable_posts_are_not_retried(status, code):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(status, text="private body and secret")

    with (
        httpx.Client(
            base_url="https://api.eu.assemblyai.com", transport=httpx.MockTransport(handler)
        ) as client,
        pytest.raises(TranscriptionProviderError) as caught,
    ):
        AssemblyAITranscriptionTransport(client).transcribe(
            b"wav", model="x", language="uk", prompt=None
        )
    assert caught.value.code is code
    assert "private" not in str(caught.value)
    assert len(requests) == 1


@pytest.mark.parametrize("outcome", ["error", "bad_output", "timeout", "cleanup_failure"])
def test_terminal_paths_cleanup_and_deadline(outcome, caplog):
    requests = []
    now = [0.0]

    def sleep(seconds):
        now[0] += seconds

    def handler(request):
        requests.append(request)
        if request.url.path == "/v2/upload":
            return httpx.Response(200, json={"upload_url": "https://cdn.example/audio"})
        if request.method == "POST":
            return httpx.Response(200, json={"id": "test-job"})
        if request.method == "DELETE":
            return httpx.Response(500 if outcome == "cleanup_failure" else 200)
        payload = {
            "error": {"status": "error", "error": "private data"},
            "bad_output": {"status": "completed", "text": 2},
            "timeout": {"status": "queued"},
            "cleanup_failure": {"status": "completed", "text": "test"},
        }[outcome]
        return httpx.Response(200, json=payload)

    with httpx.Client(
        base_url="https://api.eu.assemblyai.com", transport=httpx.MockTransport(handler)
    ) as client:
        transport = AssemblyAITranscriptionTransport(
            client, clock=lambda: now[0], sleep=sleep, max_wait=2
        )
        if outcome == "cleanup_failure":
            assert transport.transcribe(b"wav", model="x", language="uk", prompt=None) == "test"
            assert "cleanup" in caplog.text and "private data" not in caplog.text
        else:
            with pytest.raises(TranscriptionProviderError) as caught:
                transport.transcribe(b"wav", model="x", language="uk", prompt=None)
            assert (
                caught.value.code
                is {
                    "timeout": ProviderFailureCode.TIMEOUT,
                    "error": ProviderFailureCode.UNAVAILABLE,
                    "bad_output": ProviderFailureCode.INVALID_OUTPUT,
                }[outcome]
            )
    assert requests[-1].method == "DELETE"
    assert len([r for r in requests if r.method == "POST"]) == 2


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16-le"])
def test_key_saved_by_script_or_windows_ui_takes_precedence(encoding):
    store = Mock()
    store.read.return_value = "local-key".encode(encoding)
    assert get_assemblyai_key(store, {"ASSEMBLYAI_API_KEY": "other"}).reveal() == "local-key"


def test_missing_and_environment_key():
    assert get_assemblyai_key(None, {}) is None
    assert get_assemblyai_key(None, {"ASSEMBLYAI_API_KEY": "env-key"}).reveal() == "env-key"
