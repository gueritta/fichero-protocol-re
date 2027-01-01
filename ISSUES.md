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

### T3 follow-up (2026-12-31) — negative re-confirmed + tightened; still `open`

Re-ran the full image analysis (sha256 re-verified `ddbeaec7…9cbb1`)
(`sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`). **Verdict unchanged — no decode is possible
from this image.** New / tightened evidence:

- the sole `FF xx` reporter `0x01028784` re-read instruction-by-instruction: its **only two**
  callers of the frame sender `0x01024134` are at `0x010287ae` / `0x010287c2`, both with
  **length 2** (`movs r1,#2`), template word `0x000000ff` at `0x01034c90`; the state byte
  is `buf[1]`, so a wire `FF 10` would need the state byte = `0x10`, which the setter
  `0x01028610` never receives (13 callers pass only `0,1,3,4,5,6,9,0xb,0xff`);
- **no 6-byte `FF`-led frame exists**: the only `strb` site with both `movs #0xff` and
  `movs #0x10` in its window is `0x0102f4c2`, and its block
  (`0x0102f494…0x0102f52a`) builds an **`1B 10`** frame (first byte `0x1b` at
  `0x0102f4ae`, `0x10` at `0x0102f4b2`) — an ESC frame, not `FF 10`;
- the 4 size-6 `memcpy`/`memset` sites (`0x01022cfa`, `0x01022d06`, `0x01022d16`,
  `0x01022d7a`) copy 6-byte blocks out of RAM for status/identity replies, never from an
  `0xff` constant; the only 6-byte frame builders in the image are `01 xx`-led
  (`0x01022150`, `0x010221bc`, `0x010220b8`);
- D11 Pro's own overrun signal is the RAM countdown `0x00020086 = 0x32` (written
  `0x0102fed2` / `0x0102ff12`, read `0x0102b4cc`, `0x0102df96`) plus the hysteresis latch
  `0x00021070` (set `0x0102faa4`, cleared `0x0102fab8`, read only by `0x0102fa26`) — no
  wire frame carries it;
- **vendor SDK gives no field map**: `BaseNormalDevice.isDiscardingDataReport` tests only
  `len==6 && b[0]==0xFF && b[1]==0x10`; `AiYinA4Device` / `Fichero6181` never read
  `b[2..5]`; the only payload the SDK does parse is the **2-byte** `FF xx` upload error
  code (`AiYinUploadErrorCode`, a single-byte bitmask). `resetDiscardingDataState()` is
  called on connect/disconnect only (`recovered/.../V3/f.java:97`, `V3/a.java:108`).

**W3 result (2027-01-01) — 4th negative: `FF 10` is not emitted on a fault fired mid-job.**
Cover opened during an in-flight 1648×64 raster (paused at 330/660 chunks, 6 629 B written,
credit-gated): FF01 carried only the 2-byte **`FF 06`** on cover-open and **`FF 00`** on
cover-close — the `FF <state>` family, no 6-byte `FF 10 a b c d` (0 hits, both runs). The
raster resumed after the fault to 660/660, `AA` on stop, health `FICHERO_6181` ALIVE at every
phase (no power-cycle, no stall). So the 6181 does report a mid-job cover fault, but on the
2-byte `FF xx` line, not the 6-byte frame (`sessions/FF10-MIDJOB-2027-01-01.md`,
`probes/probe_ff10_midjob.py`). ISSUE stays **open** — still no `FF 10` frame to decode.

**To close (unchanged, now precisely named):** (a) obtain + disassemble a 6181/A4 firmware
image (find its `FF 10` reporter the way `0x01028784` was traced here, then read the writes
to offsets 2–5), or (b) capture real `FF 10` payloads on the 6181 while forcing an overrun and
correlate the 4 bytes against bytes-sent. A 6181 `.bin` is currently **not obtainable**
(answer: **no**): the contract is fully recovered —
`POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` (the live host; `cprint-api`
404s the route, `coreprint-api-stg` is a separate realm), seven-key JSON body, response
`VersionBean.link`, no sign/nonce — and the auth gate has since been **passed**: a real
account token was obtained and the authenticated call returns `200 {"err":0}` with **no
`data`** for every model (incl. nonsense `unknown-model-xyz`), so the store serves no 6181
row to this account class (`sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md`
§12.5–§12.11). The remaining routes are writes or account-bound — a privileged account, a
factory/after-sales endpoint, or an official vendor distribution channel — so (b) is the
practical path. API-side close-out (2027-01-01): the server's own `access.backend` registry
(221 entries) lists only the same three firmware routes — no hidden/admin route — and the
untried leads are listed in `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §3.
Checked this pass: none of the three on-disk APKs
(`com.aiyin.metaprint`, `com.aiyin.corecreate`, `com.ayprint.fyhd`) ship the
`com.luckprinter.sdk_new` layer, and `recovered/` holds only 18 SDK `.java` files (no
`BaseNormalDevice.java`), so no payload consumer exists on disk either.

### Live overrun capture on the bench 6181 (2026-12-31) — tested NEGATIVE

Tried path (b): force a receive-overrun on the 6181 and capture the `FF 10` report
(`probes/probe_ff10_overrun.py`; record in `sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md`).
Three triggers, **none produced `FF 10`**:

| run | trigger | bytes | `FF 10`? | after |
|---|---|---|---|---|
| 1 | dry-run getter burst ×40 | 620 | no | ALIVE |
| 2 | single raster 1648×64 | 13 216 | no | **silent** → power-cycle |
| 3 | blast 3× 1648×64, no throttle | 39 592 | no | **silent** → power-cycle |

A real unthrottled overrun (39 KB in one burst) still emitted no `FF 10`. The raster runs
also leave the printer silent on the command channel (advertising, no reply to
`10 FF 20 F0`) until it is power-cycled — i.e. the congestion looks handled **internally**
(like the D11 Pro's RAM countdown `0x00020086 = 0x32`, never serialised).

⇒ the overrun path is **not** the `FF 10` trigger on the 6181. Remaining leads are a
different condition — a specific credit-window state, a status-change event (fault /
cover-open / …), or a full-job context — or the obstructed firmware image
(`FIRMWARE-RESEARCH.md` §7.1). **Status stays `open`**, now with a tested negative on the
overrun path.

### Credit-window + fault/status-change paths tested NEGATIVE (2026-12-31)

The two remaining non-firmware leads were each probed and came back negative for
`FF 10 a b c d`:

- **C2 — credit-window starvation** (`probes/probe_ff10_credit.py`, §7.3 record
  `sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md` §7.6): 20 getter rounds, credit balance
  only rose (7→151, never approached 0 — getters aren't credit-gated), no `FF 10`. The
  condition C2 needed (drive the balance to 0 while armed) was never reached; this is a
  negative for the *getter* variant only.
- **C1 — fault / status-change** (`probes/probe_ff10_c1.py --event cover-open`, §7.4
  record `sessions/FF10-C1-COVER-OPEN-2026-12-31.md`): the cover-open transition
  emitted a bare `FF01 06` status byte (and `10 FF 40` answered `06`, vs a bare `00`
  during idle getters) — the device signals the change, but **not** via the 6-byte
  `FF 10 …` frame.

Per §7.5 of the procedure: with raw overrun (§6), credit-window (C2) and cover-open fault
(C1) all tested and all negative, the remaining artefact is the **unobtainable firmware
image** plus a **full-job context** (a real print with a mid-job fault) that none of these
probes replicate. **Status stays `open`** with three tested negatives on record. The only
recourse for a positive is (a) a privileged-account / factory-firmware route to a 6181/A4
`.bin` (§7.1), or (b) a fault fired *during* an actual print job — neither is reachable
from the current bench/hardware posture.

---
