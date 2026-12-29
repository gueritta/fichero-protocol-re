#!/usr/bin/env python3
"""probe_credit.py — the FF03 credit-flow-control probe (OPEN-QUESTIONS P0, zero paper).

This is the single test OPEN-QUESTIONS.md calls "the one test that would let ble-web move
from 'works slowly' to 'works'". It does NOT print: it subscribes to BOTH notify
characteristics (FF01 + FF03), timestamps every FF03 frame, and — instead of sending a
real raster — just watches the credit stream while the printer is queried.

What it measures:
  1. Which notify UUID actually delivers the `01 NN` credit grants and the `02 lo hi`
     MTU announcement.
  2. The credit balance over time: does `01 NN` arrive unsolicited after connect, or does
     the printer only grant credit in response to something we send?
  3. Whether a small, harmless write (a `10 FF 40` status query — silent on the 6181) or a
     wakeup `00`×12 provokes any credit/notice, i.e. whether credit is gated on an
     in-flight raster rather than on connection.

It deliberately sends NO raster and NO feed, so no paper is consumed and no over-width
lock-up risk exists. Use it to characterise the grant channel before attempting a real
credit-gated page (that is a separate, paper-costing step).

Usage:
  ~/fichero-venv/bin/python probe_credit.py                      # scan 8s, then log
  ~/fichero-venv/bin/python probe_credit.py --address AA4BF518-17EA-96E0-116C-9287F8B73C91
  ~/fichero-venv/bin/python probe_credit.py --seconds 60         # longer watch window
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

DEFAULT_ADDRESS = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:7.2f}s]", *a, flush=True)


class CreditLog:
    """Collects every FF03 (credit/MTU) frame and every FF01 (reply) frame, timestamped."""

    def __init__(self):
        self.credit = 0          # running credit from 01 NN grants
        self.mtu = None          # last 02 lo hi announcement
        self.grants = []         # (t, uuid, kind, detail)
        self.ff01 = []           # raw FF01 frames (replies/acks)

    def _stamp(self):
        return time.monotonic() - T0

    def on_ff03(self, _ch, data):
        b = bytes(data)
        t = self._stamp()
        kind = "?"
        detail = ""
        if b and b[0] == 0x01 and len(b) >= 2:
            self.credit += b[1]
            kind = "CREDIT"
            detail = f"+{b[1]}  -> credit={self.credit}"
        elif b and b[0] == 0x02 and len(b) >= 3:
            self.mtu = b[1] | (b[2] << 8)
            kind = "MTU"
            detail = f"mtu={self.mtu}"
        self.grants.append((t, "FF03", kind, b.hex(" "), detail))
        log(f"  FF03 {kind:6s} {b.hex(' '):<16} {detail}")

    def on_ff01(self, _ch, data):
        b = bytes(data)
        t = self._stamp()
        self.ff01.append((t, b))
        log(f"  FF01 {'':6s} {b.hex(' ')}")


async def resolve_target(address):
    if address:
        return address
    log("scanning 8s ...")
    found = await BleakScanner.discover(timeout=8.0, return_adv=True)
    for key, val in found.items():
        dev = val[0] if isinstance(val, tuple) else key
        n = getattr(dev, "name", None) or ""
        if "FICHERO" in n.upper():
            addr = getattr(dev, "address", None) or str(key)
            log("target:", n, addr)
            return addr
    return None


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--address", default=None)
    ap.add_argument("--seconds", type=float, default=30.0,
                    help="how long to watch the credit stream after connect")
    ap.add_argument("--poke", action="store_true",
                    help="send a harmless 10 FF 40 + wakeup 00x12 partway through the "
                         "watch to see if they provoke any credit frame (no paper)")
    args = ap.parse_args()

    addr = await resolve_target(args.address or None)
    if not addr:
        log("no printer found")
        return 1
    log("connecting", addr)

    cl = CreditLog()
    client = BleakClient(addr, timeout=20.0)
    await client.connect()
    log("connected, mtu_size:", getattr(client, "mtu_size", "?"))

    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01)
    ff02 = svc.get_characteristic(FF02)
    ff03 = svc.get_characteristic(FF03)

    # subscribe BOTH notify chars — the point of the probe is which one carries credit
    await client.start_notify(ff01, cl.on_ff01)
    await client.start_notify(ff03, cl.on_ff03)
    log("notify subscribed on FF01 + FF03; watching for",
        f"{args.seconds:.0f}s ...")

    if args.poke:
        await asyncio.sleep(args.seconds / 2)
        log("POKE: writing 10 FF 40 (status, silent on 6181) + wakeup 00x12 (no raster)")
        try:
            await client.write_gatt_char(ff02, bytes([0x10, 0xFF, 0x40]), response=False)
            await asyncio.sleep(0.4)
            await client.write_gatt_char(ff02, bytes(12), response=False)
        except Exception as e:
            log("poke error:", repr(e))

    await asyncio.sleep(args.seconds)
    await client.disconnect()

    # ---- summary ----
    log("")
    log("==== SUMMARY ====")
    log(f"FF03 frames: {len(cl.grants)}   final credit={cl.credit}  mtu={cl.mtu}")
    log(f"FF01 frames: {len(cl.ff01)}")
    if cl.grants:
        kinds = {}
        for _, _, k, _, _ in cl.grants:
            kinds[k] = kinds.get(k, 0) + 1
        log("FF03 frame kinds:", kinds)
        log("first 10 FF03 frames:")
        for t, u, k, hx, d in cl.grants[:10]:
            log(f"  {t:7.2f}s  {u} {k:6s} {hx:<16} {d}")
    else:
        log("no FF03 frames at all — credit grants are NOT pushed unsolicited on connect;")
        log("they must be gated on an in-flight raster (the real credit-gated page test).")
    log("NOTE: this probe sent no raster/feed — zero paper. A credit-gated page test is")
    log("      the follow-up (send a 1648-wide page, log FF03, watch the stall point).")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
