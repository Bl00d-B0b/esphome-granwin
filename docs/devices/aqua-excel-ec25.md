# Aqua Excel EC25 Wi-Fi protein skimmer

Aqua Excel EC25 Wi-Fi protein skimmer: ESP32-C3 Granwin module, MCU product id `0x0810`.

## Example

[examples/aqua-excel-ec25.yaml](../../examples/aqua-excel-ec25.yaml) (full device: LEDs, Up key, error code and
message).

## Hardware

- Wi-Fi module: Espressif **ESP32-C3-WROOM-02** (4 MB flash), Granwin firmware on ESP-IDF 4.4.5.
- Secure boot and flash encryption are off: the module can be read and reflashed over its UART.
- MCU product id (command `0x10`): **0x0810**.
- MCU link: UART1, module TX GPIO4 (pin 3), RX GPIO5 (pin 4), 9600 8N1.
- The controller is the Aqua Excel DC pump controller, also used for the brand's DC return pumps.

What the module drives on the controller:

![Controller wiring](../images/controller.svg)

| GPIO | Function | Stock firmware | Example config |
| --- | --- | --- | --- |
| 6 | LED A, top | on = cloud online, 1 s on / 2 s off = Wi-Fi up, cloud offline, off = no Wi-Fi | same, with Home Assistant (API) in place of the cloud |
| 7 | LED B, middle | blinks 100/400 ms while provisioning | blinks 0.5 s while Error Code is not 0 |
| 10 | LED C, bottom | factory test only | ESPHome `status_led` |
| 3 | Up key, pull-down, active high | held 5 s: erase Wi-Fi settings | `Up Button` binary sensor, disabled by default |

The Up key is also read by the MCU (each press raises the speed), so in ESPHome it is only for information. All
other keys go to the MCU: Power toggles the pump, Up / Down change the speed, Feed toggles feeding mode and sets the
feeding time in 5-minute steps (5-50).

### Controller keys and MCU commands

| Action | Result |
| --- | --- |
| Power, Up, Down, Feed, held | same as one press. Feed during feeding adds 5 min |
| Pairs of keys | Power toggles the pump, the other key is ignored; pairs without Power do nothing |
| Power held at power-up | factory test, see [Protocol](../protocol.md#0x07-factory-test); the keys do nothing and the pump stays off until the next power cycle |

## Datapoints

| ID | Type | Meaning | Notes |
| --- | --- | --- | --- |
| 1 | `0x01` bool | pump on / off | reads 0 during the delay start after power-on |
| 2 | `0x12` | power, W | from the pump driver |
| 3 | `0x12` | delay start, s | after power-on and after feeding; the MCU's minimum is 3 |
| 4 | `0x12` | speed 1-16 | soft start 1 -> 2 -> 7 -> target within ~3 s; 1 in feeding mode; 0 when off |
| 5 | `0x51` enum | mode: 0 circulation, 1 feeding | 2 (wave, shared app with wave pumps) is refused by the EC25 |
| 6 | `0x41` | error | see [Errors](#errors) |
| 7 | `0x12` | feeding time, min | MCU clamps to 5-50; accepts 1-minute steps over UART |
| 8 | `0x12` | measured pump rpm | changes with the load, not a target |
| 9 | `0x12` | countdown | feeding minutes left in mode 1, delay-start seconds after power-on |

The MCU uses four types only: `0x01` (datapoint 1), `0x12` (2, 3, 4, 7, 8, 9), `0x51` (5) and `0x41` (6); no string,
raw or `0x2x` datapoints. It rejects a set with any other type than the one it reports (see
[Protocol](../protocol.md#integer-types)).

An on/off command does not use the delay start (about 3 s soft start). An idle MCU reports once a minute; a
change is reported 3 times, 3 s apart.

### Errors

Error Code is datapoint 6 as a number, Error Message its meaning.

| Error Code | Error Message |
| --- | --- |
| 0 | OK |
| 1 | No water protection |
| 2 | Pump stalled |
| 4 | Motor fault |
| 8 | Controller fault |
| 16 | Power supply abnormal |

### Speed vs power

Typical values in circulation mode:

| Speed | 1 | 4 | 8 | 12 | 16 |
| --- | --- | --- | --- | --- | --- |
| W | 7-8 | 8-10 | 12 | 15 | 16-17 |
| rpm | ~2450 | ~2650 | ~2950 | ~3200 | ~3300 |

**Raise the speed carefully**: at high speeds the foam can overflow the collection cup.
