# Issues / open bugs

Tracked discrepancies and unresolved hardware questions. Each entry has a status, the
observed vs. expected behaviour, and the next step to close it. Cross-references to
`PROTOCOL-6181.md` and `OPEN-QUESTIONS.md` where relevant.

Status legend: `open` (unresolved) · `fixed` (code changed, unverified on hardware) ·
`verified` (closed by a hardware run).

---

## 1. Feed 80 dumps >50 cm of paper instead of ~10 mm — `open`

**Observed (2026-12-22):** tapping the Feed 80 button advanced **>50 cm** of paper.
**Expected:** `1B 4A 50` = 80 dots @ 203 dpi ≈ **10 mm (1 cm)**.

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

### Hypotheses (unchosen)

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
