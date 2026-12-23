# Crema Tara

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="Hardware/images/logo-dark.svg">
  <img src="Hardware/images/logo.svg" alt="Crema Tara, by Ondatum" width="420">
</picture>

**Tara** is an open-source espresso scale. Its name is Italian for *tare*, which is what its one button does.

It is a Bluetooth scale you can print and build yourself. It streams weight to a phone 20 times a second, and works with the Crema iOS app or anything else that speaks its [protocol](PROTOCOL.md).

![The assembled scale](Hardware/images/assembled.png)

> [!WARNING]
> **Not waterproof. It has no IP rating, and it is an untested prototype.** Keep water away from it, don't rinse it, and never leave a battery-powered one charging unattended. You build and use it at your own risk: read [Safety](#safety) first.

The electronics and firmware run on a working prototype. This enclosure (rev B.6) and the carrier board have been designed and checked in CAD, but not made yet, and the accuracy hasn't been measured.

| Folder | What |
|---|---|
| [Hardware](Hardware/README.md) | The enclosure: CAD, STEP and STL files, parts list, build guide and tests |
| [Firmware](Firmware/README.md) | nRF52840 + ADS1232 firmware, wiring diagrams and bench tests |
| [PROTOCOL.md](PROTOCOL.md) | The Bluetooth service, for writing your own app |

To build one, start with the [parts list](Hardware/BOM.md), then follow the [step-by-step build guide](Hardware/BUILD.md). No printer? [Order the parts and the board](Hardware/ORDERING.md).

## Safety

This is a do-it-yourself prototype, not a finished product. Nobody has tested it for safety, and it carries no certification of any kind.

**Water**
- **It isn't waterproof or splashproof, and has no IP rating.** The skirt and seals are meant to shed drips, but nothing has been wetted to test that.
- Don't rinse it, submerge it, wash it in a dishwasher or use it in a puddle. Only the platter comes off for washing by hand, away from the base.
- If liquid gets in, unplug it, stop using it, and let it dry fully before you open it. If it has a battery, move it somewhere it can't start a fire.

**Battery**
- The battery option is **untested**. LiPo cells can catch fire if they are wired backwards, shorted, punctured, crushed, overcharged or wet.
- Use USB power unless you know how to work with them. Use only a cell with its own protection circuit, check the polarity with a multimeter, and don't charge it unattended or near anything that burns.
- Stop using a cell that swells, smells or gets hot.

**In use**
- Hot drinks can tip. Keep the scale level and away from the edge, and check that the platter is seated.
- The load cell is rated for 2 kg. Don't tamp, lean or stand on it.
- Printed parts aren't food-safe. Use a cup.
- Its accuracy is unproven. Don't use it for medicine, for selling by weight, or for anything where a wrong reading could hurt someone.

**Building it**
- Soldering irons and heated plastic burn and give off fumes. Ventilate the room.
- The magnets are small enough to swallow, and swallowed magnets can cause serious injury. Keep them, and the scale, away from small children and pets.
- Unplug USB and disconnect the battery before you open it.

The licences provide it **as is, without warranty**. You are responsible for checking that what you build is safe and legal where you live, especially if you give it away or sell it.

## Licence

Copyright 2026 ondatum.

- **Firmware** (`Firmware/`): [GNU GPL v3.0 only](Firmware/LICENSE).
- **Everything else**, including the enclosure: [CERN-OHL-S-2.0](LICENSE).

You can build, change and sell it. If you pass on a modified version, you must share your changes under the same licence. The Crema name and app aren't covered by these licences.
