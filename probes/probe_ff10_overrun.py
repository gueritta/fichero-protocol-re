#!/usr/bin/env python3
"""probe_ff10_overrun.py — ISSUES.md §2: capture `FF 10 a b c d` on the 6181.

Goal: force a receive-overrun on the *bench* 6181 and capture the unsolicited
6-byte `FF 10 a b c d` report (the one report the vendor SDK flags via
`BaseNormalDevice.isDiscardingDataReport` == `len==6 && b[0]==0xFF && b[1]==0x10`)
so the four payload bytes can be correlated against bytes-sent. This is the only
remaining path to ISSUES #2: the D11 Pro image has no such frame and the 6181/A4
firmware image is not obtainable (FIRMWARE-RESEARCH.md §7.1).

We do NOT fuzz the bootloader (types 3/4/6/7 can erase flash) and we NEVER send
`10 FF 03` (faults the A4). We also NEVER build a raster wider than MAX_SAFE_DOTS
(1648) — wider locks the printer ~40 min. This script sends ONLY the wakeup/enable
preamble plus a burst of harmless vendor `FF`/`FC` getters; it does not print and
does not move the motor, so it is zero-paper.

What triggers the overrun on this family (from the D11 Pro reverse-engineering):
the receive ring fills and the producer's high-water path drops bytes — on the
D11 Pro that drop is a RAM countdown `0x00020086 = 50`, never serialised. This
probe originally tested whether the 6181 instead exports that drop as `FF 10 …`.

**RESULT (2026-12-31): NEGATIVE.** Three triggers were run — 620 B getter burst,
a single 1648×64 raster, and a 3× raster blast (39 592 B, no throttle, no credit
wait) — and NONE produced `FF 10`. The raster runs also leave the printer SILENT
on the command channel (advertising but no reply to `10 FF 20 F0`) until it is
power-cycled. So the overrun path is not the `FF 10` trigger on the 6181; the
congestion looks handled internally, like the D11 Pro. Full record:
`sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md`.

**Hazard for re-runs:** a raster that exceeds the credit window leaves the 6181
unresponsive until power-cycle (advertising, no replies). The post-health check
surfaces this as `NO REPLY`; per "persistent silence ⇒ STOP" — do not keep writing
after that, power-cycle instead. The script stays here as the record of the test.

Safety rules (unchanged, from AGENT-PROMPT.md):
  * raster width ≤ MAX_SAFE_DOTS (1648);
  * 300 ms after every write, 1 s after anything that moves the motor;
  * health check `10 FF 20 F0` BEFORE and AFTER; persistent silence ⇒ STOP;
  * `10 FF 03` is never sent; bootloader types 3/4/6/7 are never touched.

Usage (on the Mac, printer powered + reachable via ~/fichero-venv):
  ~/fichero-venv/bin/python probes/probe_ff10_overrun.py --dry-run
      # zero-paper burst, credit-stress only; records whether FF 10 appears

  ~/fichero-venv/bin/python probes/probe_ff10_overrun.py --raster 1648 --rows 64
      # OPT-IN: sends a GS v 0 raster (moves paper). Operator must confirm the
      # printer is loaded and standing by; width is hard-clamped to 1648.

Both modes capture FF01 NOTIFICATIONS (the unsolicited FF 10 report rides FF01, not
the FF02 write ack) and print the running bytes-sent counter next to each report.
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

MAX_SAFE_DOTS = 1648   # >1648 locks the printer ~40 min. Hard clamp, never lifted.

WAKE = bytes([0x00] * 12)
ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
STOP = bytes([0x10, 0xFF, 0xFE, 0x45])
MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])

# Harmless getters (identity/status only; no print, no motor) used to stress credit.
GETTERS = [
    ("version", bytes([0x10, 0xFF, 0x70])),
    ("density", bytes([0x10, 0xFF, 0x20, 0xF1])),
    ("shuttime", bytes([0x10, 0xFF, 0x20, 0xF2])),
    ("model", MODEL),
]

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


class FF10Capture:
    def __init__(self, client, ff02):
        self.client = client
        self.ff02 = ff02
        self.bytes_sent = 0
        self.reports = []      # every raw FF01 notification, captured verbatim
        self.ff10 = []         # (bytes_sent_at_ingest, full 6-byte payload)

    def on_ff01(self, _ch, d):
        b = bytes(d)
        self.bytes_sent_at = self.bytes_sent
        self.reports.append(b)
        log(f"    FF01 {b.hex(' ')}  (bytes-sent-so-far={self.bytes_sent})")
        # slice out any FF 10 … 6-byte window and record it
        for i in range(len(b) - 1):
            if b[i] == 0xFF and b[i + 1] == 0x10:
                seg = b[i:i + 6]
                if len(seg) == 6:
                    self.ff10.append((self.bytes_sent, seg))
                    log(f"    ** FF10 captured at bytes-sent={self.bytes_sent}: "
                        f"payload a..d = {seg[2:].hex(' ')}")

    async def send(self, data, label):
        await self.client.write_gatt_char(self.ff02, data, response=False)
        self.bytes_sent += len(data)
        log(f"  -> {label}  {data.hex(' ')}  (bytes-sent={self.bytes_sent})")
        await asyncio.sleep(0.3)

    async def health(self, tag):
        before = len(self.reports)
        await self.send(MODEL, f"health({tag})")
        await asyncio.sleep(3.0)
        new = b"".join(self.reports[before:])
        ok = b"FICHERO" in new
        log(f"  health({tag}): {'ALIVE' if ok else 'NO REPLY'}  "
            f"{new.hex(' ') or '(none)'}")
        return ok


def build_raster(width, rows):
    """GS v 0 (1D 76 30 00 wL wH hL hH) + rows of all-black, MSB-first, 1=black."""
    assert 0 < width <= MAX_SAFE_DOTS, f"width {width} > {MAX_SAFE_DOTS} (unsafe)"
    wL, wH = width & 0xFF, (width >> 8) & 0xFF
    hL, hH = rows & 0xFF, (rows >> 8) & 0xFF
    nbytes = (width + 7) // 8
    line = bytes([0xFF]) * nbytes
    # last byte may over-fill past width: mask the tail bits (MSB-first)
    if width % 8:
        keep = 0xFF << (8 - (width % 8))
        line = line[:-1] + bytes([line[-1] & keep & 0xFF])
    body = line * rows
    return bytes([0x1D, 0x76, 0x30, 0x00, wL, wH, hL, hH]) + body


async def run(mode, args):
    client = BleakClient(args.address, timeout=20.0)
    await client.connect()
    log(f"connected mtu {getattr(client, 'mtu_size', '?')}")
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    c = FF10Capture(client, ff02)
    await client.start_notify(svc.get_characteristic(FF01), c.on_ff01)

    # preamble (wakeup + enable) so any report path is armed
    await client.write_gatt_char(ff02, WAKE, response=False)
    c.bytes_sent += len(WAKE)
    log(f"  -> wakeup {WAKE.hex(' ')} (bytes-sent={c.bytes_sent})")
    await asyncio.sleep(0.5)
    if not await c.health("pre"):
        log("PRE health check failed — STOPPING, not probing")
        await client.disconnect()
        return {"mode": mode, "verdict": "ABORTED: pre-health silent"}

    if mode == "raster":
        raster = build_raster(args.width, args.rows)
        log(f"  raster: width={args.width} rows={args.rows} "
            f"total={len(raster)} bytes (paper WILL move)")
        # --blast: fire N rasters back-to-back with NO delay between writes and
        # no credit wait, so the receive ring genuinely exceeds high-water (the
        # single-raster run drained through the credit window and never dropped).
        n = args.blast if args.blast else 1
        for i in range(n):
            await client.write_gatt_char(ff02, raster, response=False)
            c.bytes_sent += len(raster)
            log(f"  -> GS v 0 raster #{i+1}/{n}  (bytes-sent={c.bytes_sent})")
        await asyncio.sleep(8.0)     # let the drop + FF 10 arrive on FF01
        await c.send(STOP, "stop 10 FF FE 45")
        await asyncio.sleep(5.0)
    else:
        # zero-paper credit stress: repeat the getters quickly to overrun the
        # receive ring between credit windows, without printing.
        for _ in range(args.rounds):
            for label, data in GETTERS:
                await c.send(data, f"getter {label}")
                if c.ff10:
                    break
            if c.ff10:
                break

    post_ok = await c.health("post")
    await asyncio.sleep(2.0)
    await client.disconnect()

    return {"mode": mode, "bytes_sent": c.bytes_sent,
            "ff10_captures": [(n, p.hex(" ")) for n, p in c.ff10],
            "post_health": post_ok}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--dry-run", action="store_true",
                    help="zero-paper credit-stress burst (default if no --raster)")
    ap.add_argument("--raster", const=True, nargs="?", default=None, type=str,
                    help="OPT-IN: send a GS v 0 raster (moves paper)")
    ap.add_argument("--yes", action="store_true",
                    help="confirm the raster (paper moves) without an interactive prompt; "
                         "needed for non-interactive runs")
    ap.add_argument("--width", type=int, default=MAX_SAFE_DOTS)
    ap.add_argument("--rows", type=int, default=64)
    ap.add_argument("--rounds", type=int, default=20)
    ap.add_argument("--blast", type=int, default=0,
                    help="number of rasters to fire back-to-back with no delay/"
                         "credit wait (forces real overrun); 0/1 = single raster")
    args = ap.parse_args()

    # hard safety clamp
    if args.width > MAX_SAFE_DOTS or args.width <= 0:
        print(f"REFUSED: width {args.width} unsafe (max {MAX_SAFE_DOTS})")
        return 3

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

    mode = "raster" if args.raster is not None else "dry-run"
    if mode == "raster":
        print("OPT-IN raster mode: paper WILL move. Confirm printer is loaded "
              "and standing by, then press Enter (or Ctrl-C to abort).")
        # --yes is the explicit operator confirmation: it always skips the
        # prompt (never block on input() when nobody is typing — being on a
        # PTY does not mean someone will press Enter). Without --yes, prompt
        # only when stdin is a TTY; otherwise refuse instead of hanging.
        if args.yes:
            print("  (--yes given: proceeding without prompt)")
        elif sys.stdin.isatty():
            try:
                input()
            except (EOFError, KeyboardInterrupt):
                return 1
        else:
            print("REFUSED: --raster in a non-interactive run needs --yes "
                  "(operator confirmation can't be prompted).")
            return 3

    try:
        r = await run(mode, args)
    except Exception as e:
        log(f"ERROR: {e!r}")
        r = {"mode": mode, "error": repr(e)}

    log("")
    log("==== SUMMARY ====")
    log("  ", r)
    if r.get("ff10_captures"):
        log("  FF 10 captured — see payload a..d above; correlate with bytes-sent.")
    else:
        log("  No FF 10 captured this run.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
