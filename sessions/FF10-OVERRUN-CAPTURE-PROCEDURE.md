# FF 10 overrun capture procedure — ISSUES.md §2 (live bench path)

> **Tested 2026-12-31 — NEGATIVE.** Three triggers were run on the bench 6181 (620 B
> getter burst; a single 1648×64 raster; a 3× raster blast, 39 592 B, no throttle, no
> credit wait) and **none produced `FF 10`**. The raster runs left the printer silent on
> the command channel until power-cycled. So the overrun path is not the `FF 10` trigger
> on the 6181. Result: `sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md`. This procedure is
> kept as the record of the test; the remaining leads are a *different* FF 10 condition
> (not raw overrun), listed in §6.

The four payload bytes of `FF 10 a b c d` remain undecoded (ISSUES.md §2). Static
analysis is exhausted: the D11 Pro image has no such frame, and the 6181/A4 firmware
image is **not obtainable** through the metaprint API (auth obtained and passed, but the
store serves no row — `FIRMWARE-RESEARCH.md` §7.1). The one remaining path was a **live
capture on the bench 6181** while forcing a receive-overrun, then correlating the four
bytes against bytes-sent. This doc is the procedure. Script:
`probes/probe_ff10_overrun.py`.

## 1. What we are trying to learn

Three mutually exclusive hypotheses for `a b c d`. Each has a distinguishable signature
when plotted against the number of bytes already sent:

| hypothesis | expected signature | how to confirm |
|---|---|---|
| dropped-byte counter | `a b c d` as a BE/LE u32 that increases monotonically across captures | send N bytes, overrun twice with two different N; counter tracks the dropped count |
| reason bitfield + count | a small reason value in `a` (or `a b`) with few bits set, `c d` a counter | vary the trigger (credit overflow vs raster overrun vs half-open condition) and watch which bit(s) change |
| constant + sequence | `a b` constant (report class), `c d` a short sequence number | constant prefix across different trigger types |

## 2. Conventions / safety (unchanged)

* **Raster width ≤ 1648 dots** — harder lock (~40 min) above it. The script hard-clamps.
* **300 ms** after every write; **1 s** after anything that moves the motor.
* **Health check `10 FF 20 F0`** before and after every probe; persistent silence ⇒ STOP.
* **`10 FF 03` is never sent** (faults the A4). **Bootloader types 3/4/6/7 are never
  touched** (can erase flash). This probe does not print in the default (`--dry-run`) mode.

## 3. Triggering the overrun (why the D11 Pro info applies)

From the D11 Pro reverse-engineering (`sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`), the
receive ring has a high-water producer (`0x0102fe9a`, occupancy > `0x4ccc`) that drops
bytes; on the D11 Pro that drop sets a RAM countdown `0x00020086 = 50` instead of a wire
frame. The 6181-class firmware exports the same event as `FF 10 …`. To reach high-water we
must inject more bytes than the firmware drains between two credit (`FF01`) windows.

Two trigger classes, in order of increasing confidence but increasing paper use:

1. **Credit-stress burst (zero paper, default).** Send a rapid stream of getters
   (`10 FF 70`, `10 FF 20 F1/F2`, `10 FF 20 F0`) back-to-back to overflow the receive ring
   between credit windows. May or may not produce `FF 10`; cheap to run, always safe.
2. **Raster job (moves paper, opt-in).** A `GS v 0` raster whose header is accepted
   out-of-band but whose body exceeds the in-band credit — the device drops the excess and
   reports `FF 10` while printing. The D11 Pro audit shows the raster path is where the
   overrun counter is actually exercised. Requires loaded paper + operator eyes.

## 4. Run steps (Mac, printer on + BLE reachable)

```bash
cd fichero-protocol-re   # (path: /Users/camille/Library/.../thermalprint_REA/fichero-protocol-re)

# 4a. Zero-paper credit stress (safe first pass)
~/fichero-venv/bin/python probes/probe_ff10_overrun.py --dry-run --rounds 40

# 4b. OPT-IN raster overrun (paper moves; width hard-clamped to 1648)
~/fichero-venv/bin/python probes/probe_ff10_overrun.py --raster --width 1648 --rows 64
```

`--raster` prompts for operator confirmation before sending. `--address` overrides BLE
discovery (default `AA4BF518-17EA-96E0-116C-9287F8B73C91`).

## 5. What to record and how to read it

The script logs every FF01 notification with the running `bytes-sent` counter and slices
out any `FF 10 …` window. For each capture record:

* `bytes-sent` at the moment the report was ingested (from the log),
* the four payload bytes `a b c d` (hex),
* the trigger class (burst vs raster) and its parameters.

Then build the correlation table — each row = one capture:

| run | trigger | bytes-sent at report | a b c d | notes |
|---|---|---|---|---|
| 1 | burst | … | `xx xx xx xx` | … |
| 2 | raster 1648×64 | … | `xx xx xx xx` | … |

**Decision rule:** if `a b c d` (as u32) tracks bytes-sent / overrun magnitude, it is a
dropped-byte counter; if it is bimodal across trigger classes, a reason bitfield; if `a b`
is constant and `c d` steps by 1, a class+sequence. Record the verdict in ISSUES.md §2 and
close it `verified` once a capture is on disk.

## 6. If no `FF 10` appears — RESULT (2026-12-31): none did

Do **not** widen the raster past 1648 or fuzz other frames to force it — both are unsafe.

What was tried and the outcome (`sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md`):

| run | trigger | bytes | `FF 10`? | after |
|---|---|---|---|---|
| 1 | dry-run burst (getters ×40) | 620 | no | ALIVE |
| 2 | single raster 1648×64 | 13 216 | no | silent → power-cycle |
| 3 | blast 3× 1648×64 (no throttle) | 39 592 | no | silent → power-cycle |

A real unthrottled overrun (39 KB) produced no `FF 10`; the raster runs leave the printer
silent on the command channel until reset. ⇒ the overrun path is **not** the `FF 10`
trigger on the 6181 — congestion is handled internally (like the D11 Pro's RAM countdown).

**Remaining leads for `FF 10` (not raw overrun):** a specific credit-window state, a
status-change event (fault / cover-open / …), or a full-job context not replicated here.
The firmware image that would name the producer is not obtainable (`FIRMWARE-RESEARCH.md`
§7.1). ISSUES §2 stays `open` with this negative recorded.

---

## 7. Alternate FF 10 hypotheses (after the overrun negative)

> **Desk analysis only — written 2026-12-31.** Nothing in this section has been run. No
> hardware was touched, no printer was connected, no code was changed. `ISSUES.md` §2 stays
> **`open`**. This section is additive: §1–§6 above remain the record of the tested-negative
> overrun path and are not rewritten.

### 7.1 What the static evidence already pins down

Read again for this pass: `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`,
`sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md`, `PROTOCOL-6181.md` (§ "Printer → host
notifications — `FB xx`", § "Flow control — credit protocol", § "Status query `10 FF 40`",
§ "Error reply — `FF nn` bitmask", § "`FB xx` — not in the SDK at all"),
`PRINTER-COMMAND-DICTIONARY.md` §9, `PROTOCOL-4777.md` § "Flow control",
`recovered/latest/verification/verify-fichero-protocol-re-claims.md` §5.

1. **The producer is A4/6181-class — but *base-class* A4/6181, not uniquely the 6181.**
   `BaseNormalDevice.isDiscardingDataReport([B)` is `len==6 && b[0]==0xFF && b[1]==0x10`
   (`verify-…-claims.md`:161) and `DISCARDING_MAX_MS = 0xEA60` (60 s) sits next to it.
   `PROTOCOL-4777.md` § Flow control puts the *same* report on the 4777 (`CRAFTS_CO_4777`
   extends `LuckP_D1` extends `BaseNormalDevice`, and cites the community
   `marffinn` packet `FF 10 xx xx xx xx` as an overrun packet). So the frame is
   **`BaseNormalDevice`-level** — the base class the 6181 inherits — not a 6181-only
   behaviour, and its name/reader are "discarding data", i.e. the printer is throwing
   incoming bytes away.
2. **The vendor app never reads `b[2..5]`** (no field map exists in the SDK) and
   `resetDiscardingDataState()` is called on **connect / disconnect only**
   (`V3/f.java:97`, `V3/a.java:108`) — not on print start, not on stop. ⇒ the only
   *observable* host-side effect of the frame is a 60 s latch that (per
   `PROTOCOL-6181.md` § Flow control note 3) makes **`PrinterStatusData.isDiscarding = 1`**
   on status queries, and `PrinterHelper.getStatusBeforePrint` refuses the job with code 7,
   *taking priority over every other status*. That latch is the strongest affirmative
   signal available without the payload bytes.
3. **The D11 Pro tells us the *shape* of the intended condition.** Its congestion path is a
   RAM countdown `0x00020086 = 0x32` (50) plus a hysteresis latch `0x00021070`
   (high-water `0x4ccc` ↔ low-water `0x3999`), never serialised. The 6181 did **not**
   emit `FF 10` under 620 B / 13 216 B / 39 592 B blasts (§6). A non-emission on this
   device is therefore weak evidence against a hypothesis: whatever the condition is, it is
   narrower than "the receive ring ever saw a lot of bytes".
4. **`FB xx` is the only live status channel on this unit**; there are **zero `0xFB`
   constants in the SDK** — the vendor app has no handler for `FB 00` / `FB 02`. `FB xx`
   observed values are only `00` and `02`, and `FB 00`/`FB 02` alternate ~1.5 s apart for
   the whole print. `10 FF 40` is **silent** on `V3.0.0_YC`. `FF nn` is the *other* report
   family (2 bytes, single-byte bitmask: `01→2`, `02→1`, `04→0`, `08→3`).
5. **`10 FF 03` (learn-gap) is a proven A4 detector, but it is forbidden by the safety
   rules** (async `ER3`, no reply ~10 s). It is listed as a candidate *condition* below and
   explicitly **not recommended**.
6. **Open, unfalsified, and unmentioned in the repo's existing FF 10 notes:** whether a
   receive-overflow produced by the *legitimate* credit path (grants arrive, sender keeps
   spending while the printer's consumer is stalled) behaves differently from the raw
   *RF-level* blasts of §6. §6 deliberately bypassed credit gating; the credit-gated path
   was never run to exhaustion with a **probe armed**. See §7.2 C2.

### 7.2 Candidate conditions, ranked by plausibility × safety

| # | candidate condition | static evidence for | evidence against | safety of testing | rank |
|---|---|---|---|---|---|
| **C2** | **Credit-window starvation**: the printer grants `01 NN` credit but the sender's budget still exhausts a receive buffer (credit accounting out of step with the consumer), i.e. the "discarding data" condition happens *inside* the documented credit protocol, not via RF bursts | `FF 10` = "head threw incoming bytes away"; the vendor's own sender keeps **1 credit in reserve** and aborts at a 30 s credit stall (`Z9/f.p = 0x14`, `PROTOCOL-6181.md` § Flow control) — a deliberate overflow-protection design; `FF 10` and the credit path are documented **together** in the same "Consequences for a standalone driver" block (`PROTOCOL-6181.md` notes 1–4); §6's triggers all **bypassed** credit (burst/blast), so this variant is untested | the credit path was measured healthy for a 1648×64 page (224 FF03 grants, min balance 1, no stall); the D11 Pro's own credit-ish congestion latch never serialises | **zero paper, no raster** — pure getter/ping traffic, credit-gated by construction | **1** |
| **C1** | **Fault / status-change event** (cover open, paper out, low battery, overheat) | `PrinterStatusData.isDiscarding = 1` and `getStatusBeforePrint` **code 7 = isDiscarding taking priority over lackElec / lackPaper / open / overheat** ⇒ isDiscarding is a *fault-class* state, not an overrun-only one; `AiYinUploadErrorCode` bitmask is the 2-byte sibling; the SDK's whole `FF` surface is a fault/error vocabulary | the 2-byte `FF nn` bitmask already carries faults (overheat/cover/paper/low-battery) — a 6-byte frame may be redundant; the fault bitmask reply is `10 FF 40`, **silent on this unit** | **safest** — operator removes the paper roll (or opens the cover) and nothing is sent | **2** |
| **C3** | **Specific status query** — a dedicated query whose *reply* is the 6-byte frame, or an unsolicited echo of it | `FF 10` + the 60 s latch are documented in the same flow-control block as the credit grants; the "discarding data" state is only meaningful if a status query can expose it (`isDiscarding = 1`); the 6-byte shape `a b c d` is exactly a (2-byte header, 4-byte field) status frame | no query byte has ever been tied to the frame; `10 FF 40` is silent, `FC FF` framed family is silent, `10 FF 15` width is silent; the documented `FF 10` path is unsolicited in every source | **safe** (getter-only), but **low information gain**: it can only succeed if C2 has already armed the latch | **3** |
| **C4** | **Another FB-class report value** — `FB xx` carries status and the 6-byte frame is a different class of the same push channel | `FB xx` is the *only* live status channel on this unit; the vendor app has **no** handler for it, so its value space is not constrained by the SDK; a fault/state push would naturally be unsolicited | `FB` is 2 bytes in every capture; `FB 00`/`FB 02` are already explained as idle/busy; the `FF 10` frame is documented as `FF`-led, not `FB`-led | **safe** — passive listen, change the confirmed condition and watch | **4** |
| **C5** | **The `10 FF 03` learn-gap fault path** (an operator-level fault the A4 answers with `ER3`) | the only A4-specific fault we have ever *seen* (async `ER3`, self-clears); `FF 10` is a fault-class frame (§7.2 C1) | the frame's documented meaning is "bytes discarded", and `ER3` is already *visible*; a fault report existing does not mean a *discard* report fires | ⛔ **NOT RECOMMENDED** — `10 FF 03` is a **hard safety rule violation** (faults the A4, async `ER3`, §2 rules); listed for completeness only | — |
| C6 | (REJECTED) bootloader / flash / reflash path, `10 FF 03`, or a >1648-dot raster | — | — | ⛔ forbidden | — |

**Rejected outright, listed so nobody re-proposes them:** bootloader types 3/4/6/7 (flash
erase), `10 FF 03` (A4 fault), any raster > 1648 dots (≈40 min lock-up), any frame whose
only justification is "fuzz the receive path again" (§6 already did that, negative).

### 7.3 Probe design 1 — **C2, credit-window starvation** (top-ranked; zero paper)

**Goal:** put the printer in the documented credit protocol *and* a running probe on both
notify characteristics, then drive the getter path **exactly as a correctly-gated sender
would** — with the added observation of whether FF01 ever carries `FF 10 …` — and then read
back the discarding latch with the status getter.

**Preconditions (all must hold, else do not start):**

* Mains/lithium sufficient: `10 FF 50 F1` → percent ≥ 50. If lower, stop (the receiver is
  allowed to prefer sleep over reporting).
* Pre-health: `10 FF 20 F0` → `FICHERO_6181` (any other answer or silence ⇒ STOP).
* Both notify CCCDs on (`FF01` and `FF03`); record which UUID delivers each frame.
* Printer idle (not mid-job). Paper loaded is *not* required (this probe sends no raster).

**Command sequence (per round r = 1..N; N and delay are the only knobs):**

```
 1. listen-only 2 s                 # capture the idle baseline: expect FF03 01 07 / 02 b9 00
 2. 10 FF 20 F0                     # model getter (4 B)   → FF01 ascii "FICHERO_6181"
 3. 10 FF 20 F1                     # version getter (4 B) → FF01 ascii "V3.0.0_YC"
 4. 10 FF 70                        # all-info (3 B)       → FF01 pipe-delimited
 5. 10 FF 50 F1                     # battery (4 B)        → FF01 [status, percent]
 6. 10 FF 13                        # shut-time (3 B)       → FF01 2 bytes BE
 7. 10 FF 11                        # density (3 B)         → FF01 <d> 0F 00 FF
 8. scan the FF01 log for FF 10 …   # the capture condition
 9. sleep 300 ms after every write  # §2 pacing, never 0 ms
10. repeat 2..7 with `--rounds N`   # N = 20 first; the observed credit drain is ~224
                                    #     grants per 660-chunk page → 20 rounds = 160 B of
                                    #     getter traffic, well inside the healthy window
```

Optional Phase B — **credit trace**: log every FF03 frame with a timestamp and the running
credit balance for each round, so the rounds where `credit` dips to 0 are identifiable; if
the FF01 stream stays clean across a credit-zero event, record that as an "internal
handling" data point (the D11 Pro's `0x00020086` behaviour).

**What to watch, and what an AFFIRMATIVE result looks like:**

* **W1 — `FF 10` on FF01, 6 bytes, `b[0]==0xFF && b[1]==0x10`.** Record the four payload
  bytes `a b c d` and the round / bytes-sent at the moment of ingestion. Immediate
  affirmative for ISSUES §2's *existence* question.
* **W2 — the 60 s discarding latch.** Within 60 s of any `FF 10` (or after the last round
  if none), re-issue the *recorded* status getters; an affirmative read of the latch is the
  only **host-observable** consequence the SDK actually implements (`isDiscarding = 1`,
  `PROTOCOL-6181.md` § Flow control note 3). Note: `10 FF 40` is **silent on this unit**
  (so the smali-derived `isDiscarding` bit is not directly readable here) and the
  `10 FF 70` 7th field is of unknown meaning and must **not** be read as density or as the
  latch (`PRINTER-COMMAND-DICTIONARY.md` §3 check note) — record which of `10 FF 40` /
  `10 FF 70` / `FB xx` answers at all, and record the byte values verbatim rather than
  decoding them optimistically.
* **W3 — `FB xx` behaviour across the credit-zero transition.** If C4 is right, values
  other than `00`/`02` appear exactly when the credit balance hits 0. Record the value and
  the credit at that instant.
* **W4 — the two report families are not conflated.** `FF nn` (2 bytes, n≠0) is the upload
  error bitmask and must stay a *separate* line in the capture table from `FF 10 a b c d`
  (6 bytes). Do not merge them (`PRINTER-COMMAND-DICTIONARY.md` §9 keeps them apart).

**Rollback / safety stop conditions (all of §2's rules remain in force):**

* **No raster, no print, no feed** ⇒ zero paper is expected. This is a getter-only probe.
* `10 FF 03` is **never** sent. Bootloader types 3/4/6/7 are **never** touched.
* 300 ms after every write; both notify CCCDs on before the first write.
* **Stop condition S1 (silence):** `10 FF 20 F0` ⇒ NO REPLY twice in a row (≈3 s apart) ⇒
  **STOP immediately**, do not send more commands, do **not** escalate to a raster/overrun
  variant to "retry" — per §6 the persistent-silence state is the known failure of the
  overrun path and is power-cycle-only.
* **Stop condition S2 (round limit):** `--rounds N` hard cap (N = 20 first pass); do not
  widen the loop to try to force an overrun — §3's burst/raster triggers already failed
  that way (§6).
* **Stop condition S3 (unexpected reply class):** an `FF nn` reply with an unknown bit or
  any value outside the documented mask → stop and record; do not continue to "decode it
  by brute force" in this probe.
* **Stop condition S4 (operator):** if the operator is not present, do not run Phase B.

### 7.4 Probe design 2 — **C1, fault / status-change event** (second-ranked; safest)

**Goal:** with the printer in a *changed physical state* (not a changed command stream),
watch whether the firmware emits the 6-byte report. Pure observation — **nothing is sent
except the health getter.**

**Preconditions:** printer awake and healthy; `10 FF 20 F0` → `FICHERO_6181`; FF01+FF03
CCCDs on; operator present and **told the whole plan in advance**.

**Procedure (operator action = the trigger, operator action = the recovery):**

| step | action | expect (baseline, § "Hardware verification 2026-12-22") |
|---|---|---|
| 0 | baseline 2 s listen; `10 FF 20 F0` | `FICHERO_6181`; FF01 idle, FF03 `01 03` (or `01 07` after connect) |
| 1 | **operator opens the cover** (or lifts the roll / empties the paper path — pick ONE documented fault, and say which) | watch FF01 for `FF 10 …` (6 B) and for `FF nn` (2 B) and for `FB xx` |
| 2 | `10 FF 40` (optional) and `10 FF 20 F0` (health) | `FICHERO_6181` liveness; `10 FF 40` may be **silent** on this unit — record which |
| 3 | **operator restores the cover / reloads the roll** | watch FF01 for a *second* `FF 10` (a clear / state-change report — the SDK's all-zero-payload reset semantics, `PROTOCOL-6181.md` note 3) |
| 4 | post-health `10 FF 20 F0` | `FICHERO_6181`; if silent ⇒ power-cycle |

The two-way test (open → fault frame, restore → clear frame) is the *sharper* version of
C1: if `FF 10 a b c d` appears only on the open and a *different* payload on the restore,
that maps the report to a **status transition** rather than to congestion — a result the
overrun path cannot produce.

**Affirmative result:** a 6-byte FF01 frame with `b[0]==0xFF && b[1]==0x10` observed in
step 1 or step 3, with the operator's action known exactly. Record the four payload bytes
and which action produced them.

**Rollback / safety stop conditions:**

* Opening the cover is a **documented, reversible, zero-cost** operator action — but it may
  abort the job state. Do this **only with the printer idle and no job in flight**; confirm
  the operator can physically restore it before starting.
* No raster, no feed, no width command; `10 FF 03` is never sent; bootloader types 3/4/6/7
  never touched; 300 ms after every write.
* **Stop condition S1 (silence)** as above — a NO REPLY to the health getter is a STOP, and
  a power-cycle is the only remedy (per §6, and the over-width lock-up is the known case).
* **Stop condition S5 (operator decline):** if the operator is unwilling to open the cover
  or reload paper, the probe cannot run — do not substitute a command-side fault (that
  would be `10 FF 03`, which is forbidden).
* **Stop condition S6:** if the cover-open test is *already known* to produce `FF 10` (any
  prior capture), do **not** repeat it — go straight to correlating payload bytes.

### 7.5 What would actually close ISSUES §2

* Either probe above yielding a **real `FF 10 a b c d` on the wire** (W1; and a latch
  reading W2 if the status getter answers) ⇒ the payload
  bytes are then correlatable: per `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md` §6, a
  monotonically increasing `a b c d` across captures ⇒ dropped-byte counter; a small
  enum/bit-set in `a` with `c d` a counter ⇒ reason bitfield; a constant `a b` + stepping
  `c d` ⇒ (class, sequence).
* If **both** probes are negative too, the conclusion is **not** "FF 10 has no trigger" —
  it is that the remaining artefact is the 6181/A4 firmware image (`FIRMWARE-RESEARCH.md`
  §7.1, not obtainable through the API) plus a full-job context (a real print with a
  mid-job fault) that this probe set does not replicate. ISSUES §2 would then be
  `open` with **two** tested negatives on the record: raw overrun (§6) and credit-window
  (§7.3), plus the fault/status probe (§7.4).
* **Do not** add a third overrun variant, a wider raster, a bootloader probe, or a
  `10 FF 03` call to "try once" — all four are excluded by the §2 rules, and none of them
  is what the static evidence now points at.

**Status of this section: desk analysis, unrun.** No probe was executed, no printer was
connected. Only this document was written (appended §7); `ISSUES.md`, `PROTOCOL-6181.md`,
the probe scripts and every other file are unchanged, and nothing was committed.

### 7.6 C2 result (2026-12-31)

**Ran §7.3 on the bench 6181 — NEGATIVE: no `FF 10` in 20 rounds.** Node
`core-1798182353567-92afc272e040454a9198d66a2980b059` (macos), printer
`FICHERO_6181_BLE` at `AA4BF518-17EA-96E0-116C-9287F8B73C91`, MTU 500 (device
announces 185 in `02 b9 00`). Script: `probes/probe_ff10_credit.py`
(`--rounds 20`, Phase B on, 168 s, zero paper — getter traffic only, no raster,
no feed, no `10 FF 03`, no bootloader lane). Both notify CCCDs on (FF01 replies,
FF03 credit/MTU) before the first write.

**Preconditions met.** Pre-health `10 FF 20 F0` → `FICHERO_6181`
(`46 49 43 48 45 52 4f 5f 36 31 38 31`); battery `10 FF 50 F1` → `00 5a` = 90 % ≥ 50.

**What ran.** 20 rounds × (2 s idle listen + `20 F0` / `20 F1` / `70` / `50 F1` /
`13` / `11` + health), 300 ms after every write. Idle baseline FF01 was silent every
round; every getter answered as documented (`FICHERO_6181`, `V3.0.0_YC`, the
pipe-delimited all-info line, `00 5a` / `00 59` battery, `00 00` shut-time,
`04 0f 00 ff` density). No `FF nn` (2-byte upload-error family) and no `FB xx` was
ever seen on FF01 or FF03.

| what | value |
|---|---|
| **W1 — `FF 10` on FF01 (6 B, `b[0]==0xFF && b[1]==0x10`)** | **0 captures** — none in 518 bytes sent / 20 rounds / 169 FF01 frames |
| **credit (FF03 `01 NN`)** | 49 grants, all `01 03` (first `01 07` at connect) → **balance only rose: 7 → 151**; the probe spent nothing (getters are not credit-gated). **Never dipped to 0** — so the §7.3 "credit-zero event" (and W3's `FB xx` at that instant) was never reached |
| MTU | `02 b9 00` → 185 |
| **W2 — `10 FF 40` (Phase B)** | FF01 `00` (one bare NUL, no bitfield) + FF03 `01 03` — i.e. no readable discarding bit; `10 FF 40` still answers only with `00` |
| **W2 — `10 FF 70`** | pipe-delimited all-info line verbatim: `FICHERO_6181\|98:52:11:00:28:E8\|98:52:11:00:28:E8\|V3.0.0_YC\|D4132W352613109\|90\|0` — 7th field `0`, **not** decoded as density or latch |
| post-health | ALIVE `FICHERO_6181` (no power-cycle needed) |
| stop conditions | none fired (no S1 silence, no S3 undocumented `FF nn`) |

**Read.** Credit-window starvation as designed here cannot be driven to a zero-credit
event *with getter traffic*: the printer grants `01 03` per getter round and the
sender only spends credit when streaming a raster — the getter path is not
credit-gated at all, so the "sender budget exhausts a buffer inside the credit
protocol" condition of C2 was never reached. The one thing C2 needed the probe to do
(knock the balance to 0 while armed) did not happen, so this is a **negative for the
getter variant of C2 only**, not a refutation of C2 in general (a credit-gated raster
stream would be required — §7.3 rules that out for this probe; §6 already showed raw
raster blasts go silent without `FF 10`).

**Verdict: C2 (credit-window starvation, getter path) — refuted/undetermined.**
No `FF 10` ✗, no latch read ✗, credit never approached zero. ISSUES.md §2 stays
`open`; no ISSUES edit was made (per the ownership rule, only on a capture).
Remaining leads unchanged from §7.5: the firmware image, or a full-job context.

### 7.7 C1 result (2026-12-31) — cover-open fault, NEGATIVE on FF 10

**Ran §7.4 on the bench 6181 — NEGATIVE: no `FF 10 a b c d` on the cover-open
transition.** Script `probes/probe_ff10_c1.py --event cover-open --read-status`;
record in `sessions/FF10-C1-COVER-OPEN-2026-12-31.md`.

Pure observation (nothing sent but `10 FF 20 F0` and, once, `10 FF 40`); operator opened
then closed the cover on cue. Printer stayed healthy end-to-end (`FICHERO_6181` on pre /
baseline / fault-state / post health; no power-cycle needed).

| phase | observed | `FF 10`? |
|---|---|---|
| connect | FF03 `01 07` / `02 b9 00` / `01 03` | — |
| baseline | `FICHERO_6181` | — |
| **cover open** | **FF01 `06`** (one bare status byte) + FF03 `01 03` | **none** |
| `10 FF 40` | FF01 `06` (single byte) | — |
| restore | `FICHERO_6181` | **none** |

**Two incidental findings:**

1. The cover-open transition emits a bare **`FF01 06`** — a 1-byte status notification,
   not the 6-byte `FF 10 …` and not a 2-byte `FF nn`. So the printer *does* signal a
   status change, just not via the "discarding data" frame.
2. **`10 FF 40` answered `06`** here, whereas the C2 Phase B probe (§7.6) saw a bare `00`
   from the same getter. `10 FF 40` is therefore **not** fixed-silent: it returned `00`
   during idle getter traffic and `06` during an observed cover-open — a live status/state
   byte rather than a no-op.

**Verdict: C1 (fault/status-change), cover-open variant — refuted as the `FF 10`
trigger.** The device notifies a status change (bare `0x06`) but does not emit
`FF 10 a b c d` on it. Left untested in C1: the `paper-out` transition (other `--event`),
and a fault during an in-flight job (the full-job context §7.5 names as the remaining
artefact).
