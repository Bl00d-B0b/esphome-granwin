# Granwin MCU serial protocol

Devices with a Granwin ("GWIN SDK") Wi-Fi module split the work in two: the Wi-Fi module is only a bridge to the
Granwin/Alibaba cloud, and a separate MCU drives the hardware (pump, display, keys). The two talk over a UART with
the protocol below. No public documentation exists; this was worked out from the stock module firmware
(ESP-IDF 4.4.5, GWIN SDK) and checked on the wire with an Aqua Excel EC25.

It looks like the Tuya MCU protocol but is not compatible: different header order per direction, one-byte length,
an `FE` trailer. The `tuya` component does not work on these devices.

## Link

- 9600 baud, 8N1, no flow control.
- On the ESP32-C3 module of the EC25: UART1, module TX = GPIO4, module RX = GPIO5.

## Frame

```
HDR0 HDR1 CMD LEN DATA[LEN] SUM FE
```

| Field | Value |
| --- | --- |
| Header | `AA 55` from module to MCU, `55 AA` from MCU to module |
| `CMD` | command, see below |
| `LEN` | number of data bytes (1 byte) |
| `SUM` | 8-bit sum of all bytes before it, header included |
| Trailer | `FE` |

Example, set datapoint 4 (speed) to 8: `AA 55 80 05 01 04 12 00 08 A3 FE`.

## Commands

| CMD | Direction | Meaning | granwin |
| --- | --- | --- | --- |
| `0x04` | MCU -> module | Restart the module. Reply `AA 55 04 00 00 03 FE` | reply, then reboot |
| `0x05` | both | Network status. MCU asks (no data); module sends `state, sign, abs(rssi)` | yes |
| `0x07` | MCU -> module | Factory test: scan for SSID `GRANWIN_FACTORY_TEST`, reply found + RSSI | no |
| `0x08` | MCU -> module | Forget network settings. Reply `AA 55 08 01 01 09 FE` | reply + `on_reset` |
| `0x09` | MCU -> module | Date request; reply local time (below) | yes, needs `time_id` |
| `0x10` | both | Product id. Module asks with no data; MCU answers 2 bytes | yes |
| `0x80` | module -> MCU | Set datapoints. MCU acks `55 AA 80 00 7F FE` | yes |
| `0x81` | MCU -> module | Datapoint report. Module acks `01`, then `02` | yes |
| `0x82` | both | Module: query (`COUNT, ids...`). MCU: answer, same layout as `0x81` | yes |
| `0x21`, `0x23` | module -> MCU | BLE remote pairing | no |
| `0xE0` | module -> MCU | MCU firmware update announcement | no |

### 0x05 network status

`AA 55 05 03 STATE SIGN ABS_RSSI SUM FE`, `SIGN` = 1 if the RSSI is >= 0. Sent on every state change and on
request. Stock states: 0 provisioning, 1 Wi-Fi lost, 2 Wi-Fi up, 3 not provisioned / product unknown, 4 cloud online.
The stock module forwards reports to the cloud only in state 4.

granwin sends: 1 no network, 2 network up but no API/MQTT client, 3 captive portal active, 4 API or MQTT client
connected.

### 0x09 date

`AA 55 09 08 YEAR_HI YEAR_LO MONTH DAY WEEKDAY HOUR MINUTE SECOND SUM FE`, weekday 0 = Sunday. The stock module
sends China time (CST-8); granwin sends the local time of the configured `time` component.

### 0x10 product id

From boot the stock module sends `AA 55 10 00 0F FE` every ~200 ms until the MCU answers with its 2-byte product id
(`55 AA 10 02 ID_HI ID_LO SUM FE`), then stops. The cloud product is chosen from this id. granwin does the same, for
up to one minute, and prints the id in the config log. The EC25 answers `0x0810`.

### 0x81 report and ack

The MCU sends all its datapoints in one `0x81` frame. The stock module acks every report with
`AA 55 81 01 01 82 FE` and then `AA 55 81 01 02 83 FE` (`02` = delivered, `03` = cloud not online).

Without acks an idle MCU sends each report 3 times, ~3 s apart. With acks, idle reports come once a minute, but a
report after a change is still sent 3 times ~3 s apart: that repetition is by design (spacing the two acks by 20 ms
changes nothing).

## Datapoints

`0x80`, `0x81` and the `0x82` answer carry `COUNT`, then `COUNT` records:

```
ID TYPE VALUE
```

| TYPE | Value |
| --- | --- |
| `0x01`..`0x18` | boolean (`0x01`) or unsigned integer; low nibble = size in bytes (1-4), big-endian |
| `0x21`..`0x28` | unsigned integer |
| `0x41`..`0x48` | bit field (faults) |
| `0x51` | enum (1 byte) |
| `0xBF` | string: `LEN_HI LEN_LO` + bytes |
| `0xAF` | raw bytes: `LEN_HI LEN_LO` + bytes |

The stock module passes TYPE through to the cloud unchanged. The `0x82` query is `COUNT` followed by the ids; the
MCU answers only for ids it was asked about.

## MCU watchdog

The stock module has no watchdog on the MCU link: if the MCU goes silent, nothing happens. The `mcu_watchdog`
option of granwin is new behaviour.
