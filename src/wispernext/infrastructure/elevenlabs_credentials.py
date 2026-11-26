"""Lazy Scribe credentials, stored separately from the Groq secret chain."""

import os
from collections.abc import Mapping

from wispernext.infrastructure.secrets import SecretStorageError, SecretStore, SecretValue

ELEVENLABS_CREDENTIAL_TARGET = "WisperNext/ElevenLabsApiKey"
ELEVENLABS_API_KEY_ENV = "WISPER_ELEVENLABS_API_KEY"


def get_elevenlabs_key(
    store: SecretStore | None, environ: Mapping[str, str] | None = None
) -> SecretValue | None:
    """Prefer the OS credential store, then explicitly configured process variables."""
    encoded = store.read(ELEVENLABS_CREDENTIAL_TARGET) if store is not None else None
    if encoded is not None:
        try:
            value = encoded.decode("utf-8").strip()
        except UnicodeError:
            raise SecretStorageError("Invalid ElevenLabs credential encoding.") from None
        if value:
            return SecretValue(value)
    environment = os.environ if environ is None else environ
    for name in (ELEVENLABS_API_KEY_ENV, "ELEVENLABS_API_KEY"):
        value = environment.get(name, "").strip()
        if value:
            return SecretValue(value)
    return None
