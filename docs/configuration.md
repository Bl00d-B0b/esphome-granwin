# Configuration (branch `dev`)

For ESPHome dev. The `main` branch has its own copy of this page for the current release.

```yaml
external_components:
  - source: github://Bl00d-B0b/esphome-granwin@dev
    components: [granwin]
```

The `granwin` component talks to the MCU of a device built around a Granwin Wi-Fi module, for example the
Aqua Excel EC25 protein skimmer. In these devices the Wi-Fi module is only a bridge: a separate MCU drives the
hardware and exchanges numbered datapoints with the module over a serial line.

The component requires a [UART bus](https://esphome.io/components/uart) with a `baud_rate` of 9600 and both pins configured.

```yaml
# Example configuration entry
uart:
  tx_pin: GPIO4
  rx_pin: GPIO5
  baud_rate: 9600

granwin:
```

The config log lists the datapoints the MCU has reported so far:

```text
[C][granwin:064]: Granwin:
[C][granwin:086]:   Datapoint 1: bool, size 1 (0x01) (value: 1)
[C][granwin:086]:   Datapoint 2: int, size 2 (0x12) (value: 12)
[C][granwin:086]:   Datapoint 4: int, size 2 (0x12) (value: 8)
[C][granwin:086]:   Datapoint 5: enum, size 1 (0x51) (value: 0)
[C][granwin:086]:   Datapoint 6: bitmask, size 1 (0x41) (value: 0)
[C][granwin:067]:   Product: 0x0810
```

The MCU only answers a query for datapoints it was asked about, so a datapoint shows up once an entity or an
`on_datapoint_update` automation uses it, or when the MCU reports it on its own.

## Datapoint types

The low nibble of an integer type is the size of the value in bytes. Values are read unsigned, as the stock module
does; see `signed` on the sensor and number platforms.

| Type | Meaning |
| --- | --- |
| `0x01` to `0x18` | Boolean (`0x01`) or integer of 1 to 4 bytes |
| `0x21` to `0x28` | Integer of 1 to 4 bytes (no known difference to `0x1x`) |
| `0x41` to `0x48` | Fault bit field |
| `0x51` | Enum |
| `0xAF` | Raw bytes |
| `0xBF` | String |

## Configuration variables

- **time_id** (*Optional*, [ID](https://esphome.io/guides/configuration-types/#id)): The [Time](https://esphome.io/components/time/) the MCU's date
  requests are answered from, in local time.

- **mcu_watchdog** (*Optional*): Restart the module when the MCU sends no frame for some time. The MCU has no
  heartbeat; an idle one reports about once a minute. Halfway to the timeout the component queries the datapoints
  once.

  - **action** (*Optional*, string): `reboot`, the only action. Defaults to `reboot`.
  - **timeout** (*Optional*, [Time](https://esphome.io/guides/configuration-types/#time)): Time without a frame, at least `3min`.
    Defaults to `5min`.

- **ignore_mcu_update_on_datapoints** (*Optional*, list): A list of datapoints to ignore MCU updates for. Useful for
  certain broken/erratic hardware and debugging.

- **id** (*Optional*, [ID](https://esphome.io/guides/configuration-types/#id)): Manually specify the ID used for code generation.
  Required for more than one `granwin` hub.

- **uart_id** (*Optional*, [ID](https://esphome.io/guides/configuration-types/#id)): The ID of the [UART bus](https://esphome.io/components/uart).

Automations:

- **on_datapoint_update** (*Optional*): An automation to perform when the MCU reports a datapoint. See
  [`on_datapoint_update`](#on_datapoint_update).
- **on_reset** (*Optional*): An automation to perform when the MCU asks the module to forget its network settings.
  See [`on_reset`](#on_reset).

## Network status

The MCU is told the state of the module, with the Wi-Fi signal strength, on every change and on request:

| State | Sent when |
| --- | --- |
| 1 | The network is not connected |
| 2 | The network is connected, no API or MQTT client is connected |
| 3 | The [captive portal](https://esphome.io/components/captive_portal/) is active |
| 4 | An API or MQTT client is connected |

## Automations

### `on_datapoint_update`

This automation will be triggered when a Granwin datapoint update is received.
A variable `x` is passed to the automation for use in lambdas.
The type of `x` variable is depending on `datapoint_type` configuration variable:

- *raw*: `x` is `std::vector<uint8_t>`
- *string*: `x` is `std::string`
- *bool*: `x` is `bool`
- *int*: `x` is `int`
- *uint*: `x` is `uint32_t`
- *enum*: `x` is `uint8_t`
- *bitmask*: `x` is `uint32_t`
- *any*: `x` is `granwin::GranwinDatapoint`

```yaml
granwin:
  on_datapoint_update:
    - sensor_datapoint: 6
      datapoint_type: bitmask
      then:
        - lambda: |-
            ESP_LOGD("main", "on_datapoint_update 0x%02X", (unsigned) x);
    - sensor_datapoint: 7 # sample dp
      datapoint_type: string
      then:
        - lambda: |-
            ESP_LOGD("main", "on_datapoint_update %s", x.c_str());
    - sensor_datapoint: 6
      datapoint_type: any # this is optional
      then:
        - lambda: |-
            ESP_LOGD("main", "on_datapoint_update type 0x%02X", x.type);
```

### Configuration variables

- **sensor_datapoint** (**Required**, int): The datapoint id number of the sensor.
- **datapoint_type** (*Optional*, string): The datapoint type one of *raw*, *string*, *bool*, *int*, *uint*, *enum*,
  *bitmask* or *any*.
- See [Automation](https://esphome.io/automations).

### `on_reset`

This automation is triggered when the MCU sends the network reset command, usually after a key combination on the
device. The component acknowledges the command and does nothing else.

```yaml
granwin:
  on_reset:
    - logger.log: "Network reset requested"
```

When the MCU sends the restart command, the module restarts.

### Setting a datapoint from a lambda

```yaml
- lambda: |-
    id(my_granwin).set_integer_datapoint_value(4, 8);
    id(my_granwin).set_string_datapoint_value(20, "text");
    uint16_t pid = id(my_granwin).get_product_id();  // 0 until the MCU answers
    id(my_granwin).set_raw_datapoint_value(21, {0x01, 0x02});
```

An integer value is sent with the type the MCU reported for the datapoint, so not before its first report. A value
equal to the last report is not sent. Strings and raw values hold up to 250 bytes.

## Platforms

All platforms accept **granwin_id** (*Optional*, [ID](https://esphome.io/guides/configuration-types/#id)), the hub to use.

```yaml
switch:
  - platform: granwin
    name: "Pump"
    switch_datapoint: 1

number:
  - platform: granwin
    name: "Speed"
    number_datapoint: 4
    min_value: 1
    max_value: 16
    step: 1

select:
  - platform: granwin
    name: "Mode"
    enum_datapoint: 5
    options:
      0: Circulation
      1: Feeding

sensor:
  - platform: granwin
    name: "Power"
    sensor_datapoint: 2
    unit_of_measurement: W
    device_class: power

binary_sensor:
  - platform: granwin
    name: "No Water"
    sensor_datapoint: 6
    bitmask: 0x01

text_sensor:
  - platform: granwin
    name: "Text"
    sensor_datapoint: 20
```

### Switch

- **switch_datapoint** (**Required**, int): The datapoint id number of the switch.
- All other options from [Switch](https://esphome.io/components/switch/#config-switch).

### Number

- **number_datapoint** (**Required**, int): The datapoint id number of the number.
- **min_value** (**Required**, float): The minimum value this number can be.
- **max_value** (**Required**, float): The maximum value this number can be.
- **step** (**Required**, float): The granularity with which the number can be set.
- **multiply** (*Optional*, float): Multiply each value by this number before it is sent to the MCU, and divide
  each reported value by it. Defaults to `1`.
- **signed** (*Optional*, boolean): Read the value as a signed number of its size and send negative values as two's
  complement. Needed for a negative `min_value`. Defaults to `false`.
- All other options from [Number](https://esphome.io/components/number/#config-number).

### Select

- **enum_datapoint** (**Required**, int): The enum datapoint id number for the select.
  Exactly one of *enum_datapoint* or *int_datapoint* must be set.
- **int_datapoint** (**Required**, int): The int datapoint id number for the select.
  Exactly one of *enum_datapoint* or *int_datapoint* must be set.
- **options** (**Required**, Map[int, str]): A mapping from values (int) to option names (str). Option names must
  be unique.
- **optimistic** (*Optional*, boolean): Whether to operate in optimistic mode - when in this mode,
  any command sent to the Select will immediately update the reported state.
- All other options from [Select](https://esphome.io/components/select/#config-select).

### Sensor

- **sensor_datapoint** (**Required**, int): The datapoint id number of the sensor.
- **signed** (*Optional*, boolean): Read the value as a signed number of its size, for example `FF FE` as -2.
  Defaults to `false`.
- All other options from [Sensor](https://esphome.io/components/sensor/#config-sensor).

### Binary Sensor

- **sensor_datapoint** (**Required**, int): The datapoint id number of the binary sensor.
- **bitmask** (*Optional*, int): The sensor is on while any of these bits is set. Without it the sensor is on while
  the value is not zero.
- All other options from [Binary Sensor](https://esphome.io/components/binary_sensor/#config-binary_sensor).

### Text Sensor

A string datapoint is published as text, a raw one as hexadecimal digits and an integer one as a decimal number.

- **sensor_datapoint** (**Required**, int): The datapoint id number of the text sensor.
- All other options from [Text Sensor](https://esphome.io/components/text_sensor/#config-text_sensor).

## See Also

- [UART Bus](https://esphome.io/components/uart)
- [granwin.h](../components/granwin/granwin.h)
