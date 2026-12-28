# Eclipse · camera timing checks

Local engine source `cda99138c40b336fa801d48e719daa0256df38db`. These are offline test results for an unreleased change. All rendered frames use the 1280 × 800 SDR procedural market scene and software Vulkan. No device performance, GPU budget, latency, perceived smoothness or PACE measurement can be inferred from them.

## Two different kinds of camera

1. A camera can advance at a uniform rate per **source frame** while gamescope latches those frames at unequal vblank spacings. In [turns.csv](turns.csv) the source renderer advances by 1.08 / FPS radians on every frame. The slot for source j is ceil(j × Hz / FPS). The angular tracker measures the background in the upper 265 rows of the output. A step of 1 is the nominal angle 1.08 / Hz. The [summary](summary.csv) reports RMS of step − 1 beginning at the fifth source. Raw rows preserve initial holds. Near-stalls have |step| < 0.1 and wrong-way moves have step < −0.1. Control uses beta 1's trace and extracted SPIR-V, candidate uses the local sources. The camera never stops in this test.
2. A **panel-timed** camera advances proportionally to elapsed vblanks. The same uneven arrivals now imply unequal image displacement. [panel.csv](panel.csv) includes a pause and reversal as well as late frames and a scripted stick release. It retains all camera steps. The luma comparison uses the reference with the scheduler's reported delay. The [25 → 60](market60-25.csv) and [20 → 90](market90-20.csv) excerpts compare the uncompressed frames underlying the 10× slow-motion videos. Reference lag is two slots, changing to one at slot 44 in the 60 Hz replay during the restart. The videos use a 1280 × 240 crop starting at y=116, begin at slot 16 and have no extra generated positions. The CSV starts at slot 1.

The display clock has eight wrapped angular sectors and integer rows up to 45 real FPS, blended between neighbours. Only completed real measurements vote. An equal-displacement hypothesis and a vblank-scaled hypothesis compete both in the host model and in GPU camera verification. The host fit intersects arrival-time bounds over at most 32 intervals. Extra interpolation can replace an endpoint under timing headroom. It adds work and may make a texture softer. A cut, direction conflict, missing analysis or pressure releases the correction. HDR does not use this fractional clock. The offline harness assumes completed analysis and spare time.

## Controls and limits

[Matrix](matrix.csv) uses the **same scheduler** with the optional clock disabled/enabled, ideal inputs, three latch offsets and eight directions. Each run lasts four seconds and scoring starts after one second. There are 1,392 independent-clock comparisons plus panel-timed guards. [Transitions](tr.csv) uses 18-second paths including reversals, a pause and a sector crossing. See both RMS and peak. The worst single error grew on two 90 Hz transitions, including 0.868 → 0.899 at offset 0.50. Smooth motion can still momentarily slow during acquisition, a sudden turn can outpace a causal forecast and thin stripes still show aliasing. In particular the 20 → 90 replay holds through slot 5 at startup. No claim of zero flicker or perfect pacing.

## Repeating the checks

Use the engine checkout above and beta 1 engine `897924d70341f90ed8b68bd6d5370bb3fc121a95`. The two independent trace directories must each contain their own trace executable and six shader modules. See the [baseline](../README.md) for extraction and the visual harness. The following commands run the standalone tests from the plugin root, with K pointing at the new kedavra directory and RUN at the independent replay directory.

```bash
python3 "$K/predictive/test_motion_decode.py"
python3 "$K/predictive/test_latch.py"
for t in test_matrix test_matrix_transitions; do
  c++ -std=c++20 -O2 -I"$K/gamescope/src/kfg" -I"$K/sched" "$K/sched/$t.cpp" -o "$RUN/$t"
  "$RUN/$t" > "$RUN/$t.csv"
done
python3 tools/eclipse2/fractional.py "$RUN/market" "$RUN/old" "$RUN/new" "$RUN/turns.csv" --verify
python3 tools/eclipse2/check.py "$RUN"
python3 tools/eclipse2/reversal.py "$RUN"
```

Check physical scanout separately at 60 and 90 Hz, preserving the game's own resolution and power settings. Compare native, beta 1 and the candidate on the same camera path. Log source times, missed vblanks, prediction and analysis cost and source versus output rates. Inspect fine patterns and the crosshair independently from the background trajectory.
