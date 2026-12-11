# Aqua Excel EC25 Wi-Fi protein skimmer

Aqua Excel EC25 Wi-Fi protein skimmer: ESP32-C3 Granwin module, MCU product id `0x0810`. Tested with ESPHome.

## Example

[examples/aqua-excel-ec25.yaml](../../examples/aqua-excel-ec25.yaml) (full device: LEDs, Up key, error code and
message).

## Hardware

- Wi-Fi module: Espressif **ESP32-C3-WROOM-02** (4 MB flash), Granwin firmware on ESP-IDF 4.4.5.
- Secure boot and flash encryption are off: the module can be read and reflashed over its UART.
- MCU product id (command `0x10`): **0x0810**, sent high byte first: `55 AA 10 02 08 10 29 FE` (seen on the wire). The stock module keeps it in
  NVS (`blecfg` / `gwinpid` = 2064) and picks the cloud product from a factory table of 28 product ids.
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

Tested on one unit with every MCU command logged:

| Action | Result |
| --- | --- |
| Power, Up, Down, Feed, each held 5 s and 10 s | normal function only; a hold is one press. Feed during feeding adds 5 min |
| Pairs of keys, held 5 s and 10 s | Power toggles the pump, the other key is ignored; pairs without Power do nothing |
| Power held at power-up | factory test: `0x07` every 0.5 s, see [Protocol](../protocol.md#0x07-factory-test) |

None of them sent `0x04` (restore) or `0x08` (reset). Feed, Up, Down and pairs held at power-up are not tested.

## Datapoints

| ID | Type | Meaning | Notes |
| --- | --- | --- | --- |
| 1 | `0x01` bool | pump on / off | reads 0 during the delay start after power-on |
| 2 | `0x12` | power, W | from the pump driver |
| 3 | `0x12` | delay start, s | after power-on and after feeding; the MCU's minimum is 3 |
| 4 | `0x12` | speed 1-16 | soft start 1 -> 2 -> 7 -> target within ~3 s; 1 in feeding mode; 0 when off |
| 5 | `0x51` enum | mode: 0 circulation, 1 feeding | 2 (wave, shared app with wave pumps) is refused by the EC25 |
| 6 | `0x41` | error = LCD P-code | see below |
| 7 | `0x12` | feeding time, min | MCU clamps to 5-50; accepts 1-minute steps over UART |
| 8 | `0x12` | measured pump rpm | changes with the load and moves with the power (datapoint 2), see below |
| 9 | `0x12` | countdown | feeding minutes left in mode 1, delay-start seconds after power-on |

The MCU uses four types only: `0x01` (datapoint 1), `0x12` (2, 3, 4, 7, 8, 9), `0x51` (5) and `0x41` (6); no string,
raw or `0x2x` datapoints. It rejects a set with any other type than the one it reports (see
[Protocol](../protocol.md#integer-types)).

Datapoint 8 is the measured rpm, not a target. At a fixed speed 8 it changed about 1,800 times in 30 hours
(2,416 to 3,233 rpm) and follows the power: about 3,100-3,200 rpm at 12 W against 2,540-2,620 rpm at 10 W, in
blocks of several hours (water level or air draw). The rpm line in the stock app (WeChat mini program) does not
follow it: with 2800 reported it kept showing 2600, so it seems to be derived from the speed (datapoint 4). Don't
use the app as a reference for datapoint 8.

An on/off command does not use the delay start (about 2.7 s soft start). An idle MCU reports once a minute; a
change is reported 3 times, 3 s apart.

### Errors

Datapoint 6 is the number shown on the LCD as `Pxx` (official list in the Aqua Excel app FAQ):

| Value | LCD | Meaning |
| --- | --- | --- |
| 0 | - | no error |
| 1 | P01 | no water protection (dry run: high rpm at no load, retries soft start after ~6 s) |
| 2 | P02 | pump stalled |
| 4 | P04 | motor fault (start failed, e.g. pump unplugged; latched until the next on command) |
| 8 | P08 | controller fault |
| 16 | P16 | power supply abnormal; the overflow cut-off triggers it, the MCU restarts ~10 s later |

### Speed vs power

Measured in circulation mode on one unit (values vary with the impeller and supply):

| Speed | 1 | 4 | 8 | 12 | 16 |
| --- | --- | --- | --- | --- | --- |
| W | 7-8 | 8-10 | 12 | 15 | 16-17 |
| rpm | ~2450 | ~2650 | ~2950 | ~3200 | ~3300 |

**Raise the speed carefully**: at high speeds the foam can overflow the collection cup.
