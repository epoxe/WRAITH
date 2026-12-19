# W.R.A.I.T.H. 1.7.6 beta — command recognition and feedback

Based on 1.7.5, retaining prior alert cooldown, authentication, communications, fuel startup and quantum event fixes.

- A successful Star Citizen API acknowledgement produces one confirmation chirp and a "Command accepted." log entry. It is not treated as an error when state is missing.
- For observable state changes (landing gear, VTOL, lights, master mode and relevant power states), W.R.A.I.T.H. checks fresh telemetry in the background for up to 12 seconds. Successful observation adds a "CONFIRMED" log entry without additional speech or chirps. A lost connection, changed ship/seat, or timeout clears the check quietly; it never sends a second command.
- Commands without observable state (such as ATC requests) acknowledge successful API acceptance, without implying the game action has been independently confirmed. API rejections or unavailable actions are still spoken. The NAV master-mode comparison now uses the official SDK enum VEHICLE_MASTER_MODE_NAVIGATION.
- Known speech inflections, polite prefixes, common gear phrases and unambiguous one-word typos are supported. Examples: "deploying landing gear", "retracting landing gear", "deply landing gear", "requesting takeoff", "switching to NAV mode". The recognized canonical intent is sent, preserving explicit deploy/retract and NAV/SCM direction. Negated, conditional, compound or unclear commands are not automatically executed.

Installation: close W.R.A.I.T.H., extract to a new folder, run Install.bat, then Launch.bat. If using an EXE, rebuild with Build_EXE.bat. Existing local settings, database, and authentication remain unchanged.

Validation: 260 automated tests passed, including 11 new regression tests. Three existing SDK test modules could not run because grpc and protobuf are unavailable in the development environment. Windows execution and live Star Citizen testing remain outstanding. Source and installation/build scripts are included; no precompiled EXE is included.
