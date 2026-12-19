## Current release: 1.7.16 beta
See RELEASE_1.7.16.md for session welcome briefing.
See RELEASE_1.7.14.md for audio settings fix.
See RELEASE_1.7.13.md for alert timing and high-G commentary.
See RELEASE_1.7.9.md for clean audio cues.
See RELEASE_1.7.6.md for forgiving voice commands and asynchronous API state verification.
See RELEASE_1.7.5.md for repeated tactical and damage warning cooldowns.
See RELEASE_1.7.4.md for communications, startup fuel and quantum fixes.
See RELEASE_1.7.3.md for separate stream and action diagnostics.
See RELEASE_1.7.2.md for telemetry credential storage and session-only fallback.
See RELEASE_1.7.1.md for new voice engines, installation and verification. Older Piper-only information below describes previous releases.
See RELEASE_1.7.0.md and RELEASE_1.6.1.md for authentication and setup.

# W.R.A.I.T.H. v1.3.9 — Star Citizen 5.0 only

Settings → Damage Warnings → Remind below 75% controls Hunger and Thirst independently. Both default on. Each reminder waits for a quiet moment and resets when its gauge reaches 75% or higher. Requires game vitals telemetry.

Type **ship diagnostics** while seated at the controls. PILOT ONLY means no fresh vehicle section. NO SHIP STATE means a vehicle section lacks state. PARTIAL SHIP means shields or hull are unavailable. SHIP means both are readable. No values are inferred from pilot health.

## Flight telemetry and conversation

From 1.2.2, close Wraith and copy app.py, core.py, neural_voice.py and flight_events.py into the existing folder. Run Launch.bat. Rebuild compiled installations. No new dependencies.

Heart rate is the in-game character's BPM. Signed G-force comes from vehicle.state.flight.instruments.g_meter.current. Missing readings show a dash. Say “flight report” or “peak G”. The peak tracks absolute load for the current ship in this session. Ship identification depends on telemetry and may be unavailable.

At 5 G in either direction for 0.4 seconds, Piper uses faster pacing for new conversational replies. Below 3.5 G the event resets. Eligible maneuvers have a 55% chance of a remark. First ship detection and ship changes have a 75% chance after 1.5 seconds. A 90-second shared cooldown limits chatter. Damage suppresses comments for 15 seconds. Disable spontaneous lines under Settings > High-G and new ship conversation. Answer with the usual wake word or Left Alt. Event lines are picked locally, while follow-up conversation uses the usual chat connection.

## Warning voice

To upgrade from v1.2.1, close Wraith, replace app.py, ship_alerts.py and neural_voice.py, and restart Launch.bat. If you run a compiled executable, rebuild it. Open Settings > Damage Warnings > Test Alert to hear a simulated critical alert.

Alerts load a second instance of the same local Piper model so they can play while a question is being processed. This increases memory usage. Depth and volume follow your settings. Standard alerts use your usual speed. Shield emergencies shorten the speech timing by 4%, and hull or pilot emergencies by 8%. Warning lines bypass pitch corruption and personality jokes. A more urgent warning can interrupt a lower priority one. Interrupted conversation remains in the log. The Windows fallback is used when selected or when Piper is unavailable. Actual device latency depends on the PC.

## Live dashboard

From v1.2.0 close Wraith and replace app.py, core.py and ship_alerts.py. Restart with Launch.bat. When actor or vehicle telemetry arrives, Ship Systems shows ship shields, hull integrity, pilot health and aUEC. A dash indicates a missing reading. The row disappears when both feeds are stale. The wallet comes from actor.state.uec_balance and is formatted as an integer. Availability depends on the game build and matching schema.

## Live warnings

Exit Star Citizen and fully quit RSI Launcher. Extract the WRAITH folder over v1.1.1, preserve .venv, and start Launch.bat first. Existing builds using the EXE must rebuild. Allow time for setup before opening the launcher again. Spawn and sit in a ship. Check the TELEMETRY panel and say “damage report”. SETTINGS > DAMAGE WARNINGS > TEST ALERT checks local speech only. Each warning type has its own switch.

The 5.0 listener uses loopback port 2942 and authenticates as described in the v1.3.9 section below. Fresh telemetry can accompany cloud questions; the game passphrase never does.

Warnings compare successive readings. The first observation is a baseline. Hull and pilot health become critical at 30 percent, shields at 25 percent. Repeated warnings are limited to one per channel per eight seconds unless severity increases. Shield drain can be caused by power changes. Known NAV transitions and known disabled shield generators suppress shield alerts. A missing mode or incomplete data can still cause false or missed warnings. Alerts use the selected voice with priority over normal speech. No game action is triggered.

**Warfare & Reconnaissance Autonomous Intelligence for Tactical Hunting**

## Version 1.1

Close the app and extract all files inside WRAITH over your existing folder, keeping .venv. Run Launch.bat. If using an executable, rebuild with Build_EXE.bat. Keep reaper.webp next to avatar.py. No new dependencies.

* In Both or Push-to-talk mode, press Left Alt while Wraith speaks, hold to give a new command and release to send. This does not cancel pending cloud requests. Piper may finish generating the current audio before the worker becomes available.
* Try “Could you contact the tower?” or “Please put the gear down.” Exact configured phrases take priority. Supported variations match locally. Close wording can trigger a request to repeat. A repeat must itself match before any input is sent. Existing toggle keys still depend on the current game state.
* Say “My favorite ship is the Polaris”, “Actually, change that to the Galaxy”, “What is my favorite ship?” or “Forget my favorite ship.” Corrections apply to the last supported preference within three minutes. Other examples include “Call me Rob”, “I usually fly a MOLE” and “My preferred refinery is Levski”. Review records under Settings > Database. General “I prefer” statements share one preference slot. Use “Remember that” to keep individual notes. Saved records are local plaintext and selected records accompany cloud questions. Disable automatic preference capture in Settings to opt out of the new automatic rules. Existing home station and time zone rules remain available.
* Simulated corruption increases by one point per three minutes of running time. The integer level persists between launches. Say “Run system diagnostics” or “Purge corruption”. At 100%, a brief visual reboot resets the counter while controls stay live. Settings can pause the simulation. Existing voice glitches and CRT effects have separate switches.
* Keep the game focused for ship controls. Successful input chirps after key release. Audio and keyboard tests use simulated devices. Check Windows timing in your own setup.

Close W.R.A.I.T.H. and extract all files inside the new WRAITH folder over the existing installation. Keep the .venv folder. Run Launch.bat. For a compiled installation rebuild with Build_EXE.bat. Keep reaper.webp beside avatar.py.

The main terminal uses the entire window again. Settings lets you turn scan lines and occasional interference on or off. Existing preferences, commands and memory are retained.

The supplied reaper artwork is displayed at 256 × 256, with animated eyes, jaw and glitch bands. The wake word remains Wraith. Ask “What does Wraith stand for?” to hear the expansion offline. Settings, controls, memory and account paths remain unchanged. The GIF is a simulation of animation timing using the app renderer.

## Prior releases



**Upgrade from v1.0.13:** Close WRAITH, replace app.py, core.py and controls.py, add control_window.py, then relaunch. Open SETTINGS and click CONTROL COMMANDS. Select a row to edit an existing command, or click NEW to create one. Enter a spoken phrase, optional alternate phrases separated by semicolons or newlines, and a key binding (e.g. n, altleft+n, b@0.65). CAPTURE KEY records a key/chord without sending it to the game; append @seconds for a hold. SAVE COMMAND saves immediately to settings.json and takes effect without restarting. DELETE removes a command and aliases, including defaults, permanently until re-added. Duplicate, reserved or unsupported phrases/keys are rejected. Search filters phrases and keys. All previous bindings are imported from existing settings. The editor supports one explicit key or chord, optionally held 0.1–2 seconds; no multi-step macros, repeated inputs or unattended sequences. Controls still require Star Citizen in the foreground and arming. Successful commands use the droid confirmation chirp, failures speak an explanation. No new dependencies. Windows dialog and capture behavior remain to be tested on a live PC.

**Upgrade from v1.0.12:** Close WRAITH, replace app.py and avatar.py, then relaunch. The top-left character is redesigned as a menacing, original pixel-art reaper with a mechanical scythe, torn cloak, glowing skeletal eyes and a circular HUD. The portrait stays 256 × 256 on screen but now uses a 128 × 128 logical pixel grid (twice the detail in each dimension). Mouth/jaw motion follows speech audio, eyes blink, and the full portrait glitches during chirps and voice faults. A single raster image item keeps redraw work small. All other controls, deeper voice, personality and settings are unchanged. The included animation preview uses simulated timing with the actual portrait renderer, not a live Windows capture.

**Upgrade from v1.0.11:** Close WRAITH, replace app.py and core.py, then relaunch. Controls now start enabled and armed. Existing settings from earlier releases are switched on once without changing other settings or keybinds. To disarm for the current session, uncheck Arm controls (this session) in SETTINGS. For a persistent opt-out set controls_enabled to false in settings.json after the first launch. Only explicit recognized commands while Star Citizen is foreground can send input; all focus and input safeguards remain in place. Verify your custom bindings.

**Upgrade from v1.0.10:** Close WRAITH, replace app.py and avatar.py, then relaunch. The top-left portrait now shows an original hooded ghost with a dark face, luminous eyes, mouth, tattered robe and spectral hands. It uses the same single bright phosphor green on black, at 256 × 256 pixels rather than 140 × 140. The mouth is animated by Piper audio amplitude (activity-based for Windows fallback), eyes blink, and the ghost glitches during chirps and simulated voice faults. The default window opens at 1100 × 880 to accommodate the larger portrait. No new dependencies; Pillow was already part of WRAITH. Beep-only game command confirmations, voice effects, sarcasm and all settings stay unchanged. The included ghost preview uses the actual portrait renderer with simulated speech and glitch timing; it is not a live Windows screenshot.

**Upgrade from v1.0.9:** Close WRAITH, replace app.py, core.py and controls.py, then relaunch. Successful recognized ship commands now give one short droid chirp after sending and releasing the key(s), with no pre-command beep and no spoken response. A failure produces a spoken explanation instead of the success chirp. The terminal keeps a written log. The chirp respects voice volume (0 means silent) and does not depend on the question acknowledgment chirp setting.

New voice aliases: contact ATC, extend/retract landing gear, gear up/down, NAV mode, SCM mode, switch to NAV/SCM mode. Both master-mode commands use the same default toggle, hold B for 0.65 seconds, configured as "switch master mode": "b@0.65". Existing settings receive the new binding without replacing existing custom bindings. Change it in settings.json if your game uses a different key. A hold may be configured with key@seconds (0.1–2 seconds). The key is released even if focus changes or input fails. Verify Cycle Master Mode (Long Press) under flight movement in Star Citizen. Gear and master mode are toggles, not state-specific actions: check your current state before commanding them. A success chirp means the input was sent, not that the game confirmed the desired state. Controls start armed in v1.0.12 and require Star Citizen in the foreground. No new dependencies.

**Upgrade from v1.0.8:** Close WRAITH, replace app.py, and relaunch. The animated skull now sits at the left of the title with a 140 × 140 pixel canvas (previously 112 × 112). Settings remains at the upper right. All voice, glitch, chirp and other features are unchanged.

**Upgrade from v1.0.7:** Close WRAITH and copy app.py, core.py, avatar.py, neural_voice.py and voice_fx.py into your existing WRAITH folder. Reopen Launch.bat. No new packages or voice models are required. Settings, memory and sign-in remain in place.

Under SETTINGS > AUDIO, Voice depth defaults to Deep (-3 semitones). Normal is unshifted and Very deep is -5 semitones. Voice glitches are enabled by default and can be turned off independently. The simulated voice fault briefly shifts pitch up or down for approximately 120–230 ms, typically separated by 8–18 seconds of audible speech (the first fault is scheduled after about 2.5–7.5 seconds of accumulated speech). The existing Piper voice generates speech locally; phase-continuous resampling processes the audio, with synthesis-speed compensation to keep the speaking pace approximately unchanged. The talking skull glitches at the same time as the sound. Changes take effect at the next response. The Windows fallback has its original voice, without these pitch effects. No actual malware, additional network requests, or operating-system modifications are involved. The existing chirps remain unchanged. Automated tests verify pitch, duration, scheduling, silence and controls; Windows playback remains untested.

**Upgrade from v1.0.6:** Close WRAITH, replace app.py and avatar.py from this archive, then reopen Launch.bat. No new dependencies, and settings, voice models, sign-in and memory are unchanged. For older versions, use the full archive.

The upper-right avatar is now an original bright-green pixel skull with hollow eye sockets, teeth and a moving lower jaw. The jaw opens in proportion to Piper speech amplitude; the Windows fallback voice uses activity-based motion. Idle socket blinks and brief glitches during both command and idle chirps are retained. The preview is a simulated animation, not a recording of Windows playback.

**Historical upgrade from v0.6/v0.7:** Close WRAITH, back up your existing app.py, core.py and neural_voice.py, then copy those three files from this archive over the installed files. Launch.bat and your existing .venv work unchanged. Your settings, voice models, memory, and account files stay in the same LocalAppData folder. Or extract to a new folder and run Install.bat for a clean install.

New black / phosphor green desktop UI with a tinted skull, monospace text, CRT raster signal display, monochrome buttons and indicators, and scrollable command history. All existing features and authentication logic are unchanged; this is not an authentication bug fix. All 25 automated tests and Python compilation pass; GUI rendering and Windows runtime remain unverified.

Windows 10/11 x64, Python 3.11. Hybrid: offline Vosk speech recognition and Windows SAPI speech, deterministic local controls and memory, ChatGPT plan authorization for questions and vision. No game memory access, injection, unattended actions, or autonomous AI control.

## Installation
1. Install Python 3.11 x64 from https://www.python.org/downloads/ (include the Python launcher).
2. Extract the entire ZIP to a writable folder. Double-click Install.bat. Internet is required to install dependencies and the approximately 40 MB English speech model.
3. Run Launch.bat. Click **Continue with ChatGPT**. Your system browser opens the official OpenAI sign-in page. Choose your eligible Plus or Pro account/workspace and approve ChatGPT plan usage. Do not paste credentials into EPOXE. Return to the app and click **Test AI**; a completed response confirms the connection works. No API key is needed.
4. Say “status report” or type a question. The default Windows microphone and voice are used. A 16 kHz compatible input device is required. Use headphones for best results.
5. Optional: run Build_EXE.bat after installation to create dist\WRAITH\WRAITH.exe. Keep the entire dist folder together; the speech model and settings remain in LocalAppData. This is an unverified build recipe, not a precompiled or signed installer.

## Settings
Click Settings folder. Edit settings.json in Notepad while EPOXE is closed, then restart. The settings are created on first launch. Set voice_index to a number from the Voices button. Sarcasm is the conversational personality, not a custom voice recording. `plan_model` defaults to `auto` (first visible model in the account catalog). Click Models to list eligible slugs; set `plan_model` to the preferred slug and restart. Choose a vision-capable model for screenshots. Old `model` settings are ignored. Set `web_search` true to allow online retrieval if supported by your model/account. Prices and patch facts can change; verify them. Set `vision_enabled` true to permit explicit screenshot requests. Screenshots of the primary desktop are sent to OpenAI only on matching requests, so ensure private windows/notifications are hidden and the game is on the primary screen. The app sends recent chat, saved facts and available telemetry with cloud questions; no raw microphone audio is sent. Memory is plaintext in LocalAppData; clear it in the UI. Local commands work without signing in. Speech recognition is English and may mishear words.

## Commands
- status report — fresh vehicle telemetry if available.
- remember that my home station is Levski — save a local fact.
- what do you remember — list saved facts.
- what is the best MOLE setup for Nyx — cloud question.
- look at my mining scan — screenshot analysis (enable vision first).
- toggle landing gear / toggle lights / flight ready / open mobi glass / open star map / request landing — explicit single configured keypress or chord. Controls are enabled initially in v1.0.12. Verify every binding in Star Citizen; disarm in SETTINGS when not needed. The game must be foreground. Toggle commands do not confirm resulting state. No automatic firing, macros, or multi-step gameplay. Check current RSI rules before using simulated inputs; use at your discretion. The AI cannot issue keypresses. Disarm when not needed. A typed control or vision request requires game focus at execution, so voice is recommended.

## Optional live telemetry
Community documentation: https://github.com/Sokren/sc-telemetry-deck/blob/main/docs/api/game-telemetry-api.md
The service and field availability can vary by game build. See Live warnings above.

Run `.venv\Scripts\python.exe -m unittest -v` in the extracted folder. If voice fails, check Windows microphone permission, default input device and sample rate. Check ChatGPT plan permission, usage and model availability if cloud fails; reconnect if required. If the EXE build fails, use Launch.bat instead. Close the app to stop the listener. Source files: app.py (desktop UI and runtime), core.py (config, memory, telemetry), setup_model.py (model download), test_core.py (unit tests).

Validation: Python syntax compilation and local pure-Python unit tests passed in Linux. Windows GUI, speech devices, live OAuth authorization, DPAPI, cloud requests, telemetry, simulated keypresses and executable build have not been end-to-end tested. This is a starter application, not a production release.

## Upgrade from v0.1
Close the old application and extract v0.2 to a new folder. Run Install.bat again to add the OAuth dependencies, then Launch.bat. Existing LocalAppData settings, voice model and memory are reused. The old OPENAI_API_KEY variable is ignored; no paid API-key fallback exists.

## ChatGPT account and usage
This is a personal single-account implementation of the official open-source Sign in with ChatGPT flow, not browser scraping or a reuse of ChatGPT cookies. The application uses a loopback callback, state, nonce, PKCE, issuer signature verification and Windows DPAPI encryption for locally saved credentials. Only your Windows user should have access to the credentials. Do not copy or share the credential file. Sign out attempts remote token revocation and removes local tokens. To switch accounts, first disconnect this installation in ChatGPT settings, close the application, delete only chatgpt.dpapi in the EPOXE settings folder and relaunch. This starts a new registration. Local memory is shared by the installation, not by ChatGPT account; clear it before switching if needed.

Eligible requests may consume your shared plan allowance or available credits. Manage usage in ChatGPT settings to prevent unwanted credit consumption. EPOXE never switches to API-key billing. At plan limits it reports an error; local commands still work. No local language-model fallback is bundled. Voice recognition and speech output remain offline, and screenshot analysis and web search depend on model/account support. This app cannot read your ChatGPT conversation history.

Official docs: https://developers.openai.com/siwc/token-sharing-open-source/sign-in and https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference and https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations.

## v0.4 Cockpit Edition
Upgrade by extracting to a new folder and running Install.bat and Launch.bat. Existing account authorization, local settings and memories are reused. Authentication code is unchanged from v0.2. The new microphone display measures actual incoming PCM amplitude; the speaking and processing displays are explicitly labeled activity animations, not measured output audio. Personality selection persists, applies to AI answers and startup greetings; some existing fixed offline command responses retain their dry wit. Always on top is optional and affects the desktop window, not an injected game overlay. Mission timers are local and session-only: say “start a 15 minute timer” or “cancel timers.” Timer announcements queue behind any active AI or speech job. Telemetry indicator only reports fresh data when available. The original skull artwork is included. Windows live microphone, account, game and executable testing remain pending.

## WRAITH v0.4: push-to-talk
Hold **Left Alt**, speak, and release to submit. No wake word required. The microphone stream stays open locally but audio is only accepted for recognition during a key hold. Recognition is suspended while muted or busy. Other keyboard keys held during the recording cancel it to reduce accidental game shortcuts; this is best effort, not a guarantee. The key is not intercepted and still reaches the game. Change `ptt_vk` in settings.json to another Windows virtual-key decimal value (164 = Left Alt, 120 = F9). Restart after editing. The old LocalAppData/EPOXE AI directory and existing account registration are retained intentionally. This build implements push-to-talk only; other listening modes are not included yet. Windows input and speech integration have not been tested.

## v0.5 offline neural voice
Run Install.bat in the new folder. It installs Piper 1.3.0 and downloads the Alan British English voice (~63 MB), including its model card. Personal use only; see the downloaded model card for terms. Piper is GPLv3: https://github.com/OHF-Voice/piper1-gpl . Speech generation runs locally, with no per-word fees or additional online requests. Click Test voice to hear a sample without signing in. To change speed set neural_length_scale (0.7–1.5, higher is slower). Set voice_engine to windows to use SAPI instead, with voice_index selecting an installed voice. Restart after editing. Windows speech is used automatically if neural initialization or playback fails, if available. Voice model and dependencies are downloaded during setup, not included in the archive. Windows playback and executable packaging have not been tested here. Existing sign-in and local settings are retained; Left Alt remains push-to-talk.

## v0.8 voice volume
The VOICE VOLUME slider adjusts WRAITH speech from 0–100% without changing Windows master volume or game audio. The default is 100%; the slider position is saved as voice_volume between 0 and 1. Piper PCM gain is applied per playback chunk so adjusting the slider during speech takes effect as audio buffers drain. The Windows speech fallback uses the selected volume at the start of each spoken response. No additional packages are needed. Zero volume silences speech but does not mute microphone input. Test using Test voice. Windows audio hardware and live GUI behavior remain untested.

## v0.8.1 typography
Courier New is preferred throughout the main terminal interface. Liberation Mono, Courier, Consolas, DejaVu Sans Mono, or the system fixed-width font provide fallbacks where needed. From v0.8, replace only app.py; from v0.7 or v0.6, replace app.py, core.py and neural_voice.py. No other changes.

## v0.9 conversational voice
The model is instructed to speak in short conversational sentences, not Markdown or tables. Every response also passes through speech_text.py before Piper or Windows fallback speaks it. Links, citations, technical addresses and code blocks are omitted from audio, tables become spoken phrases, and long answers end at a sentence or word boundary with remaining details in the terminal. The original response remains visible in the log. No extra AI calls or dependencies. Upgrade from v0.8/0.8.1 by replacing app.py and adding speech_text.py. From earlier versions also replace core.py and neural_voice.py. No change to authentication. 36 automated tests pass; actual Windows speech remains unverified.

## v1.0 upgrade from v0.9
Close WRAITH, extract this archive, and copy app.py, core.py, captain_db.py, db_window.py, voice_activation.py and controls.py over or into the existing WRAITH folder. All six files are necessary. No new dependencies and no need to run Install.bat again if v0.9 already works. If upgrading from an earlier version, also copy speech_text.py and neural_voice.py. Existing settings, models and account sign-in are reused. No changes to OAuth.

## Captain's Database
Click Database to search, add, edit, delete and import/export records. Categories: Hostiles, Friendlies, Contacts (neutral), Fleet, Locations, Intelligence, Preferences, Mission history and Notes. Explicit in-game memory commands work offline, e.g. “Add BlackViper to my kill on sight list because he attacked my MOLE outside Levski”, “Do we know anything about BlackViper?”, “Show my kill on sight list”, “Mark BlackViper as friendly”, “Remove BlackViper from my KOS list”, “Save ship MOLE: Helix head”, “Remember that my home station is Levski”, “Show my fleet”. Speech recognition may mishear player handles; use typed entry or edit them in Database. New records are in captains_database.sqlite3 under %LOCALAPPDATA%\EPOXE AI. Your old memory.json is imported once and retained as an untouched backup; delete records through Database (deleting a database record does not erase the old backup). Import merges only missing records; existing contacts never get silently overwritten. Relevant and recent records (up to 25) are included with cloud questions, but the database remains usable offline. For an explicitly requested screenshot contact check, the AI can compare visible names against supplied database context; no automatic tracking, identification or targeting is implemented.

## Voice activation
Choose Both, Push-to-talk, or Wake word using the mode selector. Both is the new default. Say “Wraith, status report” or “Computer, status report”, or say just “Wraith”, pause until Awake, and speak within 10 seconds. Recognition is local; background audio is not sent to ChatGPT until activated. Recognition pauses while WRAITH speaks. Wake recognition is approximate; try Computer if Wraith is not understood. If a previously customized wake_words list lacks Wrath, add it manually if desired. Left Alt still works as hold-to-talk, unless the selected mode is Wake word. By default other keyboard keys cancel a held recording to reduce Alt shortcut conflicts; ptt_cancel_chords can be set false or ptt_vk changed (120 for F9). WRAITH logs the selected default input and sample rate; it tries 16000 Hz first and falls back to the device's native rate. Set mic_device to null for Windows default or a sounddevice input index, restart after changing. If needed list devices with .venv\Scripts\python.exe -m sounddevice. If a mic setup error persists, check Windows microphone permission.

## Controls
The built-in ATC command accepts “request takeoff”, “requests take off”, “request landing”, “contact ATC” and similar explicit aliases. The default is Alt+N; verify in your game. Existing leftalt+n bindings are automatically mapped to the supported altleft+n spelling. Controls start armed in v1.0.12 and only execute when Star Citizen is foreground. Each explicit command sends only a configured single key/chord; no AI-generated actions. A reported sent input does not confirm the game accepted it. Check CIG rules before using simulated inputs.

Validation: 58 automated tests and syntax checks passed in Linux; live Windows audio, GUI, actual game keypresses, sign-in and telemetry remain untested.

## v1.0.1 single-green theme
All application text, controls, waveform, grid and database foregrounds now share the same bright phosphor green (#36ff59) against black (#000000); selections reverse these colors. Native Windows title bars/dialogs and anti-aliasing remain system-controlled. Upgrade from v1.0 by replacing app.py and db_window.py only. No behavioral changes.

## v1.0.2 ambient droid chirps
WRAITH occasionally makes original synthesized chirps and whistles, 2–4 tones lasting about 0.15–0.65 seconds, with a randomized delay of 120–180 seconds. Chirps are enabled by default and can be switched off using the Droid chirps checkbox beside voice volume. They use a low amplitude and follow WRAITH’s voice volume (0% silences them), run offline without API calls, and defer while speech, push-to-talk, a pending wake command, recent microphone activity or another task is active. Recognition pauses during chirps. If audio playback fails, chirps disable for that session and speech continues normally. No existing character recordings or game sounds are included. Upgrade from v1.0.1 by copying app.py, core.py and droid_chirps.py into your installation. No new packages. 63 automated tests pass; real Windows audio output remains untested.

## v1.0.3 command acknowledgment
A short randomized two-tone chirp (~0.13–0.21 s) plays when a spoken or typed user command is submitted, before command processing or AI inference. It respects WRAITH volume and the separate Command chirps checkbox, is synthesized locally, and does not run for timer announcements or account buttons. Recognition stays paused during processing and playback. The idle-chirp timer restarts after a user command, to avoid redundant sounds. Upgrade from v1.0.2 by replacing app.py, core.py and droid_chirps.py. 65 automated tests pass. Windows playback remains untested.

## v1.0.4 settings page
The main cockpit retains status, waveform, ship systems, conversation and command input. Click SETTINGS at upper right to open the single, scrollable settings page for personality, voice activation, Always on top, volume, both chirp toggles, voice tests, microphone mute, database, settings folder, arming and ChatGPT account actions. Closing Settings hides the page without resetting selections. Courier New main fonts increase from 10/11 to 11/12 points; heading from 32 to 34, and database table row height increases. Upgrade from v1.0.3 by replacing app.py and db_window.py only. Existing functionality and settings unchanged. All 65 automated tests pass; Windows layout rendering remains untested.

## v1.0.5 world-weary personality
Maximum sarcasm is now dry, melancholy and existential, with varied original startup greetings, voice tests, and occasional quips for offline commands. The AI gives useful information first and keeps serious responses clear and respectful. Dry wit and Professional are unchanged in purpose. The existing Maximum sarcasm selection is retained automatically. Upgrade from v1.0.4 by replacing app.py and cockpit.py. 67 automated tests passed; live cloud personality and speech still need user testing.

### CRT display effects (1.0.16)
Default-on portrait and audio-panel scanlines, rolling sweep and occasional brief low-contrast distortion. Disable in Settings > Display. No full-screen flashing or input overlays.

### Full-window CRT glass (1.0.17)
Windows layered click-through glass covers the client area, including text, buttons, and settings windows. Scanlines, rolling refresh band and randomized interference share the existing display toggle. Native title bars are not affected. Windows visual/input testing is required.

### Voice pace (1.0.18)
Default Piper length scale is 0.90 instead of 1.12 (approximately 24% faster). Existing legacy default settings migrate once; custom speeds and voice depth are retained. Pitch compensation and CRT effects are unchanged.

### Spending commentary
Enabled by default; toggle in Settings. Balance decreases are grouped and announced after a short quiet period, with a 15-second cooldown. Reconnection establishes a new baseline. Balance changes do not identify individual purchases.

### 1.3.5 engagement
Optional, default-on reactions to sustained heart rate >=130 BPM for 8 seconds, credit gains >=1,000, and recovery from <=85% health to >=95%. Shared 45-second commentary cooldown; damage and existing reminders take priority. Balance increases do not identify their source.

## v1.3.6 — Tactical telemetry and sci-fi voice

Settings > Tactical Telemetry: missile and proximity annunciators, hydrogen and quantum reserve alerts (25% / 10% of observed peak for the ship model, not verified tank capacity), power-on announcement after an observed off/on transition, oxygen and atmosphere warnings. Missing readings do not trigger warnings. Type `ship diagnostics` to see raw field availability. Fuel readings must be observed near full for useful reserve estimates; missing fuel is not assumed zero. No game input is sent by this module.

Settings > Audio > Sci-fi voice (Piper): Original, Synthetic, Tactical (default), Heavy Cyborg. Parallel ring modulation and short resonant delay preserve sample count and existing deep voice speed; critical alerts use a lighter effect when Heavy Cyborg is selected. Existing Windows fallback is unchanged. Use Test voice to compare profiles. In-game telemetry availability and audio playback need Windows validation.

## v1.3.7 — Transmission voice
Five individually switchable Piper effects under Settings: synthetic subharmonic undertone, radio opening/closing clicks, combat distortion, short fault stutters, and a critical-warning attention tone. Combat processing follows observed hit/missile indicators or damage, with a 25-second hold and reset on telemetry loss or ship/connection change. Stutters follow the existing simulated voice fault timing and never run during priority alerts. Original disables the speech processing and radio clicks; critical tones are separately controlled. Speech rate and depth settings remain unchanged. Windows SAPI fallback does not support these PCM effects. No new dependencies. Live audio and 5.0 threat indicators require in-game verification.

## v1.3.9 — 5.0 authenticated command interface

Close Wraith and extract the complete archive into a new folder. Run Install.bat if dependencies are missing, then Launch.bat. Existing LocalAppData settings, voice models and Captain database are reused. Rebuild any compiled executable. This release uses only the 5.0 action-capable telemetry schema and removes the legacy environment-variable activation and keyboard command fallback. The previous Windows environment variable, if already set, is not modified. Custom keyboard-only commands are no longer executable; existing alias settings are retained for mapped API actions. The Command Aliases editor now edits only mapped native commands. Earlier sections describe historical versions and their old keyboard instructions are superseded by this section.

1. In Star Citizen 5.0, enable Game Telemetry under Options > Comms, FOIP, VR & Head Tracking. Enable local game actions if available. If your build requires user.cfg, set `server.game.telemetry.enabled=1` and `server.game.telemetry.trigger.actions.enabled=1` in the selected game channel folder. Restart the game if necessary. Keep access local.
2. Copy Game Telemetry Passphrase (NOT your RSI account password).
3. In Wraith, open Settings > Star Citizen 5.0 Authentication, paste the passphrase into the masked field, and select Save Authentication / Reconnect. Wraith stores it in Windows Credential Manager (generic credential WRAITH/StarCitizen5/Telemetry), not settings.json. Regenerate in game and repeat if changed. You can delete the credential from Windows Credential Manager if desired.
4. Spawn in-game. Wraith discovers the supported actions and opens the live stream. Commands require an active stream, armed controls and game focus. Say `action diagnostics` or `ship diagnostics` to troubleshoot.

Authentication uses loopback gRPC metadata on stream, list and action RPCs. The default is `authorization` with a Bearer prefix, based on community documentation (https://gitlab.com/verseguide/VerseGuide-Desktop). The format can be changed in Settings if CIG changes it. This has not been tested against a live 5.0 game or Windows Credential Manager; the test suite uses mocks. If discovery fails or credentials are rejected, no game action is executed. A server that accepts but ignores metadata cannot be independently proven to have authenticated it. The local port remains 2942; no remote host support. The app uses a new cached descriptor `sc_5.desc` in LocalAppData. Remove this cache and restart to download the updated community descriptor if the game schema changes. The application does not edit game files. The current public documentation may lag the actual game patch.

`shield faces` reports numbered shield-face readings. Wraith warns on crossings below 25% and depletion; numbers are not mapped to forward/aft/port/starboard because the community schema does not confirm the order. Overall shields and hull monitoring continue. Missing fields stay unknown. All previous voice effects and survival/financial/tactical features remain.

Direct commands and sequences from v1.3.8 remain, including `prepare for landing`, `prepare for takeoff`, and `prepare for combat`. Unavailable, rejected or uncertain RPCs never cause a keyboard fallback. Sequences stop if required state is unverified. Community schema: https://github.com/Sokren/sc-telemetry-deck/blob/main/docs/api/game-telemetry-api.md

## v1.4.0 — Captain's Flight Intelligence

Local `flight_log.json` in the settings folder preserves ship model statistics and last known location. Say `flight statistics` for the full terminal report or `current location` for fresh/last-known location. Flight time counts observed pilot time airborne; aboard time includes crew. Speed records exclude quantum transit; G records are signed, sampled during normal piloting. High-G commentary uses max(8 G, 90% of mean of last 100 completed high-G maneuver peaks); training maneuvers start at 5 G and end below 3.5 G. Navigation events are driven by 5.0 schema, including quantum destination and ETA, jurisdiction, armistice, CrimeStat changes and tracked objective completion. The schema does not confirm mission payout or final success. Missing readings are not inferred; statistics exclude gaps longer than one second and restart on reconnect. Records start with this version. Live game validation is pending.

## v1.5.0 — Autonomous Intelligence

Three independent Settings switches (enabled by default): Automatic operational modes, Remember significant flight events, Predictive telemetry warnings. Operational mode appears in the status line. Combat and medical modes suppress nonessential banter and idle chirps; the conversational prompt adapts to the current mode. Existing priority alerts are unchanged.

`Wraith, operational mode`, `Wraith, episode log`, `Wraith, flight memories`, and `Wraith, shared history` show recent observations. Episodes are stored locally in `%LOCALAPPDATA%\EPOXE AI\episodes.json` (latest 500 events, saved every 15 seconds and on close). Relevant prior critical health, major balance decreases or completed objective events can prompt a spontaneous recall on returning to a location or ship model, after at least one hour and with a ten-minute recall cooldown. Record milestones are approximate; the existing flight log retains exact observed records. Memory is included in conversational context when enabled; disabling stops new recording and context use, but does not erase the existing file.

Predictions require at least eight samples, ten seconds of observations, and multiple declining readings. Fuel/oxygen estimates assume the recent depletion rate continues; no tank capacity is guessed. Shield predictions require enabled shield generators outside NAV/quantum. Radar-altitude descent warnings require a supported numeric radar-altitude reading. Balance trend uses up to one hour of uninterrupted observations, not inferred spending. Missing/stale readings and reconnects clear the relevant trend baseline. Predictions have per-category two-minute cooldowns and wait for the ordinary voice queue; existing critical warnings retain priority. No new game actions are performed. Actual 5.0 telemetry availability and Windows playback are not verified by the offline tests.

## v1.5.1 — Autonomous Intelligence refinement
- Medical emergency mode holds until observed health and oxygen recover for five seconds; missing values do not count as recovery.
- Repeated location/ship observations across reconnects no longer consume episode capacity. Recall is tied to current location and ship identity, expires on departure, and avoids immediately repeating the last recalled event. Malformed saved entries are filtered.
- Resource trends reset on replenishment, ship identity changes and quantum transitions; fuel predictions are suspended during quantum travel. Oxygen and descent predictions take precedence over financial commentary, which is suppressed in combat and medical emergencies.
- Autonomy remarks are logged; memory remarks use the interruptible banter path.
- Windows and live 5.0 verification remain pending.

## v1.5.2 — Settings organization

The settings window now has a persistent six-category sidebar and individually scrollable pages: General (personality, activation, display), Intelligence (memory, predictions and commentary), Alerts (damage, survival and tactical warnings), Audio (volume, voice profiles, chirps and transmission effects), Game API (5.0 authentication, arming, direct actions and command aliases), and Account & Data (ChatGPT and local database tools). The existing controls, callbacks and configuration keys are retained. Settings continue to save as before; authentication requires its explicit save/reconnect button. Always-on-top and arming are session controls. Closing the window hides it and preserves the last selected category. No telemetry or voice behavior was changed.

## v1.5.3 — Optional 5.0 authentication

Supersedes the mandatory-passphrase steps in v1.3.9. Enable telemetry in the game, launch Wraith and spawn. No passphrase is needed when the server accepts an anonymous connection. The app first tries without metadata, then uses a saved credential only after an explicit authentication/permission rejection. Credentials remain in Windows Credential Manager. If action discovery is unavailable, telemetry can still be read, but native actions cannot execute. The 5.0 schema requirement, game focus and arming checks remain; no legacy keyboard fallback. In Settings > Game API, use Reconnect (Auto-Detect) or enter a passphrase and save if the server requires it. Blank save retains any existing credential. Live Windows/game testing remains pending.
