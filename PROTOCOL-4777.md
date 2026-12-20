# PROTOCOL — Crafts&Co Mini Pocket Printer `CRAFTS&CO|4777` (article 4777)

> Source of truth: **vendor `com.lj.fichero` APK, decompiled from `classes2.dex`** (smali recovered
> via apktool). Marked **[seen]** (vendor smali) / **[inferred]** (community repo).

## Device identity & hierarchy (seen)

- Device class: `com.luckprinter.sdk_new.device.normal.CRAFTS_CO_4777`
  **extends** `LuckP_D1` **extends** `normal.base.BaseNormalDevice` **extends** `BaseDevice`.
- **Runtime dual-mode** (this is the key nuance):
  - It reads the firmware model string via `printerModelLuck()`. If it starts with **`D1_LJ20C_`**
    it sets `isLujiangD1Model = true` and **delegates to a `PPD1`** (which extends
    `BaseLujiangNormalDevice`) — the Lujiang D1 path.
  - Otherwise (`isLujiangD1Model = false`) it falls back to the **default `BaseNormalDevice`** path.
- This is **not** an A4 device and **not** the same class as the other 4777-named class in the SDK —
  there is a *separate* `AiYin4777` (extends `AiYinNormalDevice`) which is a different, AiYin-family
  mini with a coincidental "4777" model number. The Crafts&Co 4777 is `CRAFTS_CO_4777`.

## Print geometry (seen)

| Field | Value | Source |
|---|---|---|
| Print width | **384** dots (48 bytes/row) @ 200 dpi; 576 @ 300 dpi | `BaseDevice.getPrintWidth()` → `0x180` |
| dpi multiplier | 8 (200) / 12 (300) dots/mm | `BaseDevice.getDpiMultiplier()` |
| End-line feed | **80 dots** (`0x50`) | `endLineDot` set when width == 0x180 |
| Density | min 0 / max 2 (base default) | `BaseNormalDevice.<init>` |

> Confirms the `marffinn`-derived 384-dot / 48-byte figure. The 203 dpi / 384-dot head is **seen**.

## Byte commands (seen)

`B3.c` dispatcher: `.e(cb, bytes)` write-without-response, `.d(...)` write-with-response,
`.r(cmd, payload, cb)` for Lujiang-specific commands.

- **Enable / stop (shared, AiYin pair)** — used by *both* the default and Lujiang paths:
  - `enablePrinterLuck()` → `10 FF FE 01`
  - `stopPrintJobLuck()` → `10 FF FE 45`
- **Paper type** (`BaseNormalDevice.setPaperType`, 1-byte `1F` command):
  - `doSetPaperType(p1, p2)` → `1F 80 p1 p2`
  - Tag paper type `0x20`, circle-tag `0x21`, tattoo `0x40`, black-tag `0x50`.
- **Transport frame** (`BaseDevice.sendDataNew`):
  - header `FC FF`, u16 BE length, cmd + data, XOR end byte.

> **Correction to `marffinn`:** the community repo attributed the 4777 a *Lujiang* start/stop pair
> (`10 FF F1 03` / `10 FF F1 45`). In the vendor code the start/stop pair is the **AiYin**
> `10 FF FE 01` / `10 FF FE 45` even on the Lujiang `PPD1` path (`BaseLujiangNormalDevice` reuses
> `BaseNormalDevice.enablePrinterLuck`/`stopPrintJobLuck`). The `10 FF F1 03/45` bytes are
> **[inferred / not confirmed]** in this APK — treat with caution.

## Print sequence (seen, `BaseLujiangNormalDevice` / `BaseNormalDevice`)

1. `enablePrinterLuck()` → `10 FF FE 01`
2. `printerWakeupLuck()`
3. `setPaperType(1, n)` → `1F 80 01 n` (n from paper kind)
4. `sendBitmap(bitmap)` → raster + compress + `1F 10` zlib frame (`PrinterImageProcessor`)
5. `printerPositionLuck()` (tag kinds) or `printLineDotsLuck(getEndLineDot())` (roll/tattoo)
6. `stopPrintJobLuck(cb)` → `10 FF FE 45`

## Flow control (seen)

- `BaseNormalDevice.isDiscardingDataReport([B)` detects the buffer-overrun report:
  6 bytes `FF 10 xx xx xx xx` (first `0xFF`, second `0x10`) — matches the `marffinn`
  `FF 10 xx xx xx xx` overrun packet.
- `DISCARDING_MAX_MS = 0xEA60` (60 s).

## GATT profile (inferred)

- Community (`marffinn`) reports: service `0000FF00-0000-1000-8000-00805F9B34FB`,
  write `FF02` (WriteWithoutResponse), notify `FF01` + `FF03`, vendor service
  `E7810A71-73AE-499D-8C15-FAA9AEF0C3F2`, device name `CRAFTS&CO|4777_BLE`.
- **[not re-verified here]** — the GATT UUIDs live in the transport (`B3.c`) native layer
  (`libPrinterNative.so`), not the product dex. Marked inferred pending an ELF strings pass.

## Status vs inference

- `CRAFTS_CO_4777 extends LuckP_D1` (not Lujiang-direct), 384-dot default head, dual-mode via
  `D1_LJ20C_` firmware prefix, end-line 80 dots, AiYin `10 FF FE 01/45` pair, `1F 80 xx yy`
  paper cmd, `FC FF` framing, `FF 10` overrun report: **seen**.
- `10 FF F1 03/45` Lujiang pair, 100-byte chunk / 40 ms pacing, and GATT UUIDs:
  **inferred / unverified** (chunk pacing lives in `PrinterImageProcessor` + transport; not yet read).

## Actionable path (unchanged)

- Today: `marffinn/FicheroStudio-Mini-Thermal-Printer` (Windows WPF) works with the 4777.
- Phone/ESP32 port remains real work; the verified command set above is the replacement spec for it.
- The 4777 is **not** a CUPS device (roll mini printer), and does **not** use the D11s/6181 CUPS stack.