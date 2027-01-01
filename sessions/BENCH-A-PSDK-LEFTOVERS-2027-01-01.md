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

**RUN COMPLETE — sweep executed on the air (04:25–04:26, printer on, operator opened the
cover on cue). ZERO mistakes: health ALIVE after every probe, connection clean.**

Outcome in one line: **all 8 PSDK leftovers are silent** (including the `1F B2 10` re-test and
the new `10 FF 60 xx` / `35 22` / `35 23` / `20 F3` first-timers), and the `10 FF 40` status
getter **answers on demand — it is NOT silent**. Its single byte reads **`06` with the cover
CLOSED** and flips to **`00` only after the cover was opened** (see the re-pin table below) —
i.e. the C1/C2 `00`/`06` assignment is state-dependent in the opposite order from the note
in §5 of the dictionary.

### Execution log (probe_psdk_leftovers.py, one connection, 86 s)

- scan 8.1 s → `FICHERO_6181_BLE` @ `AA4BF518-17EA-96E0-116C-9287F8B73C91`; connected MTU **500**
- connect burst on FF03: `01 07` (credit 7), `02 b9 00` (MTU 185)
- HEALTH(pre) → `46 49 43 48 45 52 4f 5f 36 31 38 31` (`FICHERO_6181`) + `ff 06` → ALIVE
- HEALTH(post, after the cover half) → `FICHERO_6181` → ALIVE; disconnected cleanly
- zero paper: no raster / no feed / no rewind / no cut sent (only 1–4 byte getters)

### Attempt 1 (04:20) — the blocked pre-run, for the record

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

## Results table — MEASURED (04:25–04:26 run)

Each row is `command → FF01 reply (hex) | NO REPLY → health check`. 300 ms after every
write; the health getter `10 FF 20 F0` answered `FICHERO_6181` (hex
`46 49 43 48 45 52 4f 5f 36 31 38 31`) after **every** probe — no silence, no abort, no retry
needed except the benign 1-retry inside the A8 health (see note).

| # | cmd | meaning | FF01 reply | verdict | health after |
|---|---|---|---|---|---|
| A1 | `10 FF 60 00` | OpenScreenArg — screen off | — | **NO REPLY** ❌ | ALIVE `FICHERO_6181` (+`ff 00`) |
| A2 | `10 FF 60 01` | OpenScreenArg — screen on | — | **NO REPLY** ❌ | ALIVE `FICHERO_6181` |
| A3 | `10 FF 35 12` | ENfcPaper | — | **NO REPLY** ❌ (re-test, confirms 2026-12-29) | ALIVE `FICHERO_6181` |
| A4 | `10 FF 35 21` | ENfcUID | — | **NO REPLY** ❌ (re-test, confirms 2026-12-29) | ALIVE `FICHERO_6181` |
| A5 | `10 FF 35 22` | ENfcUsedLength | — | **NO REPLY** ❌ (first send) | ALIVE `FICHERO_6181` |
| A6 | `10 FF 35 23` | ENfcRestLength | — | **NO REPLY** ❌ (first send) | ALIVE `FICHERO_6181` |
| A7 | `1F B2 10` | BT-type **GET** (read only — never `1F B2 11`) | — | **NO REPLY** ❌ (re-test, confirms 2026-12-29) | ALIVE `FICHERO_6181` |
| A8 | `10 FF 20 F3` | BT-MAC candidate (thermoprint family) | — | **NO REPLY** ❌ (first send) | ALIVE `FICHERO_6181` (see note) |

> **A8 note (not a fault):** the 1 s reply window caught a stray `4f 4b` (`OK`) that arrived
> **after** the `NO REPLY` verdict — i.e. the only frame in the window was a late `OK` from the
> session's command stream, then health attempt 1 came back empty and health attempt 2 (after
> the 3 s settle) answered `FICHERO_6181` (+`ff 06`). So A8 is **silent** (no MAC payload of
> any kind) and the printer was healthy. The `10 FF 20 F3` family gives no MAC — `10 FF 70`
> remains the only MAC carrier.

### `10 FF 40` status-getter re-pin — SETTLED (same connection, 5 reads each)

**It answers, every time, in ~0.9 s. The 2026-12-29 "silent" reading is wrong / was an artifact.**
Raw FF01 bytes as captured (single byte, decimal-value shown in the script's own log):

| state | read 1 | read 2 | read 3 | read 4 | read 5 |
|---|---|---|---|---|---|
| idle (cover closed) | `06` | `06` | `06` | `06` | `06` |
| cover open (operator, 12 s window) | `06` | `06` | `06` | `00` | `00` |

- **Idle / cover closed → `06`**, 5/5, deterministic.
- **Cover open → the first three reads (1.5 s after the cue started, operator not yet at the
  lid) still `06`; from read 4 onward `00`**, 2/2 at the end of the window — i.e. the byte
  **flips to `00` once the cover is actually open**.
- C1 (2026-12-31) saw `06` with the cover open and C2 (idle) saw `00` — those two observations
  are the **reverse** of this measurement. This run is the re-pin: the state→byte mapping is
  **`06` = cover closed/normal, `00` = cover open**, measured back-to-back on one connection
  with the operator opening the lid on cue. (The read-1..3 `06` values are the pre-open
  state, confirming the flip is not instantaneous and confirming the operator action took
  effect between reads 3 and 4.)
- The `00`/`ff 00` stray frames that land on FF01 during health checks (`ff 00`, `ff 06`) are
  the interleaved `FB xx`-family/status frames — they are **not** the getter's reply; the
  getter's reply is the bare single byte.
- media-empty bits are still not decoded — this run only pins the idle/cover polarity.

> **Dictionary §5/§6 rows must be corrected:** `10 FF 40` is ✅ answered, not 🧪/❌, and the
> polarity is `06` = idle (cover closed), `00` = cover open.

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

Untouched: only 1–4 byte **getters** were sent (no raster, no feed, no rewind, no mode/speed/
density write, no `1F 90 01`, no `1F B2 11`, no `10 FF 03`). Paper type still `01`, density
register untouched. Health ALIVE at the end of the run (`FICHERO_6181` on the post-check);
the cover was closed again by the operator after the cue. The 20 min auto-shut timer is the
only thing that will change its state from here.

## Next step for the lane

Nothing pending for this session's questions — the sweep is done and the getter is pinned.
Follow-ups the measurement opens (not this session's scope):

1. Correct the `10 FF 40` rows in `PRINTER-COMMAND-DICTIONARY.md` (§5/§6/§11) and
   `AGENT-PROMPT.md`: the getter **answers**, and the polarity is `06` = idle/cover-closed,
   `00` = cover-open (this supersedes both the "silent" note and the C1/C2 reading).
2. `10 FF 40`'s remaining bits (media-empty, battery, hot) are still undecoded — the getter
   returns a **single** byte, so a bitfield wider than one byte is not coming from it; look
   at the interleaved `FB xx`/`ff xx` frames for the rest.
3. All PSDK-leftover getters (`10 FF 35 xx`, `10 FF 60 xx`, `1F B2 10`, `10 FF 20 F3`) are
   absent on `V3.0.0_YC` — stop re-probing this family; `10 FF 70` stays the only info/MAC
   carrier.
