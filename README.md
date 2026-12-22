# Crema Scale

A Bluetooth espresso scale you can print and build yourself. It streams weight to a phone 20 times a second, and works with the Crema iOS app or anything else that speaks its [protocol](PROTOCOL.md).

![The assembled scale](Hardware/images/assembled.png)

> **Prototype.** The electronics and firmware run on a working prototype. This enclosure (rev B.1) has been designed and checked in CAD but not printed yet, and its accuracy hasn't been measured.

| Folder | What |
|---|---|
| [Hardware](Hardware/README.md) | The enclosure: CAD, STEP and STL files, parts list, build guide and tests |
| [Firmware](Firmware/README.md) | nRF52840 + ADS1232 firmware, wiring diagrams and bench tests |
| [PROTOCOL.md](PROTOCOL.md) | The Bluetooth service, for writing your own app |

To build one, start with the [parts list](Hardware/BOM.md), then follow the [build guide](Hardware/BUILD.md).

## Safety

The battery option hasn't been tested. LiPo cells can catch fire if they are wired backwards, damaged or charged too fast. Power the scale over USB unless you know how to work with them.

## Licence

Copyright 2026 ondatum.

- **Firmware** (`Firmware/`): [GNU GPL v3.0 only](Firmware/LICENSE).
- **Everything else**, including the enclosure: [CERN-OHL-S-2.0](LICENSE).

You can build, change and sell it. If you pass on a modified version, you must share your changes under the same licence. The Crema name and app aren't covered by these licences.
