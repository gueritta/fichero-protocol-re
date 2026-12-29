# Session findings — official driver mining (2026-12-29, offline, zero hardware)

Goal: before re-probing the "presumed commands to avoid" (tier 6 + the over-width family) on
hardware, check whether the vendor's own installed drivers contain the protocol knowledge
statically. All work on the Mac, no printer contact.

## 1. What the drivers are

| Component | Location | Verdict |
|---|---|---|
| Mac filter | `/Library/Printers/ShippingPrinter/Filter/rastertolabel` (1.6 MB Mach-O fat) | C++ rasterizer with RTTI: `CPrinterPaperang`, `CPrinterCPCL`, `CPrinterTSPL`, `CPrinterESCPOS`, `CPrinterPeriPage`, `CBaseRender`. The `FICHERO 6181.ppd` sets `*Personality: "peripage"` → uses `CPrinterPeriPage`. |
| Mac PPD | `/Library/Printers/ShippingPrinter/PPDs/FICHERO 6181.ppd` | `*Resolution 203dpi` (HWResolution[203 203]), default `w578h824` A4 → **1630 dots** (578 pt × 203/72) — safely under the 1648 hard limit. The earlier "A4 → 1678 dots" note over-approximated; the real driver default is 1630. |
| Windows driver | `~/Downloads/Shipping_Printer_Driver_new-1.zip` → `Shipping_Printer_Driver_3.1.4.500_new (1).exe` (7z-extractable) | Renderer/UI DLLs (`ShippingPrinterUniNew.dll`, `ShippingPrinterUiNew.dll`, `ShippingPrinterLM.dll`) + per-model `.dat` JSON profiles (color/gamma configs, no command templates). |

**Byte-scan result:** none of the Mac filter or Windows DLLs contains any `10 FF` PSDK command
as a literal. All `10 ff 15` hits in the DLLs are x86 `ff 15` CALL opcodes (false positives);
`fc ff` hits are instruction bytes. The drivers are raster converters, **not** protocol
sources: they cannot decode `setTime` / `FC FF` semantics for us.

## 2. Offline capture of the official print stream (the valuable part)

The Mac filter is a local executable: feed it a CUPS raster, capture stdout. Pipeline used:

1. `tools/mkpdf.py` → minimal 1-page PDF (204×841 pt, black stripe at top).
2. `PPD=…/FICHERO 6181.ppd /usr/libexec/cups/filter/cgpdftoraster 1 u t 1 '' /tmp/test.pdf > /tmp/valid.raster`
   (Apple's PDF→CUPS raster converter, 575×2371 dots @203 dpi, 8-bit gray).
3. `PPD=… rastertolabel 1 u t 1 '' /tmp/valid.raster > /tmp/out.bin` — exit 0, `PAGE: 1 1`.

**The vendor's own byte stream for the 6181** (170 746 B total):

```
10 FF FE 01            enable        (AiYin FE pair — confirms per-class table)
10 FF 10 03 01         paper type 1  (label)
1B 40                  ESC/POS init
00                     (spacer)
10 FF 10 00 02         density 2
1B 61 01               align center  (ELocation 01)
1D 76 30 00 48 00 43 09   GS v 0, mode 0, wLE=0x0048=72 B/row (576 dots), hLE=0x0943=2371
[raster: 72 B × 2371 rows, 1-bit MSB-first]
10 FF FE 45            stop
```

**Absent from the stream:** width-set `10 FF 15` (0 hits), mode `10 FF 30 27` (0),
feed `1B 4A` (0), cut `1D 56` (0), any `FC FF` (0 real), `10 FF 14` setTime (0).

### What this settles (statically, no paper burned)

1. **Session envelope confirmed**: `FE01` → job → `FE45` is exactly what the vendor sends for
   the 6181 — independent confirmation of the AiYin-class pair.
2. **GS v 0 `1D 76 30 00 wLE hLE` raw 1-bit raster is the vendor's own framing** for this unit
   (not `1F 10` zlib) — our BLE framing matches the official path byte-for-byte.
3. **`1B 40` init at job start and `1B 61 01` align** are part of the official sequence
   (tier 5.3 "does init reset the job?" is now answered for the driver path: it is sent at
   start, not end).
4. **Width is purely page-derived** — the driver emits whatever the CUPS page width rasterizes
   to (575 dots here); it never calls width-set. The 1648-dot limit is a *hardware* limit,
   not something the driver knows about → a custom page >1648 dots would brick it over USB
   exactly like over BLE.
5. **No feed after the raster** — the official path stops right after the last row
   (consistent with "bare feed does nothing"; the printer auto-advances the job).

## 3. Option → wire mapping (decoded by diffing filter runs)

Run `rastertolabel` with different PPD option strings and diff the emitted streams. Every
decode below is byte-exact from the vendor's own filter (zero hardware):

| PPD option | Value | Emitted bytes | Meaning |
|---|---|---|---|
| `zeMediaTracking` | Rolled (default) | `10 FF 10 03 01` | paper type 1 |
| `zeMediaTracking` | Perforated | `10 FF 10 03 03` | paper type 3 |
| `Darkness` | N (0–5) | `10 FF 10 00 N` | density = N, direct |
| `MediaAlign` | Left / Center / Right | `1B 61 00` / `01` / `02` | ELocation |
| `FeedOffset` | N mm | `1B 4A <N*8>` inserted **before stop** | feed N mm at 8 dots/mm, inside the envelope |
| `ImageOffsetX/Y` | any | nothing | renderer-side shift only |

End-of-job tokens (right before `10 FF FE 45`):
- Rolled paper: **`10 50`** — a 2-byte command **not in any of our dictionaries** (not in the
  SDK smali inventory, not in the D11s/TiMini docs). New probe candidate for the next
  hardware session.
- Perforated paper: `1D 0C` (position-to-next-label) replaces `10 50`.

## 4. Width: the driver derives it purely from page size, no 1648 guard

- Default A4 (`w578h824`) → 1630 dots → padded to **1632** (204 B/row). The "A4 → 1678"
  figure in the scale-fix docs was a mm-based computation; the driver's actual A4 emission is
  1632.
- Custom 210×297 mm page (`PageSize=Custom.595x842`) → **1680 dots (210 B/row), emitted
  without any clamp**. The official driver would brick the printer over USB exactly like our
  BLE path did. Hardware limit 1648 is enforced nowhere in the driver stack.

## 5. PPD inventory (79 installed)

`/Library/Printers/ShippingPrinter/PPDs/`: 79 model PPDs. Personality distribution:
51 `tspl`, 20 `peripage`, 5 `escpos`, 3 `cpcl`. `A40a.ppd` ≡ `FICHERO 6181.ppd` (byte-identical
except ModelName/NickName/PCFileName). A4 family (peripage): A40/A40a/A40e/A40s/A40 Pro/A41/
A42/A4L/A4L Pro/D820/T80/B22/PD-A4/PD-A4Pro/DPP-Ai01W. The Windows installer ships matching
`.dat` JSON profiles per model (color/gamma configs only, no commands) + renderer DLLs
(`ShippingPrinterUniNew.dll` etc. — no `10 FF` literals, x86 `ff 15` false positives).

## 6. Implication for the hardware run

- Tier-2 paper-type sweep now has static anchors: `nn=1` = rolled, `nn=3` = perforated —
  the remaining `10 FF 10 03 nn` values (0, 2, 4–15, FF) keep their probe, the anchors are known.
- Tier-3 align mapping confirmed (`1B 61` 00/01/02 = L/C/R); feed confirmed as `1B 4A <dots>`
  at 8 dots/mm inside the envelope at job end (matches our rewind's inverse `1B 4B`).
- **New probe item**: `10 50` (2-byte, end-of-job for rolled stock) — send inside the
  enable→…→stop envelope and record reply/health.
- Drivers cannot decode `setTime` / `FC FF` (no literals anywhere) — those stay hardware
  questions.
