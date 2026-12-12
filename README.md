# WisperNext

Free voice typing and speech-to-text for Windows, with optional translation.

WisperNext is open source. It works with Groq's Free Plan for speech
recognition, formatting, and translation, subject to [Groq's usage limits](https://console.groq.com/docs/rate-limits).
You can choose AssemblyAI Universal-2 or ElevenLabs Scribe for recognition while keeping optional
formatting and translation on Groq. Soniox Live streams Ukrainian audio directly to Soniox and
shows text during recording. Each provider has its own key and usage terms.

Speak naturally and insert text where you're working. Keep the original language
or translate into one of 16 supported languages. Use it for messages, emails,
and other text you would otherwise type.

![Choose a language, start and stop recording with your shortcut or the microphone button, and receive text in the original language or a translation.](docs/assets/wispernext-workflow.png)

## Quick-start video

[![WisperNext quick-start video preview: choose one of four speech recognition providers](docs/assets/wispernext-quick-start-preview.png)](docs/assets/wispernext-quick-start.mp4)

[Watch or download the 47-second video](docs/assets/wispernext-quick-start.mp4).
It shows the English interface, provider selection, and how to save, replace, or delete an API key.
The Soniox dictation sequence is simulated and uses no live microphone recording.
For provider-specific setup, see the [Windows guide](docs/WINDOWS_GUIDE.md).

## Example

| You say | Mode | Example result |
|---|---|---|
| hi can you call me tomorrow at ten | English dictation | Hi, can you call me tomorrow at ten? |
| hi can you call me tomorrow at ten | Translate to German | Hallo, kannst du mich morgen um zehn anrufen? |

These examples illustrate the two modes. Results depend on speech recognition and translation.

## Use it

1. In Settings, choose the spoken language or automatic detection. Set the final
   text language to `Same as spoken language` or a translation language.
2. Place the cursor in a text field. Press your shortcut or click the floating microphone
   button, then speak. Press it again to stop.
3. Paste the result, or enable automatic paste to insert it into the active field.

For streaming Ukrainian dictation, see [Soniox live mode](docs/SONIOX.md).

Right-click the button or use the tray icon to open Settings. The default shortcut
is `F8`; you can change it in Settings. The microphone button also starts and stops recording.

## Features

- Dictation and translation in 16 languages.
- Choose Groq Whisper, AssemblyAI Universal-2, ElevenLabs Scribe, or Soniox Live in Settings.
- Manage the four provider keys under **Settings → API keys** using Windows Credential Manager.
- Optional formatting for punctuation, capitalization, and paragraphs.
- Spoken hesitation cleanup and plain personal phrasing, with preserved meaning and emphasis.
- A floating microphone button, a configurable global hotkey, and optional automatic paste.
- Automatic or manual microphone selection.
- Active Windows WASAPI inputs only, without duplicate legacy audio interfaces.
- English, Ukrainian, and Russian interface languages.

Formatting is designed to keep your wording and tone. If optional processing fails
validation, WisperNext keeps the original transcript.
If translation fails, the original stays in the clipboard, automatic paste is skipped,
and a warning is shown. The floating button keeps the warning until the next recording.
When optional formatting or translation runs, it is also instructed not to add
stock AI, marketing, or bureaucratic phrasing. This does not rewrite expressions
you actually spoke or guarantee that every recognition error will be corrected.
Desktop ElevenLabs dictation enables Scribe's non-verbatim cleanup for fillers and
false starts. Groq formatting can also clean narrowly defined Ukrainian restarts and
drawn-out pronouns. English output avoids sentence em/en dashes while protecting
quotes, code, links and numeric ranges. These controls improve presentation; they
do not guarantee a particular style or semantic accuracy on every recording.

## Install

You need Windows 10 or 11, 64-bit Python 3.12 or 3.13, Git, and an API key
for the provider you choose. Windows 11 is the tested platform.
A production installer is not available yet.

[Windows installation](docs/INSTALL_WINDOWS.md) ·
[Launch, provider keys, and recovery](docs/WINDOWS_GUIDE.md)

See [ElevenLabs setup and evaluation](docs/ELEVENLABS.md),
[AssemblyAI EU configuration](docs/ASSEMBLYAI.md), and [Soniox live mode](docs/SONIOX.md).

## Data and privacy

WisperNext needs an internet connection. Audio is sent to the selected recognition
provider (Groq, AssemblyAI or ElevenLabs); optional formatting and translation send the transcript
to Groq. API keys are stored separately in Windows Credential Manager. Diagnostic logs exclude dictated text,
audio, clipboard contents, and API keys.
Private comparison recordings, reference texts and transcripts are kept outside Git.
Published comparison notes contain only sanitized findings, with no personal quotes.

## Feedback and development

For an opt-in Ukrainian recognition comparison with ElevenLabs Scribe, see
[the ASR evaluation guide](docs/ASR_COMPARISON.md). This standalone tool compares
the same audio through both providers without changing desktop settings.

[Open an issue](https://github.com/teremno/WisperNext/issues) for bugs or feature requests,
or contact [S.O.V (@sovpoker)](https://x.com/sovpoker).
See [CONTRIBUTING.md](CONTRIBUTING.md) to work on the code.

Created by Oleksandr Smuryhin in collaboration with OpenAI Codex.
Licensed under the [MIT License](LICENSE).
