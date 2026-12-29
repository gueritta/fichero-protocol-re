# PLAN — Reverse-engineering run 2: paper types, label/gap padding, and the remaining unprobed surface

> Prepared 2026-12-29. Scope: the FICHERO_6181 (AiYin A4, 1648-dot head, `V3.0.0_YC`) over
> BLE on the Mac. Companion to `OPEN-QUESTIONS.md` (which holds the *why*); this is the
> *ordered how* for the next hardware session.

## Ground rules (this run)

1. **Delay between commands** — 300 ms minimum after every write, 1 s after anything that
   moves the motor. The 6181 shows a ~2-3 s settling transient after heavy work; never
   diagnose a NO-REPLY without a re-check.
2. **Health check after every command** — send `10 FF 20 F0` (model) immediately after each
   probe and record REPLY/NO-REPLY. The moment `FICHERO_6181` stops coming back, **stop the
   run** and wait; persistent silence = over-width/blocked (battery/watchdog reset).
3. **Zero paper where possible** — every getter/setter that isn't a raster or feed is paper-free.
   Print-path probes use the minimum height (`--rows 16` ≈ 2 mm).
4. **Risk-ordered** — tiers 0→5 are safe→risky. The two known-harmful commands (`10 FF 03`
   learn-gap, and any raster >1648 dots) are **last** and **forbidden** respectively.
5. **Never** send a raster wider than 1648 dots. That is the hard lock-up width, not a probe.

---

## Tier 0 — baseline liveness (zero paper, zero risk)

`probes/probe_alive.py` first. Expect all 10 REPLY. Battery, density, shuttime recorded.
If this fails, do not proceed.

| # | Command | Expect |
|---|---|---|
| 0.1 | `10 FF 20 F0` model | `FICHERO_6181` |
| 0.2 | `10 FF 20 F1` version | `V3.0.0_YC` |
| 0.3 | `10 FF 50 F1` battery | `[status, %]` |

---

## Tier 1 — getters (zero paper, zero risk; settle the PSDK "new commands" list)

Every one of these is a query. A reply = command exists on this firmware; silence = not
present (as with `EVersion`/`EName`). Record REPLY + hex for each.

| # | Command | PSDK name | Notes |
|---|---|---|---|
| 1.1 | `10 FF 33 00` | `EGetDeviceInfo` | unprobed |
| 1.2 | `10 FF 31 01` | WiFi status | unprobed |
| 1.3 | `10 FF 31 03` | WiFi name | unprobed |
| 1.4 | `10 FF 35 21` | `ENfcUID` | unprobed |
| 1.5 | `10 FF 35 12` | `ENfcPaper` | unprobed |
| 1.6 | `10 FF 50 F0` | temp/humidity | unprobed |
| 1.7 | `10 FF 20 00` | `EGetKey` | unprobed |
| 1.8 | `10 FF 74` | `EGetCmd` | unprobed |
| 1.9 | `1F B2 10` | `EBTType` get | unprobed |
| 1.10 | `10 FF 85` | `EGetPaperTypeQ3` | known ✅ returns `01` — re-read as baseline |

---

## Tier 2 — paper-type extrapolation (the main event; zero paper unless a set changes feed behaviour)

The job command is `10 FF 10 03 nn` (`EPaperType` / `setA40aPaperTypeNoCallback`). Only
**1–4** are documented (1 label, 2 tag, 3 folder, 4 tattoo). Sweep the undocumented range.

**Protocol per value:** send `10 FF 10 03 <nn>` → health check `10 FF 20 F0` → (optional)
`10 FF 85` to read back whether the paper type latched → record.

| # | Range | Known | Purpose |
|---|---|---|---|
| 2.1 | `10 FF 10 03 00` | — | is 0 a "no media"/default? |
| 2.2 | `10 FF 10 03 05..0F` | — | undocumented types (5-15): roll? fanfold alt? continuous? |
| 2.3 | `10 FF 10 03 01..04` | 1 label / 2 tag / 3 folder / 4 tattoo | re-confirm each with `10 FF 85` read-back |
| 2.4 | `10 FF 10 03 FF` | — | wildcard / "auto" |

**Generic paper type** `1F 80 p1 p2` (`doSetPaperType`) — the base-class path the A4 doesn't
normally use, but probe it:

| # | Range | Known | Purpose |
|---|---|---|---|
| 2.5 | `1F 80 01 <p2>` p2 = `0x00..0xFF` (sweep 0x20/0x21/0x40/0x50 + 0x00/0x01/0x10/0x80) | 0x20 tag / 0x21 circle / 0x40 tattoo / 0x50 black-tag | map p2 → media |

**Gap-stock** `10 FF 84 nn` (`EPaperTypeQ3` / `setLabelPaper`, D11s subclass — probably not
on the A4, but confirm rather than assume):

| # | Range | Known | Purpose |
|---|---|---|---|
| 2.6 | `10 FF 84 00` | D11s tag | does the A4 accept it? (health check tells) |
| 2.7 | `10 FF 84 02` | D11s normal | same |

---

## Tier 3 — sticker / label padding & gap (positioning, zero paper, moderate risk)

These control the *gap* between labels and the feed-to-gap behaviour — "sticker padding".
They don't print, but some could shift persistent calibration, so they come after paper types.

| # | Command | Name | Risk / note |
|---|---|---|---|
| 3.1 | `10 FF 05` | `EGapSensor` (read) | safe getter |
| 3.2 | `10 FF 06 00..FF` (sweep) | `ESetGapDac n` | setter — record reply/health |
| 3.3 | `1F 11 00..FF` (sweep) | `adjustPositionAuto n` (label auto-adjust) | positioning; known no-op alone |
| 3.4 | `1F 11 10 00 20` | `EBackPaperA` (back-feed variant) | unprobed |
| 3.5 | `1D 0C` | `printerPositionLuck` (position to next label) | known — no-op alone, re-confirm inside enable envelope |
| 3.6 | `1B 64 01/08/10` | `ELineRow` (feed n lines) | feed lines, needs enable envelope? |
| 3.7 | `1B 61 00/01/02` | `ELocation` (align L/C/R) | alignment — print-path to verify |

---

## Tier 4 — mode / width / misc silent commands (zero paper; re-confirm knowns + close gaps)

These are already known **silent** on the 6181 — run once to re-confirm and close them, not
to re-litigate:

| # | Command | Name | Known result |
|---|---|---|---|
| 4.1 | `10 FF 30 27 nn` (0..15) | `setPrinterMode` | ❌ silent (already swept) |
| 4.2 | `10 FF 15 lo hi` (1616/1648/1678/1700) | `printerSetWidth` | ❌ silent (already swept) |
| 4.3 | `10 FF BD 00/01/02` | `EEnableMode` / `EEnableGray` | unprobed — does it enable gray? |
| 4.4 | `10 FF 12 HH LL` (BE) | `setShutTimeLuck` | setter — verify reply + getter round-trip |
| 4.5 | `10 FF B0` / `10 FF B0 01 01` | `getTimeFormat` | known silent both forms |
| 4.6 | `1F 60 02 02` | `EChangeSpeedA` | unprobed |

---

## Tier 5 — print-path probes (costs ~2 mm each; low risk, confirms framing/actions)

These need actual ink to be meaningful. Use `--rows 16` and full-width 1648-dot rasters.

| # | Command | Name | Question |
|---|---|---|---|
| 5.1 | `1F 00` compressed framing (zlib minus first 2 B) | `EImageA` variant | does the "drop 2 bytes" framing print? |
| 5.2 | `1D 47 59 gg` | gray raster (GS G) | 4bpp gray on a 1-bit head? |
| 5.3 | `1B 40` | `EResetA` (ESC/POS init) | does init reset the job? |
| 5.4 | `1D 56 00` / `1D 56 42 01` | cut / feed+cut | A4 has no cutter — expect no-op |
| 5.5 | `10 FF 10 03 nn` (each of 2/3/4) + a 16-row raster | paper-type → ink behaviour | does tag/folder/tattoo change gap/feed? |

---

## Tier 6 — PROBLEMATIC (last, deliberate, with eyes on the printer)

Only run these after tiers 0–5 are clean, one at a time, with the health check both sides.

| # | Command | Name | Why problematic |
|---|---|---|---|
| 6.1 | `10 FF 14 02 y m d hh mm ss` | `ESetCurrentTime` | payload encoding **unverified** — could set a wrong clock; do not guess the encoding, record it as "needs decode" |
| 6.2 | `FC FF` cover-open **set** `FC FF 00 02 13 01 13` | `setCoverOpenDetection` | silent family, but a *setter* that could latch a sensor config |
| 6.3 | `FC FF 00 02 45 02 00 46` | `setPlatform` | platform ID set — unknown side effect |
| 6.4 | **`10 FF 03`** | `ELearnLabelGap` | **FAULTS the A4** — no reply ~10 s, async `ER3`, self-recovers. Label-only. Run **once, last**, only if the label-gap question is still worth the fault. |

> ⛔ **Never, under any circumstances**: a raster wider than 1648 dots (`1678`/`1700`/`1702`).
> It refuses credit and **locks up** (button/lid/USB dead, ~40 min self-recover). This is not
> a probe, it is the one known bricking input.

---

## Cross-device reference — which sibling is known for which command

When a command is silent on the 6181, the question is "who *is* it for?" Map for triage:

| Command | Known for | Source |
|---|---|---|
| `10 FF F1 03/45` enable/stop | `LuckP_D1X_`, `DP_L1S`, `DP_D1`, DingDang | `PROTOCOL-6181.md` class table |
| `10 FF FE 01/45` enable/stop | `AiYin*`, `AiYin4777`, `CRAFTS_CO_4777`, `Fichero6181` | class table |
| `10 FF 84 nn` paper (gap-stock) | **D11s** (`AiYinNormalDevice.setLabelPaper`) | 0xMH audit |
| `10 FF 10 03 nn` paper (A4) | **6181 A40a** | `Fichero6181` |
| `1F 80 p1 p2` paper (generic) | base class | Chiara audit |
| `1D 0C` / `1B 4A` feed | shared base | 0xMH audit |
| `10 FF 03` learn-gap | **label printers** (D11s-class), faults A4 | PSDK crosscheck |
| `10 FF 81 n` EBackLineDot | vendor PSDK, no-op on 6181 | PSDK crosscheck |
| `1B 4B n` ESC K rewind | **6181 firmware** (not in smali) | live 2026-12-29 |
| `1D 47 59 gg` gray raster | TiMini-Print dialect (unconfirmed on 6181) | COMMUNITY-TIMINI |
| `10 FF 30 11` EName | PeriPage A6 firmware (silent on 6181) | PSDK crosscheck |

---

## Deliverable / recording

Log the run into `sessions/RE-RUN-2026-12-29.md` with, per command: bytes, delay used, reply
hex, health-check result, and any paper advance observed. Update `PRINTER-COMMAND-DICTIONARY.md`
rows and `OPEN-QUESTIONS.md` statuses only for what this run actually settles.
