# GFG Extreme 4.1.0

## What's New

### New — Kedavra Blade
- Dedicated texture-detail enhancement stage in the native Kedavra graphics pipeline.
- Independent Blade control, compatible with Super Resolution, Focus and frame generation.
- Phase-aware reconstruction and bounded detail refinement.

### Kedavra Core
- Phase-aware, separable learned Super Resolution for 1024×640 → 1280×800, with a six-tap reconstruction kernel and adaptive protection of high-contrast edges.
- A single efficient native reconstruction path, with no silent model substitution under GPU pressure.
- Dedicated Super Resolution control and independent Focus and Blade controls in Dash.
- Live activation and deactivation; automatic Steam resolution preparation and restoration of the previous game setting when disabled.
- Focus is enabled automatically when SR is activated and can be disabled independently.
- Per-game Core settings and confirmed processing status.

### GSF Kedavra Engine
- Integrated frame generation, Super Resolution, Focus and Blade within the native Gamescope pipeline.
- Separate GPU timing for Super Resolution, Focus and Blade.
- GPU load is reported without automatically disabling dedicated reconstruction.
- Updated runtime compatibility checks and installation safeguards.

### Frame Generation & Telemetry
- Compositor-native frame generation using GSF Kedavra.
- Improved presentation telemetry, source cadence handling and reporting of actual frame processing.

### TDP Governor & Autopilot
- Adaptive power search in Battery and Autopilot: periodic 1 W trials below a verified working point.
- Fast rollback on severe or sustained FPS/PACE degradation, bounded retry backoff and telemetry coverage checks.
- Verified TDP readback, mandatory recovery after failed or partial writes, thermal priority and external control handling.
- Pilot isolation during adaptive power trials and pending recovery.
- Dedicated power-search policies for Quality and Balance.

### Power Split & GPU Clock
- Coordinated power distribution and GPU clock control retained alongside Governor and Pilot.

### Camera Boost
- Power-trial interruption and mandatory rollback remain active during Boost.

### Resource Optimization
- Integrated resource optimization alongside frame generation and power management.

### Benchmark & Persistence
- Per-game benchmark results and verified operating points are saved for subsequent sessions.

### Installation & Lifecycle
- Resolution preparation is limited to the launching game or explicit activation during gameplay.
- Disabling Super Resolution releases its request and restores the previous Steam resolution while respecting manual changes.
- Fixed delayed resolution writes after disabling Super Resolution.
- Verified upgrade from 4.0.3.

### Testing
- 318 backend tests, sandbox scenarios, frontend build and smoke tests passed.
- Packaged Vulkan tests, upgrade validation, reproducibility and SHA-256 checks passed.

## Known limitations
Dedicated Super Resolution requires a compatible SDR 1024×640 game surface and 1280×800 output. Live changes to the game surface size depend on the title and SteamOS. Focus and Blade add GPU cost; actual performance and power savings vary by game.

## Installation
Install `GFG-Extreme-v4_1_0.zip` via Decky Loader, then open Setup → Engine Install → Reinstall and reboot. Verify the archive using `SHA256SUMS.txt`.

[Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/9e6d055af05acd89fa4fee1f37231500ce817fcc)

[Build and validation](https://github.com/wavessevaw/GFG-Extreme/actions/runs/47500654197)
