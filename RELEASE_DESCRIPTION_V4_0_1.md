# GFG Extreme 4.0.1 — Adaptive Edge Reconstruction

- Improved handling of diagonal stair-stepping in Super Resolution (1024×640 → 1280×800) and standalone Kedavra Focus.
- Directional, bounded interpolation along edges, with locally reduced enhancement across edges. Flat and axis-aligned regions are unchanged by the new operator.
- No extra GPU dispatches or global texture reads in the modified shaders; additional arithmetic and register pressure may affect GPU time.
- Existing frame generation, Governor, Autopilot, automatic resolution management and controls are retained. The SR HUD label remains Stochastic SR Intensive.

## Installation

Install `GFG-Extreme-v4_0_1.zip` through Decky Loader, open Setup, reinstall Gamescope KEDAVRA and reboot. Rollback: install [4.0.0](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0), reinstall its runtime and reboot.

## Validation

The release reuses the exact Edge AA engine build tested in [Kedavra CI](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46335121667). Software tests show improved diagonal/line reconstruction and point-sampled text high-frequency correlation in the CPU SR approximation, with some loss of detail on already softened input. Steam Deck visual quality, Focus in-game behavior and GPU timing are not yet independently verified on hardware. No claim of complete alias removal or a measured performance gain.
