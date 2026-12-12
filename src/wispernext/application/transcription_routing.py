"""Choose one audio provider per recording; never silently switch on failure."""

from wispernext.application.transcription import TranscriptionResult, TranscriptionService
from wispernext.audio.signal import CapturedAudio
from wispernext.infrastructure.config import LanguageCode, TranscriptionProvider


class TranscriptionRouter:
    """Route audio independently of the application's Groq formatting/translation stage."""

    def __init__(
        self,
        groq: TranscriptionService,
        elevenlabs: TranscriptionService,
        assemblyai: TranscriptionService,
    ) -> None:
        self._groq = groq
        self._elevenlabs = elevenlabs
        self._assemblyai = assemblyai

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
        if provider is TranscriptionProvider.ASSEMBLYAI:
            return self._assemblyai.transcribe(audio, model="universal-2", language=language)
        if provider is TranscriptionProvider.SONIOX_LIVE:
            raise ValueError("Soniox live dictation requires a streaming session.")
        return self._groq.transcribe(audio, model=model, language=language)
