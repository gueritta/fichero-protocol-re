#!/usr/bin/env python3
"""probe_rewind.py — rewind paper with ESC K (1B 4B <dots>), 8 dots/mm at 203 dpi.

Confirmed working on the FICHERO_6181 (2026-12-29): 1B 4B <dots> in the session
envelope retracts paper (1B 4B ff = 255 dots ≈ 32 mm visibly rewound).

Envelope (as verified):
    00 x12 (wakeup) -> 10 FF FE 01 (enable) -> 1B 4B <dots> -> 10 FF FE 45 (stop)
Send the enable/wakeup once, then repeat 1B 4B nn for the total, then stop.

Usage:
  ~/fichero-venv/bin/python probe_rewind.py --mm 500        # 50 cm
  ~/fichero-venv/bin/python probe_rewind.py --mm 100 --chunk 255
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
    ap.add_argument("--mm", type=float, default=500.0, help="mm to rewind")
    ap.add_argument("--chunk", type=int, default=255, help="dots per 1B 4B cmd (max 255)")
    ap.add_argument("--gap", type=float, default=0.2, help="seconds between 1B 4B cmds")
    args = ap.parse_args()

    chunk = max(1, min(255, args.chunk))
    total = int(args.mm * 8)          # 8 dots/mm
    n = (total + chunk - 1) // chunk
    log(f"rewind {args.mm:.0f} mm = {total} dots in {n} x `1B 4B nn` (chunk {chunk})")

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
        await client.write_gatt_char(ff02, bytes([0x1B, 0x4B, dots]), response=False)
        sent += dots
        if i % max(1, n // 8) == 0 or i == n - 1:
            log(f"  {i+1}/{n}  rewound so far {sent} dots ≈ {sent/8:.0f} mm")
        await asyncio.sleep(args.gap)

    await client.write_gatt_char(ff02, STOP, response=False)
    await asyncio.sleep(0.8)
    await client.disconnect()
    log(f"done: {sent} dots ≈ {sent/8:.0f} mm rewound")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
