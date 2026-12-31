# Audit — earlier probes where a preceding command could have stalled the printer (false no-reply)

Question: in any past probe run, could a **later command's "no reply" be a false negative** —
because an **earlier command had already left the printer stalled/silent**?

## 1. Scope and method

The only multi-command sequential sweepers on hardware are:

- `probes/probe_gaps.py` — the group A→G sweeper (`--group all`), the prime suspect
  for this class of hazard (many commands, no health-gating between them).
- `probes/probe_ff10_overrun.py` — dry-run / single-raster / blast rasters, but this one
  **does** health-check between phases and is a single-purpose path (not a mixed sweep).
- `probes/probe_ff10_credit.py` — C2 credit-starvation probe, `--rounds 20`, but it
  health-checks pre/post and is a single command family on one connection.
- `probes/probe_10_0c.py` — single command with pre/post health (T8), low risk.

The audit therefore concentrates on `probe_gaps.py`, where the "one command stalls the
printer, the rest go falsely silent" hazard is structurally present.

## 2. Structural finding — `probe_gaps.py` has NO between-command health-gating

From the source:

- `main()` runs `order = "ABCDEFG"` and iterates `await getattr(groups, g)(p, args)`
  with **no health check (`10 FF 20 F0`) between commands**.
- `Probe.ask()` sends one command, then sleeps a fixed `--timeout` (default `1.5 s`)
  + `0.2 s` between entries, and returns whatever arrived.
- The **only** liveness check in the whole run is the initial connection handshake
  (credit/MTU notify, logged as `handshake: credit=… mtu=…`). There is **no re-check
  after any group**.

So the framework is true: if any command in A…F had pushed the device into the
silent/stalled state, every command after it in that same run would read "no reply"
regardless of its true semantics. This is a **real methodological gap**, and it means
the "❌ no reply" verdicts in `FINDINGS-2026-12-29.md` §2 cannot be taken at face value
without cross-checking **ordering** against a liveness anchor.

## 3. Cross-check: the same run DID answer later commands → stall never happened

The decisive evidence is in `FINDINGS-2026-12-29.md` §2 itself. The table lists results,
but the **group order** is A→G. Within that single run:

- Group A (mode `10 FF 30 27 nn 0..15`) → ❌ all silent.
- Group B (width `10 FF 15` 1616/1648/1678/1700) → ❌ all silent.
- Group D/E (framed `FC FF …`) → ❌ no reply.
- **Group F → ✅ `speed set` replies `00 ff`, ✅ `recovery` replies `OK`,
  ✅ `diagnostic 10 FF FF nn` replies the exact nibble transform.**
- **Group G → ✅ full identity dump answers (model/version/serial/battery/density/
  shuttime/info).**

**Because F and G arrive *after* A/B/D/E and they *did* answer, the printer was alive
throughout that run.** A stall set up by A/B/D/E would have made F and G go silent too —
they don't. This **refutes** the false-negative hypothesis for that run: the A/B/D/E
"no reply" verdicts are genuine (those commands are simply silent/no-reply on the 6181),
not an artifact of an upstream stall.

### One caveat — group C (status `10 FF 40`) is the exception to "order = A..G"

`Groups.C` calls bare `input()` between reads (idle / cover-open / paper-out / restored).
If `probe_gaps.py` was run with non-interactive stdin, group C **blocks** waiting for
`input()` rather than advancing. This is a *script hang*, not a printer stall — but it is
a real hazard worth recording: the run could appear "stuck silently" for an entirely
different reason (operator prompt never satisfied), and it would sit between B and D.
There is no evidence in the session record that C itself wedged this way on 2026-12-29,
but the risk is structural and should be flagged.

## 4. The real stall on 2026-12-29 was a *separate*, later event — and it's consistent

`FINDINGS-2026-12-29.md` §3 records a genuine lockup: **1678-dot raster (and the earlier
1702-dot incident) → printer refuses credit, LOCKS UP** (button/lid/USB-C dead, BLE stops
advertising, no reply to model/recovery/stop/feed), recovering only after ~40 min via
battery/watchdog + USB re-enumeration.

This lockup was **not** produced by `probe_gaps.py` group B. `Groups.B` only sends the
width-**set** command (`10 FF 15 lo hi`), and its own header note repeats the warning that
it "does NOT send a raster". Group B's default widths include `1678` and `1700` as **set**
values, but a width-set alone is the documented-silent, harmless path — the brick happens
only when a *raster* is subsequently sent at that width. So the lockup came from a
width+**raster** path (the `1678` / `1702` over-width incidents), not from the sweeper's
set-only group B.

This matters for the audit: the §3 lockup is a **real** stall, but it is an over-width
*raster* phenomenon and post-dates / is separate from the §2 no-reply table. It does not
make the §2 "no reply" rows false negatives; it is an independent failure mode with its
own (already documented) cause.

## 5. New observation this session — raster completion leaves the 6181 silent until power-cycle

A separate, previously-unknown hazard surfaced in the FF10 capture work (2026-12-31):
after a raster completes, the 6181 goes **silent (advertises but does not answer
`10 FF 20 F0`) until a power-cycle** — it does not self-recover. This is a *different*
stall mechanism from the §3 over-width lockup, and it is the reason the FF10-overrun
script was hardened to note "power-cycle, don't keep writing". It does not affect the
`probe_gaps.py` audit (that script sends no raster), but it is the one stall that could,
in a *future* mixed raster+command sweep, cause exactly the false-negative the audit is
asking about. It is worth a one-line cross-reference so future probe authors gate on
liveness after any raster-bearing step.

## 6. Conclusion

1. **`probe_gaps.py` is structurally capable of the hazard** (no health-gating between
   commands), but — for the only recorded `--group all` run (2026-12-29) — **the hazard
   did not materialize**: later groups F and G answered after the "silent" A/B/D/E groups,
   proving the printer was alive end-to-end. **The A/B/D/E "no reply" verdicts are genuine,
   not false negatives.**
2. **No earlier probe run exhibits a false-negative no-reply** from an upstream stall.
3. Two real, **distinct** stall mechanisms exist and are now both documented:
   - over-width **raster** → credit-refusal lockup (~40 min) — causes the *separate* §3
     incident, not a sweeper artifact;
   - **raster completion → silent until power-cycle** (new, 2026-12-31) — the one thing
     that could produce a false negative in a future mixed sweep.
4. Recommend (defensive, not corrective): add a cheap `10 FF 20 F0` health-gate between
   groups in `probe_gaps.py` (and any future multi-command sweep), and remove the
   interactive `input()` from group C in favour of an explicit `--confirm` flag, so a
   non-interactive run can never silently sit between groups B and D.
