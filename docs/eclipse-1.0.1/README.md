# GFG Eclipse 1.0.1 · Camera turns

[Watch at normal speed and ⅛ speed](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4) · [Test source](../../tools/eclipse101) · [Market measurements](slots.csv) · [Repeats](pace.csv) · [Camera positions](travel.csv)

Start with the lamp, the awning behind it and the cable above it. At 20 FPS input, the older generator breaks their contours into small pieces at a half phase. The new image keeps the shapes together more often. Look at the diagonal shaft in front of the stall and at the edge of the hood to see what the camera model still misses.

![Left to right, the independent reference, 1.0.0 and 1.0.1 at slot 18 with 20 FPS input](market.png)

[Exposed right border at 20 FPS](border.png) · [Shutters after reversal at 25 FPS](reversal.png) · [Cable at 45 FPS](wire.png)

## How to read the movie

Each column is a 416 × 676 crop at original pixel size. The full scene is 1280 × 800. Each of six segments plays at the original 90 Hz timebase and then eight times slower. The right edge appears at 45 FPS, the moving foreground at 30, the railing at 25 and two views of the same turn at 20. The first five segments each include a stop and a reversal. The sixth starts at 26.5 s. Watch the slats in front of the trees, then the blue fence when the source becomes irregular. A player or display below 90 Hz can drop samples at normal speed. Use the lossless PNGs for colour and fine detail. The H.264 video is compressed.

For the market, the reference renderer casts a new set of rays for every 1/90 second, samples layered textures at four subpixel points, moves the foreground independently and draws a fixed aiming dot. The camera moves through a perspective projection. Source tick i arrives on ceil(90 i / input FPS). Only the sampled real images enter the two engines. Neither receives reference poses, depth, object masks or stick readings. Each replay uses the compositor scheduling code, real Vulkan compute pipelines and recorded decisions for real, carry, bridge, settle, projection and repeat slots. The market comparison shows slots 16–68 after startup, including the end of the pan, the stop and the reversal. Both versions use the same presentation offset in this window. The reference column is aligned to the intended scene instant, one slot earlier at 45 FPS or two at the other rates.

![Forest pan with a tilted camera, different near and far movement, and fixed foreground at 45 FPS input](forest.png)

The forest uses a tilted perspective camera, two different displacements, a fine foreground fence, foliage and a fixed silhouette. Its output illustrates the cost of the new shutter as well as smoother motion. The background softens, and close slats can still double. The last segment includes forest slots 8–37 and irregular orbit slots 4–26. It keeps the reference at a **fixed one-slot delay** even when one version spends a second slot on reconstruction. The separation you see is intentional to show the timing cost. No reference time warp follows the candidate.

## Image checks

The comparison uses software Vulkan on Mesa llvmpipe. It measures the reconstruction error of this specific input. It cannot determine Steam Deck frame time, physical presentation, input latency or perceived flicker in another game.

For each screen pixel, e is the difference of display-code luma (0.2126 R + 0.7152 G + 0.0722 B) between a replay and the time-aligned reference, in 8-bit levels. Pulse magnitude at t equals |e(t) − (e(t−1) + e(t+1))/2|. Subtracting the reference first removes the expected change as an edge passes a pixel. An abrupt pose error also counts. The 32-level cutoff is descriptive and has no perceptual calibration. Each row uses all 1,024,000 pixels on 51 consecutive interior slots, including real frames and holds. Read each cell as 1.0.0 → 1.0.1.

| Input FPS | Mean absolute luma error | Mean pulse magnitude | Pixels above 32 per slot |
|---|---:|---:|---:|
| 20 | 15.46 → 7.51 | 22.29 → 11.54 | 25.27% → 11.36% |
| 25 | 10.75 → 5.22 | 17.25 → 8.74 | 19.37% → 8.07% |
| 30 | 6.41 → 4.43 | 10.77 → 7.48 | 11.14% → 6.53% |
| 45 | 4.50 → 3.11 | 8.68 → 5.89 | 8.31% → 4.91% |

## Did the image advance?

A distinct image can still contain a frozen camera. We cross-check two signals on constant-speed turns. [Image equality](pace.csv) compares 64 × 40 RGB probes with the preceding output and compares generated images with both real endpoints. [Spatial travel](travel.csv) fits the green channel of 768 repeatable locations in each of four quadrants to independently rendered samples spaced 1/64 of a refresh apart. We use the median of those four poses and compare consecutive positions. A step of 1 is the intended movement at 90 Hz. An image can change without advancing this pose.

| Arrivals in display ticks | Distinct images | Steps with no forward motion | Largest step |
|---|---:|---:|---:|
| 0 2 5 9 12 14 16 20 25 | 18/21 → 21/21 | 4/20 → 0/20 | 2.34 → 1.11 |
| 0 2 5 9 12 14 16 21 24 26 | 19/22 → 22/22 | 4/21 → 0/21 | 3.93 → 1.34 |

Counts start at tick 5, the arrival of the third real frame. The raw CSV includes startup, when both versions repeat. In the second case the smallest measured step in 1.0.1 was still 0.30. The retiming reduces the catch-up step without extending the prediction limit. Full progression on these short tests does **not** establish 100% hardware PACE.

In two additional local 1280 × 800 Freedoom sequences, sampling every second image and checking output slots 4–106, both versions returned 3 and 4 repeated or endpoint-copy slots respectively. The second sequence includes two rejected bridges. These exploratory inputs are outside the reproducible synthetic suite. They establish a limitation of the change. Neither version always finds a trustworthy turn.

## Longer scheduling check

[The scheduler-only test](schedule.cpp) feeds each version 5,400 refreshes after 90 startup ticks on a 90 Hz clock. It assumes a valid moving pair and timely GPU completion unless explicitly stated. These are counts of **requested holds**. It has no images, contention, display events or physical PACE reading.

| Source delivery | Holds in 1.0.0 | Holds in 1.0.1 |
|---|---:|---:|
| Fixed 45, 44, 40, 35, 30, 25, 24 or 20 FPS | 0 in each run | 0 in each run |
| Random intervals of 2–5 ticks, seed 3319 | 505 | 0 |
| 45 FPS with one incomplete CPU poll every 11 arrivals | 245 | 0 |
| One 6-tick gap per 31 arrivals, 2 ticks otherwise | 410 | 410 |

On the steady 45 FPS schedule each engine requested 2,700 real and 2,700 interpolated views, with no extrapolation. A 6-tick gap exceeds the supported range for a continuous pair. The engine drops history and has to prime it again.

## What changes on a late frame

A new real frame does not erase the distance already projected. With a two-tick display offset, let `n` be the length of the arriving interval in ticks. The nominal position at the last displayed tick was `n − 3` relative to the preceding real. The scheduler records the nominal projection distance `p` from its source displacement and projected fraction, in tenths of a tick. If it just projected a confirmed turn, it clamps the residual `r = p − (n − 3)` to ±1 tick. The corrected target positions are `n − 2 + 2r/3`, `n − 1 + r/3` and `n`. The real deadline is unchanged. This equalises the remaining nominal increments. Motion estimation, braking and Pulse can change the actual view.

On fast turns both real and synthetic outputs can use a symmetric five-tap directional filter. Its radius is `min(2.15, 0.087 v) × smoothstep(10, 26, v)` pixels for a local speed of `v` output pixels per refresh. The filtered image never enters the real history. Under late analysis, high GPU time or uneven display timing the compositor can suppress the filter. Exposure adds a real-frame pass where applicable.

The offline Mesa RADV/ACO compiler targeting `vangogh` used 80 VGPRs for warp variants 1–5, up from 48–56, and 32 VGPRs for the separate real exposure path. Static compiler limits fell from 18–20 to 12 subgroups per SIMD on those warp variants. There was no reported scratch or VGPR spilling. These are compiler statistics. They cannot establish actual GPU occupancy, cost in milliseconds or energy use.

Other limitations remain. During an abrupt stop, an arriving real frame can still correct a forecast made before the motion changed. Thin moving objects can break or briefly double where neither source gives a clean view. A fully hidden surface cannot be reconstructed from these inputs. The 90 Hz timebase is simulated. Each reference image is independently rendered. Real-time display and power on Steam Deck OLED require a separate hardware run.

## Where visibility information comes from

The [NVIDIA Streamline DLSS Frame Generation guide](https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS_G.md) documents depth and motion vectors as renderer inputs. [AMD FidelityFX disocclusion logic](https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/blob/main/Kits/FidelityFX/framegeneration/fsr3/include/gpu/frameinterpolation/ffx_frameinterpolation_disocclusion_mask.h) tests depth separation. Eclipse receives composited game images without those buffers. Agreement between nearby motion estimates and the consistency of the two projected patches are evidence of visibility, with no depth guarantee. A stationary foreground and the newly visible surface behind it can share one motion block. The test does not run DLSS or FSR.

## Reproduce from the source branch

Use a Linux system with Git, a C/C++17 toolchain, OpenMP, Cairo, Python 3, OpenCV and NumPy, FFmpeg with libx264 and drawtext, DejaVu Sans, Vulkan development files, glslangValidator, spirv-val and a Vulkan ICD. Run from the root of the GFG-Extreme **v1.0.1-Eclipse** tag. For a software replay, set VK_ICD_FILENAMES to the installed lvp ICD JSON. Allow about 7 GB of scratch space.

```bash
set -eu
unset KFG_REPLAY_PAD
D=$(mktemp -d)
git clone -q https://github.com/wavessevaw/GSF_Kedavra.git "$D/repo"
git -C "$D/repo" worktree add -q "$D/old" a6d12d3856d0fbb72f1493ea9bbffaa6083de375
git -C "$D/repo" checkout -q 330811c3798687acfc73af4a8d03584d01efeedd
curl -fLSs https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip -o "$D/control.zip"
echo "5cc421debd91f3da55e1b5ab41aab93428a287dde23e4c8073a4467a13cee102  $D/control.zip" | sha256sum -c -
unzip -q "$D/control.zip" -d "$D/old-zip"
bash "$D/repo/kedavra/predictive/compile2.sh" "$D/shaders"
bash tools/eclipse101/visual.sh "$D/old-zip/GFG-Eclipse/runtime/bin/gamescope" "$D/shaders" "$D/old/kedavra" "$D/repo/kedavra" "$D/replay"
ls "$D/replay/review"
for code in "$D/old/kedavra" "$D/repo/kedavra"; do
  c++ -std=c++17 -O2 -I"$code/gamescope/src/kfg" -I"$code/sched" docs/eclipse-1.0.1/schedule.cpp -o "$D/sim"
  "$D/sim"
done
```

[Local module sizes and hashes](shaders.json) identify the shaders used for these PNGs and the CSV. The [release test](https://github.com/wavessevaw/GFG-Extreme/actions/runs/51896980262) repeats the scene using the modules extracted from the compiled Gamescope executable and the exact 1.0.0 modules identified by hash. All six local shader hashes matched the packaged modules. Different compiler, Cairo and Vulkan versions may change pixel values. The checks compare both engines on the same host.

## Checking a physical Deck

Use a repeatable save, equal output resolution, 90 Hz and the same power limits, with no second frame limiter. Alternate versions and repeat the same pan, release and reversal at least three times. Include a stretch of normal play, a high-detail view, a slow camera and an abrupt stop. Compare REAL, confirmed output, repeat count, skipped refreshes and PACE. Keep the Steam overlay closed during the turn. Opening the panel briefly shows the last in-game reading.

The optional [monitor.py](monitor.py) reads only the existing Gamescope status counters. Run `python3 monitor.py --seconds 60` as the gaming user in the same session, from a terminal or SSH. The plugin needs no script for normal use. The tool prints aggregate counters and makes no system changes. Missing observations, counter resets and incomplete classifications are excluded and coverage is printed. Compare only equivalent windows with adequate coverage.

The panel uses matched DRM page flips. A good slot carries a classified new image, passes the sequence test and has an interval within ±25% of the refresh period. The denominator includes missed refreshes. Unknown presentations can temporarily suppress the reading. The detector samples generated images and cannot establish pixel-for-pixel uniqueness or perceptually even motion. At 120 FPS capture of a 90 Hz panel, four camera samples span about three refreshes. Repeated camera images alone cannot identify a missed presentation.

## Проверка на русском

В видео слева показан независимый эталон на каждом такте 90 Гц, в центре Eclipse 1.0.0, справа 1.0.1. Каждый поворот воспроизведён сначала в обычном темпе, затем с восьмикратным замедлением. Смотрите на тонкий провод, границу тента и фонарь. На древке и краю капюшона остаются ошибки. Сцена синтетическая. Эталон отрисован отдельно для каждого момента. Движок получал только реальные входные кадры с заданной частотой.

В таблице для каждой частоты приведены средняя ошибка яркости, величина кратковременного отклонения и доля пикселей с отклонением выше 32 уровней из 255. Это тест изображения на программном Vulkan. Он не устанавливает число видимых мерцаний в игре. Проверка 90 Гц на экране Steam Deck OLED, нагрузки, расхода энергии и задержки требует физического устройства.


Во второй таблице приведены два поворота с разными интервалами прихода реальных кадров. Слева в каждой паре значений результат 1.0.0, справа 1.0.1. После прихода третьего реального кадра проверены отличия изображений, остановки и максимальный шаг камеры. В худшем из двух сценариев максимальный шаг сократился с 3,93 до 1,34 обычного шага. Минимальный остался около 0,30. В двух дополнительных фрагментах Freedoom обе версии дали соответственно 3 и 4 повтора или копии на 103 такта. В конце ролика лес и ограда показаны с постоянным сдвигом эталона на один такт. Видно и смягчение листвы, и оставшиеся ошибки на тонких рейках.

**Проверка PACE на консоли.** Запустите тот же участок с одинаковым лимитом мощности, разрешением и частотой 90 Гц. Повторите поворот, остановку и разворот трижды, оставив меню Steam закрытым. Для подробной записи при желании запустите `python3 monitor.py --seconds 60` в той же сессии от имени игрового пользователя. Скрипт читает только счётчики Gamescope. В конце он показывает длительность подтверждённых интервалов. Пропуски и повторы снижают PACE. 100% за отрезок не доказывают идеального движения внутри каждого кадра.
