from unittest.mock import Mock

import pytest

from wispernext.audio.backend_types import InputStream
from wispernext.audio.portaudio_runtime import PortAudioRuntime


def test_refresh_never_terminates_an_owned_stream_and_resumes_after_close(monkeypatch) -> None:
    terminate, initialize = Mock(), Mock()
    monkeypatch.setattr("sounddevice._terminate", terminate)
    monkeypatch.setattr("sounddevice._initialize", initialize)
    runtime = PortAudioRuntime()
    native = Mock(spec=InputStream)
    stream = runtime.open_stream(lambda: native)
    stream.start()
    with pytest.raises(RuntimeError, match="Finish capture"):
        runtime.refresh()
    terminate.assert_not_called()
    initialize.assert_not_called()
    stream.stop()
    stream.close()
    stream.close()
    native.start.assert_called_once()
    native.stop.assert_called_once()
    native.close.assert_called_once()
    runtime.refresh()
    terminate.assert_called_once()
    initialize.assert_called_once()


def test_failed_close_keeps_refresh_guard_until_cleanup_succeeds(monkeypatch) -> None:
    terminate = Mock()
    monkeypatch.setattr("sounddevice._terminate", terminate)
    native = Mock(spec=InputStream)
    native.close.side_effect = [RuntimeError("close failed"), None]
    runtime = PortAudioRuntime()
    stream = runtime.open_stream(lambda: native)
    with pytest.raises(RuntimeError, match="close failed"):
        stream.close()
    with pytest.raises(RuntimeError, match="Finish capture"):
        runtime.refresh()
    terminate.assert_not_called()
    stream.close()


def test_failed_refresh_can_recover_without_unbalanced_termination(monkeypatch) -> None:
    terminate, initialize = Mock(), Mock(side_effect=[RuntimeError("init failed"), None])
    monkeypatch.setattr("sounddevice._terminate", terminate)
    monkeypatch.setattr("sounddevice._initialize", initialize)
    runtime = PortAudioRuntime()
    with pytest.raises(RuntimeError, match="init failed"):
        runtime.refresh()
    with pytest.raises(RuntimeError):
        runtime.open_stream(lambda: Mock(spec=InputStream))
    runtime.refresh()
    terminate.assert_called_once()
    assert initialize.call_count == 2
