# Bench session A — PSDK-leftover sweep + `10 FF 40` status re-pin (2027-01-01)

**ZERO PAPER.** No raster, no feed, no rewind, no cut, nothing that moves the motor.
Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059` (current node, verified
`reachable=true canExecute=true`).
Printer: `FICHERO_6181_BLE` @ `AA4BF518-17EA-96E0-116C-9287F8B73C91`, firmware `V3.0.0_YC`.
Stack: `~/fichero-venv/bin/python` (bleak 3.1.0).
Harness: `probes/probe_psdk_leftovers.py` (new, this session) — one BLE connection,
300 ms after every write, `10 FF 20 F0` health check after **every** probe (1 retry after
3 s on silence, then abort), hard refuses `10 FF 03` / `1F B2 11` / `1F 90 01` in code.

## Status of this run

**BLOCKED AT THE DOOR — the printer is not on the air.**

| time | action | result |
|---|---|---|
| 04:20 | `probes/probe_alive.py` (liveness, known-good set) | `BleakDeviceNotFoundError: Device with address AA4BF518-… was not found` |
| 04:21 | `BleakScanner.discover(timeout=10, return_adv=True)` | 7 BLE devices in range, **no FICHERO_6181_BLE** (only `TY` ×3, Bose Color II, ACTON II, 2 unnamed) |
| 04:21 | continuous scan, `detection_callback`, 25 s | `FICHERO hits: []` |
| 04:21 | `system_profiler SPBluetoothDataType` | controller On, 6 paired items, **printer not paired/not present** |

No BLE connection was ever established this session, **so zero command bytes were sent** —
not one probe, not one health check. Nothing to power-cycle: the unit is simply off (or
out of range), most likely the documented **20 min auto-shut timer** (`10 FF 13` → `00 14`)
having expired since the 2026-12-31 C1 run.

Per the session rules (`persistent silence = STOP and report — do not keep probing`) the
sweep was **not** retried in a loop. Awaiting: operator powers the printer on (power button,
or USB-C power) with the cover closed and the same BLE address in range.

## Results table — PENDING (to be filled by the on-air run)

Each row is `command → FF01 reply (hex) | NO REPLY → health check`.

| # | cmd | meaning | FF01 reply | verdict | health after |
|---|---|---|---|---|---|
| A1 | `10 FF 60 00` | OpenScreenArg — screen off | — | **NOT SENT** | — |
| A2 | `10 FF 60 01` | OpenScreenArg — screen on | — | **NOT SENT** | — |
| A3 | `10 FF 35 12` | ENfcPaper | — | **NOT SENT** | — |
| A4 | `10 FF 35 21` | ENfcUID | — | **NOT SENT** | — |
| A5 | `10 FF 35 22` | ENfcUsedLength | — | **NOT SENT** | — |
| A6 | `10 FF 35 23` | ENfcRestLength | — | **NOT SENT** | — |
| A7 | `1F B2 10` | BT-type **GET** (read only — never `1F B2 11`) | — | **NOT SENT** | — |
| A8 | `10 FF 20 F3` | BT-MAC candidate (thermoprint family) | — | **NOT SENT** | — |

### `10 FF 40` status-getter re-pin — PENDING

Contradiction to settle: `00` (idle, C2 getter probe) and `06` (cover-open, C1 probe) vs
"silent" in the 2026-12-29 sweep. Plan (same connection, 5 reads each):

| state | read 1 | read 2 | read 3 | read 4 | read 5 |
|---|---|---|---|---|---|
| idle (cover closed) | — | — | — | — | — |
| cover open (operator, short window) | — | — | — | — | — |

## Prior evidence this run is meant to re-check (unchanged, for the record)

- 2026-12-29 tier-1 sweep (`sessions/RE-RUN-2026-12-29-tier12.md`): `10 FF 35 21` and
  `10 FF 35 12` answered **NO-REPLY** (ALIVE health after each); `1F B2 10` → NO-REPLY.
  So A3/A4/A7 are re-tests, A5/A6/A1/A2/A8 are first-time.
- 2026-12-31 C1 (`sessions/FF10-C1-COVER-OPEN-2026-12-31.md`): `10 FF 40` returned a single
  byte `06` while the cover was open; the cover-open transition itself emitted a bare FF01
  `06`. 2026-12-29 (`sessions/AUDIT-2026-12-29.md` line 292) records status `00` and "every
  command replies". Neither of those runs reported `10 FF 40` silent — the "silent" note in
  the dictionary §6 row and `AGENT-PROMPT.md` is the older smali-derived assumption.
- `10 FF 60 xx`, `10 FF 35 22/23`, `10 FF 20 F3` have **never** been sent to this unit.

## Device state left behind

Untouched: no write reached the printer. Its state is whatever the last session left
(paper-type `01`, health ALIVE as of 2026-12-31), plus a 20 min auto-shut.

## Next step for the lane

Operator powers the printer on → re-run `probes/probe_psdk_leftovers.py` (one connection,
~10 min, operator needed for the cover-open half: the script prints an `OPEN THE COVER NOW`
cue, takes the 5 reads, then prints `CLOSE THE COVER NOW`). Fill the two tables above.
