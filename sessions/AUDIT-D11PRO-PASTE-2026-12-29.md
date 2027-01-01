# AUDIT — the pasted "D11 Pro / 6330H" research text vs. our FICHERO_6181 corpus

> **NOT A PDF — a transcript.** This is a Markdown audit of a pasted AI-generated text
> (attachment `pasted_text.txt`); it is not a datasheet and not a PDF. The `pdf` skill must
> be pointed at `downloads/pdf/` (see `downloads/pdf/INDEX.md`), never at this file.

_2026-12-29. Source: user-pasted AI-generated text (attachment `pasted_text.txt`) about an
AiYin D11 Pro printhead; audited line by line against `PROTOCOL-6181.md`,
`FIRMWARE-RESEARCH.md`, `sessions/DRIVER-MINING-2026-12-29.md`,
`sessions/USEDL-2026-12-29.md`, `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md`, and the
live-probed identities. **No hardware touched.**_

## 0. Bottom line

The paste is a **D11 Pro (0.5-inch, 12 mm / 96-dot label maker) datasheet-style summary**, not
a FICHERO_6181 text. Much of the AiYin-family background matches our corpus; **three claims
contradict our evidence or are unverifiable**, and the paste **does not say whether it is a
6181, a D11 Pro, or a D11s** — the "your unit uses a YC3122-P" line is the red flag: our unit
is the A4 FICHERO_6181 (1648 dots / 203 dpi), whose head is not a 96-dot, 12 mm head.

## 1. Claim-by-claim audit

| # | Paste claim | Our evidence | Verdict |
|---|---|---|---|
| 1 | D11 Pro = 0.5-in handheld direct-thermal **203 dpi / 96 dots / 12 mm** label maker | D11 Pro is a *different model* from the FICHERO_6181; our 6181 is A4-class: **1648 dots / 216 mm** (203 dpi, 8 dots/mm), hard cap `MAX_SAFE_DOTS = 1648` | ✅ internally consistent for a D11 Pro; ❌ not our device |
| 2 | D11 Pro **effective print width 12 mm / 96 dots** | Our 6181 = 1648 dots. `AGENT-PROMPT.md` hard limit | ok for D11 Pro only |
| 3 | **"because your unit uses a YC3122-P (320 KB RAM / 512 KB Flash), you have a newer PCB revision of the D11 Pro"** | Our 6181 is **YC3122-P** (confirmed from the device, §1 of `FIRMWARE-RESEARCH.md`). The paste assumes the "unit" is a D11 Pro | ⚠️ **unsupported / conflates models** — a YC3122-P tells us nothing about D11 Pro PCB rev |
| 4 | Older D11 Pro datasheets list **64 KB SRAM + 8 KB OTP = YC3121** | Our corpus: YC3121 = 96 MHz / 64 KB SRAM (rt-thread `yc3121-pos`, 8 KB OTP from the YC3121 datasheet p.12) ✅; YC3122 = 320 KB / 512 KB..# | ✅ matches our chip facts |
| 5 | **`NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` ~60 KB, on help.aiyin.com** | We downloaded it: zip 61 405 B → bin 107 032 B, sha256 `ddbeaec7…`; sha `2bf15a…` for the zip (audit JSON). **"60 KB" is the zip, the image is 107 KB** | ✅ exists; refine the size phrasing |
| 6 | 203 DPI (8 dots/mm), direct thermal, ESC command set "AiYin/LuckPrinter" | Matches our protocol work (GiYin/LuckPrinter `10 FF` family, 203 dpi 8 dots/mm) | ✅ |
| 7 | D11 Pro **15 mm/s** max print speed | Not in our corpus (we have no D11 Pro speed measurement); no contradiction | ⚠️ unverified by us |
| 8 | **NFC consumable detection** "some D11 Pro revisions" | Not in our corpus; speculative phrasing | ⚠️ unverified |
| 9 | TPH **50 km lifespan (30 km warranty)** | Not in our corpus; speculative | ⚠️ unverified |
| 10 | Battery **1500 mAh** (vs 1200 on D11s), USB-C 5 V/2 A | Not in our corpus | ⚠️ unverified |
| 11 | Dimensions 120×83×33 mm, ~176 g | Not in our corpus | ⚠️ unverified |
| 12 | **"6330H is a dot-matrix lot/date or resistance-rank code, not a part number"** | Reasonable inference; we cannot confirm from our corpus (no TPH marking data) | ⚠️ plausible, unverified |
| 13 | **ROHM KL2000-E0KN60A** as "closest real datasheet" (96 dots, 142 Ω, VDD 2.7–5.25 V, VH 7.2 V, 50 km) | No TPH datasheet in our corpus. ROHM KL2000 part family exists in public catalogs; no independent check here | ⚠️ external claim, not ours to back |
| 14 | "single-cell 3.7 V printers boost VH to ~7–8 V or use a lower-resistance 3.7 V-class head" | Generic; no measurement in our corpus | ⚠️ unverified |
| 15 | **`gerard5/fich-print` (pure C, USB & Bluetooth) explicitly supports D11/D11s/D11 Pro** | We have not pulled `gerard5/fich-print` in this corpus (we audited `0xMH/fichero-printer`, `Dilaaw/fichero-desktop`, `REVANOX/printhub`, `InverseCubeSquared/yc3121-e210…`). The repo name is plausible but **unchecked** | ⚠️ unverified |
| 16 | "Next steps: probe VH pins, count FPC pins, measure ~7.2–8.4 V during print" | That is a *hardware* procedure for a D11 Pro head; not applicable to the 6181 (our head is 1648-dot) | ⚠️ off-target for our device |
| 17 | "AiYin D11 Pro also sold as BEEPRT, PikDik, Yinmai, FCC 2BDL3-D11" | Our PDF audit lists OEM brands BEEPRT/QIRUI/PIKDIK/Yinmai/Fichero/Evora and FCC grantees **2BDL3 / 2A6FW** — consistent, but the exact 2BDL3-D11 grant not opened here | ✅ family-level match |
| 18 | "Official Firmware Archive NN0000007…" as the D11 Pro's own firmware | This is the same zip we dissected (raw ARM image @0x01020000, strings `V1.00 / D11 Pro / 2.3.4`); **not a 6181 image**, and not signed/verified | ✅ identity matches our D11 Pro audit; ❌ irrelevant as 6181 firmware |

## 2. What the paste gets *wrong for us*

1. **Wrong device class.** Everything about 96 dots / 12 mm / 15 mm/s / 1500 mAh / 176 g is
   the **D11 Pro label maker**, not the FICHERO_6181 (A4, 1648 dots, 203 dpi).
2. **The YC3122-P ⇒ "newer PCB revision of the D11 Pro" inference is a non sequitur** for our
   work: our YC3122-P is the 6181's chip (and the AiYin ecosystem lists YC3122 variants across
   D11_H/B31/P81/Munbyn too — see the PDF audit). It tells us nothing about D11 Pro boards.
3. **"60 KB" firmware** is the zip size; the unpacked `.bin` is 107 032 B — and it is a
   **D11 Pro** image, not a 6181 image (so it cannot be used to flash our printer).
4. Nothing in the paste contradicts our **protocol** facts (203 dpi, 8 dots/mm, ESC/LuckPrinter
   class, `10 FF` family) — it simply does not discuss them.

## 3. What is genuinely useful in it

- Cross-check of the AiYin ecosystem brands / FCC grantees (family-level) — already in our
  PDF-audit section.
- A named **D11 Pro hardware-revision hypothesis** (YC3121 → YC3122-P on newer PCBs) that is
  *testable* if a D11 Pro ever matters — but our only public D11 Pro image (2.3.4, 2024-06)
  is the earlier-architecture-era file (its identity strings are `V1.00 / D11 Pro / 2.3.4`,
  code at 0x01020000).
- `gerard5/fich-print` as a candidate open-source client to pull and audit (unverified).

## 4. Does the paste change any decision?

**No.** The 6181 is an A4 YC3122-P unit with the 1648-dot ceiling; the paste is about a
different model's printhead. Keep the corpus facts (1648-dot cap, `MAX_SAFE_DOTS`,
`10 FF` / `GS v 0` stream) unchanged. If a D11 Pro comparison is ever needed, the D11 Pro
image + its static audit JSON (`recovered/latest/sources/ref-aiyin-d11pro-2.3.4-firmware-audit.json`)
are the primary sources; the paste is a tertiary summary and should not be cited as evidence.
