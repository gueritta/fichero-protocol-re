# tools

## `verify_ble.py` — hardware verification for the protocol docs

Validates the risky assumptions in [PROTOCOL-TRANSPORT.md](../PROTOCOL-TRANSPORT.md) against a
real printer. It is a *minimal* test: connect → enable → paper → one image frame → stop.

### Where to run it

**Not** inside the Operit proot on the phone — that Ubuntu has no BLE device
(`/dev/hci*` absent, `/sys/class/bluetooth` not readable from proot). Run it on:

- a Linux/macOS PC with a Bluetooth adapter (Bleak/BlueZ), or
- any machine with BLE that can `pip install bleak`.

```bash
pip install bleak
python3 verify_ble.py --scan                       # list nearby BLE devices
python3 verify_ble.py --name "CRAFTS&CO|4777_BLE"  # 4777
python3 verify_ble.py --name "FICHERO_6181_BLE"        # 6181 (advert name confirmed)
python3 verify_ble.py --name AA:BB:CC:DD:EE:FF --device 4777
python3 verify_ble.py --name "FICHERO_6181_BLE" --width 1648   # 1648 = 216 mm (real head; safe max)
```

Dry-run (no BLE, just build and print the bytes):

```bash
python3 verify_ble.py --dry-run --device 4777
python3 verify_ble.py --dry-run --device 6181
```

### What it checks

1. Service `0000ff00` present; write char chosen by **WRITE property** (FF02 in practice).
2. Notify chars `ff01` + `ff03` subscribed.
3. `10 FF FE 01` (enable) → `1F 80 01 50` (paper) → `1F 10` image frame → `10 FF FE 45` (stop).
4. 20-byte chunks, **write-with-response**, next chunk after the previous write returns.

### Expected result

The printer wakes, prints a thin striped band (a 384×8-dot for 4777 / 1648×8-dot for 6181
test raster), and stops. If it does, the framing + pacing + UUIDs in the doc are confirmed
on hardware. The 6181's real head is 1648 dots (216 mm); never send a wider raster (see
`PROTOCOL-6181.md` § 2 HARD LIMIT).

### If it fails

- Capture the notify bytes printed by the script (the `--> notify` lines) and compare
  against `FF 10 xx xx xx xx` (the overrun report) or any status frames.
- Try `--device 6181` with the width it prints if the banner is clipped.
- The most likely mismatch: the header endianness (try the `1D FE` variant mention in
  `PROTOCOL-TRANSPORT.md` §3) or the write char.
