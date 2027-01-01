# fichero-protocol-re

Reverse engineering notes for the LuckPrinter / Lujiang OEM thermal printer family
(`com.lj.fichero`, `com.luckprinter.sdk_new`).

> **New here?** Start with [AGENT-PROMPT.md](AGENT-PROMPT.md) — a compact bootstrap with the
> settled facts, safety rules, and a read-this-for-that map. It saves reading the whole repo.

## Documents

| File | Contents |
|---|---|
| [PRINTER-COMMAND-DICTIONARY.md](PRINTER-COMMAND-DICTIONARY.md) | **Authoritative command subset dictionary** — transport/GATT, job choreography, every verified command with live results, probe tooling |
| [PROTOCOL-6181.md](PROTOCOL-6181.md) | Crafts&Co / Fichero A4 `FICHERO_6181` (AiYin family) — command set, geometry, flow control, hardware verification, rewind + panic paths |
| [PROTOCOL-BOOTLOADER.md](PROTOCOL-BOOTLOADER.md) | AiYin bootloader / OTA: update-mode entry, 1B 10 frames, flash commands, vendor endpoints |
| [FIRMWARE-RESEARCH.md](FIRMWARE-RESEARCH.md) | **Firmware / bootloader / chip research index** — YC3122, USB identities, ROM API + download-flag block, vendor SDKs (16xx OTA, `e` tool, 2nd-gen BLE protocol), what is settled vs open |
| [PROTOCOL-4777.md](PROTOCOL-4777.md) | Crafts&Co Mini Pocket Printer, model 4777 |
| [PROTOCOL-TRANSPORT.md](PROTOCOL-TRANSPORT.md) | BLE transport: GATT layout, write pacing, notify characteristics |
| [COMMUNITY-TIMINI-PRINT.md](COMMUNITY-TIMINI-PRINT.md) | Cross-check against TiMini-Print and other community implementations |
| [COMMUNITY-0xMH-D11S-AUDIT.md](COMMUNITY-0xMH-D11S-AUDIT.md) | Cross-audit of 0xMH/fichero-printer (Fichero D11s): claim-by-claim smali verification, differences from the 6181 |
| [COMMUNITY-CHIARA-DP-L1S-AUDIT.md](COMMUNITY-CHIARA-DP-L1S-AUDIT.md) | Cross-audit of ChiaraCannolee/thermal-pocket-printer-basic (DP-L1S, Lujiang class): 18/18 claims byte-exact, harvested new base-class commands |
| [COMMUNITY-A80-AIRPRINT-BRIDGE-AUDIT.md](COMMUNITY-A80-AIRPRINT-BRIDGE-AUDIT.md) | Cross-check of BrentIO/a80-airprint-bridge (A80 portable A4, same 10-FF family): confirms status bits/query layouts/credit BLE, mixed `F1 03`+`FE 45` pair, head 1664 dots clue, overflow-recovery hint, new probe candidates `1F 90 01 xx` + `10 FF 30 10` |
| [NEXT-AUDIT-ROUTING.md](NEXT-AUDIT-ROUTING.md) | **Tooling rule**: the next smali / firmware audit goes through the Rea package's tools (207 tools, callable in this session), not through pasted text; which Rea tool for what, and which artifacts it should open |
| [VENDOR-PSDK-AIYIN-CROSSCHECK.md](VENDOR-PSDK-AIYIN-CROSSCHECK.md) | AiYin official PSDK command index (`iprtapp.com/psdk`) vs our table: byte-exact confirmations, ~25 new commands, resolved mysteries |
| [OPEN-QUESTIONS.md](OPEN-QUESTIONS.md) | **Open questions & test plan** — what to send next, in priority order |
| [ISSUES.md](ISSUES.md) | Tracked open bugs / discrepancies (status legend: open / fixed / verified) |
| [sessions/AUDIT-D11PRO-PASTE-2026-12-29.md](sessions/AUDIT-D11PRO-PASTE-2026-12-29.md) | Audit of a pasted AiYin **D11 Pro** (12 mm / 96-dot label maker) datasheet text vs. our FICHERO_6181 corpus — what matches, what is wrong for us, what is unverified |
| [sessions/AUDIT-YC3122-FIRMWARE-LEADS-2026-12-29.md](sessions/AUDIT-YC3122-FIRMWARE-LEADS-2026-12-29.md) | Audit of a pasted "YC3122 firmware binaries" text — NIIMBOT B31/D11_H links verified (fw.niim.blue), NIIMBOT container CRC recipe reproduced, load-address and chip claims qualified |
| [sessions/DRIVER-A42-COMPARE-2026-12-29.md](sessions/DRIVER-A42-COMPARE-2026-12-29.md) | A42 (aiyin.com) vs FICHERO_6181 (fichero.eu) ShippingPrinter driver comparison — not the same files (3.3.6.x vs 3.1.4.500) but same vendor codebase, both list 6181 & A42, protocol unchanged |
| [sessions/AUDIT-BOOTLOADER-2026-12-29.md](sessions/AUDIT-BOOTLOADER-2026-12-29.md) | Line-by-line audit of `PROTOCOL-BOOTLOADER.md` against the decompiled SDK — wire bytes correct, 12 glue defects (type-4 inner length, type-6 status byte, retry guard, handshake order, startAddress provenance, flashSel, entry point, unauthenticated update) — **all 12 applied to the spec 2026-12-31** (see the Audit status table in `PROTOCOL-BOOTLOADER.md`) |
| [sessions/GATHER-FINDINGS-2026-12-29.md](sessions/GATHER-FINDINGS-2026-12-29.md) | Cross-node / cross-workspace firmware inventory (Mac + Android): what exists where, what is phone-only, what `/tmp` artifacts are gone, and the outstanding bootloader-audit fix list |
| [sessions/NIIMBOT-FW-COLLECTION-AUDIT-2027-01-01.md](sessions/NIIMBOT-FW-COLLECTION-AUDIT-2027-01-01.md) | Full audit of the NIIMBOT `fw.niim.blue` collection (57 model dirs / 761 images) against the 81-model cloud list — brand/model/chip coverage, container-vs-raw and model-id mismatches; YC3122-family = B31, D110_M, D11_H + **K2** (new); Appendix C cross-device similarity |
| [sessions/YC3122-QUAD-DIFF-2027-01-01.md](sessions/YC3122-QUAD-DIFF-2027-01-01.md) | Cross-device diff of the four downloadable YC3122 images (B31, D110_M, D11_H, K2): boot blueprint (base 0x01010000, SP 0x00070000), 19.6 % 4-way shared core = Yichip SDK (`Libraries\sdk\*.c` assert paths), per-model deltas; tool `tools/yc3122_quad_diff.py` |
| [sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md](sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md) | Audit of the help.beeprt.net attachment (BEEPRT/AIYIN PSDK 240223, iOS frameworks + Android jar): **no firmware / no printer-OTA / no `1B 10` or `FC FF`** (only Feasycom BLE-module DFU); the ESC `10 FF` command bytes extracted from `esc.framework` disassembly, byte-exact with the PSDK index, plus GATT FF00/FF01/FF02 confirmation |

## ⚠ Read this before writing a driver

**The enable/stop command pair is per device class, not per brand.** Getting it wrong is
silent — the printer accepts the bytes, feeds paper, and never inks.

| Device class | Enable | Stop |
|---|---|---|
| `LuckP_D1X_`, `DP_L1S`, `DP_D1`, DingDang | `10 FF F1 03` | `10 FF F1 45` |
| `AiYin*`, `AiYin4777`, `CRAFTS_CO_4777`, `Fichero6181` | `10 FF FE 01` | `10 FF FE 45` |

Full table and evidence: [PROTOCOL-6181.md](PROTOCOL-6181.md) § "Enable / stop print job —
PER DEVICE CLASS".

Also before sending any raster: the 6181 head is **1648 dots (216 mm)** — a wider raster
locks the printer up (~40 min self-recover). See the HARD LIMIT box in
[PRINTER-COMMAND-DICTIONARY.md](PRINTER-COMMAND-DICTIONARY.md) §2.

## Tools

- `ble-web/` — browser BLE print interface (Web Bluetooth, single file, `protocol.js`)
- `tools/verify_ble.py` — verification helper
- `probes/` — hardware probe scripts (zero-paper sweeps, credit log, ink test, rewind,
  panic/abort). See the table in `PRINTER-COMMAND-DICTIONARY.md` §13.

## Archive

- [`sessions/`](sessions/) — dated session logs + the 2026-12-29 audit (point-in-time
  artifacts; the living docs above supersede them)
