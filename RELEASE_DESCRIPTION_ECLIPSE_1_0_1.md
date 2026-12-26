![GFG Eclipse 1.0.1 · Beyond Interpolation](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.1-Eclipse/docs/eclipse-1.0.1/eclipse-cover.png)

[**Download Eclipse 1.0.1 for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/GFG-Eclipse-1.0.1.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/SHA256SUMS.txt) · [Watch the comparison](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4) · [Русский](https://github.com/wavessevaw/GFG-Extreme/blob/v1.0.1-Eclipse/README.ru.md)

## A steadier camera at 90 Hz

Follow a lamp across a striped awning. If the camera pauses for one refresh and jumps on the next, even a high FPS counter can feel uneven. **Eclipse 1.0.1** changes how GSF Kedavra places each view in time, follows fine detail and handles a late game frame.

**Updating Eclipse?** Install the ZIP over the previous version, then select **Update engine → Reboot now**. The new timing and reconstruction run in Gamescope.

### What changes in motion

- **Smoother recovery.** When game frames arrive at uneven intervals mid-turn, Kedavra tracks how far it has already projected. It spreads the correction across the remaining views before the next real endpoint. A single punctual frame between two late ones no longer forces an abrupt catch-up.
- **Interpolation at 45 → 90.** With steady delivery, interpolation normally fills each gap. If the next game frame is late, short extrapolation remains available from the latest completed real pair. Pulse can shorten that forecast on right-stick release or reversal. A measured slowdown can also apply the brake without a controller.
- **Steadier edges.** Neighbouring samples support one camera trajectory across patterned surfaces, including tilted views. A closer layer can follow its own motion when adjacent measurements agree. Visibility checks suppress the covered image at a silhouette and discard unavailable samples at the screen edge.
- **Adaptive motion blur.** Faster turns get a short directional exposure on real and generated views to reduce alternating sharpness. It fades with speed, protects the centre sight and checks static details. Motion analysis keeps the original images. The effect can pause when GPU time or display cadence deteriorates.
- **More reliable frame delivery.** When prior analysis is already ahead on the same GPU queue, an eligible interpolation can use the ordered result without a CPU wait. Cut and stillness checks remain active. Pending analysis cannot drive extrapolation.

### Read the movement

![One 1280 × 800 market scene at 20 FPS input. Original-scale crops of the 90 Hz reference, Eclipse 1.0.0 and Eclipse 1.0.1](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v1.0.1-Eclipse/docs/eclipse-1.0.1/market.png)

[**Normal speed and ⅛ speed**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4) · [Lossless images, test code and per-slot results](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.1-Eclipse/docs/eclipse-1.0.1)

From left to right, an independently rendered 90 Hz reference, Eclipse 1.0.0 and 1.0.1. Watch the cable, lamp and edge of the hood. The last segment shows a tilted forest pan and a late frame. In the latter test, the largest measured camera step dropped from **3.93 to 1.34** times the intended step. This is a synthetic 1280 × 800 replay on software Vulkan. It does not measure Steam Deck performance.

**PACE** now uses matched DRM page flips. A perfect interval requires a fresh, timely presentation at every refresh. Repeats, skips and uneven flips lower the score. Unclassified data can leave it blank. A perfect score alone cannot guarantee smooth camera motion.

At 90 Hz the source ceiling remains 45 FPS. Repeated delays can temporarily cost one extra refresh (**11.1 ms**) to allow more interpolation. The new sampling and exposure have a GPU cost. Thin fences, particles, abrupt stops and inputs near 20–25 FPS can still show errors. Actual PACE, latency and power depend on the game and device.

### Choose your edition

| Edition | Frame generation | Power and controls |
|---|---|---|
| **Eclipse 1.0.1** | Interpolation, short prediction, Pulse and adaptive camera blur | One tile, automatic HUD. SteamOS controls power. |
| [Extreme Lite 4.1.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) | Interpolation with adaptive source targets | Four modes and Governor |
| [Extreme Pro 4.1.1](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.1-Pro) | Interpolation, Boost 2.0, Super Resolution, Focus and Blade | Four modes, Governor, resource controls and benchmark |

### Install on Steam Deck

1. Close the game. If switching from Lite, Pro or standalone Kedavra, disable the previous generator, let its limits restore, uninstall it and reboot. These editions share a Gamescope path.
2. In **Decky → Settings → Developer → Install Plugin from ZIP**, choose **GFG-Eclipse-1.0.1.zip** without extracting it.
3. Open Eclipse. Choose **Update engine**, **Install engine** or **Replace engine** as offered, then **Reboot now**.
4. Set the screen to 90 Hz, check for a second limiter and enable the **Eclipse** tile. Start with an offline game without anti-cheat. To return to stock, disable generation, uninstall Eclipse in Decky and reboot.

[Plugin source](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.1-Eclipse) · [GSF Kedavra](https://github.com/wavessevaw/GSF_Kedavra/tree/330811c3798687acfc73af4a8d03584d01efeedd/kedavra) · [Package and visual tests](https://github.com/wavessevaw/GFG-Extreme/actions/runs/51896980262)

---

## Русский · Плавность поворота на 90 Гц

[**Скачать Eclipse 1.0.1 для Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/GFG-Eclipse-1.0.1.zip) · [Контрольная сумма](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/SHA256SUMS.txt) · [Сравнение в движении](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.1-Eclipse/Eclipse-1.0.1-turns.mp4)

Зацепитесь взглядом за фонарь на фоне полосатого тента. Если он замирает на один такт и резко догоняет камеру на следующем, поворот кажется неровным даже при высоком FPS. В **Eclipse 1.0.1** движок GSF Kedavra по-другому распределяет движение во времени и восстанавливает детали при опоздании реального кадра.

- **Подача кадров.** Движок учитывает, какую часть поворота он уже показал по прогнозу. Когда приходит новый кадр игры, поправка распределяется по оставшимся положениям камеры. Единичное попадание в срок между опозданиями больше не требует резкого рывка.
- **Интерполяция и экстраполяция.** При ровных 45 → 90 обычно достаточно интерполяции. Если игра опаздывает, остаётся короткий прогноз по последней полностью обработанной паре реальных кадров. При отпускании стика или смене направления Pulse может сократить прогноз. Движок также распознаёт замедление по изображению.
- **Контуры.** Соседние участки пёстрой поверхности поддерживают общую траекторию камеры, в том числе при наклоне. Ближний объект может двигаться отдельно, если соседние измерения согласуются. На силуэтах учитывается видимость, за границами кадра недоступные точки исключаются.
- **Размытие по скорости.** На быстром повороте реальный и сгенерированный кадры получают короткое размытие вдоль движения, чтобы между ними меньше менялась резкость. При замедлении эффект слабеет. Для прицела и неподвижных деталей есть отдельные проверки. Анализ использует исходные кадры. Если GPU перегружен или нарушается ритм показа, эффект может временно отключиться.
- **Синхронизация.** Когда предыдущий анализ уже стоит первым в той же очереди GPU, движок в подходящих случаях может построить вставку без ожидания на CPU. Защита при смене сцены и неподвижном изображении сохраняется. Экстраполяция дожидается подтверждённого анализа.

**PACE** учитывает подтверждённые показы DRM. Для 100% на каждом такте нужен новый кадр, показанный вовремя. Повторы, пропуски и неровные интервалы снижают процент. При неполных данных он может временно исчезать. Само значение 100% не гарантирует идеальной траектории камеры.

На видео слева эталон, независимо отрисованный на каждый такт 90 Гц, в центре Eclipse 1.0.0, справа 1.0.1. В конце видны лес и тест с задержкой реального кадра. В последнем тесте максимальный шаг камеры снизился с **3,93 до 1,34** обычного шага. [Изображения и методика](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.1-Eclipse/docs/eclipse-1.0.1) получены на синтетических сценах 1280 × 800 с программным Vulkan. Физический Steam Deck в этом сравнении не участвовал.

При 90 Гц потолок исходной частоты остаётся 45 FPS. При повторных опозданиях возможна дополнительная задержка до одного такта (**11,1 мс**). Дополнительные выборки и размытие требуют времени GPU. На тонких оградах, частицах, резких остановках и при 20–25 исходных FPS возможны ошибки.

**Отличия редакций.** Eclipse сочетает интерполяцию, короткий прогноз, Pulse и адаптивное размытие. Одна плитка включает генерацию, HUD работает автоматически, мощностью управляет SteamOS. В Lite 4.1.2 и Pro 4.1.1 остаются интерполяция, четыре режима и Governor. В Pro дополнительно есть Boost 2.0, Super Resolution, Focus, Blade и бенчмарк.

### Установка и обновление

1. Закройте игру. При переходе с Lite, Pro или отдельного Kedavra отключите прежнюю генерацию, дождитесь возврата лимитов, удалите прежний плагин и перезагрузитесь.
2. Для обновления Eclipse установите ZIP поверх текущей версии. Выберите **Decky → Настройки → Разработчик → Install Plugin from ZIP** и укажите **GFG-Eclipse-1.0.1.zip** без распаковки.
3. Откройте Eclipse и нажмите **Update engine → Reboot now**. При первой установке или замене движка панель предложит **Install engine** или **Replace engine**.
4. Выставьте 90 Гц, проверьте, нет ли второго ограничителя, и включите плитку **Eclipse**. Первую проверку проведите в офлайн-игре без античита. Для возврата к штатной системе отключите генерацию, удалите Eclipse через Decky и перезагрузитесь.
