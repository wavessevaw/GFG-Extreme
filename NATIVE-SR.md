# GFG Extreme 4.0.0-sr.7 · SR.2 Enhanced Cascade

Experimental test build, not a stable release. Exact 1024 × 640 → 1280 × 800 SDR. Original SR.2 geometry/phase prior plus two bounded single-frame adjoint residual corrections using the piecewise-linear 5:4 forward operator. No SR-only motion capture or temporal reconstruction. Standalone Focus is suppressed only while the cascade runs; the normal Focus path is preserved otherwise. One 800p output image and one tiled compute dispatch precede the normal composite. GPU cost and perceptual quality require hardware validation; spatial fallback protects the existing FG budget. No changes to Balanced or Governor.

Install the inner ZIP through Decky Loader, update the bundled Gamescope from Setup, reboot, then enable Graphics → Super Resolution → Auto. Launch from Steam library. Compare against original SR.2 and native 800p at the same real FPS, refresh, settings and TDP. Disable Auto before rolling back and reinstall matching runtime.
