#!/usr/bin/env bash
set -euo pipefail
cd /work

git config --global --add safe.directory /work

SDK_VERSION=0.17.0
SDK_ROOT="/work/toolchain/zephyr-sdk-${SDK_VERSION}"
SDK_BASE="https://github.com/zephyrproject-rtos/sdk-ng/releases/download/v${SDK_VERSION}"
ARCH="aarch64"

if [[ ! -x .venv/bin/west ]]; then
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip wheel
  .venv/bin/pip install west
fi

export PATH="/work/.venv/bin:$PATH"

if [[ ! -d .west ]]; then
  west init -l zmk
fi
west update

if [[ ! -f .venv/.zephyr-base-requirements-installed ]]; then
  # Firmware compilation only needs Zephyr's base requirements. The umbrella
  # requirements.txt also installs CI, compliance, debugger and test tooling
  # (pylint, PyGithub, pyOCD, coverage, etc.), which is unnecessary here.
  pip install -r zephyr/scripts/requirements-base.txt
  # nanopb's protoc plugin imports google.protobuf at build time.
  pip install protobuf
  touch .venv/.zephyr-base-requirements-installed
fi

if ! python -c 'import google.protobuf' >/dev/null 2>&1; then
  pip install protobuf
fi

if [[ ! -f .venv/.mcuboot-requirements-installed ]]; then
  # imgtool signs zmk.signed.bin during the app build.
  pip install -r bootloader/mcuboot/scripts/requirements.txt
  touch .venv/.mcuboot-requirements-installed
fi
west zephyr-export

if [[ ! -x "$SDK_ROOT/riscv64-zephyr-elf/bin/riscv64-zephyr-elf-gcc" ]]; then
  mkdir -p /work/toolchain /tmp/rainy75-sdk
  curl -fL --retry 3 \
    "$SDK_BASE/zephyr-sdk-${SDK_VERSION}_linux-${ARCH}_minimal.tar.xz" \
    -o /tmp/rainy75-sdk/minimal.tar.xz
  tar -xJf /tmp/rainy75-sdk/minimal.tar.xz -C /work/toolchain

  curl -fL --retry 3 \
    "$SDK_BASE/toolchain_linux-${ARCH}_riscv64-zephyr-elf.tar.xz" \
    -o /tmp/rainy75-sdk/riscv.tar.xz
  tar -xJf /tmp/rainy75-sdk/riscv.tar.xz -C "$SDK_ROOT"

  curl -fL --retry 3 \
    "$SDK_BASE/hosttools_linux-${ARCH}.tar.xz" \
    -o /tmp/rainy75-sdk/hosttools.tar.xz
  tar -xJf /tmp/rainy75-sdk/hosttools.tar.xz -C "$SDK_ROOT"

  if [[ -x "$SDK_ROOT/setup.sh" ]]; then
    "$SDK_ROOT/setup.sh" -t riscv64-zephyr-elf -h -c || \
      "$SDK_ROOT/setup.sh" -t riscv64-zephyr-elf -h
  fi
fi

export ZEPHYR_SDK_INSTALL_DIR="$SDK_ROOT"
./build.sh -pa "--${LAYOUT}"

mkdir -p "dist/${LAYOUT}"
cp build/combined.bin "dist/${LAYOUT}/combined.bin"
cp build/zephyr/zmk.signed.bin "dist/${LAYOUT}/zmk.signed.bin"
cp build-bridge/bridge_ota.bin "dist/${LAYOUT}/bridge_ota.bin"

sha256sum \
  "dist/${LAYOUT}/combined.bin" \
  "dist/${LAYOUT}/zmk.signed.bin" \
  "dist/${LAYOUT}/bridge_ota.bin" | tee "dist/${LAYOUT}/SHA256SUMS"
