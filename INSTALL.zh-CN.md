# 安装 ZMK 固件

[English](INSTALL.md) · [Русский](INSTALL.ru.md) · [简体中文](INSTALL.zh-CN.md)

本文说明如何在 Wobkey Rainy75 Pro 上安装 open ZMK、更新固件以及恢复原厂固件。

> [!WARNING]
> - 错误的镜像或写入时断电可能导致键盘无法启动。
> - 安装前必须准备原厂 recovery image。
> - 必须选择正确的实体布局：**ANSI** 或 **ISO**。
> - 如果 USB 完全失效，可能需要通过 SWS pads 使用 Telink programmer：
>   [docs/recovery.md](docs/recovery.md)。
> - Open ZMK 支持 USB 与 Bluetooth，但不支持原厂 2.4 GHz 接收器。

## 1. 准备工作

- 运行原厂固件的 Rainy75 Pro，USB VID:PID `320f:5055`；
- 可靠的 USB-C 数据线；
- macOS 或 Linux；
- 首次 Docker 构建建议保留约 8 GB 空间；
- Apple Silicon macOS 上安装 Docker Desktop；
- macOS 上安装 Python 3 与 Xcode Command Line Tools；
- 官方 Rainy75 updater，用于本地提取恢复镜像。

## 2. 准备原厂恢复镜像

由于原厂固件属于厂商专有文件，本仓库不会分发。请从官方 Windows updater 在
本地提取：

```bash
python3 -m pip install dnfile
python3 reverse/tools/extract_stock_firmware.py \
  "Rainy 75 firmware.exe" \
  -o reverse/firmware/firmware_ota.bin
```

检查镜像：

```bash
python3 reverse/tools/prepare_ota.py \
  --info reverse/firmware/firmware_ota.bin
shasum -a 256 reverse/firmware/firmware_ota.bin
```

请私下保存该文件，不要提交到 Git 或公开上传。

## 3. Apple Silicon macOS 构建

启动 Docker Desktop，并指定实体布局：

```bash
LAYOUT=ansi ./docker-build.sh
# 或
LAYOUT=iso ./docker-build.sh
```

输出位于 `dist/<layout>/`：

```text
combined.bin
zmk.signed.bin
bridge_ota.bin
SHA256SUMS
```

首次从 stock 迁移使用 `combined.bin`；后续 MCUboot 更新使用 `zmk.signed.bin`。

## 4. macOS 首次安装

1. 关闭 VIA、Rainy75 Studio、serial console 和 `mcumgr`；
2. 使用 USB-C 直接连接键盘；
3. 切换到有线模式；
4. 运行与布局一致的安装器：

```bash
./install_zmk_macos.sh --layout ansi
# 或
./install_zmk_macos.sh --layout iso
```

写入前会验证：

- 原厂 recovery image；
- recovery image SHA-256；
- bridge 与 combined image；
- USB identity `320F:5055`；
- ANSI/ISO 选择；
- macOS HID transport。

安装分两步：

1. stock HID OTA 写入临时 bridge；
2. bridge 通过 USB serial 写入 MCUboot + ZMK，并回读校验。

看到 `Installation complete` 前不要断开数据线。

## 5. 启动 Rainy75 Studio

```bash
cp studio/.env.example studio/.env
./studio/start.command
```

地址：`http://127.0.0.1:7575`。

## 6. 更新已安装的 ZMK

停止 Studio 和其他占用 `/dev/cu.usbmodem*` 的程序。将签名镜像上传到 MCUboot
非活动槽：

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" \
  image upload dist/ansi/zmk.signed.bin
```

ISO 请将 `ansi` 替换为 `iso`。然后执行：

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" image list

mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" image test <HASH>

mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" reset
```

启动后确认新镜像为 `active` 与 `confirmed`。若测试镜像无法正常启动或确认，
MCUboot 可回滚到上一版本。

## 7. 恢复原厂固件

确认 `reverse/firmware/firmware_ota.bin` 已存在并完成校验，然后运行：

```bash
./restore_stock.sh
```

非交互模式：

```bash
./restore_stock.sh -y
```

也可指定镜像路径：

```bash
./restore_stock.sh /path/to/firmware_ota.bin
```

脚本通过 management channel 写入原厂镜像，并避免覆盖单独保存的设备校准数据区域。

## 8. Linux

Linux 使用 `build.sh`、`install_zmk.sh` 与 udev rule
`99-rainy75-zmk.rules`。完整依赖与命令参见英文版：
[INSTALL.md](INSTALL.md)。

## 9. 故障排查

### 设备显示 `320F:5088`

这是 2.4 GHz 接收器。请直接连接 USB-C 并切换到有线模式。

### `Keyboard OTA interface not found`

关闭 VIA 与其他 HID 程序，重新连接 USB，并确认 wired mode。

### `/dev/cu.usbmodem*` 被占用

停止 Rainy75 Studio、`screen`、`cat`、serial monitor 或其他 `mcumgr`。

### 新镜像无法启动

先使用 `image test`，不要直接永久确认未经验证的镜像，以保留 MCUboot 回滚路径。

### USB 完全无法识别

使用硬件恢复流程：
[docs/recovery.md](docs/recovery.md)。
