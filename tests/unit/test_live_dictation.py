"""Synthetic PCM and protocol frames through the ordinary dictation controller."""

import asyncio
import json
from array import array
from contextlib import asynccontextmanager
from time import monotonic, sleep
from unittest.mock import Mock

import pytest
from websockets.datastructures import Headers
from websockets.exceptions import InvalidStatus
from websockets.http11 import Response

from wispernext.application.controller import DictationController
from wispernext.application.delivery import (
    AutoPasteService,
    ClipboardDeliveryResult,
    ClipboardDeliveryService,
    ClipboardDeliveryStatus,
    FocusContext,
    PastePort,
)
from wispernext.application.live_dictation import LiveDictation, LiveStatus
from wispernext.audio.backend import FrameCallback
from wispernext.audio.catalog import MicrophoneCatalogService
from wispernext.audio.devices import ConnectionKind, InputDevice
from wispernext.audio.session import AudioSessionService
from wispernext.domain import ApplicationState, ApplicationStateMachine, ErrorCode
from wispernext.infrastructure.config import (
    JsonSettingsStore,
    LanguageCode,
    Settings,
    TranscriptionProvider,
)
from wispernext.infrastructure.secrets import SecretValue
from wispernext.infrastructure.soniox_credentials import SONIOX_CREDENTIAL_TARGET, get_soniox_key
from wispernext.soniox import stream as transport
from wispernext.soniox.stream import SonioxStream

DEVICE = InputDevice(2, "test-usb", "Test mic", "WASAPI", 48_000, 1, ConnectionKind.USB)
PCM = array("f", [0.25, -0.25] * 960).tobytes()


def response(*tokens: tuple[str, bool], finished: bool = False) -> str:
    return json.dumps(
        {
            "tokens": [{"text": text, "is_final": final} for text, final in tokens],
            "finished": finished,
        }
    )


class FakeInput:
    def __init__(self, callback: FrameCallback) -> None:
        self.callback = callback
        self.closed = 0
        self.stopped = 0

    def start(self) -> None:
        pass

    def emit(self) -> bool:
        return self.callback(PCM, len(PCM) // 4, None)

    def stop(self) -> None:
        self.stopped += 1

    def close(self) -> None:
        self.closed += 1


class FakeBackend:
    def __init__(self) -> None:
        self.inputs: list[FakeInput] = []
        self.devices = (DEVICE,)

    def enumerate_input_devices(self) -> tuple[InputDevice, ...]:
        return self.devices

    def default_input_runtime_index(self) -> int:
        return DEVICE.runtime_index

    def create_input_stream(
        self, *, runtime_index: int, sample_rate: int, callback: FrameCallback
    ) -> FakeInput:
        assert (runtime_index, sample_rate) == (DEVICE.runtime_index, DEVICE.default_sample_rate)
        capture = FakeInput(callback)
        self.inputs.append(capture)
        return capture


class FakeSocket:
    def __init__(self, server_error: int | None = None) -> None:
        self.frames: list[str | bytes] = []
        self.responses: asyncio.Queue[str | Exception] = asyncio.Queue()
        self.blocks = 0
        self.server_error = server_error

    async def send(self, message: bytes | str) -> None:
        self.frames.append(message)
        if isinstance(message, bytes):
            self.blocks += 1
            if self.blocks == 1:
                self.responses.put_nowait(response(("Віта", False)))
            elif self.blocks == 2:
                self.responses.put_nowait(response(("Вітаю", False)))
            elif self.blocks == 3:
                self.responses.put_nowait(response(("Вітаю", True), (" дру", False)))
            elif self.blocks == 4:
                self.responses.put_nowait(OSError("connection dropped"))
        elif message == "":
            self.responses.put_nowait(response((" друже", True), ("<end>", True)))
            self.responses.put_nowait(response(("!", True), finished=True))
        elif self.server_error is not None:
            self.responses.put_nowait(
                json.dumps(
                    {"error_code": self.server_error, "error_message": "PRIVATE_SERVER_DETAILS"}
                )
            )

    async def recv(self) -> str:
        value = await self.responses.get()
        if isinstance(value, Exception):
            raise value
        return value


class FakeServer:
    def __init__(self) -> None:
        self.sockets: list[FakeSocket] = []
        self.connecting = 0
        self.cleaned = 0
        self.block_handshake = False
        self.handshake_error: int | None = None
        self.server_error: int | None = None

    @asynccontextmanager
    async def connect(self, key: SecretValue):
        assert key.reveal() == "test-key"
        self.connecting += 1
        try:
            if self.block_handshake:
                await asyncio.Future()
            if self.handshake_error:
                raise InvalidStatus(Response(self.handshake_error, "Bad key", Headers()))
            socket = FakeSocket(server_error=self.server_error)
            self.sockets.append(socket)
            yield socket
        finally:
            self.cleaned += 1


def wait_for(predicate, timeout: float = 3):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        value = predicate()
        if value:
            return value
        sleep(0.005)
    pytest.fail("The expected live dictation state did not arrive")


@pytest.fixture
def live_ports():
    delivery = Mock(spec=ClipboardDeliveryService)
    delivery.deliver.return_value = ClipboardDeliveryResult(
        ClipboardDeliveryStatus.VERIFIED, 1, False
    )
    focus = Mock(spec=PastePort)
    focus.current_focus.return_value = FocusContext(10, 20, 30)
    focus.paste_once.return_value = True
    notices: list[str] = []
    return delivery, focus, notices


@pytest.fixture
def live(tmp_path, request, live_ports):
    auto_paste = getattr(request, "param", False)
    delivery, focus, notices = live_ports
    backend = FakeBackend()
    server = FakeServer()
    key = [SecretValue("test-key")]
    app_state = ApplicationStateMachine()
    catalog = MicrophoneCatalogService(backend)
    audio = AudioSessionService(backend)
    batch, formatter = Mock(), Mock()
    controller = DictationController(
        state_machine=app_state,
        microphone_catalog=catalog,
        audio_session=audio,
        transcription=batch,
        text_processing=formatter,
        clipboard_delivery=delivery,
        auto_paste=AutoPasteService(focus, wisper_process_id=999),
        focus_port=focus,
        settings_store=JsonSettingsStore(tmp_path / "settings.json"),
        initial_settings=Settings(
            transcription_provider=TranscriptionProvider.SONIOX_LIVE,
            input_language=LanguageCode.ENGLISH,
            output_language=LanguageCode.GERMAN,
            safe_formatting=True,
            auto_paste=auto_paste,
        ),
        state_listener=lambda _: None,
        notice_listener=notices.append,
        ui_dispatcher=lambda callback: callback(),
        live_dictation=LiveDictation(catalog, audio, lambda: key[0], SonioxStream(server.connect)),
    )
    controller.start()
    wait_for(lambda: app_state.snapshot().state is ApplicationState.IDLE)

    def view(**fields):
        current = controller.live_snapshot()
        if current is None:
            return None
        snapshot = current[1]
        return (
            snapshot
            if all(getattr(snapshot, name) == val for name, val in fields.items())
            else None
        )

    try:
        yield controller, backend, server, key, view
    finally:
        controller.close()
        assert all(mic.stopped == mic.closed == 1 for mic in backend.inputs)
        assert server.connecting == server.cleaned
        assert batch.mock_calls == formatter.mock_calls == []
        if not auto_paste:
            delivery.deliver.assert_not_called()
            focus.paste_once.assert_not_called()


def test_revises_text_before_stop_and_keeps_final_token_once(live) -> None:
    controller, backend, server, _, view = live
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.RECORDING))
    capture = backend.inputs[0]
    assert capture.emit()
    wait_for(lambda: view(pending="Віта"))
    assert capture.emit()
    wait_for(lambda: view(pending="Вітаю"))
    assert capture.emit()
    wait_for(lambda: view(confirmed="Вітаю", pending=" дру"))
    socket = server.sockets[0]
    assert "" not in socket.frames
    assert json.loads(socket.frames[0]) == {
        "model": "stt-rt-v6",
        "audio_format": "pcm_f32le",
        "sample_rate": 48_000,
        "num_channels": 1,
        "language_hints": ["uk"],
        "language_hints_strict": True,
        "enable_endpoint_detection": True,
    }
    assert socket.frames[1:] == [PCM, PCM, PCM]

    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.COMPLETE, confirmed="Вітаю друже!", pending=""))
    assert socket.frames[-1] == ""
    assert not capture.emit()
    controller.toggle_recording()
    wait_for(lambda: len(server.sockets) == 2 and view(status=LiveStatus.RECORDING, confirmed=""))
    assert backend.inputs[1].emit()
    wait_for(lambda: view(pending="Віта"))
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.COMPLETE))


@pytest.mark.parametrize("live", [True], indirect=True)
@pytest.mark.parametrize("target_changed", [False, True])
def test_auto_pastes_final_text_once_after_stop(live, live_ports, target_changed) -> None:
    controller, backend, _, _, view = live
    delivery, focus, notices = live_ports
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.RECORDING))
    for _ in range(3):
        assert backend.inputs[0].emit()
    wait_for(lambda: view(confirmed="Вітаю", pending=" дру"))
    delivery.deliver.assert_not_called()
    focus.paste_once.assert_not_called()

    if target_changed:
        focus.current_focus.return_value = FocusContext(11, 20, 30)
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.COMPLETE, confirmed="Вітаю друже!"))

    assert view(pasted=not target_changed) is not None
    delivery.deliver.assert_called_once_with("Вітаю друже!")
    if target_changed:
        focus.paste_once.assert_not_called()
        assert notices == ["notice.paste.target_changed"]
    else:
        focus.paste_once.assert_called_once_with(10)
        assert notices == []


@pytest.mark.parametrize("live", [True], indirect=True)
def test_clipboard_failure_leaves_confirmed_text_for_copy(live, live_ports) -> None:
    controller, backend, _, _, view = live
    delivery, focus, _ = live_ports
    delivery.deliver.return_value = ClipboardDeliveryResult(
        ClipboardDeliveryStatus.CLIPBOARD_UNAVAILABLE, 0, False
    )
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.RECORDING))
    for _ in range(3):
        assert backend.inputs[0].emit()
    wait_for(lambda: view(confirmed="Вітаю", pending=" дру"))
    controller.toggle_recording()
    result = wait_for(lambda: view(status=LiveStatus.ERROR, confirmed="Вітаю друже!"))

    assert result.error.code is ErrorCode.DELIVERY_FAILED
    focus.paste_once.assert_not_called()


def test_stop_cancels_handshake_and_can_start_again(live) -> None:
    controller, backend, server, _, view = live
    server.block_handshake = True
    controller.toggle_recording()
    wait_for(lambda: server.connecting == 1)
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.CANCELLED))
    assert server.cleaned == 1
    assert backend.inputs[0].closed == 1
    assert server.sockets == []
    server.block_handshake = False
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.RECORDING))
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.COMPLETE))


@pytest.mark.parametrize("live", [True], indirect=True)
def test_disconnect_keeps_only_confirmed_text(live, live_ports) -> None:
    controller, backend, _, _, view = live
    delivery, focus, _ = live_ports
    controller.toggle_recording()
    wait_for(lambda: view(status=LiveStatus.RECORDING))
    capture = backend.inputs[0]
    for _ in range(3):
        assert capture.emit()
    wait_for(lambda: view(confirmed="Вітаю", pending=" дру"))
    assert capture.emit()
    wait_for(lambda: view(status=LiveStatus.ERROR, confirmed="Вітаю", pending=""))
    assert capture.closed == 1
    delivery.deliver.assert_not_called()
    focus.paste_once.assert_not_called()


@pytest.mark.parametrize("fail_at", ["handshake", "response"])
def test_invalid_key_safe_error(live, fail_at) -> None:
    controller, _, server, _, view = live
    if fail_at == "handshake":
        server.handshake_error = 401
    else:
        server.server_error = 403
    controller.toggle_recording()
    result = wait_for(lambda: view(status=LiveStatus.ERROR))
    assert "ключ" in result.error.user_message
    assert "PRIVATE_SERVER_DETAILS" not in result.error.user_message


def test_missing_key_and_missing_microphone_do_not_connect(live) -> None:
    controller, backend, server, key, view = live
    backend.devices = ()
    controller.toggle_recording()
    result = wait_for(lambda: view(status=LiveStatus.ERROR))
    assert result.error.code is ErrorCode.NO_DEVICE
    controller.toggle_recording()  # Acknowledge the recoverable error.
    key[0] = None
    controller.toggle_recording()
    result = wait_for(lambda: view(status=LiveStatus.ERROR))
    assert "SONIOX_API_KEY" in result.error.user_message
    assert backend.inputs == []
    assert server.connecting == 0


def test_queue_overflow_stops_instead_of_skipping_audio(live) -> None:
    controller, backend, server, _, view = live
    server.block_handshake = True
    controller.toggle_recording()
    wait_for(lambda: server.connecting == 1)
    capture = backend.inputs[0]
    for _ in range(256):
        assert capture.emit()
    assert not capture.emit()
    result = wait_for(lambda: view(status=LiveStatus.ERROR))
    assert result.error.code is ErrorCode.STREAM_ERROR


def test_socket_uses_direct_wss_and_bearer_header(monkeypatch) -> None:
    connect = Mock()
    monkeypatch.setattr(transport, "_DirectConnection", connect)
    assert transport.open_soniox_socket(SecretValue("fake-key")) is connect.return_value
    assert connect.call_args.args == ("wss://stt-rt.soniox.com/transcribe-websocket",)
    options = connect.call_args.kwargs
    assert options["additional_headers"] == {"Authorization": "Bearer fake-key"}
    assert options["proxy"] is None
    assert options["open_timeout"] and options["close_timeout"]


def test_soniox_key_prefers_credential_manager() -> None:
    store = Mock()
    store.read.return_value = "stored-key".encode("utf-16-le")
    assert get_soniox_key(store, {"SONIOX_API_KEY": "env-key"}).reveal() == "stored-key"
    store.read.assert_called_once_with(SONIOX_CREDENTIAL_TARGET)
    store.read.return_value = None
    assert get_soniox_key(store, {"SONIOX_API_KEY": "env-key"}).reveal() == "env-key"
    assert get_soniox_key(None, {}) is None
