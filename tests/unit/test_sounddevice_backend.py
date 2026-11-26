from typing import Any

import pytest

from wispernext.audio.backend import SoundDeviceBackend
from wispernext.audio.portaudio_runtime import PortAudioRuntime


@pytest.fixture(autouse=True)
def no_native_runtime_restart(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sounddevice._terminate", lambda: None)
    monkeypatch.setattr("sounddevice._initialize", lambda: None)


def test_default_input_index_is_read_without_opening_a_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sounddevice.default.device", (1, 8))
    monkeypatch.setattr(
        "sounddevice.query_hostapis",
        lambda: (
            {"name": "MME", "default_input_device": 1},
            {"name": "Windows WASAPI", "default_input_device": 5},
        ),
    )

    assert SoundDeviceBackend().default_input_runtime_index() == 5


def test_enumeration_reads_metadata_and_opens_zero_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stream_calls = 0

    def forbidden_stream(**_kwargs: Any) -> None:
        nonlocal stream_calls
        stream_calls += 1

    monkeypatch.setattr(
        "wispernext.audio.backend.sounddevice.query_hostapis",
        lambda: ({"name": "Windows WASAPI"},),
    )
    monkeypatch.setattr(
        "wispernext.audio.backend.sounddevice.query_devices",
        lambda: (
            {
                "name": "USB Mic",
                "hostapi": 0,
                "max_input_channels": 1,
                "default_samplerate": 48_000.0,
            },
            {
                "name": "Speakers",
                "hostapi": 0,
                "max_input_channels": 0,
                "default_samplerate": 48_000.0,
            },
        ),
    )
    monkeypatch.setattr("wispernext.audio.backend.sounddevice.RawInputStream", forbidden_stream)

    devices = SoundDeviceBackend().enumerate_input_devices()

    assert len(devices) == 1
    assert devices[0].runtime_index == 0
    assert devices[0].host_api == "Windows WASAPI"
    assert stream_calls == 0


def test_only_active_wasapi_inputs_appear_and_hotplug_is_refreshed(monkeypatch) -> None:
    generation = [0]
    monkeypatch.setattr(
        "sounddevice._initialize", lambda: generation.__setitem__(0, generation[0] + 1)
    )
    monkeypatch.setattr(
        "sounddevice.query_hostapis",
        lambda: (
            {"name": "MME"},
            {"name": "Windows WASAPI"},
            {"name": "Windows WDM-KS"},
        ),
    )

    def devices():
        return tuple(
            {
                "name": name,
                "hostapi": api,
                "max_input_channels": inputs,
                "default_samplerate": 48000.0,
            }
            for name, api, inputs in (
                ("Same Mic", 0, 1),
                ("Same Mic", 1, 1),
                ("Disconnected Headset", 2, 1),
                ("Speaker", 1, 0),
                *(([("New USB Mic", 1, 1)]) if generation[0] > 1 else []),
            )
        )

    monkeypatch.setattr("sounddevice.query_devices", devices)
    backend = SoundDeviceBackend(PortAudioRuntime())
    assert [d.name for d in backend.enumerate_input_devices()] == ["Same Mic"]
    assert [d.name for d in backend.enumerate_input_devices()] == ["Same Mic", "New USB Mic"]


def test_no_wasapi_default_never_uses_a_legacy_default(monkeypatch) -> None:
    monkeypatch.setattr(
        "sounddevice.query_hostapis",
        lambda: (
            {"name": "MME", "default_input_device": 1},
            {"name": "Windows WASAPI", "default_input_device": -1},
        ),
    )
    assert SoundDeviceBackend().default_input_runtime_index() is None
