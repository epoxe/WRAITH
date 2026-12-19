# W.R.A.I.T.H. 1.7.2 beta — telemetry authentication repair
The previous save dialog treated every exception as a credential error and blocked reconnecting when persistence failed. The exact Windows exception reported by the user's computer was not available.

Changes:
- Accept surrounding clipboard whitespace, validate the passphrase and keep the official SDK's exact authorization metadata: authorization: Bearer <passphrase>.
- Save through pywin32 first, then try the native Windows Credential Manager API if that fails. Verify the stored value by reading it back.
- If persistent storage fails, hold the new passphrase in process memory and reconnect anyway. Never write it to settings.json, logs or a plaintext file.
- Clearly report persistent vs session-only storage; show a safe Windows error code when available. A successful save does not imply authentication succeeded.
- Keep rejection status visible until a new credential is supplied; avoid a channel-close race during reconnect.
- Keep existing voice engines, memory, telemetry schema and other settings from 1.7.1.

Install: close old WRAITH, extract this ZIP into a new folder, run Install.bat, then Launch.bat. If you want a new EXE run Build_EXE.bat on Windows. Existing local data remains in %LOCALAPPDATA%\EPOXE AI. To reconnect enter the current game passphrase in Settings > Game API, then click Save Authentication / Reconnect. Local Services Access should remain Local Only, Game Telemetry should be Yes; Game Telemetry Actions should be Yes if using controls. A passphrase is required by the bundled SDK. If it appeared in a screenshot or was shared, regenerate it in the game and use the new one.

227 automated tests passed, including 8 new storage/error/UI tests. Three unchanged SDK test modules could not run due to missing grpc/protobuf in this environment. Windows Credential Manager, native API execution, real game authentication and EXE build still require verification on Windows. This ZIP is source and scripts, not a compiled Windows EXE.
