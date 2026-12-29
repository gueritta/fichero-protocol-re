#!/usr/bin/env python3
"""probe_alive.py — verify the 6181 is alive and answers, command by command.

Distinguishes "device is wedged (notify dead)" from "notify subscription broken".
Sends a set of commands known to reply, printing every FF01/FF03 frame and a
per-command verdict. Zero paper (no raster, no feed).
"""
import asyncio
import sys
import time

from bleak import BleakClient

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"
ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"

T0 = time.monotonic()
def log(*a): print(f"[{time.monotonic()-T0:6.2f}s]", *a, flush=True)

CMDS = [
    ("model    10 FF 20 F0", [0x10, 0xFF, 0x20, 0xF0]),
    ("version  10 FF 20 F1", [0x10, 0xFF, 0x20, 0xF1]),
    ("serial   10 FF 20 F2", [0x10, 0xFF, 0x20, 0xF2]),
    ("battery  10 FF 50 F1", [0x10, 0xFF, 0x50, 0xF1]),
    ("density  10 FF 11",    [0x10, 0xFF, 0x11]),
    ("shuttime 10 FF 13",    [0x10, 0xFF, 0x13]),
    ("info     10 FF 70",    [0x10, 0xFF, 0x70]),
    ("speedset 10 FF C0 03", [0x10, 0xFF, 0xC0, 0x03]),
    ("recovery 10 FF 04",    [0x10, 0xFF, 0x04]),
    ("status   10 FF 40",    [0x10, 0xFF, 0x40]),
]

async def main():
    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01); ff02 = svc.get_characteristic(FF02); ff03 = svc.get_characteristic(FF03)

    buf = {"ff01": [], "ff03": []}
    def on01(_c, d): buf["ff01"].append(bytes(d)); log("    FF01 <--", bytes(d).hex(" "), repr(bytes(d)))
    def on03(_c, d): buf["ff03"].append(bytes(d)); log("    FF03 <--", bytes(d).hex(" "))
    await client.start_notify(ff01, on01)
    await client.start_notify(ff03, on03)
    await asyncio.sleep(0.5)

    for name, cmd in CMDS:
        buf["ff01"].clear(); buf["ff03"].clear()
        await client.write_gatt_char(ff02, bytes(cmd), response=False)
        await asyncio.sleep(1.5)
        r = b"".join(buf["ff01"])
        asc = r.decode("latin1", "replace").strip("\x00 \r\n\t") if r else ""
        verdict = "REPLY" if (buf["ff01"] or buf["ff03"]) else "NO REPLY"
        log(f"  {name:<24} -> {verdict}  ff01={r.hex(' ')} ff03={[x.hex(' ') for x in buf['ff03']]}"
            + (f"  ascii={asc!r}" if asc else ""))

    await client.disconnect()
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
