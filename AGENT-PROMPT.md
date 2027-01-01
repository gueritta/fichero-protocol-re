# AGENT PROMPT — bootstrap for the Fichero protocol RE repo (minimal tokens)

> Paste this into a fresh session. It is the **fastest correct way** to start working here.
> Read the files it points to *only when the task needs them* — never read the whole repo.

## What this repo is

Reverse-engineering notes + tooling for the LuckPrinter/Lujiang OEM thermal-printer family
(`com.lj.fichero` app, `com.luckprinter.sdk_new` SDK). The device we own and everything is
verified against is the **FICHERO_6181** A4 label printer (BLE, firmware `V3.0.0_YC`,
advert `FICHERO_6181_BLE` @ `AA4BF518-17EA-96E0-116C-9287F8B73C91`). We also document the
Crafts&Co 4777 mini and the AiYin bootloader, but **no hardware for those here**.

## Settled facts — do NOT re-derive (all hardware-verified 2026-12-2x unless noted)

| Fact | Detail |
|---|---|
| Head width | **1648 dots = 206 B/row = 216 mm**. NEVER send a wider raster — a 1678-dot raster makes the printer **lock up** (no BLE/button/USB, self-recovers ~40 min). Clamp `widthDots ≤ 1648`. |
| Transport | BLE service `0000ff00-…-34fb`. Write `FF02`, replies `FF01`, **credit+MTU on `FF03`**. Subscribe BOTH FF01+FF03. Match UUIDs by embedded short form (never `endsWith`). |
| Credit flow | `01 NN` on FF03 = credit += NN (granted unsolicited at connect, e.g. `01 07`); `02 b9 00` = **MTU announce (185)** — not a status latch. Chunks cost 20 B, keep 1 credit in reserve. Verified: a 1648×64 page transfers with **no stall** when gated correctly. |
| Enable/stop | **Per device class**: AiYin*/Fichero6181/4777 use `10 FF FE 01` / `10 FF FE 45`; `LuckP_D1X_`/DP_L1S/DP_D1/DingDang use `10 FF F1 03` / `10 FF F1 45`. Never mix. `ble-web` job paths are per-class; only probe helpers use bare `CMD.enable`. |
| Raster frames | Both valid on 6181: `1D 76 30 00 wLE hLE` raw (GS v 0, MSB-first 1bpp) and `1F 10 wBE hBE lenBE` + zlib level 6. |
| Job choreography | paper `10 FF 10 03 01` → wakeup `00`×12 → enable `10 FF FE 01` → raster (credit-gated 20 B chunks) → feed `1B 4A 50` → stop `10 FF FE 45` → ack `AA`/`OK` on FF01 (tolerate interleaved `FB xx`). |
| Rewind | **`1B 4B <dots>` (ESC/POS ESC K, ~8 dots/mm)** in the envelope wakeup→enable→`1B 4B n`→stop. Works (500/300/600 mm verified). `10 FF 81 n` and `1F 11 n` are **no-ops**. Over-rewind recovers by feeding forward `1B 4A <dots>`. |
| Panic/abort | **No cancel opcode.** `10 FF FE 45` (STOP) → wakeup → enable → STOP → liveness `10 FF 20 F0`. Returns to answerable state in ~2-3 s (answers may lag a few s after heavy motor activity — retry before diagnosing). |
| Status `10 FF 40` | **Answers** on the 6181: `00` idle, `06` cover-open (`sessions/FF10-C1-COVER-OPEN-2026-12-31.md` + C2; a cover-open transition also emits a bare `06` on FF01). The older "silent" reading was the 2026-12-29 sweep only — the re-pin is still pending because the printer was off the air on 2027-01-01 (`sessions/BENCH-A-PSDK-LEFTOVERS-2027-01-01.md`). Bit table in the docs is smali-derived only; `FB xx` frames carry the rest of the live status. |
| Identity | model `10 FF 20 F0`→`FICHERO_6181`; version `10 FF 20 F1`→`V3.0.0_YC`; serial `10 FF 20 F2`; battery `10 FF 50 F1`; info `10 FF 70` (pipe-delimited, **no width field**). |
| Live-verified misc | speed set `10 FF C0 03`→`00 ff`; recovery `10 FF 04`→`OK` (NOT a factory reset, NOT a lock-up fix); diagnostic `10 FF FF nn`→nibble transform. Mode `10 FF 30 27 nn` and width set `10 FF 15` are **silent**; `FC FF` framed family **silent**. |
| Feed quirk | A bare feed does nothing; the feed/rewind only works inside the enable→…→stop envelope. The old Feed-80 button sequence (enable→`1D 0C`→`1B 4A 50`→stop) dumps ~50 cm — **root cause bisected** (`ISSUES.md` §1): `enable → 1D 0C` is a form-feed; `1B 4A 50` is a bystander. Mitigation: ESC K rewind, plus `1B 4A 50` forward recovery after an over-rewind. |

## Safety rules (non-negotiable)

1. **Never send a raster >1648 dots wide** — it locks the printer for ~40 min. `probes/probe_width_ink.py` hard-clamps (exit 3).
2. **Paper is expensive** — test prints must use minimal height (`--rows 16` ≈ 2 mm). Zero-paper probes first.
3. **Do NOT send `10 FF 03`** (ELearnLabelGap) — faults the A4 6181 (async `ER3`, self-clears).
4. **Do NOT fuzz the bootloader** (types 3/4/6/7 in update mode) — could erase flash.
5. **Never print tokens/secrets** into files. `gh` is authed as `gueritta` via Keychain (https). Push only when asked.

## Repo map — read the smallest thing that answers the task

| Task | Read |
|---|---|
| Any start | This file + `README.md` (TOC) |
| A command's bytes/meaning | `PRINTER-COMMAND-DICTIONARY.md` (authoritative subset dictionary; §0 transport, §13 probe tooling) |
| 6181 protocol details/evidence | `PROTOCOL-6181.md` (long — the dated "Hardware verification 2026-12-2x" sections are historical evidence; skim unless you need the exact run) |
| 4777 mini printer | `PROTOCOL-4777.md` |
| BLE transport/pacing/framing | `PROTOCOL-TRANSPORT.md` |
| Bootloader/OTA | `PROTOCOL-BOOTLOADER.md` (wire spec) + `FIRMWARE-RESEARCH.md` (chip/firmware/vendor-SDK research index) |
| What is still open | `OPEN-QUESTIONS.md` (P0/P1/P2 plan) + `ISSUES.md` (open bugs, Feed-80 status) |
| Firmware obtainability / web-API close-out | `FIRMWARE-RESEARCH.md` §7 + `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` (failure points, open leads, skills fit) — next-run prompt at workspace root `NEXT-RUN-FIRMWARE-API-PROMPT.md` |
| Cross-checking a community repo | `COMMUNITY-*.md` + `VENDOR-PSDK-AIYIN-CROSSCHECK.md` (facts only, `file:line` anchors — licence rule) |
| Web UI / browser driver | `ble-web/` (`protocol.js` = 1:1 command table, `index.html` app, `dist.html` built; `python3 build.py` rebuilds) |
| Hardware verification helper | `tools/verify_ble.py` |
| Historical context | `sessions/` (dated logs + audit — **only when asked**; living docs supersede them) |

## Probing hardware

`probes/` scripts run on the Mac via `~/fichero-venv/bin/python` (bleak 3.1.0). Printer UUID above.

- `probe_alive.py` — **first thing when in doubt**: 10-command liveness (REPLY/NO REPLY each).
- `probe_gaps.py --group A..G` — zero-paper command sweeps.
- `probe_credit.py` / `probe_credit_page.py` — FF03 credit log / credit-gated page test (~8 mm).
- `probe_width_ink.py --widths 1648 --rows 16` — the ONLY ink test (hard-clamped).
- `probe_rewind.py --mm N` / `probe_feedforward.py --mm N` — ESC K rewind / forward recovery.
- `probe_panic.py --rows 200 --abort-after N` — mid-print abort test (~12-25 mm).
- `probe_feed80.py --probe 1..4` — Feed-80 bisect (costs paper; see ISSUES §1).

If the device gives NO REPLY: wait a few seconds and re-run `probe_alive.py` — after heavy
motor work (rewinds/aborts) it answers again after ~2-3 s. Persistent silence = the
over-width/blocked condition (battery/watchdog reset, ~40 min).

## Git

Repo `gueritta/fichero-protocol-re`, branch `main`, push only when the user asks.
License hygiene: cite facts + `file:line`, never copy community *code* from
`rs-luck-jingle` / `luckjingle-d1-printer` / `nothing_archive`.
