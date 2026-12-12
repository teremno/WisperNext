# Install WisperNext on Windows

[Back to README](../README.md)

You need Windows 10 or 11, 64-bit Python 3.12 or 3.13, Git, an internet connection,
and an API key for the recognition provider you plan to use. Windows 11 is the tested platform.
WisperNext currently installs from source; a production installer is not available.
The application is free and open source. Groq's Free Plan supports the required models
within its [usage limits](https://console.groq.com/docs/rate-limits). A paid Groq plan
may incur charges under Groq's [billing terms](https://console.groq.com/docs/billing-faqs).

## Download and install

Open PowerShell. For every code block below, click its copy button, paste it into PowerShell, and
press Enter.

### 1. Download WisperNext

```powershell
git clone https://github.com/teremno/WisperNext.git
cd WisperNext
```

### 2. Create the Python environment

For Python 3.13:

```powershell
py -3.13 -m venv .venv
```

If this succeeds, continue to step 3.

If Python 3.13 is unavailable and you have Python 3.12, use this command instead:

```powershell
py -3.12 -m venv .venv
```

Python 3.14 and later are not supported yet.

### 3. Install the application

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e .
```

When the last line says `Successfully installed wispernext`, installation is complete.

## Add provider keys

Launch WisperNext and open **Settings → API keys…**. Select Groq, AssemblyAI, ElevenLabs
or Soniox, paste the key into **New API key** and click **Save key**. The app stores the key
in Windows Credential Manager for the current Windows user. Previously saved keys are
picked up automatically. For links, permissions, replacement, deletion and recovery,
see the [Windows and provider key guide](WINDOWS_GUIDE.md).

## Available microphones

Settings shows active Windows WASAPI input endpoints. Other audio interfaces can expose
duplicate aliases and disconnected driver entries; these are excluded. An active virtual
input still counts as an available Windows endpoint.

Use **Refresh list** after connecting or disconnecting a microphone. Finish recording
first: refreshing cannot restart the audio runtime while a capture stream is owned.
The next recording also refreshes device metadata. Refresh never opens a test recording
or changes Windows audio settings.

If a saved manual microphone disappears, its unavailable status appears as a placeholder,
not a selectable device. The preference is retained until you explicitly choose an available
microphone or the system-default policy. A manual preference saved through an older MME,
DirectSound or WDM-KS entry must be reselected from the current list after this update.

WASAPI active means Windows reports the endpoint as present and enabled; it does not prove
microphone permissions or signal quality. Capture errors and audio validation remain in place.
See [Microsoft's endpoint-state definition](https://learn.microsoft.com/en-us/windows/win32/coreaudio/device-state-xxx-constants).

## Launch WisperNext

```powershell
.\.venv\Scripts\pythonw.exe -m wispernext
```

Press Enter once. PowerShell does not show a success message; after a few seconds, the floating
microphone button and a system-tray icon appear. You may then close PowerShell. Use the floating
button or `F8`; right-click the button, or use the system-tray icon, to open Settings.

If the floating button is ever hidden by a display, sleep, or desktop change, open the system-tray
menu and select **Show microphone button**. WisperNext also repairs hidden, off-screen, and lost
always-on-top state automatically.

Create a desktop shortcut with:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\create_development_shortcut.ps1
```
