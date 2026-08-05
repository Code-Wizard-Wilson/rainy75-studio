# Rainy75 Studio + Open ZMK

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

面向 **Wobkey Rainy75 Pro** 的开源固件与本地 macOS 控制面板。

本仓库将经过真实硬件验证的 ZMK 移植与 **Rainy75 Studio** 组合在一起，支持逐键
RGB、主机端动画、macOS/Windows 模式切换、配置文件以及 GitHub contribution
可视化。

> [!WARNING]
> 刷写非官方固件始终存在风险。必须选择与实体键盘一致的 ANSI 或 ISO 镜像，
> 提前准备并校验原厂恢复镜像，并在写入前阅读安装说明。本项目与 Wobkey、
> Telink 或 Evision 无隶属或官方合作关系。

## 支持情况

| 功能 | 状态 |
|---|---|
| USB 键盘 | 支持 |
| Bluetooth LE | 支持，三个配置 |
| 原厂 2.4 GHz 接收器 | 开源固件下 **不支持** |
| ANSI / ISO | 支持 |
| 逐键 RGB | 支持 |
| 完整 RGB 帧传输 | 支持 |
| macOS 本地网页 | 支持 |
| macOS / Windows 修饰键模式 | 支持 |
| ZMK Studio | 支持，通过 Bluetooth |
| 安全更新 | MCUboot test/revert |
| 恢复原厂固件 | 支持，需要本地提取的原厂镜像 |

在原厂固件上，Studio 只能控制全局颜色、亮度、速度和内置效果。逐键灯光需要
安装开放固件。

## 主要功能

- 83 个逻辑位置的 RGB framebuffer；
- 鼠标绘制的逐键画布；
- 由 Mac 生成并以约 20 FPS 传输的自定义动画；
- 网站与 `Fn + M` 均可切换 macOS/Windows 模式；
- 模式选择写入键盘并在重启后恢复；
- 正确的 macOS 系统功能键行；
- 浏览器与实体键盘上的 GitHub contribution 日历；
- 对色觉障碍更友好的高对比度色阶：
  - 熄灭；
  - 深蓝；
  - 亮蓝；
  - 琥珀色；
  - 白色；
- 实体五周日历，每行一周，周一到周日；
- 基于 `IOHIDDevice` 的原生 macOS OTA；
- MCUboot 更新失败回滚。

## 限制

本项目面向采用 Telink TLSR9511/B91 MCU 的 Rainy75 Pro。构建时必须选择与实体
键盘一致的 ANSI 或 ISO 布局。

开放固件保留 **USB 和 Bluetooth**，但尚未实现原厂专有的 2.4 GHz 协议。恢复
原厂固件后可重新使用接收器。

仓库不会包含：

- 原厂固件镜像；
- Telink 专有库；
- 厂商 updater；
- Ghidra 工程或提取的固件；
- `.env` 或 GitHub token；
- 预编译发布文件。

参见 [NOTICE](NOTICE) 与 [SECURITY.md](SECURITY.md)。

## 快速启动 Rainy75 Studio

要求：

- macOS；
- Python 3；
- Xcode Command Line Tools（`swiftc`）；
- 使用主机端逐键灯光时需要 USB-C。

```bash
git clone https://github.com/Code-Wizard-Wilson/rainy75-studio.git
cd rainy75-studio
cp studio/.env.example studio/.env
./studio/start.command
```

浏览器地址：

```text
http://127.0.0.1:7575
```

正常运行 **不需要 Docker**。Docker 只用于编译固件。主机动画和实时集成需要本地
Python 服务保持运行。

文档索引：[docs/README.md](docs/README.md)。

详细说明：[docs/studio.zh-CN.md](docs/studio.zh-CN.md)。

## 在 macOS 上安装 open ZMK

请先阅读 [INSTALL.zh-CN.md](INSTALL.zh-CN.md) 与
[docs/macos-studio.zh-CN.md](docs/macos-studio.zh-CN.md)。

基本流程：

1. 下载官方 updater，并在本地提取恢复镜像；
2. 使用 USB-C 连接键盘并切换到有线模式；
3. 构建正确布局：

   ```bash
   LAYOUT=ansi ./docker-build.sh
   # 或
   LAYOUT=iso ./docker-build.sh
   ```

4. 运行带保护的安装脚本：

   ```bash
   ./install_zmk_macos.sh --layout ansi
   # 或
   ./install_zmk_macos.sh --layout iso
   ```

安装器会验证布局、USB VID/PID、原厂镜像 SHA-256、bridge 和最终固件。写入分两步：

1. stock HID OTA -> 临时 bridge；
2. bridge serial management -> MCUboot + ZMK。

写入和回读校验期间不要断电。

## macOS 与 Windows 模式

- 开机默认使用 macOS 模式；
- Windows 模式将 Command/Option 映射为 Win/Alt；
- 使用 `Fn + M` 或网站中的 **Device -> Host mode** 切换；
- 模式会保存到键盘 flash。

### macOS 功能键行

| 按键 | macOS 模式 | 按住 `Fn` |
|---|---|---|
| F1 / F2 | 屏幕亮度 - / + | 普通 F1 / F2 |
| F3 | Mission Control | F3 |
| F4 | 应用概览 | F4 |
| F5 / F6 | F5 / F6 | F5 / F6 |
| F7 / F8 / F9 | 上一首 / 播放暂停 / 下一首 | F7 / F8 / F9 |
| F10 / F11 / F12 | 静音 / 音量 - / + | F10 / F11 / F12 |

Windows 模式下，顶行直接发送普通 F1-F12。

其他组合：

- `Fn + 1 / 2 / 3`：Bluetooth 配置；
- `Fn + 4` 或 `Fn + Home`：USB/Bluetooth 输出切换；
- `Fn + Del`：清除当前 Bluetooth 配对；
- `Fn + Backspace`：RGB 开关；
- `Fn + Enter`：下一个内置效果；
- `Fn + 方向键`：RGB 亮度与速度；
- `Fn + B`：电量指示。

完整说明：[docs/usage.zh-CN.md](docs/usage.zh-CN.md)。

## GitHub heatmap

从示例创建 `studio/.env`：

```dotenv
GITHUB_TOKEN=
GITHUB_POLL_SECONDS=300
GITHUB_PAGE_SECONDS=2.5
```

token 只由本地 Python 进程读取，不会返回给浏览器。Contribution 日历不需要仓库
写权限，请使用最小读取权限。

在 **Integrations** 中：

- **Show number**：显示今天的 contribution 数量；
- **Show heatmap**：显示最近五个完整的周一到周日周期；
- **Keep heatmap synced**：定时刷新；
- **Play full year**：按五周一页播放全年；
- **Stop display**：恢复键盘内置 RGB。

实体键盘映射：

```text
F1-F7  -> 最早一周，周一到周日
1-7    -> 下一周，周一到周日
Q-U    -> 下一周，周一到周日
A-J    -> 下一周，周一到周日
Z-M    -> 当前周，周一到周日
```

## 更新已安装的 ZMK

新的 `zmk.signed.bin` 通过 USB serial 上传到 MCUboot 的非活动槽位。重启前将镜像
标记为 test；若新镜像无法正常启动和确认，MCUboot 可恢复上一版本。

参见 [docs/usage.zh-CN.md](docs/usage.zh-CN.md)。

## 恢复原厂固件

本仓库不分发原厂镜像。自行提取并校验后，请按照
[INSTALL.zh-CN.md](INSTALL.zh-CN.md) 的恢复章节操作。不要提交或公开恢复文件。

## 仓库结构

```text
studio/                macOS 本地控制器、Swift helper 与测试
zmk/                   board 文件、驱动与 RGB engine
conf/                  应用、MCUboot 与 bridge 配置
patches/               ZMK/Zephyr 兼容补丁
docs/                  使用说明与逆向工程文档
reverse/tools/         互操作与刷写工具
build.sh               原生 Zephyr 构建
docker-build.sh        Apple Silicon 可复现构建
install_zmk_macos.sh   受保护的 stock -> ZMK 安装
restore_stock.sh       恢复原厂固件
```

## 测试

```bash
python3 -m py_compile studio/server.py reverse/tools/rainy75_rgb.py
python3 -m unittest discover -s studio/tests
node --check studio/web/app.js
./zmk/src/rainy_rgb/tests/run_host_tests.sh
```

## 致谢与许可证

本项目基于 [scholzri/rainy75-zmk](https://github.com/scholzri/rainy75-zmk)。原始
ZMK 移植、逆向工程与恢复研究使本项目成为可能。

本 fork 增加了 Rainy75 Studio、macOS OTA、完整 RGB 帧、主机模式切换、macOS
功能键行和 GitHub 可视化。

许可证：Apache-2.0。参见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。
