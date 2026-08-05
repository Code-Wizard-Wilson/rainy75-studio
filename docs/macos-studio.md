# macOS build, installation, and Rainy75 Studio

[English](macos-studio.md) · [Русский](macos-studio.ru.md) · [简体中文](macos-studio.zh-CN.md)


This repository adds a native macOS workflow to the open Rainy75 ZMK port.

## Architecture

The custom `rgb_mgmt` management group exposes a complete framebuffer command. A request
contains exactly 83 RGB triplets in ZMK keymap-position order. The firmware translates
those positions through the calibrated ANSI or ISO LED map before rendering.

Rainy75 Studio uses:

- `studio/rainy75ctl.swift` for stock VIA Raw HID control;
- `reverse/tools/rainy75_rgb.py` for open-firmware serial management;
- `studio/server.py` for the localhost API and animation engine;
- `studio/web/` for the browser interface.

## Build on Apple Silicon

Docker Desktop is required only for firmware compilation:

```bash
LAYOUT=ansi ./docker-build.sh
# or
LAYOUT=iso ./docker-build.sh
```

The builder pins the Zephyr/ZMK revisions and Zephyr SDK 0.17.0. Output is copied to
`dist/<layout>/`, including `combined.bin`, `zmk.signed.bin`, `bridge_ota.bin`, and
checksums.

## Install from stock firmware

Before writing, `install_zmk_macos.sh` verifies:

- explicit ANSI or ISO layout selection;
- a locally extracted stock recovery image and expected SHA-256;
- bridge and combined images;
- wired stock USB identity (`320F:5055`);
- the macOS HID transport.

```bash
./install_zmk_macos.sh --layout ansi
# or
./install_zmk_macos.sh --layout iso
```

Installation is two-stage:

1. stock HID OTA -> temporary serial bridge;
2. bridge management channel -> MCUboot + ZMK combined image.

After installation, USB and Bluetooth remain available. The proprietary stock 2.4 GHz
receiver mode is not implemented.

## Start Studio

```bash
cp studio/.env.example studio/.env
./studio/start.command
```

The application binds only to `127.0.0.1:7575`. Docker is not used at runtime.

## Later firmware updates

Once open firmware is installed, upload `dist/<layout>/zmk.signed.bin` to MCUboot's
inactive slot with `mcumgr`, mark it as a test image, and reset. Keep Studio and other
serial-console processes closed while updating.
