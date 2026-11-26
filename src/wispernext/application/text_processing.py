"""Conservative optional formatting and translation with raw-transcript fallback."""

from contextlib import closing
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from wispernext.application.text_fidelity import (
    lexical_tokens,
    preserves_literals,
    preserves_wording,
)
from wispernext.application.text_style import has_unwanted_prose_dashes
from wispernext.application.transcription import ProviderFailureCode
from wispernext.infrastructure.config import LanguageCode
from wispernext.infrastructure.secrets import SecretProvider, SecretValue


class TextProcessingMode(StrEnum):
    FORMAT = "format"
    TRANSLATE = "translate"


class TextProcessingFailureCode(StrEnum):
    MISSING_API_KEY = "missing_api_key"
    AUTHENTICATION = "authentication"
    PERMISSION_DENIED = "permission_denied"
    RATE_LIMITED = "rate_limited"
    TIMEOUT = "timeout"
    UNAVAILABLE = "unavailable"
    INVALID_REQUEST = "invalid_request"
    INVALID_OUTPUT = "invalid_output"
    EMPTY_RESPONSE = "empty_response"
    UNSAFE_RESPONSE = "unsafe_response"
    UNEXPECTED = "unexpected"


class TextValidationFailure(StrEnum):
    """Bounded rejection categories; never include the source or provider text."""

    LANGUAGE = "language"
    WRAPPER = "wrapper"
    LITERALS = "literals"
    UNCHANGED = "unchanged"
    SOURCE_CHARACTERS = "source_characters"
    LENGTH = "length"
    WORDING = "wording"
    STYLE = "style"


class TextProcessingProviderError(RuntimeError):
    """Privacy-safe provider error with no transcript or credential content."""

    def __init__(self, code: ProviderFailureCode) -> None:
        super().__init__(code.value)
        self.code = code


@dataclass(frozen=True, slots=True)
class ProviderTextResult:
    text: str
    language: str


class TextProcessingTransport(Protocol):
    def close(self) -> None: ...

    def process(
        self,
        transcript: str,
        *,
        model: str,
        mode: TextProcessingMode,
        target_language: LanguageCode | None,
        retry_reason: TextValidationFailure | None = None,
    ) -> ProviderTextResult: ...


class TextProcessingTransportFactory(Protocol):
    def create(self, api_key: SecretValue) -> TextProcessingTransport: ...


@dataclass(frozen=True, slots=True)
class TextProcessingResult:
    text: str
    transformed: bool
    used_fallback: bool
    failure: TextProcessingFailureCode | None = None
    attempts: int = 0
    validation_failure: TextValidationFailure | None = None


def processing_mode(
    input_language: LanguageCode | None,
    output_language: LanguageCode | None,
    safe_formatting: bool,
) -> TextProcessingMode | None:
    """Return the one optional operation required by language settings."""
    translation_required = output_language is not None and output_language != input_language
    if input_language is None and output_language is not None:
        translation_required = True
    if translation_required:
        return TextProcessingMode.TRANSLATE
    if safe_formatting:
        return TextProcessingMode.FORMAT
    return None


class TextProcessingService:
    """Call one bounded provider operation and fall back on any unsafe result."""

    def __init__(
        self,
        secret_provider: SecretProvider,
        transport_factory: TextProcessingTransportFactory,
    ) -> None:
        self._secret_provider = secret_provider
        self._transport_factory = transport_factory

    def process(
        self,
        transcript: str,
        *,
        model: str,
        input_language: LanguageCode | None,
        output_language: LanguageCode | None,
        safe_formatting: bool,
    ) -> TextProcessingResult:
        mode = processing_mode(input_language, output_language, safe_formatting)
        if mode is None:
            return TextProcessingResult(transcript, False, False)
        try:
            api_key = self._secret_provider.get_groq_api_key()
        except Exception:
            return _fallback(transcript, TextProcessingFailureCode.UNEXPECTED)
        if api_key is None:
            return _fallback(transcript, TextProcessingFailureCode.MISSING_API_KEY)
        try:
            with closing(self._transport_factory.create(api_key)) as transport:
                return self._process_with_transport(
                    transcript,
                    transport,
                    model=model,
                    mode=mode,
                    input_language=input_language,
                    output_language=output_language,
                )
        except Exception:
            return _fallback(transcript, TextProcessingFailureCode.UNEXPECTED)

    def _process_with_transport(
        self,
        transcript: str,
        transport: TextProcessingTransport,
        *,
        model: str,
        mode: TextProcessingMode,
        input_language: LanguageCode | None,
        output_language: LanguageCode | None,
    ) -> TextProcessingResult:
        # Correct a bounded presentation failure once. Unsafe wording in formatting still
        # falls back immediately; translation retains its existing two-attempt budget.
        max_attempts = 2
        retry_unsafe = mode is TextProcessingMode.TRANSLATE
        retry_reason: TextValidationFailure | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                response = transport.process(
                    transcript,
                    model=model,
                    mode=mode,
                    target_language=output_language or input_language,
                    retry_reason=retry_reason,
                )
            except TextProcessingProviderError as exc:
                if exc.code is ProviderFailureCode.INVALID_OUTPUT and attempt < max_attempts:
                    continue
                return _fallback(
                    transcript, TextProcessingFailureCode(exc.code.value), attempts=attempt
                )
            except Exception:
                return _fallback(transcript, TextProcessingFailureCode.UNEXPECTED, attempts=attempt)

            candidate = response.text.strip()
            validation_failure = None
            if not candidate:
                failure = TextProcessingFailureCode.EMPTY_RESPONSE
            elif (
                validation_failure := _validation_failure(
                    transcript,
                    candidate,
                    response.language,
                    mode=mode,
                    input_language=input_language,
                    output_language=output_language,
                )
            ) is not None:
                failure = TextProcessingFailureCode.UNSAFE_RESPONSE
            else:
                return TextProcessingResult(
                    candidate, candidate != transcript, False, attempts=attempt
                )
            if attempt == max_attempts or (
                not retry_unsafe and validation_failure is not TextValidationFailure.STYLE
            ):
                return _fallback(
                    transcript, failure, attempts=attempt, validation_failure=validation_failure
                )
            retry_reason = validation_failure
        raise AssertionError("Text processing attempt loop must return.")


def _fallback(
    transcript: str,
    failure: TextProcessingFailureCode,
    *,
    attempts: int = 0,
    validation_failure: TextValidationFailure | None = None,
) -> TextProcessingResult:
    return TextProcessingResult(transcript, False, True, failure, attempts, validation_failure)


def _validation_failure(
    source: str,
    candidate: str,
    reported_language: str,
    *,
    mode: TextProcessingMode,
    input_language: LanguageCode | None,
    output_language: LanguageCode | None,
) -> TextValidationFailure | None:
    supported_codes = {language.value for language in LanguageCode}
    if reported_language not in supported_codes:
        return TextValidationFailure.LANGUAGE
    expected_language = output_language or input_language
    if expected_language is not None and reported_language != expected_language.value:
        return TextValidationFailure.LANGUAGE
    if _has_forbidden_wrapper(candidate) and not _has_forbidden_wrapper(source):
        return TextValidationFailure.WRAPPER
    if not preserves_literals(source, candidate):
        return TextValidationFailure.LITERALS
    style_failure = (
        TextValidationFailure.STYLE
        if has_unwanted_prose_dashes(candidate, LanguageCode(reported_language))
        else None
    )

    if (
        mode is TextProcessingMode.TRANSLATE
        and input_language is not None
        and output_language is not None
        and input_language is not output_language
    ):
        if _normalized_text(source) == _normalized_text(candidate):
            return TextValidationFailure.UNCHANGED
        if _contains_source_specific_characters(candidate, input_language, output_language):
            return TextValidationFailure.SOURCE_CHARACTERS

    source_length = max(len(source.strip()), 1)
    ratio = len(candidate) / source_length
    if mode is TextProcessingMode.TRANSLATE:
        # Character counts differ greatly between CJK and spaced European scripts.
        cjk_languages = {LanguageCode.CHINESE_SIMPLIFIED, LanguageCode.JAPANESE}
        if (
            input_language is None
            or input_language in cjk_languages
            or output_language in cjk_languages
        ):
            return style_failure if 0.15 <= ratio <= 8.0 else TextValidationFailure.LENGTH
        return style_failure if 0.35 <= ratio <= 3.0 else TextValidationFailure.LENGTH
    if len(candidate) > max(source_length * 1.8, source_length + 16):
        return TextValidationFailure.LENGTH

    return style_failure if preserves_wording(source, candidate) else TextValidationFailure.WORDING


def _has_forbidden_wrapper(text: str) -> bool:
    stripped = text.strip()
    if stripped.startswith(("```", "# ", "## ", "**")) or stripped.endswith("```"):
        return True
    normalized = stripped.casefold()
    prefixes = (
        "here is the formatted text",
        "here is the corrected text",
        "here is the translated text",
        "here's the formatted text",
        "here's the corrected text",
        "here's the translated text",
        "translation:",
        "translated text:",
        "formatted text:",
        "ось відформатований текст",
        "ось виправлений текст",
        "ось переклад",
        "переклад:",
        "відформатований текст:",
        "вот исправленный текст",
        "вот перевод",
        "перевод:",
        "hier ist die übersetzung",
        "übersetzung:",
        "voici le texte corrigé",
        "voici la traduction",
        "traduction:",
        "aquí está la traducción",
        "traducción:",
    )
    return normalized.startswith(prefixes)


def _normalized_text(text: str) -> str:
    return " ".join(lexical_tokens(text))


def _contains_source_specific_characters(
    candidate: str,
    input_language: LanguageCode,
    output_language: LanguageCode,
) -> bool:
    source_specific = {
        (LanguageCode.UKRAINIAN, LanguageCode.RUSSIAN): frozenset("іїєґ"),
        (LanguageCode.RUSSIAN, LanguageCode.UKRAINIAN): frozenset("ыэъё"),
    }.get((input_language, output_language))
    return source_specific is not None and not source_specific.isdisjoint(candidate.casefold())
