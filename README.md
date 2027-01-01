# GFG Eclipse 3.0.0 · Direct · Interpolation Only

**Hardware test build 3.0.0-direct.1** · [Русский](README.ru.md)

Every synthetic frame uses two real game images. Both have already arrived. The same rule applies at 60, 80 and 90 Hz, including during a slowdown. Eclipse can repeat a frame or show a real frame early if a safe intermediate is unavailable. It never advances the camera beyond the newest source. The plugin and the included Gamescope runtime must both report the new version.

## Direct compatibility

The normal panel has a wolf FPS ring and one switch. Pulse still reads both sticks. Setup and errors appear only when needed. Decky registers a user-local, per-game opt-in Vulkan layer. Resource selection is automatic. Do not use Direct with anti-cheat, online games or applications that prohibit third-party layers.

Direct looks for stored, copyable colour and depth in a single pass in 64-bit Vulkan applications, including compatible Proton configurations. SDR, single-sample, matching-resolution passes only. It checks colour witnesses against both real images, reads the depth clear convention and can identify motion in an optional RG16F attachment. An uncertain match, HDR, render scaling or missing buffers leaves the optical path in use. No extrapolation. Extra copies consume time and memory. Game compatibility and performance on Deck are unconfirmed.

While turning the camera compare consecutive samples from `/run/user/$(id -u)/kedavra-status.json`. Look for increasing `direct_packets` (delivery), `direct_matched` (verified pairs), `direct_motion` (pairs with a supported motion scale on at least one axis) and `direct_pauses` (backoffs). These counters describe eligibility. They cannot measure visual improvement. Close the game and uninstall via Decky to unregister the layer.

## Continuum and Visibility

During steady turns **Continuum** compares the times real frames become available with visual motion. This can even out a 25 or 27 FPS turn on a 90 Hz display. A late phase inside the same pair can take the place of a direct source presentation. The additional warp requires GPU headroom. Unstable timing or pressure disables the adjustment. This timing path runs in SDR at 80 Hz and above. The existing 60 Hz clock stays in effect.

**Visibility** checks whether a foreground object is blocking a background sample. A small trained model adjusts the mix at disputed background edges. A second camera fit checks for a change in scale during a running turn. **Continuum shifts** appears after the first correction and counts scheduling decisions. Verified presentations have separate counters.

## Install on Steam Deck

1. Save and close the game. Turn generation off. Keep your previous Eclipse ZIP. When switching from Pro, Lite or standalone Kedavra, disable and remove that plugin and reboot first. They share the Gamescope path.
2. In **Decky → Settings → Developer → Install Plugin from ZIP**, open **GFG-Eclipse-3.0.0-direct.1.zip** without unpacking it. This replaces Eclipse in place.
3. In **GFG Eclipse**, select **Update engine** or **Install engine**. If prompted to replace another engine, first check which edition is installed. Reboot after installation. Updating Decky files alone cannot switch the running compositor.
4. For one **offline game without anti-cheat**, set Steam launch options to `GFG_DIRECT=1 %command%`. With an existing wrapper, prepend only `GFG_DIRECT=1 `. Choose a refresh rate in SteamOS, launch the game and press **Enable generation**. Remove the variable and restart the game to go back to optical interpolation.
5. To roll back, remove the launch option, close the game, disable generation, reinstall the previous ZIP, confirm **Replace engine** if prompted and reboot. For stock Gamescope, disable generation, uninstall Eclipse in Decky and reboot. A second boot skips a failed unconfirmed trial. Configuration and shared runtime files can remain on disk.

## What to check

- Pulse 3.0 reads both sticks. In SDR it can adjust timing inside a measured pair when the image confirms the relationship. A trigger transition temporarily suspends corrections. The visual path works without a controller. Motion Lock, Oracle, Resonance, foreground and sight protection, the HUD and the FPS/Pace counters remain available.
- The base cap is half the refresh rate. At 90 Hz with a steady 30 FPS source, the intended sequence is one real image and two intermediate images. At 25 FPS the usual intervals span three or four ticks. Continuum can interpolate the last tick as well. At 60 Hz with 30 FPS there is one insert, with a maximum of two on dips.
- Waiting for the second image costs time. At 90 Hz expect a two-to-three-tick clock offset at 25–45 FPS, typically 33.3 ms at 25–30. Repeated five-tick gaps can require four ticks (44.4 ms). These are scheduler offsets, not measured input latency. Cuts, low confidence and GPU pressure can still cause holds. Hidden surfaces and fast moving silhouettes remain difficult.
- Hardware frame rate, Pace, latency and power draw have not been verified. This is a separate test build. The archived Sonic guide below describes the older stable branch only.

---

![GFG Eclipse 2.0.0 Sonic for Steam Deck](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/sonic.png)

# GFG Eclipse 2.0.0 · Sonic

[Русский](README.ru.md) · [Download Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/SHA256SUMS.txt) · [Release notes](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v2.0.0-Eclipse)

**Set the display rate in SteamOS. Turn on Eclipse in Decky.** GSF Kedavra handles frame generation inside Gamescope, while SteamOS manages power and clocks. On Steam Deck OLED at **90 Hz**, Sonic targets **45 → 90 FPS**. It can interpolate between game frames, predict a short step through a late arrival and use a recent right-stick reading to adjust the camera. At **60 Hz** on LCD or OLED, it waits for both real frames and uses interpolation alone.

| Display setting | Game FPS ceiling | Output target | One refresh | Generation |
|---|---:|---:|---:|---|
| OLED · 90 Hz | 45 | 90 FPS | 11.1 ms | Hybrid |
| OLED · 80 Hz | 40 | 80 FPS | 12.5 ms | Hybrid |
| LCD or OLED · 60 Hz | 30 | 60 FPS | 16.7 ms | Interpolation only |

These are timing targets. A game can run below its ceiling, and the display can repeat a frame. Generating a view does not advance game logic or create another input sample in the game.

## Install or update

1. Save and close your game. When switching from Pro, Lite or standalone GSF Kedavra, disable the old mode, let its power settings restore, uninstall that plugin and reboot. The editions share a Gamescope path.
2. In Decky settings → Developer → **Install Plugin from ZIP**, select **GFG-Eclipse-2.0.0.zip** without unpacking it. You can install over Eclipse 1.0.2.
3. Open **GFG Eclipse**. Choose **Update engine** for an upgrade, **Install engine** for a fresh installation or **Replace engine** if prompted. Select **Reboot now**. Updating the plugin alone leaves the running engine unchanged.
4. Choose the **display refresh rate** in SteamOS. Check for a second FPS limiter or a manual power cap. Start in an offline game without anti-cheat. For Pulse, choose a Steam Input layout that maps the right stick to gamepad camera control.
5. Press the **Eclipse** tile. **Disable generation** means it is enabled. The in-game HUD starts automatically.

The installer needs root access to mount its version of Gamescope at boot. It checks free space on the filesystem backing `/var/lib/kedavra` and keeps the bundled license texts in the plugin to avoid a second copy there.

## When a frame arrives late

![Display timeline showing hybrid generation at 90 Hz and real pairs at 60 Hz](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/clock.gif)

### 90 and 80 Hz · Hybrid

At a steady ×2 cadence, **interpolation** normally fills the space between real frames. If the next game frame misses its slot, **extrapolation** can continue a confirmed pan briefly. Every projection starts from real game frames. When the game catches up, Kedavra accounts for the motion already shown.

Compared with [Eclipse 1.0.2](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse), Sonic checks its projected camera speed against the next measured pair. A close match across a sustained turn can permit a third short projection after two successful steps. A reversal, lost tracking or GPU pressure can shorten the prediction or force a hold.

**Motion Lock** keeps the timing offset consistent through a turn. **1 tick** is typical at steady ×2. **2 ticks** gives the engine another refresh to receive a real image, adding about 11.1 ms at 90 Hz. **Idle** means no turn is locked.

A camera can travel the same distance per game frame even when the display receives frames two, then three, then two refreshes apart. Sonic compares recent movement by source rate and direction. When that pattern holds, it gradually adjusts the spacing of the views. If camera travel already follows elapsed display time, it keeps the ordinary schedule.

### 60 Hz · Real pairs only

Choose **60 Hz** in SteamOS on either model. An in-game FPS cap alone leaves the panel rate unchanged. Look for **INTERPOLATION ONLY** in Eclipse. The Pulse panel disappears. Camera prediction and stick-based corrections are off.

| Arrival of game frames A and B | Intended display sequence |
|---|---|
| Two refreshes apart, about 30 FPS | A → ½ → B |
| Three refreshes apart, about 20 FPS | A → ⅓ → ⅔ → B |

Both inserts use the same measured motion between A and B. B also starts the next pair. The source ceiling stays at 30 FPS through dips. The normal presentation offset is two refreshes, about **33.3 ms**, one refresh longer than a single-tick path. Total input latency also depends on the game and display.

There are at most two inserts per pair. Below 20 sustained game FPS, some refreshes must repeat an image. Cuts, stalls and high load can also skip an insert.

## Camera motion and fine detail

![Camera motion and the separate motion of a foreground object](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/vision.png)

During a turn, the scenery can cross the screen while the sight stays still and the weapon recoils. Kedavra checks nearby motion before applying the background trajectory to a hand, weapon or character. It tests visibility at both ends of a pair so a newly exposed edge can use the image that actually contains it.

In hybrid SDR turns, **Oracle** checks how closely the previous camera estimate matches the next real image across a 16 × 16 grid. Separate samples test whether a proposed detail correction helps. **Resonance** uses that evidence to restore a limited amount of fine contrast in eligible interpolations. It backs off where the two images disagree and skips the central sight area and HDR.

A short directional blur can follow turn speed on eligible real and generated views in hybrid mode. The engine estimates motion from the original images. It can pause the effect and skip extra checks under load.

## Kedavra Pulse 2.0

![Right-stick motion, camera agreement and braking on release](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/pulse.gif)

Turn the camera, let go of the right stick, then reverse direction. Pulse compares the stick with measured camera motion. During a sustained, confirmed SDR turn, a fresh reading can move the displayed camera slightly forward on both real and generated views. Releasing or reversing the stick can shorten a prediction. Aiming or firing blocks the forward adjustment.

Pulse reads the controller without taking exclusive access or sending commands. Axis samples stay in memory. Sampling pauses in Steam menus. If **Matched pairs** stays at zero, check the right-stick mapping and duplicate virtual gamepads. Mouse emulation and direct gyro readings are unsupported. Image-based generation can continue without a compatible pad.

## Read the panel

| Indicator | What it tells you |
|---|---|
| **FPS / REAL / Base cap** | Confirmed new presentations per second, incoming game frames per second and the current game ceiling. Repeats and unknown presentations do not add to confirmed FPS. |
| **PACE** | Share of refresh slots with a fresh, timely presentation. Repeats, skips and uneven intervals lower it. Incomplete timing data can hide it. |
| **INTERPOLATION / EXTRAPOLATION** | Requests during the latest sample. Both may light up in one hybrid sample. |
| **Right stick / Matched pairs** | Controller access and the count of game-frame pairs whose motion agreed with the stick direction. |
| **Timing corrections** | Retiming and braking decisions. A steady turn can have zero corrections. Requests for a small camera advance are counted separately inside the engine. |
| **LAST FPS / (last)** | The last game sample, held for up to five seconds while Steam is open. |

**Check the picture as well as PACE.** A timely frame can still show a broken edge. Watch thin lines, transparent objects, recoil and sudden stops, especially at 20–25 game FPS. Software Vulkan replays cannot establish sustained FPS, input latency, power use or compatibility on your Deck.

## Other editions and rollback

[Compare the editions](https://github.com/wavessevaw/GFG-Extreme#editions) · [Pro 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Pro) · [Lite 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite)

Eclipse offers one generation switch and leaves TDP to SteamOS. Lite and Pro use interpolation and offer four power modes with Governor. Pro also includes Super Resolution, Focus and Blade.

- **Return to Eclipse 1.0.2.** Disable generation, install the [1.0.2 ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip) in Decky, select **Replace engine** or **Install engine**, then **Reboot now**.
- **Return to stock Gamescope.** Disable generation, uninstall Eclipse in Decky and reboot. The boot mount leaves the original binary intact. If a trial boot fails before engine health is confirmed, reboot again. The boot guard skips the unconfirmed engine. Settings remain in `~/.config/gfg-eclipse` and shared runtime files in `/var/lib/kedavra`.

GPL-3.0-or-later.
