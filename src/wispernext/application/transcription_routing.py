"""Choose one audio provider per recording; never silently switch on failure."""

from wispernext.application.transcription import TranscriptionResult, TranscriptionService
from wispernext.audio.signal import CapturedAudio
from wispernext.infrastructure.config import LanguageCode, TranscriptionProvider


class TranscriptionRouter:
    """Route audio independently of the application's Groq formatting/translation stage."""

    def __init__(self, groq: TranscriptionService, elevenlabs: TranscriptionService) -> None:
        self._groq = groq
        self._elevenlabs = elevenlabs

    def transcribe(
        self,
        audio: CapturedAudio,
        *,
        model: str,
        language: LanguageCode | None,
        provider: TranscriptionProvider = TranscriptionProvider.GROQ,
    ) -> TranscriptionResult:
        if provider is TranscriptionProvider.ELEVENLABS:
            return self._elevenlabs.transcribe(audio, model="scribe_v3", language=language)
        return self._groq.transcribe(audio, model=model, language=language)
