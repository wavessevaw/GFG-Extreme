# GFG Extreme 4.0.1-pre.1 — Phase FIR (experimental)

This is a Steam Deck measurement build. It is not a replacement for [v4.0.0](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0) and it is not marked latest.

Engine: `wavessevaw/GSF_Kedavra` branch `experiment/4.0.1-pre.1`. The runtime `VERSION` file records the commit.

## What changed

Only the spatial prior inside the existing three-stage 1024×640 → 1280×800 cascade.

- SR.2 is still computed.
- A separable five-tap phase FIR, fixed to the 5:4 geometry, is blended in where the cascade is already active (`Variant C`).
- The stochastic seed, shock 0.30 and Hessian 0.20 are unchanged.
- One compute dispatch, the same 32×32 source tile, and the same 32,000-byte shared-memory layout.
- Frame generation, the Governor, Autopilot, resolution management and the GPU budget fallback are unchanged.

Rollback to the SR.8.1 prior without reinstalling:

```
gamescopectl kfg_sr81 1
```

`gamescopectl kfg_sr81 0` returns to the phase-FIR blend. The HUD label stays "Phase FIR pre.1" either way; this package does not add a second control in the Decky UI.

## Known visual regressions

A CPU model of this same blend, before any Deck capture, was worse than SR.8.1 Intensive:

- Area-downsampled edges: localization about 0.24 px → 0.36 px, PSNR about 41.3 dB → 33.9 dB, high-frequency amplitude 0.84 → 0.72.
- Thin lines were not reconstructed more accurately. Area PSNR of a width-1 line fell by about 2 dB.
- Independent text on an area downsample: about 28.4 dB → 19.3 dB, high-frequency correlation 0.86 → 0.27.
- Two of the five phase rows have negative lobes down to −0.48. On one vertical phase the result collapsed (PSNR about 55 dB → 28 dB) and the high-frequency correlation went negative. That is ringing, then amplified by the existing shock.
- Subpixel motion of a diagonal edge flickered slightly more than SR.8.1.

Constants are preserved. Interior affine gradients match across all 25 phases. The five taps used by pixels the cascade updates stay inside the existing tile (`[-7, 21]` inside `[-8, 23]`). This does not claim to invert the underdetermined 5:4 system.

Do not use this build if you want the 4.0.0 image. It exists so the Deck can time the shader and show whether the CPU regressions appear on the panel.

## Not measured here

GPU time, register pressure, occupancy, power and frame pacing are not known until this package is run on a Deck. Software SPIR-V validation is not a Steam Deck timing result.
