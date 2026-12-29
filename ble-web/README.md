# ble-web — browser BLE print interface for the Fichero printers

No server, no app, no dependencies. Web Bluetooth (`navigator.bluetooth`) talks to the printer
directly from the browser; the protocol bytes come from `protocol.js`, which is a 1:1 copy of
the verified command table in `../PROTOCOL-6181.md`.

## Run

Serve over HTTP on localhost (Web Bluetooth is blocked on `file://`):

```
cd ble-web && python3 build.py && python3 -m http.server 8090
# then open on the phone:  http://127.0.0.1:8090/dist.html
```

`dist.html` is the single-file build (`index.html` + `protocol.js` inlined) — you can also open
it straight from a Chromium-based browser served over LAN HTTPS.

## What it does

- **Scan BLE** → filters on service `0xFF00` and the names `FICHERO_6181` / `CRAFTS&CO`
- **Connect** → discovers the FF00 service, takes the WRITE characteristic (ff02) and subscribes
  to notifications (ff01/ff03)
- **Print** → image file *or* text → 1bpp raster → `10 FF FE 01`, 12×`00`, raster frame, `AA` ack
  wait, `1B 4A 50`, `10 FF FE 45`
- **Framing** → `1D 76 30` raw (little-endian) or `1F 10` zlib (big-endian) — both
  hardware-verified on the 6181
- **Model / FW** → `10 FF 20 F0` / `10 FF 20 F1` / `10 FF 20 F2` / `10 FF 20 EF` / `10 FF 50 F1`
  (gb2312 replies)
- **Status** → `10 FF 40`, decodes the reply bitfield (`isPrinting/isOpen/isLackPaper/isLackElec/
  isOverheat/isRecharge`); `FF nn` replies are decoded as error codes
  (`AiYinUploadErrorCode`: 0x01→2, 0x02→1, 0x04→0, 0x08→3)
- **Commands** → all-info (`10 FF 70`), battery (`10 FF 50 F1` → percent), time format (`10 FF B0`),
  density get/set (`10 FF 11` / `10 FF 10 00 nn`), shutdown timer get/set (`10 FF 13` /
  `10 FF 12 HH LL` big-endian, minutes), speed get/set (`10 FF 20 A0` / `10 FF C0 nn`),
  print width (`10 FF 15 lo hi` little-endian), printer mode (`10 FF 30 27 nn`),
  heating level (`1F 70 01 nn`), label auto-adjust (`1F 11 nn`), recovery (`10 FF 04`),
  platform ID (`FC FF 00 02 45 02 00 46`), batch markers (`1B BB CC/BB/AA`),
  position (`1D 0C`), plus a raw-hex sender for everything else
- **Feed 80** → `1B 4A 50`, **Disconnect**

## Transport rules (from PROTOCOL-TRANSPORT.md)

- 20-byte chunks, write-with-response, next chunk when the previous write resolves (callback-paced,
  0 ms fixed delay). TiMini-Print uses 50 ms; both work.
- Enable → wakeup (12×00) → frame → `AA` on FF01 → feed → stop.
- A raster wider than 1648 dots locks the 6181 up (battery/watchdog reset recovers it, ~40 min;
  `10 FF 04` recovery replies `OK` but does *not* clear a lock-up). The earlier "`0xB9` status
  latch" was a misread of the MTU announcement `02 B9 00` (MTU 185).
