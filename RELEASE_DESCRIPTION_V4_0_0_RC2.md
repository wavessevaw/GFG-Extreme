# GFG Extreme 4.0.0 RC2

### More performance. More detail. Less overhead.

This release candidate introduces a lighter reconstruction engine for GFG Super Resolution, designed specifically for 1024 × 640 to 1280 × 800 on Steam Deck.

RC2 retains four real source frames, Kedavra Focus and cached detail reprojection, but replaces the expensive iterative inverse solver with precomputed phase-specific separable reconstruction. Lower rendering resolution provides 36% fewer output pixels for the game to produce, with the goal of creating more performance headroom and opportunities to reduce power consumption.

## What's new in RC2

- Four-frame reconstruction without the per-tile PCG solver or dynamic 25 × 25 normal matrix.
- Precomputed reconstruction weights and parallel subpixel registration.
- Compact R8 detail cache and integration with frame generation.
- GPU-budget protection also stops additional SR motion analysis when frame generation is off.
- Automatic Steam resolution management and Kedavra Focus.

The engine has passed the Vulkan correctness suite and runtime compatibility checks. Actual GPU cost, game quality, FPS and battery benefits still require physical Steam Deck validation. This is a pre-release, not a stable release.

## How to get started

1. Download **GFG-Extreme-v4_0_0-rc_2.zip** and install or update GFG Extreme using Decky Loader's Install Plugin from ZIP option.
2. Open **Setup**, install or reinstall the bundled Kedavra Gamescope runtime and reboot your Steam Deck.
3. Open **Graphics → Super Resolution → Auto**.
4. Launch your game from the Steam library.

GFG requests 1024 × 640 and enables Focus automatically. No manual resolution changes or launch commands are required for supported Steam launches.

Super Resolution targets fullscreen SDR surfaces at 1024 × 640 on a 1280 × 800 display. Games may ignore the requested resolution. Unsupported surfaces and unreliable temporal measurements use the appropriate fallback. See the [README](https://github.com/wavessevaw/GFG-Extreme/tree/candidate/4.0.0-rc2#native-super-resolution) for details.

## Verification and rollback

- [Pinned engine build](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46231951111)
- [Previous RC1](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0-rc.1)
- [SR.6 reference](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46138074808/artifacts/15260374588)

To roll back, disable Super Resolution Auto, restore the previous plugin ZIP and reinstall its matching Gamescope runtime from Setup, then reboot. Stable v3.6.0 remains unchanged.
