"""Read the Soniox key from the existing OS credential store or process environment."""

import os
from collections.abc import Mapping

from wispernext.infrastructure.secrets import SecretStorageError, SecretStore, SecretValue

SONIOX_CREDENTIAL_TARGET = "WisperNext/SonioxApiKey"


def get_soniox_key(
    store: SecretStore | None, environ: Mapping[str, str] | None = None
) -> SecretValue | None:
    """Accept the generic credential saved by Windows UI or SONIOX_API_KEY."""
    blob = store.read(SONIOX_CREDENTIAL_TARGET) if store is not None else None
    if blob is not None:
        try:
            value = blob.decode("utf-16-le" if b"\x00" in blob else "utf-8").strip("\x00 \r\n")
        except UnicodeError:
            raise SecretStorageError("Invalid Soniox credential encoding.") from None
        if value:
            return SecretValue(value)
    environment = os.environ if environ is None else environ
    value = environment.get("SONIOX_API_KEY", "").strip()
    return SecretValue(value) if value else None
