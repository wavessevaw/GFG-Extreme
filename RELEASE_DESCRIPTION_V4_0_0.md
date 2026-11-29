# GFG Extreme 4.0.0 — We're Not Done Playing.

While other developers were trying to strap wings, wheels, and a jet engine onto an alligator, we decided to take a different approach: pump our little reptile full of steroids and see what it's really capable of.

The Steam Deck hasn't become more powerful since its launch, but modern games have become increasingly demanding. No matter how many additional frames we generate, the hardware limitations remain.

With GFG Extreme 4.0.0, we deliberately abandoned the idea of building a universal upscaler. Instead of supporting dozens of resolutions and scaling ratios, we focused on one specific challenge: reconstructing 1024×640 into 1280×800.

This specialization allows us to design mathematical reconstruction operators around a fixed pixel geometry, optimizing every stage specifically for the Steam Deck's hardware.

By reducing the number of rendered pixels by 36%, we aim to free up computational resources for the game itself. Our multi-stage reconstruction technology is designed to bring the resulting image as close to native 800p as possible while keeping computational overhead low.

The objective is not simply to put a bigger number on an FPS counter. It's to keep the Steam Deck capable of running demanding modern games.

We believe the Steam Deck still has plenty of life left in it and deserves to remain part of the conversation when it comes to upcoming game releases.

---

## What's New in GFG Extreme 4.0.0

- In-house, purpose-built Super Resolution technology.
- Dedicated 1024×640 to 1280×800 reconstruction pipeline.
- Three-stage sequential spatial reconstruction.
- Adaptive stochastic pixel reconstruction.
- Fine-detail, texture, and edge restoration.
- Single compute dispatch without intermediate global image buffers.
- Native integration with the GSF Kedavra frame generation engine.
- Automatic game resolution management.
- Automatic restoration of original resolution settings when Super Resolution is disabled.
- Integrated Super Resolution, frame generation, and power management.

No external applications or manual resolution adjustments for every game. No dependency on third-party frame generation technology.

## Compatibility and Known Limitations

Super Resolution may not work correctly in every game. Compatibility issues, visual artifacts, and unexpected behavior are possible, particularly with games that handle resolution and rendering differently.

We appreciate your patience and understanding. We are actively working to improve compatibility and resolve reported issues as quickly as possible.
