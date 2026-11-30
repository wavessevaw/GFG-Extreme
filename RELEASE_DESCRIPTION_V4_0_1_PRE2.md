# GFG 4.0.1-pre.2 — Adaptive Edge Reconstruction

Experimental correction of diagonal stair-stepping in the stable SR.8.1 cascade and standalone Kedavra Focus. Directional, bounded tangent interpolation uses existing 3x3 neighborhoods, reduces normal enhancement locally and leaves axis-aligned and flat regions unchanged by the new operator. No additional dispatch, global texture reads or shared-memory allocation in the modified shaders. Extra arithmetic and register pressure are not free.

Based on stable v4.0.0; no Phase FIR or Relight. Existing controls, FG, Governor and automatic resolution management are retained. The SR HUD label remains Stochastic SR Intensive. Install the ZIP via Decky, reinstall Gamescope in Setup and reboot. Compare with stable 4.0.0 using identical settings. Experimental CPU SR cascade approximation shows better diagonal/line PSNR and point-sampled text HF correlation, but some loss of detail on already softened input. Focus and Deck visual quality and hardware timing must be checked separately. No promise of perfect alias removal.

v4.0.0 remains the latest stable release.
