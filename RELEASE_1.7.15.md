# 1.7.15 beta — Roast mode

- New setting **Settings > Intelligence > Roast mode — death, wrecks and quiet-flight insults** (on by default; Professional personality always disables roasts).
- 36 original spoken lines in three independently shuffled decks. Confirmed in-game player death uses the SDK ACTOR_DEAD event, once until spawn/respawn. Incapacitation remains a serious medical warning.
- Ship-loss reaction uses the 5.0.4 optional VehicleState.health field: a recent positive-to-zero transition on the same named vehicle class. No roast for missing hull data, shields falling to zero, entering/leaving a seat, reconnecting or the first zero reading. The SDK has no explicit destruction event or vehicle instance ID; some actual losses may remove the ship before zero is reported. The lines explicitly identify zero hull, not a verified explosion.
- Critical alerts precede the reactions; reactions expire after 45 seconds if speech cannot be scheduled. Simultaneous detected death and zero hull favor the death reaction.
- During safe, quiet active gameplay, idle roasts alternate with philosophical comments at the established 8–12 minute inactivity intervals. Activity resets the interval; if philosophical commentary is disabled, the roast interval works independently. Existing post-quantum ChatGPT-cached philosophical commentary is unchanged.
- The new roast lines are local and use the selected Wraith voice, so no additional ChatGPT requests, model downloads or dependencies. Existing settings, credentials, database and voice models remain in LocalAppData.
- Upgrade: exit Wraith; extract this full archive to your existing app folder (overwrite source files, preserve .venv). Run Launch.bat. If using the standalone executable, run Build_EXE.bat on Windows and use the new dist\WRAITH.exe.
- Verified using local simulated telemetry and scheduler tests. Actual live game telemetry, Windows audio and EXE packaging require a test on Windows.
