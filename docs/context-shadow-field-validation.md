# Context Shadow — Deck field validation

Baseline: GFG Extreme 4.1.1 Lite RC1 Build 7, commit 565318a761128d5bff641293e960e83a8a2f21dd. Native engine c15a15e422a6738f43a36275c7e5952e71fb0120 unchanged.

This is a diagnostic build, not a new power controller. No decisions from the observer affect TDP, learned floors, pilot or safety. Labels such as stall_candidate and resource_demand are hypotheses; a measured response after a TDP increase is an association, not proof of cause. No new sensor polls. Context transition records are at most one per five seconds; write and response observations are separate. Missing or stale telemetry is unknown.

## Field protocol
Use Battery, 90 Hz, the same base cap and multiplier as the previous AC Mirage run, user ceiling 15 W. Record actual cap/multiplier if the pilot chooses differently. First launch from Steam, wait through loading, play normally for 10–15 minutes, fast travel/stream new areas, pause/menu and resume, enter a heavier scene, then quit. Repeat once if possible. Separately test a CPU-sensitive title. Keep settings, charger state and thermal conditions consistent. No forced reductions or power changes required.

If an unexpected increase occurs, note approximate elapsed time and what happened. Copy the activity journal immediately after the session, before rotation:

    cp "$HOME/.config/gfg-extreme-lite/runtime/activity.jsonl" "$HOME/Desktop/gfg-context-activity.jsonl"

Send the copied file. It contains app id, mode, native FPS, PACE, cap, TDP, APU draw, CPU/GPU, context and reasons, accepted writes and observed responses. No screenshots needed unless useful.

Review actual sequences, false positive/negative stall hypotheses, missing data and actuator responses; decide only after real logs whether any bounded recovery intervention is justified. Hardware power and pacing overhead remain unverified. A/B compare same game with Build 7 if measuring energy; shadow should not modify governor control trajectories. No promotion to stable before evidence.
