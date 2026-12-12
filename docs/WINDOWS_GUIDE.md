# WisperNext on Windows

[Watch the 47-second quick-start video](assets/wispernext-quick-start.mp4) for a tour of the English interface. The dictation sequence is simulated.

## Launch and choose recognition

1. Open the **WisperNext** desktop shortcut. The floating microphone button
   appears on screen and the WisperNext icon appears in the Windows system tray.
2. Right-click either icon and open **Settings**.
3. Under **Microphone → Speech recognition**, select a provider. New profiles
   start with **Groq Whisper**.
4. Set the microphone, shortcut, and **Automatically paste recognized text**
   as needed. Click **Save**. The app remembers your choice after restart.

| Provider | Where to create the key | Permissions and behavior |
| --- | --- | --- |
| Groq Whisper | [Groq Console → API Keys](https://console.groq.com/keys) | Click **Create API Key**. Groq handles recognition and the optional formatting or translation stage for batch providers. |
| AssemblyAI Universal-2 | [AssemblyAI Dashboard → API Keys](https://www.assemblyai.com/dashboard/api-keys) | Create a key for prerecorded recognition. WisperNext uses the [EU endpoint](ASSEMBLYAI.md). Optional formatting and translation use Groq. |
| ElevenLabs Scribe | [ElevenLabs → API Keys](https://elevenlabs.io/app/api/api-keys) | Give the key **Speech to Text → Access**. Optional formatting and translation use Groq. [Provider setup](ELEVENLABS.md) |
| Soniox • Ukrainian live | [Soniox Console](https://console.soniox.com/) → **Project → API keys** | Use a **United States** project for the endpoint used by WisperNext. Turn off **Full access** and set **Speech-to-text, real-time → Access**. [Permissions](https://docs.soniox.com/authentication/api-key-permissions) · [Regions](https://docs.soniox.com/data-residency#regional-endpoints) |

## Add, replace, or remove a key

1. Open **Settings → API keys…** and choose the provider.
2. Paste the key into **New API key**. The field masks the characters.
   Click **Save key**. For an existing local record, click **Replace key**
   and confirm the replacement.
3. When the status confirms the key was saved in Windows Credential Manager,
   close the dialog. The next request uses the new key.
4. To remove an entry, select the provider, click **Delete local key**, and
   confirm. This removes that provider's entry for the current Windows user.
   Use the provider's console to revoke the key itself.

**Tab** moves through provider selection, the key field, save, delete, and close.
**Shift+Tab** moves in the opposite direction. WisperNext loads existing Windows
credentials automatically and keeps the editor empty when opening or switching
providers. The saved status reflects the local record. The provider checks
validity, permissions, and quota when the next request runs.

The status also shows the name of any available process environment variable.
The local record takes precedence. Removing it allows an external key for the
same provider to take effect on the next request.

| Provider | Windows Credential Manager target | Environment variables in lookup order |
| --- | --- | --- |
| Groq | `WisperNext/GroqApiKey` | `WISPER_GROQ_API_KEY` |
| AssemblyAI | `WisperNext/AssemblyAIApiKey` | `WISPER_ASSEMBLYAI_API_KEY`, `ASSEMBLYAI_API_KEY` |
| ElevenLabs | `WisperNext/ElevenLabsApiKey` | `WISPER_ELEVENLABS_API_KEY`, `ELEVENLABS_API_KEY` |
| Soniox | `WisperNext/SonioxApiKey` | `SONIOX_API_KEY` |

## Dictate with Soniox

Place the cursor in a text field. Start and stop dictation with the microphone
button or your shortcut. The Soniox preview shows Ukrainian text during
recording. After Stop, WisperNext pastes the final text once when auto-paste is
enabled and the original window is still active, then closes the preview.
If paste is skipped, the preview keeps the text available for copying.
This mode sends audio directly to Soniox and inserts the recognized Ukrainian
text. [Soniox protocol and behavior](SONIOX.md)

## Restore launch or resolve a key error

- If the system tray icon is present, choose **Show microphone button**.
  Starting from the shortcut again leaves the existing instance running.
- If the app fails to start after an update, finish dictation, exit through
  the tray, and run `.\.venv\Scripts\python.exe -m pip install -e .`
  from the installation directory. Then open the usual desktop shortcut.
  [Windows installation and shortcut recovery](INSTALL_WINDOWS.md)
- If the provider rejects the key, check the selected provider in **API keys**.
  For Soniox, check **Speech-to-text, real-time** in the provider console.
  You can replace a key without reinstalling WisperNext.
- For a local rollback, finish dictation, exit WisperNext through the tray, and
  follow the instructions in the backup directory made before the update.
  Your application profile is at `%LOCALAPPDATA%\WisperNext\settings.json`.
  Provider keys remain in Windows Credential Manager.
