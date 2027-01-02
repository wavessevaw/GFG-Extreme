# GFG Extreme 5.0.0 Lite · Eclipse + Flux · R2

[Download GFG-Extreme-v5_0_0-Lite-r2.zip](https://github.com/wavessevaw/GFG-Extreme/releases/download/v5.0.0-Lite-r2/GFG-Extreme-v5_0_0-Lite-r2.zip) · [SHA-256](https://github.com/wavessevaw/GFG-Extreme/releases/download/v5.0.0-Lite-r2/SHA256SUMS.txt) · [Engine source](https://github.com/wavessevaw/GSF_Kedavra/tree/01dcf012c9e44dc9075c1075e68eadabb952ea34/kedavra) · [Validation and raw data](https://github.com/wavessevaw/GFG-Extreme/tree/v5.0.0-Lite-r2/validation)

## English

### 5.0.0 reissue · R2

**If installation stopped at “need 10 MiB, available 7 MiB”**, install the **-r2.zip** through Decky over the same edition. Reopen GFG, choose **Try again** or **Install engine** if prompted and reboot after installation. Decky still displays 5.0.0. A working 5.0.0 engine can stay in place.

The installer keeps the license notices in the Decky package, shares identical installed libraries and stages only the required files. When new libraries cannot fit in /var, it can store them in a protected directory on a separate /home partition. Gamescope and the loader stay in /var. Insufficient space or a failed preflight leaves the previous engine in place. Do not delete system files.

Both ZIPs passed sandboxed fresh install, reinstall, upgrade from 4.1.2 and edition changes with 7 MiB of simulated free space on /var and space on /home. The actual loader and packaged binaries ran. SteamOS boot and physical storage conditions still require device verification.

**Lite Autopilot at 90 Hz** can move back up after a demanding scene. Flux now distinguishes holding the current base from passing a higher one. A short power increase of up to 3 W stays within the existing ceiling and is reversed on a failed trial. The higher rate must sustain the stricter output and pacing checks. Battery keeps its 30 FPS target. The 60 Hz policy is unchanged.

Across five virtual scene transitions the original Lite did not lock 45 FPS again within 20 minutes. R2 locked 45 in 65–71 seconds. Higher native rates can increase draw. In the 12-scenario Autopilot replay the modeled averages rose from 31.31 to 32.89 native FPS and from 12.33 to 13.13 W.

**Eclipse interpolation in Gamescope.** Kedavra analyses two real frames, tracks camera motion with Pulse and reconstructs the views between them. The compositor reports real frames, generated frames and repeats separately. Stick input can support a camera estimate when the picture agrees. Optical generation works without game integration.

**Lite** keeps the green Dash and four profiles. It runs the same Gamescope executable as Eclipse 3.0.0 Direct, with a matching Lite installer and the new power controller.

### Flux · power control around a playable base

Start with **Battery, Auto, 90 Hz**. The usual target is 30 native FPS. In Battery or Autopilot with an automatic 27–30 FPS point at 80–90 Hz, Flux can use margin down to 27 FPS while checking the actual stream. A stable 27 FPS alone does not justify another power cut. At 60 Hz the controller protects the tighter 30 FPS cadence. Quality skips regular downshifts.

* A compact neural network trained on synthetic workloads estimates the risk of the next step. The controller checks native FPS, on-time unique presentation, measured APU draw and temperature.
* A normal trial lowers the limit by 1 W. Only substantial unused headroom with low estimated risk and strong delivery allows a step of up to 3 W. Five fresh readings after settling decide whether to keep it. A regression triggers restoration and a longer wait before another trial.
* Flux pauses on ambiguous measurements and respects thermal protection and external power changes. The Eclipse card shows its current state.

### Direct · optional game data

On the library page of a supported **offline game without anti-cheat**, enable **Direct · offline** and restart the game. The plugin handles compatible Steam launch options for that game. Unrecognised command lines stay untouched. Do not enable Direct for protected games. The 64-bit Vulkan layer can supply compatible depth and motion hints in SDR, including through supported Proton paths. Availability depends on how the game renders.

**Optical** uses image motion. **Checking** means packets arrived. **Matched** confirms a recent match to the image pair. A match does not guarantee both depth and motion vectors.

### What was tested

Battery at 90 Hz, [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) → 5.0.0, twelve virtual runs of 300 seconds each. In order, the figures show simulated APU draw, average native FPS and total time below 27 FPS.

**11.641 → 11.484 W · 28.911 → 28.695 FPS · 408 → 313 s**

The lower draw came with a slightly lower average base. At 60 Hz the simulated draw increased. [All workloads, limitations and the Deck procedure](https://github.com/wavessevaw/GFG-Extreme/tree/v5.0.0-Lite-r2/validation) are included. Software Vulkan and virtual power tests cannot establish actual battery savings or a sustained 90 FPS.

### Install or update

1. Download the **GFG-Extreme-v5_0_0-Lite-r2.zip** asset. Use one GFG edition at a time. Turn off Direct for enabled titles before switching editions or uninstalling.
2. Install the ZIP through Decky Loader's developer menu. Open GFG, install or replace the bundled Kedavra engine and reboot.
3. Choose Battery with automatic frame generation. Direct is optional. To roll back, reinstall [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite), replace the engine with its bundled version and reboot.

---

## Русский

### Перевыпуск 5.0.0 · R2

**Если установка остановилась на «need 10 MiB, available 7 MiB»**, установите **-r2.zip** через Decky поверх той же редакции. Откройте плагин заново, нажмите **Try again** или **Install engine**, если кнопка появилась, и перезагрузите устройство после установки. В Decky останется версия 5.0.0. Уже работающий движок 5.0.0 можно оставить.

Лицензии остаются в пакете Decky. Установщик повторно использует идентичные библиотеки. Если новые библиотеки не помещаются в /var, он может разместить их в защищённом каталоге отдельного раздела /home. Gamescope и загрузчик остаются в /var. Если места по-прежнему недостаточно или проверка завершилась ошибкой, прежний движок сохраняется. Удалять системные файлы не нужно.

На обоих ZIP проверены чистая установка, повторная установка, обновление с 4.1.2 и смена редакции при смоделированных 7 МиБ в /var и наличии места в /home. Проверка запускала комплектный загрузчик и бинарные файлы. Реальную загрузку SteamOS и работу накопителя нужно проверить на устройстве.

**Autopilot Lite при 90 Гц** снова может поднимать базу после тяжёлой сцены. Flux разделяет условия удержания текущей частоты и перехода на следующую. Во время короткой проверки он может добавить до 3 Вт в пределах разрешённой мощности и возвращает прежний лимит при неудаче. Для повышения базы остаются строгие требования к частоте и равномерности вывода. Цель Battery в 30 FPS и режим 60 Гц сохранены.

В пяти виртуальных прогонах исходная Lite не смогла вернуться к устойчивой цели 45 FPS за 20 минут. R2 закрепила её через 65–71 секунду. Повышение базы может потребовать больше энергии. В 12 сценариях Autopilot средняя база выросла с 31,31 до 32,89 FPS, а расчётная мощность — с 12,33 до 13,13 Вт.

**Интерполяция Eclipse внутри Gamescope.** Kedavra анализирует пару реальных кадров и восстанавливает промежуточные положения сцены. Pulse использует стики для уточнения движения камеры, когда его подтверждает изображение. Композитор раздельно учитывает реальные кадры, сгенерированные кадры и повторы. Базовая генерация работает без подключения к игре.

В **Lite** сохранены зелёная панель Dash и четыре профиля. Исполняемый файл Gamescope совпадает с Eclipse 3.0.0 Direct. В комплект входят установщик Lite и новый Governor.

### Flux · управление питанием

Начните с **Battery, Auto, 90 Гц**. Обычная цель составляет 30 базовых FPS. В Battery и Autopilot при автоматической цели 27–30 FPS и частоте 80–90 Гц Flux может использовать запас до 27 FPS, пока сохраняется ровная подача. Если игра уже едва удерживает 27 FPS, снижать лимит дальше опасно. Для 60 Гц выбран более строгий режим с ориентиром на 30 базовых FPS. В Quality нет регулярных проб на снижение.

* Небольшая нейросеть обучена на синтетических нагрузках. Она оценивает риск следующего шага. Решение принимает контроллер с учётом базового FPS, своевременных уникальных кадров, показаний мощности APU и температуры.
* Обычный шаг составляет 1 Вт. До 3 Вт можно снять при большом неиспользуемом запасе, низком риске и стабильном выводе. После стабилизации Flux проверяет пять свежих замеров. При ухудшении он возвращает прежний лимит и откладывает повторную попытку.
* При сомнительных показаниях проверки приостанавливаются. Сохраняются тепловая защита и приоритет внешней настройки мощности. Текущее состояние видно в карточке Eclipse.

### Direct · данные игры

На странице поддерживаемой **офлайн-игры без античита** включите **Direct · offline** и перезапустите игру. Плагин сам добавит параметр в совместимую команду запуска этой игры. Сложные неподдерживаемые команды останутся без изменений. Для защищённых игр Direct включать нельзя. Слой Vulkan для 64-битных игр может передавать глубину и подсказки движения в SDR, в том числе через совместимые пути Proton. Доступность зависит от игры.

**Optical** означает анализ изображения. **Checking** показывает получение пакетов. **Matched** подтверждает недавнее совпадение данных с парой кадров. Совпадение само по себе не гарантирует наличия сразу обоих видов данных.

### Проверка

Battery, 90 Гц, [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite) → 5.0.0. В 12 виртуальных сценариях по 300 секунд сравнивались средняя мощность APU по модели, средний базовый FPS и суммарное время ниже 27 FPS.

**11.641 → 11.484 Вт · 28.911 → 28.695 FPS · 408 → 313 с**

В симуляции средний базовый FPS немного снизился вместе с расходом. При 60 Гц расход вырос. [Все сценарии, ограничения и методика проверки](https://github.com/wavessevaw/GFG-Extreme/tree/v5.0.0-Lite-r2/validation) доступны в исходниках. Экономия заряда и стабильные 90 FPS на физическом Steam Deck пока не подтверждены.

### Установка и обновление

1. Скачайте **GFG-Extreme-v5_0_0-Lite-r2.zip**. Используйте одну редакцию GFG. Перед сменой редакции или удалением отключите Direct в тех играх, где его включали.
2. Установите ZIP через меню разработчика Decky Loader. Откройте плагин, установите или замените комплектный движок Kedavra и перезагрузите устройство.
3. Выберите Battery с автоматическим режимом генерации. Для отката установите [4.1.2 Lite](https://github.com/wavessevaw/GFG-Extreme/releases/tag/v4.1.2-Lite), замените движок на комплектный из этой версии и перезагрузитесь.
