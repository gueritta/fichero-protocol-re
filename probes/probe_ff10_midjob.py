#!/usr/bin/env python3
"""probe_ff10_midjob.py — W3 / bench session B: is `FF 10 a b c d` a MID-JOB fault frame?

Fourth construct in the FF 10 hunt (ISSUES.md §2). The three tested negatives are:
raw overrun (sessions/FF10-OVERRUN-CAPTURE-2026-12-31.md), credit-window (C2,
§7.6) and cover-open OUTSIDE a job (C1, sessions/FF10-C1-COVER-OPEN-2026-12-31.md).
Every one of them left the printer idle. §7.5 names the remaining artefact: a
fault fired *during an in-flight print job*.

What this probe does (the only ink of the session: ONE 1648x64 raster ≈ 8 mm):

    connect -> notify FF01+FF03 -> health(10 FF 20 F0) -> battery (10 FF 50 F1)
    -> wakeup 00 x12 -> paper 10 FF 10 03 01 -> enable 10 FF FE 01
    -> GS v 0 1648x64, credit-gated 20 B chunks, 1 credit kept in reserve
       -> at chunk N (default: half way) the raster PAUSES and the script cues
          the operator to OPEN THE COVER; then it holds and keeps listening
       -> operator closes the cover (second cue)
    -> remaining chunks -> feed 1B 4A 50 -> stop 10 FF FE 45 -> health

Everything on FF01/FF03 is logged with a timestamp. A 6-byte frame with
b[0]==0xFF && b[1]==0x10 is reported as a HIT together with the byte counters at
that instant (bytes written, raster chunks sent, credit balance) so the four
payload bytes can be decoded against bytes-sent (dropped-byte counter?) — that
is the §7.5 decision rule.

SAFETY (non-negotiable):
  * width hard-clamped to 1648 dots; refused above (exit 3).
  * 300 ms after every write, 1 s after anything that moves the motor.
  * `10 FF 03` never sent, bootloader never touched, no fuzzing, no rewind.
  * health check after every phase; persistent silence (2 tries ~3 s apart) = STOP.
  * after the mid-job fault the raster resumes only up to the remaining chunks, so
    the total ink stays at one 1648x64 page.

Usage (printer on, operator standing at the printer):
  ~/fichero-venv/bin/python probes/probe_ff10_midjob.py
  ~/fichero-venv/bin/python probes/probe_ff10_midjob.py --fault-chunk 300 --hold 15
  ~/fichero-venv/bin/python probes/probe_ff10_midjob.py --event paper-out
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

HEALTH = bytes([0x10, 0xFF, 0x20, 0xF0])       # 10 FF 20 F0 -> "FICHERO_6181"
BATTERY = bytes([0x10, 0xFF, 0x50, 0xF1])      # 10 FF 50 F1 -> [status, percent]
WAKEUP = bytes(12)                             # 00 x12
PAPER = bytes([0x10, 0xFF, 0x10, 0x03, 0x01])  # paper type (NOT 10 FF 03!)
ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
STOP = bytes([0x10, 0xFF, 0xFE, 0x45])
FEED = bytes([0x1B, 0x4A, 0x50])

CHUNK = 20                 # fastble splitWriteNum default
MAX_SAFE_DOTS = 1648       # HARD CLAMP — wider locks the printer up (~40 min)
WRITE_SETTLE = 0.3         # after every write
MOTOR_SETTLE = 1.0         # after anything that moves the motor

EVENTS = {
    "cover-open": ("open the COVER now (lift it to the open detent)",
                   "close the cover back to the latched position"),
    "paper-out": ("LIFT THE ROLL out of the paper path now",
                  "put the roll back in the paper path"),
}

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.2f}s]", *a, flush=True)


def gsv0_frame(width_dots: int, rows: int) -> bytes:
    """1D 76 30 00 | wLE16 | hLE16 | wBytes*rows of 0xFF (full-black band)."""
    wb = (width_dots + 7) // 8
    head = bytes([0x1D, 0x76, 0x30, 0x00,
                  wb & 0xFF, (wb >> 8) & 0xFF,
                  rows & 0xFF, (rows >> 8) & 0xFF])
    return head + (b"\xFF" * (wb * rows))


class Obs:
    """Timestampled log of everything the printer pushes on FF01 + FF03."""

    def __init__(self):
        self.ff01 = []      # (t, bytes)
        self.ff03 = []      # (t, bytes)
        self.ff10 = []      # (t, phase, payload4, counters)
        self.status = []    # (t, phase, bare byte frame) — the 1-byte status pushes
        self.fbxx = []      # (t, phase, bytes)
        self.phase = "connect"
        self.counters = {"bytes_written": 0, "raster_chunks": 0, "credit": 0}

    def counters_str(self):
        c = self.counters
        return (f"bytes_written={c['bytes_written']} "
                f"raster_chunks={c['raster_chunks']} credit={c['credit']}")

    def on_ff01(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff01.append((t, b))
        asc = ""
        if b and all(32 <= x < 127 or x in (0, 10, 13) for x in b):
            asc = b.decode("latin1").strip("\x00 \r\n\t")
        tag = ""
        if len(b) == 6 and b[0] == 0xFF and b[1] == 0x10:
            payload = b[2:]
            self.ff10.append((t, self.phase, payload, dict(self.counters)))
            tag = (f"   *** FF 10 CAPTURED  a b c d = {payload.hex(' ')} "
                   f"(u32 LE {int.from_bytes(payload, 'little')}, "
                   f"u32 BE {int.from_bytes(payload, 'big')}) "
                   f"[{self.counters_str()}]")
        elif len(b) == 1:
            self.status.append((t, self.phase, b))
        elif b and b[0] == 0xFB:
            self.fbxx.append((t, self.phase, b))
            tag = "   *** FB report"
        log(f"    [{self.phase}] FF01 {b.hex(' ')}  {asc!r}{tag}")

    def on_ff03(self, _ch, data):
        b = bytes(data)
        t = time.monotonic() - T0
        self.ff03.append((t, b))
        note = ""
        if b and b[0] == 0x01 and len(b) >= 2:
            self.counters["credit"] += b[1]
            note = f"  -> credit balance {self.counters['credit']}"
        elif b and b[0] == 0x02 and len(b) >= 3:
            note = f"  -> mtu {b[1] | (b[2] << 8)}"
        log(f"    [{self.phase}] FF03 {b.hex(' ')}{note}")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=DEFAULT_ADDR)
    ap.add_argument("--width", type=int, default=1648, help="dots wide (<=1648 clamp)")
    ap.add_argument("--rows", type=int, default=64, help="rows tall (64 ≈ 8 mm)")
    ap.add_argument("--event", default="cover-open", choices=list(EVENTS))
    ap.add_argument("--fault-chunk", type=int, default=0,
                    help="pause the raster after this many chunks (0 = half page)")
    ap.add_argument("--cue", type=float, default=8.0,
                    help="seconds the operator has to perform each action")
    ap.add_argument("--hold", type=float, default=5.0,
                    help="extra listening seconds while the fault state is held")
    ap.add_argument("--credit-timeout", type=float, default=30.0)
    args = ap.parse_args()

    if args.width > MAX_SAFE_DOTS or args.width <= 0:
        log(f"REFUSED: width {args.width} > {MAX_SAFE_DOTS} — would lock the printer up")
        return 3

    frame = gsv0_frame(args.width, args.rows)
    n_chunks = (len(frame) + CHUNK - 1) // CHUNK
    fault_at = args.fault_chunk or (n_chunks // 2)
    fault_at = max(1, min(fault_at, n_chunks - 1))
    log(f"frame: {args.width} dots x {args.rows} rows = {len(frame)} B = "
        f"{n_chunks} chunks of {CHUNK}; mid-job fault after chunk {fault_at}")

    obs = Obs()
    client = BleakClient(args.address, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    await client.start_notify(svc.get_characteristic(FF01), obs.on_ff01)
    await client.start_notify(svc.get_characteristic(FF03), obs.on_ff03)
    log("notify ON: FF01 (replies/status) + FF03 (credit/MTU)")
    await asyncio.sleep(1.5)

    async def write(label, data):
        await client.write_gatt_char(ff02, data, response=False)
        obs.counters["bytes_written"] += len(data)
        await asyncio.sleep(WRITE_SETTLE)

    async def health(tag, tries=2):
        """10 FF 20 F0 -> FICHERO_6181. Two tries ~3 s apart, then give up (STOP)."""
        obs.phase = f"health:{tag}"
        for attempt in range(tries):
            mark = len(obs.ff01)
            await write("health", HEALTH)
            await asyncio.sleep(3.0)
            rep = b"".join(b for _, b in obs.ff01[mark:])
            if b"FICHERO" in rep:
                log(f"  health({tag}): ALIVE")
                return True
            log(f"  health({tag}) attempt {attempt + 1}: NO REPLY "
                f"({rep.hex(' ') or '(none)'})")
            if attempt + 1 < tries:
                await asyncio.sleep(3.0)
        log(f"  health({tag}): SILENT — STOP condition S1")
        return False

    # ---------- preconditions ----------
    obs.phase = "pre"
    if not await health("pre"):
        log("PRE health silent — nothing else was sent; STOP")
        await client.disconnect()
        return 1
    mark = len(obs.ff01)
    obs.phase = "battery"
    await write("battery", BATTERY)
    await asyncio.sleep(1.0)
    rep = b"".join(b for _, b in obs.ff01[mark:])
    log(f"  battery 10 FF 50 F1 -> {rep.hex(' ') or '(none)'}")

    async def wait_credit(need=1, max_wait=30.0):
        waited = 0.0
        while obs.counters["credit"] <= need and waited < max_wait:
            await asyncio.sleep(0.05)
            waited += 0.05
        return obs.counters["credit"] > need

    # ---------- job prologue ----------
    obs.phase = "prologue"
    log("job prologue: wakeup 00 x12 -> paper 10 FF 10 03 01 -> enable 10 FF FE 01")
    await write("wakeup", WAKEUP)
    await write("paper", PAPER)
    await write("enable", ENABLE)
    await asyncio.sleep(MOTOR_SETTLE)

    # ---------- raster body, credit-gated, with a mid-job cue ----------
    sent = 0
    stalled = None

    async def send_range(start, end, label):
        nonlocal sent, stalled
        obs.phase = label
        for i in range(start, end):
            c = frame[i * CHUNK:(i + 1) * CHUNK]
            if not await wait_credit(need=1, max_wait=args.credit_timeout):
                log(f"    !! STALL at chunk {i}: no credit for "
                    f"{args.credit_timeout}s (balance={obs.counters['credit']})")
                stalled = (i, obs.counters["credit"])
                return False
            obs.counters["credit"] -= 1
            await client.write_gatt_char(ff02, c, response=False)
            obs.counters["bytes_written"] += len(c)
            obs.counters["raster_chunks"] += 1
            sent += 1
            if i % max(1, n_chunks // 16) == 0 or i == end - 1:
                log(f"    chunk {i + 1}/{n_chunks}  credit balance now "
                    f"{obs.counters['credit']}  bytes_written "
                    f"{obs.counters['bytes_written']}")
        return True

    ok = await send_range(0, fault_at, "raster-1")
    if ok:
        cube, crestore = EVENTS[args.event]
        obs.phase = "fault"
        log("")
        log(f"  >>> OPERATOR: {cube}")
        log(f"  >>> mid-job cue: raster PAUSED after chunk {sent}/{n_chunks} "
            f"({obs.counters['bytes_written']} bytes written to the printer)")
        log(f"  >>> (you have {args.cue}s — the script keeps listening)")
        await asyncio.sleep(args.cue)
        await asyncio.sleep(args.hold)
        await health("fault-state")
        obs.phase = "restore"
        log(f"  >>> OPERATOR: {crestore}")
        log(f"  >>> (you have {args.cue}s)")
        await asyncio.sleep(args.cue)
        await asyncio.sleep(args.hold)
        await health("restored")
        ok = await send_range(fault_at, n_chunks, "raster-2")

    if ok:
        obs.phase = "feed"
        await write("feed", FEED)
        await asyncio.sleep(MOTOR_SETTLE)
        obs.phase = "stop"
        await write("stop", STOP)
        await asyncio.sleep(MOTOR_SETTLE)
        log("  job closed: feed 1B 4A 50 -> stop 10 FF FE 45")
    else:
        obs.phase = "abort"
        log("  raster stalled — closing the job with stop only (no feed)")

    await health("post")
    await client.disconnect()
    log("disconnected")

    # ---------- summary ----------
    log("")
    log("==== SUMMARY ====")
    log(f"  raster chunks sent: {sent}/{n_chunks}  bytes_written="
        f"{obs.counters['bytes_written']}  stalled={stalled}")
    log(f"  FF01 frames: {len(obs.ff01)}   FF03 frames: {len(obs.ff03)}   "
        f"final credit balance={obs.counters['credit']}")
    if obs.status:
        log("  bare 1-byte FF01 status pushes (phase: byte @t):")
        for t, ph, b in obs.status:
            log(f"    {t:7.2f}s  phase={ph:<12} {b.hex(' ')}")
    else:
        log("  bare 1-byte FF01 status pushes: none")
    if obs.fbxx:
        log("  FB reports: " + ", ".join(f"{b.hex(' ')}" for _, _, b in obs.fbxx))
    else:
        log("  FB reports: none")
    log(f"  FF 10 captured: {len(obs.ff10)}")
    for t, ph, p, c in obs.ff10:
        log(f"    {t:7.2f}s  phase={ph}  a b c d = {p.hex(' ')}  "
            f"u32LE={int.from_bytes(p, 'little')} "
            f"(bytes_written={c['bytes_written']} "
            f"raster_chunks={c['raster_chunks']} credit={c['credit']})")
    if not obs.ff10:
        log("  no FF 10 this run — negative for the mid-job fault construct")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
