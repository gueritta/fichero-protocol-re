#!/usr/bin/env python3
"""probe_usb.py — FICHERO_6181 over USB: zero-paper command/reply channel probe.

Run on the Mac: ~/fichero-venv/bin/python probes/probe_usb.py [command_hex]

Sends a single command to bulk-OUT (EP 0x01) and reads bulk-IN (EP 0x81).
Default command = model query 10 FF 20 F0 (safest possible probe).

The 6181 enumerates as: 0x353D:0x1251 "Printer" (serial D4132W352613109),
config 1, interface 0 (Printer class 7/1/2 — bidirectional), EP 0x01 OUT bulk 64 B,
EP 0x81 IN bulk 64 B. If bulk-IN echoes the same replies as BLE FF01, the USB pipe
reaches the same command processor — which also makes the bootloader path
(10 FF E0 AA AA -> 10 FF FF <rand> -> 1B 10 frames) reachable over USB.
"""
import sys
import time

import usb.core
import usb.util

VID, PID = 0x353D, 0x1251
OUT, IN = 0x01, 0x81
TIMEOUT_MS = 3000


def main() -> int:
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("no 0x353D:0x1251 on the bus")
        return 1
    print(f"found {dev.idVendor:04x}:{dev.idProduct:04x} "
          f"bcdDevice {dev.bcdDevice:04x} serial "
          f"{usb.util.get_string(dev, dev.iSerialNumber)!r}")

    cmd_hex = sys.argv[1] if len(sys.argv) > 1 else "10 ff 20 f0"
    try:
        cmd = bytes.fromhex(cmd_hex.replace(" ", ""))
    except ValueError:
        print("bad hex")
        return 2

    cfg = dev.get_active_configuration()
    intf = cfg[(0, 0)]
    try:
        usb.util.claim_interface(dev, intf)
    except Exception as e:
        print(f"claim failed: {e} (CUPS job in flight?)")
        return 3

    try:
        dev.set_interface_altsetting(intf)
        n = dev.write(OUT, cmd, timeout=TIMEOUT_MS)
        print(f"bulk-OUT <- {cmd.hex(' ')}  ({n} bytes written)")
        time.sleep(0.5)
        replies = []
        deadline = time.time() + 3.0
        while time.time() < deadline:
            try:
                data = bytes(dev.read(IN, 64, timeout=400))
                if data:
                    replies.append(data)
                    break
            except usb.core.USBTimeoutError:
                continue
        if replies:
            b = replies[0]
            print(f"bulk-IN -> {b.hex(' ')}  ascii {b.decode('latin1', 'replace')!r}")
        else:
            print("bulk-IN: no reply in 3 s")
    finally:
        usb.util.release_interface(dev, intf)
        usb.util.dispose_resources(dev)
    return 0


if __name__ == "__main__":
    sys.exit(main())
