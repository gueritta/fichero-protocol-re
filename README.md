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

Remaining gaps (flagged in docs):
- GATT UUIDs (`FF02`/`FF01`/`FF03`) live in `libPrinterNative.so`, not the dex.
- Chunk pacing (100-byte / 40 ms) lives in `PrinterImageProcessor` + transport, not yet read.

## Actionable path

- **6181** → CUPS driver on arm64/amd64 Linux (e.g. `JeanneD4RK/fichero-6181-cups-docker`).
- **4777** → `marffinn/FicheroStudio-Mini-Thermal-Printer` (Windows WPF) today; spec here for a phone/ESP32 port.