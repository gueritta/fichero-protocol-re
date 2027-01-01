# NIIMBOT FIRMWARE COLLECTION (`fw.niim.blue`) — full brand / model / chip audit (2027-01-01)

> **Question:** does any device in the NIIMBOT fleet matter for `FICHERO_6181`?
> **Sources (read-only):** `https://fw.niim.blue/` directory tree (crawled, 98 dirs), 
> `https://print.niimbot.com/api/hardware/list` (81-model cloud list), and the 
> `MultiMote/niimbot-wiki` `main` tree (`docs/hardware/*` MCU pages + `models.md`).
> Method: directory listings + 64-byte `Range` header probes of the newest image in each dir +
> a string scan over the newest image per model (`/tmp/fwniim/bins`, 57 files, 8.1 MB, volatile).
> **Nothing executed, nothing flashed, no device touched.**

## 0. Bottom line

- **`fw.niim.blue` is NIIMBOT-only**: 56 of 57 model dirs map to 精臣 (Niimbot) models, 1 to a
  **道臻**-branded model (`B11`). **No AiYin / FICHERO / 6181 record, no `FF 10`, no `10 FF` / ESC
  protocol anywhere.** No effect on ISSUES §2 or `FIRMWARE-RESEARCH.md` §7.
- **Most interesting for our YC3122-P device: `B31`, `D110_M`, `D11_H` — and, new here, `K2`.**
  The wiki documents the first three as **YiCHiP YC3122-L**; all four carry the literal string
  `YC3122_V` in their newest firmware. `K2` has **no** wiki MCU page — the string is its only
  chip evidence (cloud code 6144, 203 dpi, 56 mm / 448 px, direct thermal).
- Everything else that names a chip is the older **YC3121** generation (raw images, 12 models with
  `YC3121_V` / `YICHIP3121 Virtual ComPort` strings) or an unrelated MCU (AT32F403A / AT32F490 /
  SF32LB52x / GD32 candidate, per wiki pages). 20 raw images and 21 of the 25 containers carry no
  chip string at all.
- Closest geometry to the 1648-dot 6181 head: **nobody**. Widest thermal printers are 104 mm
  (`B4`, `B4 Pro`, `T2S`); the only head in our pixel class is **`ET10` 200 mm / 1600 px** — an
  electronic price tag (ESL), not a printer.
- Coverage of the 81-model cloud list: 精臣 56/70, 道臻 1/9 (`B11` only), 芝柯 0/1 (`B3`),
  新北洋 0/1 (`T2S`). **24 cloud models have no firmware dir at all** (list in §3).

## 1. What `fw.niim.blue` actually contains

| root | model dirs | `.bin` files | size |
|---|---|---|---|
| `stable/` | 41 | 207 | 30.7 MB |
| `testing/` | 57 | 554 | 80.3 MB |
| `custom/` | — | — | **HTTP 401 Basic auth** |

- Every `stable/` dir also exists in `testing/`; 16 models exist **testing-only**:
  A203, A8, A8_P, B11, B18S, B2, B32R, Betty, D11S, D41, EP3M, ET10, Hi-D110, P1, S6_P, T8S.
- Layout: `<Model>_<version>.bin` + `.txt` release note + `SHA256SUMS`. The `.txt` is the
  cloud update-check answer, e.g. `B31_2.27.bin.txt`: `Version transition: 2.26 -> 2.27`,
  `Is update: False`, `Update model: 1`, `Original url:
  https://oss-print.niimbot.com/public_resources/font/<hash>.bin`, `Description: 功能优化`.
- `custom/` is closed, but `CHANGELOG` (latest entry 2026-12-30) names its builds:
  `B31_2.27_notag_fake-rfid-58x40.bin`, `M2_H_1.54_MMote.bin`, `B1 Pro_2.18_MMote.bin`,
  `B1_5.26_mode01*.bin`, `B1_6.19_Nvbtrn.bin`, `B21S_40_36_MMote.bin` — community mods.
- 761 images, ~111 MB total; no sources, no keys, no flash tool in the tree.

## 2. Container audit (first 64 bytes of the newest image per model)

- **25 of 57** newest-per-model images use the `0x18` container (wiki `firmware/index.md`:
  sig 0x18, u32 len @0x04, u32 crc32 @0x08, u16 version @0x14, u16 model id @0x16, header
  crc32 @0x18; since B1 Pro the payload is 0x8000-block DEFLATE). The other **32 are legacy
  raw** images (file offset 0, vector-table first bytes).
- `version@0x14` == filename version × 100 in every sampled container (2.27→227, 4.31→431,
  10.15→1015, 1.11→111).
- `model id@0x16` is a **platform group id, not the cloud SKU code**: 15/25 equal the cloud
  `codes[]`; these 10 do not:

  | model | cloud code(s) | fw model id |
  |---|---|---|
  | A8_P | 273 | 272 |
  | S6_P | 274 | 272 |
  | B21_Pro | 785 | 784 |
  | EP3M | 6402 | 6400 |
  | K3_W | 4865 | 4864 |
  | MP3K | 4866 | 4864 |
  | MP3K_W | 4867 | 4864 |
  | B32R | 2050 | 2049 |
  | T8S | 2053 | 2049 |
  | Z401 | 2051 | 2049 |

  So the container merges what the cloud list splits (K3/K3_W/MP3K/MP3K_W → 4864;
  B32/B32R/T8S/Z401 → 2049; B3S_P/A8_P/S6_P → 272). Keep the two id spaces apart.

## 3. Brand / model coverage (cloud 81 ←→ fw.niim.blue 57)

| brand (`interfaceName`) | cloud models | with fw dir | notes |
|---|---|---|---|
| 精臣-全系列 | 70 | 56 | missing: A1, A1 Pro, B1 SE, B3S_A, B4 Pro, D11_Pro, D61, Dxx, EP1C, EP2M_H, JCB3S, K3_ITD, K4, TP2M_H |
| 道臻 | 9 | 1 | only B11 (testing); B50, B50W, JC-M90, S1, S3, T6, T7, T8 none |
| 芝柯 | 1 | 0 | B3 |
| 新北洋 | 1 | 0 | T2S |

fw dirs without a cloud row: none. 24 cloud models have no firmware anywhere:

- `T2S` — 新北洋, code [53250], 203 dpi, 104mm / 832px, 热敏及热转印打印机
- `A1` — 精臣-全系列, code [7424], 300 dpi, —, 热转印打印机
- `A1 Pro` — 精臣-全系列, code [7424], 300 dpi, —, 热转印打印机
- `B1 SE` — 精臣-全系列, code [4098], 203 dpi, —, 热敏打印机
- `B3S_A` — 精臣-全系列, code [275], 203 dpi, 72mm / 576px, 热敏打印机
- `B4 Pro` — 精臣-全系列, code [6657], 300 dpi, —, 热敏打印机
- `D11_Pro` — 精臣-全系列, code [531], 300 dpi, —, 热敏打印机
- `D61` — 精臣-全系列, code —, 203 dpi, 12mm / 96px, 热敏打印机
- `Dxx` — 精臣-全系列, code —, 203 dpi, —, 热敏打印机
- `EP1C` — 精臣-全系列, code [5121], 300 dpi, 15mm / 178px, 线号机
- `EP2M_H` — 精臣-全系列, code [4610], 300 dpi, 48mm / 567px, 热转印打印机
- `JCB3S` — 精臣-全系列, code [256], 203 dpi, 72mm / 576px, 热敏打印机
- `K3_ITD` — 精臣-全系列, code [4868], 203 dpi, 80mm / 640px, 热敏打印机
- `K4` — 精臣-全系列, code [7168], 203 dpi, 104mm / 832px, 热敏打印机
- `TP2M_H` — 精臣-全系列, code [4609], 300 dpi, 50mm / 591px, 热转印打印机
- `B3` — 芝柯, code [52993], 203 dpi, 75mm / 600px, 热敏打印机
- `B50` — 道臻, code [51713], 203 dpi, 50mm / 400px, 热转印打印机
- `B50W` — 道臻, code [51714], 203 dpi, 48mm / 384px, 热转印打印机
- `JC-M90` — 道臻, code [51461], 203 dpi, —, 热敏打印机
- `S1` — 道臻, code [51458], 203 dpi, 48mm / 384px, 热敏打印机
- `S3` — 道臻, code [51460], 203 dpi, 48mm / 384px, 热敏打印机
- `T6` — 道臻, code [51715], 203 dpi, 48mm / 384px, 热转印打印机
- `T7` — 道臻, code [51717], 203 dpi, 48mm / 384px, 热转印打印机
- `T8` — 道臻, code [51718], 300 dpi, 48mm / 567px, 热转印打印机

## 4. Chip evidence (wiki MCU pages + firmware strings)

| chip | models | evidence |
|---|---|---|
| **YiCHiP YC3122-L** | **B31, D110_M, D11_H** | wiki MCU page + `YC3122_V` string in firmware |
| **YiCHiP YC3122 (family)** | **K2** | `YC3122_V` string only (no wiki MCU page) |
| YiCHiP YC3121-L / YC3121 / YC3121-d | B1, B16, H1, H1S, D101, D11, D11S, Betty, B18, B18S, D110, Hi-D110 | wiki pages (B1, D101, D110) + `YC3121_V` / `YICHIP3121` strings |
| Artery AT32F403ARCT7 | B21_Pro, B21-C2B | wiki page / unbrick doc |
| Artery AT32F490RCT7 | B2 Pro, B4 | wiki pages |
| SF32LB52x | B1 Pro | wiki unbrick doc (sftool -c SF32LB52) |
| GigaDevice GD32EPRTRDT6 (unsure) | M2_H | wiki page |
| unknown | M3 + ~35 more (no MCU page, no chip string) | — |

Notes: the string only exists in YC3121/YC3122 firmware; B18/B18S/D110/Hi-D110 expose only the `YICHIP... FS USB` USB descriptor.
`YC3122` firmware is ~115–150 KB, container-format (except K2 1.16 = container too), while the
YC3121 generation is raw. Nothing here identifies a YC3122-P variant like ours.

## 5. Most interesting regarding FICHERO_6181 (YC3122-P, 203 dpi, 1648 dots, 216 mm)

1. **B31 — best analogue in the fleet.** YC3122-L (same chip family), 203 dpi (same), direct
   thermal, 75 mm / 600 px head, container firmware; 3 stable (2.23, 2.26, 2.27) + 13 testing
   (1.03…2.24); `B31_2.26.bin` is already in our corpus. The only YC3122 device with a wiki
   hardware page incl. board photos (HW 5.10, base 0x01010000), and the only one with a
   community `custom/` build (`2.27_notag_fake-rfid-58x40`).
2. **D110_M** — YC3122-L, 203 dpi, 12 mm / 96 px, container; 6 stable (…4.31) + 8 testing;
   its `D110M_V4` print task is the newest protocol shape in the wiki (no PageStart, 13/45-byte
   SetPageSize, HalfCut, TubeTypeAndWidth, heartbeat). 4.x minor series.
3. **D11_H** — YC3122-L, 300 dpi, 12 mm / 144 px; 3 stable (…4.27) + 9 testing (…4.28);
   wiki notes it **refuses firmware downgrades** — a sibling anti-rollback data point.
4. **K2 — newly identified YC3122 member** (not in the wiki MCU pages; `YC3122_V` string in
   both 1.16 images, stable + testing). 203 dpi, 56 mm / 448 px, 60×300 mm, code 6144.
   Worth a look as a 4th YC3122 sample if the three above ever disagree.
5. Outliers, not chip-relevant: **ET10** (200 mm / 1600 px, 203 dpi, electronic price tag,
   testing 1.07–1.11, model id 5376 — the only head in our pixel class); **B4 / B4 Pro /
   T2S** (widest thermal, 104 mm / 832 px and 104 mm / 1229 px; B4 is AT32F490); **B4 Pro,
   K4, EP2M_H, K3_ITD, TP2M_H** have no firmware dir at all.
6. **Name collision, again:** the cloud list has a Niimbot `D11_Pro` (code 531, 300 dpi,
   12 mm / 142 px) with **no firmware** — unrelated to the AiYin D11 Pro we audited.

Not interesting for us: the whole YC3121 generation (B1/B18/D11/D101/D110/H1/H1S/...), and
the AT32/SF32/GD32 models (B21_Pro, B21-C2B, B2 Pro, B4, B1 Pro, M2_H …) — different MCU
vendor means a different boot ROM, flash layout and OTA path.

## 6. What this does **not** change

- `ISSUES.md` §2 (`FF 10 a b c d` payload) stays **open**; nothing in this fleet mentions it.
- 6181 / AiYin / A40 firmware is **not** in the collection; `FIRMWARE-RESEARCH.md` §7 verdict
  (not obtainable) is unchanged.
- The NIIMBOT images remain **study-only** (different vendor; never flash anything from
  `fw.niim.blue` on a 6181).

## Appendix A — all 57 `fw.niim.blue` model dirs (newest file per branch)

| model | cloud code | brand | dpi | head px | head mm | type | stable newest | testing newest | chip string |
|---|---|---|---|---|---|---|---|---|---|
| A20 | 2817 | 精臣-全系列 | 203 | 400 | 50 | 热敏 | A20_8.10.bin | A20_9.07.bin | — |
| A203 | 2818 | 精臣-全系列 | 203 | 400 | 50 | 热敏 | — | A203_9.05.bin | — |
| A63 | 2054 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | A63_7.07.bin | A63_8.02.bin | — |
| A8 | 256 | 精臣-全系列 | 203 | 576 | 72 | 热敏 | — | A8_37.14.bin | — |
| A8_P | 273 | 精臣-全系列 | 203 | 576 | 72 | 热敏 | — | A8_P_3.10.bin | — |
| B1 | 4096 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B1_6.28.bin | B1_6.19.bin | YC3121 |
| B1 Pro | 4097 | 精臣-全系列 | 300 | 576 | 48 | 热敏 | B1 Pro_2.18.bin | B1 Pro_2.04.bin | — |
| B11 | 51457 | 道臻 | 203 | 384 | 48 | 热敏 | — | B11_3.0.3.bin | — |
| B16 | 1792 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | B16_5.13.bin | B16_7.05.bin | YC3121 |
| B18 | 3584 | 精臣-全系列 | 203 | 96 | 12 | 热转印 | B18_3.54.bin | B18_4.02.bin | YICHIP |
| B18S | 3585 | 精臣-全系列 | 203 | 96 | 12 | 热转印 | — | B18S_3.14.bin | YICHIP |
| B2 | 6913 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | — | B2_3.12.bin | — |
| B2 Pro | 6912 | 精臣-全系列 | 300 | 576 | 48 | 热敏 | B2 Pro_2.97.bin | B2 Pro_3.11.bin | — |
| B203 | 2816 | 精臣-全系列 | 203 | 400 | 50 | 热敏 | B203_8.10.bin | B203_9.09.bin | — |
| B21 | 768 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B21_1.31.bin | B21_12.03.bin | — |
| B21-C2B | 771,775 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B21-C2B_40.39.bin | B21-C2B_39.06.bin | — |
| B21-L2B | 769 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B21-L2B_3.03.bin | B21-L2B_11.05.bin | — |
| B21S | 777 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B21S_40_36.bin | B21S_31.05.bin | — |
| B21S-C2B | 776 | 精臣-全系列 | 203 | 384 | 48 | 热敏 | B21S-C2B_40.39.bin | B21S-C2B_40.21.bin | — |
| B21_Pro | 785 | 精臣-全系列 | 300 | 576 | 50 | 热敏 | B21_Pro_3.13.bin | B21_Pro_3.11.bin | — |
| B31 | 5632 | 精臣-全系列 | 203 | 600 | 75 | 热敏 | B31_2.27.bin | B31_2.24.bin | YC3122 |
| B32 | 2049 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | B32_7.07.bin | B32_10.15.bin | — |
| B32R | 2050 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | — | B32R_10.07.bin | — |
| B3S | 256,260,262 | 精臣-全系列 | 203 | 576 | 72 | 热敏 | B3S_38.11.bin | B3S_41.04.bin | — |
| B3S_P | 272 | 精臣-全系列 | 203 | 576 | 72 | 热敏 | B3S_P_3.97.bin | B3S_P_3.16.bin | — |
| B4 | 6656 | 精臣-全系列 | 203 | 832 | 104 | 热敏 | B4_1.21.bin | B4_1.19.bin | — |
| Betty | 2561 | 精臣-全系列 | 203 | 192 | 24 | 热敏 | — | Betty_10.03.bin | YC3121 YICHIP |
| C1 | 5120 | 精臣-全系列 | 300 | 178 | 15 | 线号 | C1_3.97.bin | C1_3.13.bin | — |
| D101 | 2560 | 精臣-全系列 | 203 | 192 | 24 | 热敏 | D101_9.09.bin | D101_10.04.bin | YC3121 YICHIP |
| D11 | 512 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | D11_23.11.bin | D11_23.12.bin | YC3121 YICHIP |
| D110 | 2304,2305 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | D110_13.15.bin | D110_13.16.bin | YICHIP |
| D110_M | 2320 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | D110_M_4.31.bin | D110_M_4.30.bin | YC3122 YICHIP yichip |
| D11S | 514 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | — | D11S_23.09.bin | YC3121 YICHIP |
| D11_H | 528 | 精臣-全系列 | 300 | 144 | 12 | 热敏 | D11_H_4.27.bin | D11_H_4.28.bin | YC3122 YICHIP |
| D41 | — | 精臣-全系列 | 203 | 96 | 12 | 热敏 | — | D41_3.27.bin | — |
| EP3M | 6402 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | — | EP3M_1.22.bin | — |
| ET10 | 5376 | 精臣-全系列 | 203 | 1600 | 200 | 价签署 | — | ET10_1.11.bin | — |
| Fust | 513 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | Fust_12.14.bin | Fust_1214.bin | — |
| H1 | 3840 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | H1_3.13.bin | H1_3.14.bin | YC3121 |
| H1S | 4352 | 精臣-全系列 | 203 | 96 | 12 | 热敏 | H1S_3.13.bin | H1S_3.13.bin | YC3121 |
| Hi-D110 | 2305 | 精臣-全系列 | 203 | 120 | 15 | 热敏 | — | Hi-D110_10.03.bin | YICHIP |
| Hi-NB-D11 | 512 | 精臣-全系列 | 203 | 120 | 15 | 热敏 | Hi-NB-D11_12.18.bin | Hi-NB-D11_13.18.bin | — |
| K2 | 6144 | 精臣-全系列 | 203 | 448 | 56 | 热敏 | K2_1.16.bin | K2_1.16.bin | YC3122 |
| K3 | 4864 | 精臣-全系列 | 203 | 640 | 80 | 热敏 | K3_5.97.bin | K3_5.04.bin | — |
| K3_W | 4865 | 精臣-全系列 | 203 | 640 | 80 | 热敏 | K3_W_5.07.bin | K3_W_5.05.bin | — |
| M2_H | 4608 | 精臣-全系列 | 300 | 576 | 48 | 热转印 | M2_H_1.54.bin | M2_H_1.47.bin | — |
| M3 | 6400 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | M3_1.38.bin | M3_1.22.bin | — |
| MP3K | 4866 | 精臣-全系列 | 203 | 640 | 80 | 热敏 | MP3K_4.10.bin | MP3K_3.05.bin | — |
| MP3K_W | 4867 | 精臣-全系列 | 203 | 640 | 80 | 热敏 | MP3K_W_4.10.bin | MP3K_W_3.13.bin | — |
| N1 | 3586 | 精臣-全系列 | 203 | 96 | 12 | 热转印 | N1_5.11.bin | N1_5.07.bin | — |
| P1 | 1024 | 精臣-全系列 | 300 | 697 | 59 | 热转印 | — | P1_4.06.bin | — |
| P18 | 1026 | 精臣-全系列 | 300 | 662 | 56 | 热转印 | P18_2.15.bin | P18_2.12.bin | — |
| P1S | 1025 | 精臣-全系列 | 300 | 662 | 56 | 热转印 | P1S_2.15.bin | P1S_2.14.bin | — |
| S6 | 261,259,258,257 | 精臣-全系列 | 203 | 576 | 72 | 热敏 | S6_30.06.bin | S6_38.06.bin | — |
| S6_P | 274 | 精臣-全系列 | 203 | 600 | 75 | 热敏 | — | S6_P_3.10.bin | — |
| T8S | 2053 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | — | T8S_10.08.bin | — |
| Z401 | 2051 | 精臣-全系列 | 300 | 851 | 72 | 热转印 | Z401_7.07.bin | Z401_10.09.bin | — |

`—` = no firmware in that branch (testing-only model) or no evidence. Head px/mm from the
wiki `hardware/models.md` table (which is generated from the same cloud list); cloud
`maxPrintWidth` is unreliable for a few rows (EP2M_H / B2 Pro / ET10 all read 200×200).

## Appendix B — 81 cloud models, brand split

- 精臣-全系列 (70): the 56 with firmware in Appendix A + the 14 in §3 without.
- 道臻 (9): B11 (has testing fw), B50, B50W, JC-M90, S1, S3, T6, T7, T8.
- 芝柯 (1): B3. 新北洋 (1): T2S.


---

## Appendix C — cross-device similarity pass (2027-01-01, follow-up)

Method: newest image per model (57), `0x18` container header stripped (payload from 0x1C),
16-byte rolling grams sampled every 4 bytes (blake2b-8) → set overlap; sha256 for identical
files; longest-common-prefix for the start-of-image compare.

**Identical builds across models** (newest): `MP3K` = `MP3K_W`; `B21-C2B` = `B21S-C2B`;
`S6_P` = `A8_P`; `P1S` = `P18` (sha256-equal pairs).

| group | members (newest) | pairwise 16-gram overlap |
|---|---|---|
| fw model id **2049** | B32 7.07, B32R 10.07, T8S 10.08, Z401 10.09 | 49–77 % (B32 the older outlier; the other three 67–77 %) |
| fw model id **4864** | K3_W 5.07, MP3K 4.10, MP3K_W 4.10, K3 5.97 | K3_W/MP3K/MP3K_W 65–100 %; **K3 5.97 = 1.7–8.4 %** |
| fw model id **272** | B3S_P 3.97, A8_P 3.10, S6_P 3.10 | A8_P = S6_P identical; B3S_P vs them **0.2–0.7 %** |
| **YC3122** (chip family) | B31 2.27, D110_M 4.31, D11_H 4.28, K2 1.16 | **19–36 %** (one code family) |
| YC3121 (chip family) | B1 6.28, D11 23.12, D110 13.16, D101 10.04, B16 7.05, H1 3.14, Betty 10.03 | 36–57 % |
| cross YC3121 ↔ YC3122 | | 7–14 % |
| **AiYin D11 Pro vs all of the above** | ours, `NN0000007_D11Pro_V2.3.4` | **4.3–5.1 %** (noise floor) |

- The `x.97` builds (`B3S_P_3.97`, `C1_3.97`, `K3_5.97`) are 56 300 B containers with
  `len@0x04 = 0` and `crc@0x08 = 0` — a different artifact class (three different sha256,
  same shape), not full app images. That is why `K3 5.97` looks unrelated to its platform.
- **AiYin D11 Pro shares 188 identical leading bytes with the YC3121 Niimbot images**
  (B1, D11, D110, D101, B16, H1, Betty): the same 28-byte pre-code header (`49 48 00 47 …`,
  code starts at 0x1C) and the same Thumb startup stub (movs r0,#n; b …). The YC3122
  containers instead start with a vector table (`SP 0x00070000`, reset `0x010100xx`).
  So D11 Pro is packaged like the YC3121 generation — and its base (`0x01020000`) is not
  Niimbot's (`0x01010000`) — but **no application code relation** beyond the stub.

**Conclusion.** Cross-device candidates, in order: (1) the **YC3122 quad** — same chip family
as the 6181, four downloadable images, 19–36 % shared code (the only set that is both
chip-relevant and multi-device); (2) the **2049 group** (B32/B32R/T8S/Z401) — the cleanest
same-codebase 4-way diff seen here, useful only as a method demo (different MCU, not YC3122);
(3) `MP3K`↔`MP3K_W` etc. are byte-identical twins. AiYin D11 Pro added to any of them yields
only the shared header/stub — no analysis signal.

---

## Appendix D — last archival checks (2027-01-01, follow-up)

1. **YC3122 quad is complete.** Scanned all 57 newest payloads for the quad's entry signature
   (`SP=0x00070000` + `Reset=0x010100CD`, loose scan of the first 0x200 too): hits = **only**
   B31, D110_M, D11_H, K2 (plus the two extra versions we downloaded). No hidden YC3122 model.
2. **OTA strings in the quad: nothing.** `fireware|upgrade|ota|flash|crc|boot` scan gives
   `test flash` in all four and D110_M's `CONFIRM_GKEY` strings; no update/CRC code strings —
   the Niimbot OTA path (55-55 CRC32 packets) is evidently not in the app payload text.
3. **Two community docs named by the A80 PROTOCOL.md family table** (not previously audited):
   `tomLadder/thermoprint` REVERSE_ENGINEERING.md and `mgurzixo/lidlprint` README — grep for
   `FF 10` / discard / overrun: **no hits**. Extra (untested on the 6181) candidates they list
   from neighbouring families: `10 FF 20 F3` (BT MAC, thermoprint), `10 FF 30 10` (BT module
   version), Marklife/L11 `10 FF F2` (reverse feed), `1F 60/70/80/30/20/40/50` set/get family,
   `1F A0 BE 66 88` (bootloader) — the last ones are in the never-send class; lidlprint's
   Lujiang A2Y confirms the other branch: `10 FF F1 03` start + `1F 10 00 30 …` raw-DEFLATE
   raster + `1B 4A 50` + `10 FF F1 45`, ack `AA 0D 0A`.
4. **`POST print.niimbot.com/api/firmware/machineCascadeDetail` is a live, unauthenticated
   firmware feed** (the wiki's `niimbot-cloud.md` recipe; `Content-Type: application/json`,
   `niimbot-user-agent: AppVersionName/999.0.0`). For `{"machineName":"B31","firmVersion":"2.23"}`
   it answers 200 with characteristics (shutdownTimes gears 15/30/60/永不, paperTypeNames, …)
   **and** `version: 2.27`, `url: https://oss-print.niimbot.com/public_resources/font/92f96afd440cd460b6b5b1178e3d0602.bin`,
   `md5: 36E5E2AF`, `description`, `isUpdate: false` — the same URL as the `.txt` release note.
   For K2 it answers characteristics only (no `url`). No AiYin/6181 record, as expected.
5. **oss-print.niimbot.com bucket listing: 403 AccessDenied** (files are reachable only by exact
   hash URL, as in the notes). `custom/` on fw.niim.blue stays HTTP 401 — not bypassed.

**Still open (bench only, no more archival checks):** `1F 90 01 <mm>` page-width, `10 FF 30 10`,
`10 FF 20 F3`, the 1664-dot head question, blank-row recovery after a truncated raster.
