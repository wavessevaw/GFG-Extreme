# GFG Extreme 4.1.1 Lite

GFG Extreme Lite is a compositor-native frame generation and automatic TDP management plugin for Steam Deck. One Dash, four generation modes (Quality, Balance, Battery, Autopilot), green accents, and a two-ring FPS/TDP HUD. Select a mode to activate generation and Governor; select it again to disable both.

## Governor

On a supported 90 Hz handheld display, Battery targets a 30 FPS native base and 88–90 output FPS with ×3 generation. Autopilot selects a sustainable 30–45 FPS base and targets a moderate reduction of up to 3 W relative to the user's TDP ceiling. Both validate power reductions using actual output and native frame rate. Stable TDP medians are stored per game, mode and base cap; a subsequent session can reuse them as a reversible starting point, not a permanent floor. Balanced, Quality and other display paths retain their existing control policies.

The measured output controller does not require the optional neural model. The bundled compact model was trained on synthetic workloads. The legacy governor is available by creating an empty `~/.config/gfg-extreme-lite/legacy-governor` file and restarting Decky; remove the file and restart to restore default control.

Actual performance, power use and pacing depend on the title and hardware. Software stress tests are not physical-device benchmarks.

## Installation

Install `GFG-Extreme-v4_1_1-Lite.zip` via Decky Loader, reinstall the bundled engine and reboot. Verify the archive using `SHA256SUMS.txt`.

When switching from Pro, disable and unload or remove the Pro plugin first. Lite can replace the existing engine without removing it in Pro Setup. The two editions must not control Gamescope concurrently.

GPL-3.0-or-later.
