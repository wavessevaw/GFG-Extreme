# GFG Extreme 4.1.0 Pro

## What's New

### New — Kedavra Blade
- Dedicated texture reconstruction with independent activation.
- Phase-aware correction calibrated for SEP6 and SEP6 + Focus, with bounded luminance refinement.
- Independent native-resolution processing.
- Live activation and deactivation, cache invalidation and confirmation of displayed Blade frames.

### Super Resolution
- Efficient SEP6 learned separable six-tap reconstruction for 1024×640 → 1280×800.
- One GPU dispatch with adaptive protection of high-contrast edges.
- Independent Focus and Blade controls; Focus activates automatically with SR and can be disabled separately.
- Dedicated reconstruction remains active under GPU load instead of being silently substituted.
- Automatic Steam resolution preparation and restoration, respecting manual resolution changes.

### GSF Kedavra Engine
- Integrated compositor-native frame generation and spatial reconstruction.
- Improved presentation telemetry, source cadence handling and separate GPU timings for SR, Focus and Blade.

### TDP Governor & Autopilot
- Adaptive 1 W power trials in Battery and Autopilot.
- Fast rollback on FPS or PACE degradation, bounded retry backoff and telemetry coverage checks.
- Verified power readback, recovery after failed writes and thermal priority.
- Coordinated power distribution, GPU clock management and Camera Boost.

### Fixed
- Blade activation and processing confirmation when used with Super Resolution and Focus.
- Restoration of game resolution when Super Resolution is disabled.
- Delayed resolution writes and stale Core profile overrides.
- Runtime compatibility and installation checks.

## Installation
Install `GFG-Extreme-v4_1_0-Pro.zip` through Decky Loader. Open Setup → Engine Install → Reinstall and reboot. Verify the archive using `SHA256SUMS.txt`.

Dedicated SR requires a compatible SDR 1024×640 source and 1280×800 output. Live source-size changes depend on the title and SteamOS. Actual performance and power savings vary by game.

[Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/096007f831df8c074d5260cf3c90fbba218bd2e5)
