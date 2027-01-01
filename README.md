# GFG Eclipse 3.0.0 · Direct

[Русский](https://github.com/wavessevaw/GFG-Extreme/blob/v3.0.0-Eclipse/README.ru.md) · [Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v3.0.0-Eclipse/GFG-Eclipse-3.0.0.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v3.0.0-Eclipse/SHA256SUMS.txt) · [GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/01dcf012c9e44dc9075c1075e68eadabb952ea34/kedavra)

![Eclipse Direct](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/direct.png)

**One switch for frame generation in SteamOS Gaming Mode.** GSF Kedavra uses a pair of real game images to reconstruct motion inside Gamescope. Direct can check depth and motion from a compatible Vulkan pass before deciding which surface should be visible. SteamOS controls clocks and power.

> Use Direct only in offline games without anti-cheat that permit third-party Vulkan layers. Eclipse does not determine whether a game allows them. Direct needs a compatible 64-bit Vulkan process. A Proton game can use it when DXVK or VKD3D-Proton exposes suitable resources and the container can see the layer.

## Install or update

1. Close the game. Keep your previous ZIP. If switching from Pro, Lite or standalone Kedavra, disable and remove it and reboot first. The editions share the Gamescope path.
2. Open **Decky → Settings → Developer → Install Plugin from ZIP**. Select **GFG-Eclipse-3.0.0.zip** without extracting it.
3. In **GFG Eclipse**, choose **Install engine** or **Update engine** and reboot. Review the current edition if you see **Replace engine**. The plugin and the engine update separately.
4. Open a supported game's **Library page**. In Decky, press **Enable generation** before pressing Play. If generation is already on after an upgrade, switch it off and on once for that game. The switch controls generation globally. The launch prefix is scoped to the selected Steam AppID.
5. If you enabled Eclipse inside a running game, optical generation works immediately. Relaunch the game once to let Vulkan load Direct. Changing a launch option cannot attach a layer to an existing Vulkan instance.

<p align="center"><img width="260" src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/enable.png" alt="Enable generation"> <img width="260" src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/panel.png" alt="Disable generation"></p>

The actual panel rendered in a browser with sample readings. The ring shows output FPS and the real game rate. **LAST FPS** marks a paused reading. A displayed number alone cannot confirm smooth pacing or Direct use.

### Steam and mods

Eclipse uses the Steam client to read the selected game's launch options twice. It puts its environment variables before an existing wrapper and preserves ordinary arguments after the Steam placeholder. It verifies the new string and stores only AppIDs locally. It skips ambiguous placeholders, complex shell commands, custom Direct settings and unsupported shortcuts. A simultaneous editor can still race Steam's write. Avoid changing options while toggling. No game selected, no safe edit or no supported buffers means optical interpolation remains available.

**Disable generation** removes the prefix from managed launch strings. Disable before uninstalling. If Steam was unavailable, check the game's Properties. Only remove the leading `GFG_ECLIPSE_APP=<appid> GFG_DIRECT=1 ` owned by Eclipse and, if present immediately after it, the Eclipse-added `GFG_ECLIPSE_ARGS=1 %command%` segment. Keep any existing mod wrapper and its own placeholder. A manually added Direct variable remains yours to manage. For optical-only use, enable from the Steam home screen with no game running.

## What changes during a turn

![Verified depth and motion path](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/path.png)

- **Direct** samples relative depth and brightness on a 192 × 120 grid. An optional 96 × 60 motion field is checked for sign and scale. The solver compares 256 spatial samples to both real images and rejects uncertain matches. A validated pair can still use optical motion in individual regions.
- **Continuum** checks frame readiness against camera motion during consistent SDR turns at 80 Hz and above. It can adjust where a refresh falls between the two known views. Pressure or unstable motion suspends the correction.
- **Kedavra Pulse 3** correlates both sticks with measured rotation and scale change. A complete gamepad report is timed as a unit. Trigger changes suspend corrections. The visual solver also works without a controller.
- **Foreground and texture protection** follows a slower surface through a turn, checks motion inside a silhouette and limits isolated colour spikes in disputed areas. The central sight is protected. Thin highlights can still soften, and an object missing from both inputs cannot be recovered reliably.

| Display | Source ceiling | Nominal target |
|---|---:|---:|
| Steam Deck OLED · 90 Hz | 45 FPS | 90 FPS |
| Steam Deck OLED · 80 Hz | 40 FPS | 80 FPS |
| Steam Deck LCD or OLED · 60 Hz | 30 FPS | 60 FPS |

At 30 FPS on a 90 Hz display, two intermediate views normally fit between real frames. At 25 FPS, source intervals often span three or four refreshes. At 60 Hz the ordinary 30 FPS interval has one midpoint, with up to two inserts during dips. Late frames and cuts can cause holds. At 90 Hz, the scheduler usually looks back two to three refreshes, sometimes four with repeated long gaps. This offset is only one part of input latency.

## Check Direct on the device

Inspect `/run/user/$(id -u)/kedavra-status.json` while turning the camera in the foreground game. Compare changes over several seconds. **direct_packets** counts deliveries, **direct_matched** counts verified pairs, **direct_motion** counts pairs with a supported motion scale, and **direct_pauses** tracks capture backoff. Packet receipt alone does not establish a match.

The pass must provide readable single-sample SDR colour and stored depth at the display surface resolution, up to 1920 × 1200. HDR, separate depth passes, internal scaling and MSAA may leave only optical processing. At 1280 × 800, copying D32F and RGBA8 costs 8.19 MB per capture, or 12.29 MB with RG16F. Multiple captures per frame are possible. [Implementation and replay protocol](https://github.com/wavessevaw/GSF_Kedavra/blob/01dcf012c9e44dc9075c1075e68eadabb952ea34/kedavra/direct/README.md) · [Synthetic comparison](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/validation.png)

Tests used software Vulkan, simulated controller reports and a Decky test harness. Steam Deck performance, Proton compatibility, physical input latency and energy use require hardware validation. Compare the same route at fixed settings, refresh and TDP. Watch for repeats, thin detail, weapon edges and native frame rate.

## Rollback

Close the game, disable generation, install the [Sonic 2.0.0 ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip), replace the engine and reboot. To return to stock Gamescope, disable generation, remove Eclipse through Decky and reboot. The boot mount keeps the stock executable in place.

[All editions](https://github.com/wavessevaw/GFG-Extreme#editions) · [Sonic guide](https://github.com/wavessevaw/GFG-Extreme/blob/v2.0.0-Eclipse/README.md) · GPL-3.0-or-later
