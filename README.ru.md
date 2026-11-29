<div align="center">

[English](README.md) · **Русский**

<img src="docs/img/logo.png" alt="GFG Extreme" width="144">

# GFG EXTREME 4.0.0

**Мы ещё поиграем.**

640p → 800p Super Resolution · Compositor-Native Frame Generation · Intelligent APU Control · Gamescope Integration

[**Скачать 4.0.0 ZIP**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/GFG-Extreme-v4_0_0.zip) · [Описание релиза](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0) · [Super Resolution](#super-resolution) · [Установка](#установка) · [Kedavra](#02--gsf-kedavra) · [Autopilot](#04--gfg-autopilot) · [Режимы](#06--performance-modes) · [HUD](#08--observability)

[![Release](https://img.shields.io/badge/release-4.0.0-fb0d00?style=flat-square)](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0)
[![Super Resolution](https://img.shields.io/badge/Super%20Resolution-640p%20%E2%86%92%20800p-fb0d00?style=flat-square)](#super-resolution)
[![Downloads](https://img.shields.io/github/downloads/wavessevaw/GFG-Extreme/total?style=flat-square&color=20242e)](https://github.com/wavessevaw/GFG-Extreme/releases)
[![Steam Deck](https://img.shields.io/badge/Steam%20Deck-OLED%20%7C%20LCD-20242e?style=flat-square)](#установка)
[![Decky](https://img.shields.io/badge/Decky%20Loader-plugin-20242e?style=flat-square)](https://github.com/SteamDeckHomebrew/decky-loader)
[![Engine](https://img.shields.io/badge/engine-GSF%20Kedavra-fb0d00?style=flat-square)](https://github.com/wavessevaw/GSF_Kedavra)
[![No Lossless Scaling](https://img.shields.io/badge/Lossless%20Scaling-not%20needed-20242e?style=flat-square)](#02--gsf-kedavra)
[![License](https://img.shields.io/badge/license-GPL--3.0-20242e?style=flat-square)](LICENSE.md)
[![Telegram](https://img.shields.io/badge/Telegram-gfg__extreme-26a5e4?style=flat-square&logo=telegram&logoColor=white)](https://t.me/gfg_extreme)

<img src="docs/img/card-overview.png" alt="GFG Extreme 3.0.8: Dash, Graphics, Engine and Setup tabs" width="900">

<sub>Настоящий интерфейс GFG Extreme 3.0.0, отрисованный в браузере на примерных данных. Это не замер игры.</sub>


<table>
<tr>
<td width="25%" align="center"><b>SUPER RESOLUTION</b><br><sub>1024×640 → 1280×800. Три стадии реконструкции. Автоматическое управление разрешением.</sub></td>
<td width="25%" align="center"><b>GSF KEDAVRA</b><br><sub>Своя генерация кадров внутри Gamescope. Auto, ×2, ×3, ×3.75, Custom. SDR и HDR.</sub></td>
<td width="25%" align="center"><b>AUTOPILOT</b><br><sub>Измерить, закрепить, охранять, адаптировать. Минимальный TDP, который держит FPS.</sub></td>
<td width="25%" align="center"><b>ОДИН ZIP</b><br><sub>Ставится из Decky. Сам ставит свой Gamescope и сам откатывается.</sub></td>
</tr>
</table>

</div>

---

## Что нового в 4.0.0

GFG Extreme получил собственную технологию Super Resolution. Вместо универсального масштабатора мы сосредоточились на одном переходе: **1024×640 → 1280×800**, нативное разрешение экрана Steam Deck.

| Разрешение | Пикселей в кадре | Относительное количество |
|---|---:|---:|
| Нативное 1280×800 | 1 024 000 | 100% |
| Исходное 1024×640 | 655 360 | 64% |
| Реконструкция 1280×800 | 1 024 000 | 100% |

Запрашиваемое количество пикселей рендеринга сокращается на **36%**, что создаёт резерв для самой игры. Реальный выигрыш в производительности и энергопотреблении зависит от нагрузки и стоимости реконструкции.

- **Специализированная реконструкция.** Фиксированная геометрия 5:4, три последовательные стадии, один вычислительный проход Vulkan.
- **Автоматическая работа.** Управление разрешением через Steam и восстановление прежних настроек.
- **Единый конвейер.** Super Resolution работает вместе с генерацией кадров GSF Kedavra и управлением питанием GFG, без дополнительной истории кадров для SR.

[Как работает Super Resolution](#super-resolution) · [Полное описание релиза](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0)

SHA256 (GFG-Extreme-v4_0_0.zip) — `71b49a543ff01480a19426883b1687327a3b4ab88795ae2b165aed0bae17fa95`. [Файл контрольных сумм](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/SHA256SUMS.txt).

## Предыдущий релиз · 3.6.0

- При развороте камеры движок учитывает изменения скорости и реальные интервалы между кадрами. Это уменьшает квадратные искажения при нестабильном исходном FPS.
- Kedavra Focus в SDR подчёркивает мягкие тёмные штрихи, швы и пряди. Работает при включённой и выключенной генерации. [Сравнительные изображения и видео](https://github.com/wavessevaw/GFG-Extreme/tree/53c40ff8bb422b1671d8dcce1ec0a116beeeb381/docs/focus-dark-detail)
- Усилена защита неподвижных элементов HUD. На 90 Гц планировщик учитывает сбои исходного ритма кадров. Сохранён автоматический режим 30→60 ×2 на 60 Гц.
- **Исправление.** Vibrance, Levels Plus и другие выбранные цветовые эффекты сохраняются в Quality, Balanced, Battery и Autopilot.

### Результаты и примеры

| Проверка | База сравнения | Результат |
| --- | --- | --- |
| Разворот камеры при неравномерных интервалах, ×3, 1280×800 | Courtyard 3: 4,46% блоков 4×4 с крупной ошибкой | Courtyard 4: 3,44% |
| Мягкий тёмный штрих, четыре угла и 16 положений | Focus из Courtyard 4 | Контраст штриха с фоном выше на 14–17%. Ширина на половине глубины меньше на 0,14–0,18 пикселя |
| Изменение ошибки между кадрами, фрагмент той же сцены ×3 | Предыдущий Focus: 18,44 по шкале 0–255 | Новый Focus: 18,66 |

Сравнения выполнены на программном Vulkan. Время GPU и задержка этого релиза на Steam Deck остаются непроверенными.

![Исходный кадр, предыдущий Focus и новый Focus: глаза, шерсть, шов и текст](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v3.6.0/docs/focus-dark-detail/examples.png)

[Переключение двух версий на одном месте](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/same-position.webp) · [Сравнение в движении](https://github.com/wavessevaw/GFG-Extreme/blob/v3.6.0/docs/focus-dark-detail/courtyard.mp4)

SHA256 (GFG-Extreme-v3_6_0.zip) — `79befa0041f8ffcf23861aba2ffcf4cc037801df3d9e03a2453d628af607e290`.

## FRAME GENERATION HAS MOVED INTO THE COMPOSITOR.

### A FUNDAMENTAL SHIFT IN STEAM DECK PERFORMANCE.

GFG Extreme 3 объединяет собственный движок кадровой генерации GSF Kedavra и интеллектуальную систему управления производительностью GFG Autopilot / Governor.

Генерация кадров, планирование их вывода и оптимизация энергопотребления теперь рассматриваются как взаимосвязанные процессы в рамках одного графического конвейера.

Kedavra выполняет GPU motion estimation и реконструкцию промежуточных кадров непосредственно внутри Gamescope. GFG анализирует производительность игры, вычислительную стоимость генерации и доступный энергетический бюджет Steam Deck.

Lossless Scaling и сторонние слои генерации не нужны: весь кадровый конвейер работает внутри собственного Gamescope.

**90 FPS ВЕЗДЕ В STEAMOS GAMING MODE.** Генерация работает на уровне композитора для нативных игр, эмуляторов (shadPS4, RPCS3, PCSX2, Dolphin, Cemu, PPSSPP, DuckStation и других) и потокового изображения, включая Xbox Remote Play (Greenlight), PlayStation Remote Play (Chiaki) и Moonlight. На OLED источник с устойчивыми 30 FPS может выводиться на экран с 90 FPS через Kedavra ×3.

В основе версии 3.0 лежат три технологических направления:

**FRAME RECONSTRUCTION**
Собственный Vulkan Compute pipeline для оценки движения и создания промежуточных изображений.

**PRESENTATION CONTROL**
Планирование кадров на уровне композитора с учётом обновления дисплея и готовности GPU-вычислений.

**INTELLIGENT POWER MANAGEMENT**
Замкнутый контур управления TDP с обратной связью и проверкой эффективности принимаемых решений.

**ONE ENGINE. ONE CONTROL PLANE. ONE PERFORMANCE TARGET.**

---

## Установка

1. Скачайте [**GFG-Extreme-v4_0_0.zip**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v4.0.0/GFG-Extreme-v4_0_0.zip) со страницы [актуального релиза](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.0.0).
2. В Decky Loader: **Settings → Developer → Install Plugin from ZIP**, выберите файл.
3. Откройте GFG Extreme. При первой установке выберите **Install engine**, затем **Reboot now**. При обновлении со старой версии выполните **Setup → Reinstall Gamescope KEDAVRA** и перезагрузку. Вкладки откроются после запуска соответствующего Gamescope Kedavra.
4. Выберите режим на вкладке **Dash**. Для Super Resolution включите **Graphics → Super Resolution → Auto** перед запуском игры из библиотеки Steam. Ручная настройка разрешения, параметры запуска и скрипты Desktop Mode не нужны.

Переход с 2.x: настройки переносятся с резервной копией.

> Пока не все игры и сборки SteamOS проверены на Deck; отчёты ждём в [Issues](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) или в [Telegram-канале](https://t.me/gfg_extreme). Если Gaming Mode не поднимется с Gamescope от Kedavra, при следующей загрузке вернётся штатный композитор.

---

## 01 / GENERATION PHILOSOPHY

### MORE GENERATED FRAMES ISN'T ALWAYS BETTER.

### WHY WE DELIBERATELY STOP AT ×4.

Максимальный коэффициент генерации не является показателем эффективности графической системы.

С ростом множителя увеличивается доля синтетических кадров, повышаются требования к реконструкции движения, а итоговая отзывчивость всё сильнее зависит от частоты оригинального рендеринга.

Можно получить высокий Output FPS, сохранив недостаточный Real FPS. В результате численные показатели растут быстрее, чем фактическое качество игрового процесса.

В GSF Kedavra установлен архитектурный предел генерации ×4: не больше трёх синтетических кадров на один настоящий.

На практике нижняя граница ещё строже. По умолчанию ни один режим не идёт дальше ×3 (30 FPS на 90 Гц): выше страдают картинка и задержка. **Setup → Allow above ×3** открывает ×3.75 (24 FPS на 90 Гц) для Battery, низкого заряда и выбора на Dash. Ручной режим Custom принимает любую базовую частоту от 20 FPS, но не глубже ×4.

Множитель не обязан быть целым. Kedavra ограничивает игру базовой частотой, а генерация заполняет каждое обновление дисплея. Поэтому на 90 Гц 40 FPS дают ×2.25, 35 FPS дают ×2.6, а 24 FPS дают ×3.75.

**Engineering priorities**

* **Original FPS first.** Сохранение достаточной частоты настоящих игровых кадров.
* **Bounded latency.** Контроль дополнительной задержки интерполяционного конвейера.
* **Consistent pacing.** Минимизация повторов и пропущенных интервалов.
* **GPU budget awareness.** Учёт вычислительной стоимости генератора.
* **Performance per watt.** Оптимизация потребления без ухудшения полезной производительности.

**WE DON'T MAXIMIZE THE MULTIPLIER.**
**WE MAXIMIZE THE USEFUL RESULT.**

---

## 02 / GSF KEDAVRA

### COMPOSITOR-NATIVE FRAME GENERATION.

GSF Kedavra — собственный графический движок GFG Extreme с интеграцией непосредственно в Gamescope.

Он объединяет получение оригинальных кадров, многомасштабную оценку движения, реконструкцию промежуточных изображений и управление их предъявлением.

С 3.2 (GSF Kedavra 1.4, «Silk») подача движется восьмыми долями обновления экрана: после опоздавшего кадра игры картинка ненадолго идёт чуть быстрее вместо пропуска кадра, а когда следующий кадр опаздывает, плавно замедляется вместо остановки. Та же задержка, та же работа GPU.

С 3.3 (GSF Kedavra 1.4.2) после замедления картинка держит ровную скорость, дробные лимиты идут в своём настоящем ритме (40 FPS при 90 Гц выпускаются как 2-2-2-3), а анализ движения, когда помещается, выполняется за одно обновление экрана, поэтому сгенерированный кадр готов на одно обновление раньше. Симулятор, стабильная база: ×2 при базе 45, задержка 33,3 → 22,2 мс; ×2,25 при базе 40, выводы с изменённой скоростью 77,8 → 0 %, задержка 37,8 → 33,3 мс.

С 3.3.2 (GSF Kedavra 1.4.4) игра чуть ниже лимита базы сохраняет всю частоту кадров, которую рисует: лимит пропускает каждый кадр игры на ближайшем обновлении экрана, как только он готов, и каждый кадр раньше попадает на экран. Симулятор планировщика, x2 при 90 Гц, игра на 46,5 FPS: база 33,7 → 38,3 FPS, медианная задержка 49,5 → 38,5 мс.

С 3.3.1 (GSF Kedavra 1.4.3) поворот камеры идёт единой картинкой: движение камеры описывается проективным преобразованием плоскости (точным движением картинки при повороте), и каждый сгенерированный кадр показывает камеру, повёрнутую ровно на свою долю угла, и поворот идёт цельно и плавно по всему экрану. Тест движка, поворот до 10° за кадр: 25,35 → 27,56 дБ, ошибка от кадра к кадру 8,70 → 5,18.

GFG Extreme 4.0.0 включает проверенную сборку [GSF Kedavra 1.9.0-sr.8.1](https://github.com/wavessevaw/GSF_Kedavra/tree/a2b8bee6fcd190dc0346015cc9ae3662c56f1755). При 60 Гц и включённой генерации все режимы целятся в 30 исходных FPS, включая Battery и работу с доком.

**Processing pipeline**

```
                    GAME RENDERING
                          │
              Base FPS cap (Kedavra limiter)
                          │
                          ▼
                   ORIGINAL FRAMES
                          │
          ┌────────── GAMESCOPE ──────────┐
          │                               │
          │          GSF KEDAVRA          │
          │                               │
          │     Frame History (ring)      │
          │              ↓                │
          │   Luma Pyramid (4 levels)     │
          │              ↓                │
          │   Multi-Resolution Motion     │
          │   Estimation (bidirectional)  │
          │              ↓                │
          │  Scene-Cut & Camera Motion    │
          │              ↓                │
          │     VBlank-Aware Scheduler    │
          │  (real / generated / repeat)  │
          │              ↓                │
          │    Temporal Reconstruction    │
          │   (motion-compensated warp)   │
          │              ↓                │
          │   Post Filters (after FG)     │
          │              ↓                │
          │  Super Resolution (optional)  │
          │     1024×640 → 1280×800       │
          │              ↓                │
          │  Frame Composition + HUD      │
          │                               │
          └──────────────┬────────────────┘
                         │
                         ▼
                      DRM / KMS
                         │
                         ▼
                       DISPLAY
```

Анализ движения выполняется один раз на каждый настоящий кадр, отдельной отправкой на GPU после композиции. Каждое обновление дисплея планировщик решает, что показать: настоящий кадр, сгенерированный или (если данных не хватило) повтор. Только после этого строится нужный промежуточный кадр.

**Engine capabilities**

| Component | Implementation |
|---|---|
| Graphics API | Vulkan |
| Processing | GPU Compute Shaders |
| Motion Estimation | Multi-resolution, bidirectional, with temporal seeding |
| Frame Reconstruction | Motion-compensated interpolation |
| Super Resolution | Three-stage single-frame spatial reconstruction, fixed 5:4 SDR |
| Multipliers | Auto / ×2 / ×3 / ×3.75 / Custom base FPS (fractional, up to ×4) |
| Automatic Mode | Base FPS chosen from the game's measured frame rate |
| Source FPS Control | Kedavra base FPS cap inside Gamescope (Steam's limiter is not used) |
| Frame Scheduling | VBlank-aware |
| Color | SDR (8/10-bit) and HDR: HDR10 PQ and scRGB in float frames |
| Diagnostics | KMS flip tracing (Pace capture) |
| Target Hardware | Steam Deck OLED (90 Hz); Steam Deck LCD and docked 60 Hz |

**Target operating points**

| Display | Original FPS | Multiplier | Output |
|---|---|---|---|
| 90 Hz | 45 | ×2 | 90 FPS |
| 90 Hz | 40 | ×2.25 | 90 FPS |
| 90 Hz | 35 | ×2.6 | 90 FPS |
| 90 Hz | 30 | ×3 | 90 FPS |
| 90 Hz | 24 | ×3.75 | 90 FPS |
| 60 Hz | 30 | ×2 | 60 FPS |

При целом множителе (×2, ×3) между каждой парой настоящих кадров стоит одинаковое число промежуточных: один при ×2, два при ×3 (на 1/3 и 2/3 интервала). При дробном множителе настоящие кадры приходят через 2 и 3 (или 3 и 4) обновления дисплея, и генерация заполняет каждое обновление.

Kedavra также поддерживает автоматический выбор базовой частоты игры (Auto). Выбранная рабочая точка зависит от доступности оригинальных кадров и их стабильности.

Указанные значения являются целевыми режимами. Реальный Output FPS определяется производительностью игры, доступным GPU-временем и соблюдением сроков композиции.

---

### BOOST 2.0 (ЭКСПЕРИМЕНТАЛЬНО)

Второе поколение Boost, переделанное под Kedavra. Сгенерированные кадры смазываются там, где поворачивается камера, поэтому при повороте правым стиком около секунды GFG снижает множитель до ×1.75 (при резком повороте до ×1.5, это задаётся в Setup) и возвращает его, как только стик отпущен, не дольше 1,5 с за поворот. Отдельный поток читает контроллер Deck (или геймпад в доке) и обращается к движку напрямую, не дожидаясь секундного цикла управления. Ватты не повышаются: Boost использует только то, что GPU успевает отрисовать на текущем TDP, поэтому лучше всего он заметен в Quality и с фиксированным ×3. По умолчанию выключен: **Setup → Experimental → Boost 2.0**.

---

### СИСТЕМНЫЙ ПРОФИЛЬ

Ставится вместе с движком, в тот же момент и тем же загрузочным юнитом, и снимается вместе с ним. Только параметры ядра во время работы: ничего в защищённом образе системы, никаких параметров загрузки ядра, драйверов и пакетов, защиты процессора не затрагиваются. Каждое значение сохраняется перед записью и возвращается при **Remove**.

- **Память**: большие страницы (THP) для памяти игры, более раннее освобождение памяти с большим резервом, без проактивного уплотнения, своп под zram, защита MGLRU от пробуксовки, KSM выключен, запись на диск меньшими и более ранними порциями.
- **CPU**: без autogroup и сторожевых таймеров зависаний, реже пробуждения vmstat.
- **Накопители**: kyber на NVMe и BFQ на microSD с низкими целями задержки чтения, упреждающее чтение 1 МиБ для подгрузки ресурсов.

Отчёт **Setup → Save report to Desktop** показывает, сколько параметров применено в этой загрузке.

---

## 03 / PRESENTATION-LEVEL CONTROL

### FRAME GENERATION IS ONLY HALF THE PROBLEM.

Готовый промежуточный кадр должен не просто существовать в GPU-памяти. Он должен быть предъявлен дисплею в правильный момент.

При частоте обновления 90 Гц интервал между обновлениями составляет 11,111 мс.

Kedavra использует планировщик, связанный с циклами обновления Gamescope, для координации оригинальных и синтетических кадров.

**VBlank-aware scheduling**

Планировщик учитывает:

* время поступления оригинальных кадров;
* готовность GPU-вычислений;
* временные позиции синтетических изображений;
* текущую частоту дисплея;
* пропущенные слоты;
* повторные предъявления;
* изменения исходного FPS;
* смену сцены (через склейку кадры не смешиваются);
* восстановление после длительных разрывов кадрового потока.

**GPU execution & synchronization**

Промежуточные кадры создаются в Vulkan Compute pipeline, интегрированном с процессом композиции.

Такое расположение позволяет согласовывать генерацию с графическими операциями Gamescope и контролировать стоимость дополнительных вычислительных проходов. Если анализ движения систематически не успевает, генерация временно отключается и потом включается снова, а не ломает ритм.

**KMS-level diagnostics**

Трассировка событий вывода предоставляет данные для анализа кадрового ритма, пропусков и поведения планировщика под нагрузкой.

Архитектурная цель — стабильное предъявление полезных кадров при минимально необходимой дополнительной задержке.

Интерполяции нужен следующий настоящий кадр, поэтому изображение показывается примерно на один исходный кадр позже плюс время анализа. Реальная end-to-end latency зависит также от частоты оригинального рендеринга и дисплея, поэтому подлежит отдельному аппаратному измерению.

**GENERATE. SCHEDULE. PRESENT.**
**EVERY FRAME HAS A DEADLINE.**

---

## 04 / GFG AUTOPILOT

### CLOSED-LOOP PERFORMANCE OPTIMIZATION.

GSF Kedavra управляет кадровым конвейером.

GFG Autopilot управляет производительностью системы, обеспечивающей его работу.

CPU, GPU, игра, вычислительные шейдеры и композитор используют общий энергетический бюджет Steam Deck.

Оптимальная рабочая точка зависит от реальной нагрузки, стоимости генерации и доступной мощности.

GFG Autopilot объединяет Auto движка Kedavra и Autopilot GFG Extreme. Он выбирает рабочую точку (базовую частоту и множитель) и координирует решения с GFG Governor, который управляет TDP.

**Control loop**

```
              GAME + GSF KEDAVRA
                       │
                       ▼
                UNIFIED TELEMETRY
  Real FPS / Pacing / GPU time / CPU & GPU load
           Power / Temp / Clocks
                       │
                       ▼
                 GFG AUTOPILOT
             Operating Point Selection
                       │
                       ▼
                  GFG GOVERNOR
               TDP Optimization
                       │
                       ▼
                 STEAM DECK APU
                       │
                       └──── Feedback
```

**Operating principles**

**MEASURE** — Замер на полном TDP: какую частоту игра стабильно держит.
**LOCK** — Фиксация устойчивой рабочей точки (базовая частота + множитель).
**GUARD** — Страховка точки: Governor снижает TDP, пока точка держится, и возвращает мощность при первых признаках просадки.
**ADAPT** — Если точка не держится даже на полной мощности, переход на ступень ниже; со временем осторожная проверка ступени выше.
**STABILIZE** — Сохранение эффективной рабочей точки и ограничение ненужных вмешательств.

Governor стремится использовать минимально необходимый энергетический бюджет, достаточный для устойчивой работы игры и генератора.

**Распределение мощности между CPU и GPU**

Каждую секунду GFG измеряет загрузку самого занятого ядра CPU, загрузку GPU и его частоту и использует их на зафиксированной точке:

С 3.3 Governor по умолчанию управляет мощностью только через TDP, ради более ровного кадрового ритма; оба механизма включаются на вкладке Engine.

- **Power Split** (игра упирается в GPU): CPU и GPU делят один лимит мощности, поэтому GFG ступенями снижает максимальную частоту CPU (100 / 85 / 70 / 60 / 50 %, не ниже 1,6 ГГц) и отдаёт освободившиеся ватты GPU. Каждая ступень подтверждается окнами A/B/A; ограничение снимается сразу, если просели настоящие кадры или самое занятое ядро подошло к пределу.
- **Потолок частоты GPU** (игра упирается в CPU): когда предел задаёт CPU, а GPU загружен слабо, GFG снижает частоту GPU шагами по 100 МГц через штатное управление частотой GPU в SteamOS (ползунок в меню быстрого доступа) и оставляет шаг, только если частота кадров держится, а потребление APU падает.

Оба механизма работают только на зафиксированной точке при успокоившемся Governor, по одному, и каждое изменение перезапускает окна измерений. Собственные ограничения CPU и ручная частота GPU игрока всегда возвращаются и никогда не перезаписываются.

Снижение потребления, сопровождающееся ухудшением оригинального FPS, кадрового ритма или стабильности генерации, не считается успешной оптимизацией.

**EFFICIENCY WITHOUT SACRIFICING FRAME STABILITY.**

---

## 05 / UNIFIED CONTROL ARCHITECTURE

### TWO INTELLIGENT SYSTEMS. ONE CONTROL PLANE.

GFG Extreme и Kedavra используют специализированные управляющие алгоритмы.

Их ответственность разграничена на уровне системы.

| GSF Kedavra | GFG Extreme |
|---|---|
| Source FPS limiting | Operating point selection (Autopilot) |
| Generation multiplier | TDP optimization (Governor) |
| Motion estimation | Performance analysis |
| Frame reconstruction | APU power, temperature, CPU & GPU load telemetry |
| Presentation scheduling | Power Split (CPU clock) & GPU clock ceiling |
| | Thermal protection |
| GPU generation diagnostics | Operating-point history per game |
| Post filters & HUD layer | Filter, HUD and profile settings |
| Spatial Super Resolution | Automatic game resolution management and restoration |

Kedavra является владельцем FPS limiter и механизмов кадровой генерации.

GFG передаёт движку согласованную политику (множитель, базовую частоту, фильтры) и считает её применённой только после подтверждения от движка. GFG управляет энергетической политикой системы (TDP, ограничение частоты CPU и потолок частоты GPU).

При изменении базовой частоты или множителя Governor получает новую рабочую точку. Энергетические испытания не смешивают измерения несовместимых состояний.

Если другой инструмент (например, отдельный плагин GSF Kedavra) меняет те же настройки, GFG не вступает с ним в борьбу: он отступает и предлагает забрать управление.

**ONE OWNER PER CONTROL. ONE CONSISTENT SYSTEM STATE.**

---

## 06 / PERFORMANCE MODES

### EXPLICIT PRIORITIES. ADAPTIVE EXECUTION.

<p align="center"><img src="docs/img/card-modes.png" alt="Battery, Balanced, Quality and Autopilot" width="900"></p>

GFG Extreme предлагает четыре стратегии управления производительностью.

| Mode | Optimization objective |
|---|---|
| Autopilot | Один адаптивный режим: не выше 15 Вт, держит базу 35–40, если игра её тянет, минимум ×3, ×3.75 только если ×3 требует все 15 Вт или батарея садится |
| Battery | Приоритет эффективности: ×3.75 на 90 Гц (×2 на 60 Гц) и минимальный TDP, который её держит |
| Balanced | Самая высокая базовая частота, которую игра держит, без избыточных изменений; не ниже x3 |
| Quality | Приоритет оригинальных кадров и качества движения; не ниже x2.5 |

Стратегия определяет цели оптимизации.

Kedavra исполняет согласованную политику кадровой генерации, а Governor оценивает доступный энергетический бюджет.

Один и тот же целевой Output FPS может достигаться разными сочетаниями оригинальной частоты и множителя, но выбор учитывает их фактическую стоимость и качество.

Плагин запоминает каждую игру: на какой точке она держалась, её класс и медианы последних сессий. Знакомая игра сразу встаёт на свою точку, без повторного замера на полной мощности.

* **Лёгкие игры** (DuckTales, Terraria, Hades, Celeste и другие игры из встроенного списка или игры, которые на вашем Deck оказались лёгкими): 4–7 W и не выше ×2 в Balanced, Quality и Autopilot.
* **Тяжёлые игры** (The Witcher 3, Elden Ring, Cyberpunk 2077, Death Stranding и другие): сессия стартует с 15 W.
* **Док (TV)**: с внешним геймпадом важна задержка, поэтому выше ×3 там не идёт ни один режим. Высокий TDP на TV допустим, температура всё равно под контролем.
* **Steam Deck LCD**: 60 Гц или собственная частота разлоченной панели (например 75 Гц).

### МЫ БЕРЕЖЁМ ВАШ STEAM DECK.

SteamOS позволяет процессору часами работать при 85–89 °C. Мы с этим не согласны и хотим, чтобы ваш Deck прослужил дольше.
GFG Extreme намеренно сдерживает игры начиная с 80 °C, в любом режиме:

| Температура APU | Что делает GFG Extreme |
|---|---|
| 80 °C | Ни один режим не переходит на более тяжёлую точку: никаких лишних ватт ради лишних кадров |
| 85 °C | Потолок TDP снижается по ватту, пока Deck не остынет до 80 °C |
| 97 °C | TDP сразу падает до минимума |

В портативном режиме автоматическое управление ограничивает TDP значением 15 Вт; при подключении к док-станции допускается более высокий пользовательский предел с сохранением температурной защиты.

---

## 07 / IMAGE PROCESSING

### A UNIFIED VISUAL PIPELINE.

### Super Resolution

**Пространственная реконструкция фиксированного разрешения, встроенная в Gamescope.**

Super Resolution восстанавливает поддерживаемый SDR-кадр 1024×640 до 1280×800. Алгоритм намеренно специализирован под геометрию 5:4 экрана Steam Deck. Фиксированный коэффициент позволяет использовать предвычисленные сепарабельные операторы и блочную обработку на GPU.

```
              GAME FRAME · 1024×640
                        │
              Real / generated frame
                        │
             ┌──────────▼──────────┐
             │  SUPER RESOLUTION   │
             │                     │
             │  01  Geometry +     │
             │      adaptive seed  │
             │           ↓         │
             │  02  Source-guided  │
             │      reconstruction │
             │           ↓         │
             │  03  Fine structure │
             │      refinement     │
             └──────────┬──────────┘
                        │
              OUTPUT · 1280×800
                        │
                Composite + HUD
```

Каждая стадия работает с результатом предыдущей. Первая восстанавливает базовую геометрию и добавляет ограниченное детерминированное возмущение, зависящее от содержимого кадра. Вторая использует локальное направление структуры и исходный кадр для перераспределения деталей и уточнения границ. Третья анализирует полученные соседние пиксели на сетке 800p и уточняет тонкие структуры с контролем соответствия исходному кадру.

| Компонент | Реализация |
|---|---|
| Вход / выход | 1024×640 → 1280×800 |
| Масштаб | 1,25× по каждой оси |
| Архитектура | Три стадии пространственной реконструкции одного кадра (SR.8.1) |
| Начальное возмущение | Адаптивное, до 3,5% нормализованного диапазона |
| Вычисления GPU | Один проход; блоки 16×16 → 20×20 |
| Промежуточные данные | Общая память рабочей группы; без промежуточных глобальных текстур |
| Выход | Одна текстура 800p для штатной композиции |
| История кадров | Дополнительная история для SR не требуется |
| Совместимость | Поддерживаемый полноэкранный SDR; иначе упрощённый режим или обход |
| Включение | Graphics → Super Resolution → Auto |

**Как использовать:** обновите комплектный Gamescope в Setup, перезагрузите Deck, включите Auto и запустите игру из Steam. GFG автоматически запросит нужное разрешение. При выключении Auto восстанавливаются прежние настройки разрешения Steam.

Во время работы каскада отдельный проход Kedavra Focus отключается во избежание повторной обработки. Сохранённая настройка Focus не изменяется. Генерация кадров и управление питанием продолжают работать штатно.

**Ограничения.** Алгоритм может достраивать правдоподобные детали, но не гарантирует точное восстановление отсутствующей в источнике информации. Возможны усиление алиасинга и визуальные артефакты. Игра может проигнорировать запрос разрешения; HDR и несовместимые входы обходят специализированный каскад. Время GPU и экономия энергии не подтверждены для всех игр. Сообщения об ошибках принимаются через [GitHub Issues](https://github.com/wavessevaw/GFG-Extreme/issues/new/choose) и [Telegram](https://t.me/gfg_extreme).

GFG Extreme сохраняет систему графических фильтров, перенесённую внутрь Gamescope. vkBasalt больше не нужен.

Фильтры применяются после генерации к кадру, который выводится на экран. Анализ движения никогда не видит отфильтрованные пиксели, поэтому зерно и резкость не создают ложного движения. Настоящие и сгенерированные кадры получают одинаковую обработку, а HUD и оверлеи Steam остаются без фильтров.

**Color & Tone**
HDR Look · Vibrance · Colourfulness · Curves · Technicolor · Technicolor 2 · DPX · Levels Plus

**Sharpness & Anti-Aliasing**
CAS · DLS · Clarity · FXAA · SMAA

**Creative Processing**
Film Grain · Vignette · Chromatic Aberration · Deband · Noir · Sepia · Monochrome · Bleach Bypass · Cartoon · Nostalgia

Пресеты: Sharp · Vivid · HDR Look · Cinema · Noir · Retro · Smooth.

**Kedavra Focus (появился в GSF Kedavra 1.6.0; сохранён в 1.8.0).** Дополнительная интеллектуальная резкость с фиксированной интенсивностью и одним переключателем во вкладке Graphics. Работает с Vivid и другими цветовыми эффектами во всех режимах производительности, включая Battery и Autopilot. При включении Focus используется вместо CAS/DLS, а прежние настройки CAS/DLS сохраняются и возвращаются после отключения Focus. Обрабатывает только SDR, в HDR отключается.

Порядок графических проходов фиксирован: цвет и тон → резкость → сглаживание → финальные эффекты (виньетка, зерно, хроматическая аберрация).

Фильтры работают с закодированными значениями пикселей (sRGB), как в ReShade и vkBasalt. Двойного sRGB-декодирования нет.

**HDR.** HDR-игры (HDR10 PQ и scRGB) поддерживаются генерацией кадров. Цветовые фильтры — художественные SDR-эффекты и к HDR-кадрам не применяются. На HDR10 работают резкость, сглаживание и финальные эффекты, на scRGB фильтры не применяются. HDR Look — это SDR-фильтр «под HDR», а не режим HDR-вывода.

---

## 08 / OBSERVABILITY

### MEASURE THE PIPELINE. NOT JUST THE FPS.

<p align="center"><img src="docs/img/hud-rings-gfg3.png" alt="In-game HUD: minimal and standard" width="700"></p>

Единая телеметрия GFG Extreme охватывает оригинальный рендеринг, генерацию, предъявление кадров и аппаратные ресурсы.

| Metric | Description |
|---|---|
| Real FPS | Оригинальная производительность игры |
| Output FPS | Новые кадры на экране (настоящие + сгенерированные) |
| Effective Multiplier | Текущий режим генерации |
| Pace | Доля обновлений дисплея без повторов |
| KMS Flip Events | Зарегистрированные события предъявления |
| GPU Generation Time | Стоимость вычислений генератора и фильтров |
| APU Power Draw | Фактическое потребление APU |
| TDP Limit | Установленный энергетический бюджет |
| APU Temperature | Температура и тепловой запас |
| CPU / GPU Load | Загрузка самого занятого ядра CPU, загрузка и частота GPU |
| CPU Clock Cap / GPU Clock Ceiling | Текущий потолок частоты CPU (Power Split) и GPU |
| Autopilot State | Фаза управляющего контура (замер, фиксация, страховка, адаптация) |

Система разделяет внутренние события генерации и фактически подтверждённые события вывода.

Диагностические трассы позволяют исследовать пропуски кадров, переходы между рабочими точками, перегрузку GPU и эффективность изменения TDP.

Результаты аппаратных испытаний могут быть воспроизведены и сопоставлены с решениями управляющей системы.

**REAL METRICS. REPRODUCIBLE RESULTS.**

---

## 09 / NATIVE STEAMOS INTEGRATION

### ONE ENGINE. ONE INTERFACE.

<p align="center"><img src="docs/img/card-ring-sizes.png" alt="Tap the ring: Side, Classic, Compact, Arc" width="900"></p>

GFG Extreme 3 — единая система управления генерацией и производительностью через Decky Loader. Один zip, устанавливается из Decky, без скриптов в Desktop Mode.

Kedavra интегрируется на уровне Gamescope, поэтому в штатном Gaming Mode генерация не требует отдельной команды запуска для каждой игры.

**Core capabilities**

* Compositor-native frame generation, SDR and HDR.
* Kedavra Off / Auto / ×2 / ×3 / ×3.75 / Custom base FPS.
* GFG Governor & Autopilot.
* Adaptive TDP management.
* Per-game profiles.
* Графические фильтры и улучшение изображения после генерации, включая Kedavra Focus.
* Unified performance HUD (drawn by Gamescope, after generation).
* GPU and APU telemetry.
* Session diagnostics and Pace capture.
* Controlled Gamescope installation, automatic rollback and recovery.
* Системный профиль для игр: ставится и снимается вместе с движком.
* Settings migration from GFG Extreme 2.x (with a backup).

Целевая платформа: Steam Deck OLED / SteamOS.

Для работы нужен Gamescope с Kedavra, плагин ставит его сам. Установка проверяет систему, а загрузка, которую Gamescope Kedavra не подтвердил, автоматически откатывается к штатному композитору.

---

## 10 / ENGINEERING INDEPENDENCE

### OUR ENGINE. OUR FRAME PIPELINE. OUR ROADMAP.

GFG Extreme 3 использует собственное ядро кадровой генерации GSF Kedavra.

Алгоритмы оценки движения, реконструкции изображений и планирования синтетических кадров развиваются в рамках единой кодовой базы GFG / GSF.

Это обеспечивает независимость направления разработки генератора и позволяет непосредственно оптимизировать его взаимодействие с Gamescope, Vulkan и управляющими алгоритмами GFG.

**Technology stack**

| Subsystem | Technology |
|---|---|
| Frame Generation | GSF Kedavra |
| GPU Processing | Vulkan Compute |
| Motion Estimation | Multi-resolution |
| Frame Reconstruction | Motion-compensated |
| Scheduling | Gamescope / Kedavra |
| Presentation | DRM / KMS |
| Power Management | GFG Governor (TDP), Power Split, GPU clock ceiling |
| Intelligent Control | GFG Autopilot |
| Interface | Decky Loader |

Основные технологии остаются частью открытого графического стека Linux.

Разработка генератора, управление его вычислительной стоимостью и взаимодействие с системой предъявления кадров объединяются в одном проекте.

**A NEW ENGINE.**
**A NEW PRESENTATION MODEL.**
**A NEW FOUNDATION FOR GFG EXTREME.**

---

## GFG EXTREME 3.0.0

### THE COMPOSITOR-NATIVE GENERATION RELEASE.

Крупнейшее архитектурное обновление GFG Extreme объединяет собственную кадровую генерацию GSF Kedavra, управление предъявлением внутри Gamescope и интеллектуальную оптимизацию APU.

Версия 3.0.0 формирует единую платформу для дальнейшего развития GPU-реконструкции, кадрового планирования и энергетического управления на Steam Deck.

**NATIVE FRAME GENERATION.**
**PRESENTATION-LEVEL CONTROL.**
**INTELLIGENT POWER MANAGEMENT.**
**POWERED BY GSF KEDAVRA.**
**ENGINEERED FOR STEAM DECK.**

---

## Development & Validation

Результаты версии 3.0.0 оцениваются по измеримым характеристикам:

* Original FPS stability.
* Presentation interval P95/P99.
* Frame generation GPU cost.
* Missed presentation deadlines.
* End-to-end latency.
* APU power consumption.
* Image reconstruction quality (SDR and HDR).
* Long-session stability.

Целевые показатели и фактические бенчмарки сборки 3.0.0 (включая ×3.75 и HDR) публикуются после проверки на реальном оборудовании.

---

## Project

* Repository: https://github.com/wavessevaw/GFG-Extreme
* GSF Kedavra: https://github.com/wavessevaw/GSF_Kedavra
* Community: https://t.me/gfg_extreme
* Platform: Steam Deck / SteamOS
* License: GPL-3.0-or-later, с соблюдением лицензий используемых компонентов

README описывает официальный релиз GFG Extreme 4.0.0 с GSF Kedavra 1.9.0-sr.8.1. [Исходники релиза](https://github.com/wavessevaw/GFG-Extreme/tree/v4.0.0) · [Тесты движка](https://github.com/wavessevaw/GSF_Kedavra/actions/runs/46273991011).

---

<div align="center">

<img src="docs/img/logo.png" alt="GFG Extreme" width="56">

<sub>GFG EXTREME 4.0.0 · POWERED BY GSF KEDAVRA · Сделано для Steam Deck · GPL-3.0-or-later</sub>

</div>
