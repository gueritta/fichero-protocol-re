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
