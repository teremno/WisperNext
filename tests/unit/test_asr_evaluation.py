import json
import subprocess
import sys
import wave
from pathlib import Path

import pytest

from wispernext.evaluation.transcription import load_cases, word_error_rate


def make_manifest(root: Path, *, seconds: int = 1) -> Path:
    with wave.open(str(root / "sample.wav"), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\0\0" * 16000 * seconds)
    (root / "reference.txt").write_text("Привіт, це тест.", encoding="utf-8")
    manifest = root / "manifest.json"
    manifest.write_text(
        json.dumps([{"id": "sample", "audio": "sample.wav", "reference": "reference.txt"}]),
        encoding="utf-8",
    )
    return manifest


def test_scoring_keeps_ukrainian_letters_and_digits() -> None:
    assert word_error_rate("Привіт, сім'я!", "привіт сім\u2019я") == 0
    assert word_error_rate("Я не прийду", "Я прийду") == pytest.approx(1 / 3)
    assert word_error_rate("Ціна 20", "Ціна 30") == 0.5


def test_manifest_preflight_checks_duration_before_any_upload(tmp_path: Path) -> None:
    manifest = make_manifest(tmp_path, seconds=2)
    cases = load_cases(manifest)
    assert cases[0].seconds == 2
    with pytest.raises(ValueError, match="duration"):
        load_cases(manifest, max_seconds=1)


def test_manifest_rejects_paths_outside_the_dataset(tmp_path: Path) -> None:
    manifest = make_manifest(tmp_path)
    manifest.write_text(
        json.dumps([{"id": "sample", "audio": "../outside.wav", "reference": "reference.txt"}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="within"):
        load_cases(manifest)


def test_default_cli_only_preflights_without_credentials_or_network(tmp_path: Path) -> None:
    manifest = make_manifest(tmp_path)
    result = subprocess.run(
        [sys.executable, "scripts/compare_ukrainian_asr.py", str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout
    payload = json.loads(result.stdout)
    assert payload["will_upload"] is False
    assert payload["maximum_requests"] == 2
    assert payload["audio_seconds"] == 1
