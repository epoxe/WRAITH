# W.R.A.I.T.H. 1.7.4 beta — communications, fuel and quantum fixes

Based on 1.7.3, with the confirmed working Star Citizen 5.0 passphrase/transport preserved byte-for-byte.

## Communications
- Fixed a NameError in FlightLog.threshold(): when the game reports a player name, the old function referenced a non-existent report list. The unhandled exception stopped the single Tk polling loop and could freeze communications, telemetry dashboards and navigation alerts.
- Communications and telemetry now have independent scheduled callbacks, rescheduled in finally blocks. Processing errors produce a rate-limited diagnostic (exception type and code location only), not an indefinitely stopped log.
- Typed and recognized voice questions appear on acceptance instead of waiting for the speech/AI worker. Responses still log as soon as generated, before audio.
- Auto-scroll to the newest entry and prune older lines to bound widget size (over 3,000 lines, trim to roughly 2,500). This only affects the on-screen session transcript, not the Captain database or flight statistics.

## Fuel alerts
- Hydrogen and quantum warnings require an explicit powered-on powerplant and eight seconds of uninterrupted startup grace. A low/critical fuel reading must remain present at the same severity for another two seconds before warning. A one-frame zero cannot trigger a false alarm.
- Re-arm the startup gate on seat transition, ship change, reconnect or power loss. If power state is not available, suppress fuel warnings rather than infer readiness. An actual empty tank still warns after the grace and confirmation intervals. Other threat and survival warnings are unchanged.
- Predictive fuel trends respect the same startup gate.

## Quantum transit
- Detect the official QuantumTravelState TRAVELING enum (4). A destination is optional: wait up to two seconds for destination/ETA, then announce even if either field is absent.
- Record detection in the communications window immediately if an announcement is delayed. Prioritize the pending navigation notice before routine status comments and banter, but after urgent warnings and active conversation.
- Keep the notice pending throughout a reported active jump rather than expiring after 30 seconds; refresh ETA from the most recent frame when speaking. If destination/ETA becomes available after the initial announcement, give a follow-up without repeating already-reported fields. Brief field loss does not cause repeated jump announcements. If travel ends before the notice can be delivered, discard the now-stale announcement.
- No guessed destination, ETA, or arrival success, and no game action is triggered automatically.

## Install
Close the previous application, extract ZIP to a fresh folder, run Install.bat then Launch.bat; or build the Windows EXE using Build_EXE.bat. Existing local settings, memory, credentials and models stay under %LOCALAPPDATA%\EPOXE AI. No passphrase changes needed if the saved credential still matches the game.

## Validation
242 automated tests passed, including ten new regression tests covering the chat polling loops, immediate input display, player-name crash, fuel grace/confirmation, missing power, quantum detection without destination, delayed delivery, late details and duplicate suppression. Three unchanged SDK test modules still cannot load in the Linux test environment because gRPC/protobuf are absent. No native Windows UI/audio, live-game integration or Windows EXE build was exercised here. The archive contains source and Windows installation/build scripts, not a prebuilt EXE.
