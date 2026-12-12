from dataclasses import dataclass, field

import pytest

from wispernext.infrastructure.config import TranscriptionProvider
from wispernext.infrastructure.provider_credentials import LocalKey, ProviderCredentials
from wispernext.infrastructure.secrets import SecretStorageError, SecretValue

TARGETS = {
    TranscriptionProvider.GROQ: "WisperNext/GroqApiKey",
    TranscriptionProvider.ASSEMBLYAI: "WisperNext/AssemblyAIApiKey",
    TranscriptionProvider.ELEVENLABS: "WisperNext/ElevenLabsApiKey",
    TranscriptionProvider.SONIOX_LIVE: "WisperNext/SonioxApiKey",
}
ENV_NAMES = {
    TranscriptionProvider.GROQ: "WISPER_GROQ_API_KEY",
    TranscriptionProvider.ASSEMBLYAI: "ASSEMBLYAI_API_KEY",
    TranscriptionProvider.ELEVENLABS: "ELEVENLABS_API_KEY",
    TranscriptionProvider.SONIOX_LIVE: "SONIOX_API_KEY",
}


@dataclass
class FakeCredentialStore:
    records: dict[str, bytes] = field(default_factory=dict)

    def read(self, target: str) -> bytes | None:
        return self.records.get(target)

    def write(self, target: str, value: bytes) -> None:
        self.records[target] = value

    def delete(self, target: str) -> bool:
        return self.records.pop(target, None) is not None


@pytest.mark.parametrize("provider", list(TranscriptionProvider))
def test_lifecycle_and_environment_fallback_are_isolated(provider: TranscriptionProvider) -> None:
    store = FakeCredentialStore()
    credentials = ProviderCredentials(store, {})
    assert credentials.get(provider) is None
    assert credentials.status(provider).local is LocalKey.MISSING

    for other in TARGETS.keys() - {provider}:
        store.write(TARGETS[other], b"unrelated-test-key")
    env = {ENV_NAMES[provider]: "external-test-key"}
    credentials = ProviderCredentials(store, env)
    assert credentials.status(provider).environment_variable == ENV_NAMES[provider]

    assert credentials.save(provider, SecretValue("dummy-first")).local is LocalKey.SAVED
    assert credentials.get(provider) == SecretValue("dummy-first")
    assert credentials.save(provider, SecretValue("dummy-replacement")).local is LocalKey.SAVED
    assert credentials.get(provider) == SecretValue("dummy-replacement")
    assert credentials.delete(provider).local is LocalKey.MISSING
    assert credentials.get(provider) == SecretValue("external-test-key")
    assert env == {ENV_NAMES[provider]: "external-test-key"}
    assert store.records == {
        TARGETS[other]: b"unrelated-test-key" for other in TARGETS.keys() - {provider}
    }


@pytest.mark.parametrize("provider", list(TranscriptionProvider))
@pytest.mark.parametrize("encoding", ["utf-8", "utf-16-le"])
def test_accepts_existing_windows_and_script_entries(provider, encoding) -> None:
    store = FakeCredentialStore({TARGETS[provider]: "legacy-fake".encode(encoding)})
    credentials = ProviderCredentials(store, {})
    assert credentials.get(provider) == SecretValue("legacy-fake")
    status = credentials.status(provider)
    assert status.local is LocalKey.SAVED
    assert "legacy-fake" not in repr(status)


def test_unreadable_local_key_is_visible_and_can_be_replaced() -> None:
    provider = TranscriptionProvider.SONIOX_LIVE
    store = FakeCredentialStore({TARGETS[provider]: b"\xff"})
    credentials = ProviderCredentials(store, {"SONIOX_API_KEY": "external-test-key"})
    assert credentials.status(provider).local is LocalKey.INVALID
    with pytest.raises(SecretStorageError, match="Invalid local credential encoding"):
        credentials.get(provider)
    with pytest.raises(ValueError, match="Invalid API key format"):
        credentials.save(provider, SecretValue("bad key"))
    assert store.records[TARGETS[provider]] == b"\xff"
    credentials.save(provider, SecretValue("valid-dummy"))
    assert credentials.get(provider) == SecretValue("valid-dummy")
