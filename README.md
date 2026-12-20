# GFG Eclipse · Test 1

[Русский](README.ru.md) · [Pinned Gamescope source and replay instructions](https://github.com/wavessevaw/GSF_Kedavra/blob/6ee229f16766a80c60dc778c529a84df0503e23e/kedavra/predictive/INPUT_ASSIST.md)

A stand-alone experimental Decky plugin targeting Steam Deck OLED at 90 Hz. The package includes a matching Gamescope KEDAVRA runtime. SteamOS retains control of power and clocks. The packaging script excludes the Governor, actuator, power models and legacy controller. Their sources remain available for comparison. No Focus or Blade processing is included.

## Install

1. Save your game. Disable the previous generator and allow its controller to restore power limits. Remove other GFG and standalone Kedavra Decky plugins and reboot. The engines share one mount.
2. In Decky settings use Developer → Install Plugin from ZIP and select **GFG-Eclipse-Test-1.zip**. Open **GFG Eclipse**, select **Install engine** or **Replace engine**, then **Reboot now**.
3. Use 90 Hz, remove competing FPS caps and check any manual SteamOS power limit. Start with an offline game without anti-cheat. Generation starts enabled. Toggle **Disable generation** / **Enable generation**, **Input Assist** and **HUD** independently.

## Presentation

The native ceiling stays at half refresh. At 90 Hz, three consecutive native intervals spanning 3–5 slots change the display offset from one to two slots. This can add 11.11 ms of presentation delay in exchange for an additional in-pair sample. A two-slot native arrival restores the shorter offset. Interpolation uses both endpoints. Late frames can trigger bounded projection from a completed real pair. Stalls, cuts, GPU pressure or missing history can still cause holds. The output ring counts classified new flips, Real FPS counts source arrivals and Pace indicates presentation regularity. LAST FPS identifies a sample retained for up to five seconds over the Steam overlay. A dash means no valid reading.

An asymmetric real-image neighbourhood test and a two-sided estimate of the boundary crossing phase protect silhouettes when the camera rotates. These checks add texture reads. Fine overlays, moving occluders, transparency and newly visible regions can still fail. Neither 90 distinct frames per second nor hardware performance has been verified on a Steam Deck.

Input Assist reads a single accessible gamepad without grabbing it. It learns stick timing from completed camera displacement, retimes supported interpolation and brakes extrapolation on release or reversal. Trigger transitions suspend corrections. It never simulates input, logs individual axes or reads keyboard events. Mouse and raw gyro control are outside this build. Learning indicates calibration and Tracking indicates a current fit. The number counts timing hints since Gamescope started. Missing, inaccessible or ambiguous pads leave visual generation running. Sampling pauses over Steam UI.

## Rollback

Turn generation off, uninstall Eclipse in Decky and reboot. The managed unit is disabled and the temporary bind mount ends on reboot. The stock Gamescope file is preserved. An unconfirmed trial is skipped on the next boot. Settings in `~/.config/gfg-eclipse` and shared runtime files in `/var/lib/kedavra` can remain. Reinstall the corresponding Lite or Pro plugin and engine to switch back.

GPL-3.0-or-later.
