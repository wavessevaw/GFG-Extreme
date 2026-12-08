<div align="center">

**English** · [Русский](README.ru.md)

<img src="docs/img/logo.png" alt="GFG Extreme" width="144">

# GFG EXTREME 4.1


**MOST POWERFUL DECKY PLUGIN EVER.**

Compositor-Native Frame Generation · Intelligent APU Control · Super Resolution · Kedavra Focus & Blade

[![Download 4.1.0 Pro](https://img.shields.io/badge/Download-4.1.0%20PRO-fb0d00?style=for-the-badge)](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.0-Pro/GFG-Extreme-v4_1_0-Pro.zip) [![Download 4.1.1 Lite](https://img.shields.io/badge/Download-4.1.1%20LITE-52a849?style=for-the-badge)](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.1-Lite/GFG-Extreme-v4_1_1-Lite.zip)

Release notes: [Pro](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.0-Pro) · [Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.1-Lite) · [Editions](#editions) · [Install](#installation) · [Kedavra](#02--gsf-kedavra) · [Super Resolution](#super-resolution) · [Blade](#kedavra-blade) · [Autopilot](#04--gfg-autopilot) · [Modes](#06--performance-modes) · [HUD](#08--observability)

[![Release](https://img.shields.io/badge/release-4.1.1-fb0d00?style=flat-square)](https://github.com/wavessevaw/GFG-Extreme/releases)
[![Downloads](https://img.shields.io/github/downloads/wavessevaw/GFG-Extreme/total?style=flat-square&color=20242e)](https://github.com/wavessevaw/GFG-Extreme/releases)
[![Steam Deck](https://img.shields.io/badge/Steam%20Deck-OLED%20%7C%20LCD-20242e?style=flat-square)](#installation)
[![Decky](https://img.shields.io/badge/Decky%20Loader-plugin-20242e?style=flat-square)](https://github.com/SteamDeckHomebrew/decky-loader)
[![Engine](https://img.shields.io/badge/engine-GSF%20Kedavra-fb0d00?style=flat-square)](https://github.com/wavessevaw/GSF_Kedavra)
[![No Lossless Scaling](https://img.shields.io/badge/Lossless%20Scaling-not%20needed-20242e?style=flat-square)](#02--gsf-kedavra)
[![License](https://img.shields.io/badge/license-GPL--3.0-20242e?style=flat-square)](LICENSE.md)
[![Telegram](https://img.shields.io/badge/Telegram-gfg__extreme-26a5e4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/gfg_extreme)

<details>
<summary><b>Project update</b> · Development pause</summary>

<div align="left">

We were the first to develop a dedicated frame-generation plugin for Steam Deck independent of Lossless Scaling. We recognize that our approach to frame generation may not always have met your expectations. As Steam Deck users ourselves, we build the product we want to use, striving to lead rather than follow.

Without active promotion, GFG Extreme found its audience, and many of our ideas have found their way into competing projects. We believe open source should encourage independent engineering, not replace it. We are taking a step back to see what new ideas this field can offer beyond our own work.

We value a community that shares our vision more than a mass audience. The real strength of Steam Deck is not just its hardware, but its open architecture and the people who build upon it. If you share that vision, stay with us.

**We are not closing the project. We are taking a break and will resume active development as soon as the ZIP of any single GFG Extreme release reaches 1,000 downloads.**

**Independent Thinking. Independent Engineering.**

</div>
</details>

GFG Extreme remains open source. **Development resumes at 1,000 downloads of a single release ZIP.**

<img src="docs/img/card-overview.png" alt="GFG Extreme interface: Dash, Graphics, Engine and Setup tabs (earlier version)" width="900">

<sub>Illustrative interface from an earlier version, with sample data. In Pro 4.1.0, Kedavra Core is on Dash; Lite retains the original Dash with a green accent. Not measured game performance.</sub>


<table>
<tr>
<td width="33%" align="center"><b>GSF KEDAVRA</b><br><sub>Own frame generation inside Gamescope. Automatic operating-point selection; up to ×3 in Lite, ×3.75 in Pro when unlocked. SDR and HDR.</sub></td>
<td width="33%" align="center"><b>AUTOPILOT</b><br><sub>Adaptive base FPS and TDP. Lite 4.1.1 separates Battery efficiency from Autopilot performance targets.</sub></td>
<td width="33%" align="center"><b>ONE ZIP</b><br><sub>Installed from Decky. Installs its own Gamescope, rolls back by itself.</sub></td>
</tr>
</table>

</div>

---

## FRAME GENERATION HAS MOVED INTO THE COMPOSITOR.

### A FUNDAMENTAL SHIFT IN STEAM DECK PERFORMANCE.

GFG Extreme combines its own frame generation engine, GSF Kedavra, with GFG Autopilot / Governor. The current editions are 4.1.0 Pro and 4.1.1 Lite. Pro includes dedicated Super Resolution, Kedavra Focus and Kedavra Blade; Lite 4.1.1 introduces redesigned TDP control and further frame-generation optimizations.

In Pro, game rendering, frame generation, spatial reconstruction, frame presentation and power optimisation form one system. Super Resolution reduces the requested rendering resolution and reconstructs the displayed image; frame generation increases presentation cadence. They solve different problems and can operate independently.

Kedavra runs GPU motion estimation and reconstructs in-between frames directly inside Gamescope. GFG analyses the game's performance, the compute cost of generation and the Steam Deck's available power budget.

No Lossless Scaling or third-party frame generation layers are needed: the whole frame pipeline runs inside GFG's own Gamescope.

**UP TO 90 FPS — IN STEAMOS GAMING MODE.** GFG Extreme generates frames at the Gamescope compositor level, across native games, popular emulators (shadPS4, RPCS3, PCSX2, Dolphin, Cemu, PPSSPP, DuckStation and others), and streamed content—including Xbox Remote Play (Greenlight), PlayStation Remote Play (Chiaki) and Moonlight running in Gaming Mode. On Steam Deck OLED, a stable 30 FPS source can reach 90 FPS display output with Kedavra ×3.

The full Pro 4.1.0 feature set brings together five complementary technologies:

**FRAME RECONSTRUCTION**
Its own Vulkan Compute pipeline for motion estimation and in-between frame synthesis.

**SUPER RESOLUTION**
Dedicated 1024×640 → 1280×800 spatial reconstruction powered by SEP6: learned separable six-tap filtering, phase-dependent coefficients and adaptive protection of high-contrast edges. One GPU compute dispatch and automatic Steam resolution management.

**KEDAVRA FOCUS & BLADE**
Independent clarity and texture-detail processing. Blade refines fine structures after reconstruction using phase-aware coefficients.

**PRESENTATION CONTROL**
Compositor-level frame scheduling that follows the display refresh and GPU readiness.

**INTELLIGENT POWER MANAGEMENT**
A closed TDP control loop with feedback that verifies every decision it makes.

**ONE ENGINE. ONE CONTROL PLANE. ONE PERFORMANCE TARGET.**

---

### Editions

Starting with 4.1.0, two standalone editions are available, each with its own native GSF Kedavra runtime.

| Capability | Pro 4.1.0 | Lite 4.1.1 |
|---|---|---|
| SDR/HDR frame generation, PACE and Governor | Yes | Yes |
| Quality, Balance, Battery and Autopilot modes | Yes | Yes |
| Automatic TDP management and per-game profiles | Yes | Yes |
| Maximum multiplier | ×3.75 when unlocked | ×3 |
| Super Resolution, Focus, Blade and image filters | Yes | — |
| Benchmark, Boost, Power Split and GPU clock management | Yes | — |
| Interface and HUD | Full interface, extended HUD | Original green Dash, FPS/TDP HUD |

Lite focuses on frame generation and automatic TDP management without additional image processing. Unused components are removed from both the engine and the plugin rather than hidden in the interface. Vulkan texture bindings, telemetry, system polling and HUD rendering have been optimized. Lite 4.1.1 further optimizes motion estimation, motion-vector selection, redundant shader calculations and GPU memory accesses while preserving frame reconstruction algorithms. Its Governor validates TDP reductions using measured output and native FPS, with per-game, per-mode stable TDP memory. Actual performance gains depend on the workload and device.

The sections below describe the full Pro 4.1.0 architecture unless specifically marked as Lite 4.1.1. Lite includes the shared generation, PACE, Governor and four-mode functionality listed above, with its own updated Battery and Autopilot policies.

---

## Installation

1. Download the ZIP for your edition: [4.1.0 Pro](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.0-Pro/GFG-Extreme-v4_1_0-Pro.zip) or [4.1.1 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.1-Lite/GFG-Extreme-v4_1_1-Lite.zip).
2. In Decky Loader: **Settings → Developer → Install Plugin from ZIP**, pick the file.
3. Open GFG Extreme. On first installation choose **Install engine**, then **Reboot now**. When updating Pro, use **Setup → Engine Install → Reinstall**; in Lite, engine installation and replacement are available directly on Dash. Reboot to activate the matching Kedavra Gamescope.
4. Start a game and choose a mode on **Dash**. Nothing else to set up: no launch options, no Desktop Mode scripts.

**Switching editions:** turn off and unload or remove the previous plugin. Install the selected edition, replace the engine and reboot. Pro and Lite must not control Gamescope simultaneously.

In Pro, for Super Resolution, enable the wide **Dash → Kedavra Core → Super Resolution** control before launch or during gameplay. Focus and Blade are independent controls below it. The fixed path requires 1280×800 output. After updating or changing SR or game graphics settings, [re-run the in-game benchmark](#in-game-benchmark).

SHA256: see `SHA256SUMS.txt` on the release page.

Coming from 2.x: settings move over with a backup.

> Not every game and SteamOS build has been checked on a Deck yet; reports are welcome in [Issues](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) or the [Telegram channel](https://t.me/gfg_extreme). If Gaming Mode does not come back with the Kedavra Gamescope, the stock compositor is restored on the next boot.

---

## 01 / GENERATION PHILOSOPHY

### MORE GENERATED FRAMES ISN'T ALWAYS BETTER.

### WHY WE DELIBERATELY STOP AT ×4.

The highest multiplier is not a measure of a good frame generator.

As the multiplier grows, more of what you see is synthetic, motion reconstruction gets harder, and responsiveness depends more and more on the game's real frame rate.

You can reach a high Output FPS with too low a Real FPS. The numbers then grow faster than the actual quality of play.

GSF Kedavra has an architectural limit of ×4. Both editions offer automatic selection by performance mode on Dash. Tap the active mode again to turn FG off; select a mode to turn it back on.

The normal limit is ×3 (30 real FPS at 90 Hz). In Pro, **Setup → Allow above ×3** allows the deeper ×3.75 target (24 real FPS at 90 Hz) in Battery and eligible Autopilot conditions. Balanced and Quality retain their stricter limits. Fixed/custom engine capabilities are not additional Dash controls in this release.

Multipliers don't have to be whole numbers. Kedavra caps the game at a base frame rate and generation fills every display refresh, so at 90 Hz 40 FPS gives ×2.25, 35 FPS gives ×2.6 and 24 FPS gives ×3.75.

**Engineering priorities**

* **Original FPS first.** Keep enough real game frames.
* **Bounded latency.** Control the extra delay of the interpolation pipeline.
* **Consistent pacing.** Minimise repeats and missed intervals.
* **GPU budget awareness.** Account for generation and spatial reconstruction. SR load is measured without disabling the selected reconstruction when a budget is exceeded.
* **Performance per watt.** Use less power without losing useful performance.

**WE DON'T MAXIMIZE THE MULTIPLIER.**
**WE MAXIMIZE THE USEFUL RESULT.**

---

## 02 / GSF KEDAVRA

### COMPOSITOR-NATIVE FRAME GENERATION.

GSF Kedavra is GFG Extreme's own graphics engine, built directly into Gamescope.

It captures source frames, estimates motion at multiple resolutions, reconstructs in-between frames and schedules presentation. It also executes filters and the optional fixed-resolution SR cascade before final composition.

Since 3.2 (GSF Kedavra 1.4, "Silk") the presentation moves in eighths of a refresh: after a late game frame the picture briefly runs a little faster instead of skipping a frame, and when the next frame is late it slows down smoothly instead of stopping. Same latency, same GPU work.

Each edition bundles its matching GSF Kedavra engine: [Pro 4.1.0](https://github.com/wavessevaw/GSF_Kedavra/tree/096007f831df8c074d5260cf3c90fbba218bd2e5) and [Lite 4.1.1](https://github.com/wavessevaw/GSF_Kedavra/tree/c15a15e422a6738f43a36275c7e5952e71fb0120). At 60 Hz (including 59.94 Hz rounded to 60), automatic FG targets 30 real FPS / ×2 across modes, including Battery and docked sessions. Off is respected; Boost yields to this policy. Active TDP search trials are safely interrupted for Boost.

**Processing pipeline**

```
         STEAM LAUNCH / RESOLUTION POLICY
              (optional 1024×640)
                        │
                        ▼
             GAME RENDERING + BASE FPS CAP
                        │
                        ▼
┌──────────────────── GAMESCOPE ────────────────────┐
│                                                   │
│   FG enabled                  FG off              │
│        │                         │                │
│   Source frame history           │                │
│   (optional prefilters)          │                │
│        │                         │                │
│   Motion analysis                │                │
│   + scene/camera checks          │                │
│        │                         │                │
│   VBlank scheduler               │                │
│   real / generated / repeat      │                │
│        │                         │                │
│        └───────────┬─────────────┘                │
│                    ▼                              │
│   Applicable image filters / pre-SR policy        │
│                    │                              │
│   Optional Super Resolution (1024×640 → 1280×800)  │
│   SEP6 SR / unsupported-source bypass             │
│                    │                              │
│   Focus after dedicated SR (when enabled)         │
│                    │                              │
│   Optional Kedavra Blade (texture refinement)     │
│                    │                              │
│   Final composition + separate HUD / overlays     │
└────────────────────┬──────────────────────────────┘
                     ▼
               DRM / KMS → DISPLAY
```

Motion analysis is queued per real frame after the composite and can span refresh intervals. The scheduler selects a real frame, a generated frame or a repeat if data is not ready. Interpolation uses frame history, while SR operates on the selected single display image. With dedicated SR active, Focus runs after reconstruction; Blade is the optional final detail pass before composition. With FG off, SR does not need the generation history.

**Cleaner camera reversals.** The generator tracks changes in camera speed across real frames and uses their actual timestamps. In the 1280×800 Courtyard reversal test at ×3, blocks with large errors fell from 4.46% in Courtyard 3 to 3.44% in Courtyard 4. [Scene and measurements](https://github.com/wavessevaw/GFG-Extreme/tree/95398f2f795bbf08b8e8f1533af2e54d2c415e03/docs/courtyard4)

The comparison uses software Vulkan, not Steam Deck hardware.

**Engine capabilities**

| Component | Implementation |
|---|---|
| Graphics API | Vulkan |
| Processing | GPU Compute Shaders |
| Motion Estimation | Multi-resolution, bidirectional, with temporal seeding |
| Frame Reconstruction | Motion-compensated interpolation |
| Super Resolution | SEP6, 1024×640 → 1280×800, SDR; one compute dispatch; independent of FG |
| Generation control | Dash: automatic point by mode / Off; engine supports fixed and fractional multipliers |
| Automatic Mode | Base FPS chosen from the game's measured frame rate |
| Source FPS Control | Kedavra base FPS cap inside Gamescope (Steam's limiter is not used) |
| Frame Scheduling | VBlank-aware |
| Color | FG: SDR and HDR10 PQ / scRGB; dedicated SR, Focus and Blade: SDR only |
| Detail processing | Independent Kedavra Focus and phase-aware Kedavra Blade |
| Diagnostics | KMS flip tracing (Pace capture) |
| Target Hardware | Steam Deck OLED (90 Hz); Steam Deck LCD and docked 60 Hz |

**Target operating points**

| Display | Original FPS | Multiplier | Output |
|---|---|---|---|
| 90 Hz | 45 | ×2 | 90 FPS |
| 90 Hz | 40 | ×2.25 | 90 FPS |
| 90 Hz | 35 | ×2.6 | 90 FPS |
| 90 Hz | 30 | ×3 | 90 FPS |
| 90 Hz | 24 | ×3.75 (Pro opt-in) | 90 FPS |
| 60 Hz | 30 | ×2 | 60 FPS |

With a whole multiplier (×2, ×3) every pair of real frames gets the same number of in-between frames: one at ×2, two at ×3 (at 1/3 and 2/3 of the interval). With a fractional multiplier real frames arrive every 2 and 3 (or 3 and 4) refreshes, and generation fills every refresh in between.

Kedavra can also pick the game's base frame rate automatically (Auto). The operating point it picks depends on how many original frames the game delivers and how steady they are.

These are target modes. The real Output FPS depends on the game's performance, the GPU time available and whether every composite meets its deadline.

---

### BOOST 2.0 (EXPERIMENTAL)

The second generation of Boost, rebuilt for Kedavra. Generated frames smear exactly where the camera turns, so for a turn of about a second with the right stick GFG lowers the multiplier to ×1.75 (a sharp turn: ×1.5, set in Setup) and gives it back as soon as the stick rests, at most 1.5 s per turn. A thread reads the Deck's controller (or a pad in the dock) and talks to the engine directly, without waiting for the 1 s control loop. Watts are never raised: the boost only uses what the GPU can render at the present TDP, so it shows most in Quality and with a fixed ×3. Off by default: **Setup → Experimental → Boost 2.0**. Sharp-turn multiplier: ×1.25, ×1.5 or ×1.75. Boost yields to the automatic 60 Hz policy.

---

### SYSTEM PROFILE

Installed with the engine, in the same step and the same boot unit, and removed with it. Runtime kernel settings only: nothing in the read-only system image, no kernel command line, no driver or package changes, no security mitigations touched. Every value is saved before it is written and written back on **Remove**.

- **Memory**: transparent huge pages for game memory, reclaim started earlier with a larger free reserve, proactive compaction off, swap tuned for zram, MGLRU thrash protection, KSM off, writeback in smaller and earlier bursts.
- **CPU**: no autogroup and no lockup watchdogs, fewer vmstat wakeups.
- **Storage**: kyber on NVMe and BFQ on microSD with low read-latency targets, 1 MiB read-ahead for asset streaming.

The report from **Setup → Save report to Desktop** lists how many settings were applied in this boot.

---

## 03 / PRESENTATION-LEVEL CONTROL

### FRAME GENERATION IS ONLY HALF THE PROBLEM.

An in-between frame that sits in GPU memory is not enough. It has to reach the display at exactly the right moment.

At 90 Hz the display refreshes every 11.111 ms.

Kedavra uses a scheduler tied to Gamescope's refresh cycle to coordinate real and generated frames.

**VBlank-aware scheduling**

The scheduler accounts for:

* when original frames arrive;
* when GPU work is ready;
* the time position of each generated frame;
* the current display refresh rate;
* missed slots;
* repeated presentations;
* changes of the source frame rate;
* scene cuts (frames are never blended across a cut);
* recovery after long gaps in the frame stream.

The engine protects stationary HUD strokes on every SDR pair. At 90 Hz the scheduler checks the source cadence before advancing a ready real frame after a hitch. Automatic 30→60 ×2 remains supported at 60 Hz.

**GPU execution & synchronization**

In-between frames are made in a Vulkan Compute pipeline built into the composite.

Running there lets generation line up with Gamescope's own graphics work and keeps the cost of the extra passes under control. If motion analysis keeps falling behind, generation pauses and then retries instead of breaking the rhythm.

**KMS-level diagnostics**

Tracing of presentation events gives the data to analyse frame pacing, misses and how the scheduler behaves under load.

The goal is steady presentation of useful frames with the smallest extra delay needed.

Interpolation needs the next real frame, so the picture is shown about one source frame later, plus analysis time. End-to-end latency also depends on the game's real frame rate and the display, so it is measured separately on hardware.

**GENERATE. SCHEDULE. PRESENT.**
**EVERY FRAME HAS A DEADLINE.**

---

## 04 / GFG AUTOPILOT

### CLOSED-LOOP PERFORMANCE OPTIMIZATION.

GSF Kedavra runs the frame pipeline.

GFG Autopilot runs the performance of the system that carries it.

CPU, GPU, the game, compute shaders and the compositor all share the Steam Deck's power budget.

The best operating point depends on actual load, generation and reconstruction costs, and available power. SR changes the rendering workload but does not independently select a TDP or generation multiplier.

GFG Autopilot unites Kedavra's Auto with GFG Extreme's Autopilot. It picks the operating point (base frame rate and multiplier) and coordinates with GFG Governor, which controls TDP.

**Control loop**

```
    GAME + GSF KEDAVRA + OPTIONAL SUPER RESOLUTION
                         │
                         ▼
    REAL FPS / PACE / GPU TIMINGS / HARDWARE SENSORS
                         │
                         ▼
        GFG AUTOPILOT / SELECTED PERFORMANCE MODE
         ↑ saved game point / accepted benchmark
                         │
             Base FPS + generation policy
                         │
                         ▼
       GFG GOVERNOR ──────── Optional resource controls
       TDP + thermal guard   CPU/GPU clocks, background work
                         │
                         ▼
                   STEAM DECK APU
                         │
                         └──── Measured feedback
```

**Operating principles (Pro)**

**MEASURE** — At full TDP: which frame rate does the game hold steadily?
**LOCK** — Lock a stable operating point (base frame rate + multiplier).
**GUARD** — Protect the point: Governor lowers TDP while the point holds and gives power back at the first sign of a drop.
**ADAPT** — If the point fails even at full power, step down; later, carefully try the step above.
**STABILIZE** — Keep the efficient point and avoid needless changes.

Governor aims for the smallest power budget that keeps both the game and the generator steady.

**Adaptive power search.** In Battery and Autopilot, Governor periodically checks whether an already verified operating point can hold at 1 W less. Each trial requires sufficient frame-rate and pacing telemetry. Severe or sustained degradation triggers a fast return to the previous verified power level; unsuccessful trials use bounded retry backoff. A failed or partial TDP write must be recovered before another trial. Thermal protection and external power ownership take priority. Pilot does not treat an unsettled trial as a stable point. Quality and Balanced retain their existing power-search policies.

**Lite 4.1.1 — Kedavra Governor.** At 90 Hz in handheld mode, Battery targets 30 native FPS and 88–90 output FPS with ×3 generation. Autopilot selects a sustainable 30–45 FPS base, prioritizing native performance and moderate TDP reduction (up to 3 W below the user's ceiling). Both continue reversible 1 W power trials with independent timing, confirm reductions using native and output FPS, and restore power after unsuccessful trials. Stable TDP medians are stored per game, mode and base cap; a subsequent session can reuse the median as a starting point without stopping further optimization.

**Splitting the power between CPU and GPU**

GFG measures the load of the busiest CPU core, GPU utilisation and the GPU clock every second, and uses them on a locked point:

Governor controls TDP. Power Split and GPU clock ceiling have separate switches in Engine; both are enabled by default for new settings, but act only when eligibility and measurement guards allow.

- **Power Split** (GPU-bound game): CPU and GPU share one power limit, so GFG lowers the CPU's maximum clock step by step (100 / 85 / 70 / 60 / 50 %, never under 1.6 GHz) and gives those watts to the GPU. Every step is proven with A/B/A windows; the cap is lifted at once when real frames dip or the busiest core nears its limit.
- **GPU clock ceiling** (CPU-bound game): when the CPU is the limit and the GPU is lightly loaded, GFG lowers the GPU clock in 100 MHz steps through SteamOS's own GPU clock control (the Quick Access Menu slider) and keeps a step only if the frame rate holds and APU draw drops.

Both act only on a locked point with Governor settled, one at a time, and every change restarts the measurement windows. The player's own CPU limits and manual GPU clock are always restored and never overridden.

Lower power that costs real FPS, pacing or generation stability does not count as a successful optimisation.

**EFFICIENCY WITHOUT SACRIFICING FRAME STABILITY.**

### Resource Optimizer

Available in **Engine → Resource Optimizer**. GFG samples system CPU pressure and eligible services and reports CPU/disk activity. It can temporarily lower CPU weight for verified Baloo/Syncthing jobs, limit sustained Baloo indexing and defer supported scheduled Borg/restic backups. Changes are conditional and reversible; unsupported services are left alone. No indiscriminate process termination.

[Resource Manager — technical notes](https://github.com/wavessevaw/GFG-Extreme/blob/v4.1.0-Pro/RESOURCE_OPTIMIZER.md)

---

## 05 / UNIFIED CONTROL ARCHITECTURE

### TWO INTELLIGENT SYSTEMS. ONE CONTROL PLANE.

GFG Extreme and Kedavra each run their own specialised control logic.

Their responsibilities are split at the system level.

| GSF Kedavra | GFG Extreme |
|---|---|
| Source FPS limiting | Operating point selection (Autopilot) |
| Generation multiplier | TDP optimization (Governor) |
| Motion estimation | Performance analysis |
| Frame reconstruction | APU power, temperature, CPU & GPU load telemetry |
| Presentation scheduling | Power Split (CPU clock) & GPU clock ceiling |
| | Thermal protection |
| GPU generation diagnostics | Operating-point history per game |
| Image filters, Focus, Blade & HUD layer | Per-game Kedavra Core, filter and HUD settings |
| Native frame timing / HUD input | In-game benchmark and accepted profile seed |
| | Resource Optimizer |
| Spatial Super Resolution | Automatic game resolution management and restoration |

Kedavra owns the FPS limiter, FG, image processing and SR execution. GFG requests resolution through Steam; Kedavra checks actual geometry and format to select the eligible reconstruction path.

GFG hands the engine one agreed policy (multiplier, base frame rate, filters) and counts it as applied only once the engine confirms it. GFG controls the system's power policy (TDP, the CPU clock cap and the GPU clock ceiling).

When the base frame rate or the multiplier changes, Governor gets a new operating point. Power tests never mix measurements from incompatible states.

If another tool (for example the standalone GSF Kedavra plugin) changes the same settings, GFG does not fight it: it backs off and offers to take over.

**ONE OWNER PER CONTROL. ONE CONSISTENT SYSTEM STATE.**

---

## 06 / PERFORMANCE MODES

### EXPLICIT PRIORITIES. ADAPTIVE EXECUTION.

<p align="center"><img src="docs/img/card-modes.png" alt="Battery, Balanced, Quality and Autopilot" width="900"></p>

GFG Extreme offers four performance strategies.

| Mode | Optimization objective |
|---|---|
| Autopilot | Pro: adaptive base FPS and power; deeper targets only when unlocked and eligible. Lite: adaptive 30–45 FPS base at 90 Hz, moderate TDP reduction |
| Battery | Pro: normally ×3 at 90 Hz; ×3.75 if unlocked; an accepted benchmark can seed another point. Lite: 30 FPS ×3 at 90 Hz, minimum sustainable TDP and 88–90 output FPS target |
| Balanced | Highest sustainable base FPS within the automatic ladder; multiplier capped at ×3 |
| Quality | Real frames and motion quality first; automatic multiplier capped at ×2.5 |

The strategy sets the optimisation goals.

Kedavra carries out the agreed frame generation policy, and Governor weighs the available power budget.

The same Output FPS can come from different pairs of real frame rate and multiplier; the choice weighs their real cost and quality.

GFG remembers per-game points and measured session history. In Pro, a suitable saved point or accepted benchmark can seed the next session. Lite 4.1.1 uses the median stable TDP of the previous session for the corresponding game, mode and base cap, subject to current performance and safety checks. At 60 Hz automatic FG targets 30 real FPS / ×2 across all four modes.

* **Light games**: the model may prefer ×2 in Balanced, Quality and Autopilot; Lite Battery retains its 30 FPS target at 90 Hz. Actual load may invalidate the classification.
* **Heavy games**: may start at the available power ceiling when no suitable saved point is available; Lite 4.1.1 can reuse a verified session median, while Pro also supports accepted benchmark points.
* **Dock (TV)**: an external gamepad needs low latency, so no mode goes above ×3 there. A higher TDP is fine on the TV; the temperature is still watched.
* **Steam Deck LCD**: 60 Hz, or the panel's own rate when it is unlocked (for example 75 Hz).

### WE CARE ABOUT YOUR STEAM DECK'S HEALTH.

SteamOS lets the APU run at 85-89 °C for hours. We don't agree with that, and we want your Deck to last.
GFG Extreme deliberately holds games back from 80 °C, in every mode:

| APU temperature | What GFG Extreme does |
|---|---|
| 80 °C | No mode climbs to a more demanding point: no extra watts for extra frames |
| 85 °C | The TDP ceiling comes down a watt at a time until the Deck cools to 80 °C |
| 97 °C | The TDP drops to the minimum at once |

In handheld mode, GFG caps automatic power control at 15 W; docked operation can retain a higher user-defined limit, with thermal protection active.

---

## 07 / IMAGE PROCESSING

### A UNIFIED VISUAL PIPELINE.

GFG Extreme keeps its graphics filters, now moved inside Gamescope. No vkBasalt needed.

Filter placement depends on configuration. Ordinary filters can run once on each source frame as it enters generation history. With Kedavra Focus selected, the raw source is retained and the post-filter chain runs on the chosen real or generated image. With dedicated SR active, Focus processes the reconstructed 800p image. Blade runs as the final optional texture-detail pass. With FG off, eligible processing works directly on the game image. The separate HUD and Steam overlays are not filtered by this game-layer path.

**Kedavra Core** on Dash brings Super Resolution, Focus and Blade together in three independent controls. Core choices can be saved per game or inherited from the default profile. Enabling Super Resolution enables Focus by default; Focus can still be disabled separately. Blade is off by default.

**Color & Tone**
HDR Look · Vibrance · Colourfulness · Curves · Technicolor · Technicolor 2 · DPX · Levels Plus

**Sharpness & Anti-Aliasing**
CAS · DLS · Clarity · FXAA · SMAA

**Creative Processing**
Film Grain · Vignette · Chromatic Aberration · Deband · Noir · Sepia · Monochrome · Bleach Bypass · Cartoon · Nostalgia

Presets: Sharp · Vivid · HDR Look · Cinema · Noir · Retro · Smooth.

Vibrance, Levels Plus and other selected colour effects stay active in Quality, Balanced, Battery and Autopilot. Outside Quality, sustained GPU pressure with FG enabled can temporarily reduce optional AA and ordinary sharpening without changing saved settings.

The order of passes is fixed: colour and tone → sharpening → antialiasing → finish (vignette, grain, chromatic aberration).

Filters work on encoded pixel values (sRGB), as in ReShade and vkBasalt. There is no double sRGB decode.

**HDR.** Frame generation supports HDR games (HDR10 PQ and scRGB). Colour filters are SDR art effects and are not applied to HDR frames. On HDR10, sharpening, antialiasing and finish effects still apply; scRGB frames are shown unfiltered. HDR Look is an SDR filter with an "HDR" style, not an HDR output mode.

### Kedavra Focus

An optional, fixed-strength smart sharpening pass, enabled with the Focus control in Kedavra Core. It works with the Vivid look and other colour effects in every performance mode, including Battery and Autopilot. While Focus is enabled it takes the sharpening slot instead of CAS/DLS; the previous CAS/DLS settings are preserved for when Focus is switched off. Focus processes SDR frames only and is bypassed for HDR.

Kedavra Focus deepens softened stitches, fur and fine dark lettering in SDR. Use **Dash → Kedavra Core → Focus**, with frame generation on or off.

![Soft input, previous Focus and new Focus on eyes, fur, stitching and text](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.6.0/docs/focus-dark-detail/examples.png)

[Alternate the two versions in place](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/same-position.webp) · [Watch the motion comparison](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/courtyard.mp4) · [Images and motion comparisons](https://github.com/wavessevaw/GFG-Extreme/tree/53c40ff8bb422b1671d8dcce1ec0a116beeeb381/docs/focus-dark-detail)

**Results and examples**

| Test | Baseline | Result |
| --- | --- | --- |
| Soft dark stroke at four angles and 16 subpixel positions | Courtyard 4 Focus | 14–17% more stroke-to-background contrast. Width at half depth decreased by 0.14–0.18 px |
| Frame-to-frame error change, ×3 Courtyard crop | Previous Focus: 18.44 on a 0–255 scale | New Focus: 18.66 |

These Focus comparisons use software Vulkan. Steam Deck GPU time and latency were not measured in these tests.

### Kedavra Blade

**Phase-aware texture reconstruction and refinement.**

Blade is an independent SDR detail pass designed to refine surface textures rather than simply increase global sharpness. It evaluates a local neighbourhood using learned phase-aware coefficients for the 5:4 SR grid, with separate coefficient sets depending on whether Focus was applied. Without dedicated SR it uses local texture structure. Corrections are bounded, attenuated at strong edges and excluded on translucent neighbourhoods. No extra frame history is required.

Enable **Dash → Kedavra Core → Blade**. Blade can operate with or without FG, SR and Focus on supported 1024×640 or 1280×800 SDR sources. It is an additional GPU pass, not a replacement for Focus or an automatic performance boost.

### Super Resolution

**SEP6 — specialised spatial reconstruction inside Gamescope.**

Super Resolution reconstructs an eligible 1024×640 SDR frame at 1280×800. The algorithm is specialised for fixed 5:4 scaling on both axes. At the source resolution the game renders 36% fewer pixels than at 1280×800. Actual performance and power savings depend on game load and reconstruction cost.

```
              GAME FRAME · 1024×640
                        │
              Real / generated frame
                        │
             ┌──────────▼──────────┐
             │  SUPER RESOLUTION   │
             │        SEP6         │
             │  01  Shared tile    │
             │      + luminance    │
             │          ↓          │
             │  02  Horizontal +   │
             │      vertical 6-tap │
             │          ↓          │
             │  03  Edge envelope  │
             │      + RGB recovery │
             └──────────┬──────────┘
                        │
              OUTPUT · 1280×800
                        │
              Optional Focus / Blade
                        │
                Composite + HUD
```

SEP6 uses a learned separable six-tap kernel with five phases per axis (30 weights shared by horizontal and vertical filtering). Each workgroup loads source RGBA and luminance with a clamped halo into shared memory. Horizontal filtering produces intermediate luminance; vertical filtering completes reconstruction. Both stages run within one compute shader without writing an intermediate full-screen image.

An adaptive edge envelope examines a 6×6 neighbourhood. High-contrast patches with samples clustered at two levels receive a bounded luminance correction to reduce edge overshoot. Textures with intermediate tones retain the learned reconstruction. Colour and alpha use a bilinear base; opaque RGB pixels are corrected using reconstructed luminance, while translucent pixels retain their bilinear base.

| Component | Implementation |
|---|---|
| Input / output | 1024×640 → 1280×800 |
| Scale | 1.25× per axis |
| Architecture | SEP6 single-frame spatial reconstruction |
| Kernel | Six taps per phase, five phases per axis; separable luminance filtering |
| GPU | One dispatch, 128 invocations per workgroup; 8×16 source → 10×20 output |
| Intermediate storage | Workgroup shared memory; no intermediate full-screen images |
| Edge protection | Adaptive luminance envelope for high-contrast two-level patches |
| Colour / alpha | Bilinear base, luminance correction on opaque pixels |
| Frame history | No additional SR frame history |
| Activation | Dash → Kedavra Core → Super Resolution |

**How to use it:** update the engine from Setup, reboot the Steam Deck and enable Super Resolution. For eligible launches, GFG requests 1024×640 and enables the Steam internal-display override. Explicit activation in a running game also attempts to prepare its resolution. No background sweep changes other games' properties. Disabling SR releases reconstruction and restores the previous resolution, respecting manual Steam Properties changes. Default-profile OFF also clears saved per-game SR-on overrides; per-game OFF leaves other games independent.

SR can be enabled and disabled live; changing the actual source surface size depends on the game and SteamOS. A game restart may still be necessary if the title does not resize its surface dynamically. Focus is enabled automatically on SR activation and can be disabled independently. Blade remains independent. With active SR, Focus runs after reconstruction and Blade refines output texture detail. FG is optional.

**Kedavra Core status**

| Status | Meaning |
|---|---|
| OFF | Feature disabled |
| ON · WAIT | Waiting for processing confirmation |
| ON · LIVE | SEP6 processing confirmed by the engine |
| ON · SOURCE | Waiting for a compatible game surface |
| ON · FALLBACK | Layer unsupported by dedicated SR |
| ON · HDR | Dedicated SDR processing bypassed |
| ON · SETUP / ERROR | Matching runtime required or processing error reported |

SEP6 is the sole selectable dedicated SR model. Exceeding the GPU budget is reported as telemetry and does not substitute a different reconstruction. Engine reports SR, the Focus chain and Blade GPU timing separately when timestamps are supported. These counters do not include the full game and final display cost.

**Limitations.** Requires a compatible 1024×640 SDR source and 1280×800 output. Unsupported surfaces bypass dedicated reconstruction. Reconstruction cannot uniquely recover missing information; aliasing and visual artifacts are possible. Hardware cost and power savings vary by game. [Report an issue](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) · [Telegram](https://t.me/gfg_extreme).

---

## 08 / OBSERVABILITY

### MEASURE THE PIPELINE. NOT JUST THE FPS.

<p align="center"><img src="docs/img/hud-rings-gfg3.png" alt="In-game HUD: minimal and standard" width="700"></p>

GFG Extreme's unified telemetry covers original rendering, generation, frame presentation and hardware. The GFG overlay yields to the Steam interface.

| Metric | Description |
|---|---|
| Real FPS | The game's original performance |
| Output FPS | New frames on screen (real + generated) |
| Effective Multiplier | Current generation mode |
| Pace | Share of display refreshes without a repeat |
| KMS Flip Events | Recorded presentation events |
| GPU per frame | Internal GPU timing of selected generation and post/SR work; not total game/display time |
| Analysis / post time | Separate timing counters; post includes active SR work |
| Kedavra Core status | Confirmed SR, Focus and Blade processing, waiting for source, HDR and unsupported inputs |
| SR / Focus chain / Blade GPU | Separate timing where GPU timestamps are supported; high load does not disable SR |
| APU Power Draw | Actual APU power use |
| TDP Limit | Power budget in force |
| APU Temperature | Temperature and thermal headroom |
| CPU / GPU Load | Busiest CPU core, GPU utilisation and GPU clock |
| CPU Clock Cap / GPU Clock Ceiling | What Power Split and the GPU ceiling currently allow |
| Autopilot State | Control loop phase (measure, lock, guard, adapt) |

The system tells internal generation events apart from presentations confirmed by the display.

Diagnostic traces show missed frames, transitions between operating points, GPU overload and how well TDP changes worked.

Hardware test results can be reproduced and matched against the control system's decisions.

**REAL METRICS. REPRODUCIBLE RESULTS.**

### In-game Benchmark

A separate HUD benchmark measures native frame timing and power to select a suitable performance point. It temporarily disables FG for native measurement, then checks the normal display policy if time permits. The result is a starting point, not a permanent TDP lock.

1. Launch the game and enter actual gameplay with the intended graphics settings and SR state.
2. With the GFG HUD visible, touch and hold it for approximately one second (the threshold is 0.8 s).
3. Do not press buttons, move controls or interact with the game. Wait until the benchmark completes.
4. Tap **APPLY** to accept a usable measured point or **DISCARD** to reject it, then resume playing. If there is no usable result, the HUD offers **RETRY**.

The measurement has a 15-second budget and can finish without a fully verified result. An accepted applicable point is saved for the game, mode, refresh rate, dock and power context; Governor continues adapting. Re-run after changing resolution/SR or graphics settings, because saved points may describe a different workload. Opening Steam's menu, changing context or thermal/power guard conditions can abort a run.

**Setup → GPU benchmark** is a separate engine diagnostic, not game recalibration.

---

## 09 / NATIVE STEAMOS INTEGRATION

### ONE ENGINE. ONE INTERFACE.

<p align="center"><img src="docs/img/card-ring-sizes.png" alt="Tap the ring: Side, Classic, Compact, Arc" width="900"></p>

GFG Extreme Pro 4.1.0 integrates frame generation, spatial reconstruction and performance control through Decky Loader. One zip, installed from Decky, no Desktop Mode scripts.

Kedavra lives inside Gamescope, so in the stock Gaming Mode no game needs its own launch command for generation.

**Core capabilities — full Pro feature set**

* Compositor-native frame generation, SDR and HDR.
* Automatic FG by performance mode / Off; ×3.75 opt-in.
* Super Resolution 1024×640 → 1280×800, automatic Steam resolution override and restoration.
* GFG Governor & Autopilot.
* Adaptive TDP management.
* Per-game profiles.
* Kedavra Core: independent Super Resolution, Focus and Blade, per-game settings and live processing status.
* Integrated graphics filters.
* In-game HUD benchmark with APPLY / DISCARD.
* Resource Optimizer for eligible background tasks.
* Unified performance HUD (drawn by Gamescope, after generation).
* GPU and APU telemetry.
* Session diagnostics and Pace capture.
* Controlled Gamescope installation, automatic rollback and recovery.
* System profile for games, installed and removed together with the engine.
* Settings migration from GFG Extreme 2.x (with a backup).

Target platform: Steam Deck OLED and LCD / SteamOS, including docked 60 Hz FG. Dedicated SR requires 1280×800 output; arbitrary external resolutions are not supported by it.

It needs Gamescope with Kedavra, which the plugin installs itself. Installation checks the system, and a boot that the Kedavra Gamescope does not confirm is rolled back to the stock compositor automatically.

---

## 10 / ENGINEERING INDEPENDENCE

### OUR ENGINE. OUR FRAME PIPELINE. OUR ROADMAP.

GFG Extreme runs on its own graphics engine, GSF Kedavra, with temporal interpolation in both editions and specialised spatial reconstruction in Pro.

Motion estimation, image reconstruction and the scheduling of generated frames are developed in one GFG / GSF code base.

That keeps the generator's direction independent and lets it be tuned directly for Gamescope, Vulkan and GFG's control logic.

**Technology stack**

| Subsystem | Technology |
|---|---|
| Frame Generation | GSF Kedavra |
| GPU Processing | Vulkan Compute |
| Motion Estimation | Multi-resolution |
| Frame Reconstruction | Motion-compensated interpolation |
| Super Resolution | SEP6 separable learned spatial reconstruction, fixed 1024×640 → 1280×800 |
| Resolution Management | Steam per-app override + account-scoped restore journal |
| Image Processing | Vulkan filters / Kedavra Focus / Kedavra Blade |
| In-game Benchmark | HUD touch input + native frame timing + accepted power point |
| Scheduling | Gamescope / Kedavra |
| Presentation | DRM / KMS |
| Power Management | GFG Governor (TDP), Power Split, GPU clock ceiling |
| Intelligent Control | GFG Autopilot |
| Background Resources | Resource Optimizer / Linux cgroups and systemd user services |
| Interface | Decky Loader |

The core technologies stay part of the open Linux graphics stack.

The generator, the control of its compute cost and its link to frame presentation are brought together in one project.

**A NEW ENGINE.**
**A NEW PRESENTATION MODEL.**
**A NEW FOUNDATION FOR GFG EXTREME.**

---

## Development & Validation

Both editions are evaluated by measurable results:

* Original FPS stability.
* Presentation interval P95/P99.
* Frame generation and Super Resolution GPU cost.
* Matched native 800p versus reconstructed 800p quality and power comparisons.
* Missed presentation deadlines.
* End-to-end latency.
* APU power consumption.
* Image reconstruction quality (SDR and HDR).
* Long-session stability.

The Pro 4.1.0 package passed 323 automated backend tests, sandbox scenarios, frontend build and smoke tests, software Vulkan tests, upgrade validation and checksum verification. These establish software validation, not universal hardware performance. Running SR, Focus and Blade together can add substantial GPU cost and limit TDP savings. Compare configurations at the same real FPS, refresh rate, graphics settings and scene, using measured power and final frame pacing. Historical Focus and camera comparisons above remain labelled as software measurements. [Release CI](https://github.com/wavessevaw/GFG-Extreme/actions/runs/47505872745) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/096007f831df8c074d5260cf3c90fbba218bd2e5).


Lite 4.1.1 passed backend and integration tests, 4,096 simulated fault scenarios and 1,024 paired regression comparisons (6,144 simulated executions in total), Dash/HUD checks, software Vulkan validation and package integrity checks. [Lite CI](https://github.com/wavessevaw/GFG-Extreme/actions/runs/48014030060) · [Lite engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/c15a15e422a6738f43a36275c7e5952e71fb0120). Software validation does not replace on-device performance measurements.

---

## Project

* Repository: https://github.com/wavessevaw/GFG-Extreme
* GSF Kedavra: https://github.com/wavessevaw/GSF_Kedavra
* Community: https://t.me/gfg_extreme
* Platform: Steam Deck / SteamOS
* License: GPL-3.0-or-later, respecting the licences of the components used

This README describes the architecture and capabilities of GFG Extreme 4.1.0 Pro and 4.1.1 Lite.

---

<div align="center">

<img src="docs/img/logo.png" alt="GFG Extreme" width="56">

<sub>GFG EXTREME 4.1.1 · POWERED BY GSF KEDAVRA · Made for Steam Deck · GPL-3.0-or-later</sub>

</div>
