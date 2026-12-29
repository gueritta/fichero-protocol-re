#!/usr/bin/env python3
"""probe_feed80.py — bisect the "Feed 80 dumps >50 cm" bug (ISSUES.md §1).

The Studio Feed-80 button sends:
    10 FF FE 01   enable
    1D 0C         position
    1B 4A 50      feed 80 dots
    10 FF FE 45   stop
...and the paper advanced >50 cm instead of ~10 mm. ISSUES.md §1 has the 4 probes
to run; this script runs them one at a time so the paper cost is measurable and
stop-able between steps.

Start with the smallest / least-likely-to-dump probe, and require the operator to
confirm the measured paper advance before the next probe (unless --yes).

Probes (each sends ONLY the listed bytes):
  1  bare 1B 4A 50            (the documented 80-dot feed, no enable/position prefix)
  1b bare 1B 4A 01            (1 dot — does the operand scale at all?)
  2  bare 1D 0C               (position alone — is IT the form-feed?)
  3  enable 10 FF FE 01       (does enable alone feed?)
  4  enable + position + feed + stop  (the exact button sequence — reference)

Usage:
  ~/fichero-venv/bin/python probe_feed80.py --probe 1
  ~/fichero-venv/bin/python probe_feed80.py --probe 1b
  ~/fichero-venv/bin/python probe_feed80.py --probe 2
  ~/fichero-venv/bin/python probe_feed80.py --probe 3
  ~/fichero-venv/bin/python probe_feed80.py --probe 4
  ~/fichero-venv/bin/python probe_feed80.py --all --yes     # all in order, no prompts
"""
import argparse
import asyncio
import sys
import time

try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    BleakClient = BleakScanner = None

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"

ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
STOP = bytes([0x10, 0xFF, 0xFE, 0x45])
POSITION = bytes([0x1D, 0x0C])
FEED50 = bytes([0x1B, 0x4A, 0x50])
FEED01 = bytes([0x1B, 0x4A, 0x01])

T0 = time.monotonic()
def log(*a): print(f"[{time.monotonic()-T0:6.2f}s]", *a, flush=True)

# probe id -> (description, [(label, bytes)])
PROBES = {
    "1":  ("bare 1B 4A 50 (80-dot feed, no prefix)", [("feed50", FEED50)]),
    "1b": ("bare 1B 4A 01 (1-dot feed — does operand scale?)", [("feed01", FEED01)]),
    "2":  ("bare 1D 0C (position alone — is it a form-feed?)", [("position", POSITION)]),
    "3":  ("enable 10 FF FE 01 alone (does enable feed?)", [("enable", ENABLE)]),
    "4":  ("the exact button sequence (enable+position+feed+stop)",
           [("enable", ENABLE), ("position", POSITION), ("feed50", FEED50), ("stop", STOP)]),
}


async def run_probe(client, ff02, pid, args):
    desc, steps = PROBES[pid]
    log(f"=== probe {pid}: {desc} ===")
    replies = []

    def on_ff01(_c, d):
        replies.append(bytes(d))
        log(f"    FF01 {bytes(d).hex(' ')}")

    await client.start_notify(
        client.services.get_service(SERVICE).get_characteristic(FF01), on_ff01)
    for label, data in steps:
        await client.write_gatt_char(ff02, data, response=False)
        log(f"  -> {label}  {data.hex(' ')}")
        await asyncio.sleep(0.3)
    await asyncio.sleep(1.0)
    log(f"  FF01 replies: {b''.join(replies).hex(' ') or '(none)'}")
    return desc


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--probe", default=None, choices=list(PROBES))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--yes", action="store_true", help="do not prompt between probes")
    args = ap.parse_args()

    if not args.probe and not args.all:
        ap.error("give --probe <1|1b|2|3|4> or --all")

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
        log("no printer found")
        return 1

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    ff02 = client.services.get_service(SERVICE).get_characteristic(FF02)

    todo = list(PROBES) if args.all else [args.probe]
    for pid in todo:
        await run_probe(client, ff02, pid, args)
        if not args.yes and pid != todo[-1]:
            try:
                input("  >> measure the paper advance, then Enter for next probe (Ctrl-C to stop)... ")
            except EOFError:
                break
    await client.disconnect()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
