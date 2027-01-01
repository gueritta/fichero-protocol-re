#!/usr/bin/env python3
"""probe_psdk_leftovers.py — W2 / Bench session A: PSDK-leftover sweep (ZERO PAPER).

Covers the commands the 2026-12-29 tier-1 sweep did NOT send, plus the
`10 FF 40` status-getter re-pin (idle vs cover-open) that the C1/C2 probes
left contradictory (`00` idle / `06` cover-open vs "silent" in the sweep).

Sent (in this order, one BLE connection, 300 ms after every write, health
check `10 FF 20 F0` after EVERY probe):

  OpenScreenArg  10 FF 60 00 / 10 FF 60 01   (never sent before)
  ENfcPaper      10 FF 35 12                 (re-test; silent 2026-12-29)
  ENfcUID        10 FF 35 21                 (re-test; silent 2026-12-29)
  ENfcUsedLength 10 FF 35 22                 (untested)
  ENfcRestLength 10 FF 35 23                 (untested)
  BT-type GET    1F B2 10                    (READ ONLY — never 1F B2 11)
  BT-MAC         10 FF 20 F3                 (untested candidate)
  status         10 FF 40 x5  idle
  status         10 FF 40 x5  cover-open     (operator opens the cover on cue)

ZERO PAPER: no raster, no feed, no rewind, nothing that moves the motor.
Refused on sight (asserted, never sent): `10 FF 03` (faults the A4),
`1F B2 11` (BT-type SET), `1F 90 01 nn` (write), any raster.

Usage (Mac, printer on, operator present for the cover half):
  ~/fichero-venv/bin/python probes/probe_psdk_leftovers.py
  ~/fichero-venv/bin/python probes/probe_psdk_leftovers.py --skip-cover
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

HEALTH = bytes([0x10, 0xFF, 0x20, 0xF0])   # -> "FICHERO_6181"
STATUS = bytes([0x10, 0xFF, 0x40])

WRITE_SETTLE = 0.3    # §2 pacing: never 0 ms after a write
HEALTH_WAIT = 2.0     # health getter answers in 0.04-0.07 s; 2 s is generous
COVER_WINDOW = 12.0   # operator time to open the cover (keep the window short)

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:6.1f}s]", *a, flush=True)


# --- hard safety gate: these byte patterns must never leave this script ------
FORBIDDEN = [
    (bytes([0x10, 0xFF, 0x03]), "10 FF 03 (ELearnLabelGap) faults the A4"),
    (bytes([0x1F, 0xB2, 0x11]), "1F B2 11 is the BT-type SET"),
    (bytes([0x1F, 0x90, 0x01]), "1F 90 01 nn is a write"),
]


def _assert_safe(cmd: bytes) -> bytes:
    for pat, why in FORBIDDEN:
        if cmd.startswith(pat):
            raise SystemExit(f"REFUSED: {cmd.hex(' ')} — {why}")
    return cmd


class Probe:
    def __init__(self, client, ff02, timeout):
        self.client = client
        self.ff02 = ff02
        self.timeout = timeout
        self.ff01 = []
        self.ff03 = []

    def on_ff01(self, _ch, data):
        b = bytes(data)
        self.ff01.append(b)
        log(f"      FF01 <-- {b.hex(' ')}  {b.decode('latin1','replace')!r}")

    def on_ff03(self, _ch, data):
        b = bytes(data)
        self.ff03.append(b)
        log(f"      FF03 <-- {b.hex(' ')}")

    async def ask(self, cmd: bytes, wait: float | None = None) -> bytes:
        _assert_safe(cmd)
        self.ff01.clear()
        self.ff03.clear()
        await self.client.write_gatt_char(self.ff02, cmd, response=False)
        await asyncio.sleep(wait if wait is not None else self.timeout)
        return b"".join(self.ff01)

    async def health(self, tag: str):
        """Liveness gate. One retry after ~3 s on silence (known settling lag)."""
        for attempt in (1, 2):
            got = await self.ask(HEALTH, HEALTH_WAIT)
            if b"FICHERO" in got:
                log(f"    HEALTH({tag}) -> ALIVE  {got.hex(' ')}")
                return True, got
            log(f"    HEALTH({tag}) attempt {attempt} -> NO REPLY")
            if attempt == 1:
                await asyncio.sleep(3.0)
        log(f"    HEALTH({tag}) -> PERSISTENT SILENCE")
        return False, b""


async def probe(p: Probe, name: str, cmd: bytes, results: list):
    """One command -> reply capture -> health check. Returns (reply, alive)."""
    got = await p.ask(cmd)
    asc = ""
    if got and all(32 <= b < 127 or b in (0, 10, 13) for b in got):
        asc = got.decode("latin1").strip("\x00 \r\n\t")
    log(f"  {name:<26} {cmd.hex(' '):<16} -> "
        + (f"REPLY {got.hex(' ')} {asc!r}" if got else "NO REPLY"))
    results.append({"name": name, "cmd": cmd.hex(" "), "reply": got.hex(" "),
                    "ascii": asc, "verdict": "REPLY" if got else "NO REPLY"})
    alive, _ = await p.health(name)
    results[-1]["health"] = "ALIVE" if alive else "SILENT"
    return got, alive


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--timeout", type=float, default=1.0,
                    help="seconds to collect FF01 after each command")
    ap.add_argument("--skip-cover", action="store_true",
                    help="skip the cover-open half of the 10 FF 40 re-pin")
    ap.add_argument("--cover-window", type=float, default=COVER_WINDOW,
                    help="seconds the operator has to open the cover")
    args = ap.parse_args()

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
        addr = DEFAULT_ADDR
        log(f"discovery found nothing; using known address {addr}")

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log(f"connected mtu {getattr(client, 'mtu_size', '?')}")
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    p = Probe(client, ff02, args.timeout)
    await client.start_notify(svc.get_characteristic(FF01), p.on_ff01)
    await client.start_notify(svc.get_characteristic(FF03), p.on_ff03)
    log("notify ON: FF01 + FF03")
    await asyncio.sleep(2.0)   # let the connect-time FF03 credit/MTU burst land

    alive, _ = await p.health("pre")
    if not alive:
        log("!!! printer silent BEFORE any probe — STOP (nothing was sent)")
        await client.disconnect()
        return 1

    results = []
    sweep = [
        ("OpenScreenArg off",  bytes([0x10, 0xFF, 0x60, 0x00])),
        ("OpenScreenArg on",   bytes([0x10, 0xFF, 0x60, 0x01])),
        ("ENfcPaper",          bytes([0x10, 0xFF, 0x35, 0x12])),
        ("ENfcUID",            bytes([0x10, 0xFF, 0x35, 0x21])),
        ("ENfcUsedLength",     bytes([0x10, 0xFF, 0x35, 0x22])),
        ("ENfcRestLength",     bytes([0x10, 0xFF, 0x35, 0x23])),
        ("BT-type GET",        bytes([0x1F, 0xB2, 0x10])),      # READ ONLY
        ("BT-MAC candidate",   bytes([0x10, 0xFF, 0x20, 0xF3])),
    ]

    log("")
    log("== sweep: PSDK leftovers (one command -> reply -> health) ==")
    for name, cmd in sweep:
        _, alive = await probe(p, name, cmd, results)
        if not alive:
            log("!!! printer stopped answering health — ABORTING sweep")
            break
    else:
        # --- 10 FF 40 x5 while idle -----------------------------------
        log("")
        log("== 10 FF 40 x5 — IDLE (cover closed) ==")
        idle = []
        for i in range(5):
            got = await p.ask(STATUS)
            idle.append(got.hex(" "))
            log(f"    idle read {i+1}/5 -> "
                + (f"{got.hex(' ')}  (byte0=0x{got[0]:02x})" if got else "NO REPLY"))
            alive, _ = await p.health(f"idle-{i+1}")
            if not alive:
                break
        results.append({"name": "status x5 idle", "cmd": STATUS.hex(" "),
                        "reply": ", ".join(idle), "verdict": "REPLY" if any(idle) else "NO REPLY"})

        # --- 10 FF 40 x5 with the COVER OPEN --------------------------
        if not args.skip_cover and alive:
            log("")
            log("  >>> OPERATOR: OPEN THE COVER NOW "
                f"(you have {args.cover_window:.0f}s) — reads follow on a timer")
            log("  >>> (the script keeps the BLE link up; do not touch the printer)")
            await asyncio.sleep(args.cover_window)
            log("== 10 FF 40 x5 — COVER OPEN ==")
            cover = []
            for i in range(5):
                got = await p.ask(STATUS)
                cover.append(got.hex(" "))
                log(f"    cover-open read {i+1}/5 -> "
                    + (f"{got.hex(' ')}  (byte0=0x{got[0]:02x})" if got else "NO REPLY"))
                alive, _ = await p.health(f"cover-{i+1}")
                if not alive:
                    break
            results.append({"name": "status x5 cover-open", "cmd": STATUS.hex(" "),
                            "reply": ", ".join(cover),
                            "verdict": "REPLY" if any(cover) else "NO REPLY"})
            log("  >>> OPERATOR: CLOSE THE COVER NOW (restore) — thanking you")

    if alive:
        await p.health("post")
    else:
        log("!! post-health skipped: printer silent — POWER-CYCLE guidance only, no retries")

    await client.disconnect()
    log("disconnected")

    log("")
    log("==== SUMMARY ====")
    for r in results:
        h = r.get("health", "-")
        log(f"  {r['name']:<26} {r['cmd']:<16} -> {r['verdict']:<8} "
            f"{r['reply'] or '(none)'}   health={h}")
    log("  zero paper: no raster / no feed / no rewind / no cut was sent")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
