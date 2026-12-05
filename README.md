# ESPHome Granwin MCU component

This is the `dev` branch, for ESPHome dev. For the current ESPHome release use `main`.

`granwin` is an [ESPHome](https://esphome.io) external component for devices with a Granwin ("GWIN SDK") Wi-Fi
module. In these devices the module is only a cloud bridge; a separate MCU runs the hardware and exchanges numbered
datapoints with the module over a UART. The component replaces the cloud firmware with ESPHome and talks to the MCU
directly, so the device works locally with Home Assistant.

It works like the Tuya MCU component: entities bind to datapoint numbers. The protocol itself is different, so the
`tuya` component does not work on these devices.

## Use

```yaml
external_components:
  - source: github://Bl00d-B0b/esphome-granwin@dev
    components: [granwin]
```

| Branch | For |
| --- | --- |
| `main` | the current ESPHome release (tested on 2026.11) |
| `dev` | ESPHome dev |

Pin a tag (`@v1.0.0`) for a version that does not change under you.

## Documentation

- [Configuration](docs/configuration.md)
- [Protocol](docs/protocol.md)
- Devices: [Aqua Excel EC25 protein skimmer](docs/devices/aqua-excel-ec25.md)

## Supported devices

| Device | Module | Product id | Config |
| --- | --- | --- | --- |
| Aqua Excel EC25 protein skimmer | ESP32-C3-WROOM-02 | `0x0810` | [example](examples/aqua-excel-ec25.yaml) |

Other Aqua Excel DC devices (return pumps) use the same controller; if their Wi-Fi module runs Granwin firmware they
probably work with their own set of datapoints. Got one running? Open an issue or a pull request against `dev` with the product id and the datapoints.

## Status

### Implemented

- Frame parsing and checksum, both directions.
- Datapoint reports (`0x81`) with the same two acks as the stock firmware; set (`0x80`) and query (`0x82`).
- Integer, boolean, enum, bit field, string and raw datapoints.
- Platforms: switch, number, select, sensor, binary_sensor, text_sensor.
- Chips: uses only `uart`, no chip-specific code. CI compiles `tests/` for ESP32 (Arduino and ESP-IDF), ESP32-C3,
  ESP8266, RP2040, BK72xx, LN882x and RTL87xx. Only the ESP32-C3 runs on real hardware so far.
- Product id request at boot (`0x10`), shown in the config log and readable from lambdas.
- Network status to the MCU (`0x05`), on every change and on request.
- Local time for the MCU's date request (`0x09`).
- MCU restore (`0x04`: reply and restart) and network reset (`0x08`: reply and `on_reset`).
- `on_datapoint_update` automation.
- `mcu_watchdog`: reboot when the MCU stays silent (new; the stock firmware has none).
- `ignore_mcu_update_on_datapoints`, `number` `multiply`, `select` `optimistic`, typed `on_datapoint_update`.

### Not implemented

- Factory test (`0x07`, scan for the `GRANWIN_FACTORY_TEST` network).
- BLE remote pairing (`0x21`, `0x23`).
- MCU firmware update (`0xE0`). The stock firmware only announces an update; no transfer is implemented there
  either. See [Protocol](docs/protocol.md#0xe0-mcu-update).
- `mcu_watchdog` actions `warn` and `reset` (they are on `main`).

### Left out on purpose

- The Granwin / Alibaba cloud (registration, MQTT, cloud OTA): ESPHome talks to Home Assistant instead.
- BLE and SoftAP provisioning: use ESPHome's Wi-Fi settings and captive portal.
- The stock 5-second key press that erases Wi-Fi: ESPHome has no such provisioning state.

### Open questions

- What makes the MCU send `0x04` or `0x08` (a key combination?).

## Background

The protocol was worked out from the stock module firmware and checked on the wire with an EC25. There is no
public documentation from Granwin.

Granwin also offers an AT-command variant of the same cloud link for Ai-Thinker modules
(`AT+GWDEVICENAME`, `AT+GWCONNECTCONFIG`, `AT+GWAWSPUB`; see the
[Ai-Thinker guide](https://aithinker-combo-guide.readthedocs.io/en/latest/docs/command-set/Granwin_AT_Commands.html)).
It has no MCU update commands. This component covers the binary `AA 55` variant only.

## License

Like ESPHome: the C++ code is GPLv3, the Python code MIT. See [LICENSE](LICENSE).
