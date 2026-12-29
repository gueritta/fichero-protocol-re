# Issues / open bugs

Tracked discrepancies and unresolved hardware questions. Each entry has a status, the
observed vs. expected behaviour, and the next step to close it. Cross-references to
`PROTOCOL-6181.md` and `OPEN-QUESTIONS.md` where relevant.

Status legend: `open` (unresolved) · `fixed` (code changed, unverified on hardware) ·
`verified` (closed by a hardware run).

---

## 1. Feed 80 dumps ~50 cm of paper instead of ~10 mm — `verified` (root cause: `enable → position`; mitigated by ESC K rewind)

**Observed (2026-12-22):** the Feed 80 button (enable → `1D 0C` → `1B 4A 50` → stop)
advanced **~50 cm** of paper. **Expected:** `1B 4A 50` = 80 dots @ 203 dpi ≈ 10 mm.

### Bisect 2026-12-29 — root cause pinned: `enable → position` alone dumps paper

Each command **alone** does nothing, but **enabling first unlocks `1D 0C` as a form-feed**:

| sent | paper moved? |
|---|---|
| `1D 0C` (position) alone | no |
| `1B 4A 50` (feed 80) alone | no |
| `10 FF FE 01` (enable) alone | no |
| **`10 FF FE 01` → `1D 0C` (enable → position, nothing else)** | **yes — feeds** (operator confirmed the motor) |
| `10 FF FE 01` → `1B 4A 50` (enable → feed, nothing else) | no FF01 reply; paper-move not separately confirmed |
| `10 FF FE 01` → `1D 0C` → `1B 4A 50` → `10 FF FE 45` (full button sequence) | **yes, ~50 cm** |

⇒ **Root cause: `1D 0C` (`printerPositionLuck` / position) performs a form-feed once the
job is enabled.** The `1B 4A 50` feed (80 dots) is *not* the dumper — the ~50 cm comes
from `enable → position`; the trailing `feed → stop` are bystanders on that path.
Evidence: `probes/probe_pair_bisect.py` sub-pair A (`enable → position`, fresh connection,
health `FICHERO_6181` ALIVE pre/post, no FF01 reply during the pair) reproduced the feed
with the operator watching; full record in `sessions/BISECT-FEED80-2026-12-29.md` RUN 2.

### Mitigation — ESC K rewind exists (`verified`)

The dump is recoverable from software: **`1B 4B <dots>` (ESC/POS ESC K, ~8 dots/mm)** in the
envelope `wakeup → enable → 1B 4B n → stop`. Verified 500/300/600 mm rewinds; over-rewind
recovers by feeding forward with `1B 4A <dots>`. `10 FF 81 n` / `1F 11 n` are no-ops.
See `PROTOCOL-6181.md` § "Reverse feed — `1B 4B <dots>`". Scripts: `probes/probe_rewind.py`,
`probes/probe_feedforward.py`.

---

## 2. FF 10 discarding-data payload semantics unresolved (D11 Pro audit limitation) — `open` (T3: D11 Pro image has no such frame)

**Observed:** the printer's 6-byte `FF 10 a b c d` overrun report latches
`markDiscardingData()` for 60 s on a non-zero payload and resets it on an all-zero one
(`PROTOCOL-6181.md` "Consequences for a standalone driver"; `PRINTER-COMMAND-DICTIONARY.md`
"Discarding data" row).

**Unresolved:** what the four payload bytes actually encode (dropped-byte count? reason
code?) is not established. The D11 Pro image audit lists it among its limitations —
"FF 10 discarding-data payload semantics remain unresolved"
(`ref-aiyin-d11pro-2.3.4-firmware-audit.json`) — and the 6181 path has not been probed
for it.

**T3 result (2026-12-29) — cannot decode from the D11 Pro image; the image has no such
frame.** Static disassembly of `NN0000007_D11Pro_V2.3.4` (Capstone 5.0.7, base
`0x01020000`; full evidence in `sessions/FF10-SEMANTICS-2026-12-29.md`) shows the
D11 Pro emits only a **2-byte** `FF <state>` change report, never a 6-byte `FF 10 …`:

- the sole `FF xx` reporter is `0x01028784`: it loads the 4-byte template `ff 00 00 00`
  at `0x01034c90`, substitutes byte 1 with a state byte, and sends **length 2** through
  `0x01024134` (r1=2, r2=0x10 or 0x80 by transport `0x00020f69`);
- the state values ever passed to the setter `0x01028610` are 0/1/3/5/6/9/0xb/0xff —
  **0x10 is never one of them**, so `FF 10` is not reachable in this image;
- no `ff 10` byte pair exists in the data region, and all 32 code-side hits are
  `bl …; pop {…,pc}` epilogues, not constants; no `movs #0xff; strb; movs #0x10`
  write sequence exists anywhere in the image.

The congestion path that was expected to be the source of `FF 10` is a purely
internal latch: `0x00021070` is set at `0x0102faa4` (low-water, occupancy < 0x3999 in
the `0x01023200` consumer) and cleared at `0x0102fab8` (high-water > 0x4ccc in the
`0x0102fe58` producer, which then drops the byte and returns 1; occupancy 0x5fc0
returns 2). Its only reader is `0x0102fa26` inside `0x0102fa18`, which drains a
0x41-byte deferred-reply queue at `0x0002d300` through `0x0102fda8` — it never
serialises the latch into a frame.

**Conclusion:** the 6-byte `FF 10 a b c d` overrun report belongs to the AiYin A4 /
`Fichero6181` firmware family, whose image we do not have. The payload bytes stay
**undecoded from this image**.

**To close:** (a) obtain + disassemble a 6181/A4 firmware image (find its `FF 10`
reporter the way `0x01028784` was traced here), or (b) capture real `FF 10` payloads on
the 6181 while forcing an overrun and correlate the payload against bytes-sent.

---
