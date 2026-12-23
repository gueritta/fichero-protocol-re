# fichero-protocol-re

Reverse engineering notes for the LuckPrinter / Lujiang OEM thermal printer family
(`com.lj.fichero`, `com.luckprinter.sdk_new`).

## Documents

| File | Contents |
|---|---|
| [PROTOCOL-6181.md](PROTOCOL-6181.md) | Crafts&Co / Fichero A4 `FICHERO_6181` (AiYin family) — command set, geometry, flow control, hardware verification |
| [PROTOCOL-BOOTLOADER.md](PROTOCOL-BOOTLOADER.md) | AiYin bootloader / OTA: update-mode entry, 1B 10 frames, flash commands, vendor endpoints |
| [PROTOCOL-4777.md](PROTOCOL-4777.md) | Crafts&Co Mini Pocket Printer, model 4777 |
| [PROTOCOL-TRANSPORT.md](PROTOCOL-TRANSPORT.md) | BLE transport: GATT layout, write pacing, notify characteristics |
| [COMMUNITY-TIMINI-PRINT.md](COMMUNITY-TIMINI-PRINT.md) | Cross-check against TiMini-Print and other community implementations |
| [COMMUNITY-0xMH-D11S-AUDIT.md](COMMUNITY-0xMH-D11S-AUDIT.md) | Cross-audit of 0xMH/fichero-printer (Fichero D11s): claim-by-claim smali verification, differences from the 6181 |
| [COMMUNITY-CHIARA-DP-L1S-AUDIT.md](COMMUNITY-CHIARA-DP-L1S-AUDIT.md) | Cross-audit of ChiaraCannolee/thermal-pocket-printer-basic (DP-L1S, Lujiang class): 18/18 claims byte-exact, harvested new base-class commands |
| [COMMUNITY-PERIPAGE-A6-AUDIT.md](COMMUNITY-PERIPAGE-A6-AUDIT.md) | Cross-audit of eliasweingaertner/peripage-A6-bluetooth (PeriPage A6 = DP_L2Pro_JTKerry, RFCOMM): raster/enable/feed byte-exact, new 10 FF 30 11 candidate |
| [OPEN-QUESTIONS.md](OPEN-QUESTIONS.md) | **Open questions & test plan** — what to send next, in priority order |
| [SESSION-2026-12-22.md](SESSION-2026-12-22.md) | Session log: hardware verifications, cross-checks, `ble-web/` first device test |

## ⚠ Read this before writing a driver

**The enable/stop command pair is per device class, not per brand.** Getting it wrong is
silent — the printer accepts the bytes, feeds paper, and never inks.

| Device class | Enable | Stop |
|---|---|---|
| `LuckP_D1X_`, `DP_L1S`, `DP_D1`, DingDang | `10 FF F1 03` | `10 FF F1 45` |
| `AiYin*`, `AiYin4777`, `CRAFTS_CO_4777`, `Fichero6181` | `10 FF FE 01` | `10 FF FE 45` |

Full table and evidence: [PROTOCOL-6181.md](PROTOCOL-6181.md) § "Enable / stop print job —
PER DEVICE CLASS".

## Tools

- `ble-web/` — browser BLE print interface (Web Bluetooth, single file, `protocol.js`)
- `tools/verify_ble.py` — verification helper
