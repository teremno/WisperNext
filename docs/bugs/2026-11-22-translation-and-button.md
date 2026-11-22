# Translation fallback and floating button audit

Date: 2026-11-22. Scope: local Windows checkout and current per-user settings/logs.

## Verified evidence

- The desktop shortcut points to this checkout's `.venv/Scripts/pythonw.exe -m wispernext`.
  The old `C:/Users/Oleksandr/WisperNext` copy no longer exists.
- Current settings: input `uk`, output `en`, formatting on, automatic paste on,
  floating button on; Whisper `whisper-large-v3`, text model `openai/gpt-oss-120b`.
- Retained diagnostics for November 22 contain four English text-processing operations:
  two successes and two `unsafe_response` fallbacks after two attempts each.
  Both final fallbacks were incorrectly followed by `dictation_complete: success`.
- There were three manual button recoveries that day. The logs do not record the
  pre-recovery window state, so their individual causes cannot be reconstructed.
- Reproduced with disposable native Windows windows: another topmost window can cover
  the microphone while both `IsWindowVisible` and `WS_EX_TOPMOST` remain true. The old
  watchdog therefore takes no action. Microsoft documents that `IsWindowVisible`
  can return true for a completely obscured window.
- The native minimization smoke also reproduced focus theft via `QWidget.showNormal()`.

## Local changes

- Translation fallback keeps the original in the clipboard but skips automatic paste.
  A tray warning explains the failure and the recovery path. The microphone retains an
  error appearance and description until the next recording; a subsequent successful
  dictation clears it. Same-language formatting still permits original-text delivery.
- Completion diagnostics use `fallback` when optional processing failed. An additional
  bounded `validation_failure` category distinguishes language, wrapper, literals,
  unchanged text, source characters, length, and wording rejection without recording text.
- Translation instructions explicitly preserve literal digit formats and question marks
  to match the existing validation contract. Safety gates were not relaxed.
- The one-second visibility watchdog checks the native minimized state and center-point
  occlusion as well as Qt visibility, geometry, native visibility, and topmost state.
  Recovery uses `SW_SHOWNOACTIVATE` and `SWP_NOACTIVATE`; it does not call `showNormal()`.
  The timer avoids open Qt popup menus and stops at shutdown.
- Saving the button visibility option now consistently enables or disables recovery and
  shows or hides the button. Previously unchecking it left the old recovery state enabled.

## Verification

- Python 3.12.14 and 3.13.7: 485 non-hardware tests passed on each; one hardware test excluded.
- Ruff lint and format check passed; mypy passed on both Python versions.
- `scripts/run_button_recovery_smoke.py`: eight checks passed, covering occlusion with
  topmost still set, minimization, hidden state, and foreground preservation.
- `scripts/run_desktop_smoke.py`: actual desktop composition started and closed cleanly;
  the singleton was available immediately before that test.
- No provider request, real microphone recording, or user clipboard operation was made.
- After verification, started the updated app from this checkout (no existing primary
  instance was running). Confirmed singleton ownership and the live microphone window's
  native visible/topmost/non-minimized/unobscured state. Windows DPI scaling changes its
  native dimensions, so the probe did not assume a physical size of exactly 64 pixels.

## Remaining limits and other findings

- Old `unsafe_response` logs do not reveal which validator rejected a translation. There
  is no basis to claim that those particular provider responses were correct or incorrect.
  The next rejection can be diagnosed by category, without storing personal dictation.
- Language codes supplied by the model are not an independent semantic/language check.
  Validated output does not prove a complete and faithful translation.
- Recovery is bounded by the event loop and the one-second timer, not literal perpetual
  visibility. Lock screen, UAC secure desktop, other virtual desktops, exclusive fullscreen,
  GPU composition failures, and a hung/terminated process are outside this verification.
  Win+D and sleep/resume were not exercised against the user's desktop in this audit.
- Empty transcription is still mapped to "Groq is unavailable", even when no speech was
  recognized. That message needs a separate error mapping.
- The 1800-second recording limit can exceed the application's native upload threshold
  even after fallback to 16 kHz PCM16 (about 57.6 MB). There is no final encoded-size gate
  in the transcription service. Upload limits need bounded recording/chunking policy.
- No live translation quality, WER, or real microphone/paste acceptance was measured here.

## Relevant sources

- https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-iswindowvisible
- https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwindowpos
- https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-windowfrompoint
- https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindow
