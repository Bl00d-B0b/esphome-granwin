# ESPHome Granwin MCU component

`granwin` is an [ESPHome](https://esphome.io) external component for devices with a Granwin ("GWIN SDK") Wi-Fi
module. In these devices the module is only a cloud bridge; a separate MCU runs the hardware and exchanges numbered
datapoints with the module over a UART. ESPHome replaces the cloud firmware and talks to the MCU directly, so the
device works locally with Home Assistant.

It works like the Tuya MCU component: entities bind to datapoint numbers. The protocol is different, so the `tuya`
component does not work on these devices.

## Use

```yaml
external_components:
  - source: github://Bl00d-B0b/esphome-granwin@main
    components: [granwin]
```

Pin a tag (`@v1.0.0`) for a version that does not change under you.

## ESPHome version

| ESPHome | Support |
| --- | --- |
| 2026.12.0 and later | everything |
| 2026.11.x | everything except `mcu_watchdog` with `action: reset` |
| older | not supported |

## Supported devices

| Device | Product id | Module | Status | Docs | Example |
| --- | --- | --- | --- | --- | --- |
| Aqua Excel EC25 protein skimmer | `0x0810` | ESP32-C3-WROOM-02 | tested | [EC25](docs/devices/aqua-excel-ec25.md) | [config](examples/aqua-excel-ec25.yaml) |

## Documentation

- [Configuration](docs/configuration.md): hub options, platforms, finding the datapoints of a new device.
- [Protocol](docs/protocol.md): frames, commands, datapoint types, what is and is not implemented.
- Devices: [Aqua Excel EC25 protein skimmer](docs/devices/aqua-excel-ec25.md).

## Other devices

Granwin modules are used in many kinds of devices. Each device has its own datapoints and product id, and needs no
code: [find its datapoints](docs/configuration.md#finding-the-datapoints-of-a-new-device) and add entities for them.
Open a [new device issue](../../issues/new?template=new-device.md) with the product id, the datapoints
from the config log and what each one does. Do not post a full flash dump publicly: it holds the Wi-Fi password, the
device keys and the cloud credentials.

## License

Like ESPHome: the C++ code is GPLv3, the Python code MIT. See [LICENSE](LICENSE).
