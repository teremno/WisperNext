"""Refresh PortAudio's device snapshot only when no application stream is owned."""

from collections.abc import Callable
from threading import RLock

import sounddevice  # type: ignore[import-untyped]

from wispernext.audio.backend_types import InputStream


class PortAudioRuntime:
    """Serialize snapshot refresh and stream ownership across backend instances."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._stream_open = False
        # sounddevice initializes PortAudio on import.
        self._initialized = True

    def refresh(self) -> None:
        with self._lock:
            if self._stream_open:
                raise RuntimeError("Finish capture before refreshing audio devices.")
            # query_devices() reads a snapshot, so querying again alone misses hotplug.
            # Keep sounddevice's initialization counter balanced through its wrappers.
            if self._initialized:
                sounddevice._terminate()
                self._initialized = False
            sounddevice._initialize()
            self._initialized = True

    def open_stream(self, create: Callable[[], InputStream]) -> InputStream:
        with self._lock:
            if self._stream_open or not self._initialized:
                raise RuntimeError("Audio runtime cannot open another stream.")
            stream = create()
            self._stream_open = True
            return _OwnedInputStream(stream, self._release)

    def _release(self) -> None:
        with self._lock:
            self._stream_open = False


class _OwnedInputStream:
    def __init__(self, stream: InputStream, release: Callable[[], None]) -> None:
        self._stream = stream
        self._release = release
        self._closed = False

    def start(self) -> None:
        self._stream.start()

    def stop(self) -> None:
        self._stream.stop()

    def close(self) -> None:
        if not self._closed:
            # A failed close must keep the refresh guard engaged.
            self._stream.close()
            self._closed = True
            self._release()


shared_runtime = PortAudioRuntime()
