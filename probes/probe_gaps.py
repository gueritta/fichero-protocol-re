#!/usr/bin/env python3
"""probe_gaps.py — sweep the FICHERO_6181 commands we STILL need to characterise.

Complements _probe_commands.py / _probe_density.py.  Those covered the one-shot
"sweep every SDK command once".  This one re-attacks the specific gaps the
PRINTER-COMMAND-DICTIONARY.md leaves open (🔬 static / 🧪 inconclusive / ❌ no
reply), and brute-forces the parameter space of the commands whose semantics are
still unknown.

Gaps targeted (all from PRINTER-COMMAND-DICTIONARY.md):
  A. mode      10 FF 30 27 nn     brute-force nn=0..15  -> which nn is accepted?
  B. width     10 FF 15 lo hi     sweep head-width hypotheses (1616/1648/1678/1700)
  C. status    10 FF 40           read bitfield under 3 states (idle / paper-out / cover-open)
  D. framed    FC FF 30 10/11/12  vendor PSDK sub-commands on the 30 lane
  E. framed    FC FF cover-open get/set, platform
  F. misc      speed set, recovery, mark-first/notlast/last, diagnostic 10 FF FF nn
  G. identity  full query set (model/version/sn/battery/density/shuttime) as a
               live "who am I" dump (cheap way to catch a head-width field)

Usage:
  ~/fichero-venv/bin/python probe_gaps.py --group A          # one letter
  ~/fichero-venv/bin/python probe_gaps.py --group all        # everything (no paper used)
  ~/fichero-venv/bin/python probe_gaps.py --address 98:52:.. # skip scan

No paper is consumed by any group (no raster, no feed).  Groups C needs the
operator to physically open/close the cover and load/unload paper on cue.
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

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.1f}s]", *a, flush=True)


def _frame(opcode: bytes, payload: bytes = b"") -> bytes:
    """FC FF <len BE16> <opcode> <payload> <xor>.  XOR = all preceding bytes."""
    body = bytes(opcode) + bytes(payload)
    out = bytearray(b"\xfc\xff" + len(body).to_bytes(2, "big") + body + b"\x00")
    x = 0
    for b in out[:-1]:
        x ^= b
    out[-1] = x
    return bytes(out)


class Probe:
    def __init__(self, client, ff02, timeout):
        self.client = client
        self.ff02 = ff02
        self.timeout = timeout
        self.replies = []

    def on_reply(self, _ch, data):
        b = bytes(data)
        self.replies.append(b)
        log(f"      NOTIFY ff01: {b.hex(' ')}  {b.decode('latin1','replace')!r}")

    async def ask(self, cmd: bytes, wait: float | None = None) -> bytes:
        """Send one command on ff02 and collect every ff01 reply for `wait` s."""
        self.replies.clear()
        await self.client.write_gatt_char(self.ff02, cmd, response=False)
        await asyncio.sleep(wait if wait is not None else self.timeout)
        return b"".join(self.replies)

    async def health(self) -> bool:
        """Liveness check: model query 10 FF 20 F0 should answer `FICHERO_6181`.

        Returns True if the printer is still responding, False if silent.
        Used as a gate between groups so a stall set up by one group cannot
        turn every later group into a false no-reply.
        """
        got = await self.ask(bytes([0x10, 0xFF, 0x20, 0xF0]))
        ok = b"FICHERO" in got
        log(f"    HEALTH 10 FF 20 F0 -> {'ALIVE' if ok else 'NO REPLY (stalled?)'}"
            + (f"  {got.hex(' ')} {got.decode('latin1','replace').strip()!r}" if got else ""))
        return ok

    async def ask_verdict(self, name, cmd, wait=None):
        got = await self.ask(cmd, wait)
        asc = ""
        if got and all(32 <= b < 127 or b in (0, 10, 13) for b in got):
            asc = got.decode("latin1").strip("\x00 \r\n\t")
        verdict = "REPLY" if got else "no reply"
        log(f"    {name:<36} {cmd.hex(' '):<28} -> {verdict}"
            + (f"  {got.hex(' ')} {asc!r}" if got else ""))
        return got


class Groups:
    # --- A: mode table ----------------------------------------------------
    async def A(self, p: Probe, args):
        log("== A. mode 10 FF 30 27 nn — brute-force nn 0..15 ==")
        log("    (which values are accepted vs ER reveals the mode enum)")
        results = []
        for nn in range(16):
            cmd = bytes([0x10, 0xFF, 0x30, 0x27, nn])
            got = await p.ask(cmd)
            asc = got.decode("latin1").strip("\x00 \r\n\t") if got else ""
            state = "OK" if asc.upper() == "OK" else ("ER" if asc.upper() == "ER" else
                     ("REPLY" if got else "none"))
            results.append((nn, got.hex(" "), state))
            log(f"    nn={nn:2d}  -> {state:6s}  {got.hex(' ')}")
            await asyncio.sleep(0.2)
        log("    A summary:")
        accepted = [nn for nn, _, st in results if st == "OK"]
        rejected = [nn for nn, _, st in results if st == "ER"]
        log(f"      accepted (OK): {accepted}")
        log(f"      rejected (ER): {rejected}")
        return results

    # --- B: width hypotheses ---------------------------------------------
    async def B(self, p: Probe, args):
        log("== B. width 10 FF 15 lo hi — head-width hypotheses ==")
        log("    (expected: no reply on 6181; but record any reply per width)")
        log("    NOTE: this only sends the width-SET command (silent, harmless).")
        log("    It does NOT send a raster — never raster >1648 dots (locks the printer up).")
        widths = args.widths  # list of dot counts
        results = []
        for w in widths:
            lo, hi = w & 0xFF, (w >> 8) & 0xFF
            cmd = bytes([0x10, 0xFF, 0x15, lo, hi])  # dictionary used 68 06 = 1648
            got = await p.ask(cmd)
            results.append((w, got.hex(" ")))
            log(f"    width={w:5d}  {cmd.hex(' '):<16} -> "
                + (f"{got.hex(' ')}" if got else "no reply"))
            await asyncio.sleep(0.2)
        log("    B summary:",
            "any reply -> width IS device-readable; all none -> width is render-only")
        return results

    # --- C: status bitfield under three physical states -------------------
    async def C(self, p: Probe, args):
        log("== C. status 10 FF 40 — bitfield under 3 states ==")
        log("    This group prompts you between reads; keep paper handy.")
        cmd = bytes([0x10, 0xFF, 0x40])

        async def read(tag):
            got = await p.ask(cmd)
            if got and len(got) >= 1:
                b = got[0]
                dec = (
                    f"bit0(isPrinting)={b>>0&1} bit1(cover)={b>>1&1} "
                    f"bit2(paper)={b>>2&1} bit3(battery)={b>>3&1} "
                    f"bit4={b>>4&1} bit5(recharge)={b>>5&1} "
                    f"bit6(hot)={b>>6&1} bit7(hot)={b>>7&1}"
                )
            else:
                dec = "no reply"
            log(f"    [{tag}]  {got.hex(' ') if got else '(none)'}  {dec}")
            return got

        # NOTE: with --confirm, the operator performs the physical state change
        # BEFORE launching, and each cue is fired with a countdown instead of a
        # blocking input() — a non-interactive run can no longer wedge here.
        async def cue(wait_s, what):
            if args.confirm:
                log(f"    >> {what} now ({wait_s}s)...")
                await asyncio.sleep(wait_s)
            else:
                input(f"    >> {what}, then press Enter... ")

        await read("idle/clip-in")
        await cue(8, "OPEN the cover")
        await read("cover-open")
        await cue(8, "REMOVE the paper")
        await read("paper-out")
        await cue(8, "restore paper + close cover")
        await read("restored")

    # --- D: framed vendor PSDK 30-lane sub-commands -----------------------
    async def D(self, p: Probe, args):
        log("== D. framed FC FF on the 30 lane (vendor PSDK 30 10/11/12) ==")
        log("    (these are NOT in the Fichero dump — pure probe candidates)")
        for sub in (0x10, 0x11, 0x12):
            # frame the opcode {0x30, sub} with no payload
            cmd = _frame(bytes([0x30, sub]))
            got = await p.ask(cmd)
            log(f"    FC FF 30 {sub:02x}  {cmd.hex(' ')} -> "
                + (f"{got.hex(' ')}" if got else "no reply"))
            await asyncio.sleep(0.2)

    # --- E: framed cover-open / platform ----------------------------------
    async def E(self, p: Probe, args):
        log("== E. framed FC FF cover-open + platform ==")
        # getCoverOpenDetection: opcode 0x13, no payload
        await p.ask_verdict("cover-open GET", _frame(b"\x13", b""))
        await asyncio.sleep(0.2)
        # setCoverOpenDetection(true): opcode 0x13 + payload {1}
        await p.ask_verdict("cover-open SET 1", _frame(b"\x13", b"\x01"))
        await asyncio.sleep(0.2)
        # setPlatform:  FC FF 00 02 45 02 00 46  (fixed, from SDK)
        await p.ask_verdict("platform SET", bytes.fromhex("fc ff 00 02 45 02 00 46"))

    # --- F: misc single-shot commands -------------------------------------
    async def F(self, p: Probe, args):
        log("== F. misc: speed / recovery / markers / diagnostic ==")
        await p.ask_verdict("speed set 10 FF C0 03",   bytes([0x10, 0xFF, 0xC0, 0x03]))
        await asyncio.sleep(0.2)
        await p.ask_verdict("recovery 10 FF 04",        bytes([0x10, 0xFF, 0x04]))
        await asyncio.sleep(0.2)
        await p.ask_verdict("mark first 1B BB CC",      bytes([0x1B, 0xBB, 0xCC]))
        await asyncio.sleep(0.2)
        await p.ask_verdict("mark notlast 1B BB BB",    bytes([0x1B, 0xBB, 0xBB]))
        await asyncio.sleep(0.2)
        await p.ask_verdict("mark last 1B BB AA",       bytes([0x1B, 0xBB, 0xAA]))
        await asyncio.sleep(0.2)
        # diagnostic challenge: 10 FF FF nn -> nibble OR/AND transform
        for nn in (0x00, 0x0F, 0xF0, 0xFF, 0x55, 0xAA):
            got = await p.ask(bytes([0x10, 0xFF, 0xFF, nn]))
            got_h = got.hex(" ") if got else "(none)"
            log(f"    diagnostic 10 FF FF {nn:02x} -> {got_h}")
            await asyncio.sleep(0.2)

    # --- G: identity dump -------------------------------------------------
    async def G(self, p: Probe, args):
        log("== G. identity dump (who-am-I; watch for a width field) ==")
        for name, cmd in [
            ("model      10 FF 20 F0", bytes([0x10, 0xFF, 0x20, 0xF0])),
            ("version    10 FF 20 F1", bytes([0x10, 0xFF, 0x20, 0xF1])),
            ("serial     10 FF 20 F2", bytes([0x10, 0xFF, 0x20, 0xF2])),
            ("battery    10 FF 50 F1", bytes([0x10, 0xFF, 0x50, 0xF1])),
            ("density    10 FF 11",    bytes([0x10, 0xFF, 0x11])),
            ("shuttime   10 FF 13",    bytes([0x10, 0xFF, 0x13])),
            ("info       10 FF 70",    bytes([0x10, 0xFF, 0x70])),
        ]:
            got = await p.ask(cmd)
            asc = got.decode("latin1").strip("\x00 \r\n\t") if got else "(none)"
            log(f"    {name}  -> {got.hex(' ')}  {asc!r}")
            await asyncio.sleep(0.2)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--group", default="A", help="A..G or 'all'")
    ap.add_argument("--confirm", action="store_true",
                    help="group C: fire state-change cues on a timer instead of "
                         "blocking on input() (do the cover/paper changes BEFORE launch)")
    ap.add_argument("--timeout", type=float, default=1.5,
                    help="seconds to wait per command")
    ap.add_argument("--widths", type=lambda s: [int(x) for x in s.split(",")],
                    default="1616,1648,1678,1700",
                    help="comma list of dot counts for group B")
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
        log("no printer found")
        return 1

    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log("connected, mtu:", getattr(client, "mtu_size", "?"))

    credit = {"n": 0, "mtu": None}

    def on_credit(_ch, data):
        b = bytes(data)
        if b and b[0] == 0x01 and len(b) >= 2:
            credit["n"] += b[1]
        elif b and b[0] == 0x02 and len(b) >= 3:
            credit["mtu"] = b[1] | (b[2] << 8)
        log(f"    CREDIT/MTU ff03: {b.hex(' ')}")

    svc = client.services.get_service(SERVICE)
    p = Probe(client, svc.get_characteristic(FF02), args.timeout)
    await client.start_notify(svc.get_characteristic(FF01), p.on_reply)
    await client.start_notify(svc.get_characteristic(FF03), on_credit)
    await asyncio.sleep(2.0)
    log(f"handshake: credit={credit['n']} mtu={credit['mtu']}")

    groups = Groups()
    order = "ABCDEFG" if args.group == "all" else args.group.upper()
    for g in order:
        if g not in "ABCDEFG":
            log(f"unknown group '{g}' (use A..G or 'all')")
            continue
        await getattr(groups, g)(p, args)
        log("")
        # Health-gate: if this group left the printer silent, stop — do not let
        # a stall propagate into false no-reply verdicts for the remaining groups.
        if not await p.health():
            log("!!! printer stopped responding after group "
                f"{g} — aborting sweep (power-cycle to recover)")
            break

    await client.disconnect()
    log("disconnected")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
