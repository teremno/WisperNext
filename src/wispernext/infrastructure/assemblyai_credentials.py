"""Read a separate AssemblyAI key, including credentials saved by Windows UI."""

import os
from collections.abc import Mapping

from wispernext.infrastructure.secrets import SecretStorageError, SecretStore, SecretValue

ASSEMBLYAI_CREDENTIAL_TARGET = "WisperNext/AssemblyAIApiKey"


def get_assemblyai_key(
    store: SecretStore | None, environ: Mapping[str, str] | None = None
) -> SecretValue | None:
    """Prefer Credential Manager; accept UTF-16LE Windows UI and UTF-8 script input."""
    blob = store.read(ASSEMBLYAI_CREDENTIAL_TARGET) if store is not None else None
    if blob is not None:
        try:
            value = blob.decode("utf-16-le" if b"\x00" in blob else "utf-8").rstrip("\x00").strip()
        except UnicodeError:
            raise SecretStorageError("Invalid AssemblyAI credential encoding.") from None
        if value:
            return SecretValue(value)
    environment = os.environ if environ is None else environ
    for name in ("WISPER_ASSEMBLYAI_API_KEY", "ASSEMBLYAI_API_KEY"):
        value = environment.get(name, "").strip()
        if value:
            return SecretValue(value)
    return None
