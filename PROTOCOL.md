# Scale protocol (BLE GATT): v0 draft
The scale is a peripheral that advertises this primary service:

| | UUID | Props | Payload |
|---|---|---|---|
| Service | `C0FFEE00-0000-4000-8000-00000000C0DE` | | |
| Weight | `C0FFEE01-0000-4000-8000-00000000C0DE` | Notify | `int32` LE weight in **centigrams** (0.01 g), then optional `uint8` flags (bit 0 = stable; bits 1-2 = the output mode the value is in) |
| Control | `C0FFEE02-0000-4000-8000-00000000C0DE` | Write / WriteNoResp | Command byte, then its argument: `0x01` = tare; `0x04 <mode>` = output mode (0 live, 1 average of the last 10 readings, 2 continuous mean since the last tare or mode change); `0x05 <uint32 LE centigrams>` = calibrate with that reference weight (1 g to 5 kg) on the tared scale. All need a paired, encrypted link |
| Info | `C0FFEE03-0000-4000-8000-00000000C0DE` | Read / Notify | Firmware 0.4+. 11 bytes (10 before 0.5): format (`1`), firmware major, minor, patch, `float32` LE calibration factor (counts per gram), calibration state (0 idle, 1 running, 2 done, 3 failed), battery % (`0xFF` = not measured), power flags (bit 0 = on USB power). Notifies when a calibration finishes, the battery moves by 2 % or USB power comes or goes |

- Notify at **≥10 Hz** while weight changes. Crema records every notification into the shot's curve.
- Example: 36.42 g stable → `3A 0E 00 00 01`.
- Reserved for later: `0x02` start timer, `0x03` stop timer, battery level (standard Battery Service `0x180F`), and a flow-rate characteristic.
