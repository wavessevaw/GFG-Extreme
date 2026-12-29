# GFG Eclipse 2.0.0-beta.3

[Русский](README.ru.md) · [Eclipse 1.0.2 guide and comparisons](https://github.com/wavessevaw/GFG-Extreme/blob/c9deaf478af96649aad6205fc3b25eecc991d2a8/README.md) · Engine `kedavra-2.0.0-beta.3`

**Experimental Decky plugin for Steam Deck LCD and OLED.** This beta targets uneven camera turns when a game delivers frames late. It needs root access to mount a patched Gamescope at boot. SteamOS still controls refresh rate, TDP and clocks. Sustained FPS, input latency, battery life and compatibility on physical Decks remain unverified.

**Changes in beta 3.** During camera turns, the engine checks local motion near foreground edges to keep the background from pulling the outline of a hand, weapon or character along with it. When a real frame arrives after three refresh intervals, one uncertain motion estimate can now preserve an established two-tick delay. Small speed variations are less likely to reset timing during a steady turn. Neither change guarantees a steady image, especially during recoil or sudden changes of direction.

**Changes in beta 2.** During SDR turns, the engine refines the camera path using texture from two real frames. It keeps the original estimate if other sample points do not confirm the refinement. Prediction and interpolation use the same moving interval when a pan resumes after a hold. This helps reduce shimmer on stripes and fine detail. The engine can skip extra checks under load. Artifacts and missed 60 or 90 Hz presentation slots remain possible.

## Install or update

1. Save and close the game. If switching from GFG Extreme, Lite, Pro or standalone GSF Kedavra, disable the old mode, let its power limits restore, uninstall that plugin and reboot. They share the same Gamescope path.
2. In Decky settings → Developer → **Install Plugin from ZIP**, select `GFG-Eclipse-2.0.0-beta.3.zip` without extracting it. You can install over Eclipse 1.0.2, Beta 1 or either Beta 2 package. This build retains the Beta 2 installer fix that keeps license texts in the plugin and avoids duplicating them in `/var/lib/kedavra`.
3. Open **GFG Eclipse**. Choose **Update engine** when upgrading, **Install engine** for a fresh install or **Replace engine** if prompted. Select **Reboot now**. Beta 2 and Beta 3 both use protocol 10. You still need to update the engine and reboot to run the new code.
4. Choose a refresh rate in SteamOS and check for a second FPS limiter. Try an offline game without anti-cheat. Map the right stick to gamepad camera control in Steam Input.
5. The **Eclipse** tile is the only switch. **Disable generation** means generation is on. The HUD and Pulse run automatically.

| SteamOS setting | Game FPS ceiling → display target | One refresh tick |
|---|---|---|
| 60 Hz LCD or OLED | 30 → 60 | 16.7 ms |
| 80 Hz OLED | 40 → 80 | 12.5 ms |
| 90 Hz OLED | 45 → 90 | 11.1 ms |

The game can run below the ceiling. Actual output may also fall short of the target.

## What changes during a turn

- **Motion Lock** tries to keep a consistent presentation offset through a turn. **1 tick** is usual at steady ×2. **2 ticks** allows more interpolation when frames arrive late, at the cost of another refresh of delay. **Idle** means no turn is locked.
- **INTERPOLATION** fills the gap between real frames. **EXTRAPOLATION** can cover a late frame during a steady pan. The engine checks predicted camera speed against the next real pair. A close match can allow a third short projection. Each uses real frames as its source. A poor match limits further prediction.
- **Kedavra Pulse 2.0** can use a recent right-stick reading to advance the visible camera slightly on eligible real and generated presentations in SDR. The shader checks local movement to avoid shifting stationary sights and thin lines. Pulse reads input without grabbing the device or sending commands. Axis samples stay in memory. Steam menus pause sampling.

Try a steady turn, release the stick and reverse. **Right stick** shows whether Pulse can read the pad. **Matched pairs** counts direction matches. **Timing corrections** counts retiming and braking decisions. It can stay at zero during a steady pan. A request to advance the camera is counted separately and the shader may reject it. Image-based generation can continue without a supported pad.

**REAL** shows source FPS. **PACE** tracks timely new presentations. **LAST FPS** and **(last)** show the previous sample for up to five seconds in Steam. Watch for repeats, ghosting and overshoot around fast stops, transparency or newly exposed edges, especially at 20–25 source FPS. High PACE can coexist with visible artifacts.

## Roll back

- **Beta 2** — Disable generation, install `GFG-Eclipse-2.0.0-beta.2-install-fix.zip` in Decky, choose **Replace engine** if prompted, then **Reboot now**.
- **Eclipse 1.0.2** — Disable generation, install the [1.0.2 ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip) in Decky, choose **Replace engine** or **Install engine**, then **Reboot now**.
- **Stock Gamescope** — Disable generation, uninstall Eclipse through Decky and reboot. The boot mount leaves the original binary intact. If a trial boot fails before engine health is confirmed, reboot again. The boot guard skips the unconfirmed engine. Settings remain in `~/.config/gfg-eclipse` and shared runtime files in `/var/lib/kedavra`.

GPL-3.0-or-later.
