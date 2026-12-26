![GFG Eclipse · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.2-Eclipse/docs/eclipse-1.0.2/eclipse-cover.png)

# GFG Eclipse 1.0.2

[Русский](README.ru.md) · [Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip) · [Release notes](RELEASE_DESCRIPTION_ECLIPSE_1_0_2.md) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/SHA256SUMS.txt) · [GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/2eb39fe5b29e5dd2c49a7fecbe0425544eb0205e/kedavra)

GFG Eclipse is a standalone Decky plugin for Steam Deck LCD and OLED. Gamescope schedules real and generated frames. SteamOS controls power and clock speeds. The automatic ×2 target is **30 → 60** at 60 Hz and **45 → 90** at 90 Hz. The game can run below the source ceiling.

**Upgrading from 1.0.0 / 1.0.1.** Close the game, install the ZIP over the current plugin and choose **Update engine** → **Reboot now**. The turn changes live in the engine. If Decky removed it, choose **Install engine**.

## Installation and upgrades

1. Save and close the game. If switching from GFG Extreme Lite, Pro or standalone GSF Kedavra, turn off the previous generation mode, let its power settings restore, uninstall it in Decky and reboot. These editions share a Gamescope path.
2. Install **GFG-Eclipse-1.0.2.zip** directly in Decky settings → Developer → **Install Plugin from ZIP**.
3. Open **GFG Eclipse**. Choose **Install engine**, **Update engine** or **Replace engine**, then **Reboot now**. If Decky removed the previous installation, install the engine again.
4. Set SteamOS to 60 Hz on LCD or 90 Hz on OLED. Check for an extra frame limiter and any manual TDP cap. Start in an offline game without anti-cheat. Use a Steam Input layout that maps the right stick to gamepad camera control.
5. The **Eclipse** tile toggles generation. **Disable generation** means it is enabled. The in-game HUD is automatic. Pulse runs during generation.

## Interpolation and extrapolation

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/frames.en.svg" alt="A and B are real. Interpolation reconstructs I between them. Extrapolation moves beyond B to P." width="900"></p>

* **Interpolation** uses real images on both sides of a display instant. At steady ×2, outside confirmed turns, Kedavra can compute motion in both directions from the incoming pair before showing the midpoint. It repairs local disagreements twice. Measured GPU cost determines when this path runs. Under pressure Eclipse can validate prior motion against both images instead.
* **Extrapolation** fills a gap when the game is late. Two completed pairs must agree on camera motion before a second, longer projection can follow a normal ×2 interval. The two steps use up to 50% and 85% of the last real displacement. Neither feeds the next. The scheduler accounts for the distance already shown when the next real frame arrives. Regular ×2 normally needs interpolation alone.
* Both indicators can light during one sample interval. These reflect scheduling decisions. Output FPS counts confirmed new presentations separately, excluding duplicates and unknown flips.
* A steady ×2 sequence has a one-refresh offset. Repeated late arrivals in a turn or three consecutive 3–5 slot intervals can add another refresh of latency (**11.1 ms** at 90 Hz or **16.7 ms** at 60 Hz). Cuts, missing history and GPU pressure can still require a hold.

## Kedavra Pulse

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/pulse.en.svg" alt="A right turn agrees with the right stick. Releasing it can shorten the projection." width="900"></p>

Eclipse compares the direction of the right stick, including diagonals, with measured camera motion. The first supported real pair can establish a match even during a constant turn. Changes in speed can retime an interpolated view. A release or reversal can shorten an extrapolation. With sufficient variation the engine refines the lag, axis and sensitivity estimate. A trigger transition suspends corrections for 180 ms. Pulse keeps the times of individual controller reports when available. At the normal one-refresh offset after two consecutive direction matches, a sharp release or reversal can already brake the first projection before sensitivity calibration finishes. Buffered views use input aligned to the time being reconstructed.

| Panel field | Meaning |
|---|---|
| Right stick | Connected means read access. No pad, No access or Multiple pads leave image-based generation running. |
| Matched pairs | Real pairs whose measured camera direction agreed with the right stick. |
| Timing corrections | Decisions to retime interpolation or shorten projections. A constant pan can have zero corrections. The shader also checks pixel eligibility. |
| REAL and PACE | Measured source rate and regularity of presentation. On opening Steam, LAST FPS identifies a previous sample shown for up to five seconds. |

Try a steady turn, release the stick and turn back. Matched pairs should increase with ordinary camera control. If it stays at zero, check the right-stick mapping and duplicate virtual gamepads. Mouse emulation and direct gyro readings are unsupported. Some games assign the stick to menus or steering. Uncertain matches retain visual timing.

The reader never grabs the device or sends game commands. Axis samples live in memory only. Access pauses in the Steam menu.

## Camera turns in 1.0.2

The lantern, fabric and wires should move together during a turn. Kedavra checks motion across the screen and tries additional samples where repeated detail confuses the fit. A confirmed turn gives neighbouring background pixels one continuous camera path. Local motion, object boundaries and a fixed reticle receive separate checks. Repeating stripes must also pass a neighbourhood test before they can be treated as a fixed line.

Both sources contribute according to visibility. When one ray falls outside the screen, the other image can cover that edge. If neither source is available, Kedavra keeps a real pixel. Confirmed deceleration shortens the projection. When the presentation offset changes, the scheduler accounts for motion already displayed.

Directional blur follows the speed of a confirmed turn. It runs on both real and synthetic presentations to reduce the change in sharpness between them. The original images still drive motion estimation. Masks protect the sight and static detail. Under timing pressure the effect can pause. The exposure filter now uses three samples instead of five per affected pixel.

**PACE** reports the share of refresh slots with a fresh, timely presentation from DRM timestamps. Skips, repeats and irregular intervals lower the result. Incomplete data can hide the reading. Even 100% in a window cannot certify the trajectory of every object.

[Watch the comparison](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) · [Lossless crops and method](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse/docs/eclipse-1.0.2)

Tests used software Vulkan. Thin objects, transparency, occlusions, sudden reversals and 20–25 FPS input can still cause artifacts. The additional samples and registers have a cost. Sustained output, latency and power use on Steam Deck LCD / OLED require device testing.

## Editions

[Compare the three editions, their interfaces and technology](https://github.com/wavessevaw/GFG-Extreme#editions)

| | Eclipse 1.0.2 | Extreme Lite 4.1.2 | Extreme Pro 4.1.1 |
|---|---|---|---|
| Generation | Interpolation and short projection | Interpolation | Interpolation |
| Controls | Single tile, automatic Pulse and HUD | Four modes and Governor | Four modes, Governor and advanced controls |
| Power | SteamOS | TDP management | TDP and resource management |
| SR, Focus and Blade | No | No | Yes |

## Reverting

Disable generation, uninstall Eclipse through Decky and reboot. The patched Gamescope is temporarily mounted over the stock file. An unconfirmed trial boot causes the next boot to skip the engine. Settings remain in ~/.config/gfg-eclipse and shared engine files in /var/lib/kedavra. To switch editions install the corresponding plugin and engine.

GPL-3.0-or-later.
