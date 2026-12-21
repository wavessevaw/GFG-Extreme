![GFG Eclipse · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/editions/eclipse-cover.png)

# GFG Eclipse 1.0.0

[Русский](README.ru.md) · [Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip) · [Release notes](RELEASE_DESCRIPTION_ECLIPSE_1_0_0.md) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/SHA256SUMS.txt) · [GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/a6d12d3856d0fbb72f1493ea9bbffaa6083de375/kedavra)

GFG Eclipse is a standalone Decky plugin for Steam Deck OLED. It schedules real and generated frames in Gamescope. SteamOS controls power and clock speeds. The source ceiling is half the refresh rate, or 45 FPS at 90 Hz. The game may run below that ceiling.

## Installation and upgrades

1. Save and close the game. If switching from GFG Extreme Lite, Pro or standalone GSF Kedavra, turn off the previous generation mode, let its power settings restore, uninstall it in Decky and reboot. These editions share a Gamescope path.
2. Install **GFG-Eclipse-1.0.0.zip** directly in Decky settings → Developer → **Install Plugin from ZIP**.
3. Open **GFG Eclipse**. Choose **Install engine**, **Update engine** or **Replace engine**, then **Reboot now**. If Decky removed the previous installation, install the engine again.
4. Set SteamOS to 90 Hz. Check for an extra frame limiter and any manual TDP cap. Start in an offline game without anti-cheat. Use a Steam Input layout that maps the right stick to gamepad camera control.
5. The **Eclipse** tile toggles generation. **Disable generation** means it is enabled. The in-game HUD is automatic. Pulse runs during generation.

## Interpolation and extrapolation

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/frames.en.svg" alt="A and B are real. Interpolation reconstructs I between them. Extrapolation moves beyond B to P." width="900"></p>

* **Interpolation** reconstructs an instant between two real images. When a real image arrives, the engine tests the preceding motion against both images. Once the new analysis completes, another in-between phase can use the updated motion.
* **Extrapolation** fills a missing display slot with a short projection of the last completed real pair. Predictions never feed later predictions. A steady 45 → 90 cadence normally needs interpolation alone.
* Both indicators can light during one sample interval. These reflect scheduling decisions. Output FPS counts confirmed new presentations separately, excluding duplicates and unknown flips.
* At 90 Hz, three successive real intervals of 3–5 display slots increase the presentation offset from one to two slots. This can add **11.1 ms** to allow more in-pair reconstruction. A two-slot arrival removes the extra offset. Repeats remain possible across cuts, missing history and GPU pressure.

## Kedavra Pulse

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/pulse.en.svg" alt="A right turn agrees with the right stick. Releasing it can shorten the projection." width="900"></p>

Eclipse compares the direction of the right stick, including diagonals, with measured camera motion. The first supported real pair can establish a match even during a constant turn. Changes in speed can retime an interpolated view. A release or reversal can shorten an extrapolation. With sufficient variation the engine refines the lag, axis and sensitivity estimate. A trigger transition suspends corrections for 180 ms.

| Panel field | Meaning |
|---|---|
| Right stick | Connected means read access. No pad, No access or Multiple pads leave image-based generation running. |
| Matched pairs | Real pairs whose measured camera direction agreed with the right stick. |
| Timing corrections | Decisions to retime interpolation or shorten projections. A constant pan can have zero corrections. The shader also checks pixel eligibility. |
| REAL and PACE | Measured source rate and regularity of presentation. On opening Steam, LAST FPS identifies a previous sample shown for up to five seconds. |

Try a steady turn, release the stick and turn back. Matched pairs should increase with ordinary camera control. If it stays at zero, check the right-stick mapping and duplicate virtual gamepads. Mouse emulation and direct gyro readings are unsupported. Some games assign the stick to menus or steering. Uncertain matches retain visual timing.

The reader never grabs the device or sends game commands. Axis samples live in memory only. Access pauses in the Steam menu.

## Camera and edge changes

Camera coordinates use the correct analysis extent. A previous turn can initialise the next solve only after evidence in all four quadrants of the new pair. The speed change is recalculated after that solve. At motion boundaries, the engine tests candidate paths against both original images, using separate time coordinates for forward projection. Fixed reticles and stationary foreground patches have additional checks.

These changes were evaluated on software Vulkan. Fine detail, transparency, newly exposed backgrounds, rapid reversals and low 20–25 FPS input can still cause artifacts. Surface tests add texture accesses. Sustained 90 distinct FPS, latency and power use on the device remain unverified.

## Editions

[Compare the three editions, their interfaces and technology](https://github.com/wavessevaw/GFG-Extreme#editions)

| | Eclipse 1.0.0 | Extreme Lite 4.1.2 | Extreme Pro 4.1.1 |
|---|---|---|---|
| Generation | Interpolation and short projection | Interpolation | Interpolation |
| Controls | Single tile, automatic Pulse and HUD | Four modes and Governor | Four modes, Governor and advanced controls |
| Power | SteamOS | TDP management | TDP and resource management |
| SR, Focus and Blade | No | No | Yes |

## Reverting

Disable generation, uninstall Eclipse through Decky and reboot. The patched Gamescope is temporarily mounted over the stock file. An unconfirmed trial boot causes the next boot to skip the engine. Settings remain in ~/.config/gfg-eclipse and shared engine files in /var/lib/kedavra. To switch editions install the corresponding plugin and engine.

GPL-3.0-or-later.
