import pytest

from wispernext.application.text_style import has_unwanted_prose_dashes
from wispernext.infrastructure.config import LanguageCode


@pytest.mark.parametrize(
    "text",
    [
        "Maybe we can talk — on Friday.",
        "Maybe we can talk—on Friday.",
        "Maybe we can talk \u2013 on Friday.",
        "I want a counter—counter—offer.",
    ],
)
def test_english_prose_dashes_are_rejected(text: str) -> None:
    assert has_unwanted_prose_dashes(text, LanguageCode.ENGLISH)


@pytest.mark.parametrize(
    "text",
    [
        "Maybe we can talk on Friday.",
        "This is a well-known place.",
        "Use `option—value` in this example.",
        'The exact quote is "wait—please".',
        "The exact quote is “wait—please”.",
        "Open https://example.com/a—b.",
        "Email test—a@example.com.",
        "The range is 10\u201312 or -5\u2013-2.",
        "The command is ```a—b```.",
    ],
)
def test_technical_fragments_quotes_ranges_and_hyphens_are_preserved(text: str) -> None:
    assert not has_unwanted_prose_dashes(text, LanguageCode.ENGLISH)


def test_required_ukrainian_punctuation_is_not_subject_to_english_policy() -> None:
    assert not has_unwanted_prose_dashes("Місто — це його мешканці.", LanguageCode.UKRAINIAN)
