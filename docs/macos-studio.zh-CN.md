# macOS 构建、安装与 Rainy75 Studio

[English](macos-studio.md) · [Русский](macos-studio.ru.md) · [简体中文](macos-studio.zh-CN.md)

本 fork 在开放 Rainy75 ZMK 基础上增加了原生 macOS 工作流。

## 架构

`rgb_mgmt` management group 接收完整 framebuffer：按照 ZMK keymap position 顺序的
83 个 RGB 三元组。固件再通过校准后的 ANSI 或 ISO LED map 转换为实体 LED。

Studio 组件：

- `studio/rainy75ctl.swift`：控制原厂 VIA Raw HID；
- `reverse/tools/rainy75_rgb.py`：open firmware serial management；
- `studio/server.py`：localhost API 与动画引擎；
- `studio/web/`：浏览器界面。

## Apple Silicon 构建

Docker Desktop 只用于编译固件：

```bash
LAYOUT=ansi ./docker-build.sh
# 或
LAYOUT=iso ./docker-build.sh
```

Builder 固定 ZMK/Zephyr 版本并使用 Zephyr SDK 0.17.0。输出位于
`dist/<layout>/`。

## 从原厂固件首次安装

`install_zmk_macos.sh` 在写入前会验证：

- 明确的 ANSI/ISO 选择；
- 本地 recovery image 与 SHA-256；
- bridge 与 combined image；
- wired stock USB identity `320F:5055`；
- 原生 HID transport。

```bash
./install_zmk_macos.sh --layout ansi
# 或
./install_zmk_macos.sh --layout iso
```

安装阶段：

1. stock HID OTA -> 临时 serial bridge；
2. bridge management -> MCUboot + ZMK combined image。

USB 与 Bluetooth 保留，但原厂 2.4 GHz 协议未实现。

## 启动 Studio

```bash
cp studio/.env.example studio/.env
./studio/start.command
```

应用只监听 `127.0.0.1:7575`，运行时不需要 Docker。

## 后续更新

使用 `mcumgr` 将 `dist/<layout>/zmk.signed.bin` 上传到 MCUboot 非活动槽，标记为
测试镜像后再 reset。更新前关闭 Studio 与 serial console。
