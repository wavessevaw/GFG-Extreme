# GFG Extreme 4.0.2-pre.3 — Pixel Generation PG.2.1

Experimental texture detail refinement of the tested PG.2 spatial generator. Learned weights remain unchanged. The new bounded source-guided luminance correction operates continuously across the 5x5 output tile boundaries; no extra compute dispatch or global intermediate. Default moderate correction; flat areas, strong coherent edges and nonopaque source support are suppressed. Colour reconstruction remains the same as PG.2. The original PG.2 and SR.8.1 paths remain available for A/B.

Install through Decky, reinstall Gamescope KEDAVRA and reboot. Hardware timing and visual quality of the new variant require testing.
