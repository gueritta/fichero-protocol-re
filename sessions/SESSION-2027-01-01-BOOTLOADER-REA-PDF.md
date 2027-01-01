# SESSION 2027-01-01 — bootloader corrections applied, artifacts persisted, Rea activated, pdf re-pointed

Node: **android** `core-1798472378812-e789e609f3c342d8b3a770726561642a` (this session ran on the
phone node; the Mac node `core-1798182353567-92afc272e040454a9198d66a2980b059` is the other one).
Read-only doc/plumbing pass: **no hardware touched, nothing flashed, no printer traffic.**

## 1. The 12 bootloader corrections are in `PROTOCOL-BOOTLOADER.md` — verified

They were **already** folded in (audit `sessions/AUDIT-BOOTLOADER-2026-12-29.md` vs. the spec).
This pass verified rather than re-applied:

- 15 in-text `[corrected — audit §…]` markers, at the point each correction applies;
- the **Audit status** table at the end of the file lists all 12 with their audit §;
- spot-checked: type-4 inner `dlen = packetLen + 7` (263), type-6 `payload[0]` status +
  `payload[1..4]` checksum, type-2 loop = broken guard, handshake after the type-2 loop,
  `R.id.background` (not `0x01020000`), `LJFirmwareNoEncryptUpdater` ≠ same family,
  guards 13/320/300, 13 models / 7 machines, `flashSel` = 0, `updatePrinterLuck`,
  `LJOtaErrorCode` elsewhere, byte-sum only (unauthenticated).

Marked resolved in `sessions/GATHER-FINDINGS-2026-12-29.md` §0 + §5.1 and in
`README.md` (the audit row no longer says "not yet applied").

## 2. Volatile firmware artifacts → `downloads/`, and the `/tmp` paths fixed

**Persisted (hash-verified on this node):**

| artifact | path | sha256 |
|---|---|---|
| D11 Pro vendor zip | `downloads/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` (61 405 B) | `2bf15ad088670c4d7d3974f846929ee10a5551bc93bc2f20004e84ba2bde38e5` |
| D11 Pro `.bin` | `downloads/d11x/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` (107 032 B) = `corpus/d11pro/…` | `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` |
| the 4 real PDFs | `downloads/pdf/` + `INDEX.md` | see INDEX |
| BEEPRT/AIYIN PSDK zip | `downloads/beeprt-portal/files/BEEPRT_AIYIN label printer SDK240223.zip` | `cfaeafe5598d97…` |

- `downloads/d11pro.zip` was a **404 HTML body** (not a zip): renamed
  `downloads/d11pro.zip.404-HTML-NOT-A-ZIP` so it cannot be mistaken for an artifact.
- `/tmp` was checked and holds **no firmware bytes** any more (only Android build toolchains).
  The `/tmp/…` paths in the docs were fixed to point at the persisted copies, with an explicit
  "volatile — gone" note where nothing was persisted:
  `FIRMWARE-SOURCE-SEARCH-2026-12-29.md` §4, `FIRMWARE-SOURCE-SEARCH-2026-12-31.md` §7,
  `AUDIT-YC3122-FIRMWARE-LEADS-2026-12-29.md` §5, `YC3122-BSP-2026-12-29.md` (§RT-Thread),
  `YICHIP-SDK-2026-12-29.md` (3 mentions), `USEDL-2026-12-29.md` §E, `FF10-SEMANTICS-*.md` ×2,
  `YC3122-QUAD-DIFF-2027-01-01.md`, `AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §9.2,
  `FIRMWARE-RESEARCH.md` "Artifact locations" (+ the downloads table).

## 3. Rea is activated and callable — the next smali/firmware audit goes through it

- `use_package Rea` → **"Package enabled: Rea"**; `mcp list` → 1 (`Rea`, `npx rea-agents mcp`,
  runtime running, **207 cached tools**); `mcp tools Rea` lists them all.
- The old "Rea MCP is **not** registered on this Mac identity" note is superseded (it was about
  the Mac node; here the package is a callable package now).
- Written down as the route for the next audit: **`../NEXT-AUDIT-ROUTING.md`** (tool-per-task
  table, the artifacts it should open, what it does not claim), plus a routing row in
  `AGENT-PROMPT.md` (its own "Rea — the mandatory route…" section + repo-map row),
  `README.md` TOC, `HANDOFF-NEXT-SESSION.md` gotchas, and the superseded line in
  `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §skills.
- **Not run for a findings pass.** The first `Rea:*` call sat on a permission prompt
  (chat tool permission timed out). The routing is recorded; the pass itself is next.

## 4. `pdf` now points at the actual PDFs, not the pasted-datasheet transcripts

- The real PDFs are copied into **`downloads/pdf/`** (byte-identical to the attachments) with
  `downloads/pdf/INDEX.md`: `Aiyin YC3122p Firmware and Tools.pdf` (11 pp),
  `FICHERO 6181 Firmware Image Sourcing.pdf` (18 pp),
  `FICHERO 6181 Public Firmware Sourcing.pdf` (27 pp),
  `YICHIP YC3122 Printer Firmware Guide.pdf` (17 pp).
- `sessions/AUDIT-D11PRO-PASTE-2026-12-29.md` is explicitly labelled **"NOT A PDF — a
  transcript"** at the top; `USEDL-2026-12-29.md` §E now points at the PDF and fixes the page
  count (said 9, the file has 11); `FIRMWARE-RESEARCH.md` sources table points at
  `downloads/pdf/` and says the skill must read the files, not the `*PASTE*.md` transcripts.
- The workspace-level `firmware-6181-findings.md` header carries the same pointer.

## 5. What is not done / caveats

- **No git commit on this node**: `fichero-protocol-re` here has **no `.git`** (the repo is on
  the Mac node; this tree is the synced copy). The docs edits are in the working tree only.
- The Mac node's `firmware-corpus/` is **not present** on this Android node — the
  `firmware-corpus/…` paths in the docs remain Mac-node-local by design (± the new
  `downloads/` copies are the synced ones).
- Rea was listed/verified, not used for a findings pass (approval prompt).
