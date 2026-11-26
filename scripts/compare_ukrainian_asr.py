"""Opt-in paired Groq/Scribe evaluation; preflight is local, --run uploads the samples."""

import argparse
import hashlib
import json
import os
import wave
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx
from groq import Groq

from wispernext.application.transcription import TranscriptionProviderError
from wispernext.application.transcription_hints import transcription_prompt
from wispernext.elevenlabs.transcription import ElevenLabsTranscriptionTransport
from wispernext.evaluation.transcription import load_cases, word_error_rate, word_tokens
from wispernext.groq.transcription import GroqTranscriptionTransport
from wispernext.infrastructure.config import LanguageCode
from wispernext.infrastructure.elevenlabs_credentials import get_elevenlabs_key
from wispernext.infrastructure.paths import UserPaths
from wispernext.infrastructure.secrets import (
    ChainedSecretProvider,
    CredentialManagerSecretProvider,
    EnvironmentSecretProvider,
    SecretStorageError,
)
from wispernext.infrastructure.windows_credentials import WindowsCredentialStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument(
        "--run", action="store_true", help="Upload to both providers; consumes quota."
    )
    parser.add_argument("--max-audio-seconds", type=float, default=600)
    args = parser.parse_args()
    try:
        cases = load_cases(args.manifest, max_seconds=args.max_audio_seconds)
    except (OSError, ValueError, TypeError, wave.Error, EOFError):
        print(json.dumps({"status": "invalid_samples", "help": "See docs/ASR_COMPARISON.md"}))
        return 2
    seconds = sum(case.seconds for case in cases)
    # Groq bills at least ten seconds per upload; Scribe uses actual duration.
    estimated_usd = seconds / 3600 * 0.20 + sum(max(10, c.seconds) for c in cases) / 3600 * 0.111
    print(
        json.dumps(
            {
                "status": "preflight",
                "cases": len(cases),
                "audio_seconds": seconds,
                "maximum_requests": len(cases) * 2,
                "base_price_estimate_usd": round(estimated_usd, 5),
                "automatic_retries": 0,
                "will_upload": args.run,
            }
        )
    )
    if not args.run:
        return 0
    try:
        store = WindowsCredentialStore()
        eleven_key = get_elevenlabs_key(store)
        groq_key = ChainedSecretProvider(
            CredentialManagerSecretProvider(store), EnvironmentSecretProvider()
        ).get_groq_api_key()
    except SecretStorageError:
        print(json.dumps({"status": "credential_store_unavailable"}))
        return 2
    if eleven_key is None or groq_key is None:
        print(
            json.dumps(
                {
                    "status": "credentials_missing",
                    "elevenlabs": eleven_key is not None,
                    "groq": groq_key is not None,
                }
            )
        )
        return 2

    # Raw transcripts are intentional private evaluation artifacts outside the repository.
    output = (
        UserPaths.resolve().data_dir
        / "asr-evaluation"
        / (datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8])
    )
    output.mkdir(parents=True, exist_ok=False)
    results: list[dict[str, object]] = []
    timeout = httpx.Timeout(60, connect=5, write=20)
    all_succeeded = True
    with (
        Groq(api_key=groq_key.reveal(), timeout=timeout, max_retries=0) as groq_client,
        httpx.Client(
            headers={"xi-api-key": eleven_key.reveal()},
            timeout=timeout,
            follow_redirects=False,
            transport=httpx.HTTPTransport(retries=0),
        ) as eleven_client,
    ):
        providers = (
            ("groq", "whisper-large-v3", GroqTranscriptionTransport(groq_client)),
            (
                "elevenlabs",
                "scribe_v3",
                ElevenLabsTranscriptionTransport(eleven_client, clean_speech=False),
            ),
        )
        for case in cases:
            audio = case.audio_path.read_bytes()
            for provider, model, transport in providers:
                start = perf_counter()
                result: dict[str, object] = {
                    "case": case.case_id,
                    "provider": provider,
                    "model": model,
                    "audio_seconds": case.seconds,
                    "audio_sha256": hashlib.sha256(audio).hexdigest(),
                    "reference": case.reference,
                }
                try:
                    text = transport.transcribe(
                        audio,
                        model=model,
                        language="uk",
                        prompt=transcription_prompt(LanguageCode.UKRAINIAN)
                        if provider == "groq"
                        else None,
                    )
                    result.update(
                        text=text,
                        wer=word_error_rate(case.reference, text),
                        words=len(word_tokens(text)),
                        status="ok" if text else "empty",
                    )
                    all_succeeded = all_succeeded and bool(text)
                except TranscriptionProviderError as exc:
                    result.update(status="failed", failure=exc.code.value)
                    all_succeeded = False
                result["elapsed_seconds"] = round(perf_counter() - start, 3)
                results.append(result)
                with (output / "results.json").open("w", encoding="utf-8") as stream:
                    json.dump(results, stream, ensure_ascii=False, indent=2)
                print(
                    json.dumps(
                        {
                            k: v
                            for k, v in result.items()
                            if k not in {"text", "reference", "audio_sha256"}
                        }
                    )
                )
                if not all_succeeded:
                    # Stop after any provider failure instead of spending on the remaining cases.
                    break
            if not all_succeeded:
                break
    print(
        json.dumps(
            {
                "status": "complete" if all_succeeded else "stopped_on_failure",
                "private_results": os.fspath(output / "results.json"),
            }
        )
    )
    return 0 if all_succeeded else 2


if __name__ == "__main__":
    raise SystemExit(main())
