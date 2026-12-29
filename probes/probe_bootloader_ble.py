#!/usr/bin/env python3
"""probe_bootloader_ble.py — bootloader handshake + hello over BLE (read-only).

For when the 6181 is in update mode (entered via 10 FF E0 AA AA; LED alternates
red/green; USB printer endpoint goes dead while BLE keeps advertising).

Sends ONLY:
  10 FF FF <rand>            handshake (write, 4 bytes)
  1B 10 00 06 00 00 02 00 00 00 00 00 33    type-2 hello frame
Never sends type 3/4/6/7 (flash range / data / checksum / finish).

Usage: probe_bootloader_ble.py [rand_hex]
"""
import asyncio
import sys

from bleak import BleakClient

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"
ADDR = "AA4BF518-17EA-96E0-116C-9287F8B73C91"


def hello_frame():
    body = bytes([0x1B, 0x10, 0x00, 0x06, 0x00, 0x00, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00])
    return body + bytes([sum(body) & 0xFF])


async def main():
    rand = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x5A
    client = BleakClient(ADDR, timeout=20.0)
    await client.connect()
    print("connected mtu", getattr(client, "mtu_size", "?"), flush=True)
    svc = client.services.get_service(SERVICE)
    ff01 = svc.get_characteristic(FF01)
    ff02 = svc.get_characteristic(FF02)
    ff03 = svc.get_characteristic(FF03)
    replies = []

    def on_rx(_c, data):
        b = bytes(data)
        replies.append(b)
        print(f"  ff01 rx: {b.hex(' ')}  {b.decode('latin1', 'replace')!r}", flush=True)

    await client.start_notify(ff01, on_rx)
    await client.start_notify(ff03, lambda _c, d: print(f"  ff03: {bytes(d).hex(' ')}", flush=True))
    await asyncio.sleep(0.5)

    hs = bytes([0x10, 0xFF, 0xFF, rand])
    print(f"tx handshake: {hs.hex(' ')}", flush=True)
    await client.write_gatt_char(ff02, hs, response=False)
    await asyncio.sleep(4.0)

    if not replies:
        print("(no reply to handshake yet — trying write-with-response)", flush=True)
        try:
            await client.write_gatt_char(ff02, hs, response=True)
            await asyncio.sleep(4.0)
        except Exception as e:
            print("write-with-response failed:", e, flush=True)

    hello = hello_frame()
    print(f"tx hello:     {hello.hex(' ')}", flush=True)
    await client.write_gatt_char(ff02, hello, response=False)
    await asyncio.sleep(4.0)

    if not replies:
        print("no replies on ff01 at all", flush=True)
    await client.disconnect()
    print("done", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
