"""Audio backend protocols and the PortAudio/sounddevice adapter."""

from collections.abc import Callable
from typing import Any, Protocol

import sounddevice  # type: ignore[import-untyped]

from wispernext.audio.backend_types import InputStream as InputStream
from wispernext.audio.devices import InputDevice, build_stable_id, infer_connection_kind
from wispernext.audio.portaudio_runtime import PortAudioRuntime, shared_runtime

FrameCallback = Callable[[bytes, int, str | None], bool]


class AudioBackend(Protocol):
    def enumerate_input_devices(self) -> tuple[InputDevice, ...]: ...
    def default_input_runtime_index(self) -> int | None: ...

    def create_input_stream(
        self,
        *,
        runtime_index: int,
        sample_rate: int,
        callback: FrameCallback,
    ) -> InputStream: ...


class SoundDeviceBackend:
    """PortAudio adapter that never requests audio-configuration mutation."""

    def __init__(self, runtime: PortAudioRuntime | None = None) -> None:
        self._runtime = runtime if runtime is not None else shared_runtime

    def enumerate_input_devices(self) -> tuple[InputDevice, ...]:
        """Read metadata only; this method creates zero streams."""
        self._runtime.refresh()
        host_apis: Any = sounddevice.query_hostapis()
        devices: Any = sounddevice.query_devices()
        results: list[InputDevice] = []
        for index, metadata in enumerate(devices):
            channels = int(metadata["max_input_channels"])
            if channels <= 0:
                continue
            name = str(metadata["name"])
            host_api = str(host_apis[int(metadata["hostapi"])]["name"])
            # WASAPI enumerates active Windows endpoints. MME/DirectSound duplicate
            # them; WDM-KS can expose disconnected driver pins and old Bluetooth inputs.
            if host_api != "Windows WASAPI":
                continue
            sample_rate = round(float(metadata["default_samplerate"]))
            results.append(
                InputDevice(
                    runtime_index=index,
                    stable_id=build_stable_id(name, host_api, sample_rate, channels),
                    name=name,
                    host_api=host_api,
                    default_sample_rate=sample_rate,
                    max_input_channels=channels,
                    connection_kind=infer_connection_kind(name),
                )
            )
        return tuple(results)

    def default_input_runtime_index(self) -> int | None:
        """Use the WASAPI default, whose index belongs to the filtered catalog."""
        host_apis: Any = sounddevice.query_hostapis()
        for host_api in host_apis:
            if host_api["name"] == "Windows WASAPI":
                index = int(host_api["default_input_device"])
                return index if index >= 0 else None
        return None

    def create_input_stream(
        self,
        *,
        runtime_index: int,
        sample_rate: int,
        callback: FrameCallback,
    ) -> InputStream:
        def on_frame(indata: Any, frames: int, _time: Any, status: Any) -> None:
            keep_running = callback(bytes(indata), frames, str(status) if status else None)
            if not keep_running:
                raise sounddevice.CallbackStop

        return self._runtime.open_stream(
            lambda: sounddevice.RawInputStream(
                samplerate=sample_rate,
                blocksize=0,
                device=runtime_index,
                channels=1,
                dtype="float32",
                callback=on_frame,
            )
        )
