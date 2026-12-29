# Issues / open bugs

Tracked discrepancies and unresolved hardware questions. Each entry has a status, the
observed vs. expected behaviour, and the next step to close it. Cross-references to
`PROTOCOL-6181.md` and `OPEN-QUESTIONS.md` where relevant.

Status legend: `open` (unresolved) · `fixed` (code changed, unverified on hardware) ·
`verified` (closed by a hardware run).

---

## 1. Feed 80 dumps ~50 cm of paper instead of ~10 mm — `open` (bisected 2026-12-29; **mitigated**: ESC K rewind exists)

**Observed (2026-12-22):** tapping the Feed 80 button advanced **~50 cm** of paper.
**Expected:** `1B 4A 50` = 80 dots @ 203 dpi ≈ **10 mm (1 cm)**.

> **Mitigation 2026-12-29:** the dump is now recoverable — the 6181 has a working rewind,
> **ESC/POS ESC K `1B 4B <dots>`** (~8 dots/mm, in the session envelope; see
> `PROTOCOL-6181.md` § "Reverse feed — `1B 4B <dots>`"). Verified: 500/300/600 mm rewinds
> all worked, and over-rewind recovers by feeding forward with `1B 4A <dots>`. So a dumped
> Feed-80 can be rolled back from software instead of by hand. The **bug itself** (why the
> feed sequence dumps) is still open; the root cause is a follow-up below.

### Bisect 2026-12-29 (`probe_feed80.py`) — the dump needs the COMBINATION, no single byte does it

Each command sent **alone** on a fresh connection, operator confirmed paper each time:

| sent alone | paper moved? |
|---|---|
| `1D 0C` (position) | **no** |
| `1B 4A 50` (feed 80) | **no** |
| `10 FF FE 01` (enable) | **no** |
| `10 FF FE 01` → `1D 0C` → `1B 4A 50` → `10 FF FE 45` (the button sequence) | **YES, ~50 cm** |

⇒ **No single command feeds by itself; the full enable→position→feed→stop sequence
reproduces the ~50 cm dump.** So hypotheses 1 (`0x50` is a form-feed) and 3 (enable
feeds) are **not** true in isolation, and hypothesis 2 (`1D 0C` alone is a form-feed)
is **excluded**. The dump is triggered by the *interaction* — most likely `1D 0C`
(printerPositionLuck) doing a form-feed *once the job is enabled*, after which the
`1B 4A 50` feed drives to the next page boundary (hypothesis 2's mechanism, but gated on
the enable). Next probe to pin it: `enable → position` only (no feed/stop), and
`enable → feed` only (no position), to see which pair is sufficient.

**Software rewind DOES exist — `1B 4B <dots>` (ESC K) — 2026-12-29 (corrects the earlier "no rewind" note).**
After the dump, `10 FF 81` (EBackLineDot) and `1F 11 nn` were tried and were **no-ops**. But
**`1B 4B <dots>` (ESC/POS ESC K, ~8 dots/mm @ 203 dpi) works** — in the session envelope:

```
00 x12 (wakeup) -> 10 FF FE 01 (enable) -> 1B 4B <dots> -> 10 FF FE 45 (stop)
```

Verified live: `1B 4B ff` (255 dots ≈ 32 mm) visibly rewound; then `16 x 1B 4B` = 500 mm,
300 mm, 600 mm rewinds all worked. Forward recovery also works: `1B 4A <dots>` in the same
envelope (`1B 4A 50` = 80 dots ≈ 10 mm — note a *bare* `1B 4A 50` does nothing, the envelope
is required, which is the same "needs the enable" behaviour as the dump). Over-rewind is
**recoverable** by feeding forward. Scripts: `probe_rewind.py`, `probe_feedforward.py`.
(After a long rewind the printer can be busy for a few seconds — a liveness check run
immediately gave partial NO REPLY, then all 10 answered after a pause; not a fault.)

**Side note — the 50 cm dump came out with the feed sequence in the *Studio app*, not
`ble-web`:** this bisect used the raw bytes over bleak; it does not reproduce the app's
behaviour difference. The fix targets the app's Feed button sequence.

### What the button now sends (fixed in `732b399`)

```
10 FF FE 01   enablePrinterLuck
1D 0C         printerPositionLuck
1B 4A 50      printLineDotsLuck(0x50)  — 80 dots
10 FF FE 45   stopPrintJobLuck
```

The button previously sent a bare `1B 4A 50` (which appeared to do nothing); the full
enable→position→feed→stop sequence now *does* advance paper, but the amount is ~50× larger
than the operatand implies.

### Hypotheses (~2026-12-22, superseded by the 2026-12-29 bisect above)

> Kept for the reasoning trail. The bisect showed no single byte feeds; the dump needs the
> full enable→position→feed→stop sequence.

The `0x50` operand is **not being interpreted as an 80-dot feed** on this device. In order
of likelihood:

1. `0x50` is not a dot count on the AiYin lane — it may be a *line/step* count or a *mode*
   selector where `0x50` triggers a full form-feed (top of next page), not 80 dots.
   The name `printLineDotsLuck` is the app developer's intent, not the firmware's semantics.
2. `1D 0C` (the position command) is a form-feed trigger in disguise — it has **no
   operand**, and may reset to a page boundary, after which the subsequent feed drives to the
   next form-length.
3. The enable is causing a re-home/continuous-feed on the 6181.

### Next step — differential probe (bisect which byte causes the 50 cm)

> **Run 2026-12-29 (`probe_feed80.py`)** — see the bisect table above. Result: no single
> byte feeds; the full sequence dumps. Items 1–4 below were the original plan; item 1
> (bare `1B 4A 50`) and item 3 (bare `1D 0C`) both did nothing, item 4 (enable alone) did
> nothing, and the whole sequence did.

Send each variant and measure the actual output:

1. Bare `1B 4A 50` (no enable/position prefix) — does it still dump ~50 cm, or does it now
   respect 80 dots?
2. Bare `1B 4A 01` and `1B 4A 0A` (1 and 10 dots) — does the operatand scale *at all*?
3. Bare `1D 0C` — does the position command alone advance paper?
4. `enable` alone — does `10 FF FE 01` by itself cause a feed?

**Risk:** if the operatand is ignored and `0x50` always form-feeds, then probing `01`/`0A`
may also dump ~50 cm each. Do this with the paper spool, not a single sheet.

---

<!-- append new issues above this line -->
