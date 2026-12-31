#!/usr/bin/env python3
"""probe_ff10_c1.py — C1 "fault / status-change" listener for `FF 10 a b c d`.

Implements §7.4 of `sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md` (the spec; read
§7.1-§7.5 before running). Hypothesis C1: the 6-byte `FF 10 a b c d` "discarding
data" report is a *fault-class* frame, fired on a physical status transition
(cover open / paper out / …), not on congestion. §6 (raw overrun) and §7.3 (C2
credit-window) are both tested NEGATIVE; this is the third and last construct in
the ranked plan.

Pure observation. NOTHING is sent except the health getter `10 FF 20 F0` and —
optionally — the (already-known-silent) status getter `10 FF 40`. No raster, no
feed, no width, no `10 FF 03`.

One physical state change per run (pick ONE on --event, default cover-open), and
its restore. Two-way: open → (watch for fault frame), restore → (watch for clear
frame). If `FF 10 a b c d` appears only on open and a *different* payload on
restore, the frame maps to a status *transition*, not congestion.

Usage (on the Mac, printer powered + reachable, operator present):
  ~/fichero-venv/bin/python probes/probe_ff10_c1.py --event cover-open
  ~/fichero-venv/bin/python probes/probe_ff10_c1.py --event paper-out
  ~/fichero-venv/bin/python probes/probe_ff10_c1.py --event cover-open --listen 15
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

HEALTH = bytes([0x10, 0xFF, 0x20, 0xF0])   # 10 FF 20 F0 -> "FICHERO_6181"
STATUS = bytes([0x10, 0xFF, 0x40])         # 10 FF 40, silent on this unit (§7.4)

# §7.4 step 1: "pick ONE documented fault, and say which".
EVENTS = {
    "cover-open": "open the cover (or lift it to the open detent)",
    "paper-out":  "remove the paper roll (or empty the paper path)",
}

# §7.4: one physical event + its restore, each with operator confirmation.
# --delay is the grace period we give the operator to perform each action after
# the cue is printed (the script keeps listening the whole time).
HEALTH_WAIT = 3.0     # wait for the health getter's reply
BASELINE = 2.0        # §7.4 step 0 listen-only baseline
WRITE_SETTLE = 0.3    # §2 pacing, never 0 ms

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


class Obs:
    """Passive listener on FF01 + FF03; slices out any 6-byte FF 10 report."""

    def __init__(self):
        self.ff01 = []      # (t, bytes)
        self.ff03 = []      # (t, bytes)
        self.ff10 = []      # (phase, payload 4 bytes, t)
        self.ffnn = []      # (phase, 2-byte FF nn frame) — separate family (W4)
        self.fbxx = []      # (phase, value)
        self.phase = "baseline"

    def on_ff01(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff01.append((t, b))
        asc = ""
        if b and all(32 <= x < 127 or x in (0, 10, 13) for x in b):
            asc = b.decode("latin1").strip("\x00 \r\n\t")
        log(f"    FF01 {b.hex(' ')}  {asc!r}")
        if len(b) == 6 and b[0] == 0xFF and b[1] == 0x10:
            self.ff10.append((self.phase, b[2:], t))
            log(f"    ** FF 10 CAPTURED  a b c d = {b[2:].hex(' ')}  "
                f"(phase={self.phase})")
        elif len(b) == 2 and b[0] == 0xFF and b[1] != 0x00:
            self.ffnn.append((self.phase, b))
            log(f"    !! FF nn (upload-error family, NOT FF 10): {b.hex(' ')}")
        elif b and b[0] == 0xFB and len(b) >= 2:
            self.fbxx.append((self.phase, b))
            log(f"    !! FB report {b.hex(' ')}")

    def on_ff03(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff03.append((t, b))
        log(f"    FF03 {b.hex(' ')}")


async def health(client, ff02, obs, tag):
    """Send 10 FF 20 F0 and return (alive, reply_hex)."""
    mark = len(obs.ff01)
    await client.write_gatt_char(ff02, HEALTH, response=False)
    await asyncio.sleep(HEALTH_WAIT)
    rep = b"".join(b for _, b in obs.ff01[mark:])
    ok = b"FICHERO" in rep
    log(f"  health({tag}): {'ALIVE' if ok else 'NO REPLY'}  {rep.hex(' ') or '(none)'}")
    return ok, rep


async def cue(what, seconds):
    """Tell the operator what to do, then keep listening for `seconds`."""
    log("")
    log(f"  >>> OPERATOR: {what}")
    log(f"  >>> (you have {seconds}s — the script keeps listening the whole time)")
    await asyncio.sleep(seconds)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--event", default="cover-open", choices=list(EVENTS),
                    help="which single physical fault to trigger (§7.4 step 1)")
    ap.add_argument("--delay", type=float, default=8.0,
                    help="seconds the operator has to perform each action (default 8)")
    ap.add_argument("--listen", type=float, default=3.0,
                    help="extra listen seconds after each action (default 3)")
    ap.add_argument("--read-status", action="store_true",
                    help="also send 10 FF 40 after each action (known silent on 6181)")
    args = ap.parse_args()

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
    await client.start_notify(svc.get_characteristic(FF01), obs.on_ff01)
    await client.start_notify(svc.get_characteristic(FF03), obs.on_ff03)
    log("notify ON: FF01 (replies) + FF03 (credit/MTU)")

    result = {"event": args.event, "pre_health": "(none)", "ff10": [],
              "ffnn": [], "fbxx": [], "post_health": "(none)", "post_alive": None}

    # --- §7.4 step 0: baseline + pre-health ---
    ok, rep = await health(client, ff02, obs, "pre")
    result["pre_health"] = rep.hex(" ") or "(none)"
    if not ok:
        log("PRE health check failed — STOPPING, nothing else was sent")
        result["post_alive"] = False
        await client.disconnect()
        log("==== SUMMARY ====")
        log("  ", result)
        return 1
    obs.phase = "baseline"
    await asyncio.sleep(BASELINE)
    ok, rep = await health(client, ff02, obs, "baseline")
    log(f"  baseline health: {'ALIVE' if ok else 'NO REPLY'}")

    # --- step 1: operator triggers the fault ---
    obs.phase = "fault"
    await cue(EVENTS[args.event], args.delay)
    await asyncio.sleep(args.listen)

    # --- step 2: optional status read + liveness health ---
    if args.read_status:
        mark01 = len(obs.ff01)
        mark03 = len(obs.ff03)
        await client.write_gatt_char(ff02, STATUS, response=False)
        await asyncio.sleep(WRITE_SETTLE)
        r01 = b"".join(b for _, b in obs.ff01[mark01:])
        r03 = b"".join(b for _, b in obs.ff03[mark03:])
        log(f"  status 10 FF 40 -> FF01 {r01.hex(' ') or '(none)'} | "
            f"FF03 {r03.hex(' ') or '(none)'}")
    ok, _ = await health(client, ff02, obs, "fault-state")

    # --- step 3: operator restores ---
    obs.phase = "restore"
    restore = (
        "close the cover (back to the latched position)"
        if args.event == "cover-open" else
        "reload the paper roll / paper path"
    )
    await cue(restore, args.delay)
    await asyncio.sleep(args.listen)

    # --- step 4: post-health ---
    ok, rep = await health(client, ff02, obs, "post")
    if not ok:
        await asyncio.sleep(3.0)
        ok, rep = await health(client, ff02, obs, "post-retry")   # S1: twice ~3 s apart
    result["post_health"] = rep.hex(" ") or "(none)"
    result["post_alive"] = ok
    if not ok:
        log("post-health SILENT — printer is in the known power-cycle-only state; STOP")

    await client.disconnect()
    log("disconnected")

    # --- summary ---
    log("")
    log("==== SUMMARY ====")
    result["ff10"] = [(ph, p.hex(" ")) for ph, p, _ in obs.ff10]
    result["ffnn"] = [(ph, f.hex(" ")) for ph, f in obs.ffnn]
    result["fbxx"] = [(ph, b.hex(" ")) for ph, b in obs.fbxx]
    result["ff01_frames"] = len(obs.ff01)
    result["ff03_frames"] = len(obs.ff03)
    log("  ", result)
    log(f"  FF 10 captured: {len(obs.ff10)}")
    if obs.ff10:
        for ph, p, _ in obs.ff10:
            log(f"    phase {ph}  a b c d = {p.hex(' ')}")
    else:
        log("  no FF 10 this run")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
