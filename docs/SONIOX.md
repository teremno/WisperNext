# Soniox • Ukrainian live

1. Open **Settings → Microphone → Speech recognition** and choose
   **Soniox • Ukrainian live**. Enable **Automatically paste recognized text**
   if you want the final transcript in your text field, then click **Save**.
2. Place the cursor in a text field and start recording with the microphone
   button or hotkey. The WisperNext preview shows confirmed text and puts
   tentative words in italics.
3. Press the same control to stop. After Soniox finishes, WisperNext pastes
   the final text once if the original window is still active. The preview
   closes after a successful paste.
4. If paste is skipped, the preview provides **Copy text**. After a
   connection loss, it preserves the words already confirmed by Soniox.

## API key

Open **Settings → API keys…**, choose **Soniox • Ukrainian live**, and save the
key in **New API key**. The key needs **Speech-to-text, real-time → Access**
on a **United States** project. The existing `WisperNext/SonioxApiKey` record is
picked up automatically. [All provider keys](WINDOWS_GUIDE.md)

The process environment variable `SONIOX_API_KEY` is also supported.
Windows Credential Manager takes precedence. The mode reads the key at
Start and streams audio to the [metered Soniox API](https://soniox.com/pricing).

## Protocol

WisperNext streams mono float32 little-endian PCM at the selected
microphone's sample rate over a direct WSS connection. It restricts recognition
to Ukrainian with `language_hints: ["uk"]` and `language_hints_strict: true`.
Stop closes the microphone, drains the audio queue, and sends an empty
text frame. The receiver waits for `finished` up to its timeout. The
`websockets` library handles TLS, WebSocket frames, and the Authorization header.
[Soniox WebSocket reference](https://docs.soniox.com/stt/api-reference/websocket-api)
