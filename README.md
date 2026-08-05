# Rainy75 Studio + Open ZMK

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)


Open firmware and a local macOS control panel for the **Wobkey Rainy75 Pro**.

This repository combines a hardware-verified ZMK port with **Rainy75 Studio**, a local
web application for per-key RGB, streamed animations, host-mode switching, profiles,
and GitHub contribution visualizations.

> [!WARNING]
> Installing unofficial firmware always carries risk. Build the correct ANSI or ISO
> image, keep a verified stock recovery image, and read the installation guide before
> writing anything. This project is independent and is not affiliated with Wobkey,
> Telink, or Evision.

## What works

| Area | Support |
|---|---|
| USB keyboard | Yes |
| Bluetooth LE | Yes, three profiles |
| Stock 2.4 GHz receiver | **No** on open firmware |
| ANSI / ISO builds | Yes |
| Per-key RGB | Yes |
| Full-frame RGB streaming | Yes |
| Local macOS web UI | Yes |
| macOS / Windows modifier modes | Yes |
| ZMK Studio | Yes, over Bluetooth |
| Safe firmware updates | MCUboot test/revert flow |
| Return to stock | Supported with a locally extracted stock image |

The stock firmware can also be controlled without flashing, but it exposes only one
color, brightness, speed, and its built-in effects. Per-key lighting requires the open
firmware.

## Highlights

- **83-position RGB framebuffer** exposed over the keyboard's serial management channel.
- **Per-key canvas** for painting static layouts.
- **Custom animations** generated locally and streamed at approximately 20 FPS.
- **macOS / Windows mode switch** in the website and with `Fn + M`; the choice persists.
- **macOS function row** with brightness, Mission Control, media, and volume controls.
- **GitHub contribution calendar** in the browser and on the keyboard.
- **High-contrast accessible heatmap palette**:
  - off;
  - dark blue;
  - bright blue;
  - amber;
  - white.
- **Five-week physical calendar**: five keyboard rows, seven Monday-to-Sunday keys per
  row, with unused keys dark.
- **Native macOS stock OTA transport** through `IOHIDDevice`.
- **MCUboot rollback protection** for later firmware updates.

## Hardware and important limitations

This project targets the Rainy75 Pro platform based on the Telink TLSR9511/B91 MCU.
Both ANSI and ISO build profiles exist; always select the layout that matches the
physical keyboard.

Open firmware keeps **USB and Bluetooth**, but does not implement the proprietary
2.4 GHz receiver protocol. Installing it therefore disables the stock dongle mode until
stock firmware is restored or that protocol is ported.

The repository intentionally does not contain:

- stock firmware images;
- proprietary Telink BLE libraries;
- official vendor updater files;
- extracted firmware or Ghidra projects;
- personal `.env` files or GitHub tokens;
- prebuilt release binaries.

See [NOTICE](NOTICE) and [SECURITY.md](SECURITY.md).

## Quick start: Rainy75 Studio

Requirements:

- macOS;
- Python 3;
- Xcode Command Line Tools (`swiftc`);
- a Rainy75 connected over USB when using streamed features.

```bash
git clone https://github.com/Code-Wizard-Wilson/rainy75-studio.git
cd rainy75-studio
cp studio/.env.example studio/.env
./studio/start.command
```

The script builds the small Swift stock-HID helper, starts the local Python server, and
opens:

```text
http://127.0.0.1:7575
```

Docker is **not** required at runtime. Docker is used only to compile firmware images.
The local server must remain running for streamed animations, GitHub live sync, and other
host-generated displays.

Documentation index: [docs/README.md](docs/README.md).

Detailed Studio documentation: [docs/studio.md](docs/studio.md).

## Install open firmware from macOS

Read [INSTALL.md](INSTALL.md) and [docs/macos-studio.md](docs/macos-studio.md) first.
The high-level process is:

1. Obtain the official stock updater and extract a local recovery image.
2. Connect the keyboard by USB-C and select wired mode.
3. Build the matching layout:

   ```bash
   LAYOUT=ansi ./docker-build.sh
   # or
   LAYOUT=iso ./docker-build.sh
   ```

4. Run the guarded installer:

   ```bash
   ./install_zmk_macos.sh --layout ansi
   # or
   ./install_zmk_macos.sh --layout iso
   ```

The installer validates the layout selection, USB identity, stock-image checksum, bridge
image, and final firmware image before writing. Installation uses two stages:

1. stock HID OTA -> temporary bridge;
2. bridge serial management -> MCUboot + ZMK.

Do not disconnect power during a write or verification pass.

## Keyboard controls

### Host modes

- **macOS mode** is the default after boot.
- **Windows mode** swaps Command/Option to Win/Alt conventions.
- Toggle with `Fn + M` or use **Device -> Host mode** in Rainy75 Studio.

### macOS function row

| Key | macOS mode | `Fn` held |
|---|---|---|
| F1 / F2 | display brightness down / up | literal F1 / F2 |
| F3 | Mission Control | literal F3 |
| F4 | applications view | literal F4 |
| F5 / F6 | literal F5 / F6 | literal F5 / F6 |
| F7 / F8 / F9 | previous / play-pause / next | literal F7 / F8 / F9 |
| F10 / F11 / F12 | mute / volume down / volume up | literal F10 / F11 / F12 |

In Windows mode, the top row sends literal F1-F12 directly.

Other important controls:

- `Fn + 1 / 2 / 3`: Bluetooth profiles;
- `Fn + 4` or `Fn + Home`: USB/Bluetooth output toggle;
- `Fn + Del`: clear the active Bluetooth bond;
- `Fn + Backspace`: RGB on/off;
- `Fn + Enter`: next onboard RGB effect;
- `Fn + arrows`: RGB brightness and speed;
- `Fn + B`: battery gauge.

Full reference: [docs/usage.md](docs/usage.md).

## GitHub contribution heatmap

Create `studio/.env` from the example and add a token:

```dotenv
GITHUB_TOKEN=
GITHUB_POLL_SECONDS=300
GITHUB_PAGE_SECONDS=2.5
```

The token is read only by the local Python process and is never returned to the browser.
Use the minimum GitHub permissions needed; repository write access is not required for the
contribution display.

In **Integrations**:

- **Show number** renders today's count as digits;
- **Show heatmap** renders the latest five Monday-to-Sunday weeks;
- **Keep heatmap synced** periodically refreshes the static heatmap;
- **Play full year** scrolls the year in five-week pages;
- **Stop display** returns to the onboard RGB engine.

Physical layout:

```text
F1-F7  -> oldest visible week, Mon-Sun
1-7    -> next week, Mon-Sun
Q-U    -> next week, Mon-Sun
A-J    -> next week, Mon-Sun
Z-M    -> current week, Mon-Sun
```

## Updating an installed open firmware

Later builds can be uploaded into MCUboot's inactive slot over the USB serial port. Mark
the image as a test image before resetting. If it fails to boot and confirm, MCUboot can
revert to the previous image.

See [docs/usage.md](docs/usage.md#serial-console--firmware-updates-over-usb).

## Returning to stock

A stock image is not distributed here. Once you have extracted and verified your own
image, follow [INSTALL.md](INSTALL.md#3-go-back-to-stock--restore_stocksh) or run the
repository restore helper exactly as documented.

Keep the recovery image private. Do not commit it.

## Repository layout

```text
studio/                local macOS web application and Swift stock-HID helper
zmk/                   Rainy75 Zephyr module, board files, drivers, RGB engine
conf/                  application, MCUboot, and OTA bridge configurations
patches/               pinned Zephyr/ZMK compatibility patches
docs/                  usage, architecture, protocol, recovery, and Studio docs
reverse/tools/         interoperability and flashing utilities
build.sh               native Zephyr build entrypoint
docker-build.sh        reproducible Apple Silicon Docker build
install_zmk_macos.sh   guarded stock-to-ZMK macOS installer
restore_stock.sh       documented return-to-stock path
```

## Development and tests

Host-side checks:

```bash
python3 -m py_compile studio/server.py reverse/tools/rainy75_rgb.py
python3 -m unittest discover -s studio/tests
node --check studio/web/app.js
./zmk/src/rainy_rgb/tests/run_host_tests.sh
```

Firmware builds:

```bash
LAYOUT=ansi ./docker-build.sh
LAYOUT=iso ./docker-build.sh
```

Contributing guidelines: [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits

This repository is based on the open Rainy75 ZMK and reverse-engineering work by
[scholzri/rainy75-zmk](https://github.com/scholzri/rainy75-zmk). The original firmware,
hardware documentation, and recovery research made the Studio integration possible.

Additional macOS Studio, native OTA transport, host-frame RGB protocol, persistent host
mode, function-row behavior, and GitHub visualization work is maintained in this fork.

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
