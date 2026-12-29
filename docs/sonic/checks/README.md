# Eclipse 2.0.0 Sonic • release checks

[Plugin and installer](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse) · [Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/190f8168249628b8a16cbc5b85a1d477e1f93dec) · [Engine build](https://github.com/wavessevaw/GSF_Kedavra/blob/190f8168249628b8a16cbc5b85a1d477e1f93dec/kedavra/gamescope/SONIC.md)

## Reading the comparison

Two versions of Eclipse receive the same real inputs from a synthetic 1280 × 800 camera pan with a foreground silhouette, patterned surfaces, thin wires, a stop and a reversal. The replay uses the six SPIR-V modules from each package with its corresponding scheduler on software Vulkan. It completes GPU work between steps. It cannot test display deadlines, actual PACE, input latency, hardware speed, power or visual quality in a specific game.

Each number is the mean absolute luma error over the full frame in 8-bit levels from 0 to 255. Lower is better for that measure. The reference for each step is its independently rendered view at the presentation tick minus the scheduler's own reported offset. An offset change can affect the result. Skipping the first six output ticks discards startup only. Repeated images count. The tests use short sequences without controller input. The six cases are separate and do not estimate average gain across games.

| Pan and display | Scored ticks | Eclipse 1.0.2 | Eclipse 2.0.0 |
|---|---:|---:|---:|
| [45 FPS · 90 Hz](pan90-45.csv) | 41 | 2.664 | 2.764 |
| [39 FPS · 90 Hz](pan90-39.csv) | 42 | 4.159 | 3.515 |
| [Uneven · 90 Hz](pan90-uneven.csv) | 41 | 5.599 | 4.667 |
| [30 FPS · 60 Hz](pan60-30.csv) | 41 | 2.682 | 2.700 |
| [20 FPS · 60 Hz](pan60-20.csv) | 40 | 6.330 | 5.336 |
| [Uneven · 60 Hz](pan60-uneven.csv) | 41 | 6.126 | 11.063 |

On this scene the distinction is clearest in the two uneven runs. At 90 Hz Sonic requested ten projections versus six for 1.0.2. At 60 Hz Sonic never projected. It held four times across gaps of four ticks. That wait avoids predicting beyond the newest game frame and can make very uneven motion look less fluid. Stable half-rate results were slightly worse on this metric. Luma error alone cannot capture perceived smoothness.

CSV codes are N for a real endpoint, C for a previously deferred real endpoint, B/S for an interpolated view, P for a projection and R for a repeated image. Input is the latest game frame index. Offset is in refresh ticks. Fraction is the raw phase parameter from the trace, not a measured screen position.

## Reproduction

Use the source trees in the table below. Supply extracted Decky plugin directories and engine checkouts to [replay.sh](replay.sh). This needs Linux, a Vulkan driver with timestamps, development headers, C/C++, Cairo, OpenMP, Python 3, OpenCV, NumPy and about 1.2 GiB of working space. The script creates a fresh output directory and does not install anything. Different drivers and compilers can change results.

| Plugin | Engine commit |
|---|---|
| [1.0.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v1.0.2-Eclipse) | [2eb39fe](https://github.com/wavessevaw/GSF_Kedavra/tree/2eb39fe5b29e5dd2c49a7fecbe0425544eb0205e) |
| [2.0.0](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v2.0.0-Eclipse) | [190f816](https://github.com/wavessevaw/GSF_Kedavra/tree/190f8168249628b8a16cbc5b85a1d477e1f93dec) |

```sh
bash docs/sonic/checks/replay.sh /old/GFG-Eclipse /new/GFG-Eclipse /old/GSF_Kedavra /new/GSF_Kedavra /new/results
```

Gamescope SHA-256 inside Sonic is `133987c797466e92c97e9f25c8efd29838c541dafa0c35665a25714a6b76d181`. The [manifest](shaders.json) lists byte lengths and hashes of the six embedded modules. The 1.0.2 ZIP used for the upgrade test has SHA-256 `ee77969a4929cc1ecc087de173b276022248e314e3343d2c1479e89243627314`.

The isolated installer test exercised upgrade from 1.0.2, return to 1.0.2 and removal. Filesystem changes occurred under a temporary root. System service calls and mount checks were simulated. The frontend test used Chromium with example Decky data. The scheduler test covered 16,384 sequences of two- and three-tick gaps, plus stalls, mode changes, cuts and unavailable motion data. The expected limit was two insertions and zero projections at 60 Hz. A physical Steam Deck test is still needed for boot, responsiveness and presentation timing.
