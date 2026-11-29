<div align="center">

**English** · [Русский](README.ru.md)

<img src="docs/img/logo.png" alt="GFG Extreme" width="144">

# GFG EXTREME 4.0.0

**We're Not Done Playing.**

640p → 800p Super Resolution · Compositor-Native Frame Generation · Intelligent APU Control · Gamescope Integration

[**Download 4.0.0 ZIP**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/GFG-Extreme-v4_0_0.zip) · [Release notes](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0) · [Super Resolution](#super-resolution) · [Install](#installation) · [Kedavra](#02--gsf-kedavra) · [Autopilot](#04--gfg-autopilot) · [Modes](#06--performance-modes) · [HUD](#08--observability)

[![Release](https://img.shields.io/badge/release-4.0.0-fb0d00?style=flat-square)](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0)
[![Super Resolution](https://img.shields.io/badge/Super%20Resolution-640p%20%E2%86%92%20800p-fb0d00?style=flat-square)](#super-resolution)
[![Downloads](https://img.shields.io/github/downloads/wavessevaw/GFG-Extreme/total?style=flat-square&color=20242e)](https://github.com/wavessevaw/GFG-Extreme/releases)
[![Steam Deck](https://img.shields.io/badge/Steam%20Deck-OLED%20%7C%20LCD-20242e?style=flat-square)](#installation)
[![Decky](https://img.shields.io/badge/Decky%20Loader-plugin-20242e?style=flat-square)](https://github.com/SteamDeckHomebrew/decky-loader)
[![Engine](https://img.shields.io/badge/engine-GSF%20Kedavra-fb0d00?style=flat-square)](https://github.com/wavessevaw/GSF_Kedavra)
[![No Lossless Scaling](https://img.shields.io/badge/Lossless%20Scaling-not%20needed-20242e?style=flat-square)](#02--gsf-kedavra)
[![License](https://img.shields.io/badge/license-GPL--3.0-20242e?style=flat-square)](LICENSE.md)
[![Telegram](https://img.shields.io/badge/Telegram-gfg__extreme-26a5e4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/gfg_extreme)

<img src="docs/img/card-overview.png" alt="GFG Extreme 3.0.8: Dash, Graphics, Engine and Setup tabs" width="900">

<sub>Real GFG Extreme 3.0.0 interface rendered in a browser with illustrative sample data. Not measured game performance.</sub>


<table>
<tr>
<td width="25%" align="center"><b>SUPER RESOLUTION</b><br><sub>1024×640 → 1280×800. Three-stage spatial reconstruction. Automatic resolution control.</sub></td>
<td width="25%" align="center"><b>GSF KEDAVRA</b><br><sub>Own frame generation inside Gamescope. Auto, ×2, ×3, ×3.75, Custom. SDR and HDR.</sub></td>
<td width="25%" align="center"><b>AUTOPILOT</b><br><sub>Measure, lock, guard, adapt. The lowest TDP that holds the frame rate.</sub></td>
<td width="25%" align="center"><b>ONE ZIP</b><br><sub>Installed from Decky. Installs its own Gamescope, rolls back by itself.</sub></td>
</tr>
</table>

</div>

---

## What's new in 4.0.0

GFG Extreme now includes a dedicated Super Resolution pipeline. Instead of building a general-purpose upscaler, we focused on a single transition: **1024×640 → 1280×800**, the Steam Deck's native display resolution.

| Rendering resolution | Pixels per frame | Relative pixel count |
|---|---:|---:|
| Native 1280×800 | 1,024,000 | 100% |
| GFG source 1024×640 | 655,360 | 64% |
| Reconstructed output 1280×800 | 1,024,000 | 100% |

This reduces the requested rendering pixel count by **36%**, creating room for the game itself. Actual performance and energy savings depend on the workload and the cost of reconstruction.

- **Specialised reconstruction.** Fixed 5:4 geometry, three sequential stages, one Vulkan compute dispatch.
- **Automatic operation.** Steam resolution override and restoration of the previous resolution settings.
- **Integrated pipeline.** Super Resolution works alongside GSF Kedavra frame generation and GFG power management, without an extra SR frame history.

[How Super Resolution works](#super-resolution) · [Full release notes](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0)

SHA256 (GFG-Extreme-v4_0_0.zip) — `71b49a543ff01480a19426883b1687327a3b4ab88795ae2b165aed0bae17fa95`. [Checksum file](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/SHA256SUMS.txt).

## Previous release · 3.6.0

- **Cleaner camera reversals.** The generator tracks changes in camera speed across real frames and uses their actual timestamps. In the 1280×800 Courtyard reversal test at ×3, blocks with large errors fell from 4.46% in Courtyard 3 to 3.44% in Courtyard 4. [Scene and measurements](https://github.com/wavessevaw/GFG-Extreme/tree/95398f2f795bbf08b8e8f1533af2e54d2c415e03/docs/courtyard4)
- **More definition in dark detail.** Kedavra Focus deepens softened stitches, fur and fine dark lettering in SDR. Use **Graphics → Kedavra Focus**, with frame generation on or off. [Images and motion comparisons](https://github.com/wavessevaw/GFG-Extreme/tree/53c40ff8bb422b1671d8dcce1ec0a116beeeb381/docs/focus-dark-detail)
- **Steadier HUD and pacing.** The engine protects stationary HUD strokes on every SDR pair. At 90 Hz the scheduler checks the source cadence before advancing a ready real frame after a hitch. Automatic 30→60 ×2 continues to work at 60 Hz.
- **Fix. Colour filters follow your profile.** Vibrance, Levels Plus and other selected colour effects stay active in Quality, Balanced, Battery and Autopilot. The GFG overlay yields to the Steam interface.

### Results and examples

| Test | Baseline | Result |
| --- | --- | --- |
| Camera reversal with uneven source timing, ×3 at 1280×800 | Courtyard 3: 4.46% of 4×4 blocks with large errors | Courtyard 4: 3.44% |
| Soft dark stroke at four angles and 16 subpixel positions | Courtyard 4 Focus | 14–17% more stroke-to-background contrast. Width at half depth decreased by 0.14–0.18 px |
| Frame-to-frame error change, ×3 Courtyard crop | Previous Focus: 18.44 on a 0–255 scale | New Focus: 18.66 |

Comparisons use software Vulkan. Steam Deck GPU time and latency for this release remain unmeasured.

![Soft input, previous Focus and new Focus on eyes, fur, stitching and text](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.6.0/docs/focus-dark-detail/examples.png)

[Alternate the two versions in place](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/same-position.webp) · [Watch the motion comparison](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/courtyard.mp4)

SHA256 (GFG-Extreme-v3_6_0.zip) — `79befa0041f8ffcf23861aba2ffcf4cc037801df3d9e03a2453d628af607e290`.

## FRAME GENERATION HAS MOVED INTO THE COMPOSITOR.

### A FUNDAMENTAL SHIFT IN STEAM DECK PERFORMANCE.

GFG Extreme 3 combines its own frame generation engine, GSF Kedavra, with the GFG Autopilot / Governor performance control system.

Frame generation, frame presentation and power optimisation are now treated as connected parts of one graphics pipeline.

Kedavra runs GPU motion estimation and reconstructs in-between frames directly inside Gamescope. GFG analyses the game's performance, the compute cost of generation and the Steam Deck's available power budget.

No Lossless Scaling or third-party frame generation layers are needed: the whole frame pipeline runs inside GFG's own Gamescope.

**90 FPS EVERYWHERE — IN STEAMOS GAMING MODE.** GFG Extreme generates frames at the Gamescope compositor level, across native games, popular emulators (shadPS4, RPCS3, PCSX2, Dolphin, Cemu, PPSSPP, DuckStation and others), and streamed content—including Xbox Remote Play (Greenlight), PlayStation Remote Play (Chiaki) and Moonlight running in Gaming Mode. On Steam Deck OLED, a stable 30 FPS source can reach 90 FPS display output with Kedavra ×3.

Version 3.0 is built on three technologies:

**FRAME RECONSTRUCTION**
Its own Vulkan Compute pipeline for motion estimation and in-between frame synthesis.

**PRESENTATION CONTROL**
Compositor-level frame scheduling that follows the display refresh and GPU readiness.

**INTELLIGENT POWER MANAGEMENT**
A closed TDP control loop with feedback that verifies every decision it makes.

**ONE ENGINE. ONE CONTROL PLANE. ONE PERFORMANCE TARGET.**

---

## Installation

1. Download [**GFG-Extreme-v4_0_0.zip**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/GFG-Extreme-v4_0_0.zip) from the [latest release](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0).
2. In Decky Loader: **Settings → Developer → Install Plugin from ZIP**, pick the file.
3. Open GFG Extreme. On first installation choose **Install engine**, then **Reboot now**. When updating from an older version, use **Setup → Reinstall Gamescope KEDAVRA** and reboot. The tabs unlock once the matching Kedavra Gamescope runs.
4. Choose a performance mode on **Dash**. To use Super Resolution, enable **Graphics → Super Resolution → Auto** before launching the game from the Steam library. No manual resolution override, launch options or Desktop Mode scripts are required.

Coming from 2.x: settings move over with a backup.

> Not every game and SteamOS build has been checked on a Deck yet; reports are welcome in [Issues](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) or the [Telegram channel](https://t.me/gfg_extreme). If Gaming Mode does not come back with the Kedavra Gamescope, the stock compositor is restored on the next boot.

---

## 01 / GENERATION PHILOSOPHY

### MORE GENERATED FRAMES ISN'T ALWAYS BETTER.

### WHY WE DELIBERATELY STOP AT ×4.

The highest multiplier is not a measure of a good frame generator.

As the multiplier grows, more of what you see is synthetic, motion reconstruction gets harder, and responsiveness depends more and more on the game's real frame rate.

You can reach a high Output FPS with too low a Real FPS. The numbers then grow faster than the actual quality of play.

GSF Kedavra has an architectural limit of ×4: at most three generated frames per real one.

In practice the floor is stricter. By default no mode goes past ×3 (30 FPS at 90 Hz): above that the picture and the latency suffer. **Setup → Allow above ×3** unlocks ×3.75 (24 FPS at 90 Hz) for Battery, a low battery and the Dash choice. Custom accepts any base frame rate from 20 FPS, but never deeper than ×4.

Multipliers don't have to be whole numbers. Kedavra caps the game at a base frame rate and generation fills every display refresh, so at 90 Hz 40 FPS gives ×2.25, 35 FPS gives ×2.6 and 24 FPS gives ×3.75.

**Engineering priorities**

* **Original FPS first.** Keep enough real game frames.
* **Bounded latency.** Control the extra delay of the interpolation pipeline.
* **Consistent pacing.** Minimise repeats and missed intervals.
* **GPU budget awareness.** Account for the generator's compute cost.
* **Performance per watt.** Use less power without losing useful performance.

**WE DON'T MAXIMIZE THE MULTIPLIER.**
**WE MAXIMIZE THE USEFUL RESULT.**

---

## 02 / GSF KEDAVRA

### COMPOSITOR-NATIVE FRAME GENERATION.

GSF Kedavra is GFG Extreme's own graphics engine, built directly into Gamescope.

It captures the original frames, estimates motion at several resolutions, reconstructs in-between frames and controls when they are presented.

Since 3.2 (GSF Kedavra 1.4, "Silk") the presentation moves in eighths of a refresh: after a late game frame the picture briefly runs a little faster instead of skipping a frame, and when the next frame is late it slows down smoothly instead of stopping. Same latency, same GPU work.

GFG Extreme 4.0.0 bundles the validated [GSF Kedavra 1.9.0-sr.8.1 runtime](https://github.com/wavessevaw/GSF_Kedavra/tree/a2b8bee6fcd190dc0346015cc9ae3662c56f1755). At fixed 60 Hz with generation enabled, the native target is 30 FPS across performance modes. Battery and docked sessions follow the same policy.

**Processing pipeline**

```
                    GAME RENDERING
                          │
              Base FPS cap (Kedavra limiter)
                          │
                          ▼
                   ORIGINAL FRAMES
                          │
          ┌────────── GAMESCOPE ──────────┐
          │                               │
          │          GSF KEDAVRA          │
          │                               │
          │     Frame History (ring)      │
          │              ↓                │
          │   Luma Pyramid (4 levels)     │
          │              ↓                │
          │   Multi-Resolution Motion     │
          │   Estimation (bidirectional)  │
          │              ↓                │
          │  Scene-Cut & Camera Motion    │
          │              ↓                │
          │     VBlank-Aware Scheduler    │
          │  (real / generated / repeat)  │
          │              ↓                │
          │    Temporal Reconstruction    │
          │   (motion-compensated warp)   │
          │              ↓                │
          │   Post Filters (after FG)     │
          │              ↓                │
          │  Super Resolution (optional)  │
          │     1024×640 → 1280×800       │
          │              ↓                │
          │  Frame Composition + HUD      │
          │                               │
          └──────────────┬────────────────┘
                         │
                         ▼
                      DRM / KMS
                         │
                         ▼
                       DISPLAY
```

Motion is analysed once per real frame, in its own GPU submission after the composite. On every display refresh the scheduler decides what to show: a real frame, a generated one or, if the data is not ready, a repeat. Only then is the in-between frame it needs reconstructed.

**Engine capabilities**

| Component | Implementation |
|---|---|
| Graphics API | Vulkan |
| Processing | GPU Compute Shaders |
| Motion Estimation | Multi-resolution, bidirectional, with temporal seeding |
| Frame Reconstruction | Motion-compensated interpolation |
| Super Resolution | Three-stage single-frame spatial reconstruction, fixed 5:4 SDR |
| Multipliers | Auto / ×2 / ×3 / ×3.75 / Custom base FPS (fractional, up to ×4) |
| Automatic Mode | Base FPS chosen from the game's measured frame rate |
| Source FPS Control | Kedavra base FPS cap inside Gamescope (Steam's limiter is not used) |
| Frame Scheduling | VBlank-aware |
| Color | SDR (8/10-bit) and HDR: HDR10 PQ and scRGB in float frames |
| Diagnostics | KMS flip tracing (Pace capture) |
| Target Hardware | Steam Deck OLED (90 Hz); Steam Deck LCD and docked 60 Hz |

**Target operating points**

| Display | Original FPS | Multiplier | Output |
|---|---|---|---|
| 90 Hz | 45 | ×2 | 90 FPS |
| 90 Hz | 40 | ×2.25 | 90 FPS |
| 90 Hz | 35 | ×2.6 | 90 FPS |
| 90 Hz | 30 | ×3 | 90 FPS |
| 90 Hz | 24 | ×3.75 | 90 FPS |
| 60 Hz | 30 | ×2 | 60 FPS |

With a whole multiplier (×2, ×3) every pair of real frames gets the same number of in-between frames: one at ×2, two at ×3 (at 1/3 and 2/3 of the interval). With a fractional multiplier real frames arrive every 2 and 3 (or 3 and 4) refreshes, and generation fills every refresh in between.

Kedavra can also pick the game's base frame rate automatically (Auto). The operating point it picks depends on how many original frames the game delivers and how steady they are.

These are target modes. The real Output FPS depends on the game's performance, the GPU time available and whether every composite meets its deadline.

---

### BOOST 2.0 (EXPERIMENTAL)

The second generation of Boost, rebuilt for Kedavra. Generated frames smear exactly where the camera turns, so for a turn of about a second with the right stick GFG lowers the multiplier to ×1.75 (a sharp turn: ×1.5, set in Setup) and gives it back as soon as the stick rests, at most 1.5 s per turn. A thread reads the Deck's controller (or a pad in the dock) and talks to the engine directly, without waiting for the 1 s control loop. Watts are never raised: the boost only uses what the GPU can render at the present TDP, so it shows most in Quality and with a fixed ×3. Off by default: **Setup → Experimental → Boost 2.0**.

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

The best operating point depends on the actual load, the cost of generation and the power available.

GFG Autopilot unites Kedavra's Auto with GFG Extreme's Autopilot. It picks the operating point (base frame rate and multiplier) and coordinates with GFG Governor, which controls TDP.

**Control loop**

```
              GAME + GSF KEDAVRA
                       │
                       ▼
                UNIFIED TELEMETRY
  Real FPS / Pacing / GPU time / CPU & GPU load
           Power / Temp / Clocks
                       │
                       ▼
                 GFG AUTOPILOT
             Operating Point Selection
                       │
                       ▼
                  GFG GOVERNOR
               TDP Optimization
                       │
                       ▼
                 STEAM DECK APU
                       │
                       └──── Feedback
```

**Operating principles**

**MEASURE** — At full TDP: which frame rate does the game hold steadily?
**LOCK** — Lock a stable operating point (base frame rate + multiplier).
**GUARD** — Protect the point: Governor lowers TDP while the point holds and gives power back at the first sign of a drop.
**ADAPT** — If the point fails even at full power, step down; later, carefully try the step above.
**STABILIZE** — Keep the efficient point and avoid needless changes.

Governor aims for the smallest power budget that keeps both the game and the generator steady.

**Splitting the power between CPU and GPU**

GFG measures the load of the busiest CPU core, GPU utilisation and the GPU clock every second, and uses them on a locked point:

Since 3.3 the Governor manages power through the TDP alone by default, for steadier frame pacing; both can be switched on in the Engine tab.

- **Power Split** (GPU-bound game): CPU and GPU share one power limit, so GFG lowers the CPU's maximum clock step by step (100 / 85 / 70 / 60 / 50 %, never under 1.6 GHz) and gives those watts to the GPU. Every step is proven with A/B/A windows; the cap is lifted at once when real frames dip or the busiest core nears its limit.
- **GPU clock ceiling** (CPU-bound game): when the CPU is the limit and the GPU is lightly loaded, GFG lowers the GPU clock in 100 MHz steps through SteamOS's own GPU clock control (the Quick Access Menu slider) and keeps a step only if the frame rate holds and APU draw drops.

Both act only on a locked point with Governor settled, one at a time, and every change restarts the measurement windows. The player's own CPU limits and manual GPU clock are always restored and never overridden.

Lower power that costs real FPS, pacing or generation stability does not count as a successful optimisation.

**EFFICIENCY WITHOUT SACRIFICING FRAME STABILITY.**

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
| Post filters & HUD layer | Filter, HUD and profile settings |
| Spatial Super Resolution | Automatic game resolution management and restoration |

Kedavra owns the FPS limiter and the frame generation itself.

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
| Autopilot | One adaptive mode: never above 15 W, keeps base 35-40 when the game holds it, ×3 at least, ×3.75 only when ×3 needs all 15 W or the battery is low |
| Battery | Efficiency first: ×3.75 at 90 Hz (×2 at 60 Hz) and the lowest TDP that holds it |
| Balanced | The highest base frame rate the game holds, without needless changes; never below x3 |
| Quality | Real frames and motion quality first; never below x2.5 |

The strategy sets the optimisation goals.

Kedavra carries out the agreed frame generation policy, and Governor weighs the available power budget.

The same Output FPS can come from different pairs of real frame rate and multiplier; the choice weighs their real cost and quality.

Every game is remembered: the point it held, its class and the medians of its last sessions. A known game starts on its point, without measuring at full power again.

* **Light games** (DuckTales, Terraria, Hades, Celeste and other titles on the built-in list, or measured as light on your Deck): 4-7 W and never above ×2 in Balanced, Quality and Autopilot.
* **Heavy games** (The Witcher 3, Elden Ring, Cyberpunk 2077, Death Stranding and others): the session starts at 15 W.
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

### Super Resolution

**Fixed-resolution spatial reconstruction, integrated into Gamescope.**

Super Resolution reconstructs an eligible SDR frame at 1024×640 to 1280×800. It is intentionally specialised for the Steam Deck's 5:4 scaling geometry. The fixed ratio allows precomputed separable coefficients and an aligned tiled compute pipeline.

```
              GAME FRAME · 1024×640
                        │
              Real / generated frame
                        │
             ┌──────────▼──────────┐
             │  SUPER RESOLUTION   │
             │                     │
             │  01  Geometry +     │
             │      adaptive seed  │
             │           ↓         │
             │  02  Source-guided  │
             │      reconstruction │
             │           ↓         │
             │  03  Fine structure │
             │      refinement     │
             └──────────┬──────────┘
                        │
              OUTPUT · 1280×800
                        │
                Composite + HUD
```

Each stage operates on the result of the preceding stage. The first builds the base geometry and injects a bounded, deterministic, content-dependent perturbation. The second uses local direction and the original source to reorganise the candidate detail and refine edges. The third analyses the resulting 800p pixel neighbourhood to refine thin structures, with a source-consistency constraint.

| Component | Implementation |
|---|---|
| Input / output | 1024×640 → 1280×800 |
| Scale | 1.25× per axis |
| Architecture | Three-stage single-frame spatial cascade (SR.8.1) |
| Initial perturbation | Adaptive, up to 3.5% of the normalised signal range |
| GPU execution | One tiled compute dispatch; 16×16 source → 20×20 output |
| Intermediate storage | Workgroup shared memory; no intermediate global images |
| Output | One 800p image for the normal compositor |
| Frame history | No additional SR frame history |
| Compatibility | Supported fullscreen SDR; spatial fallback or bypass otherwise |
| Activation | Graphics → Super Resolution → Auto |

**How to use it:** update the bundled Gamescope from Setup, reboot, enable Auto and launch the game from Steam. GFG requests the supported resolution automatically. Turning Auto off restores the previous Steam resolution settings.

Standalone Kedavra Focus is suppressed when the cascade is active, avoiding a duplicate sharpening pass. The saved preference is preserved. Frame generation and power control keep their normal behaviour.

**Limitations.** The reconstruction can infer plausible detail, not uniquely recover information absent from the source. It may accentuate aliasing or produce visual artifacts. Games may ignore the requested resolution; HDR and unsupported inputs bypass the dedicated cascade. GPU time and power savings have not been established across all games. Please report issues through [GitHub Issues](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) or [Telegram](https://t.me/gfg_extreme).

GFG Extreme keeps its graphics filters, now moved inside Gamescope. No vkBasalt needed.

Filters run after generation, on the frame that goes to the screen. Motion analysis never sees filtered pixels, so grain and sharpening never fake motion. Real and generated frames get exactly the same look, and the HUD and Steam's overlays stay unfiltered.

**Color & Tone**
HDR Look · Vibrance · Colourfulness · Curves · Technicolor · Technicolor 2 · DPX · Levels Plus

**Sharpness & Anti-Aliasing**
CAS · DLS · Clarity · FXAA · SMAA

**Creative Processing**
Film Grain · Vignette · Chromatic Aberration · Deband · Noir · Sepia · Monochrome · Bleach Bypass · Cartoon · Nostalgia

Presets: Sharp · Vivid · HDR Look · Cinema · Noir · Retro · Smooth.

**Kedavra Focus (introduced in GSF Kedavra 1.6.0; retained in 1.8.0).** An optional, fixed-strength smart sharpening pass, enabled with one switch in Graphics. It works with the Vivid look and other colour effects in every performance mode, including Battery and Autopilot. While Focus is enabled it takes the sharpening slot instead of CAS/DLS; the previous CAS/DLS settings are preserved for when Focus is switched off. Focus processes SDR frames only and is bypassed for HDR.

The order of passes is fixed: colour and tone → sharpening → antialiasing → finish (vignette, grain, chromatic aberration).

Filters work on encoded pixel values (sRGB), as in ReShade and vkBasalt. There is no double sRGB decode.

**HDR.** Frame generation supports HDR games (HDR10 PQ and scRGB). Colour filters are SDR art effects and are not applied to HDR frames. On HDR10, sharpening, antialiasing and finish effects still apply; scRGB frames are shown unfiltered. HDR Look is an SDR filter with an "HDR" style, not an HDR output mode.

---

## 08 / OBSERVABILITY

### MEASURE THE PIPELINE. NOT JUST THE FPS.

<p align="center"><img src="docs/img/hud-rings-gfg3.png" alt="In-game HUD: minimal and standard" width="700"></p>

GFG Extreme's unified telemetry covers original rendering, generation, frame presentation and hardware.

| Metric | Description |
|---|---|
| Real FPS | The game's original performance |
| Output FPS | New frames on screen (real + generated) |
| Effective Multiplier | Current generation mode |
| Pace | Share of display refreshes without a repeat |
| KMS Flip Events | Recorded presentation events |
| GPU Generation Time | Compute cost of the generator and the filters |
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

---

## 09 / NATIVE STEAMOS INTEGRATION

### ONE ENGINE. ONE INTERFACE.

<p align="center"><img src="docs/img/card-ring-sizes.png" alt="Tap the ring: Side, Classic, Compact, Arc" width="900"></p>

GFG Extreme 3 is one system for frame generation and performance control, run from Decky Loader. One zip, installed from Decky, no Desktop Mode scripts.

Kedavra lives inside Gamescope, so in the stock Gaming Mode no game needs its own launch command for generation.

**Core capabilities**

* Compositor-native frame generation, SDR and HDR.
* Kedavra Off / Auto / ×2 / ×3 / ×3.75 / Custom base FPS.
* GFG Governor & Autopilot.
* Adaptive TDP management.
* Per-game profiles.
* Graphics filters, including Kedavra Focus, & image enhancement after generation.
* Unified performance HUD (drawn by Gamescope, after generation).
* GPU and APU telemetry.
* Session diagnostics and Pace capture.
* Controlled Gamescope installation, automatic rollback and recovery.
* System profile for games, installed and removed together with the engine.
* Settings migration from GFG Extreme 2.x (with a backup).

Target platform: Steam Deck OLED / SteamOS.

It needs Gamescope with Kedavra, which the plugin installs itself. Installation checks the system, and a boot that the Kedavra Gamescope does not confirm is rolled back to the stock compositor automatically.

---

## 10 / ENGINEERING INDEPENDENCE

### OUR ENGINE. OUR FRAME PIPELINE. OUR ROADMAP.

GFG Extreme 3 runs on its own frame generation core, GSF Kedavra.

Motion estimation, image reconstruction and the scheduling of generated frames are developed in one GFG / GSF code base.

That keeps the generator's direction independent and lets it be tuned directly for Gamescope, Vulkan and GFG's control logic.

**Technology stack**

| Subsystem | Technology |
|---|---|
| Frame Generation | GSF Kedavra |
| GPU Processing | Vulkan Compute |
| Motion Estimation | Multi-resolution |
| Frame Reconstruction | Motion-compensated |
| Scheduling | Gamescope / Kedavra |
| Presentation | DRM / KMS |
| Power Management | GFG Governor (TDP), Power Split, GPU clock ceiling |
| Intelligent Control | GFG Autopilot |
| Interface | Decky Loader |

The core technologies stay part of the open Linux graphics stack.

The generator, the control of its compute cost and its link to frame presentation are brought together in one project.

**A NEW ENGINE.**
**A NEW PRESENTATION MODEL.**
**A NEW FOUNDATION FOR GFG EXTREME.**

---

## GFG EXTREME 3.0.0

### THE COMPOSITOR-NATIVE GENERATION RELEASE.

The biggest architectural update of GFG Extreme brings together GSF Kedavra frame generation, presentation control inside Gamescope and intelligent APU optimisation.

Version 3.0.0 is one platform for the further development of GPU reconstruction, frame scheduling and power management on the Steam Deck.

**NATIVE FRAME GENERATION.**
**PRESENTATION-LEVEL CONTROL.**
**INTELLIGENT POWER MANAGEMENT.**
**POWERED BY GSF KEDAVRA.**
**ENGINEERED FOR STEAM DECK.**

---

## Development & Validation

Version 3.0.0 is judged by measurable results:

* Original FPS stability.
* Presentation interval P95/P99.
* Frame generation GPU cost.
* Missed presentation deadlines.
* End-to-end latency.
* APU power consumption.
* Image reconstruction quality (SDR and HDR).
* Long-session stability.

Targets and real benchmarks of the 3.0.0 build (×3.75 and HDR included) are published after testing on real hardware.

---

## Project

* Repository: https://github.com/wavessevaw/GFG-Extreme
* GSF Kedavra: https://github.com/wavessevaw/GSF_Kedavra
* Community: https://t.me/gfg_extreme
* Platform: Steam Deck / SteamOS
* License: GPL-3.0-or-later, respecting the licences of the components used

This README describes the official GFG Extreme 4.0.0 release with GSF Kedavra 1.9.0-sr.8.1. [Exact release source](https://github.com/wavessevaw/GFG-Extreme/tree/v4.0.0) · [Engine CI](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46273991011).

---

<div align="center">

<img src="docs/img/logo.png" alt="GFG Extreme" width="56">

<sub>GFG EXTREME 4.0.0 · POWERED BY GSF KEDAVRA · Made for Steam Deck · GPL-3.0-or-later</sub>

</div>
