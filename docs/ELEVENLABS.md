# ElevenLabs Scribe in WisperNext

## Switch the recognition provider

1. Open **Settings → Microphone → Speech recognition**, select **ElevenLabs Scribe**
   or **Groq Whisper**, and click **Save**.
2. For Ukrainian dictation choose **I speak → Ukrainian** and
   **Final text → Same as spoken language**. Choose English as the final language
   if you want translation.

WisperNext sends audio to the selected recognition provider. The optional
formatting and translation stage uses Groq. A recording keeps the settings
it started with, and new selections apply to the next recording. WisperNext
preserves the provider between launches and reports failures against that provider.

## Cleanup of spoken disfluencies

The desktop app sets Scribe's `no_verbatim=true`, which removes hesitation sounds
and false starts. Enabling this behavior does not require a separate permission
or a new ElevenLabs key.

With safe formatting enabled, the existing Groq stage can also clean accidental
Ukrainian restarts and stretched pronouns. Validation limits these changes and
protects negation, uncertainty, meaningful emphasis, and exact quotes.
Translation follows the same plain personal style. English prose is checked
for unnecessary long dashes, with exceptions for quotes, code, links, and ranges.
One corrective request may be made within the existing two-attempt limit.

The app may still retain some hesitations. Ukrainian speech in this configuration
requires manual evaluation. The paired evaluation tool uses `no_verbatim=false`
to retain the original experiment conditions. [ElevenLabs API parameter](https://elevenlabs.io/docs/api-reference/speech-to-text/convert)

## Key and permissions

1. Create or edit an [ElevenLabs API key](https://elevenlabs.io/app/api/api-keys).
2. Keep **Restrict Key** enabled and set **Speech to Text → Access**. You can
   set a credit limit for the key.
3. In WisperNext, open **Settings → API keys…**, choose **ElevenLabs Scribe**,
   and save the key. An existing `WisperNext/ElevenLabsApiKey` is picked up
   automatically. [Provider key management](WINDOWS_GUIDE.md)

The optional process environment variables are `WISPER_ELEVENLABS_API_KEY`
and `ELEVENLABS_API_KEY`. Windows Credential Manager takes precedence.
`.env.example` and an ElevenLabs MCP authorization are separate from the runtime
credential. Formatting and translation require a configured Groq key.

## Troubleshooting

- **Missing key** — save it in **Settings → API keys** under the same Windows account.
- **`missing_permissions` / `speech_to_text`** — give the existing key
  **Speech to Text → Access**. This API error can appear as HTTP 401.
- **Rejected key** — check expiration and the saved credential.
- **Quota, timeout, or outage** — check the provider account and retry, or select
  Groq Whisper manually.

WisperNext shows a tray notification and a floating-button tooltip on error.
The tooltip stays until the next recording. Messages omit raw provider responses
and secrets.

## November 26, 2026 check

The two providers received the same bytes from one 90.84-second Ukrainian
recording. The results were compared before any formatting or translation.

| Provider and model | Full request time | Normalized words |
| --- | ---: | ---: |
| Groq / `whisper-large-v3` | 2.875 s | 128 |
| ElevenLabs / `scribe_v3` | 3.908 s | 130 |

The owner verified one excerpt where Whisper introduced a false negation and
Scribe preserved the intended meaning. Groq returned faster in this paired run.
Without a complete verified reference, overall WER and performance on other
recordings remain unknown. Personal audio, excerpts, and transcripts are kept
outside Git. [Paired evaluation tool](ASR_COMPARISON.md)

## Billing and data handling

ElevenLabs may charge for audio duration according to the plan. WisperNext sends
one recognition request per recording, with no automatic Scribe retries,
keyterms, or transcript editing. [ElevenAPI pricing](https://elevenlabs.io/pricing/api)

The selected provider receives audio. When formatting or translation is enabled,
Groq also receives the transcript. Normal diagnostics omit audio, transcripts,
and keys. ElevenLabs enables provider-side logging by default. Setting
`enable_logging=false` requires Enterprise. [API reference](https://elevenlabs.io/docs/api-reference/speech-to-text/convert)
