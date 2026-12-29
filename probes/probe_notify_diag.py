#!/usr/bin/env python3
"""probe_notify_diag.py — diagnose why FF01/FF03 notify delivers nothing.

Check: characteristic properties (notify vs indicate), whether start_notify
raises, whether the device needs write-with-response for the query, and the
device's current state.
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

async def main():
    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    log("connected mtu", getattr(client, "mtu_size", "?"))
    svc = client.services.get_service(SERVICE)
    for c in svc.characteristics:
        log(f"char {c.uuid}  props={c.properties}")

    ff01 = svc.get_characteristic(FF01); ff02 = svc.get_characteristic(FF02); ff03 = svc.get_characteristic(FF03)

    got = []
    def on01(_c, d): got.append(bytes(d)); log("FF01 <--", bytes(d).hex(" "))
    def on03(_c, d): log("FF03 <--", bytes(d).hex(" "))

    try:
        await client.start_notify(ff01, on01)
        log("start_notify FF01 OK")
    except Exception as e:
        log("start_notify FF01 FAILED:", repr(e))
    try:
        await client.start_notify(ff03, on03)
        log("start_notify FF03 OK")
    except Exception as e:
        log("start_notify FF03 FAILED:", repr(e))

    # try both write types for the model query
    log("write model query response=False")
    try:
        await client.write_gatt_char(ff02, bytes([0x10,0xFF,0x20,0xF0]), response=False)
    except Exception as e:
        log("  write resp=False err:", repr(e))
    await asyncio.sleep(2.0)
    log("  got so far:", [g.hex(' ') for g in got])

    log("write model query response=True")
    try:
        await client.write_gatt_char(ff02, bytes([0x10,0xFF,0x20,0xF0]), response=True)
    except Exception as e:
        log("  write resp=True err:", repr(e))
    await asyncio.sleep(2.0)
    log("  got so far:", [g.hex(' ') for g in got])

    # also try reading the notify char directly (some devices buffer the last value)
    try:
        v = await client.read_gatt_char(ff01)
        log("read FF01 ->", bytes(v).hex(" "))
    except Exception as e:
        log("read FF01 err:", repr(e))

    await client.disconnect()
    log("total FF01 frames:", len(got), [g.hex(' ') for g in got])
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
