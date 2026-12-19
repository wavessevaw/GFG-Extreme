# GFG Extreme Lite 4.1.3 · Predictive 3

[Скачать ZIP для Decky](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/experiment/predictive-3-qa/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_3.zip) · [SHA-256](SHA256SUMS.txt)

Экспериментальная сборка для Steam Deck OLED. Закрой игру и установи ZIP через Decky Loader. В GFG Extreme Lite обнови движок через **Update engine** или **Replace engine**. При первой установке выбери **Install engine**. Нажми **Reboot now**. Для отката установи ZIP предыдущего этапа, замени движок и перезагрузи консоль.

## История тестовых сборок

| Этап | Что проверяем | Decky | GSF Kedavra | Установщик |
|---|---|---|---|---|
| Predictive 1 | Прогноз по истории реальных кадров | [fd5f015](https://github.com/wavessevaw/GFG-Extreme/tree/fd5f0151c82bc46328d3c42d28152cf3d361720b) | [ba53e6d](https://github.com/wavessevaw/GSF_Kedavra/tree/ba53e6d94bdc7f4ffee51c3e6207239c474577f2) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/c51c302200b5dc8997ffd6ef517cc1b9b91d27ba/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_1.zip) |
| Predictive 2 | Ритм вывода и коррекция движения при поступлении кадра | [6bb802c](https://github.com/wavessevaw/GFG-Extreme/tree/6bb802cda54d8a7e5571a4ae1a6b2856203289fd) | [a1ce58b](https://github.com/wavessevaw/GSF_Kedavra/tree/a1ce58b39bd85db7536ee7d481abab52ed9b0ad2) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/2eed3b6feba2b22a8aa9ec680d4f3ea4ad1284a8/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_2.zip) |
| Predictive 3 | Повороты камеры, границы объектов, тонкие штрихи и смена сцены | [9a7e4e6](https://github.com/wavessevaw/GFG-Extreme/tree/9a7e4e6417ee3025ff1f9b37f5745e320b7c7d27) | [dc9b54b](https://github.com/wavessevaw/GSF_Kedavra/tree/dc9b54b364686a421231a560fa35abce3f919f7f) | [ZIP](https://raw.githubusercontent.com/wavessevaw/GFG-Extreme/experiment/predictive-3-qa/test-builds/GFG-Extreme-v4_1_3-Lite_predictive_3.zip) |

Predictive 3 собран локально. На 204 промежуточных кадрах двух фрагментов Freedoom в программном Vulkan средняя ошибка RGB8 снизилась с 13,168 до 12,728 относительно Predictive 2. Полных совпадений с предыдущим изображением стало 46 вместо 40. При позднем поступлении реального кадра возможен обратный шаг камеры. Плавность, задержка и энергопотребление на физическом Steam Deck OLED пока не подтверждены.
