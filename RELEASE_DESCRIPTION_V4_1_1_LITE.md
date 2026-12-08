# GFG Extreme 4.1.1 Lite

## What's New

### Kedavra Governor
- Redesigned adaptive TDP management based on measured output and native FPS.
- Continuous power optimization with adaptive 1 W adjustments.
- Improved recovery from frame-rate degradation and workload changes.

### Battery & Autopilot
- **Battery:** fixed 30 FPS base with ×3 frame generation at 90 Hz, targeting 88–90 output FPS with minimum sustainable TDP.
- **Autopilot:** adaptive 30–45 FPS base, prioritizing native performance with moderate TDP reduction.

### Adaptive Session Memory
- Per-game and per-mode storage of median stable TDP.
- Subsequent sessions start from previously verified power levels.

### GSF Kedavra Engine
- Optimized motion estimation and motion-vector selection.
- Reduced redundant shader calculations and GPU memory accesses.
- Preserved frame reconstruction algorithms.

### Improved & Fixed
- Frame pacing and FPS telemetry handling.
- TDP recovery and hardware ownership protection.
- Mode switching and session restoration.
- HUD reliability.
- Runtime installation and rollback mechanisms.

## Installation

Install the Lite ZIP through Decky Loader, reinstall the bundled GSF Kedavra engine and reboot.
