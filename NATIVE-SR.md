# GFG Extreme 4.0.0 — Super Resolution

The release uses the verified SR.8.1 Intensive engine, unchanged from its test build. Changes only three existing coefficients: source-guided seed amplitude 0.025 -> 0.035, normal-profile shock gain 0.24 -> 0.30, 800p Hessian gain 0.16 -> 0.20. No change to dispatch geometry, shared arrays, texture reads, stage count, residual operators or resource policy. No additional GPU passes. No changes to frame generation, Steam resolution handling, Focus fallback, Governor or Balanced.

CPU comparison on seven photographs and four synthetic degradations: on the soft model HF amplitude ratio increases from 0.6673 to 0.7619, but average HF correlation across all scenarios decreases from 0.7112 to 0.6758 and mean PSNR decreases from 33.5846 to 32.7547 dB. This is a more aggressive perceptual test, not a proven quality upgrade. Actual Steam Deck GPU time, frame stability and energy savings remain unverified.

Install the release ZIP via Decky. Update Gamescope in Setup and reboot; compare with SR.8 on identical real FPS, refresh rate, graphics settings and TDP. Previous releases remain available unless removed by the maintainer.
