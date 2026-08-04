#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

LAYOUT=""
AUTO_YES=0
TOOLS_VENV=".tools-venv"
PYTHON="$TOOLS_VENV/bin/python"
STOCK_IMAGE="reverse/firmware/firmware_ota.bin"
EXPECTED_STOCK_SHA256="1c50213601fb1520eead96d8d3a841fd6cfe006ef5d7da35463e5073ce9d7c41"

usage() {
  cat <<'EOF'
Usage:
  ./install_zmk_macos.sh --layout ansi
  ./install_zmk_macos.sh --layout iso

Options:
  --layout ansi|iso   Required physical keyboard layout.
  -y, --yes           Skip the typed confirmation.

The open firmware keeps USB and Bluetooth, but does not implement the
proprietary 2.4 GHz dongle mode.
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --layout)
      LAYOUT="${2:-}"
      shift 2
      ;;
    -y|--yes)
      AUTO_YES=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

[[ "$(uname -s)" == "Darwin" ]] || {
  echo "This installer is for macOS." >&2
  exit 1
}
[[ "$LAYOUT" == "ansi" || "$LAYOUT" == "iso" ]] || {
  echo "Choose the physical layout: --layout ansi or --layout iso" >&2
  exit 2
}

COMBINED_IMAGE="dist/$LAYOUT/combined.bin"
BRIDGE_IMAGE="dist/$LAYOUT/bridge_ota.bin"

for path in "$STOCK_IMAGE" "$COMBINED_IMAGE" "$BRIDGE_IMAGE"; do
  [[ -f "$path" ]] || {
    echo "Missing required file: $path" >&2
    echo "Build first with: LAYOUT=$LAYOUT ./docker-build.sh" >&2
    exit 1
  }
done

actual_stock_sha="$(shasum -a 256 "$STOCK_IMAGE" | awk '{print $1}')"
[[ "$actual_stock_sha" == "$EXPECTED_STOCK_SHA256" ]] || {
  echo "Stock recovery image checksum mismatch." >&2
  echo "Expected: $EXPECTED_STOCK_SHA256" >&2
  echo "Actual:   $actual_stock_sha" >&2
  exit 1
}

if [[ ! -x "$PYTHON" ]]; then
  python3 -m venv "$TOOLS_VENV"
fi
if ! "$PYTHON" -c 'import hid' >/dev/null 2>&1; then
  "$TOOLS_VENV/bin/pip" install hidapi
fi

usb_has() {
  local vendor="$1" product="$2"
  "$PYTHON" - "$vendor" "$product" <<'PY'
import hid
import sys
vendor = int(sys.argv[1], 16)
product = int(sys.argv[2], 16)
raise SystemExit(0 if hid.enumerate(vendor, product) else 1)
PY
}

wait_for_usb() {
  local vendor="$1" product="$2" label="$3" timeout="${4:-45}"
  echo "Waiting for $label..."
  local elapsed=0
  while ! usb_has "$vendor" "$product"; do
    sleep 1
    elapsed=$((elapsed + 1))
    if (( elapsed >= timeout )); then
      echo "Timed out waiting for $label." >&2
      exit 1
    fi
  done
  echo "$label detected."
}

find_serial() {
  local ports=()
  shopt -s nullglob
  ports=(/dev/cu.usbmodem*)
  shopt -u nullglob
  [[ ${#ports[@]} -gt 0 ]] && printf '%s\n' "${ports[0]}"
}

if usb_has 1d50 615e; then
  echo "Rainy75 is already running the open ZMK firmware."
  exit 0
fi
if ! usb_has 320f 5055; then
  if usb_has 320f 5088; then
    echo "Rainy75 is connected through the 2.4 GHz receiver (320F:5088)." >&2
    echo "Connect USB-C and switch the keyboard to wired mode first." >&2
  else
    echo "Rainy75 wired OTA interface was not found (expected 320F:5055)." >&2
  fi
  exit 1
fi

"$PYTHON" reverse/tools/ota_flasher.py --info "$BRIDGE_IMAGE"

cat <<EOF

Rainy75 open firmware installation
----------------------------------
Layout:          $LAYOUT
Stock recovery:  $STOCK_IMAGE
Stock SHA-256:   $actual_stock_sha
Bridge image:    $BRIDGE_IMAGE
ZMK image:       $COMBINED_IMAGE

After installation:
- per-key RGB and custom streamed animations are enabled;
- USB and Bluetooth remain available;
- the stock 2.4 GHz dongle mode is unavailable;
- restore_stock.sh can return the keyboard to stock firmware.
EOF

if [[ $AUTO_YES -eq 0 ]]; then
  echo
  echo "Type FLASH RAINY75 to start Stage 1:"
  read -r confirmation
  [[ "$confirmation" == "FLASH RAINY75" ]] || {
    echo "Aborted."
    exit 0
  }
fi

echo
echo "Stage 1/2: flashing the OTA bridge through the stock HID interface..."
"$PYTHON" reverse/tools/ota_flasher.py --yes "$BRIDGE_IMAGE"
wait_for_usb 1d50 615e "OTA bridge"

serial=""
for _ in {1..30}; do
  serial="$(find_serial || true)"
  [[ -n "$serial" ]] && break
  sleep 1
done
[[ -n "$serial" ]] || {
  echo "No /dev/cu.usbmodem serial device appeared." >&2
  exit 1
}

echo "Stage 2/2: writing MCUboot + ZMK through $serial..."
"$PYTHON" reverse/tools/restore_original.py --yes --port "$serial" "$COMBINED_IMAGE"
wait_for_usb 1d50 615e "Rainy75 open ZMK firmware"

echo
echo "Installation complete."
echo "Run: cd .. && ./start.command"
