[**Download for Decky · Скачать ZIP**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/GFG-Eclipse-1.0.0.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v1.0.0-Eclipse/SHA256SUMS.txt) · [English guide](https://github.com/wavessevaw/GFG-Extreme/blob/v1.0.0-Eclipse/README.md) · [Инструкция](https://github.com/wavessevaw/GFG-Extreme/blob/v1.0.0-Eclipse/README.ru.md)

## Русский

**GFG Eclipse 1.0.0** — отдельный плагин Decky для Steam Deck OLED. В Gamescope работает гибридный движок GSF Kedavra. За TDP и частоты отвечает SteamOS. Для перехода с Test 1 обязательно обновите и сам движок.

### Как формируется кадр

- **Интерполяция** восстанавливает промежуточное положение по двум реальным кадрам. При поступлении новой картинки движок сверяет с ней предыдущее движение, затем уточняет его по новой паре.
- **Экстраполяция** включается, когда следующего кадра ещё нет, а движение допускает короткий прогноз. Движок использует последнюю обработанную пару реальных кадров. Прогнозы не становятся основой следующего прогноза. При ровных 45 → 90 FPS обычно достаточно интерполяции.
- На экране 90 Гц верхняя граница исходного FPS составляет 45. После трёх последовательных интервалов по 3–5 тактов движок добавляет один такт показа (11,1 мс), чтобы чаще строить кадры между известными изображениями. При возврате к интервалу в два такта добавка снимается. На склейках и при перегрузке возможны повторы.

### Изменения после Test 1

- **Kedavra Pulse** автоматически сверяет направление правого стика с движением камеры, включая диагонали. Раньше постоянный поворот мог надолго оставлять статус Learning. Теперь первая достоверная пара может подтвердить направление. Изменение скорости уточняет момент интерполяции, отпускание или разворот стика может укоротить прогноз. При изменении положения триггера коррекция приостанавливается на 180 мс.
- **Проверка работы.** Connected означает доступ к геймпаду. Matched pairs показывает подтверждённые пары, Timing corrections — решения о коррекции. При ровном повороте второе число может оставаться нулевым. Стик читается без захвата устройства. При неоднозначном вводе генерация продолжается по изображению. Прямой ввод гироскопа и эмуляция мыши не поддерживаются.
- **Повороты и границы объектов.** Исправлены координаты центра поворота и пересчёт изменения скорости после уточнения движения. Движок проверяет согласованность поворота во всех четырёх четвертях кадра. В спорных участках он сверяет траектории с обоими исходными кадрами, отдельно учитывая прогноз за границей пары. Добавлены проверки неподвижного переднего плана и точки прицела.
- **Управление.** Классические элементы GFG, фиолетовое кольцо и одна плитка Eclipse. HUD в игре и Pulse работают автоматически, включая обновления со старыми отключёнными переключателями. Индикаторы методов отражают решения за последний интервал. В FPS входят только подтверждённые новые показы. При открытии Steam последний замер помечается LAST FPS и скрывается через пять секунд.

| Редакция | Генерация | Управление и питание | SR, Focus, Blade |
|---|---|---|---|
| Eclipse 1.0.0 | Интерполяция и короткий прогноз с Pulse | Одна плитка, питание SteamOS | Нет |
| Extreme Lite 4.1.2 | Интерполяция | Четыре режима с Governor | Нет |
| Extreme Pro 4.1.1 | Интерполяция | Четыре режима, Governor, управление ресурсами | Да |

### Установка

1. Закройте игру. Eclipse Test 1 можно обновить поверх. При переходе с другой редакции GFG или отдельного Kedavra выключите прежнюю генерацию, дождитесь восстановления лимитов, удалите старый плагин и перезагрузитесь. Путь Gamescope у них общий.
2. Установите **GFG-Eclipse-1.0.0.zip** без распаковки через Decky → настройки → разработчик → **Install Plugin from ZIP**.
3. Откройте Eclipse, выберите **Update engine**, **Replace engine** или **Install engine**, затем **Reboot now**.
4. Установите 90 Гц, проверьте дополнительные ограничения FPS и TDP. Начните с одиночной игры без античита и профиля Steam Input с обзором через правый стик геймпада. Включите плитку Eclipse. Подпись Disable generation означает, что генерация включена.
5. Для возврата отключите генерацию, удалите Eclipse через Decky и перезагрузитесь. Для другой редакции установите её собственный движок.

**Границы проверки.** В сравнении с Test 1 на программном Vulkan проверены 502 такта в 16 сценариях при 1280×800. На синтетическом повороте с силуэтом при 20–25 FPS временная ошибка снизилась на 10,91%. В двух записях Freedoom изменение составило лишь −0,09%, ошибка у боковых краёв выросла на 0,35%. Временная ошибка измеряет колебания отклонения от эталона. Видимое мерцание, искажения на тонких деталях и повторы ещё возможны. Дополнительные проверки требуют выборок текстур. Показатели скорости, задержки и мощности на самом Steam Deck не измерены.

---

## English

**GFG Eclipse 1.0.0** is a standalone Decky plugin for Steam Deck OLED. GSF Kedavra handles frame generation inside Gamescope. SteamOS controls power and clock speeds. **Test 1 users must also update the engine.**

### Frame generation

- **Interpolation** reconstructs a view between two real images. When a new image arrives, Kedavra checks the previous motion against it, then refines the estimate using the new pair.
- **Extrapolation** projects the last completed real pair forward briefly when the next frame is missing and motion supports prediction. A prediction never feeds another prediction. Steady 45 → 90 FPS normally needs interpolation alone.
- At 90 Hz, the source ceiling is 45 FPS. After three successive intervals of 3–5 refreshes, the engine adds one display slot (11.1 ms) to allow more in-pair reconstruction. A two-slot arrival removes the extra delay. Cuts and GPU pressure can still cause repeats.

### Changes since Test 1

- **Kedavra Pulse** automatically checks right-stick direction, including diagonals, against measured camera motion. A constant turn could previously leave the panel at Learning. The first reliable pair can now establish direction. Speed changes can retime an intermediate view. A release or reversal can shorten a prediction. Trigger changes suspend corrections for 180 ms.
- **Feedback.** Connected indicates read access. Matched pairs counts direction matches. Timing corrections counts retiming decisions and can stay at zero during a steady pan. The reader never grabs the controller. Ambiguous input leaves visual timing in control. Mouse emulation and direct gyro input are unsupported.
- **Turns and object edges.** Fixed the camera center and recomputed speed changes after motion refinement. The engine checks turn consistency across all four quadrants, tests uncertain paths against both real images and uses separate coordinates for projections beyond the pair. Fixed foreground and the reticle have additional checks.
- **Controls.** Classic GFG controls, a violet ring and one Eclipse tile. The in-game HUD and Pulse run automatically, even after upgrading with old switches disabled. Phase indicators show recent scheduling decisions. Output FPS counts confirmed new presentations only. Opening Steam labels the last sample LAST FPS for up to five seconds.

| Edition | Generation | Controls and power | SR, Focus, Blade |
|---|---|---|---|
| Eclipse 1.0.0 | Interpolation and short projection with Pulse | One tile, SteamOS power policy | No |
| Extreme Lite 4.1.2 | Interpolation | Four modes with Governor | No |
| Extreme Pro 4.1.1 | Interpolation | Four modes, Governor and resource controls | Yes |

### Install or update

1. Close the game. Install over Eclipse Test 1 directly. If switching from another GFG edition or standalone Kedavra, disable the old generation mode, let its limits restore, uninstall it and reboot. These editions share a Gamescope path.
2. Use Decky → Settings → Developer → **Install Plugin from ZIP**. Select **GFG-Eclipse-1.0.0.zip** without extracting it.
3. Open Eclipse and select **Update engine**, **Replace engine** or **Install engine**, then **Reboot now**.
4. Set 90 Hz and check for additional FPS and TDP caps. Start in an offline game without anti-cheat with right-stick gamepad camera control in Steam Input. Enable the Eclipse tile. Disable generation means it is running.
5. To revert, disable generation, uninstall Eclipse in Decky and reboot. Install the matching engine when switching editions.

**Validation limits.** Software Vulkan comparisons covered 502 paired display slots across 16 scenarios at 1280×800. Temporal error on a synthetic silhouette turn at 20–25 FPS fell 10.91% versus Test 1. Across two Freedoom clips the change was only −0.09% and side-strip error rose 0.35%. Temporal error measures changes in the residual against reference frames. Flicker, thin-detail artifacts and repeats remain possible. The extra checks add texture reads. Device speed, latency and power remain unmeasured.

[Results and CSV · Результаты](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.0-Eclipse/docs/eclipse-1.0.0) · [Panel with demo data · Панель с демоданными](https://github.com/wavessevaw/GFG-Extreme/blob/v1.0.0-Eclipse/docs/eclipse-1.0.0/panel.png) · [Decky source](https://github.com/wavessevaw/GFG-Extreme/tree/v1.0.0-Eclipse) · [GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/a6d12d3856d0fbb72f1493ea9bbffaa6083de375/kedavra)
