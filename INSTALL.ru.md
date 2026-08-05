# Установка ZMK-прошивки

[English](INSTALL.md) · [Русский](INSTALL.ru.md) · [简体中文](INSTALL.zh-CN.md)

Инструкция по установке open ZMK на Wobkey Rainy75 Pro, обновлению и возврату на
заводскую прошивку.

> [!WARNING]
> - Неправильный образ или потеря питания во время записи могут вывести клавиатуру из
>   рабочего состояния.
> - До начала установки обязательно подготовь stock recovery image.
> - Выбери правильную физическую раскладку: **ANSI** или **ISO**.
> - При полной потере USB для восстановления может понадобиться Telink programmer через
>   SWS pads: [docs/recovery.md](docs/recovery.md).
> - Open ZMK поддерживает USB и Bluetooth, но не заводской 2.4 GHz донгл.

## 1. Что понадобится

- Rainy75 Pro на stock firmware, USB VID:PID `320f:5055`;
- качественный USB-C кабель;
- macOS или Linux;
- примерно 8 ГБ свободного места для первой Docker-сборки;
- Docker Desktop на Apple Silicon для `docker-build.sh`;
- Python 3 и Xcode Command Line Tools на macOS;
- официальный updater Rainy75 для извлечения recovery image.

## 2. Подготовь заводской recovery image

Репозиторий не содержит stock firmware, потому что это проприетарный файл производителя.
Извлеки его локально из официального Windows updater:

```bash
python3 -m pip install dnfile
python3 reverse/tools/extract_stock_firmware.py \
  "Rainy 75 firmware.exe" \
  -o reverse/firmware/firmware_ota.bin
```

Проверь файл:

```bash
python3 reverse/tools/prepare_ota.py \
  --info reverse/firmware/firmware_ota.bin
shasum -a 256 reverse/firmware/firmware_ota.bin
```

Храни образ приватно. Не добавляй его в Git и не публикуй.

## 3. Сборка на macOS Apple Silicon

Запусти Docker Desktop и выбери физическую раскладку:

```bash
LAYOUT=ansi ./docker-build.sh
# или
LAYOUT=iso ./docker-build.sh
```

Результаты появятся в `dist/<layout>/`:

```text
combined.bin
zmk.signed.bin
bridge_ota.bin
SHA256SUMS
```

`combined.bin` используется при первом переходе со stock. `zmk.signed.bin` используется
для последующих обновлений через MCUboot.

## 4. Первая установка с macOS

1. Закрой VIA, Rainy75 Studio, serial console и `mcumgr`.
2. Подключи клавиатуру по USB-C.
3. Переключи её в проводной режим.
4. Запусти установщик с правильной раскладкой:

```bash
./install_zmk_macos.sh --layout ansi
# или
./install_zmk_macos.sh --layout iso
```

Перед записью скрипт проверяет:

- наличие stock recovery image;
- SHA-256 recovery image;
- наличие bridge и combined image;
- USB identity `320F:5055`;
- выбранную раскладку;
- доступность macOS HID transport.

Установка выполняется в два этапа:

1. stock HID OTA записывает временный bridge;
2. bridge через USB serial записывает MCUboot + ZMK и проверяет данные чтением обратно.

Не отключай кабель до сообщения `Installation complete`.

## 5. Запуск Rainy75 Studio

После успешной установки:

```bash
cp studio/.env.example studio/.env
./studio/start.command
```

Адрес: `http://127.0.0.1:7575`.

## 6. Обновление уже установленной ZMK

Останови Studio и другие процессы, использующие `/dev/cu.usbmodem*`. Загрузи подписанный
образ в неактивный слот MCUboot:

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" \
  image upload dist/ansi/zmk.signed.bin
```

Для ISO замени `ansi` на `iso`. Затем:

```bash
mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" image list

mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" image test <HASH>

mcumgr --conntype serial \
  --connstring "dev=/dev/cu.usbmodemXXXX,baud=115200" reset
```

После загрузки проверь, что новый образ имеет состояния `active` и `confirmed`. Если тестовый
образ не стартует и не подтверждается, MCUboot может откатиться на предыдущую версию.

## 7. Возврат на stock

Убедись, что `reverse/firmware/firmware_ota.bin` существует и проверен. Затем:

```bash
./restore_stock.sh
```

Неинтерактивный вариант:

```bash
./restore_stock.sh -y
```

Или укажи собственный путь:

```bash
./restore_stock.sh /path/to/firmware_ota.bin
```

Скрипт записывает заводской образ через management channel и оставляет область персональных
данных/калибровки отдельно от основной прошивки.

## 8. Linux

На Linux используй `build.sh`, `install_zmk.sh` и udev rule
`99-rainy75-zmk.rules`. Полные команды и зависимости находятся в английской версии:
[INSTALL.md](INSTALL.md).

## 9. Устранение проблем

### Видно `320F:5088`

Это 2.4 GHz receiver. Подключи USB-C напрямую и включи wired mode.

### `Keyboard OTA interface not found`

Закрой VIA и другие HID-программы, переподключи USB, проверь wired mode.

### `/dev/cu.usbmodem*` занят

Останови Rainy75 Studio, `screen`, `cat`, serial monitor или другой `mcumgr`.

### Новый образ не загружается

Не помечай сомнительный образ как permanent. Используй `image test`; MCUboot сохранит путь
к откату.

### USB полностью не определяется

Переходи к hardware recovery:
[docs/recovery.md](docs/recovery.md).
