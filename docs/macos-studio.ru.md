# Сборка, установка и Rainy75 Studio на macOS

[English](macos-studio.md) · [Русский](macos-studio.ru.md) · [简体中文](macos-studio.zh-CN.md)

В форке добавлен нативный workflow для macOS поверх open Rainy75 ZMK.

## Архитектура

Management group `rgb_mgmt` принимает полный framebuffer: ровно 83 RGB-триплета в порядке
ZMK keymap positions. Прошивка преобразует логические позиции через откалиброванную ANSI
или ISO LED map.

Компоненты Studio:

- `studio/rainy75ctl.swift` — управление stock VIA Raw HID;
- `reverse/tools/rainy75_rgb.py` — serial management open firmware;
- `studio/server.py` — localhost API и animation engine;
- `studio/web/` — браузерный интерфейс.

## Сборка на Apple Silicon

Docker Desktop нужен только для компиляции прошивки:

```bash
LAYOUT=ansi ./docker-build.sh
# или
LAYOUT=iso ./docker-build.sh
```

Builder использует закреплённые версии ZMK/Zephyr и Zephyr SDK 0.17.0. Результаты
появляются в `dist/<layout>/`.

## Первая установка со stock firmware

`install_zmk_macos.sh` перед записью проверяет:

- явный выбор ANSI/ISO;
- локальный recovery image и SHA-256;
- bridge и combined image;
- wired stock USB identity `320F:5055`;
- доступность нативного HID transport.

```bash
./install_zmk_macos.sh --layout ansi
# или
./install_zmk_macos.sh --layout iso
```

Этапы:

1. stock HID OTA -> временный serial bridge;
2. bridge management -> MCUboot + ZMK combined image.

USB и Bluetooth сохраняются. Заводской 2.4 GHz протокол не реализован.

## Запуск Studio

```bash
cp studio/.env.example studio/.env
./studio/start.command
```

Приложение слушает только `127.0.0.1:7575`. Docker в runtime не участвует.

## Последующие обновления

Загружай `dist/<layout>/zmk.signed.bin` в неактивный слот MCUboot через `mcumgr`, помечай
его как test и только затем выполняй reset. Перед обновлением закрой Studio и serial console.
