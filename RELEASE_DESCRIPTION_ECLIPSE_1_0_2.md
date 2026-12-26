![GFG Eclipse 1.0.2 · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.2-Eclipse/docs/eclipse-1.0.2/eclipse-cover.png)

[**Download Eclipse 1.0.2 for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/SHA256SUMS.txt) · [Watch the comparison](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) · [Русский](#русский)

## A smoother turn when the game misses a beat

Watch the lamp as it passes the striped awning. The game has missed another refresh. Eclipse 1.0.1 holds the last view in the middle panel. On the right, **Eclipse 1.0.2** continues the turn using two consecutive measurements of camera motion. The next real frame anchors the return to interpolation.

![The same late arrival. Reference, Eclipse 1.0.1 and Eclipse 1.0.2, left to right.](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.2-Eclipse/docs/eclipse-1.0.2/arrival.png)

**Steam Deck LCD · 30 → 60** &nbsp; / &nbsp; **Steam Deck OLED · 45 → 90**

Choose the refresh rate in SteamOS and enable Eclipse. The source cap follows the display at half refresh. Pulse and the HUD run automatically. SteamOS retains power control.

### What changed since Eclipse 1.0.1

- **Two-step extrapolation.** A second projection after a regular ×2 pair requires agreement on camera velocity and perspective. Both steps use real images. The scheduler accounts for the motion already shown so the next arrival can correct the view gradually.
- **Kedavra Pulse.** The input reader can distinguish a release and a new movement between display updates. After two matching pairs a release or reversal can shorten the first projection. Buffered views use input aligned to their own time. Pulse never generates camera motion from stick position alone.
- **A fresh motion estimate.** At steady ×2 outside confirmed turns, Kedavra can analyse both directions of the latest pair before displaying the midpoint, then repair local disagreements twice. Measured GPU time controls this path. When time is tight, the engine can check previous motion against the incoming image instead.
- **Clearer edges.** Checks across all four quadrants help keep striped surfaces on the camera path when frame spacing changes. A neighbourhood test separates a fixed sight from repeating colour. The speed-dependent shutter uses three samples per affected pixel instead of five and now accounts for the LCD refresh interval.
- **Engine upgrades.** Decky recognises 1.0.0 and 1.0.1 as earlier Eclipse engines. LCD and OLED use the same ZIP.

### What the comparison shows

The [slow-motion video](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) includes the independent reference, **Pro 4.1.1**, **Lite 4.1.2**, **Eclipse 1.0.1** and **1.0.2** at steady ×2. The variable-input sections compare the two Eclipse releases. At 15 display slots per second you can follow every change of direction.

| Test at 1280 × 800 | Pro 4.1.1 | Lite 4.1.2 | Eclipse 1.0.1 | Eclipse 1.0.2 |
|---|---:|---:|---:|---:|
| Temporal luma error, 45 → 90 | 5.97 | 5.97 | 5.84 | **4.82** |
| Temporal luma error, 30 → 60 | 7.07 | 7.07 | 6.42 | **5.23** |
| Largest step during an uneven 90 Hz pan | — | — | 1.99× | **1.15×** |
| Largest step during an uneven 60 Hz pan | — | — | 2.33× | **1.15×** |

Software Vulkan replay of one synthetic scene with GPU headroom available to the scheduler. Temporal error measures the frame-to-frame change in reconstruction error. Lower is better. A uniform turn advances 1× per slot. The two additional Freedoom recordings put Eclipse close to Pro and Lite, slightly ahead on one and slightly behind on the other. The less expensive path can lose detail. [Images, per-slot data and methodology](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse/docs/eclipse-1.0.2)

**Limits.** Real Steam Deck FPS, stick-to-screen latency, power use and PACE require on-device measurements. Repeated late arrivals can add one refresh of buffering, 11.1 ms at 90 Hz or 16.7 ms at 60 Hz. At 20–25 real FPS, thin lines, newly revealed surfaces and sudden reversals can still shimmer or smear. The engine can hold a frame when motion is uncertain.

### Install or update

1. Close the game. If switching from Pro, Lite or standalone Kedavra, disable and remove it first, then reboot. Only one edition should control Gamescope.
2. Install **GFG-Eclipse-1.0.2.zip** through Decky → Settings → Developer → **Install Plugin from ZIP**. You can install over Eclipse 1.0.0 or 1.0.1.
3. Open Eclipse and choose **Update engine** or **Install engine**, then **Reboot now**. Updating only the panel leaves the previous engine in place.
4. Select 60 Hz on LCD or 90 Hz on OLED. Check for an extra frame limiter. Start with an offline game without anti-cheat and a gamepad camera mapping. Tap **Eclipse**.

To revert, disable generation, uninstall Eclipse in Decky and reboot. Install the [previous release](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v1.0.1-Eclipse) and its engine if needed.

---

## Русский

**[Скачать Eclipse 1.0.2 для Decky](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/GFG-Eclipse-1.0.2.zip)** · [Сравнение в движении](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.2-Eclipse/Eclipse-1.0.2-turns.mp4) · [Данные и методика](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.2-Eclipse/docs/eclipse-1.0.2)

### Плавный поворот при опоздании кадра

На картинке выше следите за фонарём и полосами тента. Слева эталон. В центре Eclipse 1.0.1 повторяет предыдущий кадр. Справа **Eclipse 1.0.2** продолжает поворот по двум измерениям движения камеры. Когда игра отдаёт следующий кадр, движок возвращается к интерполяции с учётом уже показанного движения.

**Steam Deck LCD · 30 → 60** &nbsp; / &nbsp; **Steam Deck OLED · 45 → 90**

Выберите частоту в SteamOS и включите Eclipse. Плагин устанавливает лимит игры на половине частоты экрана. Pulse и HUD работают автоматически. За питание отвечает SteamOS.

### Что изменилось с Eclipse 1.0.1

- **Два шага экстраполяции.** После обычной пары ×2 второй прогноз возможен, когда две пары подтверждают скорость поворота и изменение перспективы. Оба прогноза строятся от реальных кадров. Остаток движения планировщик распределяет до следующего реального положения.
- **Kedavra Pulse.** Движок различает отпускание и повторное движение стика между обновлениями экрана. После двух совпадений направления отпускание или разворот может укоротить уже первый прогноз. При буферизации Pulse учитывает ввод за соответствующий момент. Одного отклонения стика для перемещения изображения недостаточно.
- **Анализ свежей пары.** При ровном ×2 вне подтверждённого поворота движок может рассчитать движение в обе стороны и дважды уточнить спорные участки до показа промежуточного кадра. Решение зависит от времени GPU. При нехватке времени доступна проверка предыдущего движения по новой картинке.
- **Контуры и текстуры.** Проверка четырёх областей экрана помогает удержать полосатый фон на траектории камеры при изменении интервала между кадрами. Соседние пиксели помогают отличать неподвижный прицел от повторяющегося цвета. Направленное размытие учитывает частоту LCD и использует три выборки на обрабатываемый пиксель вместо пяти.
- **Обновление.** Decky распознаёт движки Eclipse 1.0.0 и 1.0.1 при обновлении. Для LCD и OLED используется один архив.

### Результаты

В таблице выше показано, как меняется ошибка яркости между соседними кадрами. Чем меньше значение, тем стабильнее реконструкция. В сцене с поворотом при 45 → 90 у Pro 4.1.1 и Lite 4.1.2 получилось 5,97, у Eclipse 1.0.1 — 5,84, у 1.0.2 — **4,82**. При 30 → 60 значения составили 7,07, 6,42 и **5,23** соответственно.

При неравномерной подаче самый большой шаг камеры относительно обычного уменьшился с 1,99 до **1,15** при 90 Гц и с 2,33 до **1,15** при 60 Гц. В ролике каждый такт показан отдельно, со скоростью 15 тактов в секунду.

Это синтетическая сцена 1280 × 800 на программном Vulkan с разрешённым более затратным анализом свежей пары. На двух дополнительных записях Freedoom результат близок к Pro и Lite. На одной записи Eclipse немного впереди, на другой немного уступает. Облегчённый расчёт может терять детали.

**Ограничения.** Реальные FPS, задержку управления, энергопотребление и PACE предстоит измерить на Steam Deck. Повторные опоздания могут добавить такт буферизации, 11,1 мс при 90 Гц или 16,7 мс при 60 Гц. При 20–25 исходных FPS на тонких линиях, открывающемся фоне и резких разворотах возможны рябь и смазывание. При ненадёжной оценке движения движок может повторить кадр.

### Установка и обновление

1. Закройте игру. При переходе с Pro, Lite или отдельного Kedavra отключите и удалите предыдущую редакцию, затем перезагрузите устройство. Управлять Gamescope должна одна редакция.
2. Установите **GFG-Eclipse-1.0.2.zip** через Decky → настройки → разработчик → **Install Plugin from ZIP**. Можно установить поверх Eclipse 1.0.0 или 1.0.1.
3. В Eclipse выберите **Update engine** или **Install engine**, затем **Reboot now**. Обновление одной панели оставит старый движок.
4. Выберите 60 Гц на LCD или 90 Гц на OLED. Проверьте, нет ли второго ограничителя FPS. Начните с одиночной игры без античита и с правым стиком, назначенным на обзор. Нажмите **Eclipse**.

Для отката выключите генерацию, удалите Eclipse в Decky и перезагрузите устройство. При необходимости установите [прошлую версию](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v1.0.1-Eclipse) вместе с её движком.
