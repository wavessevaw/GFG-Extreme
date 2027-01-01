![GFG Eclipse 3.0.0 Direct](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/direct.png)

[**Download for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v3.0.0-Eclipse/GFG-Eclipse-3.0.0.zip)　·　[SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v3.0.0-Eclipse/SHA256SUMS.txt)　·　[English guide](https://github.com/wavessevaw/GFG-Extreme/blob/v3.0.0-Eclipse/README.md)　·　[Инструкция на русском](https://github.com/wavessevaw/GFG-Extreme/blob/v3.0.0-Eclipse/README.ru.md)

## Two sticks. One switch. A closer look at motion.

Turn past a fence with a weapon in the foreground. The fence crosses the screen quickly. The barrel barely moves. At the edge of the sight, the same part of the world may be visible in just one game frame.

**Eclipse 3.0.0 Direct** gives GSF Kedavra another way to resolve that edge. In compatible games, it can read relative depth and motion from Vulkan, check them against the real images and decide which surface belongs in front. You enable it from Decky. Eclipse handles the launch settings, finds eligible resources and checks each pair automatically.

![How Direct combines optical motion and verified game data](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/path.png)

### New since Eclipse 2.0.0 Sonic

| Technology | What changes while you play |
|---|---|
| **Direct** | Checks the game’s depth data and, where available, its motion vectors. Optical interpolation stays available when the buffers are absent or a match fails. |
| **Continuum** | Uses frame arrival times and observed camera motion to place intermediate views during steady turns. Designed for uneven source rates such as 25–30 FPS on a 90 Hz display. |
| **Kedavra Pulse 3** | Learns how both sticks relate to rotation and movement. A run and a turn can be analysed together. Timed input reports preserve brief changes between refreshes. |
| **Visibility** | Tests the motion inside a foreground silhouette before using a background sample. A small trained model adjusts the mix at disputed edges. |
| **Texture protection** | Checks isolated colour spikes against neighbouring samples in the reconstruction pass, with protection for the central sight and stable details. |
| **Decky panel** | A single FPS ring and one switch. Pulse, resource selection and the in-game HUD run automatically. SteamOS keeps control of power. |

<p align="center"><img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/enable.png" width="255" alt="Eclipse ready to enable"> <img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/panel.png" width="255" alt="Eclipse running with sample readings"></p>

*Actual plugin UI rendered with demonstration readings.* Display targets are **45 → 90** and **40 → 80** on OLED, and **30 → 60** on LCD or OLED. At 30 real FPS on a 90 Hz screen, the usual pair has two intermediate views. Late arrivals, cuts or a busy GPU can cause repeats. Confirming both source images takes time.

### Upgrade in Decky

> **Use Direct only with offline games that permit Vulkan layers and have no anti-cheat.** Eclipse cannot verify a title’s policy.

1. Close the game. Install **GFG-Eclipse-3.0.0.zip** through **Decky → Settings → Developer → Install Plugin from ZIP**.
2. Open Eclipse. Choose **Update engine** or **Install engine**, then reboot.
3. Open the game’s **Library page** and press **Enable generation** before launching. If already enabled after an update, switch it off and back on once. If the game is running, restart it once for Direct.

**No command to type.** Eclipse prefixes supported Steam launch options for the selected game. Existing wrappers, arguments and the Steam command placeholder stay in order. Ambiguous commands are left alone. Disable generation before uninstalling to remove Eclipse’s prefix.

**Compatibility.** Direct needs a compatible 64-bit Vulkan pass with readable, matching-resolution SDR colour and depth. This can include games running through Proton. HDR, MSAA, internal scaling and separate depth passes may leave only optical processing. Extra copies cost GPU time. Thin details and fast outlines can still show errors.

[**See the synthetic Vulkan comparison**](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/validation.png) · [Engine source and validation method](https://github.com/wavessevaw/GSF_Kedavra/tree/01dcf012c9e44dc9075c1075e68eadabb952ea34/kedavra/direct)

We checked the packaged shaders, layer, plugin, update from Sonic and rollback in the lab. Actual game compatibility, sustained FPS, Pace, input latency and power on physical Steam Deck hardware remain unverified.

---

## GFG Eclipse 3.0.0 Direct · По-русски

При повороте камеры ограда быстро пересекает экран, а ствол оружия почти остаётся на месте. На границе прицела участок фона иногда виден только в одном из двух игровых кадров.

**Direct** даёт GSF Kedavra дополнительную информацию для таких ситуаций. В совместимых играх движок получает из Vulkan относительную глубину и движение, сверяет их с реальными изображениями и определяет, какая поверхность находится ближе. В Decky достаточно одной кнопки. Eclipse сам настраивает запуск, ищет подходящие ресурсы и проверяет каждую пару.

### Что появилось после Eclipse 2.0.0 Sonic

- **Direct** проверяет глубину и доступные векторы движения игры. Если подходящих данных нет, работает оптическая интерполяция.
- **Continuum** уточняет момент промежуточного кадра по времени поступления исходных изображений и фактическому повороту камеры. Особое внимание уделено неравномерной базе 25–30 FPS на экране 90 Гц.
- **Kedavra Pulse 3** сопоставляет оба стика с движением камеры. Движок учитывает одновременный бег и поворот, а также короткие изменения ввода между обновлениями экрана.
- **Visibility** проверяет движение внутри силуэта, чтобы фон реже проступал через оружие и руки. Небольшая обученная модель уточняет вклад каждого кадра на спорных границах.
- **Защита текстур** проверяет одиночные цветовые выбросы по соседним пикселям прямо при реконструкции. Отдельно защищены центральный прицел и неподвижные детали.
- **Панель Decky** оставляет кольцо FPS и одну кнопку. Pulse, подбор ресурсов и игровой HUD работают автоматически. Питанием управляет SteamOS.

На снимках выше показана настоящая панель с демонстрационными значениями. Целевые режимы **45 → 90** и **40 → 80** доступны на OLED, **30 → 60** на LCD и OLED. При базе 30 FPS на 90 Гц между реальными кадрами обычно помещаются две вставки. Опоздания, смены сцены и высокая нагрузка могут вызвать повторы. Ожидание второго изображения добавляет задержку.

### Установка и обновление

> **Включайте Direct только в офлайн-играх без античита, разрешающих сторонние Vulkan-слои.** Eclipse не может проверить правила конкретной игры.

1. Закройте игру. Установите **GFG-Eclipse-3.0.0.zip** через **Decky → Настройки → Разработчик → Install Plugin from ZIP**.
2. В Eclipse выберите **Update engine** или **Install engine** и перезагрузите консоль.
3. На **странице игры в библиотеке** нажмите **Enable generation** до запуска. Если после обновления генерация уже включена, один раз выключите и включите её. Для уже запущенной игры понадобится один перезапуск.

**Вводить команду вручную не нужно.** Eclipse добавляет свой префикс перед поддерживаемой строкой запуска выбранной игры. Команда мода, параметры и маркер Steam сохраняют порядок. Неоднозначные строки плагин пропускает. Перед удалением выключите генерацию, чтобы убрать префикс Eclipse.

**Совместимость.** Для Direct нужен 64-битный процесс Vulkan с доступными для чтения цветом SDR и глубиной в одном проходе с совпадающим разрешением. Это возможно и в играх через Proton. При HDR, MSAA, внутреннем масштабировании и отдельных проходах глубины может работать только оптическая обработка. Копирование данных расходует время GPU. На тонких деталях и быстрых контурах возможны остаточные артефакты.

[**Сравнение на синтетической сцене Vulkan**](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.0.0-Eclipse/docs/direct/validation.png) · [Инструкция и откат](https://github.com/wavessevaw/GFG-Extreme/blob/v3.0.0-Eclipse/README.ru.md)

В лаборатории проверены шейдеры из архива, Vulkan-слой, панель, обновление с Sonic и откат. Совместимость с конкретными играми, стабильность FPS, Pace, задержка управления и энергопотребление на физическом Steam Deck требуют аппаратной проверки.
