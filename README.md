# fichero-protocol-re

Reverse-engineering reference for the two Crafts&Co / Fichero thermal printers, extracted from the
official **`com.lj.fichero`** Android app (LuckPrinter SDK `com.luckprinter.sdk_new`).

## Goal

Run both printers without the official app. The protocol tables here are byte-level command specs,
extracted from the vendor's own app so a clean-room driver can be written against **seen** bytes
rather than community guesses.

## Targets

| Device | Family | Class in APK | Doc |
|---|---|---|---|
| A4 `FICHERO_6181` | AiYin | `aiyin.Fichero6181` (extends `AiYinA4Device`) | [PROTOCOL-6181.md](PROTOCOL-6181.md) |
| Mini `CRAFTS&CO\|4777` (article 4777) | normal (`LuckP_D1`) | `normal.CRAFTS_CO_4777` | [PROTOCOL-4777.md](PROTOCOL-4777.md) |

## Method

1. Pulled the installed APK (`pm path com.lj.fichero` → `base.apk` + arm64 split).
2. `jadx` decompile (dropped obfuscated classes in `classes2.dex`).
3. `apktool` decode → recovered the dropped smali.
4. Read byte commands directly from smali `array-data`.

Tools: `apk_reverse` (jadx/apktool), `unzip -l`, proot Ubuntu terminal.

## Key verified facts

- **6181**: 203/304 dpi; 1616 dots (210mm) **or** 1648 dots (216mm) per row; height 2300 dots (297mm).
  Commands: `10 FF FE 01` enable / `10 FF FE 45` stop, `10 FF 10 03 nn` paper (1 roll/2 tag/3 fanfold/4 tattoo),
  `1F 80 xx yy` paper type, `FC FF` framing, `FF 10 xx xx xx xx` overrun.
- **4777**: `CRAFTS_CO_4777 extends LuckP_D1`, 384-dot default head, dual-mode (Lujiang `PPD1` only when
  firmware model starts `D1_LJ20C_`). Shares the AiYin `10 FF FE 01/45` pair — **not** the `10 FF F1 03/45`
  pair claimed by the community `marffinn` repo.

## Status markers

Each byte in the protocol docs is marked:
- **[seen]** — read directly from vendor smali.
- **[inferred]** — from a community repo, cross-checked, not yet confirmed in the APK.
- **[unknown]** — unresolved.

Transport (GATT UUIDs + write pacing + image framing) is documented in
[PROTOCOL-TRANSPORT.md](PROTOCOL-TRANSPORT.md) — all **[seen]**:

- GATT **service `0000ff00`**, write char **`0000ff02`** (taken by WRITE property),
  notify chars **`0000ff01`** and **`0000ff03`** (both must be subscribed).
  `libPrinterNative.so` has **no BLE code** — UUIDs are in dex (`Z9/f`, `Z9/a`).
- Write pacing: **20-byte chunks, write-with-response, next chunk on previous write callback,
  zero fixed delay** (fastble `SplitWriter`, `splitWriteNum = 0x14`). The community
  "100 B / 40 ms" figure is *not* what this SDK does.
- Image framing: **`1F 10` header + rowBytes/height + 4-byte length + JZLib deflate
  (level 6, windowBits 12)**; MSB-first 1bpp raster. `1D FE` little-endian variant for
  `compressWay == 2`.

- `compressWay` for both devices is the default **0** (neither calls `setCompressWay`) →
  the `1F 10` big-endian + JZLib-deflate path is what 6181 and 4777 actually get.

No known open transport gaps remain.

## Hardware verification — DONE (2026-12-20)

The **6181** job was run end-to-end with nRF Connect 4.29.1 on the phone against the real
printer (advert name **`FICHERO_6181_BLE`**) and **printed**:

paper `10 FF 10 03 01` → wakeup `00`×12 → enable `10 FF FE 01` → image frame (one 33-byte
`1F 10` write) → feed `1B 4A 50` → stop `10 FF FE 45`.

Printer replies: **FF03 → `01 03`** (after enable), **FF01 → `AA`** (after stop — matches
`AiYinA4Device$6.isFilter()`: `data[0] == 0xAA` or `"OK"`). GATT table on the device matches
PROTOCOL-TRANSPORT.md exactly (0xFF00 / FF01 NOTIFY / FF02 WRITE / FF03 NOTIFY). A second,
unrelated Microchip/ISSC service `49535343-…` is also present on the device.

Details in [PROTOCOL-6181.md](PROTOCOL-6181.md) § *Hardware verification*.
`tools/verify_ble.py` (Bleak) is the reusable version of the same job — run it on a machine
with a real BLE adapter (not the phone's proot, which has no BLE).

## Actionable path

- **6181** → CUPS driver on arm64/amd64 Linux (e.g. `JeanneD4RK/fichero-6181-cups-docker`).
- **4777** → `marffinn/FicheroStudio-Mini-Thermal-Printer` (Windows WPF) today; spec here for a phone/ESP32 port.

External cross-check: [COMMUNITY-TIMINI-PRINT.md](COMMUNITY-TIMINI-PRINT.md) compares the smali-derived specs
against the open-source `smeinecke/TiMini-Print` implementation (6181 recognized as
`unsupported_todo_luck_aiyin_a4_fichero_6181` → predicted `d82`, no profile yet; confirms `1D 76 30` LE,
`1F 10` zlib BE, `10 FF 40` status and `AA` ack; adds unconfirmed command shapes to grep for).
