# Configuration

```yaml
external_components:
  - source: github://Bl00d-B0b/esphome-granwin@main
    components: [granwin]

uart:
  tx_pin: GPIO4
  rx_pin: GPIO5
  baud_rate: 9600

granwin:
  time_id: sntp_time
  mcu_watchdog:
    action: reboot
    timeout: 5min
```

The UART needs `baud_rate: 9600` and both pins. The config log lists the product id and every datapoint the MCU has
reported:

```text
[C][granwin:218]: Granwin:
[C][granwin:220]:   Product id: 0x0810
[C][granwin:228]:   MCU watchdog: reboot after 300 s without a frame
[C][granwin:241]:   Datapoint 1: bool, size 1 (0x01), value 1
[C][granwin:241]:   Datapoint 4: int, size 2 (0x12), value 8
```

## Hub

- **id** (*Optional*): ID of the hub, needed for lambdas and for more than one hub.
- **uart_id** (*Optional*): the UART bus.
- **time_id** (*Optional*): a `time` component; the MCU's date requests (`0x09`) are answered in its local time.
  Without it they are ignored.
- **mcu_watchdog** (*Optional*): act when the MCU sends no frame for `timeout`. An idle MCU reports about once a
  minute; halfway to the timeout the hub queries the datapoints once.
  - **action** (*Optional*): `reboot` (default) restarts the module, `warn` only logs.
    `reset` holds TX low for `reset_time` and reboots after three resets in a row without an answer. It needs
    UART TX break support, which ESPHome 2026.11 does not have; take `uart` from a branch that has it:

    ```yaml
    external_components:
      - source: github://Bl00d-B0b/esphome@tuya-mcu-recovery-2026.11.2
        components: [uart]
      - source: github://Bl00d-B0b/esphome-granwin@main
        components: [granwin]
    ```
  - **timeout** (*Optional*, time): at least `3min`, default `5min`.
  - **reset_time** (*Optional*, time, `reset` only): 50 ms to 5 s, default `500ms`.
- **on_datapoint_update** (*Optional*, automation): runs on every report of `sensor_datapoint`. `x` is a
  `granwin::GranwinDatapoint` with `id`, `type`, `value` (integers) and `raw` (bytes of a string or raw datapoint).

In the stock firmware `0x04` erases the Wi-Fi settings and restarts into setup mode, and `0x08` also erases the
cloud registration. granwin keeps the ESPHome Wi-Fi settings and answers `0x04` and `0x08` without doing anything else.

Every MCU command other than `0x80`, `0x81` and `0x82` is logged as a warning with the raw frame:

```text
[W][granwin]: MCU cmd 0x04: 55 AA 04 00 03 FE
```

### Lambdas

```yaml
- lambda: |-
    id(granwin_hub).set_datapoint_value(4, 8);            // with the type the MCU reported
    id(granwin_hub).set_datapoint_value(30, 0x12, 100);   // explicit type, before the first report
    id(granwin_hub).set_datapoint_string(20, "text");     // up to 250 bytes
    id(granwin_hub).set_datapoint_raw(21, {0x01, 0x02});
    id(granwin_hub).query_datapoints();
    uint16_t pid = id(granwin_hub).get_product_id();      // 0 until the MCU answers
```

## Platforms

All platforms take **granwin_id** (*Optional*) to pick the hub. Entities show only what the MCU reports; nothing is
sent at boot.

| Platform | Keys |
| --- | --- |
| `switch` | **switch_datapoint** |
| `number` | **number_datapoint**, **min_value**, **max_value** (integers), *step* (default 1), *signed* |
| `select` | **enum_datapoint** or **int_datapoint**, **options** (map value -> name) |
| `sensor` | **sensor_datapoint**, *signed* |
| `binary_sensor` | **sensor_datapoint**, *bitmask* (on while any of these bits is set; default: value not 0) |
| `text_sensor` | **sensor_datapoint**; strings as text, raw as hex, integers as decimal |

Plus the usual options of each entity type (`name`, `icon`, `entity_category`, filters, ...).

**signed** (*Optional*, boolean, default `false`): read the value as a signed number of its size, for example
`FF FE` as -2 instead of 65534, and send negative numbers as two's complement. A `number` needs it for a negative
`min_value`. The MCU's type code does not say whether a value is signed; the stock module always reads unsigned.

### Product id sensor

```yaml
text_sensor:
  - platform: template
    name: MCU Product ID
    entity_category: diagnostic
    update_interval: 60s
    lambda: |-
      uint16_t pid = id(granwin_hub).get_product_id();
      if (pid == 0)
        return {};
      return str_sprintf("0x%04X", pid);
```

## Finding the datapoints of a new device

1. Flash a config with only `uart`, `granwin:` and `logger: level: DEBUG`.
2. The config log (shown when you open the logs) lists the product id and every datapoint the MCU reported, with
   type and value. The MCU reports all of them about once a minute.
3. Change things on the device with its keys and watch which datapoint changes.
4. Add entities for them and open an issue with the product id and the list.
