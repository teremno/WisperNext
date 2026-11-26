import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from groq import APITimeoutError, BadRequestError

from wispernext.application import (
    ProviderFailureCode,
    TextProcessingMode,
    TextProcessingProviderError,
)
from wispernext.application.text_processing import TextValidationFailure
from wispernext.groq.text_processing import (
    GroqTextProcessingTransport,
    GroqTextProcessingTransportFactory,
)
from wispernext.infrastructure.config import LanguageCode
from wispernext.infrastructure.secrets import SecretValue


class FakeCompletions:
    def __init__(self, result: str | Exception) -> None:
        self.result = result
        self.calls: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> Any:
        self.calls.append(kwargs)
        if isinstance(self.result, Exception):
            raise self.result
        message = SimpleNamespace(content=self.result)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])


def fake_client(completions: FakeCompletions) -> Any:
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_transport_uses_schema_bound_capped_translation_request() -> None:
    completions = FakeCompletions('{"text":"Hello","language":"en"}')
    transport = GroqTextProcessingTransport(fake_client(completions))

    result = transport.process(
        "Привіт",
        model="openai/gpt-oss-120b",
        mode=TextProcessingMode.TRANSLATE,
        target_language=LanguageCode.ENGLISH,
    )

    assert result.text == "Hello"
    assert result.language == "en"
    call = completions.calls[0]
    assert call["model"] == "openai/gpt-oss-120b"
    assert call["reasoning_effort"] == "low"
    assert call["temperature"] == 0.1
    assert call["max_completion_tokens"] == 1_024
    response_format = call["response_format"]
    assert isinstance(response_format, dict)
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["schema"]["properties"]["language"]["enum"] == ["en"]
    messages = call["messages"]
    assert isinstance(messages, list)
    assert "Привіт" not in messages[0]["content"]
    assert json.loads(messages[1]["content"])["transcript"] == "Привіт"


@pytest.mark.parametrize(
    "language,marker,excluded",
    [
        (LanguageCode.UKRAINIAN, "Russian calques", "LinkedIn boilerplate"),
        (LanguageCode.ENGLISH, "LinkedIn boilerplate", "Beamtendeutsch"),
        (LanguageCode.GERMAN, "Beamtendeutsch", "Russian calques"),
    ],
)
@pytest.mark.parametrize("mode", [TextProcessingMode.FORMAT, TextProcessingMode.TRANSLATE])
def test_humanizer_guidance_follows_output_language_without_an_extra_call(
    language: LanguageCode, marker: str, excluded: str, mode: TextProcessingMode
) -> None:
    completions = FakeCompletions(json.dumps({"text": "result", "language": language.value}))
    transport = GroqTextProcessingTransport(fake_client(completions))

    transport.process("spoken words", model="model", mode=mode, target_language=language)

    assert len(completions.calls) == 1
    messages = completions.calls[0]["messages"]
    assert isinstance(messages, list)
    system = messages[0]["content"]
    assert marker in system
    assert excluded not in system
    assert "not the speaker's authentic words" in system
    assert json.loads(messages[1]["content"])["transcript"] == "spoken words"


def test_auto_detect_formatting_uses_general_voice_rules_without_guessing_a_language() -> None:
    completions = FakeCompletions('{"text":"Hello","language":"en"}')
    transport = GroqTextProcessingTransport(fake_client(completions))

    transport.process("hello", model="model", mode=TextProcessingMode.FORMAT, target_language=None)

    messages = completions.calls[0]["messages"]
    assert isinstance(messages, list)
    system = messages[0]["content"]
    assert "stock AI wording" in system
    assert "Russian calques" not in system
    assert "LinkedIn boilerplate" not in system
    schema = completions.calls[0]["response_format"]
    assert isinstance(schema, dict)
    assert set(schema["json_schema"]["schema"]["properties"]["language"]["enum"]) == {
        language.value for language in LanguageCode
    }


def test_retry_explains_literal_rejection_without_exposing_previous_output() -> None:
    completions = FakeCompletions('{"text":"Come at 10:30?","language":"en"}')
    transport = GroqTextProcessingTransport(fake_client(completions))
    transport.process(
        "Прийдеш: 10:30?",
        model="model",
        mode=TextProcessingMode.TRANSLATE,
        target_language=LanguageCode.ENGLISH,
        retry_reason=TextValidationFailure.LITERALS,
    )
    messages = completions.calls[0]["messages"]
    assert isinstance(messages, list)
    assert "failed validation (literals)" in messages[0]["content"]
    assert "numeric literal" in messages[0]["content"]


@pytest.mark.parametrize("target_language", list(LanguageCode))
def test_transport_supports_every_configured_translation_target(
    target_language: LanguageCode,
) -> None:
    payload = json.dumps({"text": "translated", "language": target_language.value})
    transport = GroqTextProcessingTransport(fake_client(FakeCompletions(payload)))

    result = transport.process(
        "source",
        model="openai/gpt-oss-120b",
        mode=TextProcessingMode.TRANSLATE,
        target_language=target_language,
    )

    assert result.language == target_language.value


def test_transport_maps_timeout_without_exposing_provider_message() -> None:
    timeout = APITimeoutError(request=httpx.Request("POST", "https://api.groq.com"))
    transport = GroqTextProcessingTransport(fake_client(FakeCompletions(timeout)))

    with pytest.raises(TextProcessingProviderError) as raised:
        transport.process(
            "text",
            model="model",
            mode=TextProcessingMode.FORMAT,
            target_language=None,
        )

    assert raised.value.code is ProviderFailureCode.TIMEOUT
    assert str(raised.value) == "timeout"


def test_transport_rejects_non_schema_payload() -> None:
    transport = GroqTextProcessingTransport(fake_client(FakeCompletions("not json")))

    with pytest.raises(TextProcessingProviderError) as raised:
        transport.process(
            "text",
            model="model",
            mode=TextProcessingMode.FORMAT,
            target_language=None,
        )

    assert raised.value.code is ProviderFailureCode.UNEXPECTED


def test_factory_configures_bounded_timeout_and_one_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, object] = {}

    def fake_groq(**kwargs: object) -> Any:
        captured.update(kwargs)
        return fake_client(FakeCompletions("unused"))

    monkeypatch.setattr("wispernext.groq.text_processing.Groq", fake_groq)

    GroqTextProcessingTransportFactory().create(SecretValue("secret"))

    assert captured["api_key"] == "secret"
    assert captured["max_retries"] == 1
    timeout = captured["timeout"]
    assert isinstance(timeout, httpx.Timeout)
    assert timeout.connect == 3.0
    assert timeout.read == 20.0
    assert timeout.write == 10.0


@pytest.mark.parametrize("finish_reason", ["length", "content_filter", "tool_calls"])
def test_transport_rejects_incomplete_or_non_text_completion(finish_reason: str) -> None:
    class IncompleteCompletions:
        def create(self, **kwargs: object) -> Any:
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content='{"text":"Partial","language":"en"}'),
                        finish_reason=finish_reason,
                    )
                ]
            )

    transport = GroqTextProcessingTransport(fake_client(IncompleteCompletions()))  # type: ignore[arg-type]
    result = transport.process(
        "complete source", model="model", mode=TextProcessingMode.FORMAT, target_language=None
    )
    assert result.text == ""


def test_long_dictation_gets_more_than_the_previous_2048_token_ceiling() -> None:
    completions = FakeCompletions('{"text":"Hello","language":"en"}')
    transport = GroqTextProcessingTransport(fake_client(completions))
    transport.process(
        "word " * 3000, model="model", mode=TextProcessingMode.FORMAT, target_language=None
    )
    assert completions.calls[0]["max_completion_tokens"] == 16_384


def test_transport_close_releases_owned_http_client() -> None:
    closed: list[bool] = []
    transport = GroqTextProcessingTransport(SimpleNamespace(close=lambda: closed.append(True)))
    transport.close()
    assert closed == [True]


@pytest.mark.parametrize(
    "body, expected",
    [
        ({"error": {"code": "json_validate_failed"}}, ProviderFailureCode.INVALID_OUTPUT),
        ({"code": "json_validate_failed"}, ProviderFailureCode.INVALID_OUTPUT),
        ({"error": {"code": "model_not_found"}}, ProviderFailureCode.INVALID_REQUEST),
        (None, ProviderFailureCode.INVALID_REQUEST),
    ],
)
def test_transport_separates_schema_failures_from_bad_requests(
    body: object, expected: ProviderFailureCode
) -> None:
    request = httpx.Request("POST", "https://api.groq.com")
    error = BadRequestError("bad request", response=httpx.Response(400, request=request), body=body)
    transport = GroqTextProcessingTransport(fake_client(FakeCompletions(error)))

    with pytest.raises(TextProcessingProviderError) as raised:
        transport.process(
            "text", model="model", mode=TextProcessingMode.FORMAT, target_language=None
        )

    assert raised.value.code is expected
