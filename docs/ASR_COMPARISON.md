# Paired Ukrainian recognition evaluation with Groq and ElevenLabs

## Goal and scope

Compare Scribe v3 and WisperNext's Groq Whisper `whisper-large-v3` using the
same audio bytes. Evaluation uses the raw recognition output. Whisper keeps
WisperNext's Ukrainian prompt and segment filtering. The Scribe evaluation uses
`no_verbatim=false`. Regular desktop dictation uses `no_verbatim=true` to clean
hesitations and false starts, so its output has different evaluation conditions.
[Desktop ElevenLabs settings](ELEVENLABS.md)

## Prepare the dataset

1. Create an ElevenLabs key with Speech to Text access. Save it through
   **Settings → API keys…**. The evaluation uses `WisperNext/ElevenLabsApiKey`
   or the process variables `WISPER_ELEVENLABS_API_KEY` or `ELEVENLABS_API_KEY`.
   It reads Groq credentials from the configured WisperNext store.
2. Prepare three to five recordings of 20–60 seconds each. Include conversation,
   names and numbers, technical vocabulary, and quiet or distant speech. Use audio
   you may send to both providers. Files must be mono PCM16 WAV at 16 kHz or higher.
3. For each file, write a verified UTF-8 reference transcript. Keep the samples
   and references outside the Git repository.

For example, create a folder named `WisperNext-ASR-test` in your Documents directory:

```text
manifest.json
normal.wav
normal.txt
numbers.wav
numbers.txt
```

`manifest.json` contains:

```json
[
  {"id": "normal", "audio": "normal.wav", "reference": "normal.txt"},
  {"id": "numbers", "audio": "numbers.wav", "reference": "numbers.txt"}
]
```

## Run the evaluation

First, validate the files, duration, and expected cost without calling the APIs.

```powershell
$manifest = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'WisperNext-ASR-test\manifest.json'
.\.venv\Scripts\python.exe .\scripts\compare_ukrainian_asr.py $manifest
```

After reviewing the preflight, this sends the selected recordings to both services:

```powershell
.\.venv\Scripts\python.exe .\scripts\compare_ukrainian_asr.py $manifest --run
```

The limit is ten recordings and 600 seconds of audio in total, with at most
20 requests. The run stops on the first failure and does not retry. The November
26, 2026 estimate for ten minutes was about $0.052 for both providers, before
taxes. Actual charges depend on the accounts' plans and quotas.
Use `--max-audio-seconds 120` for a smaller trial. Scribe add-ons are disabled.

## Interpret the results and protect the data

If basic authentication succeeds but transcription returns HTTP 401 with
`missing_permissions` for `speech_to_text`, grant Speech to Text access
to that key. The ElevenLabs MCP integration has separate credentials.

The console shows metrics and error types. The reference and complete outputs
are saved locally in `%LOCALAPPDATA%\WisperNext\asr-evaluation\<run>\results.json`.
The evaluation results stay outside Git and normal diagnostics. The audio is
not copied to the results directory. Each pair uses a SHA-256 hash to identify
the same input bytes.

Word error rate uses a manually verified reference, with lower values indicating
fewer word errors. Normalization ignores case, punctuation, and apostrophe
variants, while preserving digits and Ukrainian letters. Numbers written as
digits or words can change WER without changing meaning. Review negation, names,
numbers, omissions, hallucinated words, punctuation, and latency separately.
Timing includes the upload and the full request.

ElevenLabs enables provider-side logging by default. Disabling it with
`enable_logging=false` requires Enterprise. Start with a sample you are
comfortable sending to both providers.

The first live paired test used one 90.84-second recording on November 26, 2026.
The owner verified that Scribe preserved the meaning of an excerpt where
Whisper introduced a false negation. There is no complete verified reference
for that sample. See the [anonymized results](ELEVENLABS.md).

## References

- [Scribe API](https://elevenlabs.io/docs/api-reference/speech-to-text/convert)
- [ElevenAPI pricing](https://elevenlabs.io/pricing/api)
- [Groq speech-to-text](https://console.groq.com/docs/speech-to-text)
