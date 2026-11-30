# GFG Extreme 4.0.2 — Pixel Generation PG.3

### What's new

- PG.3: learned spatial pixel reconstruction from 1024×640 to 1280×800.
- 1,876 trained coefficients and a compact 16-feature nonlinear branch.
- Improved training for fine textures, diagonal structures and tile-boundary consistency.
- Adaptive texture detail refinement with bounded luminance correction.
- Single compute dispatch; no SR frame history or motion vectors. Frame generation remains independent.
- Existing automatic resolution management, Autopilot, Governor and runtime recovery retained.

This official release uses the same engine and trained weights as 4.0.2-pre.4, tested by the maintainer on Steam Deck. All required engine CI jobs passed. Performance and image quality depend on the game; quantitative hardware benchmarks are not yet available.

### Update

Install `GFG-Extreme-v4_0_2.zip` via Decky Loader → Settings → Developer → Install Plugin from ZIP. In GFG Extreme, use Setup → Engine Install → Reinstall, then reboot. Enable Super Resolution Auto before launching the game.

[Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/9feaec7802d0b307b7b57c5ef0bbb9e6c230ba62) · [Engine validation](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46359464974)

Verify the ZIP against `SHA256SUMS.txt`.
