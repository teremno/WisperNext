# Implementation Status

## Speech hesitation cleanup and plain personal messages — 2026-11-26

- Enabled `no_verbatim=true` in the desktop Scribe transport factory, keeping the
  comparison CLI explicitly false. No key/permission change, extra provider, paid
  transcript editing add-on, or new dependency is involved.
- Reconciled Groq instructions: remove non-semantic false starts, use a single word
  for the prolonged Ukrainian first-person pronoun, retain uncertainty/negation/emphasis,
  and use everyday personal phrasing for translations. Sentence punctuation follows
  grammar rather than recording pauses.
- Formatting validation allows bounded Ukrainian pronoun/restart cleanup, preserves
  exact quotes/code, and retains the earlier spelling, content and polarity protections.
  English em/en sentence dashes trigger a typed style failure with protected spans;
  one corrective retry is allowed within the existing two-attempt total budget.
- Four owner-authorized live synthetic Groq requests, with SDK retries disabled,
  passed validation: Ukrainian hesitation/restart cleanup, Ukrainian emphasis/negation/
  uncertainty preservation, and English/German personal translation. Observed request
  times were 0.453–0.709 seconds. No personal messages, recordings or clipboard text
  were used; synthetic output artifacts remain local outside Git.
- Checks: Ruff format/lint, mypy, import smoke and 558 non-hardware tests passed on
  Python 3.12 and 3.13; one hardware test excluded per interpreter.
- Limits: the new Scribe flag has request-contract coverage and official API support,
  but its effect on actual prolonged Ukrainian speech was not measured in a live audio
  request for this change. Model instructions and punctuation checks do not guarantee
  universal style quality or full translation equivalence. Restart the app to load it.

## Current microphones and private publication boundary — 2026-11-26

- Root cause: raw PortAudio inputs included duplicate MME/DirectSound representations
  plus WDM-KS driver pins for disconnected hardware. The Windows catalog now accepts
  only WASAPI capture endpoints, enumerated by PortAudio as `DEVICE_STATE_ACTIVE`.
- Refresh rebuilds PortAudio's cached device snapshot through sounddevice's existing
  initialization wrappers. A shared runtime lease rejects refresh until capture closes;
  the controller tells users to stop recording first. No probe streams or Windows setting
  changes are used. A failed initialize can recover on a later refresh without an extra
  terminate; a failed close retains the guard.
- Default selection reads WASAPI's default input index, avoiding an MME index that is
  absent from the filtered catalog. Existing WASAPI preferences remain stable. Legacy
  manual selections require explicit reselection; no guessed cross-interface fallback.
- Removed disconnected saved entries from selectable UI options; an unavailable
  placeholder retains the preference until the user explicitly selects another policy.
- Two live metadata-only worker refreshes succeeded on Windows, with one active input
  and one matching WASAPI default, opening no capture streams. Actual plug/unplug and
  native microphone capture were not exercised; hotplug/lease behavior has regression tests.
- Private voice/reference/transcript files stay outside Git. Added an ignore rule for
  evaluation artifact directories; published notes contain sanitized findings, no owner
  quotations. The pre-push review checks staged paths, credential patterns and overlap
  against the retained private transcripts.
- Final local quality gates: Ruff format/lint, mypy, import smoke, and 521 non-hardware
  tests passed on Python 3.12 and 3.13; one hardware test excluded per interpreter.
- Compatibility limit: refresh uses sounddevice's private initialization wrappers,
  isolated in `audio/portaudio_runtime.py`; verify them when upgrading sounddevice.
  Identical metadata for genuinely separate endpoints is still treated as ambiguous.

## Selectable AssemblyAI transcription — 2026-11-27

- Added AssemblyAI Universal-2 to Settings, routing and the lazy composition root.
- Separate Windows credential target supports both UTF-8 and manual Windows UTF-16LE input.
- EU-only upload/submission/polling, bounded waits, no automatic billable retries,
  best-effort remote deletion and privacy-safe cleanup warnings.
- Input and output language choices are preserved independently; Groq text cleanup,
  natural-style rules, translation and delivery safeguards remain in place.
- Provider-specific errors identify AssemblyAI; other providers receive no fallback upload.
- One private Ukrainian sample was evaluated twice outside Git with identical results.
  This establishes repeatability on that sample, not general superiority or a verified WER.
- Local checks: 590 tests passed on Python 3.12 and 3.13, one hardware test excluded;
  Ruff formatting/lint, mypy and real desktop startup/shutdown passed.
- Setup, billing assumptions and retention limitations: [ASSEMBLYAI.md](ASSEMBLYAI.md).

## Selectable desktop ElevenLabs transcription — 2026-11-26

- Added a saved Groq Whisper / ElevenLabs Scribe selector in Settings, localized in
  all three interface languages. Schema 7 migrates existing preferences to Groq;
  in-flight recordings retain their starting provider and switch on the next recording.
- Audio routing resolves only the selected provider's separate key. Scribe uses
  `scribe_v3`, existing httpx, bounded timeouts, no redirects, no automatic retries,
  and no silent fallback. Groq formatting/translation remains independent.
- Missing key, authentication, Speech to Text permission, quota and timeout failures
  surface actionable messages; recoverable errors appear in the tray and persist on
  the floating button until the next recording. No provider body or secret is shown.
- Added a hidden-input key configuration script, setup/permissions guide and sanitized
  comparison findings in [ELEVENLABS.md](ELEVENLABS.md). Personal audio/transcripts stay
  outside Git. The owner confirmed Scribe was correct on the meaning-critical fragment;
  this does not establish full-recording WER or universal superiority.
- A live request through the composed desktop transcription router succeeded using the
  owner's retained 90.84-second recording: Scribe, valid audio, 4.630 seconds end to end.
  No formatting, translation, clipboard writes or automatic paste ran in this smoke test.
- Previewed Ukrainian settings with actual Segoe UI font; fixed horizontal overflow from
  long microphone names. The preview used an isolated offscreen dialog and did not alter
  the owner's running application or saved settings.
- Quality gates: Ruff format/lint, mypy including both new scripts, import smoke and
  515 non-hardware tests passed on Python 3.12 and 3.13 (one hardware test excluded).
- Limits: live microphone capture and the complete native UI recording-to-paste flow
  were not retested in this change. Restart the running desktop application to load it.
  Groq remains selected until the owner explicitly saves ElevenLabs in Settings.

## First completed paired owner-recording test — 2026-11-26

- After the owner enabled the key's Speech to Text permission, Scribe completed against
  the retained identical WAV. The earlier Groq result was reused without another upload.
- Sample length 90.8373 seconds: Whisper 2.875 seconds / 128 normalized word tokens;
  Scribe v3 3.908 seconds / 130 word tokens. These are single-request observations.
- Outputs differ in wording, punctuation and a meaning-critical negation. The owner
  confirmed Scribe's variant on that fragment: Whisper introduced an incorrect negation
  that reversed the intended meaning. The full reference transcript is not verified,
  so overall WER remains unknown. Do not infer accuracy from word count or fluency alone.
- Full transcripts, selected differences, hashes and results remain in the private local
  evaluation directory outside Git. Normal desktop provider selection remains unchanged.

## First owner-recording attempt — 2026-11-26

- Prepared identical mono PCM16/48 kHz WAV bytes from the selected 90.84-second M4A.
  Groq Whisper completed in 2.875 seconds, producing 128 normalized word tokens.
- ElevenLabs Scribe returned HTTP 401 with `missing_permissions` for `speech_to_text`.
  The local key exists and passed general onboarding verification, but that does not
  establish permission for the transcription endpoint. No Scribe transcript was obtained.
- Fixed the adapter to categorize HTTP 401 `missing_permissions` as permission denied,
  while retaining authentication errors for other 401 responses. Added regression coverage.
- Paired quality and WER remain unknown. Audio and transcript artifacts are private,
  outside Git. Resume only Scribe after its key receives Speech to Text permission.
- Checks for the permission mapping: 14 relevant tests, Ruff format/lint, and mypy passed.

## Paired Ukrainian ASR evaluation preparation — 2026-11-26

- Added a separate, explicit Groq Whisper/Scribe v3 comparison tool. It uploads identical
  selected WAV bytes with Ukrainian language hints, retains Whisper's current prompt and
  segment filters, and performs no downstream formatting or translation.
- Normal desktop composition, provider selection, settings, and Groq text processing were
  not changed for this experiment. The existing uncommitted translation retry fix is preserved.
- New provider adapter uses existing httpx, bounded timeouts, typed privacy-safe failures,
  no redirects and no automatic request retries. No paid Scribe add-ons are requested.
- Dataset validation caps the evaluation at ten clips / 600 seconds; execution is opt-in
  via `--run`, stops after the first failed request, and saves private results outside Git.
- Results contain raw reference/transcript text only in the private evaluation artifact,
  plus normalized WER, word counts, audio SHA-256 and full request elapsed time. Normal
  diagnostic logs remain free of transcript/audio content.
- Added a hidden-input local key setup script for `WisperNext/ElevenLabsApiKey` in Windows
  Credential Manager. No key was found during the presence-only check.
- Ruff format/lint, mypy (src and both scripts), and 500 non-hardware tests passed on
  Python 3.12 and 3.13; one hardware test excluded on each. No live ElevenLabs request
  or quality comparison was performed: the key and owner-selected reference recordings
  are still required. See [ASR_COMPARISON.md](ASR_COMPARISON.md).

## Translation metadata and corrective retries — 2026-11-26

- Live synthetic reproduction: Groq returned a correct English translation with `language: uk`.
  The validator rejected the metadata. The response schema previously allowed every language
  even when the target was fixed.
- Fixed target requests now constrain the schema's language enum to that target. Automatic
  same-language formatting still allows the configured language set. This does not replace
  semantic validation of the text.
- A validation retry now receives the bounded rejection category and corrective instructions
  while using the original transcript. The two-attempt cap and original-text fallback remain.
- With explicit permission, made six live synthetic requests with SDK retries disabled: two
  baseline requests (one metadata failure reproduced), three successful post-change translations,
  and one successful live correction after a simulated first-attempt time mismatch. The latter
  used the application service retry path and changed 11:30 back to the source's 10:30.
- No real dictation, clipboard text, audio, or credentials were printed or sent for these tests.
- Local checks: 487 non-hardware tests passed on each Python 3.12 and 3.13; Ruff lint,
  format check, mypy, and `git diff --check` passed.
- The running desktop process needs a restart to load these source changes. The current saved
  output language was Ukrainian when inspected; select English for the final text after restart.

## Translation failure and floating-button recovery — 2026-11-22

- Failed translation now keeps the original in the clipboard without automatically pasting
  it into the target field. A tray warning and persistent microphone warning explain the
  failure. Same-language formatting retains its original-text fallback.
- Completion diagnostics distinguish fallback from success. Validation rejections include
  a bounded reason category without recording dictated or generated text. Translation
  prompts explicitly preserve literal number formats and question marks.
- The one-second button watchdog detects native minimization and center-point occlusion,
  including a button that still has its topmost flag. Native restoration preserves focus;
  the old Qt `showNormal()` path could activate the microphone window.
- Saving button visibility now updates both the window and recovery state. Recovery stops
  at shutdown and avoids open Qt popup menus.
- Verification: Python 3.12.14 and 3.13.7 each passed 485 non-hardware tests; one hardware
  test excluded. Ruff format/lint and mypy passed. Native disposable-window smoke passed
  eight checks; the desktop composition started and closed cleanly. No live provider,
  microphone, or user clipboard test was performed.
- Commands: `.venv/Scripts/python.exe -m ruff format --check .`,
  `.venv/Scripts/python.exe -m ruff check .`, `.venv/Scripts/python.exe -m mypy src`,
  `.venv/Scripts/python.exe -m pytest -m "not hardware"`, with tests and mypy also run
  under `.venv313`; `scripts/run_button_recovery_smoke.py` and
  `scripts/run_desktop_smoke.py` used the Python 3.12 environment.
- Remaining limits: historical rejections cannot be attributed to a particular guard;
  live translation quality, Win+D, sleep/resume, virtual desktops, secure desktop, and
  exclusive fullscreen remain unverified. Empty-transcription messaging and encoded
  upload-size policy need separate work. See
  [the detailed audit](bugs/2026-11-22-translation-and-button.md).

## Dictation anti-slop integration plan — 2026-10-18

1. Keep Groq as the only provider and use the existing optional text-processing call; add
   no paid API, extra model pass, or background processing.
2. Adapt the linked Humanizer's Ukrainian, English, and German guidance to personal
   dictation and translation. The transcript remains the voice sample; marketing hooks,
   stock phrases, and automatic word-replacement tables are excluded.
3. Route the selected output language to that guidance for both same-language formatting
   and translation, with language-neutral rules when input detection is automatic.
4. Test prompt routing, preservation of natural colloquial speech, no added model calls,
   and existing safe fallback. Run the configured non-hardware checks. Live voice quality
   and AI-detector outcomes remain unverified until user review.

## Dictation anti-slop integration evidence — 2026-10-18

- The existing single Groq formatting/translation call now receives short guidance for the
  selected output language: Ukrainian, English, German, and the already-supported Russian.
  Auto-detected same-language input keeps language-neutral voice rules.
- No paid provider, extra model pass, new dependency, or automatic replacement table was
  added. The user's actual colloquial contrasts remain allowed by regression tests.
- Python 3.13.7: Ruff format/lint and strict mypy passed; 446 non-hardware tests passed,
  one hardware test deselected. The checkout was not installed as an editable package, so
  the check script required `PYTHONPATH=src`; without it pytest could not import the package.
- No live Groq request or real speech quality test was run for this change. Prompt guidance
  and synthetic tests cannot guarantee every output is natural or repair an ASR mishearing.
- The active desktop shortcut runs a separate checkout under
  `C:\Users\Oleksandr\WisperNext` with unrelated local changes. Only the matching prompt,
  routing, and tests were updated there; those other edits were preserved. Its Python 3.13
  run passed mypy, targeted Ruff lint, and 435 non-hardware tests (one deselected). The
  app remained running, so its existing processes will load the change only after exit
  and relaunch. Nothing was committed or pushed.

## Contextual dictation repair plan — 2026-10-18

1. Keep the single optional Groq text-processing stage and the original-transcript fallback.
2. Adapt the linked four-language Humanizer's author-voice and natural-register guidance for
   personal dictation, excluding its marketing hooks, calls to action, and forced rewrites.
3. Let the formatter accept bounded, same-position phonetic transcription repairs when the
   surrounding words remain intact; keep negations, numbers, URLs, and questions guarded.
4. Add four-language regression cases, including the user's confirmed Ukrainian phrase, plus
   adverse cases where a fluent but different sentence must be rejected.
5. Run the configured Python checks and a small synthetic Groq evaluation. Record what the
   text-only checks prove and what still needs user-provided audio for verification.

## Contextual dictation repair evaluation — 2026-10-18

- Local experiment only; not committed, pushed, or installed in the active shortcut copy.
- Ruff format/lint, mypy, and 437 non-hardware tests passed (one hardware test deselected).
- Synthetic live Groq text checks matched the expected repair in Russian, English, and
  German, but not in the confirmed Ukrainian example. Prompt variants and medium reasoning
  also failed to restore the whole phrase; one variant returned malformed JSON.
- The expanded validator can accept a correct multi-word repair when one is supplied, but
  deterministic checks cannot prove a model's semantic guess is right. Do not ship this
  experiment as a solved recognition issue. Next: compare Turbo and full Whisper on a
  user-provided audio sample with known intended wording, then re-evaluate the combined flow.
- Three user-provided Ogg/Opus recordings were compared on 2026-10-18 with fixed `uk`:
  `whisper-large-v3-turbo` and `whisper-large-v3` produced the same words for all three,
  with only one punctuation difference. The local optional formatter kept the wording on
  all three, adding only a comma in one result. These recordings do not contain the
  previously confirmed cardboard-envelope phrase, and no intended-text references were
  supplied for ambiguous words. Therefore this test does not establish word accuracy or
  justify changing the default transcription model. No audio or transcripts were saved
  to the repository or diagnostic logs.
- The user subsequently confirmed that recording 3's final verb was intended in the
  third-person finite form, while both Whisper variants returned a first-person-compatible
  infinitive. The current formatter and one general referent-aware prompt variant both
  retained the incorrect form. This is a confirmed semantic ASR error, not merely an
  uncertain punctuation or style choice; neither model switch nor the present formatter
  resolves it. Keep this as a failing acceptance case, without saving the private wording.
- Follow-up on 2026-10-18: the currently available alternate Groq text model also failed
  both confirmed Ukrainian correction probes. A generic Ukrainian ASR hint about verb
  endings did not change recording 3 under either Whisper model. An unconstrained
  multi-candidate text prompt surfaced the intended grammatical person for that probe
  but introduced extra words; on the other confirmed probe it guessed a different
  meaning. It is not safe to deploy as automatic correction. A synthetic informal
  sentence translated to English, German, and Russian without stock promotional
  phrasing; this is only a spot check, not a general style guarantee.
- User authorized a more aggressive opt-in correction mode. Additional bounded trials
  with the two accessible Groq text models, Ukrainian-language correction instructions,
  and short preceding-utterance context did not produce both confirmed corrections.
  Some outputs changed the speaker or invented a different meaning; using context also
  introduces cross-dictation privacy and contamination risks. Do not add a user-facing
  switch that claims to solve these cases until a candidate passes the acceptance set.

## Recording shortcut in Settings — 2026-10-10

- Fixed a documentation mismatch: the shortcut was configurable in JSON but absent from UI.
- Added an editable shortcut selector with validation and English/Ukrainian/Russian labels.
- Apply registration on the Qt thread before saving; reject occupied shortcuts and restore
  the previous registration if persistence fails. Report restoration failure explicitly.
- Added scrolling so Save remains reachable on smaller screens and larger text scales.
- Python 3.12 and 3.13: 429 non-hardware tests passed each; one hardware test deselected.
- Ruff format/lint and mypy passed. Live Win32 rebind F23 to F24 passed in an isolated
  process and released both shortcuts. No user setting was changed by verification.
- Updated the copy launched by the user's shortcut; desktop smoke exited successfully.

## Faithful dictation and architecture fixes — 2026-10-10

- Base commit: `3113b3d`; local changes, no commit or push.
- Humanizer adapted to preserve the speaker's voice across all 16 configured languages.
- Added deterministic wording/literal checks, incomplete-response rejection, and client cleanup.
- Fixed per-recording settings/duration, shutdown continuation, microphone selection, and
  typed settings-directory errors. Existing features/options and provider remain.
- Python 3.12.14 and 3.13.7: `python -m pytest -m "not hardware"`: 418 passed each,
  one hardware test deselected. Ruff format/lint and mypy passed on 3.13.7.
- Live synthetic Groq: 31/32 accepted after targeted retries. Arabic vocalization caused a
  conservative original-transcript fallback. This is not native-speaker quality certification.
- Real microphone, automatic paste into third-party apps, and long dictation remain unverified.
- Design and source attribution: ADR 0010 and `docs/third-party/humanizer/`.

## Floating-button visibility recovery plan — 2026-09-02

1. Add one focused recovery path that revalidates the saved position against current screens,
   restores the widget without activation, and explicitly reapplies the native Windows topmost
   state.
2. Invoke recovery after display topology changes and through a localized system-tray action, then
   add a low-frequency watchdog that repairs only invalid hidden, off-screen, or non-topmost state.
3. Record bounded privacy-safe UI recovery events without window titles, application names, dictated
   text, audio, clipboard content, or credentials.
4. Add behavior-level unit tests, run all configured quality gates, and document Windows scenarios
   that still require real desktop verification.

## Floating-button visibility recovery completion — 2026-09-02

- Root cause class addressed: Qt requested always-on-top only when creating the tool window. The
  application did not detect or repair a native window hidden, demoted, minimized, or stranded by
  Windows display, desktop, sleep, or shell transitions.
- Recovery: one UI-owned method now verifies Qt visibility, native visibility, minimized state,
  complete placement on an available screen, and the native topmost bit. It repairs only invalid
  state and uses `SetWindowPos(HWND_TOPMOST, ...)` with `SWP_NOACTIVATE`.
- Triggers: a three-second low-frequency watchdog covers resumed or shell-altered state; screen,
  available-geometry, and primary-display changes schedule recovery after Windows settles.
- Manual fallback: the localized tray menu now exposes **Show microphone button** in English,
  Ukrainian, and Russian. Manual recovery recreates the visible window state without restarting
  WisperNext.
- Privacy: recovery diagnostics contain only a random operation ID, bounded recovery reason,
  success/failure status, and timestamp. No dictated text, audio, clipboard data, window title,
  application name, or credential can be recorded through this event schema.
- Documentation: the runtime behavior is recorded in ADR 0007 and the user-facing recovery command
  is documented in README.

### Verification

- Python 3.12.13: Ruff format/lint, strict mypy, import smoke, and `pytest -m "not hardware"`
  passed; 355 tests passed and 1 hardware test was deselected.
- Python 3.13.7: the same gates passed; 355 tests passed and 1 hardware test was deselected.
- A real Windows Qt smoke test created the native widget, confirmed it visible, topmost, and fully
  on-screen, then closed it without opening an audio stream or changing Windows settings.
- Regression tests cover healthy no-op polling, native-only hiding, lost topmost state, forced
  manual recovery, full-screen placement checks, tray wiring, localization, and diagnostic schema.

### Residual risks

- Automated tests cannot reproduce the user's intermittent Windows shell/display event. The user
  should reverify sleep/resume, lock/unlock, `Win+D`, fullscreen applications, virtual desktops,
  display removal, and scaling changes on the affected installation.
- Windows does not guarantee that an ordinary topmost window can overlay exclusive fullscreen or
  higher-integrity secure system surfaces; recovery resumes when normal desktop composition returns.
- The unrelated untracked `.installation-audit-20260820/` snapshot remains untouched and is not part
  of this change.

## Repository rename cleanup — 2026-08-13

- Confirmed the primary checkout uses `https://github.com/teremno/WisperNext.git` on `main`.
- Removed the accidental nested `WisperNext` clone only after confirming it was clean, matched the
  primary checkout at commit `4e4fd7f`, and used the same remote.
- Updated the clone commands, Codex workspace name, release URL, and Git workflow remote to use the
  renamed `WisperNext` repository. No application code, settings, credentials, or Windows audio
  configuration changed.
- Verification: `ruff format --check`, `ruff check`, `mypy src`, import smoke test, and
  `pytest -m "not hardware"` passed; 350 tests passed and 1 hardware test was deselected.
- Residual risk: the existing workspace folder keeps its current name so current shortcuts and the
  virtual environment keep working. Fresh clones use the new `WisperNext` folder name.

## Translation reliability and private diagnostics plan

1. Add a privacy-safe structured journal containing only bounded event categories, operation IDs,
   language codes, retry counts, and typed failures—never audio, transcript/output text, clipboard
   content, API keys, window titles, or application names.
2. Store the journal under the existing per-user WisperNext logs directory as rotating JSON Lines,
   capped at five 1 MiB files; journal failure must not stop dictation.
3. Reject a fixed cross-language translation that remains unchanged or contains source-language-
   specific characters, retry that safe idempotent Groq operation once, and report a visible
   fallback if both results are invalid.
4. Correlate processing and final dictation outcomes with one random operation ID so intermittent
   failures can be diagnosed without recording dictated content.
5. Add contract tests for privacy, rotation, fail-open behavior, unchanged translation detection,
   bounded retry, and controller events; run all quality gates and update evidence.

## Translation reliability and private diagnostics completion

- Date: 2026-08-13
- Root cause class addressed: the provider's self-reported output-language code was previously
  trusted after only structural and length checks. A response could therefore claim `ru` while
  leaving fixed Ukrainian input unchanged, and WisperNext would treat it as successful.
- Reliability fix: fixed cross-language output is now rejected when normalized text is unchanged.
  For the ambiguous Ukrainian/Russian pair, target output retaining source-specific characters is
  also rejected. The prompt explicitly requires actual target-language text.
- Retry policy: an invalid translation response is retried exactly once using the same safe,
  idempotent text operation. Provider/network failures continue to use the SDK's bounded transient
  retry policy and are not multiplied by this semantic retry.
- User-visible behavior: after two invalid responses, the original transcript remains safe in the
  clipboard and a localized fallback notice is emitted after the application returns to Idle, so it
  is no longer immediately overwritten by a later state tooltip.
- Diagnostic journal: `%LOCALAPPDATA%\WisperNext\logs\diagnostics.jsonl`, plus at most four rotated
  backups. Each file is capped at 1 MiB. Records are compact JSON Lines containing only UTC time,
  random operation ID, bounded event/outcome categories, input/output language codes, typed failure,
  and attempt count.
- Privacy boundary: event types expose no field for transcript/output text, audio, API keys,
  clipboard content, window titles, or target-application names. Journal write failure returns a
  status, never stops dictation, and produces one localized notice per application run.

### Verification

- `ruff format --check`: 104 files formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 42 source files.
- `pytest -m "not hardware"`: 350 passed, 1 hardware test deselected.
- Live Groq matrix: 10 correctly Unicode-encoded Ukrainian phrases translated to Russian; 10/10
  were transformed on the first attempt, with no fallback, failure, unchanged output, or retained
  Ukrainian-specific character. Response text and API-key content were not printed or persisted.
- A discarded PowerShell diagnostic run corrupted Cyrillic before the application boundary; it was
  identified by encoding evidence, was not counted, and was repeated using ASCII-safe Unicode
  escapes.

### Residual risks

- Closely related languages can produce legitimately identical very short phrases; identical fixed
  cross-language output is conservatively retried and may fall back even when no visible character
  change was linguistically necessary.
- Provider behavior remains external and can change. The bounded journal now provides enough
  privacy-safe evidence to distinguish semantic rejection from timeout, rate limit, authentication,
  or other typed failures.

## Post-v0.1.0 localization milestone plan

1. Preserve the verified `v0.1.0` commit as an annotated Git tag and GitHub Release before
   changing product behavior.
2. Add Russian to the supported speech and output-language model without changing Groq
   credential handling or provider boundaries.
3. Add a versioned interface-language preference: System default, English, Ukrainian, or
   Russian. Resolve supported Windows locales automatically and fall back to English for every
   unsupported Windows locale.
4. Centralize user-visible strings in one localization catalog and update the settings dialog,
   floating control, tray menu, and runtime notices without changing the existing interaction
   model.
5. Migrate schema v4 settings to v5 without losing microphone, language, formatting, paste, or
   floating-button preferences.
6. Add migration, locale-resolution, catalog-completeness, and Qt UI tests; run all repository
   quality gates and the opt-in live Groq language smoke test.
7. Record evidence and residual risks, commit, push, and verify GitHub CI.

## Post-v0.1.0 localization milestone completion

- Date: 2026-08-13
- Release checkpoint: annotated tag and GitHub Release `v0.1.0` preserve commit `fe13115` as
  "First stable working version" before localization changes. Release URL:
  https://github.com/teremno/WisperNext/releases/tag/v0.1.0
- Scope: Russian was added as the sixteenth fixed speech/output language. The application UI is
  now available in English, Ukrainian, and Russian through one centralized catalog covering the
  settings dialog, tray menu, floating-button accessibility labels, and runtime notices.
- Locale policy: a manual UI-language preference overrides Windows. System mode maps `en-*`,
  `uk-*`, and `ru-*` to their supported interface catalogs; every other or malformed locale falls
  back deterministically to English.
- Migration: settings schema v5 adds nullable `interface_language`; complete schema v4 settings
  migrate to System mode without losing microphone, position, hotkey, paste, formatting, model,
  or input/output-language preferences.
- Live provider evidence: one credential-backed Groq request translated a short English test into
  Russian successfully. Only pass/fail and typed failure status were printed; neither API-key nor
  response text was logged.
- Regression prevention: every configured `LanguageCode` now has a tested Groq prompt name, every
  content language has a name in every UI catalog, and all UI catalogs must expose identical keys.

### Commands run

```powershell
.venv\Scripts\python.exe -m ruff format --check .
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m mypy src
.venv\Scripts\python.exe -m pytest -m "not hardware"
.venv\Scripts\python.exe -c "<one redacted-output Russian Groq translation smoke>"
```

### Automated and live results

- `ruff format --check`: passed; 101 files formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 40 source files.
- `pytest -m "not hardware"`: 342 passed, 1 hardware test deselected.
- Live Groq Russian translation: passed with no fallback and no provider failure.
- The repository PowerShell wrapper could not find bare `python` in the current shell `PATH`; the
  same commands were run directly through the project virtual environment and passed.

### Residual risks and unverified assumptions

- Changing the actual Windows display language was intentionally not performed. Locale resolution
  is covered with `en_US`, `uk_UA`, `ru-RU`, unsupported Chinese/German, and empty-locale tests.
- Qt widgets are exercised offscreen in all three localization paths, but a visual/manual review on
  a Russian-language Windows installation remains useful before a future packaged release.
- The source release still has no production installer, Start Menu entry, or uninstall workflow;
  those packaging limitations are unchanged from `v0.1.0`.

## Current milestone

Milestone 7 — Groq formatting and multilingual output

## Status

Complete.

## Milestone 7 plan

1. Add a bounded Groq text-processing adapter using a current multilingual model and structured
   output, with the API key resolved only through the existing secret provider.
2. Implement conservative formatting/translation policy, prompt isolation, fixed output caps,
   typed provider failures, and final fallback validation that preserves the raw transcript.
3. Expose Auto plus all 15 supported input languages, Same-as-input plus all 15 output languages,
   and safe formatting in the settings UI.
4. Integrate `FORMATTING_OR_TRANSLATING` into the controller without blocking the Qt thread.
5. Fix and regression-test the real Windows auto-paste ABI failure found during Milestone 7 intake.
6. Run unit, integration, real Windows delivery, and opt-in Groq checks; document evidence and risks.
7. Commit, push, and verify CI.

## Milestone 7 completion

- Date: 2026-08-08
- Scope: separate Auto/fixed input language and Same-as-input/fixed output language controls;
  all 15 specified languages; conservative punctuation/paragraph formatting; cross-language
  translation; schema-bound Groq output; final safety validation; raw-transcript fallback; and
  controller integration through `FORMATTING_OR_TRANSLATING`.
- Current-provider validation: Groq documents `whisper-large-v3-turbo` as multilingual with 99+
  languages and recommends it for multilingual price/performance. Groq also documents
  `openai/gpt-oss-120b` as multilingual across 81+ languages. The previous default
  `llama-3.3-70b-versatile` is scheduled for shutdown on 2026-08-16, so settings schema v4 migrates
  only that previous default to `openai/gpt-oss-120b`.
- Official evidence:
  - https://console.groq.com/docs/speech-to-text
  - https://console.groq.com/docs/model/whisper-large-v3-turbo
  - https://console.groq.com/docs/model/openai/gpt-oss-120b
  - https://console.groq.com/docs/deprecations
- Safety: transcript content is JSON-escaped and treated as untrusted data; the provider receives
  no tools; structured output is strict; temperature is 0.1; reasoning effort is low; output is
  capped at 2,048 tokens; timeout is bounded; retry count is one; and no credential or dictated
  text is logged. Empty, wrapped, meta-commentary, wrong-language, changed-number, excessive-length,
  and excessive same-language rewrite results fall back to the raw transcript with a visible notice.
- UI: the settings dialog now exposes all 15 languages independently for input and output, plus
  safe formatting. Offscreen layout QA confirmed the expanded dialog remains readable without
  clipped groups or controls.

### Verification evidence

```powershell
python -m ruff format --check .
python -m ruff check .
python -m mypy src
python -m pytest -m "not hardware"
python scripts/run_live_text_processing_smoke.py
python scripts/run_auto_paste_smoke.py
```

- Ruff and strict mypy passed.
- `pytest -m "not hardware"`: 314 passed, 1 hardware test deselected.
- One live formatting request and live translation into every one of the 15 advertised output
  languages passed through the configured Groq credential with no fallback or validation failure.
- Ukrainian-to-English and English-to-Ukrainian were included explicitly in the live matrix.
- No microphone was opened by the text-processing or auto-paste smoke tests.

### Auto-paste defect fixed during intake

- The user's persisted setting was confirmed as `auto_paste = true`; clipboard delivery was already
  successful, so the failure was in the Win32 input adapter rather than configuration.
- The real disposable-field smoke test reproduced `INPUT_REJECTED`.
- Root cause: the local `INPUT` union omitted `MOUSEINPUT`, making `ctypes.sizeof(INPUT)` 32 bytes on
  64-bit Windows instead of the required 40-byte Win32 ABI. `SendInput` therefore rejected all four
  key events.
- The adapter now defines the complete union and a regression test asserts 40 bytes on x64 (28 on
  x86). The repeated real test returned `PASTED`, and the disposable field received the exact
  sentinel while the user's previous clipboard text was restored.
- Auto-paste refusal statuses now surface a privacy-safe visible notice instead of failing silently.
- The old desktop process was replaced after exact executable-path validation. The updated desktop
  composition started and closed cleanly, the real paste smoke passed again, and the updated app was
  then launched through the existing desktop shortcut and left running.

### Residual risks

- Windows integrity isolation can still reject paste into an elevated target from a non-elevated
  WisperNext process; the text remains verified in the clipboard and the UI reports the refusal.
- Provider language is validated from schema-bound output plus requested-code matching. The live
  15-language matrix passed, but model behavior can change and remains covered by the fallback.
- A dispatched Groq SDK request is timeout-bounded but cannot be cancelled after dispatch in the
  current synchronous SDK integration.

## User-requested launch and settings bridge

- Date: 2026-08-08
- Reason: the user has no physical keyboard and needs a discoverable mouse-only launch and
  configuration path before the later packaging milestone.
- Added a real `Налаштування…` tray action, tray-icon double-click, and right-click access from the
  floating button. The settings window exposes system-default/manual microphone selection, device
  refresh, auto-paste, maximum recording duration, and floating-button launch preference.
- Microphone enumeration and settings persistence run on the existing serialized worker. Refreshing
  the list enumerates metadata only and never opens an audio stream or changes Windows audio settings.
- Added `scripts/create_development_shortcut.ps1` and used it to create
  `C:\Users\Oleksandr\Desktop\WisperNext.lnk` for the current local editable build.
- Read-back validation confirmed the shortcut target and arguments. Launching it twice left exactly
  one WisperNext process, confirming the shortcut follows the existing single-instance guard.
- This is not the Milestone 9 installer: automatic shortcut creation during install, Start menu,
  upgrade, and uninstall behavior remain pending and the packaging checklist stays open.
- Automated evidence: 295 tests passed with one hardware test deselected; Ruff and strict mypy
  passed. Offscreen visual QA found and corrected a low-contrast form-label style.

## Milestone 6 plan

1. Add a Win32 named-mutex single-instance guard with deterministic cleanup.
2. Add strict hotkey parsing/validation and a `RegisterHotKey` adapter with no keyboard hook.
3. Add a non-activating, always-on-top, draggable PySide6 floating control with accessible
   metadata and shape-plus-color state rendering.
4. Migrate settings schema v2 to v3 for logical button coordinates and keep them on a visible
   screen after display changes.
5. Add a background dictation controller connecting state, audio, Groq, clipboard, and optional
   safe paste without blocking the Qt thread.
6. Replace the placeholder entry point and add deterministic contract/UI tests.
7. Verify real focus behavior, single instance, physical hotkey, and Windows On-Screen Keyboard;
   document only the scenarios actually observed.
8. Commit, push, and verify CI.

## Milestone 6 automated implementation and Windows evidence

- Date: 2026-08-08
- Status: implementation complete; keyboard compatibility gate pending external hardware.
- Scope: PySide6 floating control, industrial high-contrast state rendering, accessibility
  metadata, non-activating Win32 style, dragging and multi-monitor position recovery, settings
  schema v3, strict hotkey parser, `RegisterHotKey` adapter, Qt native event bridge, named-mutex
  single instance, minimal tray Exit action, and serialized background dictation controller.
- Architecture: `docs/adr/0007-non-activating-floating-button.md` and
  `docs/adr/0008-global-hotkey-and-single-instance.md` record the dependency, focus, accessibility,
  hotkey, OSK, and process-ownership decisions.
- Dependency: `PySide6-Essentials` 6.11.1 installed locally. Addons were intentionally omitted.

### Automated commands and results

```powershell
python -m pip install -e ".[dev]"
python -m ruff format --check .
python -m ruff check .
python -m mypy src
python -m pytest -m "not hardware"
python scripts/render_button_states.py
python scripts/run_desktop_smoke.py
python scripts/run_focus_button_smoke.py
python scripts/run_hotkey_smoke.py F8 --self-send-f8
```

- `ruff format --check`: passed.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 36 source files.
- `pytest -m "not hardware"`: 289 passed, 1 audio hardware test deselected.
- The full desktop composition displayed the real floating control and tray, registered resources,
  entered ready state, then closed cleanly with exit code 0 without opening a microphone.
- Visual QA rendered all six required states. Each uses a distinct geometric symbol as well as a
  distinct color; no animation or extra status panel was added.

### Windows focus and hotkey evidence

- The first focus harness used Qt logical coordinates and missed the button under display scaling;
  no callback ran and no focus conclusion was drawn.
- The corrected harness used the native HWND rectangle. A real OS-level mouse click invoked the
  button while preserving both the foreground target window and the text-field focus.
- `RegisterHotKey(F8)` plus a Windows input self-send produced `WM_HOTKEY`. Qt 6.11.1 delivered the
  event as `windows_generic_MSG`, so the adapter now accepts both Qt-documented dispatcher and
  observed generic Windows message types while still matching the exact Wisper message ID.
- Two manual physical-F8 listener windows expired without receiving a user key press. The user
  later confirmed that only an on-screen keyboard is available, so a physical-keyboard test cannot
  be completed in this environment and no physical failure is inferred.
- Windows On-Screen Keyboard opened successfully, but its protected accessibility tree exposed no
  individual key controls to UI Automation. The initial 60-second F8 listener expired without an
  observed hotkey event, and OSK was then closed normally.
- `Ctrl+Alt+M` was unavailable because Windows or another process already owned it. Registration-only
  probes verified that `Ctrl+Shift+M`, `Ctrl+Alt+W`, `Ctrl+Shift+W`, `Ctrl+Alt+G`, and `Ctrl+M` were
  available without opening the microphone.
- Guided 120-second `Ctrl+Shift+M` and 90-second `Ctrl+M` OSK listener sessions both expired without
  a `WM_HOTKEY` event. This is documented as an environment/OSK compatibility result, not as proof
  that the user pressed or did not press a key sequence.
- The verified keyboard-free path is the non-activating floating button, operated with the mouse.
  It uses the same start/stop action as the hotkey and has already passed the real focus-preservation
  test. The OSK documentation checklist item is complete; physical hotkey compatibility and a
  successful OSK hotkey remain open, so Milestone 6 is not declared complete yet.

### Residual risks

- Exact focus preservation is verified with a disposable native test field, not yet with Notepad,
  browser, and a third desktop application.
- Protected/elevated target windows may reject input, and some system hotkeys may already be owned.
- Windows On-Screen Keyboard did not produce an observed global-hotkey event in the guided tests;
  users without a physical keyboard must use the verified floating button until this is resolved.
- The controller's Groq request is timeout-bounded but cannot be cancelled after SDK dispatch.
- The settings UI for changing the default F8 hotkey belongs to Milestone 8.

## Milestone 5 plan

1. Add a typed clipboard port and verified delivery service with bounded retries.
2. Preserve and restore the previous Unicode text when delivery fails after mutation.
3. Add pure conservative auto-paste policy based on setting, verified clipboard, application
   state, exact foreground context, and non-Wisper ownership.
4. Add a bounded Windows adapter that sends one `Ctrl+V` only after rechecking the expected
   foreground window; never force focus or retry input.
5. Cover behavior with deterministic fakes in normal CI.
6. Run an opt-in Windows clipboard smoke test that restores the original clipboard text.
7. Document evidence and residual risks, then commit, push, and verify CI.

## Milestone 5 completion

- Date: 2026-08-08
- Scope: typed verified clipboard delivery, exact read-back, three-attempt bounded retry policy,
  previous Unicode-text restoration, conservative auto-paste decision logic, foreground context,
  and Win32 clipboard/`SendInput` adapters.
- Architecture: `docs/adr/0006-focus-context-and-auto-paste.md` records the exact-context and
  one-attempt policy. Wisper never calls `SetForegroundWindow`, simulates clicks, searches for
  another target, or retries paste input.
- Composition remains side-effect-free: Win32 adapters are constructed at bootstrap but do not
  access the clipboard or foreground window until explicitly invoked.

### Automated commands and results

```powershell
python -m ruff format --check .
python -m ruff check .
python -m mypy src
python -m pytest -m "not hardware"
python scripts/run_clipboard_smoke.py
```

- `ruff format --check`: passed.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 28 source files.
- `pytest -m "not hardware"`: 246 passed, 1 hardware test deselected.
- Contract tests prove exact verification, bounded retry, successful restoration, explicit restore
  failure, zero writes when initially unavailable, all policy denials, and exactly one safe paste
  attempt.

### Windows evidence

- The opt-in Unicode clipboard smoke test succeeded on the first delivery attempt.
- The test read the original text only in memory, wrote a random sentinel, verified exact equality,
  restored the original text, and verified the restoration. No clipboard content was printed or
  persisted.
- Real `Ctrl+V` was intentionally not sent because no disposable target field was explicitly
  prepared. This avoids modifying whichever user application happened to have focus.

### Residual risks and unverified assumptions

- Windows clipboard content that has no Unicode-text representation cannot be restored by this
  text-only adapter after a rare failure occurring after `EmptyClipboard`; that outcome is reported
  as `RESTORE_FAILED`. The verified happy path replaces clipboard content as normal copy behavior.
- Some elevated or protected applications may reject `SendInput`; Wisper reports `INPUT_REJECTED`
  and leaves verified text in the clipboard.
- Exact foreground window/process/thread matching cannot prove the caret stayed in the same control.
  This intentionally causes conservative clipboard-only fallback and requires real application tests
  during the floating-button/reliability milestones.

## Milestone 5 next milestone

Milestone 6 — single-instance application, non-activating floating button, toggle behavior, visible
states, allowed global hotkeys, and Windows On-Screen Keyboard verification.

## Milestone 0 plan

1. Inventory the repository, Git state, packaging metadata, tests, scripts, and CI.
2. Verify editable installation and all documented quality gates on Python 3.12.
3. Correct only foundation-level defects found by those checks.
4. Record automated evidence, explicit hardware limitations, and residual risks.
5. Commit and push the completed milestone.

## Milestone 0 evidence

- Date: 2026-08-03
- Milestone commit: the `chore: verify project quality gates` commit containing this report.
- Baseline commit: `f9b7c33` (`docs: initialize WisperNext v3 project`)
- Repository state at inspection: clean `main`, synchronized with `origin/main`.
- Existing foundation: `src` package layout, Hatchling build metadata, Ruff, mypy,
  pytest, Windows CI matrix, local check scripts, and an import smoke test.
- No prior application implementation, sanitized behavior logs, packaging output, or
  hardware test evidence exists.
- Editable installation of `.[dev]` succeeded in an isolated `.venv` using bundled
  Python 3.12.13.

### Commands run

```powershell
python -m venv .venv
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
.\scripts\run_checks.ps1
```

### Automated results

- `ruff format --check`: 24 files already formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 9 source files.
- `pytest -m "not hardware"`: 1 passed.
- Editable package import smoke test: passed.
- GitHub Actions run `30806377431`: passed on Windows with Python 3.12 and 3.13.

### Hardware results

No hardware tests were run or required for Milestone 0. No microphone-safety or
Windows focus claims are made.

## Residual risks

- Pytest passed with a local sandbox warning because the environment denied creation of
  `.pytest_cache`; test execution and results were unaffected.
- Product implementation beyond an import-safe package skeleton is intentionally absent.

## Milestone 0 next milestone

Milestone 1 — Domain and state machine.

## Milestone 1 plan

1. Define immutable typed states, user intents, operation results, and domain errors.
2. Implement one authoritative state machine with an explicit transition graph.
3. Reject illegal transitions and duplicate toggle intents without mutating state.
4. Add table-driven unit tests for every legal and illegal edge,
   toggle behavior, recovery, and shutdown.
5. Run the full quality gates, document evidence, then commit and push.

## Milestone 1 evidence

- Date: 2026-08-03
- Milestone commit: the `feat: add tested application state machine` commit containing
  this report.
- Scope: typed application states, intents, immutable snapshots/results, privacy-safe
  domain errors, authoritative transition graph, recoverable failures, retry, and shutdown.
- Concurrency: state checks and updates are serialized with `RLock`; concurrent toggles
  accept exactly one start request.
- Architecture: `docs/adr/0001-state-machine-concurrency.md` records the concurrency
  decision and keeps blocking I/O outside the state machine.

### Files changed

- `src/wispernext/domain/__init__.py`
- `src/wispernext/domain/errors.py`
- `src/wispernext/domain/models.py`
- `src/wispernext/domain/state.py`
- `tests/unit/test_state_machine.py`
- `docs/adr/0001-state-machine-concurrency.md`
- `docs/IMPLEMENTATION_STATUS.md`

### Commands run

```powershell
python -m ruff format src/wispernext/domain tests/unit/test_state_machine.py
python -m ruff check src/wispernext/domain tests/unit/test_state_machine.py
python -m mypy src
python -m pytest tests/unit/test_state_machine.py -q
.\scripts\run_checks.ps1
```

### Automated results

- `ruff format --check`: 29 files already formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 13 source files.
- `pytest -m "not hardware"`: 161 passed.
- Coverage includes every direct legal and illegal state edge, every active-state failure
  edge, retry, shutdown, sequential duplicate toggles, and concurrent duplicate toggles.
- GitHub Actions run `30806779680`: passed on Windows with Python 3.12 and 3.13.

### Hardware results

No hardware tests were run or required for this platform-independent milestone.

### Residual risks and unverified assumptions

- The state machine is not yet connected to an application controller or composition root.
- Transition logging and correlation lifecycle belong to later application/observability work.
- Cross-process single-instance protection is separate from in-process transition locking.

## Milestone 1 next milestone

Milestone 2 — Settings and secrets.

## Milestone 2 plan

1. Define a versioned immutable settings schema with safe defaults and strict validation.
2. Implement explicit migration from supported historical schemas and reject unknown fields.
3. Persist settings atomically, preserve corrupt files, and recover with safe defaults.
4. Define a secret-provider protocol and environment-backed Groq key adapter; never
   serialize the key into application settings. Defer key-entry UI until a writable Windows
   Credential Manager adapter is implemented and hardware-verified.
5. Add a side-effect-free composition-root skeleton and contract-focused unit tests.
6. Run all quality gates, document evidence, then commit and push.

## Milestone 2 evidence

- Date: 2026-08-03
- Milestone commit: the `feat: add validated settings and secret handling` commit
  containing this report.
- Scope: immutable versioned settings, strict type/range/enum validation, explicit
  versionless-to-v1 migration, atomic JSON persistence, corrupt-file preservation,
  per-user Windows paths, environment-backed secret lookup, and composition-root skeleton.
- Safe defaults keep auto-paste and autostart disabled and contain no credential field.
- Default Groq IDs were checked against current official Groq documentation:
  `whisper-large-v3-turbo` and `llama-3.3-70b-versatile` were available on 2026-08-03.
- Architecture: `docs/adr/0002-secure-api-key-storage.md` records the environment-only
  secret source and explicitly defers writable key UI until Credential Manager is verified.

### Files changed

- `src/wispernext/infrastructure/config.py`
- `src/wispernext/infrastructure/secrets.py`
- `src/wispernext/infrastructure/paths.py`
- `src/wispernext/bootstrap.py`
- `tests/unit/test_config.py`
- `tests/unit/test_secrets.py`
- `tests/unit/test_paths.py`
- `tests/unit/test_bootstrap.py`
- `docs/adr/0002-secure-api-key-storage.md`
- `pyproject.toml`
- `.gitignore`
- `docs/IMPLEMENTATION_STATUS.md`

### Commands run

```powershell
python -m ruff format src/wispernext/infrastructure src/wispernext/bootstrap.py tests/unit
python -m ruff check src/wispernext/infrastructure src/wispernext/bootstrap.py tests/unit
python -m mypy src
python -m pytest tests/unit/test_config.py tests/unit/test_secrets.py tests/unit/test_paths.py tests/unit/test_bootstrap.py -q
.\scripts\run_checks.ps1
rg -n --hidden -g '!.venv/**' -g '!.git/**' "api_key|WISPER_GROQ_API_KEY|gsk_" .
```

### Automated results

- `ruff format --check`: 39 files already formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 17 source files.
- `pytest -m "not hardware"`: 185 passed.
- Secret grep found only the documented environment-variable name, adapter/test references,
  and an explicitly fake test value; no real credential or settings field exists.

### Hardware results

No hardware tests were run or required for settings serialization or environment lookup.

### Residual risks and unverified assumptions

- The environment provider is intentionally read-only. API-key entry must not be exposed in
  the UI until a Windows Credential Manager adapter is implemented and hardware-verified.
- Groq model availability and organization permissions may change; the future Groq adapter
  must validate configuration and map unavailable/forbidden models to typed errors.
- Hotkey semantics are stored as a bounded string but will be validated in Milestone 6.
- Actual language/model behavior remains unverified until Groq milestones 4 and 7.

## Next milestone

Milestone 3 — Safe audio vertical slice. This milestone requires real Windows microphone
interaction before it can be declared complete.

## Milestone 3 plan

1. Record the Windows audio backend and stable-identity decisions in ADRs.
2. Add typed device metadata, metadata-only enumeration, deterministic identity resolution,
   and explicit ambiguity/not-found outcomes.
3. Implement one single-owner bounded capture lifecycle with idempotent cleanup, late-frame
   rejection, and fake-backend contract tests.
4. Implement raw float32 signal metrics, validation categories, and non-mutating resampling.
5. Add a concrete shared-mode Windows capture adapter without any audio-setting mutation.
6. Run all automated gates and an opt-in device enumeration smoke test.
7. Pause only for explicit real-microphone selection and the required repeated-capture test.

## Milestone 3 automated evidence (hardware gate pending)

- Date: 2026-08-03
- Scope implemented: metadata-only device catalog, non-index stable preference keys,
  ambiguity-safe resolution, connection hints, one-owner bounded capture, idempotent cleanup,
  callback status capture, raw metrics, validation categories, and linear mono resampling.
- Runtime dependency: `sounddevice` 0.5.x, isolated behind `AudioBackend` and documented in
  `docs/adr/0003-windows-audio-backend.md`.
- Stable identity limitations and no-fallback behavior are documented in
  `docs/adr/0004-stable-microphone-identity.md`.
- The local metadata-only smoke test enumerated 14 input representations across MME,
  DirectSound, WASAPI, and WDM-KS, including built-in and Bluetooth metadata. It opened zero
  streams and made no Windows audio changes.
- A Realtek WASAPI endpoint is available for an explicit first hardware test as
  `metadata:v1:a0c94924e767bb9580da02aa`.

### Automated commands and results

```powershell
python -m pip install -e ".[dev]"
.\scripts\run_checks.ps1
python -c "from wispernext.audio.backend import SoundDeviceBackend; ..."
```

- `ruff format --check`: 50 files already formatted.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 21 source files.
- `pytest -m "not hardware"`: 200 passed, 1 hardware test deselected.
- The PowerShell check scripts now propagate native command failures through
  `$LASTEXITCODE`; a mypy failure can no longer be masked by a later passing pytest command.

### Hardware gate

Real capture and the required 100-cycle test pass on the explicitly selected Realtek WASAPI
endpoint. The user then verified that Windows Sound Recorder could record and play back speech
after the test. No broader USB/Bluetooth hardware reliability claim is made.

### Hardware attempt — 2026-08-08

- User explicitly selected the Realtek WASAPI microphone with stable identity
  `metadata:v1:a0c94924e767bb9580da02aa` and authorized one 1-second capture.
- Fresh resolution found exactly one matching endpoint at runtime index `19`; the earlier
  metadata inventory had placed the same stable identity at index `12`, confirming that the
  persisted identity survives a runtime-index change.
- `sounddevice.RawInputStream` failed during construction with PortAudio error
  `Invalid device` (`PaErrorCode -9996`). No capture stream was returned, no audio frames were
  collected, and no Windows audio settings were changed.
- The service returned a recoverable `AudioSessionError`, did not try another endpoint, and
  did not automatically reopen the selected endpoint.
- A metadata-only follow-up still found the same endpoint: Windows WASAPI, 48 kHz, two input
  channels. This does not prove that the endpoint can be opened.
- This failure was produced by sandboxed device access, not by an unsupported mono/stereo
  format. It remains valid recoverable-error evidence.

### Successful hardware retry — 2026-08-08

- `sounddevice.check_input_settings` confirmed that the selected Realtek WASAPI endpoint
  supports mono and stereo float32 capture at 48 kHz.
- An explicitly approved unsandboxed 2-second capture succeeded on the same stable identity
  at runtime index `19`: 96,000 frames, RMS `0.00018477`, peak `0.00605236`, clipping ratio
  `0.0`, and no callback status flags.
- Validation returned `WEAK_SIGNAL` because almost no speech was present; this is a signal
  result, not a stream failure. Audio was not saved.
- The opt-in hardware test completed 100 sequential open/capture/stop/close cycles on the
  same endpoint: `1 passed` in 51.91 seconds. Each capture produced frames; no fallback device
  was opened.
- No Python, WisperNext, or PortAudio test process remained after completion.
- The only test warning concerned denied creation of `.pytest_cache`; it did not affect audio
  capture or the test result.
- The user confirmed that Windows Sound Recorder successfully recorded and played back speech
  after the 100-cycle test.

### Milestone 3 completion

- Date: 2026-08-08
- Milestone commit: the `test: verify safe Windows audio lifecycle` commit containing this
  final evidence.
- Exit condition satisfied for the selected built-in Realtek microphone: 100 sequential
  recordings completed without preventing subsequent recording in an independent application.
- Automated fake-backend contracts and the real hardware result support the single-owner,
  exact-device, bounded-capture, idempotent-cleanup behavior.
- Residual hardware scope: USB and Bluetooth capture, disconnect/reconnect, suspend/resume,
  and other required matrix scenarios remain explicitly unverified until later reliability
  milestones. They are not claimed as working.

## Milestone 3 next milestone

Milestone 4 — Groq transcription. A real API smoke test will require explicit use of the
user-controlled Groq credential; normal CI will use fakes and make no live cloud calls.

## Milestone 4 plan

1. Add an explicit microphone-selection mode: `system_default` by default or a manually
   persisted stable device identity, with no physical-device fallback.
2. Migrate settings schema v1 to v2 atomically and test both selection paths.
3. Add the official Groq Python SDK behind a typed transcription port.
4. Encode validated mono float32 audio to an in-memory 16 kHz PCM WAV; never upload weak,
   empty, clipped, or too-short captures.
5. Configure bounded connect/read/write/total timeouts and one SDK-managed retry for transient
   connection, timeout, 408, 409, 429, and server failures only.
6. Map provider failures to privacy-safe typed results without logging audio, keys, or text.
7. Cover behavior with fakes/mocked SDK responses; normal CI must make zero Groq calls.
8. Run a single user-authorized live transcription smoke test with the process-scoped key,
   record only metrics/status (not dictated text), then complete, commit, and push.

## Milestone 4 initial evidence

- Date: 2026-08-08
- `WISPER_GROQ_API_KEY` is configured in the current process environment and has the expected
  `gsk_` shape. Its value was not displayed, logged, copied, or written to settings.
- No Groq credential exists in User/Machine environment scope or in a Credential Manager
  target containing `groq`. A normally launched installed app may therefore need persistent
  secure-key setup later; the current development process can use the existing key.
- Official Groq documentation currently lists `whisper-large-v3-turbo` as multilingual STT,
  recommends 16 kHz mono preprocessing, and supports direct WAV uploads.

## Milestone 4 completion

- Date: 2026-08-08
- Scope: system-default/manual microphone selection policy, settings schema v2 migration,
  read-only microphone catalog, validated in-memory PCM16 WAV preparation, official Groq SDK
  adapter, bounded timeouts and retry, privacy-safe typed failures, and lazy composition.
- Architecture: `docs/adr/0005-groq-transcription-provider.md` records the Groq-only provider,
  model, privacy, retry, timeout, and verification decisions.
- The default-device smoke resolved Windows default to `Depstech webcam MIC`. Its 5.899-second
  capture was correctly categorized `WEAK_SIGNAL` (`RMS 0.00050819`, peak `0.00854492`) and
  caused zero Groq uploads.
- The user had explicitly selected the Realtek WASAPI endpoint for the manual path. Its
  6.0-second capture was `VALID_AUDIO` (`RMS 0.06466251`, peak `0.41552398`, clipping `0.0`).
  One live Groq request succeeded and returned 71 transcript characters. Neither transcript
  content nor API-key content was printed, logged, or persisted.

### Automated commands and results

```powershell
python -m ruff format --check .
python -m ruff check .
python -m mypy src
python -m pytest -m "not hardware"
python scripts/run_live_transcription_smoke.py --seconds 6
python scripts/run_live_transcription_smoke.py --seconds 6 --microphone-id <stable-id>
```

- `ruff format --check`: passed.
- `ruff check`: passed.
- `mypy src`: passed with no issues in 25 source files.
- `pytest -m "not hardware"`: 229 passed, 1 hardware test deselected.
- Unit tests use fakes/mocked SDK objects and make zero cloud requests.

### Residual risks and unverified assumptions

- The settings UI does not yet expose key replacement/deletion, although the tested credential
  service supports both operations.
- The synchronous Groq SDK call cannot be cancelled after dispatch; strict total/read/write/
  connect timeouts bound it instead. Controller-level background execution belongs to the UI
  integration milestone.
- The current Windows default microphone is too quiet for reliable transcription. Wisper does
  not change it; manual Realtek selection works and remains the safe choice for now.
- Provider availability, rate limits, and model permissions remain external runtime conditions.

### Windows Credential Manager follow-up — 2026-08-08

- Added a native, dependency-free Generic Credential adapter using `CredReadW`, `CredWriteW`,
  `CredDeleteW`, and `CredFree`.
- Persisted the existing process key under the user-scoped target `WisperNext/GroqApiKey` and
  verified an exact in-memory round trip without printing or writing the value elsewhere.
- Removed `WISPER_GROQ_API_KEY` from a child-process environment and successfully authenticated
  to Groq using only Credential Manager; the account returned 15 visible models.
- Wisper now prefers Credential Manager and uses the environment variable only as a development
  fallback. Explicitly injected test environments remain isolated from the real Windows store.

## Milestone 4 next milestone

Milestone 5 — Clipboard delivery with verification and conservative optional auto-paste.

## Agent update format

For every milestone, replace or extend this file with:

- Date and commit SHA
- Scope completed
- Files changed
- Commands run
- Automated results
- Hardware results
- Unverified assumptions
- Residual risks
- Next milestone

## Ukrainian recognition quick fixes — 2026-10-27

- Default transcription model is `whisper-large-v3` (Groq lists 10.3 % WER against 12 % for
  Turbo). Settings schema 6 moves the old Turbo default to it; an explicit Turbo value saved
  under schema 6 stays.
- Whisper receives a short Ukrainian style prompt with grammatical punctuation and common
  technical words. Requests use `verbose_json`; segments with Whisper's no-speech scores,
  4+ word echoes of the prompt, and trailing subtitle lines after real speech are dropped.
- Audio up to 24 MB goes to Groq at its native rate, so Groq's filtered resampler runs.
  Longer audio uses the local resampler, which now applies a triangular low-pass filter
  (a 10 kHz tone falls from 0.307 to 0.079 RMS).
- The wording gate accepts split or merged words with the same letters, one-sound fixes of
  short words, and removal of hesitation sounds. Negations, pronouns, insertions, and other
  deletions still fall back to the raw transcript.
- The formatting prompt punctuates by grammar instead of pauses and removes commas grammar
  does not require. A Groq `json_validate_failed` answer is logged as `invalid_output` and
  retried once.
- Checks: Ruff, mypy, and 479 non-hardware tests passed. A live Groq run fixed merged words,
  pause commas, and hesitation sounds on synthetic Ukrainian text. On 4 s of pure noise,
  Whisper still returned "Дякую за перегляд!" with a no-speech score of 0.35; this case is
  not solved. No user recordings were tested.
- The desktop shortcut now starts this checkout with `.venv` (Python 3.12, editable install).
  The separate unpublished copy under `C:\Users\Oleksandr\WisperNext` was moved to the
  Recycle Bin; its code changes were already present here. Settings schema 6 is not
  readable by builds older than this one.
