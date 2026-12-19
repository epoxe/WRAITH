# W.R.A.I.T.H. 1.7.7 beta — spectral sound design

Based on 1.7.6. The former droid chirps are replaced by original, locally synthesized sound effects:

- Conversation request: short corrupted radio transmission (0.20–0.29s).
- Game command accepted: deep metallic gong (0.56–0.78s). As before, this acknowledges the API response and does not guarantee state; subsequent telemetry can confirm it. Genuine failures are spoken instead.
- Idle: randomized maniacal digital laughter, robotic sigh, spectral whisper or electrical fault, after a quiet 2–3 minutes.
- Combat: low mechanical growl on a newly detected threat episode, with 45-second cooldown and an eight-second quiet-window deadline. Uses existing damage/confirmed threat annunciator logic, not enemy targeting or guesses.
- Tracked mission objectives completed: sinister digital laugh following the existing mission announcement if playback is still timely. The bundled SDK has no enemy-kill confirmation, so no kill-specific laugh has been implemented.
- Simulated corruption reset: short electrical malfunction sound (not a real malware or computer fault).

All seven sounds are under one second, pitch and timing vary, and the avatar retains its glitch animation during effects. Existing audio volume (zero is silent) applies; priority warnings interrupt optional sound playback. Idle and event sound switches are under Settings > Audio; the latter defaults on. Professional personality disables spontaneous event effects. The question acknowledgment switch remains independent from successful commands.

A sound selector and Test sound button let you try all seven sounds. Example WAV files are also included in Sound_Previews for listening outside the app. Sounds are generated using the Python standard library and existing audio playback dependency; no audio model or external recordings required.

Installation: close Wraith, extract ZIP, run Install.bat then Launch.bat. For executable installations rebuild with Build_EXE.bat. Existing local settings, memory, authentication and API command verification remain unchanged.

Validation: 265 automated tests passed, including five new tests for the effects, combat scheduling and priority interruption. Three SDK modules remain unrun because gRPC/protobuf are unavailable in the development environment. Actual Windows speaker playback and live game events have not been tested. The archive includes source code and build scripts, not a precompiled Windows executable.
