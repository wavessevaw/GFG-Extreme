# GFG Extreme 5.0.0 Lite · Eclipse + Flux · R2

[Download GFG-Extreme-v5_0_0-Lite-r2.zip](https://github.com/wavessevaw/GFG-Extreme/releases/download/v5.0.0-Lite-r2/GFG-Extreme-v5_0_0-Lite-r2.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v5.0.0-Lite-r2/SHA256SUMS.txt) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/01dcf012c9e44dc9075c1075e68eadabb952ea34/kedavra) · [Validation and raw data](https://github.com/wavessevaw/GFG-Extreme/tree/v5.0.0-Lite-r2/validation)

[Русский](README.ru.md)

### 5.0.0 reissue · R2

**If installation stopped at “need 10 MiB, available 7 MiB”**, install the **-r2.zip** through Decky over the same edition. Reopen GFG, choose **Try again** or **Install engine** if prompted and reboot after installation. Decky still displays 5.0.0. A working 5.0.0 engine can stay in place.

The installer keeps the license notices in the Decky package, shares identical installed libraries and stages only the required files. When new libraries cannot fit in /var, it can store them in a protected directory on a separate /home partition. Gamescope and the loader stay in /var. Insufficient space or a failed preflight leaves the previous engine in place. Do not delete system files.

Both ZIPs passed sandboxed fresh install, reinstall, upgrade from 4.1.2 and edition changes with 7 MiB of simulated free space on /var and space on /home. The actual loader and packaged binaries ran. SteamOS boot and physical storage conditions still require device verification.

**Lite Autopilot at 90 Hz** can move back up after a demanding scene. Flux now distinguishes holding the current base from passing a higher one. A short power increase of up to 3 W stays within the existing ceiling and is reversed on a failed trial. The higher rate must sustain the stricter output and pacing checks. Battery keeps its 30 FPS target. The 60 Hz policy is unchanged.

Across five virtual scene transitions the original Lite did not lock 45 FPS again within 20 minutes. R2 locked 45 in 65–71 seconds. Higher native rates can increase draw. In the 12-scenario Autopilot replay the modeled averages rose from 31.31 to 32.89 native FPS and from 12.33 to 13.13 W.

**Eclipse interpolation in Gamescope.** Kedavra analyses two real frames, tracks camera motion with Pulse and reconstructs the views between them. The compositor reports real frames, generated frames and repeats separately. Stick input can support a camera estimate when the picture agrees. Optical generation works without game integration.

**Lite** keeps the green Dash and four profiles. It runs the same Gamescope executable as Eclipse 3.0.0 Direct, with a matching Lite installer and the new power controller.

### Flux · power control around a playable base

Start with **Battery, Auto, 90 Hz**. The usual target is 30 native FPS. In Battery or Autopilot with an automatic 27–30 FPS point at 80–90 Hz, Flux can use margin down to 27 FPS while checking the actual stream. A stable 27 FPS alone does not justify another power cut. At 60 Hz the controller protects the tighter 30 FPS cadence. Quality skips regular downshifts.

* A compact neural network trained on synthetic workloads estimates the risk of the next step. The controller checks native FPS, on-time unique presentation, measured APU draw and temperature.
* A normal trial lowers the limit by 1 W. Only substantial unused headroom with low estimated risk and strong delivery allows a step of up to 3 W. Five fresh readings after settling decide whether to keep it. A regression triggers restoration and a longer wait before another trial.
* Flux pauses on ambiguous measurements and respects thermal protection and external power changes. The Eclipse card shows its current state.

### Direct · optional game data

On the library page of a supported **offline game without anti-cheat**, enable **Direct · offline** and restart the game. The plugin handles compatible Steam launch options for that game. Unrecognised command lines stay untouched. Do not enable Direct for protected games. The 64-bit Vulkan layer can supply compatible depth and motion hints in SDR, including through supported Proton paths. Availability depends on how the game renders.

**Optical** uses image motion. **Checking** means packets arrived. **Matched** confirms a recent match to the image pair. A match does not guarantee both depth and motion vectors.

### What was tested

Battery at 90 Hz, [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) → 5.0.0, twelve virtual runs of 300 seconds each. In order, the figures show simulated APU draw, average native FPS and total time below 27 FPS.

**11.641 → 11.484 W · 28.911 → 28.695 FPS · 408 → 313 s**

The lower draw came with a slightly lower average base. At 60 Hz the simulated draw increased. [All workloads, limitations and the Deck procedure](https://github.com/wavessevaw/GFG-Extreme/tree/v5.0.0-Lite-r2/validation) are included. Software Vulkan and virtual power tests cannot establish actual battery savings or a sustained 90 FPS.

### Install or update

1. Download the **GFG-Extreme-v5_0_0-Lite-r2.zip** asset. Use one GFG edition at a time. Turn off Direct for enabled titles before switching editions or uninstalling.
2. Install the ZIP through Decky Loader's developer menu. Open GFG, install or replace the bundled Kedavra engine and reboot.
3. Choose Battery with automatic frame generation. Direct is optional. To roll back, reinstall [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite), replace the engine with its bundled version and reboot.
