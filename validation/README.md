# Extreme Lite • Governor validation

## 4.1.2 → 5.0.0 on the virtual Deck

| Mode | Hz | Model draw (W) | Model base FPS | Seconds below 27 | TDP writes |
|---|---:|---:|---:|---:|---:|
| Battery | 90 | 11.641 → 11.484 | 28.911 → 28.695 | 408 → 313 | 254 → 62 |
| Autopilot | 90 | 13.232 → 13.129 | 32.727 → 32.889 | 313 → 307 | 73 → 114 |
| Battery | 60 | 10.992 → 11.781 | 27.866 → 29.123 | 798 → 313 | 290 → 73 |
| Balanced | 90 | 13.562 → 13.348 | 33.647 → 33.500 | 315 → 299 | 53 → 37 |

[4.1.2 rows](4.1.2.csv) · [5.0.0 rows](5.0.0.csv) · [Controller](../py_modules/gfg_plugin/flux.py) · [Replay](../tools/flux_replay.py)

This is a deterministic controller exercise. Each mode and refresh rate contains twelve 300-second runs, including an underpowered game, capped and uncapped loads and a changing scene. Each row represents one independent run. The two middle measurements average the 12 reported means rounded per run to two decimals. The last two columns sum seconds and writes across those runs. A single underpowered case accounts for 299 seconds below 27 in the 90 Hz Battery run on Flux.

The replay drives the real service with a virtual APU and ideal timing for unique simulated flips. It cannot measure GPU time, frame quality, actual display timing or battery life. Lower modeled draw can coincide with a lower average base. Results include all tested modes, including the 60 Hz case in which draw increased. No minimum FPS is guaranteed.

## Reproduction

Run the following command at the root of each clean checkout with Python 3.11 or newer. Point REPLAY at the absolute path of tools/flux_replay.py in the 5.0.0 tree, including for the [control release](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite). The 4.1.2 Lite control requires its packaged kng-single.json. Copy py_modules/gfg_plugin/data/kng-single.json from the official 4.1.2 Lite ZIP to the same location in the control checkout. SHA-256 is 90fefab92eeba4ace03d326b9eaf53682b4adbaec4bcaf350d9d4a25186ec59d.

    PYTHONPATH=.:py_modules python3 "$REPLAY"

Flux has six scalar inputs and a ten-unit tanh layer with a sigmoid output. Its 81 coefficients estimate the risk of a one-watt step from native margin, delivery margin, native scatter, power headroom, reciprocal limit and target. Training uses 32,768 generated cases. An independent synthetic seed of 8,192 cases produced Brier scores 0.109165 for Flux and 0.212895 for a constant equal to the evaluation prevalence. This tests the model on the chosen distribution only. The training dependency is NumPy. The Deck executes the small model on the CPU using Python's standard library. The model never writes TDP.

    OPENBLAS_NUM_THREADS=1 python3 tools/train_flux.py
    python3 -m unittest discover -s tests
    npm ci && npm run build && npm run test:frontend

## Device check

1. Keep the SteamOS version, brightness, resolution, scene, power ceiling and game settings fixed. Disconnect the charger, warm up, reset learned profiles equally and disable Direct for the first comparison.
2. Run an A/B/B/A sequence of the old and new packages with their matching runtimes. After each switch, reinstall the engine and reboot. Repeat the same route at least three times per condition in Battery at 90 and 60 Hz. Include a difficult turn and a transition to a much lighter scene.
3. Record real FPS, seconds below 27, unique flips, late and repeated frames, frame-time percentiles, input response, TDP changes, APU power and battery discharge energy over equal periods. Use the same display and capture method. Compare medians and ranges. An applied TDP limit alone cannot establish energy savings.
4. Repeat with an external TDP change, opening the Steam menu, pausing and closing the game. Check for recovery, ownership of the slider and restoration. Only test Direct separately on an offline title without anti-cheat. Confirm Matched while moving before attributing any difference to Direct.
5. For a controller-only comparison, place an empty file named legacy-governor beside the plugin settings file and reload Decky to use the previous controller. Remove it and reload to return to Flux. For a complete rollback install the previous ZIP and its matching engine.

The virtual runs, software Vulkan tests and sandboxed installer do not verify SteamOS boot, physical power control, hardware pacing or graphics driver compatibility.

## Autopilot recovery at 90 Hz

[Original 5.0.0 sweep](original.csv) · [Transition before](before-return.csv) · [Transition after](after-return.csv) · [Test program](../tools/replay_climb.py)

Run PYTHONPATH=.:py_modules python3 /absolute/path/to/replay_climb.py from the original Lite checkout (1debbcc8dc42b713fe0617c92f9e72d586b19103) and R2. Five random seeds drive the virtual Deck through 180 s at load parameter 55, 180 s at 31, then 1,200 s at 55. Times start at the return to the lighter scene. The test records the first confirmed locked policy at each point, excluding provisional frames. A dash means no lock was observed. In R2 the final minute averaged 45 native FPS and 12.732 modeled W. The original controller remained near 28.85 FPS and 6.99 modeled W. A higher frame rate here costs power.

An Autopilot point below 29.5 FPS could previously satisfy Flux while the pilot refused to consider a step up. The new hold criteria match Flux, while promotion still needs the target base within 0.5 FPS, at least 88 unique frames per second at 90 Hz and a pace of at least 95%. A temporary grant stays under the user's ceiling. A thermal event or external slider change takes priority.

## Small partition · R2

Run python3 tools/validate_7mib.py NEW.zip OLD-PRO.zip OLD-LITE.zip ORIGINAL-PRO.zip ORIGINAL-LITE.zip in a suitable Linux build environment. The test uses 7 MiB of modeled block availability on /var and 128 MiB on a separate simulated /home volume. File copies, identical-library hard links, stage block counts, swaps, ABI checks and executable version probes use the real payload. Partition identity, available blocks, system services and setcap are simulated. The test host additionally provides libGLESv2.so.2.

| Peak sampled stage data on /var, MiB | Pro | Lite |
|---|---:|---:|
| Fresh installation | 6.059 | 5.242 |
| Upgrade from 4.1.2 or original 5.0.0 | 5.805 | 4.988 |

Counts exclude shared inodes and the separate 128 KiB allowance for activation. These figures describe the staging filesystem used for validation. Metadata, allocation size and mount options may differ on the Deck. An update from 5.0.0 with matching libraries needs no overflow. A fresh install or incompatible libraries can use /home/.kedavra-libraries on a separate executable filesystem with a trusted, non-user-writable parent. The installer leaves gamescope, gamescopectl and the ELF loader on /var. Recovery uses the previous /var tree including its private library references. A subsequent successful replacement retires the discarded generation. As before, disabling the service retains the installed runtime for the active session.
