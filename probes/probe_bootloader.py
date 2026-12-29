#!/usr/bin/env python3
"""probe_bootloader.py — staged, read-only bootloader probe over USB.

Stages (each gated on the previous):
  0 baseline  : 10 FF 20 F0 -> expect FICHERO_6181 (normal mode)
  1 enter     : 10 FF E0 AA AA, 1.2 s sleep, re-scan the bus (catches re-enumeration)
  2 handshake : 10 FF FF <rand> -> record reply (echo? nibble? silence?)
  3 hello     : 1B 10 framed type-2 -> record reply

NEVER sends type 3 (flash range) / 4 (data) / 6 (checksum) / 7 (finish) frames.
Worst case of stage 1: device stays in update mode -> battery/watchdog self-recovery
(~40 min, same as the over-width lock-up). No flash content is touched.

Usage: probe_bootloader.py [--stage N] [--all] [--rand NN]
"""
import argparse
import sys
import time

import usb.core
import usb.util

VID, PID = 0x353D, 0x1251
OUT, IN = 0x01, 0x81


def list_devices():
    out = []
    for d in usb.core.find(find_all=True):
        try:
            out.append((d.idVendor, d.idProduct, d.bus, d.address))
        except Exception:
            pass
    return out


def find_printer():
    return usb.core.find(idVendor=VID, idProduct=PID)


def collect_replies(dev, seconds=3.0):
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
            print(f"  read error: {e}")
            break
    return out


def tx_frame(ftype, payload=b""):
    """1B 10 | lenHi lenLo | 00 00 | type | 00 00 00 | dlenHi dlenLo | payload | sum"""
    p2 = len(payload)
    body = bytes([0x1B, 0x10, (p2 + 6) >> 8, (p2 + 6) & 0xFF, 0, 0,
                  ftype, 0, 0, 0, p2 >> 8, p2 & 0xFF]) + payload
    return body + bytes([sum(body) & 0xFF])


def stage0(dev):
    print("== stage 0: baseline (normal mode) ==")
    dev.write(OUT, bytes([0x10, 0xFF, 0x20, 0xF0]), timeout=3000)
    for b in collect_replies(dev, 2.0):
        print(f"  bulk-IN -> {b.hex(' ')}  ascii {b.decode('latin1', 'replace')!r}")
    return True


def stage1(dev):
    print("== stage 1: enter update mode (10 FF E0 AA AA) ==")
    before = (dev.bus, dev.address)
    dev.write(OUT, bytes([0x10, 0xFF, 0xE0, 0xAA, 0xAA]), timeout=3000)
    print("  sent. sleeping 1.2 s, then re-scanning the bus...")
    time.sleep(1.2)
    devs = list_devices()
    print("  bus now:", [(f"{v:04x}:{p:04x}", b, a) for v, p, b, a in devs])
    after = find_printer()
    if after is not None and (after.bus, after.address) == before:
        return dev  # same instance — keep the claimed handle
    # re-enumerated or gone: drop the old handle, hand back the fresh (unclaimed) one
    try:
        usb.util.release_interface(dev, dev.get_active_configuration()[(0, 0)])
        usb.util.dispose_resources(dev)
    except Exception:
        pass
    return after


def stage2(dev, rand):
    print(f"== stage 2: handshake (10 FF FF {rand:02x}) ==")
    dev.write(OUT, bytes([0x10, 0xFF, 0xFF, rand]), timeout=3000)
    got = collect_replies(dev, 3.0)
    if not got:
        print("  no reply")
        return True  # silence is a result; continue to hello
    for b in got:
        print(f"  bulk-IN -> {b.hex(' ')}  ascii {b.decode('latin1', 'replace')!r}")
    return True


def stage3(dev):
    print("== stage 3: hello frame (type 2) ==")
    f = tx_frame(2)
    print(f"  bulk-OUT <- {f.hex(' ')}")
    dev.write(OUT, f, timeout=3000)
    got = collect_replies(dev, 3.0)
    if not got:
        print("  no reply")
    for b in got:
        print(f"  bulk-IN -> {b.hex(' ')}")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=0)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--rand", type=lambda s: int(s, 16), default=0x5A)
    args = ap.parse_args()

    if args.all:
        stages = [0, 1, 2, 3]
    else:
        stages = [args.stage]

    dev = None
    claimed = False
    for s in stages:
        if s == 0:
            dev = find_printer()
            if dev is None:
                print("no printer on the bus")
                return 1
            cfg = dev.get_active_configuration()
            intf = cfg[(0, 0)]
            try:
                usb.util.claim_interface(dev, intf)
                claimed = True
            except Exception as e:
                print(f"claim failed: {e}")
                return 2
            stage0(dev)
        elif s == 1:
            prev = dev
            dev = stage1(dev)
            if dev is None:
                print("device left the bus or re-enumerated to another VID/PID — stopping")
                print("(do NOT force anything; it self-recovers via battery/watchdog if stuck).")
                return 3
            if dev is not prev:
                claimed = False  # fresh handle after re-enumeration
        else:
            if dev is None:
                dev = find_printer()
            if dev is None:
                print("no printer on the bus for this stage")
                return 4
            if not claimed:
                try:
                    cfg = dev.get_active_configuration()
                    usb.util.claim_interface(dev, cfg[(0, 0)])
                    claimed = True
                except Exception as e:
                    print(f"claim failed: {e}")
                    return 5
            if s == 2:
                stage2(dev, args.rand)
            elif s == 3:
                stage3(dev)
    try:
        usb.util.release_interface(dev, cfg[(0, 0)])
        usb.util.dispose_resources(dev)
    except Exception:
        pass
    print("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
