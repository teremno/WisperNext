from pathlib import Path

from wispernext.application.transcription import TranscriptionFailureCode
from wispernext.audio.signal import CapturedAudio
from wispernext.bootstrap import build_application_services
from wispernext.domain import ApplicationState
from wispernext.infrastructure.config import TranscriptionProvider


def test_composition_root_is_side_effect_free_and_returns_fresh_services(tmp_path: Path) -> None:
    settings_path = tmp_path / "data" / "settings.json"

    first = build_application_services(settings_path=settings_path, environ={})
    second = build_application_services(settings_path=settings_path, environ={})

    assert first.state_machine.snapshot().state is ApplicationState.STARTING
    assert first.state_machine is not second.state_machine
    assert first.microphone_catalog is not second.microphone_catalog
    assert first.audio_session is not second.audio_session
    assert first.settings_store.path == settings_path
    assert first.secret_provider.get_groq_api_key() is None
    assert first.transcription is not second.transcription
    assert first.text_processing is not second.text_processing
    assert first.clipboard_delivery is not second.clipboard_delivery
    assert first.auto_paste is not second.auto_paste
    assert first.diagnostic_journal is not second.diagnostic_journal
    assert first.diagnostic_journal.path == settings_path.parent / "logs" / "diagnostics.jsonl"
    assert not settings_path.parent.exists()


def test_missing_scribe_key_never_uses_groq_key_or_an_external_request(tmp_path: Path) -> None:
    services = build_application_services(
        settings_path=tmp_path / "settings.json", environ={"WISPER_GROQ_API_KEY": "groq-only"}
    )
    audio = CapturedAudio((0.1, -0.1) * 24_000, 48_000)
    result = services.transcription.transcribe(
        audio, model="whisper-large-v3", language=None, provider=TranscriptionProvider.ELEVENLABS
    )
    assert result.failure is TranscriptionFailureCode.MISSING_API_KEY
    assert not (tmp_path / "settings.json").exists()
