[**Download Pro 4.1.2 for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/GFG-Extreme-v4_1_2-Pro.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/SHA256SUMS.txt) · [Watch the slow-motion comparison](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.1.2-Pro/Pro-4.1.2-turns.mp4)

## GFG Extreme Pro 4.1.2

**Smoother camera turns, a steadier aim dot and power control that watches the display.** This release updates both the Decky plugin and the GSF Kedavra engine for Steam Deck LCD and OLED.

![Reference, Pro 4.1.1 and Pro 4.1.2 on the same camera turn at 1280×800](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v4.1.2-Pro/docs/pro-4.1.2/detail.png)

### What changed from Pro 4.1.1

- **Camera motion.** During SDR turns, Kedavra checks motion across 256 regions and maps the intermediate view into both real frames. Watch the striped awning and the rails in the comparison. Where the background agrees, the engine can skip a wider motion search. Moving characters and uncertain regions retain local matching.
- **Stops and restarts.** The engine accounts for the time between real frames when estimating a change in turn speed. Intermediate positions stay in order inside the pair. A brief stop can preserve a speed estimate without carrying the old direction into the next turn.
- **Aim point.** A small, stationary centre dot can survive even when its background moves. When a projected sample picks up that dot a second time, the engine can use the unobstructed image.
- **PACE.** Gamescope now counts new frames that actually arrived on time. A late new frame and an on-time repeat cannot combine into a successful presentation.
- **Governor.** Battery and Autopilot take smaller steps near the power limit. Two consecutive verified delivery dips after an initial reduction can restore the previous limit even when source FPS looks steady. Thermal protection and player limits still apply.
- **Lighter Dash.** Routine refreshes request the default and active profiles. Saved benchmarks and other games’ settings stay out of that exchange. Launch-time Super Resolution checks still use the game's own policy.

Pro continues to interpolate between real frames. It retains Super Resolution, Focus, Blade, Boost and the four power modes. HDR keeps the previous reconstruction path.

### Image checks

Mean absolute luma error on **generated images** in the synthetic 1280×800 camera sweep, including the stop and reversal. Lower is better on the 0–255 scale.

| Replay | Pro 4.1.1 | Pro 4.1.2 |
|---|---:|---:|
| 45 → 90 | 5.97 | 4.51 |
| 30 → 90 | 7.30 | 5.05 |
| 30 → 60 | 7.13 | 4.89 |

These are software Vulkan image comparisons. Two recorded Freedoom sequences showed little change. Thin lines, newly visible surfaces and abrupt stops at low base rates can still produce artifacts. Hardware FPS, power savings and latency on Steam Deck remain unmeasured.

[Results and limitations](https://github.com/wavessevaw/GFG-Extreme/tree/v4.1.2-Pro/docs/pro-4.1.2) · [Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/4e5f303192d90fe43dba572111e46c1a76a7ad7f/kedavra)

### Install or update

1. Close the game. Install **GFG-Extreme-v4_1_2-Pro.zip** through **Decky → Settings → Developer → Install Plugin from ZIP**. Keep the ZIP intact. Existing Pro users can install over 4.1.1.
2. Open **GFG Extreme Pro**. Select **Update engine** or **Install engine**, then **Reboot now**. For a manual reinstall use **Setup → Engine Install → Reinstall** and reboot.
3. Pick a mode on **Dash**. When switching from Lite or Eclipse, disable and remove that edition first, then reboot. Only one edition should manage Gamescope at a time.

---

## Русский

**Более плавные повороты камеры, устойчивый прицел и управление мощностью с учётом подачи кадров.** Обновлены плагин Decky и движок GSF Kedavra для Steam Deck LCD и OLED.

### Что изменилось по сравнению с Pro 4.1.1

- **Повороты камеры.** В SDR движок проверяет движение по 256 участкам и определяет, где виден каждый фрагмент промежуточного изображения в обоих реальных кадрах. На видео обратите внимание на полоски навеса и ограду. Там, где фон движется согласованно, движок может пропустить расширенный поиск. Для персонажей и спорных участков остаётся локальный поиск.
- **Остановка и возобновление движения.** При расчёте скорости поворота учитывается интервал между реальными кадрами. Промежуточные положения сохраняют порядок внутри пары. После короткой остановки можно использовать оценку скорости, не перенося прежнее направление на новый поворот.
- **Прицел.** Движок сохраняет небольшую неподвижную точку в центре даже на движущемся фоне. Когда при проекции точка попадает в изображение повторно, можно взять фон из другого кадра.
- **PACE.** Gamescope считает новые кадры, которые действительно пришли вовремя. Опоздавший новый кадр и своевременный повтор больше не дают вместе один успешный показ.
- **Governor.** В Battery и Autopilot уменьшен шаг снижения мощности вблизи лимита. Если после пробного снижения два последовательных замера показывают просадку подачи, Governor может вернуть предыдущее значение даже при стабильном базовом FPS. Ограничения игрока и температурная защита сохранены.
- **Панель Dash.** При обычном обновлении передаются общий и активный профили. Результаты бенчмарков и настройки остальных игр остаются в хранилище. При запуске игры Super Resolution учитывает её индивидуальные настройки.

Pro сохраняет интерполяцию между реальными кадрами, Super Resolution, Focus, Blade, Boost и четыре режима управления мощностью. Для HDR сохранена прежняя реконструкция.

В таблице выше показана средняя ошибка яркости сгенерированных кадров на синтетической сцене 1280×800. Меньше означает точнее. На двух записях Freedoom разница оказалась небольшой. Возможны артефакты на тонких линиях, в открывающихся областях и при резких остановках с низкой базовой частотой. Проверка проводилась на программном Vulkan. FPS, энергопотребление и задержку на физической консоли ещё предстоит измерить.

### Установка и обновление

1. Закройте игру. Установите **GFG-Extreme-v4_1_2-Pro.zip** через **Decky → Settings → Developer → Install Plugin from ZIP** без распаковки. Версию Pro 4.1.1 можно обновить поверх существующей установки.
2. Откройте **GFG Extreme Pro**, нажмите **Update engine** или **Install engine**, затем **Reboot now**. Для ручной переустановки используйте **Setup → Engine Install → Reinstall** и перезагрузите консоль.
3. Выберите режим на **Dash**. При переходе с Lite или Eclipse предварительно отключите и удалите предыдущую редакцию, затем перезагрузите консоль. Одновременно Gamescope должна управлять только одна редакция.
