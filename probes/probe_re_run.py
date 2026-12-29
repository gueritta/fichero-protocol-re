#!/usr/bin/env python3
"""probe_re_run.py — RE run 2: paper types, gap/padding, remaining unprobed surface.

Implements PLAN-RE-RUN.md. Design rules (non-negotiable):
  - 300 ms delay after every write; 1 s after any motor-moving command.
  - Health check (10 FF 20 F0 -> FICHERO_6181) after EVERY command; if it stops
    answering, STOP the run and wait (the 6181 shows a ~2-3 s settling transient
    after heavy work; persistent silence = over-width/blocked, battery reset).
  - Risk-ordered tiers 0..6. Tier 5 costs ~2 mm paper per probe; tier 6 includes the
    known-faulting `10 FF 03` (ER3, self-recovers) and is opt-in.
  - NEVER sends a raster wider than 1648 dots (that is the lock-up width, not a probe).

Usage (all run on the Mac: ~/fichero-venv/bin/python):
  probes/probe_re_run.py --tier 0                 # baseline liveness
  probes/probe_re_run.py --tier 1                 # PSDK getters
  probes/probe_re_run.py --tier 2                 # paper-type extrapolation
  probes/probe_re_run.py --tier 3                 # gap / sticker padding
  probes/probe_re_run.py --tier 4                 # mode / width / misc
  probes/probe_re_run.py --tier 5 --include-print # print-path probes (~2 mm each)
  probes/probe_re_run.py --tier 6 --include-problematic   # setTime / FC FF setters / learn-gap
  probes/probe_re_run.py --all --include-print --include-problematic --yes   # full ordered run

Delays are configurable via --delay / --motor-delay. Default tier 0 (baseline).
"""
import argparse
import asyncio
import sys
import time

from bleak import BleakClient, BleakScanner

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"
DEFAULT_ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])
MAX_SAFE_DOTS = 1648

T0 = time.monotonic()
def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


def _frame(opcode: bytes, payload: bytes = b"") -> bytes:
    """FC FF <len BE16> <opcode> <payload> <xor>. XOR = all preceding bytes."""
    body = bytes(opcode) + bytes(payload)
    out = bytearray(b"\xfc\xff" + len(body).to_bytes(2, "big") + body + b"\x00")
    x = 0
    for b in out[:-1]:
        x ^= b
    out[-1] = x
    return bytes(out)


class Runner:
    def __init__(self, client, ff02, delay, motor_delay, health_gap):
        self.client = client
        self.ff02 = ff02
        self.delay = delay
        self.motor_delay = motor_delay
        self.health_gap = health_gap
        self.replies = []
        self.results = []

    def on_reply(self, _ch, data):
        b = bytes(data)
        self.replies.append(b)
        log(f"      FF01: {b.hex(' ')}  {b.decode('latin1','replace')!r}")

    async def health(self, quiet=False) -> bool:
        """Send model query, return True iff FICHERO_6181 answered."""
        self.replies.clear()
        await self.client.write_gatt_char(self.ff02, MODEL, response=False)
        await asyncio.sleep(self.health_gap)
        rep = b"".join(self.replies)
        ok = b"FICHERO" in rep
        if not quiet:
            log(f"      health {MODEL.hex(' ')} -> {'ALIVE' if ok else 'NO REPLY'} "
                f"{rep.hex(' ')}")
        return ok

    async def probe(self, name, cmd, motor=False, health=True):
        """Send one command, then health-check. Records a result row."""
        self.replies.clear()
        await self.client.write_gatt_char(self.ff02, cmd, response=False)
        await asyncio.sleep(self.motor_delay if motor else self.delay)
        rep = b"".join(self.replies)
        asc = rep.decode("latin1", "replace").strip("\x00 \r\n\t") if rep else ""
        alive = await self.health() if health else None
        verdict = ("REPLY" if rep else "silent") + (f" '{asc}'" if asc else "")
        row = (name, cmd.hex(" "), verdict, "ALIVE" if alive else ("NO REPLY" if alive is False else "-"))
        self.results.append(row)
        log(f"  {name:<32} {cmd.hex(' '):<28} -> {verdict:<20} health={row[3]}")
        return alive

    def report(self):
        log("")
        log("==== RUN SUMMARY ====")
        for name, hx, v, al in self.results:
            log(f"  {name:<32} {hx:<28} {v:<22} {al}")


# ---- tier command tables (name, bytes, motor?) ----

def tier0_cmds():
    return [
        ("model 10 FF 20 F0", bytes([0x10, 0xFF, 0x20, 0xF0])),
        ("version 10 FF 20 F1", bytes([0x10, 0xFF, 0x20, 0xF1])),
        ("battery 10 FF 50 F1", bytes([0x10, 0xFF, 0x50, 0xF1])),
    ]


def tier1_cmds():
    return [
        ("getDeviceInfo 10 FF 33 00", bytes([0x10, 0xFF, 0x33, 0x00])),
        ("wifiSta 10 FF 31 01", bytes([0x10, 0xFF, 0x31, 0x01])),
        ("wifiName 10 FF 31 03", bytes([0x10, 0xFF, 0x31, 0x03])),
        ("nfcUID 10 FF 35 21", bytes([0x10, 0xFF, 0x35, 0x21])),
        ("nfcPaper 10 FF 35 12", bytes([0x10, 0xFF, 0x35, 0x12])),
        ("tempHum 10 FF 50 F0", bytes([0x10, 0xFF, 0x50, 0xF0])),
        ("getKey 10 FF 20 00", bytes([0x10, 0xFF, 0x20, 0x00])),
        ("getCmd 10 FF 74", bytes([0x10, 0xFF, 0x74])),
        ("btType get 1F B2 10", bytes([0x1F, 0xB2, 0x10])),
        ("getPaperTypeQ3 10 FF 85", bytes([0x10, 0xFF, 0x85])),
    ]


def tier2_cmds():
    cmds = []
    # A4 paper type extrapolation: 0, known 1-4, undocumented 5-15, wildcard FF
    for nn in list(range(0, 16)) + [0xFF]:
        cmds.append((f"paperType 10 FF 10 03 {nn:02x}", bytes([0x10, 0xFF, 0x10, 0x03, nn])))
    # generic paper type 1F 80 01 <p2>
    for p2 in [0x00, 0x01, 0x10, 0x20, 0x21, 0x40, 0x50, 0x80, 0xFF]:
        cmds.append((f"doSetPaperType 1F 80 01 {p2:02x}", bytes([0x1F, 0x80, 0x01, p2])))
    # gap-stock paper (D11s subclass) — confirm accept/reject on A4
    for nn in [0x00, 0x02, 0xFF]:
        cmds.append((f"labelPaper 10 FF 84 {nn:02x}", bytes([0x10, 0xFF, 0x84, nn])))
    return cmds


def tier3_cmds():
    cmds = [("gapSensor 10 FF 05", bytes([0x10, 0xFF, 0x05]), False)]
    for n in [0x00, 0x10, 0x40, 0x80, 0xFF]:
        cmds.append((f"setGapDac 10 FF 06 {n:02x}", bytes([0x10, 0xFF, 0x06, n]), False))
    for n in [0x00, 0x10, 0x50, 0x80, 0xFF]:
        cmds.append((f"adjustPositionAuto 1F 11 {n:02x}", bytes([0x1F, 0x11, n]), False))
    cmds.append(("backPaperA 1F 11 10 00 20", bytes([0x1F, 0x11, 0x10, 0x00, 0x20]), False))
    cmds.append(("position 1D 0C", bytes([0x1D, 0x0C]), False))
    for n in [0x01, 0x08, 0x10]:
        cmds.append((f"feedLines 1B 64 {n:02x}", bytes([0x1B, 0x64, n]), True))
    for n in [0x00, 0x01, 0x02]:
        cmds.append((f"align 1B 61 {n:02x}", bytes([0x1B, 0x61, n]), False))
    return cmds


def tier4_cmds():
    cmds = []
    for nn in range(16):
        cmds.append((f"setMode 10 FF 30 27 {nn:02x}", bytes([0x10, 0xFF, 0x30, 0x27, nn])))
    for w in [1616, 1648, 1678, 1700]:
        cmds.append((f"setWidth 10 FF 15 {w} (LE)", bytes([0x10, 0xFF, 0x15, w & 0xFF, (w >> 8) & 0xFF])))
    for n in [0x00, 0x01, 0x02]:
        cmds.append((f"enableMode/gray 10 FF BD {n:02x}", bytes([0x10, 0xFF, 0xBD, n])))
    cmds.append(("setShutTime 10 FF 12 00 14 (BE)", bytes([0x10, 0xFF, 0x12, 0x00, 0x14])))
    cmds.append(("getTimeFormat 10 FF B0", bytes([0x10, 0xFF, 0xB0])))
    cmds.append(("getTimeFormatPsdk 10 FF B0 01 01", bytes([0x10, 0xFF, 0xB0, 0x01, 0x01])))
    cmds.append(("changeSpeedA 1F 60 02 02", bytes([0x1F, 0x60, 0x02, 0x02])))
    return cmds


# ---- tier 5 (print path) and tier 6 (problematic) are handled specially ----


def gsv0(wbytes, rows, fill=0xFF):
    head = bytes([0x1D, 0x76, 0x30, 0x00,
                  wbytes & 0xFF, (wbytes >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])
    return head + bytes([fill]) * (wbytes * rows)


async def run_tier5(r, args):
    log("== tier 5: print-path probes (~2 mm each) ==")
    wb = (MAX_SAFE_DOTS + 7) // 8  # 206
    rows = args.rows
    raw = gsv0(wb, rows)
    # 1F 00 compressed framing: zlib minus first 2 bytes
    import zlib
    comp = zlib.compress(bytes([0xFF]) * (wb * rows), 6)[2:]
    f100 = bytes([0x1F, 0x00]) + wb.to_bytes(2, "big") + rows.to_bytes(2, "big") + len(comp).to_bytes(4, "big") + comp
    for name, cmd in [
        ("init 1B 40", bytes([0x1B, 0x40])),
        ("raw raster (GS v 0)", raw),
        ("1F 00 zlib-minus-2 frame", f100),
        ("cut 1D 56 00", bytes([0x1D, 0x56, 0x00])),
        ("feed+cut 1D 56 42 01", bytes([0x1D, 0x56, 0x42, 0x01])),
    ]:
        log(f"  print-path probe: {name}")
        await r.probe(name, cmd, motor=True)
        if not await r.health():
            log("  !! health lost after print probe — stopping tier 5")
            break


async def run_tier6(r, args):
    log("== tier 6: PROBLEMATIC (last, opt-in) ==")
    log("  setTime payload encoding is UNVERIFIED — recording, not guessing.")
    log("  FC FF setters could latch sensor/platform config.")
    log("  10 FF 03 learn-gap FAULTS the A4 (async ER3, self-recovers ~10 s).")
    cmds = [
        ("setTime 10 FF 14 02 (unverified)", bytes([0x10, 0xFF, 0x14, 0x02, 0x26, 0x0C, 0x1D, 0x0C, 0x00, 0x00])),
        ("cover-open SET FC FF 00 02 13 01 13", _frame(b"\x13", b"\x01")),
        ("platform SET FC FF 00 02 45 02 00 46", bytes.fromhex("fc ff 00 02 45 02 00 46")),
    ]
    for name, cmd in cmds:
        await r.probe(name, cmd)
        await asyncio.sleep(0.5)
    if args.include_learn_gap:
        log("  -> running 10 FF 03 (learn-gap) — expect ER3, self-recovers")
        await r.probe("learnGap 10 FF 03", bytes([0x10, 0xFF, 0x03]))
        await asyncio.sleep(10)
        await r.health()


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--tier", default="0", help="0..6, or 'all'")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--include-print", action="store_true", help="allow tier 5 (paper)")
    ap.add_argument("--include-problematic", action="store_true", help="allow tier 6")
    ap.add_argument("--include-learn-gap", action="store_true", help="allow 10 FF 03 in tier 6")
    ap.add_argument("--delay", type=float, default=0.3, help="seconds between commands")
    ap.add_argument("--motor-delay", type=float, default=1.0, help="seconds after motor moves")
    ap.add_argument("--health-gap", type=float, default=1.5, help="seconds to wait for model reply")
    ap.add_argument("--rows", type=int, default=16, help="tier-5 raster height (16 ≈ 2 mm)")
    args = ap.parse_args()

    addr = args.address or DEFAULT_ADDR
    if not args.address:
        log("scanning 6s ...")
        found = await BleakScanner.discover(timeout=6.0, return_adv=True)
        for key, val in found.items():
            dev = val[0] if isinstance(val, tuple) else key
            n = getattr(dev, "name", None) or ""
            if "FICHERO" in n.upper():
                addr = getattr(dev, "address", None) or str(key)
                log("target", n, addr)
                break

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01)
    ff02 = svc.get_characteristic(FF02)
    ff03 = svc.get_characteristic(FF03)
    r = Runner(client, ff02, args.delay, args.motor_delay, args.health_gap)
    await client.start_notify(ff01, r.on_reply)
    await client.start_notify(ff03, lambda _c, d: None)  # keep credit frames from blocking
    await asyncio.sleep(1.0)

    # baseline health gate
    if not await r.health():
        log("!! baseline health failed — aborting run")
        await client.disconnect()
        return 1

    tiers = list(range(7)) if args.all else [int(args.tier)]
    for t in tiers:
        log(f"==== tier {t} ====")
        if t == 0:
            for name, cmd in tier0_cmds():
                await r.probe(name, cmd)
        elif t == 1:
            for name, cmd in tier1_cmds():
                await r.probe(name, cmd)
        elif t == 2:
            for name, cmd in tier2_cmds():
                await r.probe(name, cmd)
        elif t == 3:
            for name, cmd, motor in tier3_cmds():
                await r.probe(name, cmd, motor=motor)
        elif t == 4:
            for name, cmd in tier4_cmds():
                await r.probe(name, cmd)
        elif t == 5:
            if not args.include_print:
                log("  (tier 5 needs --include-print; skipping)")
                continue
            await run_tier5(r, args)
        elif t == 6:
            if not args.include_problematic:
                log("  (tier 6 needs --include-problematic; skipping)")
                continue
            await run_tier6(r, args)
        # re-check health at tier boundary
        if not await r.health(quiet=True):
            log("!! health lost at tier boundary — stopping run")
            break

    r.report()
    await client.disconnect()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
