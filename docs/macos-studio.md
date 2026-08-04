# Rainy75 Studio on macOS

This branch adds a macOS-oriented host workflow on top of the open Rainy75 ZMK port.

## Added firmware protocol

`rgb_mgmt` group 65 now includes command `4` (`frame`). Its CBOR request is:

```text
{"rgb": bstr}
```

The byte string contains exactly 83 RGB triplets ordered by ZMK keymap position:

```text
R0 G0 B0 R1 G1 B1 ... R82 G82 B82
```

The firmware translates positions through the calibrated ISO/ANSI LED map and replaces the host framebuffer in one request. On ANSI builds, the two logical positions without physical LEDs are skipped so they cannot overwrite neighboring LEDs.

The older incremental `set` command remains supported for compatibility.

## Build on Apple Silicon

Docker Desktop must be running:

```bash
LAYOUT=ansi ./docker-build.sh
# or
LAYOUT=iso ./docker-build.sh
```

The builder uses Ubuntu ARM64, Zephyr SDK 0.17.0, the pinned ZMK/Zephyr revisions, and only the manifest projects required by Rainy75. Outputs are copied to:

```text
dist/ansi/combined.bin
dist/ansi/zmk.signed.bin
dist/ansi/bridge_ota.bin
dist/ansi/SHA256SUMS
```

Replace `ansi` with `iso` for an ISO build.

## Install from stock firmware on macOS

Before writing anything, the installer verifies:

- an explicit ANSI or ISO layout choice;
- the extracted official stock recovery image and its SHA-256;
- the bridge and combined ZMK images;
- the Rainy75 wired USB identity (`320F:5055`);
- the native macOS OTA transport through `IOHIDDevice` (the helper is compiled with `swiftc`).

Run:

```bash
./install_zmk_macos.sh --layout ansi
# or
./install_zmk_macos.sh --layout iso
```

The script performs the same two-stage transition as the Linux installer:

1. stock HID OTA protocol -> bridge firmware;
2. bridge SMP serial protocol -> MCUboot + ZMK combined image.

The proprietary 2.4 GHz dongle protocol is not implemented by this firmware. USB and Bluetooth remain available.

## Host control

The local Studio server imports `reverse/tools/rainy75_rgb.py`. `Rainy75.set_frame()` sends one complete frame, while `set_positions()` remains the compatibility fallback.

The Studio generates animations on the Mac and targets 20 host frames per second. The keyboard render thread continues to own the WS2812 transfer and displays the newest host framebuffer at its normal render cadence.
