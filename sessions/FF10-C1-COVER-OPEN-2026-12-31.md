# FF 10 C1 fault/status-change listener — live bench run (2026-12-31)

Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`.
Printer: `FICHERO_6181_BLE` at `AA4BF518-17EA-96E0-116C-9287F8B73C91`, MTU 500
(device announces 185 in `02 b9 00`).
Script: `probes/probe_ff10_c1.py --event cover-open --read-status`
(implements §7.4 of `FF10-OVERRUN-CAPTURE-PROCEDURE.md`).

## Result — NEGATIVE for `FF 10 a b c d`

Pure observation (nothing sent but the health getter `10 FF 20 F0` and, once, the
status getter `10 FF 40`). Operator present; cover opened then closed on cue.
Printer stayed **healthy and responsive the whole run** — every health check
(pre / baseline / fault-state / post) answered `FICHERO_6181`; no power-cycle needed.

| phase | FF01 / FF03 observed | `FF 10 a b c d`? |
|---|---|---|
| connect | FF03 `01 07`, `02 b9 00`, `01 03` (credit/MTU) | — |
| baseline | `FICHERO_6181` (health) | — |
| **cover open (fault)** | **FF01 `06`** (one bare status byte) + FF03 `01 03` | **none** |
| status `10 FF 40` | FF01 `06` (single byte) | — |
| restore (cover closed) | `FICHERO_6181` (health) | **none** |
| post | `FICHERO_6181` ALIVE | **none** |

## Two incidental observations (not the target, but new evidence)

1. **The cover-open transition emits a bare `FF01 06`** — a 1-byte status byte, not a
   6-byte `FF 10 …`, and not a 2-byte `FF nn` upload-error frame. This is a *status
   notification*, observed only at the physical state change.
2. **`10 FF 40` returned `06`** this run — it was previously recorded as silent on this
   unit (and in `probe_ff10_credit.py` Phase B it returned a bare `00`). So the status
   getter is **not** uniformly silent: it returned `00` during the C2 getter probe and
   `06` during an observed cover-open. The byte appears to reflect a live status/state
   nibble rather than a fixed no-op.

## Interpretation

C1 as specified (a fault/status transition causes the 6-byte `FF 10 a b c d` report) is
**negative for the cover-open transition**: the printer does notify a status change (bare
`0x06`), but it does **not** emit the `FF 10 …` "discarding data" frame on that fault.

Left untested in C1: the `paper-out` transition (the other `--event`), and a fault during
an in-flight job (the full-job context §7.5 already flags as the remaining artefact).
