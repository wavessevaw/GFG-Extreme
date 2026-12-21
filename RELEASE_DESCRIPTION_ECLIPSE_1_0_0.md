![GFG Eclipse 1.0.0 · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/editions/eclipse-cover.png)

[**Download GFG Eclipse 1.0.0 for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/SHA256SUMS.txt) · [Compare editions](https://github.com/wavessevaw/GFG-Extreme#editions) · [Русский](https://github.com/wavessevaw/GFG-Extreme/blob/main/README.ru.md#gfg-eclipse)

## Predictive frame generation for Steam Deck OLED

At 90 Hz, the display is ready for another image every **11.1 ms**. When the game delivers 45 frames per second, interpolation can fill the gap. But what happens when you are halfway through a camera turn and the next game frame is late?

**GFG Eclipse 1.0.0** brings predictive frame generation to Gamescope. **Kedavra Predictive Fusion** can carry that turn forward for the next refresh. Let go of the stick and **Kedavra Pulse** can shorten the prediction to keep the camera from drifting past your aim.

## Kedavra Predictive Fusion

![Two real game frames support both an intermediate view and a short forward projection](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/frames.en.svg)

- **Interpolate between real frames.** At a steady 45 → 90 cadence, interpolation normally fills every gap. Kedavra checks motion against both images and refines the intermediate view as the new analysis becomes available.
- **Project beyond the latest frame.** If the next refresh arrives first, Eclipse can extend motion from the last fully analysed pair. Every prediction starts from real game images.
- **Return to the game.** New frames take priority as references. Checks for cuts, unreliable motion and GPU pressure let the compositor hold a frame when prediction would be unsafe.

### Kedavra Pulse · Right-stick camera timing

Pulse compares the right stick with camera motion measured on screen, including diagonal turns. The first reliable pair can establish a match. Changes in speed can retime an interpolated view. Stops and reversals can shorten a projection to limit overshoot.

Pulse runs automatically. **Matched pairs** shows when the image and stick agree. **Timing corrections** shows when the engine acts on that information. With no suitable controller signal, Eclipse continues from image motion alone.

### Built for motion

- **Camera turns** · The engine checks motion across all four quadrants and recalculates changes in speed after refining the turn.
- **Character outlines** · At a moving silhouette, Kedavra tests candidate paths against both game images to reduce background bleed and ghosting. Stationary details such as an aiming dot get separate checks.
- **Frame pacing** · When real frames arrive more slowly for several intervals, the scheduler can spend one extra refresh on interpolation. At 90 Hz the trade-off is **11.1 ms** of additional presentation offset.
- **Live feedback** · The violet ring distinguishes output FPS from REAL. Interpolation and Extrapolation light up for recent scheduling decisions. The automatic in-game HUD counts confirmed new presentations separately from repeats.

## Which GFG fits your game?

| Edition | Frame generation | Power and controls |
|---|---|---|
| **Eclipse 1.0.0** | Interpolation + short extrapolation, automatic Pulse | One tile. SteamOS controls TDP and clocks. |
| [Extreme Lite 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) | Interpolation with adaptive source targets | Four modes and Governor for automatic TDP control. |
| [Extreme Pro 4.1.1](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.1-Pro) | Interpolation, optional Boost 2.0, Super Resolution, Focus and Blade | Four modes, Governor, resource controls and in-game benchmark. |

Eclipse is a standalone Decky plugin. **GSF Kedavra** uses Vulkan Compute inside Gamescope. It requires no game patches, per-game launch commands or Lossless Scaling.

## Install on Steam Deck

1. Close the game. If switching from Lite, Pro or standalone Kedavra, disable the previous generator, let its limits restore, uninstall it and reboot. The engines share a Gamescope path.
2. Select **Decky → Settings → Developer → Install Plugin from ZIP** and choose **GFG-Eclipse-1.0.0.zip** without extracting it.
3. Open **GFG Eclipse**. Choose **Install engine**, **Update engine** or **Replace engine** as prompted, then **Reboot now**.
4. Set 90 Hz in SteamOS, check for extra FPS or TDP limits, and use gamepad camera control on the right stick. Start with an offline game without anti-cheat. The **Eclipse** tile toggles generation. **Disable generation** means it is running.

To return to stock, disable generation, remove Eclipse through Decky and reboot.

**Performance note** · Forward prediction is experimental. At 90 Hz, Eclipse caps the source at 45 FPS. Actual output depends on the game and available GPU time. At 20–25 real FPS, abrupt turns, new scenery and transparency can still produce artifacts or repeats. Software Vulkan checks cover reconstruction and scheduling. Sustained 90 FPS, input latency and battery life require on-device measurements.

[Original panel · demo data](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/editions/eclipse.png) · [Frame timing and Pulse](https://github.com/wavessevaw/GFG-Extreme#gfg-eclipse) · [Plugin source](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.0-Eclipse) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/a6d12d3856d0fbb72f1493ea9bbffaa6083de375/kedavra)

---

<details>
<summary><strong>Русская версия · GFG Eclipse 1.0.0</strong></summary>

## Предиктивная генерация кадров для Steam Deck OLED

На 90 Гц экран готов показать новое изображение каждые **11,1 мс**. При стабильных 45 FPS между кадрами игры хватает места для одного промежуточного. Что происходит, если вы поворачиваете камеру, а следующий кадр задерживается?

**GFG Eclipse 1.0.0** добавляет предиктивную генерацию кадров в Gamescope. **Kedavra Predictive Fusion** может продолжить поворот до следующего обновления экрана. Отпустите стик, и **Kedavra Pulse** сможет сократить прогноз, чтобы камера по инерции не проскочила мимо цели.

### Kedavra Predictive Fusion

![Два реальных кадра позволяют восстановить промежуточный кадр и построить короткий прогноз](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/diagrams/frames.ru.svg)

- **Интерполяция.** При стабильном ритме 45 → 90 обычно достаточно одной интерполяции. Kedavra проверяет движение по двум изображениям и уточняет промежуточное положение по мере готовности анализа.
- **Экстраполяция.** Если дисплей готов раньше игры, Eclipse может продлить движение по последней обработанной паре. Каждый прогноз опирается на реальные кадры игры.
- **Возврат к реальному движению.** Новые кадры получают приоритет как источник данных. При смене сцены, сомнительном движении или перегрузке GPU композитор может повторить кадр.

### Kedavra Pulse · Поворот камеры по правому стику

Pulse сверяет направление стика с движением камеры на экране, включая диагонали. Для первого совпадения может хватить одной достоверной пары. Изменение скорости помогает уточнить момент интерполяции. При остановке или смене направления Pulse может сократить прогноз, чтобы камера меньше уходила по инерции.

Pulse работает автоматически. **Matched pairs** показывает, сколько раз картинка и стик совпали по направлению. **Timing corrections** считает решения о коррекции. Без подходящего сигнала геймпада Eclipse продолжает работать по изображению.

### В движении

- **Повороты камеры** · Движок проверяет движение в четырёх четвертях кадра и пересчитывает изменение скорости после уточнения поворота.
- **Контуры персонажа** · Kedavra проверяет возможные траектории по обеим картинкам, чтобы уменьшить смешивание с фоном и шлейфы. Для неподвижных деталей и точки прицела предусмотрены отдельные проверки.
- **Ритм показа** · Если игра несколько интервалов подряд отдаёт кадры реже, планировщик может выделить дополнительный такт на интерполяцию. При 90 Гц это увеличивает сдвиг показа на **11,1 мс**.
- **Показатели** · Фиолетовое кольцо разделяет итоговый FPS и исходный REAL. Индикаторы Interpolation и Extrapolation показывают недавние решения планировщика. Игровой HUD работает автоматически. Повторные показы не прибавляют FPS.

### Как выбрать GFG

| Редакция | Генерация | Питание и управление |
|---|---|---|
| **Eclipse 1.0.0** | Интерполяция, короткий прогноз, автоматический Pulse | Одна плитка. TDP и частотами управляет SteamOS. |
| [Extreme Lite 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) | Интерполяция с адаптивной базовой частотой | Четыре режима и Governor для управления TDP. |
| [Extreme Pro 4.1.1](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.1-Pro) | Интерполяция, опциональный Boost 2.0, Super Resolution, Focus и Blade | Четыре режима, Governor, управление ресурсами и игровой бенчмарк. |

Eclipse — самостоятельный плагин Decky. Движок **GSF Kedavra** работает внутри Gamescope на Vulkan Compute. Для генерации не требуются модификации игр, отдельные параметры запуска и Lossless Scaling.

### Установка

1. Закройте игру. При переходе с Lite, Pro или отдельного Kedavra выключите прежнюю генерацию, дождитесь возврата лимитов, удалите плагин и перезагрузитесь. Движки используют один путь Gamescope.
2. Откройте **Decky → Settings → Developer → Install Plugin from ZIP** и выберите **GFG-Eclipse-1.0.0.zip** без распаковки.
3. В **GFG Eclipse** нажмите **Install engine**, **Update engine** или **Replace engine**, затем **Reboot now**.
4. Установите 90 Гц в SteamOS, проверьте дополнительные ограничения FPS и TDP. Назначьте обзор на правый стик геймпада. Начните с одиночной игры без античита. Плитка **Eclipse** переключает генерацию. **Disable generation** означает, что генерация включена.

Для возврата к штатной системе выключите генерацию, удалите Eclipse в Decky и перезагрузитесь.

**Производительность** · Экстраполяция остаётся экспериментальной. На 90 Гц Eclipse ограничивает частоту игры до 45 FPS. Вывод зависит от игры и доступного времени GPU. При 20–25 реальных FPS на резких поворотах, открывающемся фоне и прозрачных объектах ещё возможны артефакты и повторы. Проверки на программном Vulkan охватывают реконструкцию и планирование. Стабильность 90 FPS, задержку управления и автономность нужно измерять на консоли.

[Скачать ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip) · [Панель с демоданными](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/5141a9fb8b535778df2950d008a7a9f6bc95c0c7/docs/img/editions/eclipse.png) · [Подробное руководство](https://github.com/wavessevaw/GFG-Extreme/blob/main/README.ru.md#gfg-eclipse)

</details>
