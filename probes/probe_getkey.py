#!/usr/bin/env python3
"""probe_getkey.py — can the 6181 hand out the cloud-print `device_secret`?

Background (all from the metaprint 2.6.6 blutter tree, see
`sessions/BLE-GETKEY-DEVICE-SECRET-2027-01-01.md`):

  * `POST /api/v1/cloud-print/bind-device` requires `device_secret` **or**
    `verify_code` (server: "设备密钥或验证码至少提供一个").
  * The app's `device_secret` (static field 0x1e0c) is set in
    `PrinterManager::onReceive` when `readMark == ReadMark.OPERATE_GET_KEY`
    (jump-table index 0x22 -> 0x14aa95c: `String.fromCharCodes(<received>)`).
  * That state is armed right before `PrinterManager().esc().clear().getKey().write()`
    in the WiFi link flow; `EGetKey.header()` = [0x20, 0x1FE, 0x40, 0].
  * The metaprint PSDK stores every wire byte shifted left by 1 (validated on
    EModel 10 FF 20 F0, EEnable 10 FF FE 01, EStopJob 10 FF FE 45,
    EPaperType 10 FF 10 03, EState 10 FF 40, ELocation 1B 61, ELineDot 1B 4A,
    EPosition 1D 0C), so getKey's wire frame is **`10 FF 20 00`**.

**RESULT (2027-01-01): NEGATIVE.** Two runs (plain, and after `10 FF FE 01`
enable): the printer answers `10 FF 20 00` with **no FF01 payload** — only the
routine FF03 credit frames (`01 03`) — and stays ALIVE (health `10 FF 20 F0`
returns `FICHERO_6181`). So this BT-only model (`ENABLE_NET='0'` in
`/api/v1/device/list`) has no `device_secret` to give; binding cannot be reached.

Safety: single 4-byte query frame, no raster, no motor; health check
`10 FF 20 F0` before and after; nothing else is sent.

Usage (printer powered + reachable, Mac BLE):
  ~/fichero-venv/bin/python probes/probe_getkey.py
"""
import asyncio
import sys
import time

from bleak import BleakClient, BleakScanner

SERVICE = "0000ff00-0000-1000-8000-00805f9b34fb"
FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
FF02 = "0000ff02-0000-1000-8000-00805f9b34fb"
FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"

WAKE = bytes([0x00] * 12)
MODEL = bytes([0x10, 0xFF, 0x20, 0xF0])   # liveness / model query
ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
GETKEY = bytes([0x10, 0xFF, 0x20, 0x00])  # BasicESC::getKey() wire form

T0 = time.monotonic()


def log(*a):
    print(f"[{time.monotonic()-T0:6.1f}s]", *a, flush=True)


async def main():
    dev = await BleakScanner.find_device_by_name("FICHERO_6181_BLE", timeout=15.0)
    if dev is None:
        log("scanner: printer not found")
        return 2
    c = BleakClient(dev.address, timeout=20.0)
    await c.connect()
    log("connected", dev.address)
    svc = c.services.get_service(SERVICE)
    ff02 = svc.get_characteristic(FF02)
    notes = []

    def mk(tag):
        def cb(_ch, d):
            b = bytes(d)
            notes.append((tag, b))
            log(f"    {tag} {b.hex(' ')} {b!r}"[:200])
        return cb

    await c.start_notify(svc.get_characteristic(FF01), mk("FF01"))
    await c.start_notify(svc.get_characteristic(FF03), mk("FF03"))

    async def send(data, label):
        await c.write_gatt_char(ff02, data, response=False)
        log(f"  -> {label} {data.hex(' ')}")
        await asyncio.sleep(0.3)

    await c.write_gatt_char(ff02, WAKE, response=False)
    log("  -> wakeup 00*12")
    await asyncio.sleep(0.5)

    await send(MODEL, "health(pre)")
    await asyncio.sleep(2.5)
    if not any(t == "FF01" and b"FICHERO" in b for t, b in notes):
        log("PRE health silent — STOPPING, not probing")
        await c.disconnect()
        return 3

    await send(ENABLE, "enable 10 FF FE 01")
    await asyncio.sleep(1.0)

    before = len(notes)
    await send(GETKEY, "GETKEY 10 FF 20 00")
    await asyncio.sleep(8.0)
    new = [(t, b) for t, b in notes[before:]]
    ff01 = [b.hex(" ") for t, b in new if t == "FF01"]
    log("GETKEY reply on FF01:", ff01 or "(none)")
    log("FF03 during wait:", [b.hex(" ") for t, b in new if t == "FF03"])

    await send(MODEL, "health(post)")
    await asyncio.sleep(3.0)
    ok = any(t == "FF01" and b"FICHERO" in b for t, b in notes[-4:])
    log(f"  health(post): {'ALIVE' if ok else 'NO REPLY'}")
    await c.disconnect()
    return 0 if not ff01 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
