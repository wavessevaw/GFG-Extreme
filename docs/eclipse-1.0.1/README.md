# GFG Eclipse 1.0.1 · Camera turns

[Watch at normal speed and ⅛ speed](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4) · [Test source](../../tools/eclipse101) · [All measured slots](slots.csv)

Start with the lamp, the awning behind it and the cable above it. At 20 FPS input, the older generator breaks their contours into small pieces at a half phase. The new image keeps the shapes together more often. Look at the diagonal shaft in front of the stall and at the edge of the hood to see what the camera model still misses.

![Left to right, the independent reference, 1.0.0 and 1.0.1 at slot 18 with 20 FPS input](market.png)

[Exposed right border at 20 FPS](border.png) · [Shutters after reversal at 25 FPS](reversal.png) · [Cable at 45 FPS](wire.png)

## How to read the movie

Each column is a 416 × 676 crop at original pixel size. The full scene is 1280 × 800. Each of five segments plays at the original 90 Hz timebase and then eight times slower. The right edge appears at 45 FPS, the moving foreground at 30, the railing at 25 and two views of the same turn at 20. The camera stops and reverses in every segment. A player or display below 90 Hz can drop samples at normal speed. Use the lossless PNGs for colour and fine detail. The H.264 video is compressed.

The reference renderer casts a new set of rays for every 1/90 second, samples layered textures at four subpixel points, moves the foreground independently and draws a fixed aiming dot. The camera moves through a perspective projection. Source tick i arrives on ceil(90 i / input FPS). Only the sampled real images enter the two engines. Neither receives reference poses, depth, object masks or stick readings. Each replay uses the compositor scheduling code, real Vulkan compute pipelines and recorded decisions for real, carry, bridge, settle, projection and repeat slots. The video shows slots 16–68 after startup, including the end of the pan, the stop and the reversal. Both versions use the same presentation offset in this window. The reference column is aligned to the intended scene instant, one slot earlier at 45 FPS or two at the other rates.

## Image checks

The comparison uses software Vulkan on Mesa llvmpipe. It measures the reconstruction error of this specific input. It cannot determine Steam Deck frame time, physical presentation, input latency or perceived flicker in another game.

For each screen pixel, e is the difference of display-code luma (0.2126 R + 0.7152 G + 0.0722 B) between a replay and the time-aligned reference, in 8-bit levels. Pulse magnitude at t equals |e(t) − (e(t−1) + e(t+1))/2|. Subtracting the reference first removes the expected change as an edge passes a pixel. An abrupt pose error also counts. The 32-level cutoff is descriptive and has no perceptual calibration. Each row uses all 1,024,000 pixels on 51 consecutive interior slots, including real frames and holds. Read each cell as 1.0.0 → 1.0.1.

| Input FPS | Mean absolute luma error | Mean pulse magnitude | Pixels above 32 per slot |
|---|---:|---:|---:|
| 20 | 15.46 → 7.30 | 22.29 → 11.34 | 25.27% → 11.15% |
| 25 | 10.75 → 4.96 | 17.25 → 8.32 | 19.37% → 7.52% |
| 30 | 6.41 → 4.47 | 10.77 → 7.57 | 11.14% → 6.69% |
| 45 | 4.50 → 3.06 | 8.68 → 5.82 | 8.31% → 4.88% |

Two real limitations remain. During an abrupt stop, an arriving real frame can still correct a forecast made before the motion changed. Thin moving objects can break or briefly double where neither source gives a clean view. A fully hidden surface cannot be reconstructed from these inputs. The 90 Hz timebase is simulated. Each reference image is independently rendered. Real-time display and power on Steam Deck OLED require a separate hardware run.

## Reproduce from the source branch

Use a Linux system with Git, a C/C++17 toolchain, OpenMP, Cairo, Python 3 and NumPy, FFmpeg with libx264 and drawtext, DejaVu Sans, Vulkan development files, glslangValidator, spirv-val and a Vulkan ICD. Run from the root of the GFG-Extreme **v1.0.1-Eclipse** tag. For a software replay, set VK_ICD_FILENAMES to the installed lvp ICD JSON. Allow about 5 GB of scratch space.

```bash
set -eu
unset KFG_REPLAY_PAD
D=$(mktemp -d)
git clone -q https://github.com/wavessevaw/GSF_Kedavra.git "$D/repo"
git -C "$D/repo" worktree add -q "$D/old" a6d12d3856d0fbb72f1493ea9bbffaa6083de375
git -C "$D/repo" checkout -q cd775c73d47086a48a8105a57a98c9fa405b4ce9
curl -fLSs https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip -o "$D/control.zip"
echo "5cc421debd91f3da55e1b5ab41aab93428a287dde23e4c8073a4467a13cee102  $D/control.zip" | sha256sum -c -
unzip -q "$D/control.zip" -d "$D/old-zip"
bash "$D/repo/kedavra/predictive/compile2.sh" "$D/shaders"
bash tools/eclipse101/visual.sh "$D/old-zip/GFG-Eclipse/runtime/bin/gamescope" "$D/shaders" "$D/old/kedavra" "$D/repo/kedavra" "$D/replay"
ls "$D/replay/review"
```

[Local module sizes and hashes](shaders.json) identify the shaders used for these PNGs and the CSV. The release workflow repeats the scene using the modules extracted from the compiled Gamescope executable and the exact 1.0.0 modules identified by hash. Different compiler, Cairo and Vulkan versions may change pixel values. The checks compare both engines on the same host.

## Проверка на русском

В видео слева показан независимый эталон на каждом такте 90 Гц, в центре Eclipse 1.0.0, справа 1.0.1. Каждый поворот воспроизведён сначала в обычном темпе, затем с восьмикратным замедлением. Смотрите на тонкий провод, границу тента и фонарь. На древке и краю капюшона остаются ошибки. Сцена синтетическая. Эталон отрисован отдельно для каждого момента. Движок получал только реальные входные кадры с заданной частотой.

В таблице для каждой частоты приведены средняя ошибка яркости, величина кратковременного отклонения и доля пикселей с отклонением выше 32 уровней из 255. Это тест изображения на программном Vulkan. Он не устанавливает число видимых мерцаний в игре. Проверка 90 Гц на экране Steam Deck OLED, нагрузки, расхода энергии и задержки требует физического устройства.
