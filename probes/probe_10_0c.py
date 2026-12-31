#!/usr/bin/env python3
"""probe_10_0c.py — does the untested candidate `10 0C` do anything on the 6181?

`10 0C` is claimed as a feed by the 0xMH D11s doc (COMMUNITY-0xMH-D11S-AUDIT.md:
"10 0C feed | NOT IN SDK"), and is absent from the SDK smali. Our 6181 already
has two verified feed/position opcodes (`1D 0C` position, `1B 4A nn` dot feed),
so `10 0C` is either an aliasing quirk or plain silence.

ZERO-PAPER probe, modelled on probe_pair_bisect.py / probe_gaps.py:
  connect -> start_notify FF01 -> health `10 FF 20 F0` (expect FICHERO_6181)
  -> send exactly `10 0C` -> collect FF01 replies for ~3 s
  -> health `10 FF 20 F0` again.

Safety (non-negotiable): no raster at all (never >1648 dots), no print, no
`10 FF 03`, no bootloader types 3/4/6/7, no power-cycle. 300 ms after every
write. Persistent silence after the probe => STOP, report, do not retry more
commands.

Paper movement is NOT inferred from bytes — only an operator watching the
printer can confirm it. This script records command bytes, FF01 replies and
health results. A reply alone would only prove the firmware parses the opcode.

Usage (on the Mac):
  ~/fichero-venv/bin/python probes/probe_10_0c.py
  ~/fichero-venv/bin/python probes/probe_10_0c.py --address <uuid>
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

MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])
CANDIDATE = bytes([0x10, 0x0C])   # the only command this probe sends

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
        log(f"    FF01 {b.hex(' ')}  {b.decode('latin1', 'replace')!r}")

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

    async def candidate(self, data, collect=3.0):
        """Send the single candidate command, collect FF01 replies for `collect` s."""
        self.replies.clear()
        await self.client.write_gatt_char(self.ff02, data, response=False)
        log(f"  -> candidate {data.hex(' ')}")
        await asyncio.sleep(0.3)          # write settle, as in the other probes
        await asyncio.sleep(collect)      # reply window
        return b"".join(self.replies)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--collect", type=float, default=3.0,
                    help="seconds to collect FF01 replies after 10 0C")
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

    result = {"address": addr,
              "sent": CANDIDATE.hex(" "),
              "candidate_replies": "(not sent)",
              "pre_health": "(none)",
              "post_health": "(none)",
              "post_alive": None}

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log(f"connected mtu {getattr(client, 'mtu_size', '?')}")
    svc = client.services.get_service(SERVICE)
    p = Probe(client, svc.get_characteristic(FF02))
    await client.start_notify(svc.get_characteristic(FF01), p.on_ff01)

    ok_pre, rep_pre = await p.health("pre")
    result["pre_health"] = rep_pre.hex(" ") or "(none)"
    if not ok_pre:
        log("PRE health check failed — STOPPING, nothing was sent")
        result["verdict"] = "ABORTED: pre-health silent"
        await client.disconnect()
        log("==== SUMMARY ====")
        log("  ", result)
        return 1

    rep = await p.candidate(CANDIDATE, args.collect)
    result["candidate_replies"] = rep.hex(" ") or "no reply"
    log(f"  10 0C FF01 replies: {rep.hex(' ') or 'no reply'}")

    ok_post, rep_post = await p.health("post")
    if not ok_post:  # one retry: the 6181 may be transiently quiet for 2-3 s
        await asyncio.sleep(3.0)
        ok_post, rep_post = await p.health("post-retry")
    result["post_health"] = rep_post.hex(" ") or "(none)"
    result["post_alive"] = ok_post
    if not ok_post:
        log("POST health silent — STOP. Printer may need a power-cycle; "
            "no further commands will be sent.")

    await client.disconnect()
    log("disconnected")
    log("==== SUMMARY ====")
    log("  ", result)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
