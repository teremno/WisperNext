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


@pytest.mark.parametrize("provider", list(TranscriptionProvider))
@pytest.mark.parametrize("failure", [None, TranscriptionFailureCode.PERMISSION_DENIED])
def test_only_selected_provider_receives_audio_even_on_failure(provider, failure) -> None:
    audio = CapturedAudio((0.1, -0.1) * 24_000, 48_000)
    result = TranscriptionResult(
        "hello" if failure is None else None, failure, validate_audio(audio)
    )
    groq = Mock(spec=TranscriptionService)
    scribe = Mock(spec=TranscriptionService)
    groq.transcribe.return_value = scribe.transcribe.return_value = result
    router = TranscriptionRouter(groq, scribe)
    actual = router.transcribe(
        audio, model="custom-whisper", language=LanguageCode.UKRAINIAN, provider=provider
    )
    assert actual is result
    selected, unused = (
        (scribe, groq) if provider is TranscriptionProvider.ELEVENLABS else (groq, scribe)
    )
    selected.transcribe.assert_called_once_with(
        audio,
        model="scribe_v3" if provider is TranscriptionProvider.ELEVENLABS else "custom-whisper",
        language=LanguageCode.UKRAINIAN,
    )
    unused.transcribe.assert_not_called()
