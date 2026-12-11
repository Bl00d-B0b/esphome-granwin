# Granwin MCU serial protocol

Devices with a Granwin ("GWIN SDK") Wi-Fi module split the work in two: the Wi-Fi module is only a bridge to the
Granwin/Alibaba cloud, and a separate MCU drives the hardware (pump, display, keys). The two talk over a UART with
the protocol below. No public documentation exists; this was worked out from the stock module firmware
(ESP-IDF 4.4.5, GWIN SDK) and checked on the wire with an Aqua Excel EC25.

It looks like the Tuya MCU protocol but is not compatible: different header order per direction, one-byte length,
an `FE` trailer. The `tuya` component does not work on these devices.

## Support

Implemented:

- Frames and checksum, both directions; reports (`0x81`) with the two acks of the stock firmware; set (`0x80`) and
  query (`0x82`).
- Integer, boolean, enum, bit field, string and raw datapoints.
- Product id request at boot (`0x10`), network status (`0x05`), local time for the date request (`0x09`).
- Restore (`0x04`), reset (`0x08`) and factory test (`0x07`, answered "not found"): replied as the stock firmware and
  logged. Every other MCU command is logged as a warning with the raw frame.
- `mcu_watchdog` (reboot, reset or warn when the MCU stays silent; the stock firmware has none).

Not implemented: BLE remote pairing (`0x21`, `0x23`) and the MCU firmware update (`0xE0`, see
[below](#0xe0-mcu-update)). Left out on purpose: the Granwin / Alibaba cloud, BLE and SoftAP provisioning, and the
stock 5-second key press that erases Wi-Fi.

Granwin also has an AT-command variant of the same cloud link for Ai-Thinker modules
([Ai-Thinker guide](https://aithinker-combo-guide.readthedocs.io/en/latest/docs/command-set/Granwin_AT_Commands.html)).
This component covers the binary `AA 55` variant only.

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
| `0x04` | MCU -> module | Restore (Wi-Fi re-pairing). Reply `AA 55 04 00 00 03 FE` | reply |
| `0x05` | both | Network status. MCU asks (no data); module sends `state, sign, abs(rssi)` | yes |
| `0x07` | MCU -> module | Factory test: scan for SSID `GRANWIN_FACTORY_TEST`, reply found + RSSI | reply "not found" |
| `0x08` | MCU -> module | Reset (full unbind). Reply `AA 55 08 01 01 09 FE` | reply |
| `0x09` | MCU -> module | Date request; reply local time (below) | yes, needs `time_id` |
| `0x10` | both | Product id. Module asks with no data; MCU answers 2 bytes | yes |
| `0x80` | module -> MCU | Set datapoints. MCU answers `55 AA 80 00 7F FE` (accepted) or `55 AA 80 01 01 81 FE` (rejected) | yes |
| `0x81` | MCU -> module | Datapoint report. Module acks `01`, then `02` | yes |
| `0x82` | both | Module: query (`COUNT, ids...`). MCU: answer, same layout as `0x81` | yes |
| `0x21`, `0x23` | module -> MCU | BLE remote pairing | no |
| `0xE0` | module -> MCU | MCU firmware update announcement (below) | no |

### 0x05 network status

`AA 55 05 03 STATE SIGN ABS_RSSI SUM FE`, `SIGN` = 1 if the RSSI is >= 0. Sent on every state change and on
request. Stock states: 0 provisioning, 1 Wi-Fi lost, 2 Wi-Fi up, 3 not provisioned / product unknown, 4 cloud online.
The stock module forwards reports to the cloud only in state 4.

granwin sends: 1 no network, 2 network up but no API/MQTT client, 3 captive portal active, 4 API or MQTT client
connected.

The EC25 MCU ignores the state on the wire: states 0 to 4 sent by hand did not change its reports (once a minute,
same content) and it never asked for the status.

### 0x04 restore and 0x08 reset

Both come from the MCU. In the stock module firmware `0x04` is Wi-Fi re-pairing: it erases the Wi-Fi settings and
restarts into setup mode. `0x08` is a full unbind: the same, plus the cloud registration, device keys, BLE name and
product id. The stock module's own key (GPIO3, 5 s long press) does the same as `0x04`.

What makes the MCU send them (a key or key combination on the controller) is not known. granwin replies as the
stock firmware and logs the raw frame; nothing else (no reboot, nothing erased).

### 0x07 factory test

The MCU asks every 0.5 s until it gets an answer. The EC25 enters this test when Power is held while the controller
powers up. The stock module scans for the SSID `GRANWIN_FACTORY_TEST` and answers
`AA 55 07 03 FOUND SIGN ABS_RSSI SUM FE`: `01`, `SIGN` = 1 if the RSSI is >= 0, `|RSSI|` when found, three zeros when
not. granwin does not scan and always answers "not found": `AA 55 07 03 00 00 00 09 FE`, logged as
`MCU factory test, answered not found`.

The EC25 shows the answer on its LCD and keeps asking. Its keys do nothing and the pump stays off; only a power cycle
ends the test.

| Answer | EC25 LCD |
| --- | --- |
| none | `261` |
| not found | `00` |

### 0x09 date

`AA 55 09 08 YEAR_HI YEAR_LO MONTH DAY WEEKDAY HOUR MINUTE SECOND SUM FE`, weekday 0 = Sunday. The stock module
sends China time (CST-8); granwin sends the local time of the configured `time` component.

### 0x10 product id

From boot the stock module sends `AA 55 10 00 0F FE` every ~200 ms until the MCU answers with its 2-byte product id
(`55 AA 10 02 ID_HI ID_LO SUM FE`), then stops. The cloud product is chosen from this id. granwin does the same, for
up to one minute, and prints the id in the config log. The EC25 answers `55 AA 10 02 08 10 29 FE`, product id
`0x0810`.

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

### Integer types

| TYPE | Label |
| --- | --- |
| `0x01` | bool |
| `0x00`..`0x18` | integer |
| `0x21`..`0x28` | integer (second range, no known difference) |
| `0x41`..`0x48` | bit field |
| `0x51` | enum |

For the stock module and the cloud these are labels only. The module runs the same code for all of them, and the
cloud and the app ignore TYPE: a live test reporting the EC25's power with types 18, 34 and 99 (none) showed the
value exactly as sent each time, with no check against the product model, no scaling and no sign handling.

The MCU does check it. The EC25 MCU accepts a set (`0x80`) only with the type it reports for that datapoint:

| Set speed (datapoint 4) to its current value 8 | MCU answer |
| --- | --- |
| `0x12`, 2 bytes (as reported) | `55 AA 80 00 7F FE`, then a `0x81` report |
| `0x22`, 2 bytes | `55 AA 80 01 01 81 FE`, no report |
| `0x11`, 1 byte | `55 AA 80 01 01 81 FE`, no report |

So a set must use exactly the reported type; granwin does this and refuses to set a datapoint before its first
report.

The only real rules:

- The low nibble is the value size, 1 to 4 bytes (5 to 8 break in the stock module: its shift wraps at 32 bits;
  granwin rejects them). The value is big-endian.
- The stock module reads it as an unsigned 32-bit number and sends it to the cloud as
  `{"type": TYPE, "value": %d}`, so only a 4-byte value can show as negative there. Towards the MCU the cloud's
  number is written big-endian in the same size (a negative one as two's complement).
- What a value means, sign included, is up to the MCU firmware. The type byte carries no sign, so granwin reads
  unsigned like the stock module; for an MCU with signed values the `sensor` and `number` platforms take
  `signed: true`, which sign-extends from the size.

### String and raw types

| TYPE | Value |
| --- | --- |
| `0xBF` | string: `LEN_HI LEN_LO` + bytes |
| `0xAF` | raw bytes: `LEN_HI LEN_LO` + bytes |

Towards the MCU the stock module writes both length bytes; from the MCU it reads only `LEN_LO`, so a value holds at
most 255 bytes. Raw values go to and from the cloud as a hex string (length = hex length / 2). granwin reads the
length the same way.

The `0x82` query is `COUNT` followed by the ids; the MCU answers only for ids it was asked about.

## 0xE0 MCU update

```
AA 55 E0 LEN 01 VLEN VERSION SLEN SIZE SUM FE
```

`VERSION` is ASCII (`VLEN` bytes), `SIZE` the image size big-endian in `SLEN` (1 to 4) bytes. The stock module sends
this once after it has downloaded an MCU image from the cloud into its `storage` flash partition. It has no command
that transfers the image and nothing reads it back, so MCU updates were never finished on the module side.

The frame and checksum design is close to the Tuya MCU protocol (header, sum checksum, product id poll at boot,
update start `0x0A` with the size, then `0x0B` blocks), so an MCU that supports `0xE0` probably expects a similar
block exchange. That is an inference, not confirmed. granwin does not send `0xE0`: an MCU bootloader might erase its
application on it.

## MCU watchdog

The stock module has no watchdog on the MCU link: if the MCU goes silent, nothing happens. The `mcu_watchdog`
option of granwin is new behaviour.
