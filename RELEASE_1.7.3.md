# W.R.A.I.T.H. 1.7.3 beta — distinguish telemetry and action authentication

The 1.7.2 error message was ambiguous because the application checked the action list before opening the telemetry stream. A denial on the action-list RPC prevented the telemetry stream from being tested. This release authenticates the telemetry stream first. After the first real frame, it discovers actions separately. A failed action-list call cannot prevent read-only telemetry; failed actions remain unavailable and no commands are sent. The exact bundled SDK authentication format remains unchanged (authorization metadata, Bearer prefix, current game passphrase). No authentication bypass or guessing is performed.

The local gRPC connection now disables HTTP proxies explicitly. Stream status distinguishes UNAUTHENTICATED, PERMISSION_DENIED, RESOURCE_EXHAUSTED, UNAVAILABLE, and a port that is not ready. A rejection pauses attempts until the user reconnects or enters a different passphrase. Settings > Game API > COPY TELEMETRY DIAGNOSTICS puts the safe endpoint, stream status, action-list outcome and current status into the clipboard and log. No passphrase or raw RPC response is included.

## Try it
1. Close WRAITH and extract this ZIP to a new folder; run Install.bat then Launch.bat.
2. Fully exit Star Citizen, ensure only the intended 5.0 client is running after relaunch, and verify local access and telemetry are enabled. Spawn into the game.
3. Regenerate the passphrase in the game, then enter the exact current one into WRAITH Settings > Game API > Save Authentication / Reconnect. Do not share it.
4. If not connected, use COPY TELEMETRY DIAGNOSTICS and send the output. Compare with the official SDK Telemetry Viewer on the same PC if available. If the viewer also fails, investigate the game build/service and current passphrase before changing API formats.

232 tests pass including five new mocked transport tests. Three existing SDK test modules remain unrun in this environment because grpc/protobuf are missing. Real Windows credential storage, actual live game behavior and compiled EXE are unverified. This release does not establish the original root cause or promise the game will accept a passphrase.
