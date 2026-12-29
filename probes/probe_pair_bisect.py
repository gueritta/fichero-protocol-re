#!/usr/bin/env python3
"""probe_pair_bisect.py — ISSUES.md §1 bisect: which PAIR dumps ~50 cm?

After the first bisect (no single command feeds alone; the full 4-command button
sequence dumps ~50 cm), the open question is which sub-pair reproduces the dump:

  A: 10 FF FE 01 (enable) -> 1D 0C (position)   — nothing else
  B: 10 FF FE 01 (enable) -> 1B 4A 50 (feed 80) — nothing else

Each pair runs on a FRESH connection, with a health check `10 FF 20 F0`
(expect FICHERO_6181) BEFORE and AFTER the pair. Persistent silence => STOP.

Safety: no raster at all (never wider than 1648 dots). 300 ms after every write;
1 s after the second command of each pair (motor may move). `10 FF 03` is never
sent.

Paper movement is NOT inferred from bytes — the operator watching the printer
must confirm it. This script records command bytes, FF01 replies and health
results; the paper-move verdict is filled in by the operator afterwards.

Usage (on the Mac):
  ~/fichero-venv/bin/python probes/probe_pair_bisect.py            # run A then B
  ~/fichero-venv/bin/python probes/probe_pair_bisect.py --pair A
  ~/fichero-venv/bin/python probes/probe_pair_bisect.py --pair B
"""
import argparse
import asyncio
import sys
import time

from bleak import BleakClient, BleakScanner

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
DEFAULT_ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
POSITION = bytes([0x1D, 0x0C])
FEED50 = bytes([0x1B, 0x4A, 0x50])
MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])

PAIRS = {
    "A": ("enable 10 FF FE 01 -> position 1D 0C (nothing else)",
          [("enable", ENABLE), ("position", POSITION)]),
    "B": ("enable 10 FF FE 01 -> feed 1B 4A 50 (nothing else)",
          [("enable", ENABLE), ("feed80", FEED50)]),
}

T0 = time.monotonic()
def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


class Probe:
    def __init__(self, client, ff02):
        self.client = client
        self.ff02 = ff02
        self.replies = []

    def on_ff01(self, _ch, d):
        b = bytes(d)
        self.replies.append(b)
        log(f"    FF01 {b.hex(' ')}  {b.decode('latin1','replace')!r}")

    async def health(self, tag):
        """Send 10 FF 20 F0, return (alive, reply_hex)."""
        self.replies.clear()
        await self.client.write_gatt_char(self.ff02, MODEL, response=False)
        log(f"  -> health {MODEL.hex(' ')} ({tag})")
        await asyncio.sleep(3.0)
        rep = b"".join(self.replies)
        ok = b"FICHERO" in rep
        log(f"  health({tag}): {'ALIVE' if ok else 'NO REPLY'}  {rep.hex(' ') or '(none)'}")
        return ok, rep

    async def pair(self, steps):
        """Send the pair's commands (0.3 s after enable, 1 s after the rest)."""
        self.replies.clear()
        for label, data in steps:
            await self.client.write_gatt_char(self.ff02, data, response=False)
            log(f"  -> {label}  {data.hex(' ')}")
            await asyncio.sleep(0.3 if label == "enable" else 1.0)
        await asyncio.sleep(5.0)  # keep collecting replies after the pair
        return b"".join(self.replies)


async def run_pair(pid, addr):
    desc, steps = PAIRS[pid]
    log(f"===== pair {pid}: {desc} =====")
    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log(f"connected mtu {getattr(client, 'mtu_size', '?')}")
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    p = Probe(client, ff02)
    await client.start_notify(svc.get_characteristic(FF01), p.on_ff01)

    ok_pre, rep_pre = await p.health("pre")
    if not ok_pre:
        log("PRE health check failed — STOPPING, not probing this pair")
        await client.disconnect()
        return {"pair": pid, "pre_health": rep_pre.hex(" ") or "(none)",
                "verdict": "ABORTED: pre-health silent"}

    rep_pair = await p.pair(steps)
    log(f"  pair FF01 replies: {rep_pair.hex(' ') or '(none)'}")

    ok_post, rep_post = await p.health("post")
    if not ok_post:  # one retry: the 6181 may be transiently quiet for 2-3 s
        await asyncio.sleep(3.0)
        ok_post, rep_post = await p.health("post-retry")
    await client.disconnect()
    return {"pair": pid,
            "pre_health": rep_pre.hex(" ") or "(none)",
            "pair_replies": rep_pair.hex(" ") or "(none)",
            "post_health": rep_post.hex(" ") or "(none)",
            "post_alive": ok_post}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--pair", default=None, choices=list(PAIRS))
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

    ids = ["A", "B"] if not args.pair else [args.pair]
    results = []
    for pid in ids:
        try:
            r = await run_pair(pid, addr)
        except Exception as e:
            log(f"pair {pid} ERROR: {e!r}")
            r = {"pair": pid, "error": repr(e)}
        results.append(r)
        if r.get("verdict", "").startswith("ABORTED") or \
           ("post_alive" in r and r["post_alive"] is False):
            log("STOPPING: health check failed — not probing further")
            break
        await asyncio.sleep(2.0)

    log("")
    log("==== SUMMARY ====")
    for r in results:
        log("  ", r)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
