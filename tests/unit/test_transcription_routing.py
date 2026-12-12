from unittest.mock import Mock

import pytest

from wispernext.application.transcription import (
    TranscriptionFailureCode,
    TranscriptionResult,
    TranscriptionService,
)
from wispernext.application.transcription_routing import TranscriptionRouter
from wispernext.audio.signal import CapturedAudio, validate_audio
from wispernext.infrastructure.config import LanguageCode, TranscriptionProvider


@pytest.mark.parametrize(
    "provider",
    [
        TranscriptionProvider.GROQ,
        TranscriptionProvider.ELEVENLABS,
        TranscriptionProvider.ASSEMBLYAI,
    ],
)
@pytest.mark.parametrize("failure", [None, TranscriptionFailureCode.PERMISSION_DENIED])
def test_only_selected_provider_receives_audio_even_on_failure(provider, failure) -> None:
    audio = CapturedAudio((0.1, -0.1) * 24_000, 48_000)
    result = TranscriptionResult(
        "hello" if failure is None else None, failure, validate_audio(audio)
    )
    groq = Mock(spec=TranscriptionService)
    scribe = Mock(spec=TranscriptionService)
    assembly = Mock(spec=TranscriptionService)
    groq.transcribe.return_value = scribe.transcribe.return_value = (
        assembly.transcribe.return_value
    ) = result
    router = TranscriptionRouter(groq, scribe, assembly)
    actual = router.transcribe(
        audio, model="custom-whisper", language=LanguageCode.UKRAINIAN, provider=provider
    )
    assert actual is result
    providers = {
        TranscriptionProvider.GROQ: (groq, "custom-whisper"),
        TranscriptionProvider.ELEVENLABS: (scribe, "scribe_v3"),
        TranscriptionProvider.ASSEMBLYAI: (assembly, "universal-2"),
    }
    selected, expected_model = providers[provider]
    selected.transcribe.assert_called_once_with(
        audio,
        model=expected_model,
        language=LanguageCode.UKRAINIAN,
    )
    for other, _ in providers.values():
        if other is not selected:
            other.transcribe.assert_not_called()


def test_soniox_live_cannot_fall_back_to_batch_recognition() -> None:
    providers = tuple(Mock(spec=TranscriptionService) for _ in range(3))
    router = TranscriptionRouter(*providers)
    with pytest.raises(ValueError, match="requires a streaming session"):
        router.transcribe(
            CapturedAudio((), 48_000),
            model="custom-whisper",
            language=LanguageCode.UKRAINIAN,
            provider=TranscriptionProvider.SONIOX_LIVE,
        )
    for provider in providers:
        provider.transcribe.assert_not_called()
