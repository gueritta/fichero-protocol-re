#!/usr/bin/env python3
"""probe_feedforward.py — feed paper forward to recover from an over-rewind.

Uses 1B 4A <dots> (printLineDotsLuck, ~8 dots/mm at 203 dpi) in the same session
envelope the rewind used:
    00 x12 (wakeup) -> 10 FF FE 01 (enable) -> 1B 4A <dots> -> 10 FF FE 45 (stop)

NOTE: the Feed-80 bisect (ISSUES.md §1) showed a *bare* 1B 4A 50 does nothing, while
the full enable->...->feed->stop sequence dumps ~50 cm. So a single big 1B 4A nn in the
envelope may feed a LOT. Start small (--mm 50, chunk small) and watch.

Usage:
  ~/fichero-venv/bin/python probe_feedforward.py --mm 50
  ~/fichero-venv/bin/python probe_feedforward.py --mm 200 --chunk 50
"""
import argparse
import asyncio
import sys
import time

from bleak import BleakClient

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"
ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

WAKEUP = bytes(12)
ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
STOP = bytes([0x10, 0xFF, 0xFE, 0x45])

T0 = time.monotonic()
def log(*a): print(f"[{time.monotonic()-T0:6.2f}s]", *a, flush=True)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mm", type=float, default=50.0, help="mm to feed forward")
    ap.add_argument("--chunk", type=int, default=50,
                    help="dots per 1B 4A cmd (keep small — the feed can dump)")
    ap.add_argument("--gap", type=float, default=0.25,
                    help="seconds between 1B 4A cmds")
    args = ap.parse_args()

    chunk = max(1, min(255, args.chunk))
    total = int(args.mm * 8)
    n = (total + chunk - 1) // chunk
    log(f"feed forward {args.mm:.0f} mm = {total} dots in {n} x `1B 4A nn` (chunk {chunk})")

    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)

    def on01(_ch, d): log("  FF01 <--", bytes(d).hex(" "))
    await client.start_notify(svc.get_characteristic(FF01), on01)

    await client.write_gatt_char(ff02, WAKEUP, response=False)
    await asyncio.sleep(0.15)
    await client.write_gatt_char(ff02, ENABLE, response=False)
    await asyncio.sleep(0.25)
    log("sent wakeup + enable")

    sent = 0
    for i in range(n):
        dots = min(chunk, total - sent)
        await client.write_gatt_char(ff02, bytes([0x1B, 0x4A, dots]), response=False)
        sent += dots
        log(f"  {i+1}/{n}  fed {sent} dots ≈ {sent/8:.0f} mm")
        await asyncio.sleep(args.gap)

    await asyncio.sleep(0.3)
    await client.write_gatt_char(ff02, STOP, response=False)
    await asyncio.sleep(0.8)
    await client.disconnect()
    log(f"done: {sent} dots ≈ {sent/8:.0f} mm fed forward")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
