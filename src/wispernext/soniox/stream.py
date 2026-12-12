"""Direct Soniox WSS transport and incremental response handling."""

import asyncio
import json
import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from queue import Empty, Queue
from threading import Event
from typing import Protocol

from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus, WebSocketException

from wispernext.domain.errors import AppError, ErrorCode
from wispernext.infrastructure.secrets import SecretValue

SONIOX_URL = "wss://stt-rt.soniox.com/transcribe-websocket"
_POLL_SECONDS = 0.02
# Wire-level debug messages can include Authorization headers, audio and transcripts.
_WIRE_LOGGER = logging.Logger("wispernext.soniox.wire", logging.CRITICAL + 1)


class SonioxStreamError(RuntimeError):
    """Carry a safe user message without server payloads or credentials."""

    def __init__(self, message: str, code: ErrorCode = ErrorCode.PROVIDER_UNAVAILABLE) -> None:
        super().__init__(message)
        self.error = AppError(code, message, True)


class Socket(Protocol):
    async def send(self, message: str | bytes, /) -> None: ...
    async def recv(self) -> str | bytes: ...


SocketFactory = Callable[[SecretValue], AbstractAsyncContextManager[Socket]]


class _DirectConnection(connect):
    def process_redirect(self, exc: Exception) -> Exception | str:
        # Keep the Bearer token on the configured Soniox origin.
        return exc


def open_soniox_socket(key: SecretValue) -> AbstractAsyncContextManager[Socket]:
    return _DirectConnection(
        SONIOX_URL,
        additional_headers={"Authorization": f"Bearer {key.reveal()}"},
        proxy=None,
        open_timeout=5,
        close_timeout=1,
        ping_interval=10,
        ping_timeout=5,
        max_size=512 * 1024,
        max_queue=8,
        logger=_WIRE_LOGGER,
    )


class Transcript:
    """Append Soniox's once-only final tokens and replace the speculative tail."""

    def __init__(self) -> None:
        self.confirmed = ""
        self.pending = ""

    def receive(self, message: str | bytes) -> bool:
        try:
            response = json.loads(message)
            if not isinstance(response, dict):
                raise ValueError
            code = response.get("error_code")
            if code is not None:
                raise _service_error(code)
            tokens = response.get("tokens")
            if not isinstance(tokens, list):
                raise ValueError
            confirmed: list[str] = []
            pending: list[str] = []
            for token in tokens:
                text, final = token["text"], token["is_final"]
                if not isinstance(text, str) or type(final) is not bool:
                    raise ValueError
                if text in {"<end>", "<fin>"}:
                    continue
                (confirmed if final else pending).append(text)
        except (ValueError, KeyError, TypeError):
            raise SonioxStreamError("Soniox надіслав некоректну відповідь.") from None
        self.confirmed += "".join(confirmed)
        finished = response.get("finished") is True
        self.pending = "" if finished else "".join(pending)
        return finished


class SonioxStream:
    """Read results while sending PCM, then wait for the last response after EOS."""

    def __init__(self, socket_factory: SocketFactory = open_soniox_socket) -> None:
        self._socket_factory = socket_factory

    async def run(
        self,
        *,
        key: SecretValue,
        sample_rate: int,
        frames: Queue[bytes],
        stop: Event,
        capture_failed: Event,
        stop_capture: Callable[[], None],
        connected: Callable[[], None],
        on_text: Callable[[Transcript], None],
    ) -> bool:
        """Return whether the stream completed, or False if stopped during connection."""
        ready = False

        async def exchange() -> bool:
            nonlocal ready
            async with self._socket_factory(key) as socket:
                if stop.is_set():
                    return False
                await _send(
                    socket,
                    json.dumps(
                        {
                            "model": "stt-rt-v6",
                            "audio_format": "pcm_f32le",
                            "sample_rate": sample_rate,
                            "num_channels": 1,
                            "language_hints": ["uk"],
                            "language_hints_strict": True,
                            "enable_endpoint_detection": True,
                        }
                    ),
                )
                ready = True
                connected()
                await self._exchange(socket, frames, stop, stop_capture, on_text)
                return True

        task = asyncio.create_task(exchange())
        loop = asyncio.get_running_loop()
        stop_deadline: float | None = None
        try:
            while not task.done() and not capture_failed.is_set():
                if stop.is_set():
                    if not ready:
                        stop_capture()
                        return False
                    if stop_deadline is None:
                        stop_deadline = loop.time() + 8
                    elif loop.time() >= stop_deadline:
                        raise TimeoutError
                await asyncio.wait((task,), timeout=_POLL_SECONDS)
            if capture_failed.is_set():
                raise SonioxStreamError(
                    "Мікрофон або черга Soniox втратили частину аудіо.", ErrorCode.STREAM_ERROR
                )
            return task.result()
        except InvalidStatus as exc:
            raise _service_error(exc.response.status_code) from None
        except TimeoutError:
            raise SonioxStreamError("Soniox не відповів вчасно.") from None
        except (OSError, WebSocketException):
            raise SonioxStreamError("З’єднання із Soniox перервано або недоступне.") from None
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    @staticmethod
    async def _exchange(
        socket: Socket,
        frames: Queue[bytes],
        stop: Event,
        stop_capture: Callable[[], None],
        on_text: Callable[[Transcript], None],
    ) -> None:
        end_sent = asyncio.Event()
        transcript = Transcript()

        async def read_responses() -> None:
            while True:
                finished = transcript.receive(await socket.recv())
                on_text(transcript)
                if finished:
                    if not end_sent.is_set():
                        raise SonioxStreamError("Soniox достроково завершив розпізнавання.")
                    return

        async def send_audio() -> None:
            loop = asyncio.get_running_loop()
            last_frame = loop.time()
            stopped = False
            while True:
                if stop.is_set() and not stopped:
                    stop_capture()
                    stopped = True
                try:
                    frame = frames.get_nowait()
                except Empty:
                    if stopped:
                        end_sent.set()
                        await _send(socket, "")
                        return
                    if loop.time() - last_frame > 4:
                        raise SonioxStreamError(
                            "Мікрофон не передав звук.", ErrorCode.NO_AUDIO_FRAMES
                        ) from None
                    await asyncio.sleep(_POLL_SECONDS)
                else:
                    await _send(socket, frame)
                    last_frame = loop.time()

        sender = asyncio.create_task(send_audio())
        receiver = asyncio.create_task(read_responses())
        try:
            done, _ = await asyncio.wait((sender, receiver), return_when=asyncio.FIRST_COMPLETED)
            if sender in done:
                sender.result()
                await asyncio.wait_for(receiver, timeout=5)
            else:
                receiver.result()
                await sender
        finally:
            sender.cancel()
            receiver.cancel()
            await asyncio.gather(sender, receiver, return_exceptions=True)


async def _send(socket: Socket, message: str | bytes) -> None:
    await asyncio.wait_for(socket.send(message), timeout=2)


def _service_error(code: object) -> SonioxStreamError:
    if code == 401:
        return SonioxStreamError(
            "Soniox відхилив ключ API. Перевірте або замініть його в налаштуваннях.",
            ErrorCode.PERMISSION_DENIED,
        )
    if code == 403:
        return SonioxStreamError(
            "Soniox: ключу потрібен дозвіл Speech-to-text, real-time.",
            ErrorCode.PERMISSION_DENIED,
        )
    if code == 402:
        message = "Soniox відхилив запит через оплату. Перевірте баланс акаунта."
    elif code == 429:
        message = "Досягнуто ліміту Soniox. Спробуйте пізніше."
    else:
        message = "Soniox відхилив запит на розпізнавання."
    return SonioxStreamError(message)
