#!/usr/bin/env python3
"""probe_width_ink.py — physical ink-width test at each candidate head width.

Prints ONE thin full-black stripe per candidate width so you can measure with a
ruler where the ink physically lands.  Deliberately MINIMAL PAPER: the stripe is
only `--rows` dots tall (default 16 dots ≈ 2 mm at 203 dpi), with no label body
and the shortest feed we can get away with.

This answers the borderless question left open in PRINT-SCALE-FIX-CHANGES.md
("Audit list" #5/#6) and the 1648-vs-1678-vs-1616 debate:
  - render the same full-width black bar at each widthDots
  - measure the printed bar with a ruler
  - ink reaching both paper edges at 1648 -> full-head borderless is 1648
  - ink stopping short / white margins      -> that width is not the head

Job sequence (hardware-verified, same as bridge.py print_pages):
    wakeup 00 x 12  ->  enable 10 FF FE 01  ->  paper type 10 FF 10 03 01
    ->  (optional density 10 FF 10 00 d)
    ->  GS v 0 : 1D 76 30 00 wL wH hL hH <wBytes*rows>   (all 0xFF = black)
    ->  feed 1B 4A <n>  ->  stop 10 FF FE 45  ->  expect AA / OK

Usage:
  ~/fichero-venv/bin/python probe_width_ink.py --widths 1648,1678
  ~/fichero-venv/bin/python probe_width_ink.py --widths 1648,1678 --rows 16
  ~/fichero-venv/bin/python probe_width_ink.py --address 98:52:.. --dry-run

--dry-run prints the exact bytes (headers + first/last raster row) without
opening the BLE link, so the raster can be sanity-checked offline.
"""
import argparse
import asyncio
import sys
import time

try:
    from bleak import BleakClient, BleakScanner
except ImportError:  # allow --dry-run without bleak
    BleakClient = BleakScanner = None

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"

CMD_WAKEUP = bytes(12)
CMD_ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
CMD_STOP = bytes([0x10, 0xFF, 0xFE, 0x45])

# HARD SAFETY CLAMP — never send more than this many dots per row.
# 1648 = the 6181's real head width (206 B/row); it printed and acked OK live.
# Sending MORE (1678/1700/1702) makes the printer refuse credit and then lock up
# (BSOD: button/lid/USB-C all dead until power-cycle) — see PRINT-SCALE-FIX-CHANGES §5.
MAX_SAFE_DOTS = 1648


def CMD_PAPER_TYPE(n: int) -> bytes:
    return bytes([0x10, 0xFF, 0x10, 0x03, n & 0xFF])


def CMD_DENSITY(d: int) -> bytes:
    return bytes([0x10, 0xFF, 0x10, 0x00, d & 0xFF])


def CMD_FEED(n: int = 0x50) -> bytes:
    # 1B 4A <n>  default 0x50=80 (the verified job feed). A smaller n = less paper.
    return bytes([0x1B, 0x4A, n & 0xFF])


def gsv0_header(wbytes: int, rows: int) -> bytes:
    return bytes([0x1D, 0x76, 0x30, 0x00,
                  wbytes & 0xFF, (wbytes >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])


def black_bar(width_dots: int, rows: int) -> bytes:
    """One full-width, full-black bar: wBytes*rows of 0xFF (1=black, MSB first).
    The last partial byte is masked so only `width_dots` bits are set."""
    wbytes = (width_dots + 7) // 8
    full = b"\xFF" * wbytes
    # mask off unused trailing bits in the last byte when width isn't a multiple of 8
    rem = width_dots % 8
    if rem:
        last = (0xFF << (8 - rem)) & 0xFF
        row = full[:-1] + bytes([last])
    else:
        row = full
    return row * rows


T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


def build_job(width_dots: int, rows: int, density: int | None,
              feed_n: int) -> list[tuple[str, bytes, bool]]:
    """Return [(label, bytes, use_credit)] for one width's tiny stripe job."""
    wbytes = (width_dots + 7) // 8
    hdr = gsv0_header(wbytes, rows)
    bar = black_bar(width_dots, rows)
    job = [
        ("wakeup", CMD_WAKEUP, False),
        ("enable", CMD_ENABLE, False),
        ("paper type", CMD_PAPER_TYPE(1), False),
    ]
    if density is not None:
        job.append((f"density {density}", CMD_DENSITY(density), False))
    job += [
        ("raster header", hdr, False),
        ("raster body", bar, True),
        ("feed", CMD_FEED(feed_n), False),
        ("stop", CMD_STOP, False),
    ]
    return job


async def run(args):
    widths = args.widths

    if args.dry_run:
        for w in widths:
            log(f"--- width={w} dots ({w*25.4/203:.1f} mm) ---")
            for label, data, credit in build_job(w, args.rows, args.density, args.feed):
                show = data if len(data) <= 24 else data[:8] + b"..." + data[-4:]
                log(f"  {label:<14} {len(data):>6} B  {show.hex(' ')}"
                    + ("  (credit-gated)" if credit else ""))
        return 0

    if BleakClient is None:
        log("bleak not installed — cannot run live (use --dry-run to inspect bytes)")
        return 1

    addr = args.address
    if not addr:
        log("scanning 8s ...")
        found = await BleakScanner.discover(timeout=8.0, return_adv=True)
        for key, val in found.items():
            dev = val[0] if isinstance(val, tuple) else key
            n = getattr(dev, "name", None) or ""
            if "FICHERO" in n.upper():
                addr = getattr(dev, "address", None) or str(key)
                log("target", n, addr)
                break
    if not addr:
        log("no printer found")
        return 1

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log("connected, mtu:", getattr(client, "mtu_size", "?"))

    replies = []
    credit = {"n": 0}

    def on_reply(_ch, data):
        replies.append(bytes(data))
        log(f"    ff01: {bytes(data).hex(' ')}")

    def on_credit(_ch, data):
        b = bytes(data)
        if b and b[0] == 0x01 and len(b) >= 2:
            credit["n"] += b[1]
        log(f"    ff03: {b.hex(' ')}")

    svc = client.services.get_service(SERVICE)
    await client.start_notify(svc.get_characteristic(FF01), on_reply)
    await client.start_notify(svc.get_characteristic(FF03), on_credit)
    ff02 = svc.get_characteristic(FF02)
    await asyncio.sleep(2.0)
    log(f"handshake: credit={credit['n']}")

    async def write(data, use_credit=False):
        if use_credit:
            # gate on available credit; wait up to 3 s for the first grant
            waited = 0.0
            while credit["n"] <= 0 and waited < 3.0:
                await asyncio.sleep(0.1)
                waited += 0.1
            if credit["n"] <= 0:
                log("    !! no credit — aborting this width")
                return False
            credit["n"] -= 1
        await client.write_gatt_char(ff02, data, response=False)
        return True

    def stop_ack(rep: bytes) -> bool:
        return b"\xaa" in rep or b"OK" in rep

    for w in widths:
        log(f"=== printing width={w} dots ({w*25.4/203:.1f} mm), {args.rows} rows (~{args.rows*25.4/203:.1f} mm) ===")
        credit["n"] = 0
        replies.clear()
        ok = True
        for label, data, credit_gated in build_job(w, args.rows, args.density, args.feed):
            ok = await write(data, credit_gated)
            if not ok:
                break
            await asyncio.sleep(0.15 if not credit_gated else 0.05)
        # wait for stop ack
        waited = 0.0
        while not stop_ack(b"".join(replies)) and waited < 10.0:
            await asyncio.sleep(0.2)
            waited += 0.2
        rep = b"".join(replies)
        log(f"    ack: {'OK' if stop_ack(rep) else 'MISSING'} ({rep.hex(' ')})")
        log("    -> measure the printed black bar width with a ruler")
        await asyncio.sleep(args.gap)

    await client.disconnect()
    log("disconnected")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--widths", type=lambda s: [int(x) for x in s.split(",")],
                    default="1648",
                    help="comma list of dot widths to print (must be <= 1648)")
    ap.add_argument("--rows", type=int, default=16,
                    help="height of the stripe in dots (16 ≈ 2 mm) — keep small")
    ap.add_argument("--density", type=int, default=5,
                    help="burn density 0..5 (default 5 = darkest, easiest to read)")
    ap.add_argument("--feed", type=int, default=0x50,
                    help="feed byte for 1B 4A <n> (0x50=80 default; smaller=less paper)")
    ap.add_argument("--gap", type=float, default=3.0,
                    help="seconds between width jobs (let the head cool/move)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print exact bytes without touching BLE")
    args = ap.parse_args()
    # HARD CLAMP: refuse any width above the real head width — over-width raster
    # bricks the printer (no credit, then unresponsive to button/lid/USB-C).
    bad = [w for w in args.widths if w > MAX_SAFE_DOTS or w <= 0]
    if bad:
        print(f"REFUSED: widths {bad} are unsafe (must be 1..{MAX_SAFE_DOTS} dots). "
              f"The 6181 head is {MAX_SAFE_DOTS} dots; sending more locks the printer up.",
              file=sys.stderr, flush=True)
        sys.exit(3)
    sys.exit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
