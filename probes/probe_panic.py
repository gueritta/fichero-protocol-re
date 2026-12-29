#!/usr/bin/env python3
"""probe_panic.py — test the panic/abort path: start a job, then abort mid-stream.

There is no dedicated cancel opcode. The abort is:
    stop            10 FF FE 45     (the only command that ends the job)
    wakeup          00 x12          (re-seat the session)
    enable          10 FF FE 01     (clean job state)
    stop            10 FF FE 45     (close again -> AA)
    liveness        10 FF 20 F0     (model query -> FICHERO_6181)

This script:
  1. connects, subscribes FF01/FF03 (logs credit + acks)
  2. starts a real credit-gated raster page (1648 wide x --rows tall, full black)
  3. mid-stream (after --abort-after chunks) fires the panic sequence
  4. stops sending, checks the printer still answers (model query)

--abort-after 0  = no abort (control: full page prints, gets AA)
--abort-after N  = abort after N chunks written

Paper cost: --rows 200 ≈ 25 mm for a full page; a mid-stream abort prints only
what already reached the head (a few mm).

Usage:
  ~/fichero-venv/bin/python probe_panic.py --rows 200 --abort-after 120
  ~/fichero-venv/bin/python probe_panic.py --rows 200 --abort-after 0     # control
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
PAPER = bytes([0x10, 0xFF, 0x10, 0x03, 0x01])
FEED = bytes([0x1B, 0x4A, 0x50])
MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])
CHUNK = 20
MAX_SAFE_DOTS = 1648

T0 = time.monotonic()
def log(*a): print(f"[{time.monotonic()-T0:6.2f}s]", *a, flush=True)


def gsv0_frame(width_dots, rows):
    wb = (width_dots + 7) // 8
    head = bytes([0x1D, 0x76, 0x30, 0x00,
                  wb & 0xFF, (wb >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])
    return head + (b"\xFF" * (wb * rows))


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=200)
    ap.add_argument("--width", type=int, default=1648)
    ap.add_argument("--abort-after", type=int, default=120,
                    help="abort after N chunks (0 = control, no abort)")
    args = ap.parse_args()
    if args.width > MAX_SAFE_DOTS:
        log("REFUSED width > 1648"); return 3

    frame = gsv0_frame(args.width, args.rows)
    n = (len(frame) + CHUNK - 1) // CHUNK
    log(f"page {args.width}x{args.rows} = {len(frame)} B = {n} chunks; "
        f"abort_after={args.abort_after}")

    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01); ff02 = svc.get_characteristic(FF02); ff03 = svc.get_characteristic(FF03)

    state = {"credit": 0, "ff01": [], "aborted": False}

    def on01(_c, d):
        state["ff01"].append(bytes(d)); log("    FF01 <--", bytes(d).hex(" "))
    def on03(_c, d):
        b = bytes(d)
        if b and b[0] == 0x01 and len(b) >= 2:
            state["credit"] += b[1]
        log("    FF03 <--", b.hex(" "))

    await client.start_notify(ff01, on01)
    await client.start_notify(ff03, on03)
    await asyncio.sleep(1.0)
    log(f"handshake credit={state['credit']}")

    async def wait_credit(need=1, maxw=20.0):
        w = 0.0
        while state["credit"] <= need and w < maxw:
            await asyncio.sleep(0.05); w += 0.05
        return state["credit"] > need

    # job prologue
    for label, cmd in [("paper", PAPER), ("wakeup", WAKEUP), ("enable", ENABLE)]:
        await client.write_gatt_char(ff02, cmd, response=False)
        await asyncio.sleep(0.15)
    log("job started (paper/wakeup/enable)")

    # stream chunks, abort mid-way if requested
    sent = 0
    for i in range(n):
        if args.abort_after and i >= args.abort_after:
            log(f"*** PANIC at chunk {i}/{n} — firing abort sequence ***")
            await client.write_gatt_char(ff02, STOP, response=False); await asyncio.sleep(0.25)
            await client.write_gatt_char(ff02, WAKEUP, response=False); await asyncio.sleep(0.15)
            await client.write_gatt_char(ff02, ENABLE, response=False); await asyncio.sleep(0.25)
            await client.write_gatt_char(ff02, STOP, response=False); await asyncio.sleep(0.5)
            state["aborted"] = True
            break
        if not await wait_credit(need=1):
            log(f"    (no credit at chunk {i})"); break
        state["credit"] -= 1
        await client.write_gatt_char(ff02, frame[i*CHUNK:(i+1)*CHUNK], response=False)
        sent += 1
        if i % max(1, n // 12) == 0:
            log(f"    chunk {i}/{n} credit={state['credit']}")

    if not state["aborted"]:
        for label, cmd in [("feed", FEED), ("stop", STOP)]:
            await client.write_gatt_char(ff02, cmd, response=False)
            await asyncio.sleep(0.2)
        log("job completed (no abort)")

    # liveness after
    await asyncio.sleep(0.5)
    state["ff01"].clear()
    await client.write_gatt_char(ff02, MODEL, response=False)
    await asyncio.sleep(1.5)
    rep = b"".join(state["ff01"])
    log(f"liveness model -> {rep.hex(' ')} {rep.decode('latin1','replace')!r}"
        f"  ({'ALIVE' if b'FICHERO' in rep else 'NO REPLY'})")

    await client.disconnect()
    log(f"done: sent {sent}/{n} chunks, aborted={state['aborted']}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
