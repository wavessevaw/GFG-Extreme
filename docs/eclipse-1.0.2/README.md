# Eclipse 1.0.2 · Camera motion and timing

[Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip) · [Slow motion](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) · [Русский](#русский) · [Replay code](../../tools/eclipse102) · [Engine](https://github.com/wavessevaw/GSF_Kedavra/tree/2eb39fe5b29e5dd2c49a7fecbe0425544eb0205e/kedavra)

The benchmark asks whether each new picture advances by the expected distance and how closely it matches the corresponding independent reference. The display grid is simulated. The scheduler and shaders run on the test host. There is no physical display, gamepad, battery or Steam Deck GPU in these measurements.

## Inspect the images

[Fabric and fence](detail.png) · [Sight and foreground](sight.png) · [30 → 60](lcd.png) · [Late projection](arrival.png) · [LCD recovery](recovery.png) · [Reversal at 25 FPS](reverse.png) · [Fine detail at 20 FPS](edge.png)

![Steady 45 to 90. Reference, Pro, Lite, previous Eclipse and Eclipse 1.0.2.](detail.png)

**Read each column vertically.** The top labels identify the renderer. The bottom labels identify the source, midpoint, interpolation, projection or repeat. Numbers at the right are display slot indices. In the irregular examples the offset is the scheduler's displacement in display slots. The reference keeps a fixed offset of one, or two in the 20 and 25 FPS clips. Watch for both a change of position and a change of sharpness. An offset difference can move the entire scene relative to the reference column.

The movie plays every tested slot once at 15 slots/s, 6× slower for 90 Hz and 4× for 60 Hz. The crops are at original pixel scale. Use the lossless PNGs for colour and edge inspection. H.264 playback adds chroma subsampling and compression.

## What was measured

The market renderer makes independent 1280 × 800 RGBA8 images. The camera pans at 0.012 rad/slot on the 90 Hz grid and 0.018 rad/slot on the 60 Hz grid, stops and reverses. Fencing, a separately moving silhouette, a reticle, cables, repeated fabric and lanterns stress ambiguity. The two grids use the same angular speed, with the stop at the same slot number. The solver receives only the chosen real frames. No motion labels, depth, withheld views or synthetic feedback are supplied.

For the steady comparison, Pro 4.1.1 and Lite 4.1.2 run their published native-resolution ×2 shaders and plans on even input frames. Each receives ideal source/midpoint delivery. Both produce the same scores at this setting. Governor, Boost, scaling and filters are outside the comparison. Eclipse 1.0.1 and 1.0.2 use their own presentation decisions, including holds and the exposure applied to real presentations. The regular clip uses 66 measured slots at 90 Hz and 42 at 60 Hz, beginning at slot 5. The late-input test uses slots 5–46. The 20 and 25 FPS tests use slots 16–68 and 16–69 after motion history has filled. Short warm-up intervals are excluded from image statistics.

[Per-slot values](turns.csv) · [Summary](turns-summary.csv) · [Background travel](motion.csv) · [GPU policy comparison](turns-budget-summary.csv)

| Test | Pro 4.1.1 | Lite 4.1.2 | Eclipse 1.0.1 | Eclipse 1.0.2 |
|---|---:|---:|---:|---:|
| 45 → 90 | 2.98 / 5.97 | 2.98 / 5.97 | 2.92 / 5.84 | 2.41 / 4.82 |
| 30 → 60 | 3.52 / 7.07 | 3.52 / 7.07 | 3.20 / 6.42 | 2.62 / 5.23 |
| Irregular → 90 | — | — | 6.22 / 11.26 | 5.47 / 9.77 |
| Irregular → 60 | — | — | 9.46 / 16.45 | 5.98 / 10.77 |
| 20 → 90 | — | — | 7.27 / 12.26 | 7.11 / 12.02 |
| 25 → 90 | — | — | 5.16 / 9.22 | 4.86 / 8.66 |

Each cell gives **mean absolute luma error / temporal luma error**. Let e(t) be the displayed 8-bit OpenCV grayscale value minus the independently rendered value for t minus the selected delay. We average |e(t)| and |e(t) − e(t−1)| over pixels and slots. Both favour smaller errors. Alignment removes the chosen scheduler delay from the error calculation. It cannot measure end-to-end latency. The CSV also records the percentage of errors above 30, the ratio of Laplacian variance to the reference, byte-identical repeats and projected slots. Reduced variance can indicate softness. Increased variance can also indicate noise. At 45 → 90 the variance ratios are 0.874 for Pro and Lite, 0.903 for Eclipse 1.0.1 and 0.869 for 1.0.2. Some fine edges remain softer. In the [LCD crop](lcd.png), the pattern on the awning is clearer with Eclipse, while the thin diagonal shaft across the character is more continuous in Pro and Lite.

### Camera travel independent of the FPS counter

The [tracker](../../tools/eclipse102/motion.py) follows corners in the upper 265 rows of actual output, above the character. It uses forward and backward pyramidal Lucas–Kanade tracking, rejects returns more than 0.7 pixels away and requires 40 tracks. Horizontal coordinates become angles through atan((x − 639.5) / 772). The median angular step divided by the intended step gives 1 for a uniform pan. The fit has no initial motion hint. Unlike the error metric, it includes the effect of changes in presentation delay.

On the first 30 steps of steady movement after warm-up (6–35), the root mean square deviation from 1 was 0.0017 for Pro and Lite and 0.0009 for Eclipse 1.0.2 at 90 Hz. At 60 Hz the values were 0.0018 and 0.0006. These differences are small. The independent references themselves measured 0.0007 and 0.0004. The irregular case is more informative.

| Late sources | Eclipse 1.0.1 step range | Eclipse 1.0.2 step range | RMS deviation, old → new | Exact repeats in 42 slots |
|---|---:|---:|---:|---:|
| 90 Hz | 0.00–1.99 | 0.66–1.15 | 0.277 → 0.124 | 1 → 0 |
| 60 Hz | −0.30–2.33 | 0.66–1.15 | 0.593 → 0.125 | 4 → 0 |

A near-zero or negative estimate can mean stationary, conflicting or reversed texture. Inspect the corresponding pixels. A median step cannot detect every moving character or flickering wire. A regular 20 or 25 FPS input still has substantial local errors even when the background travels uniformly. At 25 FPS the step RMS was slightly worse, 0.0021 → 0.0023, despite lower luma error.

![Second projected slot on a delayed 90 Hz turn](arrival.png)

A completed two-slot pair permits at most half a displacement on the first extended projection. Reaching 85% on the next requires another completed real pair with consistent speed and lens coefficients. On a two-to-four-slot change, reaching 1.7 slots leaves 2.3 to cover. Splitting that distance over two presentations gives 1.15 per step. A transition to two slots of buffering may instead distribute a one-slot change over three presentations. Repeated delays can cost one additional refresh, 11.1 ms at 90 Hz or 16.7 ms at 60 Hz.

## Pulse

The reader uses completed axis reports with monotonic timestamps where available. It can preserve a release and a new movement between display updates. It reads no game memory, takes no exclusive control and writes no raw input log. Trigger transitions block timing hints for 180 ms. Two consistent directional matches and a supported camera turn allow an early release or reversal to shorten an eligible projection at a one-slot offset after a two-slot source interval. A buffered picture uses the historical interval instead. Once the relation is measurable, the estimator uses input lag and gain. The shader still tests whether the motion belongs to the camera. A forecast cannot correct the actual game state.

[Input experiment](edge.py) · [Results](edge.csv)

We withheld the next real frame until slot 9. A held synthetic right stick returned to neutral at slot 6, 7, 8 or 9. In the first three runs the hint shortened the slot-8 projection horizon by 38%. The slot-9 release had no influence on slot 8. **This is a change in predicted displacement. It is not a reduction in input latency by 38%.** The same decision can help or hurt. Against an immediate-stop reference the luma error changed from 30.66 to 27.28. Against a continued pan it changed from 7.30 to 24.24. Both counterfactuals have identical available images. Inertia, unusual controls or delayed camera movement can therefore cause a premature slowdown. The test isolates that prediction before display-only filtering of real sources. It does not time the controller.

## Cost and recorded scenes

The replay can permit or forbid extra work. In the real engine the initial decision requires positive GPU timestamps, a healthy queue and combined prior flow and warp cost below 22.5% of a display period. Once the analysis has moved into the presentation, its combined time must stay below 27%. An over-budget result disables that option for 90 scheduler updates. Other pressure and turn checks still apply. The test uses an explicit headroom flag to exercise the route independently of CPU execution speed.

At steady ×2 outside a confirmed turn the incoming real pair can provide a bidirectional field with two repair passes before presentation. The work reuses the existing pair storage. Confirmed turns use the camera path. The full presentation filter now uses three directional samples per affected pixel instead of five. A local offline Mesa ACO compilation targeting Vangogh reported 240 → 224 instructions, 12 → 10 vector memory instructions and 32 → 24 VGPRs for the real exposure variant. The long reconstruction variant grew from 6,714 to 6,903 instructions with 80 VGPRs in both. These static counts cannot establish a frame-time gain.

[Recorded frame scores](recordings.csv) · [Summary](recordings-summary.csv) · [Fallback comparison](recordings-budget-summary.csv) · [Per-slot fallback data](recordings-budget.csv) · [Market fallback data](turns-budget.csv)

Two local Freedoom recordings contain 107 RGBA8 frames each. We submitted every second frame, withheld the odd frames and scored slots 5–106, including the displayed real images. No physical 90 Hz recording rate is assumed. The files are outside the synthetic suite and are identified below for provenance. They are exploratory evidence, with no inference about game FPS.

| Recording | Pro and Lite | Eclipse 1.0.1 | Eclipse 1.0.2 with headroom | Eclipse 1.0.2 fallback |
|---|---:|---:|---:|---:|
| A | 2.99 / 6.00 | 3.78 / 7.56 | 2.96 / 5.95 | 3.76 / 7.52 |
| B | 1.90 / 3.80 | 2.74 / 5.48 | 1.91 / 3.84 | 2.74 / 5.46 |

With available time the current-pair path was used 48 and 51 times respectively. On the second clip Pro and Lite retained a small advantage. With the optional work disabled, both recordings were less accurate than Pro and Lite. On the synthetic steady pan the fallback's temporal error was 5.63 at 90 Hz and 6.45 at 60 Hz. The latter is slightly above 6.42 in Eclipse 1.0.1. Testing both policies bounds the two choices on these inputs, with no claim about how often either will run on hardware.

- A · play90.raw · SHA-256 `aff7bfbb607c5122714f4247ffc0aa14f52db200a08652f797d5cc2b58f8acc5`
- B · playB90.raw · SHA-256 `d0fb14e861155a6bb75b5cb9f373a8fb6f17b014ae4529f3f0ab12109a4e59be`

## Reproduction and hardware checks

From the [release source](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse), run `bash docs/eclipse-1.0.2/reproduce.sh` as a regular user. The [script](reproduce.sh) creates a temporary work directory, fetches four exact engine revisions and the official archives, verifies shader digests and runs the test programs. It does not install or launch the packaged Gamescope. Allow 10 GB of free space. On Ubuntu 24.04 the tools include git, curl, unzip, build-essential, libcairo2, libvulkan-dev, mesa-vulkan-drivers, python3-numpy, python3-opencv, python3-pil, fonts-dejavu-core and ffmpeg. Results stay under the printed work path. The two local game recordings are optional and excluded from this script.

The [visual job](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52020679433) built the comparison movie and verified both timing policies against the [pinned runtime](https://github.com/wavessevaw/GFG-Extreme/actions/runs/52020266358). The [shader manifest](shaders.json) lists byte lengths and SHA-256 values. The CSVs and stills here come from a separate local run of those shader binaries. Small numerical differences are possible across Mesa, Cairo and OpenCV versions.

For a real Deck comparison, keep the same SteamOS version, scene, native 1280 × 800 resolution, refresh, thermal state, power limit and Steam Input mapping. Change only one edition at a time and reboot after switching engines. Use a game without anti-cheat. First record a native reference, then one minute each of steady motion, fast reversal, aiming and a GPU-heavy route. Alternate the order across repeats. Compare matching REAL rates and document differences in Governor or optional effects. Include the power cost of the entire session.

Check the right-stick status, REAL, output and PACE separately. The default status file is `$XDG_RUNTIME_DIR/kedavra-status.json`. Look at differences in `predict_current_pair`, `predict_project`, `pulse_turns`, `input_braked`, `input_retimed`, `predict_pressure` and the current `predict_delay_slots`. These are decisions or state. Only confirmed flips establish presentation. Use high-speed video with a visible input cue to measure stick-to-screen latency. Look for an alternating pause/jump even with high PACE. Software replay has no physical vblank, thermal throttling or game contention.

## Русский

Проверка устроена так, чтобы различать качество изображения, движение фона и фактическую частоту показа. Независимый рендерер строит рынок в разрешении 1280 × 800. В генератор передаются только выбранные реальные изображения. Остальные служат эталоном. На обычном ×2 Pro 4.1.1 и Lite 4.1.2 получают идеальную последовательность реальных кадров и середин с их штатными шейдерами. Для Eclipse воспроизводятся решения планировщика. В тесте с опозданиями сравниваются две официальные версии Eclipse.

- В [таблице](turns-summary.csv) mae означает среднюю абсолютную ошибку яркости, delta_error — среднее изменение ошибки между соседними показами. Чем меньше, тем лучше. Показанное изображение сравнивается с эталоном за соответствующий момент с учётом сдвига планировщика. Это не измерение задержки.
- [Траектория фона](motion.csv) рассчитывается по видимым углам в верхних 265 строках. Используются прямое и обратное отслеживание и медиана углового смещения. При ровном повороте шаг равен единице. Учитываются и изменения задержки. В двух тестах с опозданиями при 60 и 90 Гц самый большой шаг у 1.0.2 составил около 1,15. На 42 показах каждого теста после прогрева не было точных повторов. В игре повторы возможны.
- В [ролике](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) показаны все такты выбранных отрезков. Offset обозначает сдвиг в тактах, у эталона он постоянный. Сравните [опоздание](arrival.png), [восстановление на LCD](recovery.png), [прицел](sight.png) и [границы при 20 FPS](edge.png). На [кадре LCD](lcd.png) у Eclipse лучше читаются полосы тента, а у Pro и Lite целее тонкая диагональная линия рядом с персонажем. При 25 FPS ошибка яркости стала меньше, а колебание шага немного выросло.
- [Проверка стика](edge.csv) показывает, что отпускание может изменить первый прогноз на том же такте. В проверенном случае горизонт прогноза сократился на 38%. Это величина коррекции движения, а задержка управления на устройстве ещё не измерена. Если камера мгновенно останавливается, ошибка падает с 30,66 до 27,28. Если камера продолжает движение по инерции, ошибка растёт с 7,30 до 24,24. При дополнительной буферизации применяется ввод за более ранний момент.
- На двух локальных [записях Freedoom](recordings-summary.csv) с запасом времени GPU результат близок к Pro и Lite. На второй записи обе редакции слегка впереди. [Без дополнительного расчёта](recordings-budget-summary.csv) Eclipse на обеих записях уступает им. Эта проверка не воспроизводит GPU Steam Deck. Дополнительная обработка зависит от реального времени GPU. При 20–25 FPS, резких разворотах и появлении новых объектов возможны ошибки.
- Для воспроизведения синтетической части запустите `bash docs/eclipse-1.0.2/reproduce.sh` из исходников релиза на рабочей станции Linux. Список зависимостей приведён выше. Скрипт не устанавливает движок. Аппаратное сравнение требует одинаковых условий на устройстве и записи реакции экрана на стик. Следите отдельно за REAL, выходными FPS, PACE и положением объектов при повороте.
