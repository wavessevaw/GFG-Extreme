<div align="center">

**English** · [Русский](README.ru.md)

<img src="docs/img/logo.png" alt="GFG Extreme" width="144">

# GFG EXTREME · GFG ECLIPSE

**Frame generation inside Gamescope for Steam Deck**

[![Download 4.1.2 Pro](docs/img/editions/get-pro.en.svg)](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/GFG-Extreme-v4_1_2-Pro.zip) [![Download 4.1.2 Lite](docs/img/editions/get-lite.en.svg)](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Lite/GFG-Extreme-v4_1_2-Lite.zip) [![Download 2.0.0 Eclipse](docs/img/editions/get-eclipse.en.svg)](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip)

Release notes &nbsp; [Pro 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Pro) · [Lite 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) · [Eclipse 2.0.0 Sonic](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v2.0.0-Eclipse)

</div>

<p align="center"><img src="docs/img/editions/editions.png" alt="Official Pro, Lite and Eclipse panel renders using example data" width="900"></p>

<div align="center">

<sub>Decky panels with demo readings. The overview shows Eclipse 1.0.2. <a href="#gfg-eclipse">See the Sonic panels</a>.</sub>

[Compare editions](#editions) · [Installation](#installation) · [Eclipse](#gfg-eclipse) · [Kedavra](#02--gsf-kedavra) · [Autopilot](#04--gfg-autopilot) · [Modes](#06--performance-modes) · [SR](#super-resolution) · [Focus](#kedavra-focus) · [Blade](#kedavra-blade) · [HUD](#08--observability)

</div>

---

## Frame generation in SteamOS Gaming Mode

**GSF Kedavra** runs where the game image meets the display. Inside Gamescope, Vulkan compute shaders estimate motion between game frames and reconstruct intermediate views. The scheduler decides what reaches the next refresh. All three plugins work without game patches, custom launch commands or Lossless Scaling.

On a **90 Hz Steam Deck OLED**, each refresh comes just **11.1 ms** after the last. A game running at 45 FPS supplies a frame every 22.2 ms. That leaves room for one more image between each pair. The three editions take different approaches to making that interval useful. At **60 Hz on LCD**, a 30 FPS game has the same ×2 cadence.

### Editions

- **[GFG Eclipse 2.0.0 Sonic](#gfg-eclipse)** follows the display setting. Choose 90 or 80 Hz for hybrid generation with right-stick timing, or 60 Hz for interpolation only. One tile controls generation. SteamOS manages power.
- **[GFG Extreme Lite 4.1.2](#04--gfg-autopilot)** combines interpolation with a four-mode Governor. Pick Lite to tune battery life and native frame rate from a single Dash.
- **[GFG Extreme Pro 4.1.2](#07--image-processing)** combines generation and power control with spatial reconstruction, filters and a benchmark. Pick Pro for image processing and detailed control of the APU.

| Feature | Pro 4.1.2 | Lite 4.1.2 | Eclipse 2.0.0 Sonic |
|---|---|---|---|
| Frame generation | Interpolation with SDR camera projection | Interpolation | Hybrid at 90/80 Hz, interpolation only at 60 Hz |
| Camera input | Optional Boost 2.0 adjusts the multiplier | Image motion | Kedavra Pulse 2.0 in hybrid mode |
| Motion blur | Local motion, reduced on verified camera paths | Local motion | Follows turn speed in hybrid mode |
| 90 Hz policy | Up to ×3, opt-in ×3.75 | Up to ×3 | 45 FPS source ceiling, adapts to actual arrivals |
| 60 Hz policy | 30 → 60 | 30 → 60 | 30 → 60, up to two inserts during dips |
| Power | Governor + resource controls | Governor | SteamOS |
| Controls | 4 modes, profiles, 4 tabs | 4 modes on Dash | 1 tile |
| SDR / HDR generation and PACE | Yes | Yes | Yes |
| Super Resolution, Focus, Blade, filters | Yes | — | — |
| Benchmark, Power Split, GPU clock ceiling | Yes | — | — |
| In-game HUD | Minimal / Standard | FPS and TDP | Automatic FPS and REAL |
| Original interface | [Dash](docs/img/editions/pro-dash.png) | [Dash](docs/img/editions/lite.png) | [90 Hz](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel90.png) · [60 Hz](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel60.png) |

**Where it works.** Gamescope sees the surface presented in Gaming Mode. This can include native games, Windows games under Proton, emulators such as shadPS4, RPCS3, PCSX2, Dolphin, Cemu, PPSSPP and DuckStation, and streaming clients such as Greenlight, Chiaki and Moonlight. Compatibility depends on the surface, game and SteamOS version. Eclipse targets 60 Hz on Steam Deck LCD and 60, 80 or 90 Hz on OLED. Pro and Lite also support docked 60 Hz.

### Inside Pro and Lite

**Pro** can request a 1024×640 game surface and reconstruct 1280×800 with SEP6. That reduces the number of pixels rendered by the game. Frame generation fills time between renders. Both features work independently. Focus brings out local contrast and Blade refines texture detail, with separate controls for each.

**Lite** removes unused post-processing stages from its engine and plugin. Its Vulkan bindings, motion search, vector selection and texture access are tuned for generation. The smaller HUD and telemetry path also reduce background work. Lite verifies TDP reductions against native and output FPS and remembers a stable power level for each game, mode and base cap.

## Installation

**Switching editions.** All three use the same Gamescope path. Disable the previous generator, let any power limits restore, uninstall the previous plugin via Decky and reboot. Then install the new ZIP and its matching engine. The same applies to standalone GSF Kedavra. Run only one controller at a time.

1. Close the game. Download **one** Decky ZIP &nbsp; [Pro](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/GFG-Extreme-v4_1_2-Pro.zip) · [Lite](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Lite/GFG-Extreme-v4_1_2-Lite.zip) · [Eclipse](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip). Each release includes its own **SHA256SUMS.txt**.
2. Open **Decky → Settings → Developer → Install Plugin from ZIP**. Select the downloaded ZIP without extracting it.
3. Open the plugin and choose **Install engine**, then **Reboot now**. Choose **Update engine** when upgrading Pro. To reinstall, use **Setup → Engine Install → Reinstall**. Lite and Eclipse show **Update engine** or **Replace engine** directly when required. Reboot after changing engines.
4. Set the SteamOS refresh rate. Check for a second FPS limiter or a manual TDP limit. In Pro or Lite, select a mode on Dash. In Eclipse, press the **Eclipse** tile. **Disable generation** means it is running.

**Updating Eclipse.** Close the game, install the ZIP over the previous Eclipse version and select **Update engine → Reboot now**. The new timing and turn reconstruction run in the engine. If Decky removed it, choose **Install engine**.

**Returning to stock.** Turn generation off, uninstall the plugin in Decky and reboot. An unconfirmed Kedavra boot will fall back to stock Gamescope on the next boot. Pro can migrate settings from 2.x and keep a backup.

**Pro setup.** Enable **Dash → Kedavra Core → Super Resolution** before launch or during play. The fixed path requires 1280×800 output. After an update or a change to SR or game graphics, [repeat the in-game benchmark](#in-game-benchmark).

[Report a problem](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) · [Telegram](https://t.me/gfg_extreme)

---

## GFG Eclipse

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/sonic.png" alt="GFG Eclipse 2.0.0 · Sonic" width="900"></p>

### One switch, two ways to fill a refresh

**Choose the screen refresh rate in SteamOS, then turn on Eclipse.** On Steam Deck OLED, Sonic targets **45 → 90** at 90 Hz and **40 → 80** at 80 Hz. At 60 Hz, both LCD and OLED use **30 → 60** with interpolation alone. The first number is the game cap. The second is the display target.

#### Hybrid generation at 90 and 80 Hz

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/clock.gif" alt="Hybrid timing at 90 Hz and interpolation between real frames at 60 Hz" width="900"></p>

**Interpolation** reconstructs a view between two real frames. During a steady pan, **extrapolation** can continue camera motion briefly when the game frame arrives late. Each prediction starts from real game images. When the game catches up, the next interpolation accounts for the motion already shown.

| Decision | Data available | What Kedavra does |
|---|---|---|
| **Bridge** | A new frame has just arrived | Checks previous motion against the two real endpoints or, with GPU time available, solves both directions on the new pair. |
| **Settle** | There is time for another view inside the pair | Uses the updated analysis of that pair for a second intermediate position. |
| **Project** | The next real frame has yet to arrive | Extends supported motion briefly. The engine can hold the current view if the pair is unreliable. |

**Motion Lock** holds the presentation offset steady through a turn. At 45 → 90, one refresh takes 11.1 ms. A second tick allows more time for interpolation. Sonic checks its earlier estimate against the next real pair. Consistent camera motion can allow a third short projection. A sudden reversal, scene cut or heavy GPU load can force a hold.

During a fast turn, Sonic can apply a short directional blur to real and generated views to reduce changes in sharpness between them. The real images used for motion analysis stay untouched.

#### Interpolation only at 60 Hz

**INTERPOLATION ONLY** confirms the 60 Hz policy. At 30 game FPS, the sequence is **A → ½ → B**. At 20 FPS, it can become **A → ⅓ → ⅔ → B**. Both inserts use the same measured motion between A and B. The engine waits for both inputs, with a normal presentation offset of two refreshes (about 33.3 ms). There is no prediction or stick correction. Below 20 FPS, repeats are unavoidable.

#### Oracle and Resonance

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/vision.png" alt="Camera motion, foreground edges and local detail checks" width="900"></p>

In hybrid SDR turns, **Oracle** tests the previous camera estimate against the next real image on a 16 × 16 grid. **Resonance** uses that evidence to restore a limited amount of fine contrast in interpolated views. It skips the central sight area and HDR. Kedavra also checks local motion near a moving hand, weapon or character before following the background. Thin wires, hard recoil and newly exposed surfaces can still show errors.

### Kedavra Pulse

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/pulse.gif" alt="Pulse 2.0 compares the right stick with measured camera motion and can brake on release" width="900"></p>

**Pulse 2.0** checks the right stick against camera motion measured from real frames. During a confirmed hybrid SDR turn, a fresh stick reading can advance the camera slightly on both real and generated views. Releasing or reversing the stick can shorten a prediction. Aiming and firing block the forward adjustment.

- **Connected** confirms access to a gamepad. **Matched pairs** counts verified matches. **Timing corrections** counts retiming and braking decisions. A steady turn can match without needing a correction.
- Pulse reads the stick automatically in hybrid mode. Controller samples stay in memory. Opening the Steam menu pauses sampling.
- Mouse emulation and direct gyro input are outside this path. If access or direction is uncertain, generation continues using image motion. [Engine guide](https://github.com/wavessevaw/GSF_Kedavra/blob/2a0d8a2d8ea1278fbe25bc9c9ad8583f65af9cbf/kedavra/gamescope/SONIC.md)

### Reading the Sonic panel

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel90.png" alt="Sonic at 90 Hz with Pulse 2.0, example readings" width="38%"> <img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel60.png" alt="Sonic at 60 Hz with interpolation only, example readings" width="38%"></p>

<p align="center"><sub>90 Hz and 60 Hz · Original Decky panels with demo readings</sub></p>

**REAL** shows the incoming game rate. **Base cap** shows its ceiling. **FPS** counts confirmed new presentations. Repeats and unknown presentations do not add to that count. **PACE** is the share of refresh slots with a fresh, timely presentation. It can be blank when timing data is incomplete.

Both method indicators can light during the same hybrid sample. They reflect scheduler requests. **LAST FPS** marks the previous sample for up to five seconds when Steam opens. The in-game HUD is automatic.

[Release notes](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v2.0.0-Eclipse) · [Installation and rollback](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse#other-editions-and-rollback) · [Back to the comparison](#editions)

---

## 01 / GENERATION PHILOSOPHY

### Real frames set the pace

At 90 Hz, both **45 × 2** and **30 × 3** target 90 displayed frames per second. The first gives the engine more frequent visual evidence and the game more opportunities to respond. The second can leave more room to reduce power. Increasing the generated share makes reconstruction harder, particularly at stops and direction changes.

**Pro and Lite** choose a base cap automatically when you select a performance mode. Tap the active mode again to disable generation. The multiplier system supports up to ×4. Normal dashboard targets stop at ×3. In Pro, **Setup → Allow above ×3** opens a ×3.75 target (24 real FPS at 90 Hz) in Battery and eligible Autopilot conditions. Balanced and Quality retain their own limits.

A fractional multiplier describes the ratio of refresh rate to source cap. At 90 Hz, 40 FPS gives ×2.25 and 35 FPS gives approximately ×2.57. The mode controls the cap. There is no separate multiplier picker on Dash.

**Eclipse** caps the source at half the refresh rate. Its scheduler responds to actual frame arrivals. The ratio of displayed to real FPS can vary even while the cap stays fixed.

**Design priorities** · Real frame rate, bounded presentation delay, regular pacing and enough GPU time for the game. Pro measures SR work separately. Pro and Lite use Governor to explore lower power limits. Eclipse leaves power policy with SteamOS.

---

## 02 / GSF KEDAVRA

### Compositor-native generation

Each plugin ships its own [Pro](https://github.com/wavessevaw/GSF_Kedavra/tree/4e5f303192d90fe43dba572111e46c1a76a7ad7f/kedavra), [Lite](https://github.com/wavessevaw/GSF_Kedavra/tree/885989424d041cae0859bdac1477e7e4e97516a7/kedavra) or [Eclipse](https://github.com/wavessevaw/GSF_Kedavra/tree/2a0d8a2d8ea1278fbe25bc9c9ad8583f65af9cbf/kedavra) version of GSF Kedavra. The game supplies real images. Gamescope stores their history, estimates motion at multiple resolutions and schedules a real frame, a reconstructed frame or a repeat at each display opportunity. The separate HUD is composed after game-layer processing.

<p align="center"><img src="docs/img/diagrams/pipeline.en.svg" alt="Kedavra estimates motion in Gamescope, schedules frames, then composites the HUD. Only Pro offers SR, Focus and Blade." width="900"></p>

**Camera turns in Pro 4.1.2.** In SDR, Kedavra tests motion across 256 regions of each real frame pair. On a confirmed turn it projects the background into both images using the estimated camera perspective. Independent motion keeps its local search. An additional check at screen centre protects a stationary aim dot. HDR retains the existing reconstruction path.

**Pace and Governor.** Pro checks whether each new frame arrived on time using Gamescope presentation events. Battery and Autopilot try a 1 W step near the current power limit. If two consecutive measurements show poor delivery after a trial reduction, the Governor can restore the previous limit within thermal constraints.

**Pro and Lite at 60 Hz.** Automatic generation targets 30 real FPS at ×2 in all four modes, including Battery and docked sessions. This includes 59.94 Hz rounded to 60. Turning generation off takes precedence. Pro Boost defers to the 60 Hz policy and interrupts an unfinished TDP trial when it activates.

<details>
<summary>How the interpolation scheduler evolved</summary>

- **Kedavra 1.4 · Silk.** Presentation phase adjusts in eighths of a refresh to absorb small changes in arrival time.
- **1.4.2.** Fractional pacing can use a 2–2–2–3 pattern at 40 FPS on 90 Hz. When analysis fits in one refresh, the generated frame can be ready a refresh earlier. In the scheduling simulation, delay at 45 FPS went from 33.3 to 22.2 ms. At 40 FPS it went from 37.8 to 33.3 ms and the share of speed-adjusted outputs fell from 77.8% to 0%.
- **1.4.3.** A projective camera model applies a fraction of the turn across the image. In an engine test with up to 10° of rotation per frame, the quality score went from 25.35 to 27.56 dB and frame-to-frame error from 8.70 to 5.18.
- **1.4.4.** Releasing a ready source on the nearest refresh improved simulated base rate from 33.7 to 38.3 FPS and median delay from 49.5 to 38.5 ms at ×2 on a 90 Hz grid with a 46.5 FPS input.

These are historical software results. They do not measure end-to-end Deck latency or rank the current editions.

</details>

In Pro and Lite, motion analysis is queued per real frame after the composite and can span refresh intervals. The scheduler selects a real frame, a generated frame or a repeat if data is not ready. Interpolation uses frame history, while SR operates on the selected single display image. With dedicated SR active, Focus runs after reconstruction; Blade is the optional final detail pass before composition. With FG off, SR does not need the generation history.

**Cleaner camera reversals.** The generator tracks changes in camera speed across real frames and uses their actual timestamps. In the 1280×800 Courtyard reversal test at ×3, blocks with large errors fell from 4.46% to 3.44%. [Scene and measurements](https://github.com/wavessevaw/GFG-Extreme/tree/95398f2f795bbf08b8e8f1533af2e54d2c415e03/docs/courtyard4)

This comparison used a software Vulkan implementation.

**Pro engine reference**

| Component | Implementation |
|---|---|
| Graphics API | Vulkan |
| Processing | GPU Compute Shaders |
| Motion Estimation | Multi-resolution, bidirectional, with temporal seeding |
| Frame Reconstruction | Motion-compensated interpolation |
| Super Resolution | SEP6, 1024×640 → 1280×800, SDR; one compute dispatch; independent of FG |
| Generation control | Automatic point by Dash mode or Off. The engine supports fixed and fractional multipliers |
| Automatic Mode | Base FPS chosen from the game's measured frame rate |
| Source FPS Control | Kedavra base FPS cap inside Gamescope (Steam's limiter is not used) |
| Frame Scheduling | VBlank-aware |
| Color | FG: SDR and HDR10 PQ / scRGB; dedicated SR, Focus and Blade: SDR only |
| Detail processing | Independent Kedavra Focus and phase-aware Kedavra Blade |
| Diagnostics | KMS flip tracing (Pace capture) |
| Target Hardware | Steam Deck OLED (90 Hz); Steam Deck LCD and docked 60 Hz |

**Target operating points in Pro and Lite**

| Display | Original FPS | Multiplier | Output |
|---|---|---|---|
| 90 Hz | 45 | ×2 | 90 FPS |
| 90 Hz | 40 | ×2.25 | 90 FPS |
| 90 Hz | 35 | ≈ ×2.57 | 90 FPS |
| 90 Hz | 30 | ×3 | 90 FPS |
| 90 Hz | 24 | ×3.75 (Pro opt-in) | 90 FPS |
| 60 Hz | 30 | ×2 | 60 FPS |

With a whole multiplier (×2, ×3) every pair of real frames gets the same number of in-between frames: one at ×2, two at ×3 (at 1/3 and 2/3 of the interval). With a fractional multiplier real frames arrive every 2 and 3 (or 3 and 4) refreshes, and generation fills every refresh in between.

Kedavra can also pick the game's base frame rate automatically (Auto). The operating point it picks depends on how many original frames the game delivers and how steady they are.

These are target modes. The real Output FPS depends on the game's performance, the GPU time available and whether every composite meets its deadline.

---

### BOOST 2.0 (EXPERIMENTAL) · Pro

Enable **Setup → Experimental → Boost 2.0** to give a right-stick turn more real frames where GPU headroom permits. Pro can temporarily lower the multiplier to ×1.75, or ×1.5 for a sharp turn by default. Choose ×1.25, ×1.5 or ×1.75 for sharp turns. The override ends when the stick rests or after 1.5 seconds.

A dedicated reader talks directly to the engine between one-second control updates. Boost leaves TDP unchanged and is off by default. At 60 Hz the automatic ×2 policy takes precedence. In hybrid mode, [Eclipse Pulse](#kedavra-pulse) uses the stick to adjust reconstruction timing and keeps the source cap fixed.

---

### SYSTEM PROFILE · Pro

Installed with the engine, in the same step and the same boot unit, and removed with it. Runtime kernel settings only: nothing in the read-only system image, no kernel command line, no driver or package changes, no security mitigations touched. Every value is saved before it is written and written back on **Remove**.

- **Memory**: transparent huge pages for game memory, reclaim started earlier with a larger free reserve, proactive compaction off, swap tuned for zram, MGLRU thrash protection, KSM off, writeback in smaller and earlier bursts.
- **CPU**: no autogroup and no lockup watchdogs, fewer vmstat wakeups.
- **Storage**: kyber on NVMe and BFQ on microSD with low read-latency targets, 1 MiB read-ahead for asset streaming.

The report from **Setup → Save report to Desktop** lists how many settings were applied in this boot.

---

## 03 / PRESENTATION-LEVEL CONTROL

### Meeting the next refresh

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

The engine checks stationary HUD strokes on SDR pairs. On Pro and Lite, the 90 Hz scheduler checks source cadence before advancing a ready real frame after a hitch.

**GPU execution & synchronization**

In-between frames are made in a Vulkan Compute pipeline built into the composite.

Running there lets generation line up with Gamescope's own graphics work and keeps the cost of the extra passes under control. If motion analysis keeps falling behind, generation pauses and then retries instead of breaking the rhythm.

**KMS-level diagnostics**

Tracing of presentation events gives the data to analyse frame pacing, misses and how the scheduler behaves under load.

The goal is steady presentation of useful frames with the smallest extra delay needed.

**Latency.** Pro and Lite need the next real frame to interpolate. The presentation offset is roughly one source frame plus analysis time. Eclipse can project briefly in hybrid mode. At 60 Hz it waits for both frames. Input-to-display latency also depends on the game and display. Measuring it requires hardware.

---

## 04 / GFG AUTOPILOT

### Power control in Pro and Lite

Kedavra schedules frames. Autopilot picks the operating point for the game, and Governor tests whether it holds at a lower TDP. Eclipse uses a separate presentation policy and leaves TDP to SteamOS.

CPU, GPU, the game, compute shaders and the compositor all share the Steam Deck's power budget.

The best operating point depends on actual load, generation and reconstruction costs, and available power. SR changes the rendering workload but does not independently select a TDP or generation multiplier.

<p align="center"><img src="docs/img/diagrams/governor.en.svg" alt="Governor checks whether a one-watt reduction holds the target. A failed trial restores power." width="900"></p>

**Operating principles (Pro)**

- **MEASURE** — At full TDP: which frame rate does the game hold steadily?
- **LOCK** — Lock a stable operating point (base frame rate + multiplier).
- **GUARD** — Protect the point: Governor lowers TDP while the point holds and gives power back at the first sign of a drop.
- **ADAPT** — If the point fails even at full power, step down; later, carefully try the step above.
- **STABILIZE** — Keep the efficient point and avoid needless changes.

Governor aims for the smallest power budget that keeps both the game and the generator steady.

**Adaptive power search.** In Battery and Autopilot, Governor periodically checks whether an already verified operating point can hold at 1 W less. Each trial requires sufficient frame-rate and pacing telemetry. Severe or sustained degradation triggers a fast return to the previous verified power level; unsuccessful trials use bounded retry backoff. A failed or partial TDP write must be recovered before another trial. Thermal protection and external power ownership take priority. Pilot does not treat an unsettled trial as a stable point. Quality and Balanced retain their existing power-search policies.

**Lite 4.1.2 — Kedavra Governor.** At 90 Hz in handheld mode, Battery targets 30 native FPS and 88–90 output FPS with ×3 generation. Autopilot selects a sustainable 30–45 FPS base, prioritizing native performance and moderate TDP reduction (up to 3 W below the user's ceiling). Both continue reversible 1 W power trials with independent timing, confirm reductions using native and output FPS, and restore power after unsuccessful trials. Stable TDP medians are stored per game, mode and base cap; a subsequent session can reuse the median as a starting point without stopping further optimization.

**Splitting power between CPU and GPU · Pro**

GFG measures the load of the busiest CPU core, GPU utilisation and the GPU clock every second, and uses them on a locked point:

Governor controls TDP. Power Split and GPU clock ceiling have separate switches in Engine; both are enabled by default for new settings, but act only when eligibility and measurement guards allow.

- **Power Split** (GPU-bound game): CPU and GPU share one power limit, so GFG lowers the CPU's maximum clock step by step (100 / 85 / 70 / 60 / 50 %, never under 1.6 GHz) and gives those watts to the GPU. Every step is proven with A/B/A windows; the cap is lifted at once when real frames dip or the busiest core nears its limit.
- **GPU clock ceiling** (CPU-bound game): when the CPU is the limit and the GPU is lightly loaded, GFG lowers the GPU clock in 100 MHz steps through SteamOS's own GPU clock control (the Quick Access Menu slider) and keeps a step only if the frame rate holds and APU draw drops.

Both act only on a locked point with Governor settled, one at a time, and every change restarts the measurement windows. The player's own CPU limits and manual GPU clock are always restored and never overridden.

Lower power that costs real FPS, pacing or generation stability does not count as a successful optimisation.

### Resource Optimizer · Pro

Available in **Engine → Resource Optimizer**. GFG samples system CPU pressure and eligible services and reports CPU/disk activity. It can temporarily lower CPU weight for verified Baloo/Syncthing jobs, limit sustained Baloo indexing and defer supported scheduled Borg/restic backups. Changes are conditional and reversible; unsupported services are left alone. No indiscriminate process termination.

[Resource Manager — technical notes](https://github.com/wavessevaw/GFG-Extreme/blob/v4.1.2-Pro/RESOURCE_OPTIMIZER.md)

---

## 05 / UNIFIED CONTROL ARCHITECTURE

### Who controls what

In **Eclipse**, Decky enables one frame policy and reports what Gamescope confirms. Pulse runs in the compositor in hybrid mode. **Lite** adds mode selection and Governor. **Pro** also controls image processing, resolution and resource allocation. The table shows the full Pro configuration.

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

---

## 06 / PERFORMANCE MODES

<p align="center"><img src="docs/img/editions/modes.png" alt="Mode controls rendered by each plugin. Pro and Lite have four choices. Eclipse has one tile." width="900"></p>

**Pro and Lite** share four strategies. Select the active tile again to stop generation. **Eclipse** has a single on/off tile. The HUD is automatic. Pulse starts automatically in hybrid mode. Panels show demo data.

| Mode | Optimization objective |
|---|---|
| Autopilot | Pro: adaptive base FPS and power; deeper targets only when unlocked and eligible. Lite: adaptive 30–45 FPS base at 90 Hz, moderate TDP reduction |
| Battery | Pro: normally ×3 at 90 Hz; ×3.75 if unlocked; an accepted benchmark can seed another point. Lite: 30 FPS ×3 at 90 Hz, minimum sustainable TDP and 88–90 output FPS target |
| Balanced | Highest sustainable base FPS within the automatic ladder; multiplier capped at ×3 |
| Quality | Real frames and motion quality first; automatic multiplier capped at ×2.5 |

The strategy sets the optimisation goals.

Kedavra carries out the agreed frame generation policy, and Governor weighs the available power budget.

The same Output FPS can come from different pairs of real frame rate and multiplier; the choice weighs their real cost and quality.

GFG remembers per-game points and measured session history. In Pro, a suitable saved point or accepted benchmark can seed the next session. Lite 4.1.2 uses the median stable TDP of the previous session for the corresponding game, mode and base cap, subject to current performance and safety checks. At 60 Hz automatic FG targets 30 real FPS / ×2 across all four modes.

* **Light games**: the model may prefer ×2 in Balanced, Quality and Autopilot; Lite Battery retains its 30 FPS target at 90 Hz. Actual load may invalidate the classification.
* **Heavy games**: may start at the available power ceiling when no suitable saved point is available; Lite 4.1.2 can reuse a verified session median, while Pro also supports accepted benchmark points.
* **Dock (TV)**: an external gamepad needs low latency, so no mode goes above ×3 there. A higher TDP is fine on the TV; the temperature is still watched.
* **Steam Deck LCD**: 60 Hz, or the panel's own rate when it is unlocked (for example 75 Hz).

### Thermal protection in Pro and Lite

Governor uses three thresholds. SteamOS retains its own thermal protections in every edition.

| APU temperature | What GFG Extreme does |
|---|---|
| 80 °C | No mode climbs to a more demanding point: no extra watts for extra frames |
| 85 °C | The TDP ceiling comes down a watt at a time until the Deck cools to 80 °C |
| 97 °C | The TDP drops to the minimum at once |

In handheld mode, GFG caps automatic power control at 15 W; docked operation can retain a higher user-defined limit, with thermal protection active.

---

## 07 / IMAGE PROCESSING

### Pro · From the game surface to the display

GFG Extreme keeps its graphics filters, now moved inside Gamescope. No vkBasalt needed.

Filter placement depends on configuration. Ordinary filters can run once on each source frame as it enters generation history. With Kedavra Focus selected, the raw source is retained and the post-filter chain runs on the chosen real or generated image. With dedicated SR active, Focus processes the reconstructed 800p image. Blade runs as the final optional texture-detail pass. With FG off, eligible processing works directly on the game image. The separate HUD and Steam overlays are not filtered by this game-layer path.

**Kedavra Core** on Dash brings Super Resolution, Focus and Blade together in three independent controls. Core choices can be saved per game or inherited from the default profile. Enabling Super Resolution enables Focus by default; Focus can still be disabled separately. Blade is off by default.

<p align="center"><img src="docs/img/editions/pro-core.png" alt="Pro Dash with all three Kedavra Core functions active. Demonstration data." width="360"></p>

*Kedavra Core on Dash with demo status. [Full Pro panel with SR enabled](docs/img/editions/pro-ice.png).*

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
| Soft dark stroke at four angles and 16 subpixel positions | Earlier Focus pass | 14–17% more stroke-to-background contrast. Width at half depth decreased by 0.14–0.18 px |
| Frame-to-frame error change, ×3 Courtyard crop | Previous Focus: 18.44 on a 0–255 scale | New Focus: 18.66 |

These Focus comparisons use software Vulkan. Steam Deck GPU time and latency were not measured in these tests.

### Kedavra Blade

**Phase-aware texture reconstruction and refinement.**

Blade is an independent SDR detail pass designed to refine surface textures rather than simply increase global sharpness. It evaluates a local neighbourhood using learned phase-aware coefficients for the 5:4 SR grid, with separate coefficient sets depending on whether Focus was applied. Without dedicated SR it uses local texture structure. Corrections are bounded, attenuated at strong edges and excluded on translucent neighbourhoods. No extra frame history is required.

Enable **Dash → Kedavra Core → Blade**. Blade can operate with or without FG, SR and Focus on supported 1024×640 or 1280×800 SDR sources. It is an additional GPU pass, not a replacement for Focus or an automatic performance boost.

### Super Resolution

**SEP6 — specialised spatial reconstruction inside Gamescope.**

Super Resolution reconstructs an eligible 1024×640 SDR frame at 1280×800. The algorithm is specialised for fixed 5:4 scaling on both axes. At the source resolution the game renders 36% fewer pixels than at 1280×800. Actual performance and power savings depend on game load and reconstruction cost.

<p align="center"><img src="docs/img/diagrams/sep6.en.svg" alt="SEP6 filters luminance horizontally and vertically in shared memory and reconstructs 1280 × 800 from 1024 × 640." width="900"></p>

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

<p align="center"><img src="docs/img/editions/hud.png" alt="In-game HUDs with demo readings. Pro Standard and Minimal, Lite and Eclipse." width="820"></p>

**HUDs from the three releases with illustrative values.** Pro offers Standard and Minimal. Lite shows FPS and TDP. Eclipse automatically shows output FPS and the game’s REAL rate. The HUD yields to Steam menus. The table below describes the full Pro telemetry available across the HUD, Dash and diagnostics.

| Metric | Description |
|---|---|
| Real FPS | The game's original performance |
| Output FPS | New frames on screen (real + generated) |
| Effective Multiplier | Current generation mode |
| Pace | Share of refreshes with regular, confirmed new presentations when flip data is available |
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

### In-game Benchmark

In **Pro**, a separate HUD benchmark measures native frame timing and power to select a suitable performance point. It temporarily disables FG for native measurement, then checks the normal display policy if time permits. The result is a starting point, not a permanent TDP lock.

1. Launch the game and enter actual gameplay with the intended graphics settings and SR state.
2. With the GFG HUD visible, touch and hold it for approximately one second (the threshold is 0.8 s).
3. Do not press buttons, move controls or interact with the game. Wait until the benchmark completes.
4. Tap **APPLY** to accept a usable measured point or **DISCARD** to reject it, then resume playing. If there is no usable result, the HUD offers **RETRY**.

The measurement has a 15-second budget and can finish without a fully verified result. An accepted applicable point is saved for the game, mode, refresh rate, dock and power context; Governor continues adapting. Re-run after changing resolution/SR or graphics settings, because saved points may describe a different workload. Opening Steam's menu, changing context or thermal/power guard conditions can abort a run.

**Setup → GPU benchmark** is a separate engine diagnostic, not game recalibration.

---

## 09 / NATIVE STEAMOS INTEGRATION

### Decky controls

Tap the main ring in Pro or Lite to switch between Side, Classic, Compact and Arc. Eclipse uses one large ring with phase indicators. The Pro examples below use demo values.

<p align="center"><img src="docs/img/editions/rings.png" alt="Side, Classic, Compact and Arc in the Pro panel with demo readings." width="900"></p>

**Open the original panels**

[Pro · Dash](docs/img/editions/pro-dash.png) · [Graphics](docs/img/editions/pro-graphics.png) · [Engine](docs/img/editions/pro-engine.png) · [Setup](docs/img/editions/pro-setup.png) · [Lite](docs/img/editions/lite.png) · [Eclipse](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel90.png)

GFG Extreme Pro 4.1.2 integrates frame generation, spatial reconstruction and performance control through Decky Loader. One zip, installed from Decky, no Desktop Mode scripts.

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

### One graphics engine, three runtime builds

GSF Kedavra handles motion estimation, image reconstruction and display scheduling directly in Gamescope. All three builds use Vulkan Compute and support interpolation. Eclipse adds forward projection at 80 and 90 Hz. Pro adds a spatial image pipeline and resource controls. The following table maps the technology across editions.

| Subsystem | Technology | Editions |
|---|---|---|
| Frame generation | GSF Kedavra, Vulkan Compute, multi-resolution motion analysis | All |
| Reconstruction | Motion-compensated interpolation | All |
| Prediction | Short extrapolation and Kedavra Pulse timing | Eclipse at 80/90 Hz |
| Game resolution | Steam per-app override and account-scoped restore journal | Pro |
| Spatial processing | SEP6, 1024×640 → 1280×800 | Pro |
| Image processing | Vulkan filters, Kedavra Focus and Blade | Pro |
| Benchmark | HUD touch input, native timing and accepted power point | Pro |
| Scheduling / presentation | Gamescope, Kedavra and DRM/KMS | All |
| Automatic control | GFG Autopilot and Governor | Pro, Lite |
| Clock management | Power Split and GPU clock ceiling | Pro |
| Background services | Resource Optimizer, Linux cgroups and systemd user services | Pro |
| Interface | Decky Loader | All |

The core technologies stay part of the open Linux graphics stack.

---

## Development & Validation

**Pro 4.1.2** · [Installation and frame checks](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52057789949) · [Slow-motion comparison with 4.1.1](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/Pro-4.1.2-turns.mp4). This 1280×800 software Vulkan replay compares reconstructed images. Steam Deck performance and power use require separate hardware measurements.

**Eclipse 2.0.0 Sonic** · [Release notes](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v2.0.0-Eclipse) · [Engine and test instructions](https://github.com/wavessevaw/GSF_Kedavra/blob/2a0d8a2d8ea1278fbe25bc9c9ad8583f65af9cbf/kedavra/gamescope/SONIC.md). A software replay can check which images the scheduler chose. It cannot establish physical display timing, controller latency or battery life.

Compare editions in the same scene with the same game settings, source frame rate, display refresh and power limit. Track real FPS, P95/P99 presentation intervals, missed deadlines, GPU time, input latency, APU power, SDR/HDR image quality and stability over a full session. For Pro, also compare native 800p and reconstructed 800p at the same target. The output FPS counter alone cannot establish latency or power savings.

<details>
<summary>Earlier validation and reference measurements</summary>

**Eclipse 1.0.2** passed [package and shader checks](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52020679433) and [release verification](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52021430728). Software Vulkan tests covered camera turns, stops, occlusion, scene changes, reticles, HDR and controller timing. The 1.0.2 comparison uses a synthetic scene on software Vulkan.

[Eclipse 1.0.1 and 1.0.2 in slow motion](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) · [Lossless images, measurements and limitations](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse/docs/eclipse-1.0.2)

The Pro 4.1.0 package passed the automated backend test suite, sandbox scenarios, frontend build and smoke tests, software Vulkan tests, upgrade validation and checksum verification. These establish software validation, not universal hardware performance. Running SR, Focus and Blade together can add substantial GPU cost and limit TDP savings. Compare configurations at the same real FPS, refresh rate, graphics settings and scene, using measured power and final frame pacing. [Release CI](https://github.com/wavessevaw/GFG-Extreme/actions/runs/47505872745) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/096007f831df8c074d5260cf3c90fbba218bd2e5).

Lite 4.1.1 passed backend and integration tests, 4,096 simulated fault scenarios and 1,024 paired regression comparisons (6,144 simulated executions in total), Dash/HUD checks, software Vulkan validation and package integrity checks. [Lite CI](https://github.com/wavessevaw/GFG-Extreme/actions/runs/48014030060) · [Lite engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/c15a15e422a6738f43a36275c7e5952e71fb0120). Software validation does not replace on-device performance measurements.

</details>

---

## Project

[![Downloads](https://img.shields.io/github/downloads/wavessevaw/GFG-Extreme/total?style=flat-square&color=20242e)](https://github.com/wavessevaw/GFG-Extreme/releases)
[![Steam Deck](https://img.shields.io/badge/Steam%20Deck-OLED%20%7C%20LCD-20242e?style=flat-square)](#installation)
[![Decky](https://img.shields.io/badge/Decky%20Loader-plugin-20242e?style=flat-square)](https://github.com/SteamDeckHomebrew/decky-loader)
[![Engine](https://img.shields.io/badge/engine-GSF%20Kedavra-fb0d00?style=flat-square)](https://github.com/wavessevaw/GSF_Kedavra)
[![No Lossless Scaling](https://img.shields.io/badge/Lossless%20Scaling-not%20needed-20242e?style=flat-square)](#02--gsf-kedavra)
[![License](https://img.shields.io/badge/license-GPL--3.0-20242e?style=flat-square)](LICENSE.md)
[![Telegram](https://img.shields.io/badge/Telegram-gfg__extreme-26a5e4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/gfg_extreme)

* Repository: https://github.com/wavessevaw/GFG-Extreme
* GSF Kedavra: https://github.com/wavessevaw/GSF_Kedavra
* Community: https://t.me/gfg_extreme
* Platform: Steam Deck / SteamOS
* License: GPL-3.0-or-later, respecting the licences of the components used

**Released source code**

| Edition | Decky plugin | GSF Kedavra |
|---|---|---|
| Pro | [v4.1.2-Pro](https://github.com/wavessevaw/GFG-Extreme/tree/v4.1.2-Pro) | [4.1.2](https://github.com/wavessevaw/GSF_Kedavra/tree/4e5f303192d90fe43dba572111e46c1a76a7ad7f/kedavra) |
| Lite | [v4.1.2-Lite](https://github.com/wavessevaw/GFG-Extreme/tree/v4.1.2-Lite) | [4.1.2](https://github.com/wavessevaw/GSF_Kedavra/tree/885989424d041cae0859bdac1477e7e4e97516a7/kedavra) |
| Eclipse | [v2.0.0-Eclipse](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse) | [2.0.0](https://github.com/wavessevaw/GSF_Kedavra/tree/2a0d8a2d8ea1278fbe25bc9c9ad8583f65af9cbf/kedavra) |

---

<div align="center">

<img src="docs/img/logo.png" alt="GFG Extreme" width="56">

<sub>GFG EXTREME PRO 4.1.2 · LITE 4.1.2 · GFG ECLIPSE 2.0.0 SONIC · GSF KEDAVRA · GPL-3.0-or-later</sub>

</div>
