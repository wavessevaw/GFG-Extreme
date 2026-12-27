# Eclipse 2.0.0-beta.1 • camera replay

[Watch the 14 s comparison](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/f1df965a4eacbd895963f8db59cc5a2fbb75eb90/turns.mp4) · [Per-slot CSV](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/f1df965a4eacbd895963f8db59cc5a2fbb75eb90/frames.csv) · [Brake and reversal](brake.csv) · [80 Hz and 30 → 90](more.csv)

The test scene has a rotating camera, railings, wires, fine fabric, a separately moving silhouette and a small fixed sight. Each source is an independent 1280 × 800 render. The replay receives only the frames that arrived at the specified slots. All results here use software Vulkan. The reference is available to the scoring script only. Real GPU deadlines, physical refresh, PACE, latency and power remain unmeasured.

The video shows simultaneous display slots at 6× slow motion, followed by a right-edge crop at 12×. The reference is shifted one tick so it lines up with a steady ×2 stream. The other views follow their own clocks. Purple marks indicate real input arrivals. The final encoding repeats frames for slow playback. Pixel measurements use the raw output before encoding.

### Measured movement

The tracker matches corners in the upper 265 rows in both directions. Each step is the median horizontal angle divided by the intended angle per tick, independent of engine vectors. A step of 1 is uniform rotation and 0 is a stall. RMS measures deviation from 1. Luma error is the average absolute difference in 8-bit levels from the ideal frame at each version's own reported offset. That error alone cannot reveal an offset change.

| Scenario | Step RMS 1.0.2 | Step RMS beta | Luma error 1.0.2 | Luma error beta |
|---|---:|---:|---:|---:|
| 45 → 90 | 0.00090 | 0.00096 | 2.41 | 2.39 |
| 30 → 60 | 0.00057 | 0.00058 | 2.62 | 2.58 |
| 40 → 80 | 0.00063 | 0.00062 | 3.24 | 2.76 |
| Uneven input, 90 Hz | 0.12363 | 0.01642 | 5.47 | 3.99 |
| Uneven input, 60 Hz | 0.12487 | 0.01471 | 5.98 | 4.28 |
| Uneven input, 80 Hz | 0.54397 | 0.01362 | 8.53 | 4.27 |
| Longer gaps, 90 Hz | 0.22175 | 0.04923 | 6.12 | 5.91 |
| 30 → 90 | 0.10513 | 0.00086 | 4.82 | 4.01 |
| 25 → 90 | 0.00225 | 0.00226 | 4.86 | 4.88 |
| 20 → 90 | 0.00152 | 0.00149 | 7.11 | 7.05 |

- As in 1.0.2, steps cover constant motion at slots 6–35, or 17–35 at 20/25. Luma error uses slots 5 to end, or 16 to end at 20/25, including stops, repeats and reversal. The CSV retains startup. At 20 FPS the beta holds the first image until a real pair is available and the first visible move covers about four steps. At 30 → 90 the improvement mainly removes one transition at slots 9–11. A steady 45 → 90 turn is already very even in 1.0.2.
- In the uneven 90 Hz replay the display offset in 1.0.2 changes during the turn. At slots 37 and 38 the reference stops, 1.0.2 advances by 0.499 and 0.499 steps, and the beta by 0.017 and 0.000. This is a single scripted stop. See the close-cropped video for remaining defects on the hood, stripes and railing. More projections can trade local accuracy for steadier motion.
- Pulse uses a separate trial. Right-stick X is 0.8 from slot 0 to 17, then zero while camera motion deliberately continues. Lead is active at slots 6–17. All nine pixels in the 3 × 3 reticle remain intact. The beta advances the view by a fraction of a tick while the stick is held. Removing lead produces a 0.861 step on release. Against a reference without lead the luma error increases to 4.04. This test confirms the visible correction and its cancellation. It does not measure input-to-photon latency.
- Two 107-frame Freedoom replays on the local software driver yielded nearly unchanged luma errors (2.963 and 1.909 for both versions, each with two exact repeats after startup). These clips had no forecast slots. The clearest gain here is specific to late deliveries during coherent turns.

### Build identity

[Decky ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/e1e19e6270f3152fc601008ed6784ad45ce2ee0e/GFG-Eclipse-2.0.0-beta.1.zip) · [SHA-256](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/e1e19e6270f3152fc601008ed6784ad45ce2ee0e/SHA256SUMS.txt) · [Packaging and image checks](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52089655687) · [Plugin source](https://github.com/wavessevaw/GFG-Extreme/tree/890297144af7a8c1f0e2536839f2db0ff4b3c080) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/897924d70341f90ed8b68bd6d5370bb3fc121a95/kedavra)

The six locally replayed SPIR-V files matched byte for byte inside the Gamescope executable in the downloaded ZIP. To extract those modules for a repeat trial, unpack the plugin and run the following command from the source checkout.

```bash
python3 tools/eclipse101/modules.py GFG-Eclipse/runtime/bin/gamescope docs/eclipse-2.0/shaders.json bench
```

### Reproduce

Use the engine and control revisions pinned in [the workflow](../../.github/workflows/predictive-decky.yml). Its visual job prepares the archived 1.0.2 modules and the six modules extracted from the candidate Gamescope binary, compiles each engine's replay clock, renders the scene and runs [check.py](../../tools/eclipse2/check.py). Only the software driver is used. Keep its temporary pan directory to run the supplementary checks below. Install Pillow, FFmpeg and DejaVu Sans for video.

```bash
python3 tools/eclipse2/supplement.py "$RUNNER_TEMP/pan"
python3 tools/eclipse2/compare.py "$RUNNER_TEMP/pan" turns.mp4
k=engine/kedavra
g++ -std=c++20 -O2 -fsanitize=undefined -fno-sanitize-recover=all \
    -I"$k/gamescope/src/kfg" -I"$k/sched" tools/eclipse2/clockstress.cpp -o /tmp/eclipse-clock
/tmp/eclipse-clock
```

The scheduler stress test checks bounds, guards and monotonic projection correction under simulated cuts, late analysis, throttling and input gaps for one million ticks at each panel rate.

### Physical test

Hold the game, save point, camera route, SteamOS build, refresh setting and power limit constant. Compare generation off, 1.0.2 and this beta. Reboot after every engine swap. Repeat a slow sweep, a fast turn, a full release and a reversal with a stationary sight and a detailed background. Compare the same gestures when the game misses frames. Record REAL, output and PACE separately. Film the screen and stick together for latency and inspect the background and foreground independently for extra motion. The plugin cannot infer actual screen motion solely from the FPS counter.
