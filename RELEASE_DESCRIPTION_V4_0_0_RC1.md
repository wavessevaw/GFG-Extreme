# GFG Extreme 4.0.0 · Release Candidate 1

GFG can ask a game to output 1024 × 640 and reconstruct the result for the Deck’s 1280 × 800 screen. That gives the game 36% fewer output pixels to produce. The change in FPS or power depends on the game, the GPU budget and the cost of reconstruction.

Kedavra Focus supplies the spatial image. Where the four most recent usable real frames contain independent detail, Kedavra reconstructs a luminance correction and caches it. Intermediate frames reuse those corrections at their own display phase. RC1 keeps the four-observation, four-iteration solver from SR.6 Cached. Its six-slot detail cache now holds 5.86 MiB of texels, down from 23.44 MiB, with the same 8-bit precision.

### How to Get Started

1. For a new installation or an update, download **GFG-Extreme-v4_0_0-rc_1.zip** under Assets. In Decky Loader choose **Settings → Developer → Install Plugin from ZIP** and select it.
2. Open GFG Extreme. On first installation choose **Install engine**. When updating, use **Setup → Reinstall Gamescope KEDAVRA**. Reboot your Deck.
3. In **Graphics → Super Resolution**, enable **Auto**.
4. Launch your game from the Steam library. Graphics shows the actual input and output sizes and whether cached reconstruction is active.

GFG requests the Steam resolution and the internal-display override for compatible games. Auto enables Focus without changing your saved preference. Turning it off restores Steam properties that GFG still owns. Additional effects, missing history and GPU pressure can select spatial reconstruction. The temporal path requires fullscreen SDR at the supported size.

This release candidate is available for on-device validation. Power, battery life and the net performance benefit relative to native 800p remain to be measured on the final runtime.
