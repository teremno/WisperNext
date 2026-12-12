# AssemblyAI in WisperNext

## Set up recognition

1. Create a key in the [AssemblyAI Dashboard](https://www.assemblyai.com/dashboard/api-keys).
   The account needs prerecorded transcription access and available quota or balance.
2. In WisperNext, open **Settings → API keys…**, choose **AssemblyAI Universal-2**, and
   save the key. Existing `WisperNext/AssemblyAIApiKey` records are picked up automatically.
3. Choose **AssemblyAI Universal-2** under **Settings → Microphone → Speech recognition**
   and click **Save**. For Ukrainian dictation, select **Ukrainian** as the spoken language.
   Choose the final text language separately if you want Groq to translate it.

WisperNext checks Windows Credential Manager before `WISPER_ASSEMBLYAI_API_KEY` and
`ASSEMBLYAI_API_KEY`. It accepts both UTF-16LE entries created in the Windows UI and
UTF-8 entries created by a script. Optional translation and formatting use a separate
Groq key. [Provider key management](WINDOWS_GUIDE.md)

## Recognition behavior

WisperNext sends the recording to AssemblyAI Universal-2 for recognition in the
spoken language, then optionally sends the transcript to Groq for formatting or
translation before clipboard delivery. The model is fixed to `universal-2` for
Ukrainian support. With automatic input language selected, WisperNext enables
`language_detection`. It sends no Whisper prompts.

Groq and ElevenLabs remain selectable. A failed request stays on the selected
provider. The default for new profiles is Groq, and existing choices are preserved.
The integration uses Groq for translation and style rules. It requests neither
AssemblyAI Speech Understanding translation nor paid analysis or diarization.

## Reliability and privacy

- Requests go to `https://api.eu.assemblyai.com`, with redirects disabled.
- WisperNext uploads the audio and creates the job once. It does not retry the billable POST requests.
- The result deadline is 120 seconds. Individual HTTP requests have separate timeouts.
- Status polling retries temporary 429, 502, 503, and 504 responses within a limit.
- WisperNext sends DELETE after a created job completes or fails. AssemblyAI documents that
  this also deletes the corresponding uploaded audio.
- A cleanup failure is logged without the key, text, or URL, and a successful transcript is kept.
  An unexpected exit or a lost create-job response can prevent cleanup. Retention can also be
  configured in the AssemblyAI dashboard.
- Normal dictation does not save audio or transcripts to disk.

## November 27, 2026 check

Universal-2 twice returned the same text for one private Ukrainian recording of
about 91 seconds. The full requests took approximately seven seconds. It preserved
the meaning in an owner-verified excerpt that the preceding Groq ASR run had
distorted. Some words differed from the confirmed Scribe output. With one sample
and no complete verified reference, the overall WER and relative accuracy are
unknown. Private excerpts were kept outside the repository.

The provider's published base rate at the time was $0.15 per audio hour for
Universal-2. The check did not verify individual rates or actual charges.
[Languages](https://www.assemblyai.com/docs/pre-recorded-audio/supported-languages) ·
[Regions](https://www.assemblyai.com/docs/pre-recorded-audio/select-the-region) ·
[Deletion](https://www.assemblyai.com/docs/pre-recorded-audio/api-reference/transcripts/delete) ·
[Pricing](https://www.assemblyai.com/pricing) ·
[Translation](https://www.assemblyai.com/docs/speech-understanding/translation)
