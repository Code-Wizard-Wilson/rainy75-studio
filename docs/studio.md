# Rainy75 Studio

[English](studio.md) · [Русский](studio.ru.md) · [简体中文](studio.zh-CN.md)


Rainy75 Studio is a local macOS control panel served from `127.0.0.1`. It does not expose
the keyboard or credentials to the public network.

## Requirements

- macOS;
- Python 3;
- Xcode Command Line Tools;
- USB-C connection for serial framebuffer streaming;
- open ZMK firmware for per-key RGB and custom animations.

Stock firmware is supported for global color and the original built-in effects only.

## Start

```bash
cd rainy75-studio
cp studio/.env.example studio/.env
./studio/start.command
```

Open `http://127.0.0.1:7575` if the browser does not open automatically.

`start.command` compiles `rainy75ctl.swift` when necessary, launches `server.py`, and
keeps the terminal process attached. Closing the terminal stops host-generated displays.

## Interface

### Device

- global RGB color and brightness;
- onboard effects where supported;
- macOS / Windows modifier mode;
- connection and firmware status.

### Per-key canvas

- click or drag to paint keys;
- fill, clear, rainbow, and random helpers;
- upload a complete 83-position framebuffer in one request;
- local browser persistence for the current canvas.

### Animation lab

Available host-generated effects include wave, rainbow, pulse, sparkle, scanner, digital
rain, fire, and spiral. The Mac generates frames and sends the newest full frame to the
keyboard at a target rate of approximately 20 FPS.

### Profiles

Profiles are stored in browser local storage. They do not contain the GitHub token.

### Integrations

The GitHub integration reads `studio/.env` on the server side. It displays the complete
yearly calendar in the browser and can render either a numeric count or a five-week
calendar on the physical keyboard.

### Firmware

The Firmware panel is informational and deliberately gated. It reports whether source,
recovery data, build products, Docker, and the expected USB mode are present. Firmware
writes are performed by the documented installer scripts, not by an unguarded web button.

## GitHub configuration

```dotenv
GITHUB_TOKEN=
GITHUB_POLL_SECONDS=300
GITHUB_PAGE_SECONDS=2.5
```

- `GITHUB_TOKEN` is mandatory for GitHub API requests.
- `GITHUB_POLL_SECONDS` is clamped to 60-3600 seconds.
- `GITHUB_PAGE_SECONDS` is clamped to 0.8-10 seconds.

The high-contrast contribution palette uses hue and luminance changes so intensity does
not depend on distinguishing similar green shades:

| Level | Keyboard color |
|---|---|
| 0 | off |
| 1 | dark blue |
| 2 | bright blue |
| 3 | amber |
| 4 | white |

## Runtime model

Docker is not part of the runtime path. The website uses:

- Python standard-library HTTP server;
- a Swift `IOKit.hid` helper for stock VIA control;
- the USB serial management channel for open-firmware framebuffer control;
- GitHub GraphQL only when the integration is refreshed or live sync is active.

## Troubleshooting

### Keyboard unavailable

- connect USB-C directly;
- wake the keyboard;
- close another serial console or `mcumgr` process;
- close VIA while using stock Raw HID;
- reload the page.

### Serial port busy

Only one process can own `/dev/cu.usbmodem*`. Stop Rainy75 Studio before running a manual
`mcumgr` update, then restart Studio afterward.

### GitHub token not configured

Copy `.env.example` to `.env`, add the token, save the file, and press **Refresh**. The
server rereads the file; a restart is not normally required.

### Old interface remains visible

Use a hard reload: `Cmd + Shift + R`.

## Privacy

- the HTTP server binds to `127.0.0.1` only;
- `.env` is ignored by Git;
- the token is not included in API responses;
- profiles remain in browser local storage;
- stock firmware and recovery images are excluded from the repository.
