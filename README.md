# GFG Extreme 4.1.0 Lite

One Dash, four generation modes: Quality, Balance, Battery, Autopilot. Select a mode to activate both generation and TDP Governor; select it again to turn both off. Original Dash: large FPS ring, four ring layouts, eight read-only gauges and one switch for the in-game two-ring HUD. Green accent only. No secondary pages or Pro features.

When switching from Pro, turn off Pro and remove or unload its plugin to release controller ownership. Lite's installation screen can replace the existing engine without removing it in Pro Setup. Reboot once to activate Lite; previous per-boot system tuning expires on reboot. The two editions cannot control Gamescope concurrently.

GPL-3.0-or-later.

## 4.1.1 Lite RC2 — Kedavra Neural Governor Experimental

Experimental KNG (Phase 15 single_23) is enabled by default in Battery and Autopilot on supported non-docked points. Quality, Balanced, unsupported points and unavailable telemetry use the legacy Build 18 policy. The native engine remains pinned to c15a15e422a6738f43a36275c7e5952e71fb0120. The model is trained on synthetic workloads, not Steam Deck captures; hardware performance is unverified.

To return to the legacy governor, create the empty file `~/.config/gfg-extreme-lite/legacy-governor` as the desktop user, then restart Decky or reboot. Delete it and restart to re-enable KNG. Missing or invalid model data automatically uses legacy.

### RC2 hotfix 1
Match Battery/Autopilot cadence thresholds, tolerate isolated cadence samples, retry bounded descent after an ambiguous rollback, and fall back when telemetry is repeatedly invalid. No engine changes.

### RC2 hotfix 2
Battery uses continuous 1 W probes, native floor 26/30 of the locked cap, accepts 27–28 FPS at 30 FPS cap, repeats even without measured headroom, and uses bounded neural timing. Autopilot unchanged.

### RC2 hotfix 3
Autopilot uses continuous one-watt power search with 93% native/PACE target at the current locked cap and conservative confirmed recovery. Both Battery and Autopilot support x3.75 through the measured control cycle; neural inference is limited to x2–x3. The point pilot, engine and UI are unchanged.

### RC2 hotfix 4
At 90 Hz, Battery and Autopilot prioritize measured delivered new frames (target 88–90 FPS) rather than the native cap or PACE. The point pilot starts at the lowest supported source cap, without full-power measurements or base promotions. One-watt reversible power search tolerates short output deficits. 60 Hz and dock behavior unchanged.

### RC2 hotfix 5 — aggressive baseline
90 Hz Battery/Autopilot: measured output only, one watt per 3 s when spare and 6 s otherwise, 85–87 FPS tolerated, isolated dips tolerated, bounded retry after rollback, confirmed deficit before increasing power. Neural timing veto disabled for this baseline; no engine or UI changes.

### RC2 hotfix 6 — fast descent and HUD continuity
Small unclassified presented-frame counts yield conservative output bounds instead of invalidating the entire FPS sample. HUD retains the last measured FPS for up to 3 s, without feeding cached values to power control. Output-first KNG descends by 1 W after 2 s with reserve, 3 s otherwise; partial samples cannot falsely confirm deficits. No native engine changes.

### RC2 hotfix 7 — persistent output search
Output-first KNG does not abandon the session on missing telemetry. APU draw is optional for confirmed-output descent; a stable degraded output with measured spare power is tested relative to its own baseline. Brief telemetry gaps hold verified power and do not invent FPS. At 80–85 C, downward control is allowed but upward control is blocked; hot/critical thermal guards remain. No old profile floors in the output controller.

### RC2 hotfix 8 — fixed x3, transition-tolerant search
90 Hz Battery/Autopilot keeps the 30 FPS x3 source cap. A four-second post-power-step dip does not trigger a rollback; assess the recovered output over an eight-sample probe, with early escape only for severe collapse. The measured controller remains available without the optional neural model.

### RC2 hotfix 9 — separate mode objectives
At 90 Hz, Battery alone locks x3/30 FPS. Autopilot restores its adaptive 30/35/40/45 FPS ladder, existing power targets and profile hints. Base promotions are verified at the current power without forcing 15 W. Costly-point demotion works with continuous KNG search. Balanced, Quality, 60 Hz and native generation are unchanged; Hotfix 8 power control and HUD are retained.

### RC2 hotfix 10 — stability-first power search
At 90 Hz, every accepted downward trial must confirm at least 88 unique output FPS and the current native cap (0.5 FPS measurement tolerance). Four good readings in the last five, including the last two, are required. Nominal descent intervals double to 4/6 seconds; failed trials retry after 12–16 seconds. Short transition dips may recover within a bounded 12-tick probe; persistent sub-target FPS is never accepted. Battery retains 30 FPS x3, Autopilot retains adaptive base selection. Other modes and native runtime unchanged.

### RC2 hotfix 11 — quality-led Autopilot and session median
Battery keeps Hotfix 10 search. At 90 Hz Autopilot prefers the highest sustainable native point and saves up to three watts relative to the user's ceiling, with 16–24 s descent dwell. Verified stable seconds populate a bounded TDP histogram per game, mode and base cap; at least 15 observations are required. The latest session median is a one-shot, reversible startup probe, never a permanent floor. Autopilot's most-used stable point is stored separately from Battery. Legacy historical averages are not imported.

### RC2 maintenance candidate 1
Hotfix 11 mode targets, output controller, pilot, native runtime and HUD rendering are unchanged. Fault isolation: reject malformed engine status, discard mixed-policy counter intervals, recover verified TDP on control exceptions, isolate HUD errors, retry KNG only in a new session, protect median acquisition against early unstable samples, atomic profile writes, installer staging cleanup and restoration gate. Added fault-injection tests.
