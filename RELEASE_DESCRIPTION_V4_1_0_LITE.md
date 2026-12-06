# GFG Extreme 4.1.0 Lite

Starting with version 4.1.0, GFG Extreme is available in two editions: **Pro** and **Lite**.

## Pro vs. Lite

**Pro** is the full edition, including frame generation, Super Resolution, Kedavra Focus, Kedavra Blade, image processing, advanced power management, benchmarking and extended configuration options.

**Lite** is a separate, reduced edition focused exclusively on frame generation and automatic TDP management. Non-essential components have been removed from both the plugin and the native GSF Kedavra engine, rather than simply disabled in the interface.

## What's included in Lite

- Native GSF Kedavra frame generation.
- Adaptive frame multiplier up to ×3.
- GFG Governor and automatic TDP management.
- Four performance modes: Quality, Balance, Battery and Autopilot.
- SDR and HDR frame generation.
- Per-game performance profiles.
- Original Dash interface with green accents.
- In-game HUD with FPS and TDP indicators.

## Technical changes

- Reduced native engine and backend overhead.
- Removed unused shader pipelines and image processing components.
- Optimized Vulkan texture bindings and resource management.
- Reduced redundant telemetry processing and system polling.
- Optimized HUD rendering, caching and texture uploads.
- Simplified plugin architecture and frontend.
- Removed benchmarking, Boost, Power Split and GPU clock management.

The core frame generation shaders, motion estimation algorithms, frame pacing and Governor logic remain intact.

## Installation

Lite includes its own native GSF Kedavra runtime. When switching between editions, unload the previous plugin, install or replace the engine and reboot the device.

Pro and Lite must not control Gamescope simultaneously.
