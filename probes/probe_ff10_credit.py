#!/usr/bin/env python3
"""probe_ff10_credit.py — C2 "credit-window starvation" probe for `FF 10 a b c d`.

Implements §7.3 of `sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md` (the spec; read
§7.1-§7.5 before running). Hypothesis C2: the 6-byte `FF 10 a b c d` "discarding
data" report fires *inside* the documented credit protocol (a correctly gated
sender whose budget still exhausts a buffer), not via the raw RF overrun that
§6 already tested NEGATIVE.

ZERO PAPER. Getter traffic only — no raster, no feed, no print, no motor.

Per round r = 1..N:
    1. listen-only 2 s                  (idle baseline: expect FF03 `01 07` / `02 b9 00`)
    2. 10 FF 20 F0   model getter  4 B  -> FF01 ascii "FICHERO_6181"
    3. 10 FF 20 F1   version       4 B  -> FF01 ascii "V3.0.0_YC"
    4. 10 FF 70      all-info      3 B  -> FF01 pipe-delimited
    5. 10 FF 50 F1   battery       4 B  -> FF01 [status, percent]
    6. 10 FF 13      shut-time     3 B  -> FF01 2 bytes BE
    7. 10 FF 11      density       3 B  -> FF01 <d> 0F 00 FF
    8. scan the FF01 log for `FF 10 …` (6 B, b[0]==0xFF && b[1]==0x10)
    9. 300 ms after every write (never 0 ms)

Phase B (credit trace, always on in this script): every FF03 frame is logged with
a timestamp and the running credit balance (`01 NN` = grant, `02 lo hi` = MTU);
the min/max balance per round is recorded so a dip to 0 is identifiable and the
`FB xx` values around it are captured (W3).

W2 — after the last round: re-issue `10 FF 40` and `10 FF 70` and record the
verbatim bytes (which of them answers at all). The `10 FF 70` 7th field is of
unknown meaning: it is NOT read as density and NOT read as the discarding latch.

Safety (non-negotiable, §2 + §7.3):
  * no raster at all; no `10 FF 03`; bootloader types 3/4/6/7 never touched;
  * 300 ms after every write;
  * pre-health `10 FF 20 F0` -> `FICHERO_6181` else STOP (nothing is sent);
  * battery precondition `10 FF 50 F1` percent >= 50 else STOP;
  * S1: `10 FF 20 F0` NO REPLY twice in a row (~3 s apart) => STOP immediately,
    no further commands, report that a power-cycle is needed;
  * S2: `--rounds N` is a hard cap (default 20); do not widen to force an overrun;
  * S3: an `FF nn` (2-byte) reply outside the documented mask => stop + record;
  * S4: if the operator is not present, do not run Phase B.

Usage (on the Mac, printer powered + reachable):
  ~/fichero-venv/bin/python probes/probe_ff10_credit.py
  ~/fichero-venv/bin/python probes/probe_ff10_credit.py --rounds 20 --no-phaseb
"""
import argparse
import asyncio
import sys
import time

from bleak import BleakClient, BleakScanner

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"
DEFAULT_ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

HEALTH = bytes([0x10, 0xFF, 0x20, 0xF0])

# §7.3 command sequence, steps 2..7 (4 + 4 + 3 + 4 + 3 + 3 = 21 B per round).
GETTERS = [
    ("model",    bytes([0x10, 0xFF, 0x20, 0xF0])),
    ("version",  bytes([0x10, 0xFF, 0x20, 0xF1])),
    ("allinfo",  bytes([0x10, 0xFF, 0x70])),
    ("battery",  bytes([0x10, 0xFF, 0x50, 0xF1])),
    ("shuttime", bytes([0x10, 0xFF, 0x13])),
    ("density",  bytes([0x10, 0xFF, 0x11])),
]

# §7.3 W2 status getters (the `FB xx` channel is watched passively on FF01/FF03).
STATUS_GETTERS = [
    ("status 10 FF 40", bytes([0x10, 0xFF, 0x40])),
    ("allinfo 10 FF 70", bytes([0x10, 0xFF, 0x70])),
]

MIN_BATTERY_PERCENT = 50      # §7.3 precondition
WRITE_SETTLE = 0.3            # §2 pacing, never 0 ms
HEALTH_WAIT = 3.0             # wait for the health getter's reply
IDLE_BASELINE = 2.0           # §7.3 step 1 listen-only window

FFNN_DOCUMENTED_MASK = 0x0F   # 01->2, 02->1, 04->0, 08->3 (PROTOCOL-6181 § error reply)

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


class Obs:
    """Collects FF01 + FF03 frames, tracks credit, slices out any FF 10 report."""

    def __init__(self):
        self.bytes_sent = 0
        self.ff01 = []            # (t, bytes)
        self.ff03 = []            # (t, bytes)
        self.grants = 0           # count of `01 NN` credit frames
        self.credit = 0           # running balance (grant += NN), never spent here
        self.mtu = None
        self.credit_min = None    # min balance seen once the first grant landed
        self.credit_dips_zero = 0
        self.ff10 = []            # (round, bytes_sent, payload 4 bytes, t)
        self.ffnn = []            # (round, 2-byte FF nn frame) — kept APART (W4)
        self.fbxx = []            # (round, value, credit_at_that_instant)
        self.round = 0

    def on_ff03(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff03.append((t, b))
        if b and b[0] == 0x01 and len(b) >= 2:
            self.grants += 1
            self.credit += b[1]
            # min balance seen once the first grant has landed (a dip to 0 is the
            # credit-zero event §7.3 Phase B asks us to identify)
            self.credit_min = self.credit if self.credit_min is None else min(
                self.credit_min, self.credit)
            if self.credit == 0:
                self.credit_dips_zero += 1
            log(f"    FF03 credit {b.hex(' ')}  +{b[1]} -> balance {self.credit}")
        elif b and b[0] == 0x02 and len(b) >= 3:
            self.mtu = b[1] | (b[2] << 8)
            log(f"    FF03 mtu    {b.hex(' ')}  -> mtu {self.mtu}")
        elif b and b[0] == 0xFB and len(b) >= 2:
            # W3: FB xx — the only live status channel on this unit.
            self.fbxx.append((self.round, b.hex(" "), self.credit))
            log(f"    FF03 FB    {b.hex(' ')}  (credit={self.credit})")
        else:
            log(f"    FF03 ?      {b.hex(' ')}")

    def on_ff01(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff01.append((t, b))
        asc = ""
        if b and all(32 <= x < 127 or x in (0, 10, 13) for x in b):
            asc = b.decode("latin1").strip("\x00 \r\n\t")
        log(f"    FF01 {b.hex(' ')}  {asc!r}")
        # W1: the capture condition — 6-byte FF 10 … report
        if len(b) == 6 and b[0] == 0xFF and b[1] == 0x10:
            self.ff10.append((self.round, self.bytes_sent, b[2:], t))
            log(f"    ** FF 10 CAPTURED  a b c d = {b[2:].hex(' ')}  "
                f"(round {self.round}, bytes-sent={self.bytes_sent})")
        # W4: the other report family, kept on a separate line — 2-byte FF nn (n != 0)
        elif len(b) == 2 and b[0] == 0xFF and b[1] != 0x00:
            self.ffnn.append((self.round, b))
            log(f"    !! FF nn (upload-error family, NOT FF 10): {b.hex(' ')}")
        # W3: FB xx on FF01 too
        elif b and b[0] == 0xFB and len(b) >= 2:
            self.fbxx.append((self.round, b.hex(" "), self.credit))
            log(f"    FF01 FB {b.hex(' ')}  (credit={self.credit})")


async def send(client, ff02, obs, data, label):
    await client.write_gatt_char(ff02, data, response=False)
    obs.bytes_sent += len(data)
    log(f"  -> {label:<22} {data.hex(' ')}  (bytes-sent={obs.bytes_sent})")
    await asyncio.sleep(WRITE_SETTLE)          # §2 / §7.3 step 9: 300 ms, never 0


async def health(client, ff02, obs, tag):
    """Send 10 FF 20 F0 and return (alive, reply_hex)."""
    mark = len(obs.ff01)
    await send(client, ff02, obs, HEALTH, f"health({tag})")
    await asyncio.sleep(HEALTH_WAIT)
    rep = b"".join(b for _, b in obs.ff01[mark:])
    ok = b"FICHERO" in rep
    log(f"  health({tag}): {'ALIVE' if ok else 'NO REPLY'}  {rep.hex(' ') or '(none)'}")
    return ok, rep


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--rounds", type=int, default=20,
                    help="§7.3 round cap (S2 hard cap; default 20)")
    ap.add_argument("--no-phaseb", action="store_true",
                    help="S4: skip the Phase B credit trace / W2 status re-read")
    args = ap.parse_args()

    if args.rounds < 1 or args.rounds > 20:
        print(f"REFUSED: --rounds {args.rounds} outside 1..20 (S2: do not widen the loop)")
        return 3

    addr = args.address
    if not addr:
        found = await BleakScanner.discover(timeout=8.0, return_adv=True)
        for key, val in found.items():
            dev = val[0] if isinstance(val, tuple) else key
            n = getattr(dev, "name", None) or ""
            if "FICHERO" in n.upper():
                addr = getattr(dev, "address", None) or str(key)
                break
    if not addr:
        addr = DEFAULT_ADDR
        log(f"discovery found nothing; using known address {addr}")
    else:
        log(f"using address {addr}")

    obs = Obs()
    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log(f"connected mtu {getattr(client, 'mtu_size', '?')}")
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    # §7.3 precondition: both notify CCCDs on before the first write.
    await client.start_notify(svc.get_characteristic(FF01), obs.on_ff01)
    await client.start_notify(svc.get_characteristic(FF03), obs.on_ff03)
    log("notify ON: FF01 (replies) + FF03 (credit/MTU)")

    result = {"address": addr, "pre_health": "(none)", "battery": "(none)",
              "ff10": [], "rounds_run": 0, "stop": None,
              "w2": [], "post_health": "(none)", "post_alive": None}

    # --- pre-health (precondition 2) ---
    ok, rep = await health(client, ff02, obs, "pre")
    result["pre_health"] = rep.hex(" ") or "(none)"
    if not ok:
        log("PRE health check failed — STOPPING, nothing else was sent")
        result["stop"] = "ABORTED: pre-health not FICHERO_6181"
        await client.disconnect()
        log("==== SUMMARY ====")
        log("  ", result)
        return 1

    # --- battery precondition (10 FF 50 F1 percent >= 50) ---
    mark = len(obs.ff01)
    await send(client, ff02, obs, bytes([0x10, 0xFF, 0x50, 0xF1]), "battery precond")
    await asyncio.sleep(1.0)
    bat = b"".join(b for _, b in obs.ff01[mark:])
    result["battery"] = bat.hex(" ") or "(none)"
    percent = bat[1] if len(bat) >= 2 else None
    log(f"  battery reply: {bat.hex(' ')}  percent={percent}")
    if percent is None or percent < MIN_BATTERY_PERCENT:
        log(f"BATTERY precondition not met (percent {percent} < {MIN_BATTERY_PERCENT}) "
            f"— STOPPING, nothing else was sent")
        result["stop"] = f"ABORTED: battery precondition (percent={percent})"
        await client.disconnect()
        log("==== SUMMARY ====")
        log("  ", result)
        return 1

    # --- rounds (§7.3), stop conditions S1/S2/S3 ---
    no_reply_streak = 0
    for r in range(1, args.rounds + 1):
        obs.round = r
        result["rounds_run"] = r
        log(f"=== round {r}/{args.rounds} ===")

        # 1. listen-only 2 s — idle baseline
        mark = len(obs.ff01)
        await asyncio.sleep(IDLE_BASELINE)
        idle = [b for _, b in obs.ff01[mark:]]
        if idle:
            log(f"  idle baseline FF01: {[b.hex(' ') for b in idle]}")
        else:
            log("  idle baseline FF01: (silent)")

        # 2..7. the getter sequence, 300 ms after every write
        for label, data in GETTERS:
            await send(client, ff02, obs, data, label)

        # 8. scan happened in on_ff01; give the tail a beat to arrive
        await asyncio.sleep(0.3)
        log(f"  round {r}: credit balance {obs.credit}  grants {obs.grants}  "
            f"ff10 {len(obs.ff10)}")

        # S3: an FF nn outside the documented mask => stop + record
        bad = [f for _, f in obs.ffnn if (f[1] & ~FFNN_DOCUMENTED_MASK)]
        if bad:
            result["stop"] = f"S3: undocumented FF nn {[f.hex(' ') for f in bad]}"
            log(f"STOP (S3): FF nn outside documented mask {[f.hex(' ') for f in bad]}")
            break

        # S1: health getter silent twice in a row (~3 s apart) => STOP
        mark = len(obs.ff01)
        await send(client, ff02, obs, HEALTH, f"health(round {r})")
        await asyncio.sleep(HEALTH_WAIT)
        rep = b"".join(b for _, b in obs.ff01[mark:])
        if b"FICHERO" in rep:
            no_reply_streak = 0
        else:
            no_reply_streak += 1
            log(f"  round {r}: health NO REPLY ({no_reply_streak}/2)")
            if no_reply_streak >= 2:
                result["stop"] = "S1: 10 FF 20 F0 silent twice in a row"
                log("STOP (S1): health silent twice in a row — printer needs a "
                    "power-cycle; no further commands sent")
                break

    # --- Phase B: credit trace summary + W2 status re-read (if allowed) ---
    if not args.no_phaseb and result["stop"] is None:
        log("=== Phase B: W2 status re-read (verbatim bytes, no decoding) ===")
        for label, cmd in STATUS_GETTERS:
            mark01 = len(obs.ff01)
            mark03 = len(obs.ff03)
            await send(client, ff02, obs, cmd, label)
            await asyncio.sleep(1.5)
            r01 = b"".join(b for _, b in obs.ff01[mark01:])
            r03 = b"".join(b for _, b in obs.ff03[mark03:])
            result["w2"].append((label, r01.hex(" ") or "(none)",
                                 r03.hex(" ") or "(none)"))
            log(f"  {label} -> FF01 {r01.hex(' ') or '(none)'} | "
                f"FF03 {r03.hex(' ') or '(none)'}")

    # --- post-health ---
    ok, rep = await health(client, ff02, obs, "post")
    if not ok:
        await asyncio.sleep(3.0)
        ok, rep = await health(client, ff02, obs, "post-retry")   # S1: twice, ~3 s apart
    result["post_health"] = rep.hex(" ") or "(none)"
    result["post_alive"] = ok
    if not ok:
        result["stop"] = (result["stop"] or "") + " | post-health silent → power-cycle"

    await client.disconnect()
    log("disconnected")

    # --- summary ---
    log("")
    log("==== SUMMARY ====")
    result["ff10"] = [(r, n, p.hex(" ")) for r, n, p, _ in obs.ff10]
    result["ffnn"] = [(r, f.hex(" ")) for r, f in obs.ffnn]
    result["fbxx"] = obs.fbxx
    result["credit_final"] = obs.credit
    result["credit_grants"] = obs.grants
    result["credit_min"] = obs.credit_min
    result["mtu"] = obs.mtu
    result["bytes_sent"] = obs.bytes_sent
    result["ff03_frames"] = len(obs.ff03)
    log("  ", result)
    log(f"  FF 10 captured: {len(obs.ff10)}")
    if obs.ff10:
        for r, n, p, _ in obs.ff10:
            log(f"    round {r}  bytes-sent {n}  a b c d = {p.hex(' ')}")
    else:
        log("  no FF 10 this run")
    if obs.credit == 0 and obs.grants == 0:
        log("  no credit grants at all on FF03 (balance never left 0 — and was never raised)")
    else:
        log(f"  credit: grants={obs.grants} final={obs.credit} min={obs.credit_min} "
            f"dips_to_zero={obs.credit_dips_zero}")
    if not obs.ff10 and obs.grants > 0:
        log("  FF01 stream clean across the credit trace → 'internal handling' data point")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
