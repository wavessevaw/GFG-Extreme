![GFG Eclipse 2.0.0 Sonic · fastest frame generation · Steam Deck OLED 90 Hz mode](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/sonic.png)

[**Download Sonic for Decky**](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/SHA256SUMS.txt) · [English guide](https://github.com/wavessevaw/GFG-Extreme/blob/v2.0.0-Eclipse/README.md) · [По-русски](https://github.com/wavessevaw/GFG-Extreme/blob/v2.0.0-Eclipse/README.ru.md)

**Turn the camera. Let go of the stick. Change direction.** Sonic brings those three moments into the same timing system. GSF Kedavra follows what the game actually rendered, checks the latest stick movement and decides what belongs on the next refresh.

> **“fastest frame generation”** is the launch line for **Steam Deck OLED in 90 Hz mode**, targeting **45 → 90 FPS**. It describes the highest refresh mode in Eclipse. No comparative hardware speed record is claimed.

## One switch, two ways to fill the gap

Set the display rate in SteamOS and turn on **Eclipse** in Decky. The engine selects the timing policy automatically. SteamOS keeps control of power and clocks.

| Display | Game cap | Output target | What happens when a frame is late |
|---|---:|---:|---|
| OLED · 90 Hz | 45 FPS | 90 FPS | A confirmed turn can continue briefly through a missed refresh. |
| OLED · 80 Hz | 40 FPS | 80 FPS | The same hybrid timing follows the 12.5 ms refresh interval. |
| LCD or OLED · 60 Hz | 30 FPS | 60 FPS | Wait for a real pair. Insert one midpoint, or up to two views during a dip. |

![Animated display timeline. Teal squares are game frames, violet circles are interpolations and gold diamonds are short projections.](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/clock.gif)

*Timing schematic, slowed down. The upper row follows a 90 Hz replay. The lower row shows the 60 Hz transition from one midpoint to two thirds.*

### Motion Lock · steadier turns

At 90 and 80 Hz, interpolation normally fills the space between real frames. When the game falls behind, Sonic can extrapolate from real images. As the next frame arrives, it accounts for the camera travel already shown. Generated frames never become new motion references.

Since [Eclipse 1.0.2](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v1.0.2-Eclipse), **Motion Lock** can keep a turn on a consistent one- or two-refresh offset. Sonic checks its earlier prediction against the next measured camera movement. Close agreement can allow a third short projection. A reversal, a cut or GPU pressure can end prediction early. A separate timing check compares recent motion by source rate and direction to reduce alternating long and short steps.

### Oracle + Resonance · detail in motion

![A camera pan, a separate foreground object, the Oracle grid and selective detail restoration](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/vision.png)

**Oracle** checks how well the camera model explains the next real SDR image across a 16 × 16 grid. **Resonance** uses that evidence to restore a limited amount of fine contrast in eligible interpolations. It backs off on conflicting surfaces and leaves the central sight area and HDR outside this correction.

A moving hand, a stationary reticle and the background can all cross the same small region. Kedavra checks nearby movement and visibility in both real images before choosing a surface. A short directional blur can follow turn speed on eligible real and generated views in hybrid mode.

### Kedavra Pulse 2.0 · turn, release, brake

![Animated schematic of right-stick input, screen motion, direction checks and braking on release](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/pulse.gif)

On a confirmed SDR turn at 90 or 80 Hz, recent right-stick input can advance the camera view slightly. Releasing or reversing the stick can shorten the prediction. Detected aiming or firing blocks the extra camera advance. Pulse reads input without injecting commands into the game.

### 60 Hz · interpolation only

Both real frames must be available. At 30 game FPS, Sonic places a view halfway between them. At 20 FPS, the same measured motion field can produce views at one third and two thirds. **No extrapolation, no stick-based camera advance and no third insertion.**

The two-refresh presentation offset is about **33.3 ms**, one refresh longer than a single-tick path. Below 20 sustained game FPS, repeats are unavoidable. This offset is only one part of input latency.

## The Decky panel

| OLED · 90 Hz | LCD / OLED · 60 Hz |
|:---:|:---:|
| <img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel90.png" width="285" alt="Eclipse hybrid panel and Pulse with demo values"> | <img src="https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/v2.0.0-Eclipse/docs/sonic/panel60.png" width="285" alt="Eclipse interpolation-only panel with demo values"> |

*Original frontend with demonstration data. FPS counts confirmed fresh presentations. REAL tracks incoming game frames. PACE reports how often a fresh frame reached its slot on time.*

## Install or update

1. Close the game. Install the [Decky ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip) directly via **Decky → Settings → Developer → Install Plugin from ZIP**. Keep the ZIP packed.
2. Open **GFG Eclipse**. Choose **Update engine** when coming from 1.0.2, **Install engine** for a fresh install or **Replace engine** if prompted. Select **Reboot now**.
3. Set the SteamOS display refresh rate. Launch an offline game without anti-cheat and enable **Eclipse**. At 60 Hz, check for **INTERPOLATION ONLY**.

Switching from Pro, Lite or standalone Kedavra? Disable the old mode, let its power settings restore, uninstall it and reboot first. The editions share the Gamescope path. The installer checks free space on the filesystem backing `/var/lib/kedavra` and avoids copying bundled licence texts there twice.

<details>
<summary><b>What we verified against the official Eclipse 1.0.2 release</b></summary>

The installer passed isolated upgrade, rollback and removal tests. All six shader modules matched the packaged executable. In a synthetic camera pan on software Vulkan, average luma error on irregular 90 Hz input fell from **5.60 to 4.67** on a 0–255 scale. At 60 Hz with long gaps it rose from **6.13 to 11.06** as Sonic held the view where prediction used to fill the gap. Steady half-rate runs also showed slightly higher error.

[All six comparisons, per-frame measurements and reproduction steps](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse/docs/sonic/checks)

These results describe image reconstruction in one test scene. They cannot establish sustained FPS, input latency, power use or a speed ranking on Steam Deck. Thin edges, sudden recoil and scene changes can still produce visible errors.
</details>

<details>
<summary><b>Русский · GFG Eclipse 2.0.0 Sonic</b></summary>

**«fastest frame generation»** — слоган режима **90 Гц на Steam Deck OLED** с целью **45 → 90 FPS**. Это самая высокая частота экрана, которую поддерживает Eclipse. Сравнительный рекорд скорости на устройстве не заявлен.

**90 и 80 Гц.** В обычном режиме движок вставляет промежуточный кадр между двумя реальными. Если игра опаздывает, он может ненадолго продолжить подтверждённое движение камеры. Когда приходит следующий кадр, движок учитывает уже показанное смещение. При 80 Гц цель составляет 40 → 80 FPS.

**Motion Lock** удерживает задержку показа в один или два такта на протяжении поворота. По сравнению с Eclipse 1.0.2 движок сверяет прогноз со следующим реальным движением камеры. При устойчивом совпадении возможен третий короткий прогноз. При смене направления или перегрузке движок может прекратить прогнозирование раньше.

**Oracle и Resonance.** В гибридном режиме SDR движок проверяет движение по сетке 16 × 16 и выборочно восстанавливает мелкие контрастные детали. Центральная область прицела и HDR исключены из этой коррекции. Для оружия, рук и персонажей движок отдельно проверяет локальное движение и видимость в обоих реальных кадрах.

**Kedavra Pulse 2.0** учитывает свежие показания правого стика при подтверждённом повороте. Отпускание стика или смена направления могут сократить прогноз. При обнаружении прицеливания или стрельбы движок отключает дополнительное смещение камеры.

**60 Гц на LCD и OLED.** Только интерполяция. При 30 FPS между кадрами игры появляется одна вставка, при 20 FPS — до двух по одной паре исходных изображений. Экстраполяция и коррекция камеры по стику отключены. Сдвиг показа составляет около 33,3 мс, на 16,7 мс больше однотактового режима. Ниже 20 FPS возможны повторы.

**Обновление с 1.0.2.** Закройте игру, установите [ZIP](https://github.com/wavessevaw/GFG-Extreme/releases/download/v2.0.0-Eclipse/GFG-Eclipse-2.0.0.zip) через Decky без распаковки. Откройте Eclipse, выберите **Update engine → Reboot now**. Для первой установки используйте **Install engine**. После перезагрузки выставьте частоту экрана в SteamOS и включите Eclipse. Управление TDP остаётся за SteamOS.

[Инструкция, переключение редакций и откат](https://github.com/wavessevaw/GFG-Extreme/blob/v2.0.0-Eclipse/README.ru.md) · [Сравнение с 1.0.2](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse/docs/sonic/checks)

На иллюстрациях панели показаны демонстрационные данные. В синтетическом тесте при неравномерной подаче на 90 Гц ошибка яркости снизилась, а на 60 Гц при долгих паузах выросла. Результаты программного Vulkan не подтверждают скорость, плавность или задержку управления на физическом Steam Deck.
</details>

[GSF Kedavra source](https://github.com/wavessevaw/GSF_Kedavra/tree/190f8168249628b8a16cbc5b85a1d477e1f93dec) · [Eclipse source](https://github.com/wavessevaw/GFG-Extreme/tree/v2.0.0-Eclipse) · [All editions](https://github.com/wavessevaw/GFG-Extreme#editions)
