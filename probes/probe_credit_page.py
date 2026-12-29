#!/usr/bin/env python3
"""probe_credit_page.py — the credit-gated PAGE test (OPEN-QUESTIONS P0, costs paper).

This is the follow-up to probe_credit.py: instead of just watching the credit stream,
it sends a real raster page and logs every FF03 credit frame with a timestamp, so we can
see whether the write loop stalls when the credit balance hits zero.

Design goals:
  - MINIMAL paper: 1648 dots wide (the real head, safe) and only `--rows` tall
    (default 64 dots ≈ 8 mm). One thin full-black band. Never >1648 dots wide.
  - The sender follows the vendor credit rule as documented (PROTOCOL-6181.md
    "Flow control"): chunk = 20 B, wait for credit > 0 before each chunk, keep 1 in
    reserve (only spend credit-1), abort if no credit for 30 s. We log the balance at
    every step so a stall is visible.
  - Log every FF03 frame (01 NN credit / 02 lo hi MTU) with its timestamp, and the
    credit balance before/after each write, so the stall point (if any) correlates
    with the balance.

Job sequence (hardware-verified, same as probe_width_ink.py / bridge.py):
    paper 10 FF 10 03 01 -> wakeup 00 x12 -> enable 10 FF FE 01
    -> GS v 0 (1D 76 30 00 wLE hLE <wBytes*rows>)
    -> feed 1B 4A 50 -> stop 10 FF FE 45 -> expect AA/OK

Usage:
  ~/fichero-venv/bin/python probe_credit_page.py --address AA4BF518-.. --rows 64
  ~/fichero-venv/bin/python probe_credit_page.py --rows 64 --dry-run     # bytes only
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

CMD_WAKEUP = bytes(12)
CMD_ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
CMD_STOP = bytes([0x10, 0xFF, 0xFE, 0x45])
CMD_FEED = bytes([0x1B, 0x4A, 0x50])
CMD_PAPER = bytes([0x10, 0xFF, 0x10, 0x03, 0x01])

MAX_SAFE_DOTS = 1648      # HARD CLAMP — the real head; wider locks the printer up
CHUNK = 20                # fastble splitWriteNum default (0x14)

T0 = time.monotonic()
def log(*a): print(f"[{time.monotonic()-T0:7.2f}s]", *a, flush=True)


def gsv0_frame(width_dots: int, rows: int) -> bytes:
    """1D 76 30 00 | wLE16 | hLE16 | wBytes*rows of 0xFF (full-black band)."""
    wbytes = (width_dots + 7) // 8
    head = bytes([0x1D, 0x76, 0x30, 0x00,
                  wbytes & 0xFF, (wbytes >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])
    return head + (b"\xFF" * (wbytes * rows))


async def run(args):
    width = args.width
    if width > MAX_SAFE_DOTS or width <= 0:
        log(f"REFUSED: width {width} > {MAX_SAFE_DOTS} (head width) — would lock up")
        return 3

    frame = gsv0_frame(width, args.rows)
    log(f"frame: {width} dots x {args.rows} rows = {len(frame)} B "
        f"({(len(frame))/CHUNK:.0f} chunks of {CHUNK})")

    if args.dry_run:
        log("dry-run bytes: head", frame[:10].hex(" "), "… total", len(frame))
        return 0

    if BleakClient is None:
        log("bleak not installed")
        return 1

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

    credit = {"n": 0, "mtu": None}
    credit_log = []
    replies = []

    def on_ff03(_c, data):
        b = bytes(data)
        t = time.monotonic() - T0
        if b and b[0] == 0x01 and len(b) >= 2:
            credit["n"] += b[1]
            credit_log.append((t, "CREDIT", b.hex(" "), credit["n"]))
            log(f"    FF03 credit {b.hex(' ')} -> balance {credit['n']}")
        elif b and b[0] == 0x02 and len(b) >= 3:
            credit["mtu"] = b[1] | (b[2] << 8)
            credit_log.append((t, "MTU", b.hex(" "), credit["n"]))
            log(f"    FF03 mtu  {b.hex(' ')} -> mtu {credit['mtu']}")
        else:
            credit_log.append((t, "?", b.hex(" "), credit["n"]))

    def on_ff01(_c, data):
        b = bytes(data)
        replies.append(b)
        log(f"    FF01 {b.hex(' ')}")

    svc = client.services.get_service(SERVICE)
    await client.start_notify(svc.get_characteristic(FF01), on_ff01)
    await client.start_notify(svc.get_characteristic(FF03), on_ff03)
    ff02 = svc.get_characteristic(FF02)
    await asyncio.sleep(1.5)
    log(f"after handshake: credit={credit['n']}  (initial grant observed at connect)")

    stalls = []            # (chunk_index, waited_s)
    aborted = False

    async def wait_credit(need: int = 1, max_wait: float = 30.0) -> bool:
        """Wait until balance > need (keep 1 in reserve). Returns False on timeout."""
        waited = 0.0
        while credit["n"] <= need and waited < max_wait:
            await asyncio.sleep(0.05)
            waited += 0.05
        if credit["n"] <= need:
            return False
        return True

    async def write_chunk(data: bytes, idx: int) -> bool:
        nonlocal aborted
        if not await wait_credit(need=1, max_wait=args.credit_timeout):
            log(f"    !! STALL at chunk {idx}: no credit for {args.credit_timeout}s "
                f"(balance={credit['n']})")
            stalls.append((idx, args.credit_timeout))
            aborted = True
            return False
        credit["n"] -= 1
        await client.write_gatt_char(ff02, data, response=False)
        return True

    # ---- job: paper / wakeup / enable ----
    for label, cmd in [("paper", CMD_PAPER), ("wakeup", CMD_WAKEUP), ("enable", CMD_ENABLE)]:
        await client.write_gatt_char(ff02, cmd, response=False)
        log(f"  -> {label}")
        await asyncio.sleep(0.2)

    # ---- raster body: credit-gated 20 B chunks ----
    n_chunks = (len(frame) + CHUNK - 1) // CHUNK
    log(f"sending raster {len(frame)} B in {n_chunks} chunks (credit-gated) ...")
    chunk_credits = []
    for i in range(n_chunks):
        c = frame[i * CHUNK:(i + 1) * CHUNK]
        bal_before = credit["n"]
        ok = await write_chunk(c, i)
        if not ok:
            break
        chunk_credits.append((i, bal_before, credit["n"]))
        if i % max(1, n_chunks // 10) == 0 or i == n_chunks - 1:
            log(f"    chunk {i+1}/{n_chunks}  balance {bal_before} -> {credit['n']}")

    if not aborted:
        for label, cmd in [("feed", CMD_FEED), ("stop", CMD_STOP)]:
            await client.write_gatt_char(ff02, cmd, response=False)
            log(f"  -> {label}")
            await asyncio.sleep(0.2)
        # wait for AA/OK
        waited = 0.0
        while waited < 10.0:
            if b"\xaa" in b"".join(replies) or b"OK" in b"".join(replies):
                break
            await asyncio.sleep(0.2)
            waited += 0.2

    await client.disconnect()

    # ---- summary ----
    log("")
    log("==== SUMMARY ====")
    rep = b"".join(replies)
    log(f"raster chunks sent: {len(chunk_credits)}/{n_chunks}  aborted={aborted}")
    log(f"FF03 frames: {len(credit_log)}  final credit={credit['n']}  mtu={credit['mtu']}")
    ack_ok = (b"\xaa" in rep) or (b"OK" in rep)
    log(f"stop ack: {'AA/OK' if ack_ok else 'MISSING'}  ff01={rep.hex(' ')}")
    if stalls:
        log(f"STALLS: {stalls}")
        log("=> credit ran out mid-page — this is the stall the bleed-web needs to gate on")
    else:
        log("no stall — credit kept up with the whole page (never hit zero)")
    # credit balance trajectory
    if chunk_credits:
        lo = min(b for _, _, b in chunk_credits)
        log(f"min balance before a chunk write: {lo}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--width", type=int, default=1648, help="dots wide (<=1648 hard clamp)")
    ap.add_argument("--rows", type=int, default=64,
                    help="rows tall (64 ≈ 8 mm; keep small — paper)")
    ap.add_argument("--credit-timeout", type=float, default=30.0,
                    help="seconds to wait for credit before declaring a stall")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    sys.exit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
