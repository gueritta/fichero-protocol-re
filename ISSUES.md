# Issues / open bugs

Tracked discrepancies and unresolved hardware questions. Each entry has a status, the
observed vs. expected behaviour, and the next step to close it. Cross-references to
`PROTOCOL-6181.md` and `OPEN-QUESTIONS.md` where relevant.

Status legend: `open` (unresolved) · `fixed` (code changed, unverified on hardware) ·
`verified` (closed by a hardware run).

---

## 1. Feed 80 dumps ~50 cm of paper instead of ~10 mm — `open` (bisected; mitigated by ESC K rewind)

**Observed (2026-12-22):** the Feed 80 button (enable → `1D 0C` → `1B 4A 50` → stop)
advanced **~50 cm** of paper. **Expected:** `1B 4A 50` = 80 dots @ 203 dpi ≈ 10 mm.

### Bisect 2026-12-29 (`probes/probe_feed80.py`) — the dump needs the COMBINATION

Each command sent **alone** on a fresh connection, operator confirmed paper each time:

| sent alone | paper moved? |
|---|---|
| `1D 0C` (position) | no |
| `1B 4A 50` (feed 80) | no |
| `10 FF FE 01` (enable) | no |
| `10 FF FE 01` → `1D 0C` → `1B 4A 50` → `10 FF FE 45` (the button sequence) | **yes, ~50 cm** |

⇒ No single command feeds by itself; the full sequence reproduces the dump. Most likely
`1D 0C` (printerPositionLuck) does a form-feed *once the job is enabled*, after which
`1B 4A 50` drives to the next page boundary. **To pin it:** run `enable → position` only
and `enable → feed` only (no stop) and watch which pair dumps. Costs paper (use the spool).

### Mitigation — ESC K rewind exists (`verified`)

The dump is recoverable from software: **`1B 4B <dots>` (ESC/POS ESC K, ~8 dots/mm)** in the
envelope `wakeup → enable → 1B 4B n → stop`. Verified 500/300/600 mm rewinds; over-rewind
recovers by feeding forward with `1B 4A <dots>`. `10 FF 81 n` / `1F 11 n` are no-ops.
See `PROTOCOL-6181.md` § "Reverse feed — `1B 4B <dots>`". Scripts: `probes/probe_rewind.py`,
`probes/probe_feedforward.py`.

---

<!-- append new issues above this line -->
