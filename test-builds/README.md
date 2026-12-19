# GFG Extreme Lite 4.1.3 · Predictive 4

[Скачать ZIP для Decky](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/experiment/predictive-4-qa/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_4.zip) · [SHA-256](SHA256SUMS.txt)

Экспериментальная сборка для Steam Deck OLED. Закрой игру и установи ZIP через Decky Loader. В GFG Extreme Lite обнови движок через **Update engine** или **Replace engine**. При первой установке выбери **Install engine**. Нажми **Reboot now**. Для отката установи ZIP предыдущего этапа, замени движок и перезагрузи консоль.

## История тестовых сборок

| Этап | Что проверяем | Decky | GSF Kedavra | Установщик |
|---|---|---|---|---|
| Predictive 1 | Прогноз по истории реальных кадров | [fd5f015](https://github.com/wavessevaw/GFG-Extreme/tree/fd5f0151c82bc46328d3c42d28152cf3d361720b) | [ba53e6d](https://github.com/wavessevaw/GSF_Kedavra/tree/ba53e6d94bdc7f4ffee51c3e6207239c474577f2) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/c51c302200b5dc8997ffd6ef517cc1b9b91d27ba/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_1.zip) |
| Predictive 2 | Ритм вывода и коррекция движения при поступлении кадра | [6bb802c](https://github.com/wavessevaw/GFG-Extreme/tree/6bb802cda54d8a7e5571a4ae1a6b2856203289fd) | [a1ce58b](https://github.com/wavessevaw/GSF_Kedavra/tree/a1ce58b39bd85db7536ee7d481abab52ed9b0ad2) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/2eed3b6feba2b22a8aa9ec680d4f3ea4ad1284a8/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_2.zip) |
| Predictive 3 | Повороты камеры, границы объектов, тонкие штрихи и смена сцены | [9a7e4e6](https://github.com/wavessevaw/GFG-Extreme/tree/9a7e4e6417ee3025ff1f9b37f5745e320b7c7d27) | [dc9b54b](https://github.com/wavessevaw/GSF_Kedavra/tree/dc9b54b364686a421231a560fa35abce3f919f7f) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/fcaa65205d8eff944fbcbb2a2f9c333ae746ff69/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_3.zip) |
| Predictive 4 | Перспектива поворота, границы силуэта, ускорение камеры | [74e25e0](https://github.com/wavessevaw/GFG-Extreme/tree/74e25e0e2babb5a8a0e86b9f412c33c64511825d) | [a4497a2](https://github.com/wavessevaw/GSF_Kedavra/tree/a4497a257e3235977073ea3aa455092f1f38af81) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/experiment/predictive-4-qa/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_4.zip) |

## Что изменилось

При панорамировании точка на краю экрана может двигаться быстрее точки в центре. Движок оценивает это изменение по 256 участкам кадра и уточняет скорость по 64 парам наблюдений. Если по разные стороны силуэта движение расходится, он проверяет альтернативы по обоим кадрам. При резкой смене сцены обратная проверка движения помогает отбросить ложное совпадение и во второй промежуточной фазе.

Изменения общие для всех четырёх игровых режимов. Расписание вывода, ограничитель ожидания, Governor и интерфейс сохранены. Новых проходов и полноэкранных буферов нет. В статистику пары добавлен один тексель RGBA16F. Шейдеры стали сложнее. Возможна дополнительная нагрузка на GPU.

## Проверки

Локальная сборка для тестирования. Проверка на программном Vulkan, Mesa llvmpipe 25.0.7, 1280×800. В [таблицах](evidence/) p3f соответствует Predictive 3, p4i — Predictive 4. Пропущенные при подаче изображения использовались как эталон.

| Синтетические повороты, 77 промежуточных кадров | Predictive 3 | Predictive 4 |
|---|---:|---:|
| Ложные пиксели силуэта за пределами эталонной маски, в среднем на кадр | 2845 | 1307 |
| Пропущенные пиксели внутри силуэта | 1601 | 1286 |
| Изменение ошибки зелёного канала на текстуре справа | 24,05 | 12,67 |
| Скачки ошибки на границах сетки 4×4 свыше 32 уровней | 53 708 | 20 838 |

Последние два показателя отражают риск мерцания и блочности. Они не измеряют субъективную плавность. Временная метрика учитывает и возврат к реальному кадру. На сцене track с двумя планами фона шлейф сократился, но показатель мерцания немного вырос с 20,14 до 20,19, а число скачков с 53 182 до 53 826. В сцене с ускорением стало больше пропусков внутри силуэта. Во всех семи сценах результаты доступны [по отдельности](evidence/turns.txt).

На 204 промежуточных кадрах из двух записей Freedoom DEMO1 эффект скромнее. Средняя абсолютная ошибка RGB8 снизилась с 12,728 до 12,674, ошибка временных изменений зелёного канала с 23,032 до 22,926. Число полных совпадений с предыдущим изображением составило 46 и 45. В смешанном наборе из 182 кадров ошибка RGB8 снизилась с 4,330 до 4,234. В отдельных сценах она выросла, включая вращение вокруг оптической оси (2,31 → 2,45) и наезд камеры (2,39 → 2,47).

Проверены установщик и откат в изолированных каталогах, интерфейс Chromium, прицел, резкие остановки, смена сцены, PQ и scRGB. При опоздании реального кадра прогноз способен пройти точку остановки. Статистика компиляции ACO для VANGOGH в evidence/aco.txt не показывает проливов VGPR. Время в CSV относится к раздельным программным прогонам с разной загрузкой CPU. На физическом Steam Deck OLED частота уникальных кадров, энергопотребление, задержка и стабильность пока не проверены.

## Как повторить сравнение поворотов

Для запуска нужны Linux, Vulkan, заголовки Vulkan, glslangValidator, spirv-val, компилятор C, Python и NumPy. Выполнить из корня GSF_Kedavra на ревизии a4497a257e3235977073ea3aa455092f1f38af81, имея в истории Predictive 3. Сценарий использует 1280×800, один или два промежуточных кадра. На обычной установке игры ничего запускать в терминале не нужно.

```bash
set -eu
d=$(mktemp -d)
mkdir -p "$d/base"
git archive dc9b54b364686a421231a560fa35abce3f919f7f kedavra | tar -xf - -C "$d/base"
bash "$d/base/kedavra/predictive/compile2.sh" "$d/p3f"
bash kedavra/predictive/compile2.sh "$d/p4i"
bash kedavra/predictive/build.sh "$d"
for v in p3f p4i; do python3 kedavra/predictive/turn.py "$d" "$v"; done
python3 kedavra/predictive/turn_checks.py "$d" p3f p4i
echo "$d"
```
