# Architecture

## High-level flow

```text
Floating Button / Global Hotkey
              |
              v
Application Controller + State Machine
              |
              v
Audio Session Service
              |
              v
Transcription Router → Groq Whisper / AssemblyAI Universal-2 / ElevenLabs Scribe
              |
              v
Optional Groq Text Formatter / Translator
              |
              v
Clipboard Delivery + Optional Safe Auto-paste
```

Settings provide the selected microphone, allowed hotkey, input language, output language, auto-paste preference, and secret lookup configuration.
Schema 7 persists `transcription_provider` separately from the Groq transcription model.
Older settings migrate to Groq while preserving preferences. An active recording freezes
its provider and other settings; changes take effect on the next recording.

## Component boundaries

### UI

- Renders immutable state.
- Sends user intents only.
- Owns no audio stream, Groq client, clipboard operation, or business state.
- The floating button is a non-activating Windows tool window where feasible.

### Application controller

- Owns the authoritative state machine.
- Rejects duplicate or invalid transitions.
- Coordinates audio, Groq, and delivery.
- Never performs blocking work on the Qt thread.

### Audio session service

- Sole owner of capture stream creation and closure.
- Enumerates metadata without probe recordings.
- Resolves the stable selected device identity.
- Opens exactly one selected endpoint per recording.
- Never changes Windows audio configuration.
- Windows device metadata comes only from WASAPI active endpoints; MME, DirectSound
  aliases and WDM-KS driver pins do not become microphone choices.
- Refresh rebuilds PortAudio's cached snapshot while idle. A process-wide stream lease
  forbids reinitialization until the owned input stream has closed successfully.
- The system-default index comes from WASAPI, matching the filtered catalog. Legacy
  manual IDs are never guessed or silently replaced with another microphone.

### Groq client

- Transcribes valid audio.
- Optionally formats punctuation or translates.
- Uses bounded timeouts and typed errors.
- Never logs API keys, audio, or dictated text.

### Transcription routing and audio clients

- `application/transcription_routing.py` selects one validated transcription service.
- Each service receives its own lazy secret getter; no keys are read before valid audio.
- ElevenLabs fixes the model to `scribe_v3`; the Groq model preference is preserved.
- `elevenlabs/transcription.py` uses the existing httpx dependency, bounded timeouts,
  no redirects, and no automatic retries. No cross-provider fallback occurs.
- Groq text formatting/translation is a separate stage regardless of the audio provider.
- AssemblyAI pins Universal-2, uses the EU endpoint, bounded asynchronous polling and
  best-effort remote deletion. Its key is separate and loaded only for selected valid audio.
- See [AssemblyAI setup and privacy limits](ASSEMBLYAI.md).
- Audio and text stay out of diagnostics; raw paired evaluation artifacts stay outside Git.

### Delivery service

- Copies text to clipboard.
- Reads it back to verify success.
- Auto-pastes only when enabled and the delivery context is considered safe.
- Does not erase the previous clipboard on failure.

## Dependency direction

```text
UI / Windows adapters / Groq, AssemblyAI and ElevenLabs adapters / storage
                    |
                    v
             application services
                    |
                    v
                 domain models
```

Domain and application code must not depend directly on PySide6, PortAudio/sounddevice, Groq SDK internals, or Win32 APIs.

## Proposed package structure

```text
src/wispernext/
  application/
  audio/
  groq/
  elevenlabs/
  evaluation/
  infrastructure/
  platform/windows/
  ui/
```

Do not split this into more modules unless a real responsibility boundary appears.
