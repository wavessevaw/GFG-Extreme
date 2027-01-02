# Extreme Pro • Governor validation

## 4.1.2 → 5.0.0 on the virtual Deck

| Mode | Hz | Model draw (W) | Model base FPS | Seconds below 27 | TDP writes |
|---|---:|---:|---:|---:|---:|
| Battery | 90 | 11.775 → 11.484 | 29.160 → 28.695 | 339 → 313 | 144 → 62 |
| Autopilot | 90 | 13.338 → 13.272 | 33.389 → 33.364 | 313 → 301 | 133 → 78 |
| Battery | 60 | 11.775 → 11.781 | 29.155 → 29.123 | 339 → 313 | 144 → 73 |
| Balanced | 90 | 13.575 → 13.347 | 33.667 → 33.498 | 311 → 299 | 53 → 37 |

[4.1.2 rows](4.1.2.csv) · [5.0.0 rows](5.0.0.csv) · [Controller](../py_modules/gfg_plugin/flux.py) · [Replay](../tools/flux_replay.py)

This is a deterministic controller exercise. Each mode and refresh rate contains twelve 300-second runs, including an underpowered game, capped and uncapped loads and a changing scene. Each row represents one independent run. The two middle measurements average the 12 reported means rounded per run to two decimals. The last two columns sum seconds and writes across those runs. A single underpowered case accounts for 299 seconds below 27 in the 90 Hz Battery run on Flux.

The replay drives the real service with a virtual APU and ideal timing for unique simulated flips. It cannot measure GPU time, frame quality, actual display timing or battery life. Lower modeled draw can coincide with a lower average base. Results include all tested modes, including the 60 Hz case in which draw increased. No minimum FPS is guaranteed.

## Reproduction

Run the following command at the root of each clean checkout with Python 3.11 or newer. Point REPLAY at the absolute path of tools/flux_replay.py in the 5.0.0 tree, including for the [control release](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Pro). Power Split and the GPU clock ceiling are off in the replay to isolate the TDP controller.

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

## Small partition · R2

Run python3 tools/validate_7mib.py NEW.zip OLD-PRO.zip OLD-LITE.zip ORIGINAL-PRO.zip ORIGINAL-LITE.zip in a suitable Linux build environment. The test uses 7 MiB of modeled block availability on /var and 128 MiB on a separate simulated /home volume. File copies, identical-library hard links, stage block counts, swaps, ABI checks and executable version probes use the real payload. Partition identity, available blocks, system services and setcap are simulated. The test host additionally provides libGLESv2.so.2.

| Peak sampled stage data on /var, MiB | Pro | Lite |
|---|---:|---:|
| Fresh installation | 6.059 | 5.242 |
| Upgrade from 4.1.2 or original 5.0.0 | 5.805 | 4.988 |

Counts exclude shared inodes and the separate 128 KiB allowance for activation. These figures describe the staging filesystem used for validation. Metadata, allocation size and mount options may differ on the Deck. An update from 5.0.0 with matching libraries needs no overflow. A fresh install or incompatible libraries can use /home/.kedavra-libraries on a separate executable filesystem with a trusted, non-user-writable parent. The installer leaves gamescope, gamescopectl and the ELF loader on /var. Recovery uses the previous /var tree including its private library references. A subsequent successful replacement retires the discarded generation. As before, disabling the service retains the installed runtime for the active session.
