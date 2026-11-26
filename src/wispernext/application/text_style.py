"""Narrow punctuation checks for plain personal English; never rewrite text blindly."""

import re

from wispernext.infrastructure.config import LanguageCode

# Leave exact quotations, identifiers, technical fragments and numeric ranges alone.
_PROTECTED = re.compile(
    r"```[\s\S]*?```|`[^`\n]+`|https?://[^\s<>]+|"
    r"[\w.+\-\u2013\u2014]+@[\w.\-\u2013\u2014]+\.[\w-]+|"
    r'"[^"\n]*"|“[^”\n]*”|«[^»\n]*»|(?<!\w)[+\-\u2212]?\d+(?:[.,]\d+)?'
    r"\s*[\u2013\u2014]\s*[+\-\u2212]?\d+(?:[.,]\d+)?"
)


def has_unwanted_prose_dashes(text: str, language: LanguageCode | None) -> bool:
    """Reject English sentence dashes while retaining hyphens and protected content."""
    if language is not LanguageCode.ENGLISH:
        return False
    prose = _PROTECTED.sub("", text)
    return "\u2014" in prose or "\u2013" in prose
