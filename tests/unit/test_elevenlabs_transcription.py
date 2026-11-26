import httpx
import pytest

from wispernext.application.transcription import ProviderFailureCode, TranscriptionProviderError
from wispernext.elevenlabs.transcription import (
    ElevenLabsTranscriptionTransport,
    ElevenLabsTranscriptionTransportFactory,
)
from wispernext.infrastructure.elevenlabs_credentials import (
    ELEVENLABS_CREDENTIAL_TARGET,
    get_elevenlabs_key,
)
from wispernext.infrastructure.secrets import SecretValue


@pytest.mark.parametrize("clean_speech", [False, True])
def test_scribe_uses_explicit_language_and_cleanup_policy_without_paid_addons(clean_speech) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"text": "Привіт, це тест."})

    with httpx.Client(
        transport=httpx.MockTransport(handler), timeout=5, headers={"xi-api-key": "test-key"}
    ) as client:
        result = ElevenLabsTranscriptionTransport(client, clean_speech=clean_speech).transcribe(
            b"RIFFtest", model="scribe_v3", language="uk", prompt="not a Scribe prompt"
        )
    assert result == "Привіт, це тест."
    assert len(requests) == 1
    request = requests[0]
    assert request.url == "https://api.elevenlabs.io/v1/speech-to-text"
    body = request.content.decode()
    assert 'name="language_code"\r\n\r\nuk' in body
    assert 'name="model_id"\r\n\r\nscribe_v3' in body
    assert ('name="no_verbatim"\r\n\r\n' + str(clean_speech).lower()) in body
    for excluded in ("not a Scribe prompt", 'name="keyterms"', 'name="transcript_edit"'):
        assert excluded not in body


def test_desktop_factory_enables_cleanup_with_one_request_and_no_retries(monkeypatch) -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"text": "Це перевірка."})

    def mock_transport(*, retries: int):
        assert retries == 0
        return httpx.MockTransport(handler)

    monkeypatch.setattr(httpx, "HTTPTransport", mock_transport)
    transport = ElevenLabsTranscriptionTransportFactory().create(SecretValue("fake-key"))
    try:
        assert (
            transport.transcribe(b"wav", model="scribe_v3", language="uk", prompt=None)
            == "Це перевірка."
        )
    finally:
        transport.close()
    assert len(requests) == 1
    assert 'name="no_verbatim"\r\n\r\ntrue' in requests[0].content.decode()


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
def test_provider_errors_are_typed_and_do_not_expose_response_bodies(
    status: int,
    code: ProviderFailureCode,
) -> None:
    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(status, text="private-provider-detail")
            )
        ) as client,
        pytest.raises(TranscriptionProviderError) as raised,
    ):
        ElevenLabsTranscriptionTransport(client).transcribe(
            b"wav", model="scribe_v3", language="uk", prompt=None
        )
    assert raised.value.code is code
    assert "private-provider-detail" not in str(raised.value)


def test_invalid_response_is_rejected() -> None:
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, json={"text": 5}))
        ) as client,
        pytest.raises(TranscriptionProviderError) as raised,
    ):
        ElevenLabsTranscriptionTransport(client).transcribe(
            b"wav", model="scribe_v3", language="uk", prompt=None
        )
    assert raised.value.code is ProviderFailureCode.INVALID_OUTPUT


def test_valid_key_without_stt_scope_is_permission_denied_even_with_http_401() -> None:
    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    401,
                    json={
                        "detail": {
                            "status": "missing_permissions",
                            "message": "private permission details",
                        }
                    },
                )
            )
        ) as client,
        pytest.raises(TranscriptionProviderError) as raised,
    ):
        ElevenLabsTranscriptionTransport(client).transcribe(
            b"wav", model="scribe_v3", language="uk", prompt=None
        )
    assert raised.value.code is ProviderFailureCode.PERMISSION_DENIED
    assert str(raised.value) == "permission_denied"


def test_timeout_is_reported_without_a_retry() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("private-detail", request=request)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(TranscriptionProviderError) as raised,
    ):
        ElevenLabsTranscriptionTransport(client).transcribe(
            b"wav", model="scribe_v3", language="uk", prompt=None
        )
    assert calls == 1
    assert raised.value.code is ProviderFailureCode.TIMEOUT


def test_credentials_prefer_os_store_without_exposing_the_key() -> None:
    class Store:
        def read(self, target: str) -> bytes | None:
            assert target == ELEVENLABS_CREDENTIAL_TARGET
            return b"stored-test-key"

        def write(self, target: str, value: bytes) -> None:
            raise AssertionError("Reads must not write.")

        def delete(self, target: str) -> bool:
            raise AssertionError("Reads must not delete.")

    secret = get_elevenlabs_key(Store(), {"ELEVENLABS_API_KEY": "environment-test-key"})
    assert secret is not None and secret.reveal() == "stored-test-key"
    assert "stored-test-key" not in repr(secret)
