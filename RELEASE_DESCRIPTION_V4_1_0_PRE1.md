# GFG 4.1.0-pre.1 — Kedavra Relight (experimental)

This is a Steam Deck measurement build. It is not a replacement for [v4.0.0](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0) and it is not marked latest.

Engine: `wavessevaw/GSF_Kedavra` branch `experiment/kedavra-relight`, parent `a2b8bee` (SR.8.1 Intensive). Super Resolution is that shader, not the Phase FIR experiment.

## What it is

One optional Graphics control, **Kedavra Relight**, default **OFF**.

It redistributes gamma-2 luminance from the pixels already sampled by the post grade:

- grooves narrower than the medium ring darken (contact), a step edge does not
- gentle shading is pushed away from the 48px neighbourhood (surface volume)
- bright textured areas get a small shoulder, flat white does not
- a bead that is above all four neighbours can keep its peak
- dark scenes are not lifted; a little internal structure can appear
- a low-chroma one-pixel stroke is left alone

RGB is scaled with luminance, so it does not add saturation or a color cast. Skin-like color keeps 65% of the correction. HDR bypasses it. There is no neural network, no history buffer, and no extra image.

Frame generation, the Governor, Autopilot, Camera Boost, the benchmark, resolution management, Focus, and SR.8.1 are unchanged. With generation on, Relight grades the source once, the same way Clarity does. It does not run again on the presented frame.

Turn the control off and the grade bit is clear. Nothing in this path runs.

`gamescopectl` can also append `relight` to `kfg_post`. There is no strength slider.

## What it is not

It is not DLSS 5. Public descriptions (highlight shoulder, contact, shadow detail, no universal curve) set the targets. No uncompressed aligned ON/OFF pair was available to fit, and an RGB grade cannot do subsurface scattering, new bounce light, or material identity.

The synthetic sheet (source, global contrast, Clarity, Relight) is attached. Relight is not the contrast column and not Clarity. Skin and highlight changes are mild. Grout and night structure are the visible part. GPU time on a Deck is unmeasured. The post-shader module grew by about 800 SPIR-V instructions, executed only while the control is on. The 48px ring is the part most likely to cost time.

## Rollback

Install [v4.0.0](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0) again, or leave Relight off. Off is a full bypass.
