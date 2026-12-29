# A42 driver vs FICHERO_6181 driver — comparison report

Date: 2026-12-29 · read-only, no installs, no hardware contact, no executable run (unpack only).

## Question

A distributor asked whether the AiYin "A4 thermal printer A42"
(https://www.aiyin.com/product/wholesale-a4-portable-thermal-printer-a42/) uses the **same
drivers we already gathered for the FICHERO_6181** (fichero.eu).

**Short answer:** *Not the same file* (different version), but **the same vendor codebase and
the same protocol family**. The A42 page serves a **newer build** of the identical universal
"ShippingPrinter" driver, and that newer build **still lists FICHERO 6181** — so it is a
superset that covers the 6181 too. The two devices are interchangeable in one driver package.

---

## 1. What the two products ship

| | FICHERO 6181 driver (ours, gathered earlier) | A42 page driver (aiyin.com, this task) |
|---|---|---|
| Source | fichero.eu /wp-content/uploads/2025/10/ | https://www.aiyin.com/vendor/download.php?file=… (links on the A42 page) |
| Version | **3.1.4.500** | **3.3.6.624** (Windows) / **3.3.6.614** (macOS) |
| Win package | `Shipping_Printer_Driver_3.1.4.500_new (1).exe` (6 701 280 B) | `Shipping_Printer_Driver_3.3.6.624.exe` (12 185 888 B) |
| Mac package | `ShippingPrinter-Printer-Driver_3.1.4.500.pkg` (5 349 929 B) | `ShippingPrinter-Printer-Driver_macos_3.3.6.614.pkg` (15 155 101 B) |
| Mac raster filter | `rastertolabel` 1 688 512 B | `rastertolabel` 2 497 296 B |
| Win renderer DLLs | `ShippingPrinterUniNew.dll`, `ShippingPrinterUiNew.dll`, `ShippingPrinterLM.dll` | `ShippingPrinterUNI.dll`, `ShippingPrinterUI.dll`, `ShippingPrinterLM.dll` |
| Win INF | `ShippingPrinterNew.inf` | `ShippingPrinter0.inf` + `ShippingPrinter1.inf` |
| Model profiles | 79 `.dat` / 79 `.ppd` | 202 `.dat` / 199 `.ppd` |
| PPD personality mix | 51 tspl / 20 peripage / 5 escpos / 3 cpcl | 130 tspl / 46 peripage / 19 escpos / 3 cpcl |

Both archives are the same "ShippingPrinter" universal driver: one `.inf` (or two) plus one
renderer DLL set plus one `.dat`/`.ppd` profile **per printer model**. The model list simply
grew from ~79 to ~200 models between 3.1.4.500 and 3.3.6.x.

---

## 2. Are the same printer models named inside? — YES, both directions

Hardware / 1284 compatible IDs (identical strings in the old `ShippingPrinterNew.inf` and the
new `ShippingPrinter0.inf`):

| Model | Windows hardware ID | macOS PPD |
|---|---|---|
| **A42** | `USBPRINT\A4201C5` | `A42.ppd` (Manufacturer "ShippingPrinter", `*Personality: peripage`, 203x203 dpi) |
| **FICHERO 6181** | `USBPRINT\FICHERO_61811977` | `FICHERO 6181.ppd` (Manufacturer "ShippingPrinter", `*Personality: peripage`, 203x203 dpi) |
| FICHERO A4Printer | `USBPRINT\FICHERO_A4Printer213C` | `FICHERO A4Printer.ppd` |

- **The 3.1.4.500 (6181) driver already lists `A42`** (and `FICHERO 6181`, `FICHERO A4Printer`).
- **The 3.3.6.624 (A42) driver also lists `FICHERO 6181` and `FICHERO A4Printer`** — so the A42
  build is newer and still covers the 6181.

A4 "peripage" family present in the new INF0 (identical to the old family, plus `A43`, `A4s`,
`A41`): `A40, A40 Pro, A40a, A40a Pro, A40e, A40s, A41, A42, A43, A4L, A4L Pro, A4s, B22, D820,
DPP-Ai01W, FICHERO 6181, FICHERO A4Printer, PD-A4, PD-A4Pro, T80`.

---

## 3. Is it the same raster filter / renderer binary? — same code, different build

- **`rastertolabel`** (Mac): old 1 688 512 B vs new 2 497 296 B — different file, different
  hash (`a99dc49d…` vs `53e61d08…`), both Mach-O fat (x86_64 + arm64). **Same C++ RTTI class
  names** in both: `CPrinterPaperang`, `CPrinterCPCL`, `CPrinterTSPL`, `CPrinterESCPOS`,
  `CPrinterPeriPage`, i.e. the same renderer codebase, recompiled/larger.
- **Windows renderer** DLLs were **renamed** between versions (`…UniNew/UiNew` → `…UNI/UI`) and
  are different binaries, but the same three-DLL architecture (renderer + UI + language module)
  and the same `ShippingPrinter` provider string.

### PPD diff (old vs new `FICHERO 6181.ppd`, sha `ed393d1b…` → `4e8b10b6…`)

`*FileVersion: "3.1.4.500"` → `"3.3.6.614"`. Same `*ModelName "FICHERO 6181"`,
`*Personality: peripage`, `HWResolution[203 203]`. Differences are feature additions, not a
protocol change:

- `*ColorDevice: False` → `True`; `*DefaultColorSpace: Gray` → `RGB`; new `*ColorModel`
  (Mono/Gray/RGB) and `*DefaultColorModel: RGB`.
- New options: `*Rotate`, `*CuttingPaper` (cutter: per-document/per-page full/half),
  `*DoubleColorPrint*` (dual-color), `*zeAfterPrinted` (TearOff/CutOff/PeelOff/PartialCut),
  `*FeedOffset` extended to 21–30 mm.
- Letter page width 598 pt → 589 pt (cosmetic geometry change); `*Resolution 203dpi` →
  `*Resolution 203x203dpi` (label-only, same 203×203 hardware resolution).
- Removed `*Darkness 5` entry; several `*OrderCropEdge*` → `*OrderDependency*` typo fixes.

---

## 4. Protocol / command emission — same family, no new command set

Byte-scan of all four renderer binaries for the known PSDK command sequences:

| literal | NEW rastertolabel | OLD rastertolabel | NEW UNI.dll | OLD UniNew.dll |
|---|---|---|---|---|
| `10 FF FE 01` / `FE 45` (AiYin enable/stop) | 0 | 0 | 0 | 0 |
| `10 FF F1 03` / `45` (Lujiang lane) | 0 | 0 | 0 | 0 |
| `1D 76 30` (GS v 0 raster) | 0 | 0 | 0 | 0 |
| `1B 40` (ESC/POS init) | 260 | 202 | 3 | 1 |
| `10 50` (end-of-job, rolled) | 32 | 40 | 11 | 4 |
| `1D 0C` (position) | 25 | 7 | 7 | 4 |

Consistent with the earlier DRIVER-MINING result: these are **raster converters**, not protocol
emitters — the `10 FF FE/F1` job envelope lives in the SDK/firmware, not in the CUPS/Windows
renderer. The two versions share the same command vocabulary (`1B 40`, `10 50`, `1D 0C`); the
newer build emits no new A42-specific `10 FF` opcodes. Same `peripage` personality → same
PeriPage/AiYin path (`10 FF FE 01/45`, 203 dpi, 1-bit raster) for both A42 and 6181.

---

## 5. Hashes / sizes (for the record)

| file | size (B) | SHA-256 |
|---|---|---|
| `Shipping_Printer_Driver_3.3.6.624.exe` | 12 185 888 | `dd1578dcfa6d2998ce6e33bec361b221e162ca2de27a8c7309066f8164fd7df2` |
| `ShippingPrinter-Printer-Driver_macos_3.3.6.614.pkg` | 15 155 101 | `572d8a6952cb3a58bb840aa7a32d3535aee81bcbdbb9a6c6558445018ee80412` |
| new `rastertolabel` | 2 497 296 | `53e61d0827911e5ff75e15a799376143e0ef46177d27abc90cb96e6ad6f7c844` |
| old `rastertolabel` (3.1.4.500) | 1 688 512 | `a99dc49d7d11da5e1d7d5ea37fb11823eab2aaebad71a32e41c1f837692fea17` |
| old `FICHERO 6181.ppd` | — | `ed393d1b8f2779f4530417f303de7ce430f188bec21d9ae751be285adca0258b` |
| new `FICHERO 6181.ppd` | — | `4e8b10b6e75314dcb87af127c5a70aad550788c846071c9ecbdf3674e04f7825` |

---

## Verdict for the distributor

No, these are **not "the same driver files we gathered earlier"** — the A42 product page serves
a **newer build** of the driver (Windows 3.3.6.624, macOS 3.3.6.614) than the 3.1.4.500 we
already have, with a different raster filter binary (larger, different hash), renamed Windows
renderer DLLs (`UniNew/UiNew` → `UNI/UI`), a split INF, and a model list that grew from ~79 to
~200 profiles. But they are **the same vendor codebase and the same protocol family**: both are
the Xiamen AiYin/iprt "ShippingPrinter" universal driver (same `ShippingPrinter` manufacturer,
same `CPrinterPeriPage` renderer, same `10 FF FE 01/45` AiYin job envelope and 203-dpi 1-bit
`peripage` raster path). Critically, the A42's newer driver **still explicitly lists
`FICHERO 6181` and `FICHERO A4Printer`** (and the old 3.1.4.500 already listed `A42`), so the
A42 and the 6181 are interchangeable in one driver family — the distributor can keep the 6181
driver for 6181 units, or move everyone to the newer 3.3.6.x build, which covers both. The only
material change in the newer PPDs is added printer features (RGB/color model, cutter
`CuttingPaper`/`zeAfterPrinted`, dual-color, rotate, wider feed offset) — none of which alter the
underlying print protocol.
