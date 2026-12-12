"""Own the audio side of a single Soniox dictation without accumulating a WAV."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from queue import Full, Queue
from threading import Event

from wispernext.audio.catalog import MicrophoneCatalogService
from wispernext.audio.devices import ResolutionStatus
from wispernext.audio.session import AudioSessionError, AudioSessionService
from wispernext.domain.errors import AppError, ErrorCode
from wispernext.infrastructure.config import Settings
from wispernext.infrastructure.secrets import SecretStorageError, SecretValue
from wispernext.soniox.stream import SonioxStream, SonioxStreamError, Transcript


class LiveStatus(StrEnum):
    CONNECTING = "connecting"
    RECORDING = "recording"
    FINALIZING = "finalizing"
    COMPLETE = "complete"
    CANCELLED = "cancelled"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class LiveSnapshot:
    status: LiveStatus
    confirmed: str = ""
    pending: str = ""
    error: AppError | None = None
    pasted: bool = False


class LiveDictation:
    """Connect only for an explicitly selected live recording, on its own worker."""

    def __init__(
        self,
        catalog: MicrophoneCatalogService,
        audio: AudioSessionService,
        load_key: Callable[[], SecretValue | None],
        stream: SonioxStream,
    ) -> None:
        self._catalog = catalog
        self._audio = audio
        self._load_key = load_key
        self._stream = stream

    def record(
        self,
        settings: Settings,
        stop: Event,
        capture_started: Callable[[], None],
        publish: Callable[[LiveSnapshot], None],
    ) -> LiveSnapshot:
        """Release the selected microphone on success, cancellation, or error."""
        frames: Queue[bytes] = Queue(maxsize=256)
        capture_failed = Event()
        capturing = False
        confirmed = ""
        status = LiveStatus.CANCELLED
        error: AppError | None = None

        def accept(data: bytes, count: int, problem: str | None) -> bool:
            if stop.is_set():
                # Stop the PortAudio stream from its owner thread.
                return True
            if problem or len(data) != count * 4 or len(data) > 128 * 1024:
                capture_failed.set()
                return False
            if not data:
                return True
            try:
                frames.put_nowait(data)
            except Full:
                capture_failed.set()
                return False
            return True

        def stop_capture() -> None:
            nonlocal capturing
            if capturing:
                capturing = False
                self._audio.stop()

        def finalize_capture() -> None:
            publish(LiveSnapshot(LiveStatus.FINALIZING, confirmed))
            stop_capture()

        def show_text(transcript: Transcript) -> None:
            nonlocal confirmed
            confirmed = transcript.confirmed
            phase = LiveStatus.FINALIZING if stop.is_set() else LiveStatus.RECORDING
            publish(LiveSnapshot(phase, confirmed, transcript.pending))

        try:
            if stop.is_set():
                return LiveSnapshot(LiveStatus.CANCELLED)
            key = self._load_key()
            if key is None:
                raise SonioxStreamError(
                    "Для Soniox додайте ключ у Налаштування → Ключі API "
                    "або встановіть SONIOX_API_KEY.",
                    ErrorCode.PERMISSION_DENIED,
                )
            if any(not (33 <= ord(character) <= 126) for character in key.reveal()):
                raise SonioxStreamError("Ключ Soniox містить недопустимі символи.")
            resolution = self._catalog.resolve(settings)
            if resolution.status is not ResolutionStatus.RESOLVED or resolution.device is None:
                raise SonioxStreamError("Не вдалося знайти вибраний мікрофон.", ErrorCode.NO_DEVICE)
            if stop.is_set():
                return LiveSnapshot(LiveStatus.CANCELLED)
            capture = self._audio.start(resolution.device, frame_sink=accept)
            capturing = True
            capture_started()
            if not stop.is_set():
                loop = asyncio.new_event_loop()
                try:
                    finished = loop.run_until_complete(
                        self._stream.run(
                            key=key,
                            sample_rate=capture.sample_rate,
                            frames=frames,
                            stop=stop,
                            capture_failed=capture_failed,
                            stop_capture=finalize_capture,
                            connected=lambda: publish(LiveSnapshot(LiveStatus.RECORDING)),
                            on_text=show_text,
                        )
                    )
                finally:
                    # An OS DNS lookup may outlive handshake cancellation. Don't wait for it.
                    loop.close()
                if finished:
                    status = LiveStatus.COMPLETE
        except SonioxStreamError as exc:
            error = exc.error
        except SecretStorageError:
            error = AppError(ErrorCode.INVALID_SETTINGS, "Не вдалося прочитати ключ Soniox.", True)
        except AudioSessionError:
            error = AppError(ErrorCode.STREAM_ERROR, "Помилка захоплення мікрофона.", True)
        except Exception:
            # Keep diagnostics free of transcripts, headers, and third-party payloads.
            error = AppError(ErrorCode.UNEXPECTED, "Не вдалося виконати диктування Soniox.", True)
        finally:
            try:
                stop_capture()
            except AudioSessionError:
                error = AppError(ErrorCode.STREAM_ERROR, "Не вдалося закрити мікрофон.", True)
        return LiveSnapshot(LiveStatus.ERROR if error else status, confirmed, error=error)
