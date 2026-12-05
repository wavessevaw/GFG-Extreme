# GFG Extreme 4.1.0 RC.3

## What's New

### New — Kedavra Blade
- Dedicated texture-detail enhancement stage in the native Kedavra graphics pipeline.
- Independent Blade control, compatible with Super Resolution, Focus and frame generation.
- Phase-aware reconstruction and bounded detail refinement.

### Kedavra Core
- Native integration of Super Resolution, Focus and Blade within Gamescope.
- Automatic game resolution management for 1024×640 to 1280×800 Super Resolution.
- Independent Focus processing, enabled automatically with SR and optionally disabled.
- Separate per-application core settings and status reporting.

### GSF Kedavra Engine
- Audit.2-derived engine with the original SR, Focus, Blade and FG algorithms retained.
- Updated runtime integration and installation safeguards.

### Frame Generation & Telemetry
- Native frame generation using GSF Kedavra; no Lossless Scaling or MAKO dependency.
- Improved presentation telemetry, source cadence handling and reporting of actual frame processing.

### TDP Governor & Autopilot
- Adaptive power search in Battery and Autopilot: periodic 1 W trials below a verified working point.
- Fast rollback on severe or sustained FPS/PACE degradation, bounded retry backoff and telemetry coverage checks.
- Verified TDP readback, mandatory recovery after failed or partial writes, thermal priority and external control handling.
- Pilot isolation during experimental power trials and pending recovery.
- Original Quality and Balance search policies retained.

### Power Split & GPU Clock
- Coordinated power distribution and GPU clock control retained alongside Governor and Pilot.

### Camera Boost
- Power-trial interruption and mandatory rollback remain active during Boost.

### Resource Optimization
- Existing resource optimizer retained. Further reduction of engine overhead is planned separately.

### Benchmark & Persistence
- Existing benchmark and per-game working-point persistence retained.

### Installation & Lifecycle
- Fixed interruption of Steam resolution preparation.
- Updated runtime version and verified upgrade path from RC.2.

### Testing
- 309 backend tests, Sandbox scenarios, frontend build and smoke tests passed.
- Packaged Vulkan tests, upgrade validation, reproducibility and SHA-256 checks passed.
- RC.2 runtime and shader payloads retained byte-for-byte, apart from the runtime version marker.

## Known limitations
This is a release candidate. Engine overhead can be high on Steam Deck, especially with multiple graphics features enabled, and may limit TDP savings. Hardware performance and power savings are not yet independently quantified. No experimental RC.4 optimizations or SEP6 changes are included.

## Installation
Install `GFG-Extreme-v4_1_0-rc_3.zip` via Decky Loader, then open Setup → Engine Install → Reinstall and reboot. Verify the archive using `SHA256SUMS.txt`.

[Build and validation](https://github.com/wavessevaw/GFG-Extreme/actions/runs/47469197643) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/a945affff0a95327eb5278ac25521213b745dc08)
