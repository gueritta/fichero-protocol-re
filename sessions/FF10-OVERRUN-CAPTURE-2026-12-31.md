# FF 10 overrun capture — live bench runs (2026-12-31)

Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`.
Printer: `FICHERO_6181_BLE` at `AA4BF518-17EA-96E0-116C-9287F8B73C91`, MTU 500.
Tool: `probes/probe_ff10_overrun.py` (per `sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md`).

Goal: force a receive-overrun on the 6181 and capture the unsolicited 6-byte
`FF 10 a b c d` report, to decode its four payload bytes (ISSUES.md §2).

## Result — NEGATIVE across every trigger

| run | trigger | bytes sent | `FF 10` captured? | post-run health |
|---|---|---|---|---|
| 1 | dry-run burst — getters ×40 | 620 | **no** | ALIVE (`FICHERO_6181`) |
| 2 | single raster 1648×64, GS v 0 | 13 216 | **no** | **NO REPLY** → silent until reset |
| 3 | blast — 3 × 1648×64 back-to-back, no delay, no credit wait | 39 592 | **no** | **NO REPLY** → silent until reset |

Every run passed the pre-health (`10 FF 20 F0` → `FICHERO_6181`). Rows 2 and 3 left the
printer **silent on the command channel** (still advertising on BLE, but no reply to
`10 FF 20 F0`) and it did **not** recover on its own (an 8 s wait then a fresh connect still
got nothing) — each needed a power-cycle to restore. After reset the health check returns
`FICHERO_6181` again.

## What this establishes

- **The overrun was real.** Run 3 sent 39 592 bytes in one burst, no throttle and no credit
  wait — far past the Credit window the getter paths drain. The device did not emit
  `FF 10`; it went silent instead.
- **The RF path is not the trigger for `FF 10`.** So the earlier hypothesis ("force an
  overrun → capture the `FF 10` frame") is a tested negative on the 6181, not merely
  untested.
- **Congestion appears to be handled internally** (like the D11 Pro's RAM countdown
  `0x00020086 = 0x32`, which is never serialised — `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`
  §2/§4). The 6181's silent-after-raster behaviour is consistent with an internal latch
  that leaves the command channel unreachable until reset.

## Side effect worth flagging (hazard for re-runs)

A raster that exceeds the credit window leaves the 6181 **unresponsive until power-cycle**
(advertising, no replies). The probe's post-health check surfaces this (`NO REPLY`), and
under the "persistent silence ⇒ STOP" safety rule you must not keep writing after that —
power-cycle instead. This is now noted in the probe header / procedure.

## Remaining candidate triggers for `FF 10` (not the overrun)

If the frame is ever to be seen, it would come from a *different* condition than raw
receive overflow — e.g. a specific credit-window state, a status-change event (fault,
cover-open, …), or a full-job context not replicated here. The firmware image that would
name the producer is **not obtainable** (FIRMWARE-RESEARCH.md §7.1).

**Verdict: `FF 10 a b c d` stays undecoded; the live-overrun path is a documented negative
on the 6181.** ISSUES.md §2 was updated to record this.
