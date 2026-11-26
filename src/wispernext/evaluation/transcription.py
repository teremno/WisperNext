"""Validate small paired Ukrainian ASR samples and score normalized word errors."""

import json
import re
import unicodedata
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class EvaluationCase:
    case_id: str
    audio_path: Path
    reference: str
    seconds: float


def word_tokens(text: str) -> list[str]:
    """Ignore case/punctuation while keeping Ukrainian letters, apostrophes and digits."""
    normalized = unicodedata.normalize("NFC", text).casefold()
    normalized = normalized.translate(str.maketrans("\u2019\u02bc\u2018", "'''"))
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", normalized)


def word_error_rate(reference: str, candidate: str) -> float:
    """Return word edit distance divided by reference words; values may exceed one."""
    expected, actual = word_tokens(reference), word_tokens(candidate)
    if not expected:
        raise ValueError("Reference must contain words.")
    previous = list(range(len(actual) + 1))
    for index, word in enumerate(expected, 1):
        current = [index]
        for column, other in enumerate(actual, 1):
            current.append(
                min(
                    current[-1] + 1,
                    previous[column] + 1,
                    previous[column - 1] + (word != other),
                )
            )
        previous = current
    return previous[-1] / len(expected)


def load_cases(manifest: Path, *, max_seconds: float = 600) -> tuple[EvaluationCase, ...]:
    """Preflight every sample before any upload; require local mono PCM16 WAV files."""
    if not 0 < max_seconds <= 600:
        raise ValueError("Evaluation limit must be within 600 audio seconds.")
    root = manifest.resolve().parent
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or not 1 <= len(payload) <= 10:
        raise ValueError("Manifest requires 1 to 10 cases.")
    cases: list[EvaluationCase] = []
    seen: set[str] = set()
    for item in payload:
        if not isinstance(item, dict) or set(item) != {"id", "audio", "reference"}:
            raise ValueError("Each case requires id, audio and reference fields.")
        case_id = item["id"]
        if not isinstance(case_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", case_id):
            raise ValueError("Invalid case ID.")
        if case_id in seen:
            raise ValueError("Duplicate case ID.")
        seen.add(case_id)
        paths: list[Path] = []
        for field in ("audio", "reference"):
            if not isinstance(item[field], str):
                raise ValueError("Sample paths must be strings.")
            path = (root / item[field]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError("Samples must be files within the manifest directory.")
            paths.append(path)
        audio, reference_path = paths
        if audio.stat().st_size > 24 * 1024 * 1024:
            raise ValueError("Audio exceeds the evaluation file size limit.")
        with wave.open(str(audio), "rb") as recording:
            if recording.getnchannels() != 1 or recording.getsampwidth() != 2:
                raise ValueError("Use mono PCM16 WAV audio.")
            if recording.getframerate() < 16000 or recording.getcomptype() != "NONE":
                raise ValueError("Use uncompressed WAV at 16 kHz or higher.")
            seconds = recording.getnframes() / recording.getframerate()
            if seconds < 0.1:
                raise ValueError("Audio is too short.")
        if reference_path.stat().st_size > 100_000:
            raise ValueError("Reference is too large.")
        reference = reference_path.read_text(encoding="utf-8-sig").strip()
        if not word_tokens(reference):
            raise ValueError("Reference must contain words.")
        cases.append(EvaluationCase(case_id, audio, reference, seconds))
    if sum(case.seconds for case in cases) > max_seconds:
        raise ValueError("Combined sample duration exceeds the evaluation limit.")
    return tuple(cases)
