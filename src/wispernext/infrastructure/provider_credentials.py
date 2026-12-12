"""Read and manage the four provider keys through the same local credential targets."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum

from wispernext.infrastructure.assemblyai_credentials import ASSEMBLYAI_CREDENTIAL_TARGET
from wispernext.infrastructure.config import TranscriptionProvider
from wispernext.infrastructure.elevenlabs_credentials import (
    ELEVENLABS_API_KEY_ENV,
    ELEVENLABS_CREDENTIAL_TARGET,
)
from wispernext.infrastructure.secrets import (
    GROQ_API_KEY_ENV,
    GROQ_CREDENTIAL_TARGET,
    SecretStorageError,
    SecretStore,
    SecretValue,
)
from wispernext.infrastructure.soniox_credentials import SONIOX_CREDENTIAL_TARGET


class LocalKey(StrEnum):
    MISSING = "missing"
    SAVED = "saved"
    INVALID = "invalid"


@dataclass(frozen=True, slots=True)
class CredentialStatus:
    local: LocalKey
    environment_variable: str | None


@dataclass(frozen=True, slots=True)
class _Credential:
    target: str
    environment_variables: tuple[str, ...]


_CREDENTIALS = {
    TranscriptionProvider.GROQ: _Credential(GROQ_CREDENTIAL_TARGET, (GROQ_API_KEY_ENV,)),
    TranscriptionProvider.ASSEMBLYAI: _Credential(
        ASSEMBLYAI_CREDENTIAL_TARGET, ("WISPER_ASSEMBLYAI_API_KEY", "ASSEMBLYAI_API_KEY")
    ),
    TranscriptionProvider.ELEVENLABS: _Credential(
        ELEVENLABS_CREDENTIAL_TARGET, (ELEVENLABS_API_KEY_ENV, "ELEVENLABS_API_KEY")
    ),
    TranscriptionProvider.SONIOX_LIVE: _Credential(SONIOX_CREDENTIAL_TARGET, ("SONIOX_API_KEY",)),
}


class ProviderCredentials:
    """Prefer a saved local key, then the provider's existing process environment variables."""

    def __init__(self, store: SecretStore | None, environ: Mapping[str, str] | None = None) -> None:
        self._store = store
        self._environ = os.environ if environ is None else environ

    def get_groq_api_key(self) -> SecretValue | None:
        """Satisfy the shared Groq speech and text processing port."""
        return self.get(TranscriptionProvider.GROQ)

    def get(self, provider: TranscriptionProvider) -> SecretValue | None:
        spec = _CREDENTIALS[provider]
        value = self._local_value(spec)
        if value is not None:
            return value
        name = self._external_name(spec)
        return SecretValue(self._environ[name].strip()) if name else None

    def status(self, provider: TranscriptionProvider) -> CredentialStatus:
        """Expose only source names and local status, never the saved value."""
        spec = _CREDENTIALS[provider]
        blob = self._store.read(spec.target) if self._store is not None else None
        local = LocalKey.MISSING
        if blob is not None:
            try:
                local = LocalKey.SAVED if _decode(blob) else LocalKey.INVALID
            except SecretStorageError:
                local = LocalKey.INVALID
        return CredentialStatus(local, self._external_name(spec))

    def save(self, provider: TranscriptionProvider, key: SecretValue) -> CredentialStatus:
        """Create or replace the selected local record with an explicitly entered key."""
        value = key.reveal().strip()
        if not value or len(value) > 2048 or any(not 33 <= ord(char) <= 126 for char in value):
            raise ValueError("Invalid API key format.")
        self._require_store().write(_CREDENTIALS[provider].target, value.encode("ascii"))
        return self.status(provider)

    def delete(self, provider: TranscriptionProvider) -> CredentialStatus:
        """Remove only the selected entry from the current user's local credential store."""
        self._require_store().delete(_CREDENTIALS[provider].target)
        return self.status(provider)

    def _local_value(self, spec: _Credential) -> SecretValue | None:
        blob = self._store.read(spec.target) if self._store is not None else None
        value = _decode(blob) if blob is not None else ""
        return SecretValue(value) if value else None

    def _external_name(self, spec: _Credential) -> str | None:
        return next(
            (name for name in spec.environment_variables if self._environ.get(name, "").strip()),
            None,
        )

    def _require_store(self) -> SecretStore:
        if self._store is None:
            raise SecretStorageError("Windows Credential Manager is unavailable.")
        return self._store


def _decode(blob: bytes) -> str:
    """Read script-written UTF-8 and Generic Credentials created in the Windows UI."""
    try:
        encoding = "utf-16-le" if b"\x00" in blob else "utf-8"
        return blob.decode(encoding).rstrip("\x00").strip()
    except UnicodeError:
        raise SecretStorageError("Invalid local credential encoding.") from None
