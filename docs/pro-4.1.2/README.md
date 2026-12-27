# GFG Extreme Pro 4.1.2 · Camera motion and delivery

[Download the comparison video](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/Pro-4.1.2-turns.mp4) · [Release and installation](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Pro) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/4e5f303192d90fe43dba572111e46c1a76a7ad7f/kedavra)

The video shows **reference / Pro 4.1.1 / Pro 4.1.2** in that order. Each panel is a 1:1 crop. The source scene runs at 1280 × 800. The video plays back 15 output slots per second so you can follow the same edge from a real image through the intermediate positions. Look at the diagonal rails and the gaps between stripes, then the small dot as the character crosses the screen.

![Striped awning and railing during a 45 to 90 turn](detail.png)

## How Pro reconstructs a turn

Pro uses two real images. In SDR the existing statistics pass tests camera motion over 256 regions. A camera fit needs support across the image. Previous motion can propose a solution, but the current pair has to support it. When a neighbourhood agrees, selection can avoid a wider search. Independent motion and poor fits still use local matching. The warp looks up both endpoints of a camera path and checks image bounds. The extra fit uses two RGBA16F texels per pair slot and needs no additional full-size image.

The change in turn speed is estimated using the durations of the real pairs. The phase along a confirmed path is `p(t) = t − b·t·(1−t)/2`. With `|b| ≤ 1.8`, both endpoints stay fixed and the derivative is at least 0.1 throughout the interval. This keeps positions ordered **within that path**. It cannot guarantee that a camera fit is correct or that all slots reach the display. A single quiet pair can preserve a speed scale without carrying a direction through a stop. Pro interpolates and still requires the newer real frame.

Equal endpoint samples near the exact centre can pin a small static overlay. Where a warped footprint contains that overlay, the other endpoint may supply the background. Animated sights, offset UI and newly uncovered surfaces remain difficult.

![Character and central dot during a 30 to 90 turn](aim.png)

## Release binary comparison

The [replay](../../tools/pro412/replay.py) feeds subsampled images from a [rendered sequence](../../tools/pro412/market.cpp) to the Vulkan runner. Withheld images provide the reference. Only real frames enter the history. The tests use Mesa software Vulkan. The source gaps in the last three rows are deliberate stress inputs to reconstruction. These rows do not imply that the live scheduler can fill every display refresh at those rates.

| Input → reference | Generated images per version | Mean luma error 4.1.1 → 4.1.2 | P95 frame error 4.1.1 → 4.1.2 | Change error 4.1.1 → 4.1.2 |
|---|---:|---:|---:|---:|
| 45 → 90 | 35 | 5.97 → 4.51 | 6.77 → 5.74 | 5.97 → 4.51 |
| 30 → 90 | 46 | 7.30 → 5.05 | 8.42 → 6.47 | 8.69 → 5.96 |
| 30 → 60 | 23 | 7.13 → 4.89 | 8.10 → 6.05 | 7.13 → 4.89 |
| 20 → 90, gaps 5/4 | 53 | 10.54 → 7.68 | 21.97 → 21.93 | 13.82 → 10.04 |
| 25 → 90, gaps 4/3/4/3/4 | 49 | 9.81 → 6.60 | 23.66 → 18.20 | 12.10 → 8.07 |
| Irregular → 90, gaps 2/2/2/4/2/3/4/3/2 | 44 | 8.82 → 6.11 | 21.96 → 19.89 | 9.56 → 6.52 |

[Packaged shaders](packaged.csv) · [Independent local replay](turns.csv) · [Local per-frame data](frames.csv) · [Scoring code](../../tools/pro412/score.py)

The table and MP4 use the modules from the installation ZIP. The stills and per-frame data come from the separate local software replay. Small differences between runs are visible in the CSVs. Each digit of a pattern is the number of reference slots between two consecutive inputs. Mean and P95 summarize absolute luma error on generated images only, on a 0–255 scale. Change error measures absolute changes of the signed error between consecutive slots, including the return to each real image. Lower values are better. The solid 3 × 3 aim dot had 1,053 mismatched pixel samples in Pro 4.1.1 and zero in Pro 4.1.2 across 2,250 samples. This test covers a fixed dot only.

**Trade-offs.** The 20 FPS tail barely moves. At 45 → 90 the mean Laplacian variance ratio drops from 0.744 to 0.689. A smoother edge can lose fine detail. The separate engine test for the moving region in the climbing scene still misses its optional 2 dB margin over the stronger simple baseline. Stripes, abrupt turns and disocclusions can still flicker.

[60 Hz edge](lcd.png) · [Stop and restart](restart.png) · [20 FPS stress case](stress.png)

## Other content and cost

[Edition comparison](editions.csv) uses the [Eclipse 1.0.2 reference sequences and controls](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse/docs/eclipse-1.0.2). It includes **all** aligned output slots after warm-up, including real images, so the numbers differ from the generated-only table. On the two recorded Freedoom segments the Pro mean errors changed from 2.99440 to 2.99024 and 1.89575 to 1.89576. Neither shows a substantial gain. The replay has no physical display timing.

A local offline RADV/ACO compilation targeting Van Gogh showed higher register demand in statistics (40 → 72 VGPRs) and warp (48 → 64), with selection unchanged at 80 and no reported spills. This can constrain occupancy. Software execution varied by scene, with no consistent speedup across the recorded sequences. Actual GPU time, frame pacing, energy and input latency require a physical Deck.

## Delivery and release checks

Gamescope checks sequence continuity, elapsed time and the identity of the presented frame together. A long gap crossing a reporting window still counts. Battery and Autopilot hold ordinary downward probes when measured delivery is incomplete or deteriorating. Near the power limit they can try a 1 W step. A pair of fresh, consecutive dips after a trial can undo that reduction within player and thermal limits.

- [Native engine build](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52057331642) and [Decky tests](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52057789911)
- [Package check and replay](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52057789949) using the [build recipe](../../.github/workflows/pro412-decky.yml). This verifies 13 embedded modules, checks post-processing combinations and compares 24 HDR outputs against Pro 4.1.1. Installation, repeat update, rollback and removal use isolated filesystem and service fixtures.
- For a device comparison run the same save and camera path with identical refresh, game settings, TDP and filters. Check 30 → 60 on LCD and 45 → 90 and 30 → 90 on OLED. Record source FPS, new on-time presentations, repeats, long gaps, GPU time and power separately. Repeat with a stop, a reversal and a busy foreground before judging visual stability.
