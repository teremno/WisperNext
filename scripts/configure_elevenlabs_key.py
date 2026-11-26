"""Store an ElevenLabs key through hidden local input; never pass it on the CLI."""

import getpass
import hmac
import sys

from wispernext.infrastructure.elevenlabs_credentials import ELEVENLABS_CREDENTIAL_TARGET
from wispernext.infrastructure.secrets import SecretStorageError
from wispernext.infrastructure.windows_credentials import WindowsCredentialStore


def main() -> int:
    if not sys.stdin.isatty():
        print("Run this command in your own interactive terminal; key input will be hidden.")
        return 2
    value = getpass.getpass("ElevenLabs API key (hidden): ").strip()
    if not value:
        print("No key provided.")
        return 2
    try:
        store = WindowsCredentialStore()
        store.write(ELEVENLABS_CREDENTIAL_TARGET, value.encode("utf-8"))
        stored = store.read(ELEVENLABS_CREDENTIAL_TARGET)
        verified = stored is not None and hmac.compare_digest(stored, value.encode("utf-8"))
    except SecretStorageError:
        print("Could not store the credential.")
        return 2
    print("Credential stored and verified." if verified else "Credential verification failed.")
    return 0 if verified else 2


if __name__ == "__main__":
    raise SystemExit(main())
