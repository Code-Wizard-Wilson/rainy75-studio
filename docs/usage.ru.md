# Использование клавиатуры

[English](usage.md) · [Русский](usage.ru.md) · [简体中文](usage.zh-CN.md)

Эта страница описывает именно open ZMK firmware. Комбинации из reverse-engineering
документов относятся к заводской прошивке и здесь не применяются.

Клавиша **Fn** находится в нижнем ряду между правым Command/Alt и правым Control.

## Основные сочетания

| Сочетание | Действие |
|---|---|
| `Fn + Esc` | разблокировать редактирование в ZMK Studio |
| `Fn + M` | macOS <-> Windows |
| `Fn + F1 ... F12` | обычные F1-F12 в macOS mode |
| `Fn + 1 / 2 / 3` | выбрать Bluetooth profile 1 / 2 / 3 |
| `Fn + 4` или `Fn + Home` | переключить USB <-> Bluetooth |
| `Fn + Del` | удалить bond активного Bluetooth profile |
| `Fn + Backspace` | RGB on/off |
| `Fn + Enter` | следующий onboard RGB effect |
| `Fn + #` | сменить hue |
| `Fn + Up / Down` | яркость RGB |
| `Fn + Left / Right` | скорость RGB |
| `Fn + B` | показать battery gauge примерно на 3 секунды |

## Режим macOS

macOS mode включён по умолчанию после загрузки:

```text
Control · Option · Command · Space · Command · Fn · Control
```

В верхнем ряду:

- F1/F2 — яркость экрана;
- F3 — Mission Control;
- F4 — обзор приложений;
- F5/F6 — обычные F5/F6;
- F7/F8/F9 — previous, play/pause, next;
- F10/F11/F12 — mute, volume down, volume up.

Удерживай `Fn`, чтобы отправлять обычные F1-F12.

## Режим Windows

Windows mode использует стандартный порядок `Ctrl · Win · Alt`. Верхний ряд сразу
отправляет F1-F12. Переключение выполняется через `Fn + M` или Rainy75 Studio:
**Device -> Host mode**.

Выбор сохраняется в settings storage клавиатуры и восстанавливается после выключения.

## Bluetooth

Доступны три независимых профиля.

1. Выбери profile через `Fn + 1`, `Fn + 2` или `Fn + 3`.
2. Включи wireless switch под CapsLock keycap.
3. Переключи output на BLE через `Fn + 4`.
4. Найди устройство **Rainy 75 Pro** в настройках Bluetooth.

Для повторного сопряжения:

1. выбери нужный profile;
2. нажми `Fn + Del`;
3. удали старое устройство в macOS/Windows;
4. выполни pairing заново.

После холодного старта первое подключение иногда требует повторной попытки.

## ZMK Studio

ZMK Studio доступен через Bluetooth, а не USB, чтобы USB serial оставался доступен для
MCUboot DFU.

1. Открой `https://zmk.studio` в Chrome или Edge.
2. Выбери Bluetooth connection.
3. Подключи Rainy 75 Pro.
4. Нажми `Fn + Esc`, чтобы разблокировать редактирование.

При ошибке о missing service очисти bond на клавиатуре через `Fn + Del`, забудь устройство
в ОС и Chrome Bluetooth internals, затем выполни pairing заново.

## RGB

Onboard RGB работает без запущенного Mac-приложения. Поклавишные статические кадры,
host-generated animations и GitHub display требуют Rainy75 Studio по USB.

При остановке host display Studio отправляет команду возврата к onboard RGB engine.

## USB serial и обновление firmware

Serial console и `mcumgr` используют один `/dev/cu.usbmodem*` на macOS или
`/dev/ttyACM*` на Linux. Одновременно порт может использовать только один процесс.

Просмотр лога:

```bash
screen /dev/cu.usbmodemXXXX 115200
```

Обновление:

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" \
  image upload dist/ansi/zmk.signed.bin
```

После загрузки используй `image list`, `image test <hash>` и `reset`. Не закрывай путь
отката, пока не проверишь новую сборку.

## Если клавиатура перестала вводить символы

- проверь host mode в Rainy75 Studio;
- на Mac выбери macOS mode;
- отключи host-generated animation, если serial занят;
- проверь USB/Bluetooth output через `Fn + 4`;
- переподключи кабель;
- при Bluetooth очисти bond и выполни pairing заново.
