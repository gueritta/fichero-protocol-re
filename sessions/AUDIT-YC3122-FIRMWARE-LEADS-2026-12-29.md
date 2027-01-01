# AUDIT — pasted "YC3122-P firmware binaries" leads vs. our corpus

_2026-12-29. Source: user-pasted AI text (YC3122 firmware sources / how to unpack / how to
dump your own). Audited against `FIRMWARE-RESEARCH.md`, `sessions/USEDL-2026-12-29.md`,
`sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md`, `sessions/AUDIT-D11PRO-PASTE-2026-12-29.md`.
Read-only HTTP + static inspection of one downloaded file; **no hardware touched**._

## 0. Bottom line

- **The NIIMBOT links are real**: `https://fw.niim.blue/stable/B31/` (B31_2.23/2.26.bin) and
  `/testing/D11_H/` (D11_H_4.19 … 4.28.bin) — verified 2026-12-29. They are **NIIMBOT** devices
  (YC3122-L per the wiki), **not AiYin**, **not the 6181**.
- The **container description checks out byte-exact** on a downloaded file (B31_2.26.bin) —
  but the paste has one field-size mistake (see §2).
- **"Load address 0x01010000 confirmed for both YC3122-L models"** is *asserted, not shown*:
  the payload I fetched is **not** a vector table at 0x01010000 (first words are
  `0x00070000`, `0x010100CD` … — looks like a table of **0x0101xxxx addresses**, i.e. the
  image is linked at **0x01010000** with its vector/pointer table at offset 0, plausible
  but needs verification on an actual disassembly).
- **The AiYin D11 Pro zip is NOT "YC3121 or YC3122-P depending on PCB"** as far as our
  evidence goes: it's one image (2.3.4, 2024-06) whose chip we cannot name — we never saw a
  chip ID from that file. The paste repeats the earlier (rejected) inference.
- Everything on page 3 (why no raw dumps, three extraction paths) is directionally right and
  consistent with our safety rules.

## 1. Claim-by-claim

| # | Paste claim | Check | Verdict |
|---|---|---|---|
| 1 | "no publicly hosted raw SWD/BootROM flash dumps of YC3122-P / any AiYin YC3122 board on GitHub/Gitee/forums" | Consistent with our searches (`FIRMWARE-SOURCE-SEARCH-2026-12-29.md`: GitHub code search, LuckJingle API, fichero.eu all negative for 6181) | ✅ consistent |
| 2 | NIIMBOT B31: `B31_2.23.bin` (121.4 KiB), `B31_2.26.bin` (122.4 KiB), `.txt`, `SHA256SUMS`, at `fw.niim.blue/stable/B31/` | Directory listing fetched: 5 files exactly. `B31_2.26.bin` = **125 364 B** (122.4 KiB ✓), sha256 `b4211c67fa02…` matches the site's SHA256SUMS. `.txt` = release notes ("Version transition: 2.23 -> 2.26", original URL `oss-print.niimbot.com/...bin`) | ✅ verified |
| 3 | NIIMBOT D11_H: 4.19 → 4.28 (9 versions), `/testing/D11_H/` and `/stable/D11_H/` | listing shows `D11_H_4.19, 4.20, 4.22, 4.23, 4.24, 4.25, 4.26, 4.27, 4.28` (+ `.txt` each) — 9, as stated. Only `/testing/` fetched; `/stable/` not requested (assume exists) | ✅ (testing verified) |
| 4 | "Target chip YC3122-L" for B31 / D11_H | NIIMBOT community wiki lists B31/D11_H under YC3122 hardware; not re-verified here beyond the wiki's chip table | ✅ plausible (wiki-level) |
| 5 | AiYin D11 Pro zip 60 KB, help.aiyin.com article 73000639530 | We downloaded it 2026-12-29: zip 61 405 B → `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` 107 032 B, sha `ddbeaec7…`. Help page exists | ✅ |
| 6 | D11 Pro target chip "Unconfirmed (YC3121 or YC3122-P depending on PCB rev)" | **We cannot name the chip of that image.** "Depending on PCB rev" is invented — a firmware image has no chip field we read. Our PDF-digest said YC3122 variants are "security chips" — no chip ID measured. | ⚠️ **hedge is honest for the 6181 question, but the parenthetical is speculative** |
| 7 | Container: magic `0x18`; payload length @0x04; payload CRC32 @0x08; version @0x14; model @0x16; header CRC32 @0x18; code at 0x1C | **Verified byte-exact** on B31_2.26.bin: len@4 = 0x1E998 = file-0x1C ✓; payload CRC32(0x1C:)=0x221E5FC0 = stored ✓; ver@0x14 = 226 (2.26) ✓; model@0x16 = 5632; hdr CRC32(0:0x18, bytes 1..3 zeroed) = 0x86FC4A59 = stored ✓; code area starts at 0x1C. Matches `printers.niim.blue/firmware/` "Structure of firmware file" table | ✅ verified |
| 8 | Field sizes as given: "version at 0x14, model ID at 0x16, header CRC32 at 0x18" | Wiki: version = **u16** @0x14, model = **u16** @0x16, header CRC32 **u32** @0x18, reserved u32 @0x0C and @0x10, random[3] @0x01-0x03 zeroed in CRC. The paste skips the reserved fields and the zeroing rule | ⚠️ incomplete but positions are right |
| 9 | "actual firmware code begins at file offset 0x1C" | True for the container, but the payload **starts with a pointer table** (0x00070000, 0x010100CD, …) not Thumb code; "code" wording loose | ⚠️ minor |
| 10 | "Load address 0x01010000 confirmed for both YC3122-L models and earlier YC3121 NIIMBOT printers" | Not independently verified here. Evidence: payload words are 0x0101xxxx addresses → linked at ~0x01010000, plausible. Our own records: `0x01010000` was observed as app base for NIIMBOT D11_H/B31 in the French digest, and AiYin's own D11 Pro image is linked at **0x01020000** (not 0x01010000!) — so the base differs per vendor/board | ⚠️ **do not generalise to YiChip boards**; AiYin image uses 0x01020000 |
| 11 | `printers.niim.blue/firmware/` has ImHex pattern + browser header/repacker tools | Verified: page exists (`niimbot_fw.hexpat` 918 B fetched, `firmware-repacker.html` linked). Pattern struct matches the hex dump. | ✅ |
| 12 | "Pair the disassembly with RT-Thread bsp/yichip/yc3122-pos (libraries/core, libraries/sdk, fal_flash_yc3122_port.c)" | Consistent with our §4/§9 (that BSP is the YC3122 reference; already mined). | ✅ |
| 13 | "YC3122 family is security-capable with hardware crypto engine and Secure BOOT RSA verification" | Matches our corpus (YC3121 datasheet RSA secure boot; YC3122 SVD QAES/SM4 + `MSYSCTRL.ROM_SW` locks; French digest security-chip registry). Not verified on the 6181. | ✅ consistent |
| 14 | Path A: pull AiYin app (com.aiyin.metaprint) via ADB, jadx to find firmware endpoint, request binary for your model | We already did the Fichero app side (`com.lj.fichero`) and know the endpoint (`api.fichero.luckjingle.com/api/apis/public/firmware`) — **it returns nothing for the 6181**; the metaprint app is a different app, untested by us. "Just like fw.niim.blue was built by querying the vendor OTA API" — plausible | ⚠️ plausible, unverified |
| 15 | Path B: dump the external SOIC-8 SPI NOR (W25Q32) — "fonts, assets, sometimes staged OTA" | Our PDF digest listed external W25Q32 on a reference board (not confirmed on the 6181). This is a **hardware** path; requires opening the unit. Note per our flash findings: the 6181's internal flash is the ROM QSPI at 0x01000000; an external NOR, if present, is a different chip (assets/fonts) — not the firmware | ⚠️ board-dependent, hardware action |
| 16 | Path C: SWD/ICE read-only check at 0x01010000, never unlock/mass-erase | Matches our §4/§8 safety posture (SVD says `MSYSCTRL.DEBUG_EN` fused 0 in production, `ROM_SW` locks ICE/SWD — likely closed). Harmless to try read-only; must not unlock | ✅ consistent |
| 17 | Warning "flashing a NIIMBOT image or mismatched major version on an AiYin printer will brick it" | True and matches our safety rules (never flash another model). | ✅ |

## 2. The one real mistake

The header is **0x1C bytes**: 0x00 sig(1), 0x01 random(3), 0x04 length(4), 0x08 payload CRC32(4),
**0x0C reserved(4), 0x10 reserved(4)**, 0x14 version(u16), 0x16 model(u16), 0x18 header CRC32(4).
The paste's list jumps from 0x08 CRC straight to 0x14 version — no mention of the two reserved
dwords at 0x0C/0x10, nor that the header CRC is computed with **bytes 0x01–0x03 zeroed**.
Those are the two things a reimplementer needs; the wiki page has them right.

## 3. What is actually useful here

- **Two real, downloadable YiChip firmware corpora** (NIIMBOT B31, D11_H) — first time we have
  YiChip-family **application images** to study statically (code layout, ROM calls, 0xFB400 USB
  register usage, boot flow). They are **NIIMBOT**, not AiYin, and **not** compatible with the
  6181 — study only.
- The **container** is fully documented + a working checksum recipe (we reproduced all three
  CRCs). Useful if an AiYin container ever appears.
- Nothing here provides a 6181 image, a 6181 dump, or a flash-read path.

## 4. Does this change our decisions?

**No.** Same posture as `FIRMWARE-SOURCE-SEARCH-2026-12-29.md`:
- The 6181's own firmware remains unpublished; the only live lead is re-polling the LuckJingle
  `check2`/`public/firmware` with the real serial (documented in `PROTOCOL-BOOTLOADER.md`).
  **⟵ STALE (2026-12-31) — superseded.** The authoritative route is now
  `POST metaprint-api.iprtapp.com/api/v1/firmware/latest` (negative even authenticated —
  `FIRMWARE-RESEARCH.md` §7.1); see `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md`.
- The NIIMBOT images are a **new static-study target** (optional, read-only) — the one concrete
  new thing in this paste.
- The "0x01010000 load address" claim should be treated as wiki-level until we disassemble;
  note AiYin's D11 Pro image is at **0x01020000**, so do not carry the base across vendors.

## 5. Artifacts

- NIIMBOT `B31_2.26.bin` (125 364 B, sha256 `b4211c67fa02…`), `.txt` + `SHA256SUMS` checked —
  now persisted at `fichero-protocol-re/corpus/niim/B31_2.26.bin` (the old `/tmp/niim/` path
  is gone; `/tmp` is volatile).
- `niimbot_fw.hexpat` (918 B) — now at `fichero-protocol-re/corpus/niim/niimbot_fw.hexpat`;
  the `tools_idx.html`, `b31_idx.html`, `d11h_idx.html` listing pages were not persisted
  (re-fetchable from `fw.niim.blue`).
