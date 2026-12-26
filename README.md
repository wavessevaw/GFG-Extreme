![GFG Eclipse · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.1-Eclipse/docs/eclipse-1.0.1/eclipse-cover.png)

# GFG Eclipse 1.0.1

[Русский](README.ru.md) · [Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/GFG-Eclipse-1.0.1.zip) · [Release notes](RELEASE_DESCRIPTION_ECLIPSE_1_0_1.md) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/SHA256SUMS.txt) · [GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/f5035de708880b4939dac21c64177b7b01de665d/kedavra)

GFG Eclipse is a standalone Decky plugin for Steam Deck OLED. It schedules real and generated frames in Gamescope. SteamOS controls power and clock speeds. The source ceiling is half the refresh rate, or 45 FPS at 90 Hz. The game may run below that ceiling.

**Upgrading from 1.0.0.** Close the game, install the ZIP over the current plugin and choose **Update engine** → **Reboot now**. The turn changes live in the engine. If Decky removed it, choose **Install engine**.

## Installation and upgrades

1. Save and close the game. If switching from GFG Extreme Lite, Pro or standalone GSF Kedavra, turn off the previous generation mode, let its power settings restore, uninstall it in Decky and reboot. These editions share a Gamescope path.
2. Install **GFG-Eclipse-1.0.1.zip** directly in Decky settings → Developer → **Install Plugin from ZIP**.
3. Open **GFG Eclipse**. Choose **Install engine**, **Update engine** or **Replace engine**, then **Reboot now**. If Decky removed the previous installation, install the engine again.
4. Set SteamOS to 90 Hz. Check for an extra frame limiter and any manual TDP cap. Start in an offline game without anti-cheat. Use a Steam Input layout that maps the right stick to gamepad camera control.
5. The **Eclipse** tile toggles generation. **Disable generation** means it is enabled. The in-game HUD is automatic. Pulse runs during generation.

## Interpolation and extrapolation

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/frames.en.svg" alt="A and B are real. Interpolation reconstructs I between them. Extrapolation moves beyond B to P." width="900"></p>

* **Interpolation** reconstructs an instant between two real images. When a real image arrives, the engine tests the preceding motion against both images. Once the new analysis completes, another in-between phase can use the updated motion.
* **Extrapolation** fills a missing display slot with a short projection of the last completed real pair. Predictions never feed later predictions. A steady 45 → 90 cadence normally needs interpolation alone.
* Both indicators can light during one sample interval. These reflect scheduling decisions. Output FPS counts confirmed new presentations separately, excluding duplicates and unknown flips.
* Steady 45 → 90 uses a one-slot offset. Repeated late arrivals in a turn or three consecutive 3–5 slot intervals can add a second slot at 90 Hz, costing up to **11.1 ms** of additional latency. A single punctual arrival mid-turn no longer forces an abrupt catch-up. Repeats remain possible across cuts, missing history and GPU pressure.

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

## Camera turns in 1.0.1

The lantern, fabric and wires should move together during a turn. Kedavra checks motion across the screen and tries additional samples where repeated detail confuses the fit. A confirmed turn gives neighbouring background pixels one continuous camera path. Local motion, object boundaries and a fixed reticle receive separate checks.

Both sources contribute according to visibility. When one ray falls outside the screen, the other image can cover that edge. If neither source is available, Kedavra keeps a real pixel. Confirmed deceleration shortens the projection. When the presentation offset changes, the scheduler accounts for motion already displayed.

Directional blur follows the speed of a confirmed turn. It runs on both real and synthetic presentations to reduce the change in sharpness between them. The original images still drive motion estimation. Masks protect the sight and static detail. Under timing pressure the effect can pause.

**PACE** reports the share of refresh slots with a fresh, timely presentation from DRM timestamps. Skips, repeats and irregular intervals lower the result. Incomplete data can hide the reading. Even 100% in a window cannot certify the trajectory of every object.

[Watch the comparison](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4) · [Lossless crops and method](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.1-Eclipse/docs/eclipse-1.0.1)

Tests used software Vulkan. Thin objects, transparency, occlusions, sudden reversals and 20–25 FPS input can still cause artifacts. The additional samples and registers have a cost. Sustained output, latency and power use on Steam Deck OLED require device testing.

## Editions

[Compare the three editions, their interfaces and technology](https://github.com/wavessevaw/GFG-Extreme#editions)

| | Eclipse 1.0.1 | Extreme Lite 4.1.2 | Extreme Pro 4.1.1 |
|---|---|---|---|
| Generation | Interpolation and short projection | Interpolation | Interpolation |
| Controls | Single tile, automatic Pulse and HUD | Four modes and Governor | Four modes, Governor and advanced controls |
| Power | SteamOS | TDP management | TDP and resource management |
| SR, Focus and Blade | No | No | Yes |

## Reverting

Disable generation, uninstall Eclipse through Decky and reboot. The patched Gamescope is temporarily mounted over the stock file. An unconfirmed trial boot causes the next boot to skip the engine. Settings remain in ~/.config/gfg-eclipse and shared engine files in /var/lib/kedavra. To switch editions install the corresponding plugin and engine.

GPL-3.0-or-later.
