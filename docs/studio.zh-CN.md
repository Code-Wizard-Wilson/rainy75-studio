# Rainy75 Studio

[English](studio.md) · [Русский](studio.ru.md) · [简体中文](studio.zh-CN.md)

Rainy75 Studio 是运行在 `127.0.0.1` 的本地 macOS 控制面板。它不会将键盘或
凭据暴露到局域网或互联网。

## 要求

- macOS；
- Python 3；
- Xcode Command Line Tools；
- 主机端逐键 RGB 需要 USB-C；
- per-key canvas 和自定义动画需要 open ZMK。

原厂固件只能控制全局颜色、亮度、速度和内置效果。

## 启动

```bash
cd rainy75-studio
cp studio/.env.example studio/.env
./studio/start.command
```

如果浏览器没有自动打开：

```text
http://127.0.0.1:7575
```

`start.command` 会在需要时编译 `rainy75ctl.swift`，启动 Python 服务，并保持
Terminal 进程运行。关闭 Terminal 后，主机端动画与实时同步会停止。

## 界面

### Device

- 连接与固件状态；
- 全局颜色、亮度和 onboard effects；
- macOS / Windows 模式切换；
- 当前动画状态。

### Per-key canvas

- 点击或拖动鼠标绘制按键；
- Fill、Clear、Rainbow、Random；
- 一次发送 83 个逻辑位置的完整 RGB 帧；
- 当前画布保存在浏览器 localStorage。

### Animation lab

支持 Wave、Rainbow、Pulse、Sparkle、Scanner、Digital Rain、Fire 和 Spiral。
Mac 生成动画，并以约 20 FPS 将最新完整帧发送到键盘。播放期间 Studio 必须保持
运行。

### Profiles

配置保存在浏览器 localStorage，不包含 GitHub token。

### Integrations

GitHub 集成只在本地 Python 服务中读取 `studio/.env`。浏览器显示完整年度日历，
实体键盘可显示今天的数量或五周日历。

### Firmware

Firmware 页面只显示 preflight 状态，不提供无保护的网页刷写。固件必须通过文档
中的 shell 脚本安装，并经过镜像、USB 模式和校验和验证。

## GitHub 配置

```dotenv
GITHUB_TOKEN=
GITHUB_POLL_SECONDS=300
GITHUB_PAGE_SECONDS=2.5
```

- `GITHUB_TOKEN` 用于 GraphQL 请求；
- `GITHUB_POLL_SECONDS` 限制为 60-3600 秒；
- `GITHUB_PAGE_SECONDS` 限制为 0.8-10 秒。

高对比度色阶：

| 等级 | 颜色 |
|---|---|
| 0 | 熄灭 |
| 1 | 深蓝 |
| 2 | 亮蓝 |
| 3 | 琥珀色 |
| 4 | 白色 |

实体 heatmap 使用五行，每行七个按键。每行从左到右为周一到周日，其余按键保持
熄灭。

## 运行时依赖

运行 Studio 不需要 Docker。运行路径包括：

- localhost Python HTTP server；
- 用于原厂 VIA 的 Swift `IOKit.hid` helper；
- 用于 open ZMK 的 USB serial management；
- 仅在刷新集成时访问 GitHub GraphQL。

## 故障排查

### Keyboard unavailable

- 使用 USB-C 直接连接；
- 唤醒键盘；
- 原厂固件下关闭 VIA；
- 关闭 `mcumgr`、`screen` 与 serial monitor；
- 刷新页面。

### Serial port busy

同一时间只有一个进程可以占用 `/dev/cu.usbmodem*`。手动运行 `mcumgr` 前停止
Studio，更新后重新启动。

### GitHub token not configured

将 `.env.example` 复制为 `.env`，填入 token，保存后点击 **Refresh**。通常无需
重启服务。

### 页面仍是旧版本

按 `Cmd + Shift + R` 强制刷新。

## 隐私

- 服务只监听 `127.0.0.1`；
- `.env` 被 Git 忽略；
- token 不会返回给浏览器；
- profiles 保存在 localStorage；
- 原厂固件与 recovery image 不会发布。
