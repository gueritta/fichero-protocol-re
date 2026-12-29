#!/usr/bin/env python3
"""
Minimal hardware verification for the Crafts&Co / Fichero printers.

Tests the riskiest assumptions from PROTOCOL-TRANSPORT.md against a real device:
  1. GATT: service 0x0000FF00, write char (WRITE property), notify FF01 + FF03
  2. Enable/stop command pair: 10 FF FE 01 / 10 FF FE 45
  3. Image frame: 10-byte header 1F 10 + rowBytes BE + height BE + 4-byte length + zlib deflate
  4. Write pacing: 20-byte chunks, write-with-response, next chunk after previous write

Run:
    pip install bleak
    python3 verify_ble.py --scan
    python3 verify_ble.py --name "CRAFTS&CO|4777_BLE"        # 4777
    python3 verify_ble.py --name "FICHERO_6181"              # 6181 (name may differ)
    python3 verify_ble.py --addr AA:BB:CC:DD:EE:FF --device 4777
    python3 verify_ble.py --dry-run --device 4777            # build the bytes, no BLE

What you should see: the printer wakes up, feeds a single narrow line of dots
(a 384x8 bitmap = 1 logical row), then stops. If it prints, the doc is validated.
"""

import argparse
import asyncio
import struct
import sys
import zlib

SERVICE_UUID = "0000ff00-0000-1000-8000-00805f9b34fb"
# Fastble: the write characteristic is chosen by PROPERTY (WRITE 0x4), not by UUID.
# FF02 is the convention; we verify by scanning characteristics at connect time.
NOTIFY_FF01 = "0000ff01-0000-1000-8000-00805f9b34fb"
NOTIFY_FF03 = "0000ff03-0000-1000-8000-00805f9b34fb"

CMD_ENABLE = bytes([0x10, 0xFF, 0xFE, 0x01])
CMD_STOP = bytes([0x10, 0xFF, 0xFE, 0x45])
CMD_PAPER = bytes([0x1F, 0x80, 0x01, 0x20])  # setPaperType(1, 0x20) - tag? use 0x50 for roll
WAKEUP = bytes(12)                            # printerWakeupLuck: 12 x 0x00
CMD_FEED = bytes([0x1B, 0x4A, 0x50])          # printLineDotsLuck(80): 1B 4A nn

CHUNK = 20  # fastble splitWriteNum default (0x14)


# ---------------------------------------------------------------- framing ----

def build_image_frame(width_dots: int, height_dots: int, rows_1bpp: bytes,
                      compress_way: int = 0) -> bytes:
    """Build the 10-byte header + 4-byte length + zlib stream (see PROTOCOL-TRANSPORT.md).

    rows_1bpp: the packed 1bpp raster, rowBytes*height bytes, MSB-first.
    """
    row_bytes = (width_dots + 7) // 8
    assert len(rows_1bpp) == row_bytes * height_dots, (len(rows_1bpp), row_bytes * height_dots)

    if compress_way == 0:            # default - 1F 10 big-endian (what 6181/4777 use)
        magic = bytes([0x1F, 0x10])
        hdr = bytearray(10)
        hdr[0:2] = magic
        hdr[2:4] = struct.pack(">H", row_bytes)
        hdr[4:6] = struct.pack(">H", height_dots)
        payload = zlib.compress(rows_1bpp, 6)
        # length at [6..9], big-endian
        hdr[6:10] = struct.pack(">I", len(payload))
        return bytes(hdr) + payload
    elif compress_way == 2:          # 1D FE little-endian variant
        hdr = bytearray(10)
        hdr[0:2] = bytes([0x1D, 0xFE])
        hdr[2:4] = struct.pack("<H", row_bytes)
        hdr[4:6] = struct.pack("<H", height_dots)
        payload = zlib.compress(rows_1bpp, 6)
        hdr[6:10] = struct.pack("<I", len(payload))
        return bytes(hdr) + payload
    else:
        raise ValueError("compress_way not supported in this verifier")


def _dot_row_pattern(width_dots: int) -> bytes:
    """A simple stripe: every other byte 0xFF, to make the print obvious."""
    row_bytes = (width_dots + 7) // 8
    return bytes(0xFF if (i % 2 == 0) else 0x00 for i in range(row_bytes))


def build_print_job(device: str, width_dots: int, height_dots: int,
                    paper_byte: int = None) -> list:
    """Per-device minimal job. See PROTOCOL-6181.md / PROTOCOL-4777.md print sequences.

    4777 (BaseNormalDevice): paper 1F 80 01 nn -> 20 = tag, 50 = black-tag
      sequence (seen): setPaperType(1,n) -> wakeup -> enable -> bitmap -> feed -> stop
    6181 (AiYin A4): paper 10 FF 10 03 nn -> n = 1 roll, 2 tag, 3 fanfold, 4 tattoo
      sequence (seen): setA40aPaperType(n) -> wakeup -> enable -> bitmap -> printLineDots -> stop
    """
    cmds = []
    if device == "6181":
        n = 1 if paper_byte is None else paper_byte
        cmds.append(("paper", bytes([0x10, 0xFF, 0x10, 0x03, n])))   # setA40aPaperType
        cmds.append(("wakeup", WAKEUP))                                # printerWakeupLuck
        cmds.append(("enable", CMD_ENABLE))
    else:
        n = 0x50 if paper_byte is None else paper_byte
        cmds.append(("enable", CMD_ENABLE))
        cmds.append(("paper", bytes([0x1F, 0x80, 0x01, n])))          # setPaperType(1,n)
        cmds.append(("wakeup", WAKEUP))

    raster = _dot_row_pattern(width_dots) * height_dots
    frame = build_image_frame(width_dots, height_dots, raster, compress_way=0)
    cmds.append(("image", frame))
    # end-line feed: printLineDotsLuck(getEndLineDot()) -> 1B 4A <dots>; 80 dots for both.
    cmds.append(("feed", CMD_FEED))
    cmds.append(("stop", CMD_STOP))
    return cmds


# ---------------------------------------------------------------- BLE -------

async def find_device(name: str = None, addr: str = None, scan_time: int = 8):
    from bleak import BleakScanner
    print(f"scanning {scan_time}s ...")
    devices = await BleakScanner.discover(timeout=scan_time)
    for d in devices:
        n = (d.name or "")
        if address_match(d, addr) or (name and name.lower() in n.lower()):
            print(f"  MATCH {d.address}  {n}  rssi={d.rssi if hasattr(d,'rssi') else '?'}")
            return d
    print("  no match. devices seen:")
    for d in devices:
        print(f"   {d.address}  {d.name}")
    return None


def address_match(d, addr):
    return addr and d.address.lower() == addr.lower()


DEFAULT_DOTS = {
    "4777": (384, 8),     # 48 B/row, 200 dpi
    "6181": (1648, 8),    # 1648 dots = 206 B/row = 216 mm — the real head (2026-12-29)
}


async def run(device_addr_or_name: str, device_kind: str, dry_run: bool,
              width: int = None, height: int = 8):
    w, h = DEFAULT_DOTS.get(device_kind, (384, 8))
    if width:
        w = width
    if height:
        h = height

    if dry_run:
        cmds = build_print_job(device_kind, w, h)
        for label, data in cmds:
            print(f"[dry] {label:6s} {len(data):5d} B  head={data[:12].hex(' ')}")
        return

    from bleak import BleakClient, BleakScanner

    # resolve
    target = None
    try:
        if ":" in device_addr_or_name:
            # address
            target = device_addr_or_name
        else:
            devs = await BleakScanner.discover(timeout=8)
            for d in devs:
                if device_addr_or_name.lower() in (d.name or "").lower():
                    target = d
                    break
            if target is None:
                print("device not found by name; try --scan to list")
                return
        cli = BleakClient(target)
        await cli.connect()
        print(f"connected: {cli.address}")

        # discover service 0xFF00 and characteristics by property
        svc = None
        for s in cli.services:
            if s.uuid.lower().startswith("0000ff00"):
                svc = s
                break
        if not svc:
            print("FF00 service NOT found. services:", [s.uuid for s in cli.services])
            await cli.disconnect()
            return

        write_char = None
        notify_chars = []
        for c in svc.characteristics:
            props = c.properties
            if "write" in props or "write-without-response" in props:
                write_char = c
            if "notify" in props or "indicate" in props:
                notify_chars.append(c)

        print("FF00 chars:")
        for c in svc.characteristics:
            print(f"   {c.uuid}  {c.properties}")
        print(f"write char: {write_char.uuid if write_char else None}")
        print(f"notify chars: {[c.uuid for c in notify_chars]}")

        if not write_char:
            print("no write characteristic found")
            await cli.disconnect()
            return

        # subscribe notify (both FF01 and FF03 if present)
        def cb(_s, data):
            print(f"  <-- notify {_s} {bytes(data).hex(' ')}")

        for nc in notify_chars:
            await cli.start_notify(nc, cb)

        # ---- send the job, 20-byte chunks, write-with-response ----
        cmds = build_print_job(device_kind, w, h)
        for label, data in cmds:
            print(f"--> {label} ({len(data)} B)")
            for i in range(0, len(data), CHUNK):
                chunk = data[i:i + CHUNK]
                await cli.write_gatt_char(write_char, chunk, response=True)
                print(f"   chunk {i//CHUNK}: {chunk.hex(' ')}")
            await asyncio.sleep(0.05)

        await asyncio.sleep(1.0)
        for nc in notify_chars:
            try:
                await cli.stop_notify(nc)
            except Exception:
                pass
        await cli.disconnect()
        print("done.")
    except Exception as e:
        print("ERROR:", repr(e))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", "--target", dest="target", help="device name substring or address")
    ap.add_argument("--device", choices=["4777", "6181"], default="4777")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--width", type=int, default=None,
                    help="print width in dots (6181 head = 1648 dots = 216 mm; any width "
                         ">1648 locks the printer up, so clamp to <=1648)")
    ap.add_argument("--height", type=int, default=8, help="test raster rows")
    args = ap.parse_args()
    if args.scan:
        asyncio.run(find_device())
        return
    if args.dry_run:
        asyncio.run(run("dry", args.device, True, args.width, args.height))
        return
    if not args.target:
        ap.error("give --name/--target <name|addr>, or --dry-run, or --scan")
    asyncio.run(run(args.target, args.device, False, args.width, args.height))


if __name__ == "__main__":
    main()
