# 键盘使用说明

[English](usage.md) · [Русский](usage.ru.md) · [简体中文](usage.zh-CN.md)

本页描述 open ZMK firmware。逆向工程文档中的组合键属于原厂固件，不适用于本页。

**Fn** 位于底行右侧 Command/Alt 与右 Control 之间。

## 主要组合键

| 组合键 | 功能 |
|---|---|
| `Fn + Esc` | 解锁 ZMK Studio 编辑 |
| `Fn + M` | macOS <-> Windows |
| `Fn + F1 ... F12` | macOS 模式下发送普通 F1-F12 |
| `Fn + 1 / 2 / 3` | 选择 Bluetooth profile 1 / 2 / 3 |
| `Fn + 4` 或 `Fn + Home` | USB <-> Bluetooth 输出切换 |
| `Fn + Del` | 清除当前 Bluetooth profile 的 bond |
| `Fn + Backspace` | RGB 开关 |
| `Fn + Enter` | 下一个 onboard RGB effect |
| `Fn + #` | 切换 hue |
| `Fn + Up / Down` | RGB 亮度 |
| `Fn + Left / Right` | RGB 速度 |
| `Fn + B` | 显示约 3 秒的电量条 |

## macOS 模式

开机默认使用 macOS mode：

```text
Control · Option · Command · Space · Command · Fn · Control
```

顶行功能：

- F1/F2：屏幕亮度；
- F3：Mission Control；
- F4：应用概览；
- F5/F6：普通 F5/F6；
- F7/F8/F9：上一首、播放暂停、下一首；
- F10/F11/F12：静音、音量减、音量加。

按住 `Fn` 可发送普通 F1-F12。

## Windows 模式

Windows mode 使用标准 `Ctrl · Win · Alt`。顶行直接发送 F1-F12。使用 `Fn + M`
或 Rainy75 Studio 的 **Device -> Host mode** 切换。

选择会保存到键盘 settings storage，并在断电后恢复。

## Bluetooth

固件提供三个独立 profile。

1. 使用 `Fn + 1`、`Fn + 2` 或 `Fn + 3` 选择 profile；
2. 打开 CapsLock 键帽下的 wireless switch；
3. 使用 `Fn + 4` 将输出切换为 BLE；
4. 在系统 Bluetooth 设置中选择 **Rainy 75 Pro**。

重新配对：

1. 选择目标 profile；
2. 按 `Fn + Del`；
3. 在操作系统中忘记旧设备；
4. 重新配对。

冷启动后第一次连接偶尔需要重试一次。

## ZMK Studio

ZMK Studio 通过 Bluetooth 提供，而不是 USB，这样 USB serial 可继续用于
MCUboot DFU。

1. 在 Chrome 或 Edge 打开 `https://zmk.studio`；
2. 选择 Bluetooth connection；
3. 连接 Rainy 75 Pro；
4. 按 `Fn + Esc` 解锁编辑。

如果出现 missing service 错误，请使用 `Fn + Del` 清除键盘 bond，在系统和
Chrome Bluetooth internals 中忘记设备，再重新配对。

## RGB

Onboard RGB 不需要 Mac 应用持续运行。逐键静态帧、host-generated animations 与
GitHub display 需要通过 USB 运行 Rainy75 Studio。

停止 host display 后，Studio 会恢复 onboard RGB engine。

## USB serial 与固件更新

Serial console 与 `mcumgr` 共用 macOS 的 `/dev/cu.usbmodem*` 或 Linux 的
`/dev/ttyACM*`。同一时间只能有一个进程占用端口。

查看日志：

```bash
screen /dev/cu.usbmodemXXXX 115200
```

更新：

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" \
  image upload dist/ansi/zmk.signed.bin
```

上传后执行 `image list`、`image test <hash>` 和 `reset`。在确认新固件稳定前，
不要破坏 MCUboot 回滚路径。

## 键盘无法输入时

- 在 Rainy75 Studio 检查 host mode；
- macOS 上选择 macOS mode；
- 若 serial 被占用，停止 host-generated animation；
- 使用 `Fn + 4` 检查 USB/Bluetooth 输出；
- 重新连接 USB；
- Bluetooth 情况下清除 bond 并重新配对。
