# Rainy75 Studio + Open ZMK

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

Открытая прошивка и локальная панель управления для **Wobkey Rainy75 Pro** на macOS.

Репозиторий объединяет проверенный на реальном железе порт ZMK и **Rainy75 Studio** —
локальное веб-приложение для поклавишной RGB-подсветки, потоковых анимаций,
переключения macOS/Windows, профилей и визуализации активности GitHub.

> [!WARNING]
> Установка неофициальной прошивки всегда связана с риском. Собирай образ строго под
> свою раскладку ANSI или ISO, заранее подготовь проверенный образ заводской прошивки и
> прочитай инструкцию по установке. Проект не связан с Wobkey, Telink или Evision.

## Что поддерживается

| Возможность | Статус |
|---|---|
| USB-клавиатура | Да |
| Bluetooth LE | Да, три профиля |
| Заводской 2.4 GHz донгл | **Нет** на открытой прошивке |
| ANSI / ISO | Да |
| Поклавишная RGB-подсветка | Да |
| Передача полного RGB-кадра | Да |
| Локальный интерфейс на macOS | Да |
| Режимы macOS / Windows | Да |
| ZMK Studio | Да, через Bluetooth |
| Безопасное обновление | MCUboot test/revert |
| Возврат на stock | Да, с локально извлечённым образом |

На заводской прошивке Rainy75 Studio тоже работает, но доступны только общий цвет,
яркость, скорость и встроенные эффекты. Поклавишная подсветка требует открытую прошивку.

## Основные возможности

- RGB framebuffer на 83 логические позиции;
- поклавишный редактор с рисованием мышью;
- пользовательские анимации, генерируемые на Mac примерно в 20 FPS;
- переключение macOS/Windows на сайте и через `Fn + M`;
- сохранение выбранного режима после перезагрузки;
- корректный системный F-ряд macOS;
- календарь contributions GitHub на сайте и на физической клавиатуре;
- контрастная шкала для пользователей с нарушением цветового зрения:
  - выключено;
  - тёмно-синий;
  - яркий синий;
  - янтарный;
  - белый;
- физический календарь: пять недель по семь дней, `Пн -> Вс`;
- нативный OTA-транспорт macOS через `IOHIDDevice`;
- откат MCUboot при неудачном обновлении.

## Ограничения

Прошивка рассчитана на Rainy75 Pro с MCU Telink TLSR9511/B91. Всегда выбирай сборку,
совпадающую с физической раскладкой клавиатуры.

После установки open ZMK продолжают работать **USB и Bluetooth**, но заводской протокол
2.4 GHz не реализован. Донгл снова заработает после возврата на stock-прошивку.

В репозиторий намеренно не входят:

- заводские образы прошивки;
- проприетарные библиотеки Telink;
- updater-файлы производителя;
- Ghidra-проекты и извлечённые бинарники;
- `.env` и GitHub-токены;
- готовые бинарные релизы.

См. [NOTICE](NOTICE) и [SECURITY.md](SECURITY.md).

## Быстрый запуск Rainy75 Studio

Требования:

- macOS;
- Python 3;
- Xcode Command Line Tools (`swiftc`);
- USB-C для потоковой поклавишной подсветки.

```bash
git clone https://github.com/Code-Wizard-Wilson/rainy75-studio.git
cd rainy75-studio
cp studio/.env.example studio/.env
./studio/start.command
```

Откроется:

```text
http://127.0.0.1:7575
```

Docker при обычном использовании **не нужен**. Он используется только для сборки новой
прошивки. Локальный Python-сервер должен работать для потоковых анимаций и live-интеграций.

Индекс документации: [docs/README.md](docs/README.md).

Подробности: [docs/studio.ru.md](docs/studio.ru.md).

## Установка open ZMK с macOS

Сначала прочитай [INSTALL.ru.md](INSTALL.ru.md) и
[docs/macos-studio.ru.md](docs/macos-studio.ru.md).

Общий порядок:

1. Скачай официальный updater и извлеки локальный recovery-образ.
2. Подключи клавиатуру по USB-C и включи проводной режим.
3. Собери правильную раскладку:

   ```bash
   LAYOUT=ansi ./docker-build.sh
   # или
   LAYOUT=iso ./docker-build.sh
   ```

4. Запусти защищённый установщик:

   ```bash
   ./install_zmk_macos.sh --layout ansi
   # или
   ./install_zmk_macos.sh --layout iso
   ```

Установщик проверяет раскладку, USB VID/PID, SHA-256 stock-образа, bridge и финальный
образ. Запись выполняется в два этапа:

1. stock HID OTA -> временный bridge;
2. bridge serial management -> MCUboot + ZMK.

Не отключай питание во время записи или обратной проверки блоков.

## Режимы macOS и Windows

- macOS включён по умолчанию после загрузки;
- Windows меняет Command/Option на Win/Alt;
- переключение: `Fn + M` или **Device -> Host mode** на сайте;
- выбор сохраняется во flash-памяти клавиатуры.

### F-ряд в macOS

| Клавиша | Режим macOS | С удержанием `Fn` |
|---|---|---|
| F1 / F2 | яркость экрана - / + | обычные F1 / F2 |
| F3 | Mission Control | F3 |
| F4 | обзор приложений | F4 |
| F5 / F6 | F5 / F6 | F5 / F6 |
| F7 / F8 / F9 | назад / play-pause / вперёд | F7 / F8 / F9 |
| F10 / F11 / F12 | mute / громкость - / + | F10 / F11 / F12 |

В Windows-режиме верхний ряд сразу отправляет обычные F1-F12.

Другие сочетания:

- `Fn + 1 / 2 / 3` — Bluetooth-профили;
- `Fn + 4` или `Fn + Home` — переключение USB/Bluetooth;
- `Fn + Del` — удалить активное Bluetooth-сопряжение;
- `Fn + Backspace` — RGB on/off;
- `Fn + Enter` — следующий встроенный эффект;
- `Fn + стрелки` — яркость и скорость RGB;
- `Fn + B` — индикатор батареи.

Полная таблица: [docs/usage.ru.md](docs/usage.ru.md).

## GitHub heatmap

Создай `studio/.env` из примера:

```dotenv
GITHUB_TOKEN=
GITHUB_POLL_SECONDS=300
GITHUB_PAGE_SECONDS=2.5
```

Токен читает только локальный Python-процесс; браузеру он не передаётся. Для календаря
достаточно минимальных прав чтения — доступ на запись репозиториев не нужен.

Во вкладке **Integrations**:

- **Show number** — число contributions за сегодня;
- **Show heatmap** — последние пять недель;
- **Keep heatmap synced** — периодическое обновление;
- **Play full year** — прокрутка года страницами по пять недель;
- **Stop display** — возврат к обычной RGB-подсветке.

Физическая раскладка календаря:

```text
F1-F7  -> самая старая неделя, Пн-Вс
1-7    -> следующая неделя, Пн-Вс
Q-U    -> следующая неделя, Пн-Вс
A-J    -> следующая неделя, Пн-Вс
Z-M    -> текущая неделя, Пн-Вс
```

## Обновление установленной ZMK-прошивки

Новый `zmk.signed.bin` загружается через USB serial в неактивный слот MCUboot. Перед
перезагрузкой образ помечается как test. При неудачной загрузке MCUboot может вернуть
предыдущую рабочую версию.

См. [docs/usage.ru.md](docs/usage.ru.md).

## Возврат на заводскую прошивку

Stock-образ здесь не распространяется. После того как ты самостоятельно извлёк и проверил
его, следуй разделу возврата в [INSTALL.ru.md](INSTALL.ru.md). Recovery-файл нельзя
публиковать или коммитить.

## Структура репозитория

```text
studio/                локальный macOS-интерфейс, Swift helper и тесты
zmk/                   board files, драйверы и RGB engine
conf/                  конфигурации приложения, MCUboot и bridge
patches/               патчи совместимости ZMK/Zephyr
docs/                  документация и reverse-engineering материалы
reverse/tools/         инструменты взаимодействия и прошивки
build.sh               нативная сборка Zephyr
docker-build.sh        воспроизводимая сборка на Apple Silicon
install_zmk_macos.sh   защищённая установка stock -> ZMK
restore_stock.sh       возврат на stock
```

## Тесты

```bash
python3 -m py_compile studio/server.py reverse/tools/rainy75_rgb.py
python3 -m unittest discover -s studio/tests
node --check studio/web/app.js
./zmk/src/rainy_rgb/tests/run_host_tests.sh
```

## Авторы и лицензия

Проект основан на [scholzri/rainy75-zmk](https://github.com/scholzri/rainy75-zmk).
Исходный порт, reverse engineering и recovery-исследования сделали эту интеграцию
возможной.

Дополнения форка: Rainy75 Studio, macOS OTA, full-frame RGB, переключение host mode,
macOS F-ряд и GitHub-визуализации.

Лицензия Apache-2.0. См. [LICENSE](LICENSE) и [NOTICE](NOTICE).
