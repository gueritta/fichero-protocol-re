# Audit: eliasweingaertner/peripage-A6-bluetooth (ppa6-print.py)

Source: <https://github.com/eliasweingaertner/peripage-A6-bluetooth/blob/master/ppa6-print.py> (177 lines, python3, PyBluez RFCOMM).

A classic-Bluetooth (SPP port 1) driver for the **PeriPage A6** pocket printer. Same
luckprinter command family as the Fichero printers, but over RFCOMM instead of BLE FF00.
Every byte checked against our apktool dump of `com.lj.fichero` (17.7k smali files).

## Claim-by-claim verdict

| # | Script | Bytes | smali | Verdict |
|---|---|---|---|---|
| 1 | `getDeviceName()` | `10 FF 30 11` | **absent** — no `30 11` array anywhere in the dump; the `10 FF 30 xx` family only has `10 FF 30 27 nn` (setPrinterMode) | ❌ not in our SDK — A6-firmware-specific; new probe candidate |
| 2 | `getFWDPI()` | `10 FF 20 F1` | `printerVersionLuck` | ✅ byte-exact (name misleading: it returns the FW version string, e.g. `V3.0.0_YC`) |
| 3 | `getSerial()` | `10 FF 20 F2` | `printerSNLuck` | ✅ byte-exact |
| 4 | `reset()` | `10 FF 50 F1` + 12x`00` | `getBatteryLuck` + `printerWakeupLuck` | ✅ bytes real, function **misnamed**: this is a battery query followed by the 12-byte wakeup, not a reset |
| 5 | `reset2()` | `10 FF 10 00 02` | `setDensity(2)` | ✅ bytes real, **misnamed**: sets print density to 2 |
| 6 | `newline()` / `printString()` | `10 FF FE 01` + ASCII text | `enablePrinterLuck` | ✅ enable byte-exact; the raw-text-after-enable path is app-level (no separate command in smali) |
| 7 | `printImage()` enable | `10 FF FE 01` | AiYin/base-class enable pair | ✅ |
| 8 | `printImage()` wakeup | 12x`00` | `printerWakeupLuck` | ✅ |
| 9 | `printImage()` raster header | `1D 76 30 00` + x=0x30 LE16 (48 B/row = 384 dots) + height LE16, 1bpp MSB-first | matches our verified raw frame `1D 76 30 00 | rowBytes LE16 | height LE16` | ✅ byte-exact structure |
| 10 | chunking | 122 B / 20 ms sleep | transport-level (RFCOMM stream); our BLE path uses 20 B writes | ✅ plausible, not a protocol claim |
| 11 | `printImage()` end | `1B 4A 40` + `10 FF FE 45` | `printLineDotsLuck(64)` + `stopPrintJobLuck` | ✅ byte-exact |
| 12 | paper feed | 34 x 121 zero bytes (blank raster rows) | not in smali | ⚠️ plausible (zero rows = blank output), unverified mechanism |
| 13 | transport | RFCOMM SPP port 1 | our docs are BLE FF00 | ℹ️ same command set over classic BT — cross-transport confirmation of the job sequence |

## What this audit adds to our knowledge

1. **`10 FF 30 11` is a new candidate** — a device-name getter on PeriPage firmware,
   in the same family as `10 FF 30 27 nn` (setPrinterMode). Not present anywhere in the
   `com.lj.fichero` dump, so it is A6-firmware-specific or from a newer SDK generation.
   Added to OPEN-QUESTIONS as a probe candidate.
2. **PeriPage A6 = `DP_L2Pro_JTKerry`.** `PrinterEnum.smali` maps the name prefix
   `"PeriPage+"` to `DP_L2Pro_JTKerry` -> `DP_L2Pro` -> `BaseNormalDevice`, and
   `DP_L2Pro.is300Dpi()` returns true. Same base class as the 6181/4777 — which is why
   `FE 01`/`FE 45` and the `1D 76 30` raster work unchanged.
3. **The A6 uses the AiYin/base-class enable pair** (`10 FF FE 01`/`FE 45`), not the
   Lujiang `F1` pair. Consistent with our per-class table.
4. **Independent cross-transport corroboration** of the hardware-verified job sequence:
   enable -> 12x00 wakeup -> `1D 76 30` raw frame -> feed `1B 4A` -> stop. Same bytes
   drive a 384-dot BaseNormalDevice-class printer over classic Bluetooth SPP.
5. **Text path**: enable + raw ASCII (including `\n`) prints text directly. Worth testing
   on the 6181 (the vendor app renders text to raster instead).
6. Naming caution for future readers: the script's `reset()` and `reset2()` do **not**
   reset anything; they are `10 FF 50 F1` (battery) + wakeup, and `10 FF 10 00 02`
   (density = 2).
