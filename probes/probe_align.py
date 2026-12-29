#!/usr/bin/env python3
"""probe_align.py — is the 1648-dot raster mapped to the head's left edge, or centred/offset?

The mystery: two identical full-black 1648-dot bands printed, but the uninked strip
(~4 mm) appeared on one side, then the other — with the paper NOT moved. So the printer
may map the raster onto a wider head with its own alignment state.

Test: print a raster that is BLACK ONLY in the leftmost N dots (default 64), white
elsewhere, at the full 1648-dot width. Then look at WHERE the black appears:

    |████        white...                 |   <- raster drawn from head's left edge
     |████     white...                   |   <- raster offset (head wider than 1648)
     |      ...white          ████|          <- mirrored / right-aligned

A second stripe has black only in the RIGHTMOST N dots, as a cross-check.

Minimal paper: --rows 16 (~2 mm) each, two stripes.

Usage:
  ~/fichero-venv/bin/python probes/probe_align.py --rows 16
  ~/fichero-venv/bin/python probes/probe_align.py --rows 16 --dots 64 --dry-run
"""
import argparse
import asyncio
import sys
import time

try:
    from bleak import BleakClient
except ImportError:
    BleakClient = None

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


def gsv0_header(wbytes, rows):
    return bytes([0x1D, 0x76, 0x30, 0x00,
                  wbytes & 0xFF, (wbytes >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])


def mark_bits(width_dots, rows, first=None, last=None):
    """row of `width_dots` bits, MSB-first: black only in the first `first` dots and/or
    the last `last` dots. Returns wbytes*rows bytes."""
    wbytes = (width_dots + 7) // 8
    row = bytearray(wbytes)
    for x in range(width_dots):
        black = (first is not None and x < first) or (last is not None and x >= width_dots - last)
        if black:
            row[x >> 3] |= 0x80 >> (x & 7)
    return bytes(row) * rows


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", type=int, default=1648)
    ap.add_argument("--rows", type=int, default=16, help="16 ≈ 2 mm")
    ap.add_argument("--dots", type=int, default=64, help="how many dots of black")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.width > MAX_SAFE_DOTS:
        log("REFUSED width > 1648"); return 3

    wbytes = (args.width + 7) // 8
    hdr = gsv0_header(wbytes, args.rows)
    left = hdr + mark_bits(args.width, args.rows, first=args.dots)
    right = hdr + mark_bits(args.width, args.rows, last=args.dots)
    log(f"stripe1: {args.dots} black dots at the LEFT  of a {args.width}-dot row "
        f"({len(left)} B, {args.rows} rows)")
    log(f"stripe2: {args.dots} black dots at the RIGHT of a {args.width}-dot row "
        f"({len(right)} B, {args.rows} rows)")
    log(f"expect: ink at the left edge, then at the right edge — if the raster maps "
        f"from the head's left edge")

    if args.dry_run:
        log("dry-run: hdr", hdr.hex(" "), "| left row[:8]", mark_bits(args.width, args.rows, first=args.dots)[:8].hex(" "))
        return 0
    if BleakClient is None:
        log("bleak not installed"); return 1

    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01); ff02 = svc.get_characteristic(FF02); ff03 = svc.get_characteristic(FF03)

    st = {"credit": 0, "ff01": []}
    def on01(_c, d): st["ff01"].append(bytes(d)); log("    FF01 <--", bytes(d).hex(" "))
    def on03(_c, d):
        b = bytes(d)
        if b and b[0] == 0x01 and len(b) >= 2: st["credit"] += b[1]
    await client.start_notify(ff01, on01); await client.start_notify(ff03, on03)
    await asyncio.sleep(1.0)
    log(f"handshake credit={st['credit']}")

    async def wait_credit(maxw=20.0):
        w = 0.0
        while st["credit"] <= 1 and w < maxw:
            await asyncio.sleep(0.05); w += 0.05
        return st["credit"] > 1

    async def send_job(frame, tag):
        for label, cmd in [("paper", PAPER), ("wakeup", WAKEUP), ("enable", ENABLE)]:
            await client.write_gatt_char(ff02, cmd, response=False); await asyncio.sleep(0.15)
        n = (len(frame) + CHUNK - 1) // CHUNK
        for i in range(n):
            if not await wait_credit():
                log(f"    no credit at chunk {i}"); break
            st["credit"] -= 1
            await client.write_gatt_char(ff02, frame[i*CHUNK:(i+1)*CHUNK], response=False)
        await asyncio.sleep(0.15)
        await client.write_gatt_char(ff02, FEED, response=False); await asyncio.sleep(0.15)
        await client.write_gatt_char(ff02, STOP, response=False); await asyncio.sleep(0.8)
        log(f"  {tag}: sent {n} chunks, ack seen={b'\\xaa' in b''.join(st['ff01'])}")

    await send_job(left, "LEFT-dots stripe")
    await asyncio.sleep(1.0)
    st["ff01"].clear()
    await send_job(right, "RIGHT-dots stripe")

    await asyncio.sleep(0.5)
    st["ff01"].clear()
    await client.write_gatt_char(ff02, MODEL, response=False); await asyncio.sleep(1.2)
    rep = b"".join(st["ff01"])
    log(f"liveness: {rep.hex(' ')} {'ALIVE' if b'FICHERO' in rep else 'NO REPLY'}")

    await client.disconnect()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
