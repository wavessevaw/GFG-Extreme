# Native SR release-candidate review

The quality reference is the SR.6 Cached engine at b5cfd0f9047f26e596d3445f0de5532f64cf1225. The RC engine is e34e6b4e573693b3da53a2bce44016954013e3e5. The existing SR.6 branch and build remain the rollback point.

## Reconstruction decision

Keep four real observations, four PCG iterations, and one inverse solve per real anchor. The merge continues to run once for each displayed phase. The number of independent measurements matters more than the nominal number of texels. Each separable 4 × 4 observation lattice spans at most a 16-dimensional subspace of the 25-dimensional tile. For two full-rank lattices their one-dimensional row spaces in each axis both have dimension four in a five-dimensional space, so their intersection in each axis has dimension at least three. At least nine tensor-product modes overlap. Two lattices therefore span at most 23 independent modes. Regularization supplies a result for the remaining modes from the prior.

The earlier numerical trial on a diagonal fractional pan gave ranks 23, 25 and 25 for the best two, three and four observations. With nearly coincident positions the observable condition numbers were about 189, 31815 and 7301, respectively. A high rank alone does not guarantee reliable inversion. Four identical observations still had rank 16.

### Moving-image comparisons

The software Vulkan replay used the same inputs for every variant. A moving wire mesh with a fixed HUD included an occluder and a direction reversal. A second sequence combined the astronaut, grass, cat and brick photographs with camera translation and a cut. A third used crops from a captured Freedoom demo, downsampled offline. Measurements used aligned 128 × 80 → 160 × 100 crops at exactly 5:4. The trial covered 81 real/generated presentations at ×3 across the three sequences and another 18 at ×2 on the wire sequence. RC1 and SR.6 matched in every RGBA byte across all 99 comparisons.

The table records the worst signed change against SR.6 for each metric independently across the ×3 scenes and phases. LPIPS used SqueezeNet. The last column is the largest absolute channel difference in 8-bit code values.

| Real frames / PCG steps | PSNR Δ dB | SSIM Δ | HF correlation Δ | LPIPS Δ | Max code Δ |
|---|---:|---:|---:|---:|---:|
| Four / three | −0.0123 | −0.00025 | −0.00052 | +0.00056 | 19 |
| Four / two | −0.0314 | −0.00086 | −0.00144 | +0.00131 | 40 |
| Three / three | −0.0573 | −0.00156 | −0.00244 | +0.00045 | 53 |
| Two / four | −0.0637 | −0.00207 | −0.00283 | +0.00044 | 74 |
| Two / three | −0.0591 | −0.00194 | −0.00264 | +0.00055 | 65 |
| Two / two | −0.0641 | −0.00197 | −0.00279 | +0.00142 | 63 |
| Anchor and confidence/diversity-selected partner / four | −0.0419 | −0.00124 | −0.00153 | +0.00043 | 81 |
| RC1 four / four | 0 | 0 | 0 | 0 | 0 |

The Freedoom crop produced no measurable temporal correction over the spatial-only output. On the wire fixture roughly 16.7% of pixels changed, on the photographic fixture roughly 2.5%. Aggregate tolerances alone would mask some large localized changes. The memory improvement retains SR.6's tile admission policy and output. There is no production adaptive frame-count selector. The original moving-replay working files were on temporary storage and are unavailable after the development-machine restart. The repository also contains a separate repeatable Vulkan solver fixture and timing procedure below.

## Cost and implementation

R8 retains the same red-channel encoding, including exact neutral code 128. One 1280 × 800 detail texture now requires 1,024,000 bytes of texel payload instead of 4,096,000. The six-slot maximum saves 17.58 MiB. Driver padding, other textures and measured external memory traffic are separate. An R16F conversion offered no precision-preservation advantage for the existing 8-bit code.

The inverse shader shares nine current-frame registration taps between the production history refinements. It reuses the flow-chain barrier and spends 36 extra bytes of workgroup storage on the samples. After the fourth solution update it skips the unused residual, reduction and next search direction. Spatial reconstruction, the normal equation, the luma limiter and the scheduled frame phases keep the SR.6 algorithm. The merge already uses shared FG motion and pair selection. Folding it into the compositor would change the sampled-layer, descriptor and color-management paths without a verified time benefit.

The earlier complete 1024 × 640 → 1280 × 800 software run measured 16 non-warmup source intervals and 32 generated phases. In the first sequential sweep the median cache time was 14017 ms for SR.6 and 7012 ms for RC1. Concurrent work also substantially changed the timing of *unchanged* Focus and warp shaders. In the first reversed-order block the corresponding cache medians were 6936 and 6934 ms. The 25–50% pipeline-time target is unproven. None of these numbers predict RDNA 2 timings or game FPS. The final display compositor, its queue latency, detailed hardware counters and power require device measurements.

## Stabilization and verification

* Audited ring overwrite, post changes, game/session resets, render-target dimensions and per-application ownership. The runtime now invalidates and releases SR-only images on lease changes. Source images remain the only inverse observations. No new display buffering or synchronization pass was introduced.
* The Steam frontend now requires a writable account journal before altering settings. It checks account identity around asynchronous operations, restores the two Steam properties independently, preserves manual changes, and retries interrupted restoration. Inactive SR with no owned value leaves a normal launch alone.
* The fixed-size controller no longer reads stale learned heights. It releases its request if the display ceases to be 1280 × 800. Focus is applied to the effective profile; the saved CAS/DLS/Focus values remain available after SR is disabled.
* Regression coverage includes the scheduler, motion and warp, source changes, Focus, HUD, resource optimizer, Autopilot, Governor, installer, migration, rollback and uninstall. The engine workflow builds Gamescope, validates SPIR-V and runs Vulkan tests and the runtime compatibility check. The local plugin suite passed 240 tests and 39 sandbox scenarios. Playwright exercised ordinary Off launch, property readback before managed launch, manual edits, and persisted-journal recovery.
* Runtime upgrades validate the staged executable and its permissions before atomically exchanging the old and new runtime directories. If staging or promotion fails, the prior installation remains available. The regression test injects a staging failure during an upgrade.
* The packaging job checks the pinned engine commit and successful jobs, the unpacked executable, every packaged shader, the built frontend, plugin version and SHA-256. It builds twice and compares the ZIP bytes.

[Verified engine workflow](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46142858799) · [SR.6 rollback](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46138074808)

## Reproduce the solver experiment

Check out the RC engine, build with `make -C kedavra all` and obtain the reference shader with `git show b5cfd0f9047f26e596d3445f0de5532f64cf1225:kedavra/shaders/kfg_sr_inverse.comp > /tmp/sr6.comp` in the engine checkout. Run the following in the GFG checkout with NumPy, Pillow, a C compiler, Vulkan and glslang installed. Use fresh output directories.

```sh
python tools/native_sr/compare_cached_solver.py /path/to/GSF_Kedavra /tmp/sr6.comp /tmp/sr-matrix
python tools/native_sr/time_full_cache.py /path/to/GSF_Kedavra /tmp/sr-matrix /tmp/sr-full
```

## Final paired regression and cost measurements

The reproducible replay adds six game-like sequences with a courtyard camera reversal, fine moving lines, independent objects under a HUD, occlusion, a scene cut and a static view. It renders the same source sequence at FG Off, ×2 and ×3. RC1 matched SR.6 byte for byte in 108 real and 108 generated output frames. These are 5:4 test crops. The 10 fps comparison clip slows down the phases for inspection. The [frame results](motion.json), [matched image](scene.png), [motion clip](motion.mp4), [solver matrix](matrix.json) and [scheduler model](scheduler.json) are included. All 44 required scheduler scenarios passed. Model PACE and interval errors describe simulated presentations.

The full-size ABBA replay retained eight timestamp pairs per implementation on Mesa llvmpipe. These are software Vulkan dispatch times in milliseconds. Percentiles near the tail are exploratory at this sample count.

| Full-size stage | Implementation | Median | P95 | P99 |
|---|---|---:|---:|---:|
| Source detail-cache generation | SR.6 | 7459.5 | 12425.4 | 13369.2 |
| Source detail-cache generation | RC1 | 10971.9 | 11641.0 | 11745.6 |
| Real-frame merge | SR.6 | 83.4 | 196.6 | 207.7 |
| Real-frame merge | RC1 | 129.8 | 171.8 | 179.4 |

RC1 had a higher median on both dispatches in this run. Timing varied across blocks. The measured benefit suitable for the candidate is the smaller cache with matching reconstruction. Time savings and energy savings require a paired Deck run. [All full-size observations](full.json)

The separate crop profiler records cumulative shader prefixes for registration, spatial prior, normal-equation construction and the solver. Differences between independent prefix timings cannot reliably price individual instructions on RDNA 2. The motion replay also timestamps FG analysis, warp, Focus and merge by phase. Register pressure, occupancy, measured bandwidth, compositor scanout and input-to-display latency remain hardware measurements. [Cumulative dispatch timings](prefix.json)

To reproduce the paired moving-image comparison after the solver experiment above, run the following from GFG with both compiled matrix directories and FFmpeg available.

```sh
engine=/path/to/GSF_Kedavra
clips=/tmp/sr-clips
mkdir -p "$clips" /tmp/sr-report
cc -O2 -I"$engine/kedavra/engine" tools/native_sr/cached_motion.c "$engine/kedavra/engine/kfg_vk.c" -lvulkan -lm -o /tmp/cached-motion
for scene in h_courtyard_reversal h_lines_slow objects_hud occlusion scene_cut static; do
  for multiplier in 1 2 3; do
    for variant in SR6 RC1; do
      r8=0
      if [ "$variant" = RC1 ]; then r8=1; fi
      prefix="$clips/$scene-$multiplier-$variant"
      /tmp/cached-motion "/tmp/sr-matrix/$variant" "$scene" "$multiplier" "$r8" "$prefix" > "$prefix.csv" || exit 1
    done
  done
done
python tools/native_sr/summarize_cached_motion.py "$clips" /tmp/sr-report
```

## Remaining device validation

On LCD at 60 Hz and OLED at 60/90 Hz, alternate native 800p, SR.6 and RC1 on three identical traversals at fixed TDP, display settings and similar temperatures. Test FG Off, ×2, ×3 and Autopilot. Record native and displayed FPS, 1% lows, median/P95/P99 frame times, HUD PACE, temporal coverage, GPU-budget fallback frequency, APU power, battery power and temperature. Check a static HUD, fast turns, hair, foliage, menus, sleep/resume, external displays and rollback. Verify the actual surface and Steam settings on the physical client after a crash and after an upgrade. The prior user's positive Deck assessment applies to SR.6. Neither a native-rendering speedup nor improved battery life is established for RC1.
