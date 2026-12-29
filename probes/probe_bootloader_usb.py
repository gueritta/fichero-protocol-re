#!/usr/bin/env python3
"""probe_bootloader_usb.py — read-only bootloader probe over USB.

Talks to the bootloader's own USB identity (0x09E2:0x106D "YC3122 Printer demo"),
the state the 6181 re-enumerates into after `10 FF E0 AA AA`.

Sends ONLY:
  10 FF FF <rand>                        handshake (4 bytes)
  1B 10 00 06 00 00 02 00 00 00 00 00 33 type-2 hello frame
Never type 3/4/6/7 (flash range / data / checksum / finish).

Usage: probe_bootloader_usb.py [--heuristic-ids] [rand_hex]
"""
import sys
import time

import usb.core
import usb.util

BOOT_VID, BOOT_PID = 0x09E2, 0x106D
OUT, IN = 0x01, 0x81


def hello_frame():
    body = bytes([0x1B, 0x10, 0x00, 0x06, 0x00, 0x00, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00])
    return body + bytes([sum(body) & 0xFF])


def dump(dev):
    print(f"  {dev.idVendor:04x}:{dev.idProduct:04x}")
    for a in ("iManufacturer", "iProduct", "iSerialNumber"):
        try:
            print(f"    {a} = {usb.util.get_string(dev, getattr(dev, a))!r}")
        except Exception as e:
            print(f"    {a} err: {e}")


def collect(dev, seconds=3.0):
    out = []
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            data = bytes(dev.read(IN, 64, timeout=400))
            if data:
                out.append(data)
        except usb.core.USBTimeoutError:
            continue
        except Exception as e:
            print(f"  read err: {e}")
            break
    return out


def main():
    rand = int(sys.argv[-1], 16) if len(sys.argv) > 1 and sys.argv[-1].startswith("0x") else 0x5A

    for dev in usb.core.find(find_all=True):
        if dev.idVendor == BOOT_VID and dev.idProduct == BOOT_PID:
            target = dev
            break
    else:
        print("bootloader 09e2:106d not on the bus — scanning all devices:")
        for d in usb.core.find(find_all=True):
            dump(d)
        return 1

    print("bootloader device:")
    dump(target)
    cfg = target.get_active_configuration()
    intf = cfg[(0, 0)]
    try:
        usb.util.claim_interface(target, intf)
    except Exception as e:
        print(f"claim failed: {e}")
        return 2

    # stage A: try read-without-write first (is anything pending?)
    print("stage A: passive read 1.5 s")
    for b in collect(target, 1.5):
        print(f"  <- {b.hex(' ')}")

    # stage B: handshake
    hs = bytes([0x10, 0xFF, 0xFF, rand])
    print(f"stage B: handshake {hs.hex(' ')}")
    try:
        n = target.write(OUT, hs, timeout=3000)
        print(f"  wrote {n} B")
    except Exception as e:
        print(f"  write err: {e}")
    for b in collect(target, 3.0):
        print(f"  <- {b.hex(' ')} {b.decode('latin1','replace')!r}")

    # stage C: hello frame
    h = hello_frame()
    print(f"stage C: hello frame {h.hex(' ')}")
    try:
        n = target.write(OUT, h, timeout=3000)
        print(f"  wrote {n} B")
    except Exception as e:
        print(f"  write err: {e}")
    for b in collect(target, 3.0):
        print(f"  <- {b.hex(' ')}")

    usb.util.release_interface(target, intf)
    usb.util.dispose_resources(target)
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
