# Life Receit

ESP32-C3 firmware that drives a 58 mm ESC/POS thermal printer (EM5820) with a Wi-Fi access point, a web print page, an admin page and a small key-protected print API.

## Hardware

- Seeed Studio XIAO ESP32-C3
- EM5820 58 mm thermal printer (TTL serial, 9600 baud)
- Printer power supply: 5-9 V DC, 2 A or more (separate from the C3)

### Wiring (printer TTL header: VCC, CTS, TX, RX, GND)

| Printer pin | XIAO ESP32-C3 | Note |
|---|---|---|
| RX | D6 (GPIO21, TX) | Data to the printer |
| GND | GND | **Required**: ground must be shared with the printer supply |
| TX | D7 (GPIO20, RX) | Optional (status replies). Use a 1k/2k divider: printer TX - 1k - D7, 2k from D7 to GND |
| CTS | not connected | |
| VCC | not connected | It passes through the supply voltage (e.g. 9 V). Never connect it to the C3. |

Power the C3 from USB-C, or from a 5 V supply on its 5V pin (not both at once).

## Dependencies

- Python 3 with [PlatformIO](https://platformio.org/): `pip install platformio`
- Platform `espressif32@6.9.0` (pinned in `platformio.ini`, downloaded automatically on first build)
- Arduino framework libraries used (all bundled with the platform): `WiFi`, `WebServer`, `Preferences`, `ESPmDNS`

## Build and flash

```
pio run                                  # build
pio run -t upload --upload-port COMx     # flash (find COMx in Device Manager)
pio device monitor                       # serial log at 115200
```

Use `python -m platformio ...` if `pio` is not on your PATH. If the board isn't detected, hold BOOT while plugging in USB to enter download mode. The COM port number can change between boards.

## Usage

1. Join the Wi-Fi **Life Receit** (WPA2 password `4188085980`).
2. Open `http://192.168.4.1` (or `http://receipt.local`) to print text.
3. Open `/admin` (user `admin`, same password as the Wi-Fi) to:
   - scan for and join a home Wi-Fi network (the AP stays on),
   - set or generate the API key (the API is disabled while the key is blank).
4. Once joined to your network, the admin page shows the assigned IP. Use `http://` explicitly; the device does not serve HTTPS.

### API

```
curl -X POST -H "X-API-Key: YOURKEY" --data-binary "Hello" http://receipt.local/api/print
```

- Key via `X-API-Key` header or `?key=` query. A `text` form field or `?text=` also works.
- 401 for a wrong key, 403 if no key is configured, 400 for empty or over 2000 characters.

## Notes

- Text is converted from UTF-8 to code page 850 (French accents supported). Unsupported characters print as `?`.
- There is no flow control (CTS unused), so lines are paced by 60 ms in `printText()`.
- The AP SSID/password and admin password are constants at the top of `src/main.cpp`. Change them before sharing the code publicly.
- Wi-Fi credentials and the API key are stored in the C3's flash (NVS).
