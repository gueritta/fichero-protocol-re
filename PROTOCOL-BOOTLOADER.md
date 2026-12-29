# PROTOCOL-BOOTLOADER — AiYin/Fichero 6181 firmware update (OTA) protocol

Source: `com.luckprinter.sdk_new/device/aiyin/firmupdate/` in com.lj.fichero APK (apktool smali_classes2):
`AiyinFirmwareUpdater`, `UpdatePrinterESC`, `DataAnalyzeESC`, `DataOperate`.

All byte facts are [seen] in smali. Nothing here is hardware-verified yet — treat as spec,
verify with the 2-command probe before implementing.

## Distribution chain (server side)

The app gets firmware through LuckJingle backends:

- Guest token: `POST https://api.fichero.luckjingle.com/api/apis/auth/tourist_login?deviceId=<any>` → `data.token`
- Firmware row: `GET https://api.fichero.luckjingle.com/api/apis/public/firmware?bluetooth_name=&sn=&model=&version=`
  with `Authorization: Bearer <token>` → `data.media.files` = download URL (empty when no newer FW is published)
- SDK-side check (DeviceChecker): `POST https://api.gj.luckjingle.com/api/sdk/check2`
  form: `sn, softwareVersion, mac, model, bluetoothname` → `result` = null when up to date
- Machine table: `GET https://api.fichero.luckjingle.com/api/apis/printing/v1/machine`
  (14 machines; FICHERO_6181 = id 9, printerCategorys 2, sketches `50*15,50*30,50*40,50*50`)

Observed 2026-12-22: V3.0.0_YC is current — no firmware row published, so no OTA .bin is
publicly downloadable right now. The flow above is how to catch the next one.

## Bootloader entry (raw write, no frame)

    10 FF E0 AA AA     enter update mode      (safeWrite, then 1000 ms sleep)

Then handshake (write-with-response, 4 bytes):

    10 FF FF <rand>    <rand> = random byte 0x00..0xFF

## Framed exchange — DataAnalyzeESC.Package / analyzePacket

TX frame (p2 = payload length):

    1B 10 | lenHi lenLo | 00 00 | type | 00 00 00 | dlenHi dlenLo | payload | sum
            (u16 BE,          (outer len = dlen + 6)                 (u16 BE,   (sum of all
             len = p2+6)                                             p2)         previous bytes)

RX frame (analyzePacket): same shape — `1B 10 xx xx xx xx type xx xx xx lenHi lenLo payload sum`,
len at [10..11] (u16 BE), payload from [12], checksum = byte sum over all but last.
Length guards (smali, `analyzePacket`): `13 <= len <= 320` and `dlen <= 300` — the inner
`> 300` guard is the one that actually truncates a 256-byte packet (see the audit below).

## Command types

| type | name        | payload                                | response |
|------|-------------|----------------------------------------|----------|
| 2    | hello/query | —                                      | type 2; the retry loop is a 10-iteration guard in the decompiled form, not a working retry counter — any null/parse failure aborts at once |
| 3    | flash range | flashSel, startAddr u32 BE, endAddr u32 BE | type 3 (0xMH D11s doc calls this "prepare erase" — semantics unresolved, keep the no-fuzz rule) |
| 4    | data packet | flashSel, pktIdx u32 BE, lenHi, lenLo, data | type 4 — the frame carries a 7-byte inner header, so inner `dlen = packetLen + 7` (263 for a full packet, 14 for a 7-byte tail); outer len 269 / 20 |
| 6    | checksum    | flashSel, startAddr u32 BE, endAddr u32 BE | type 6 — `payload[0]` = status (0 = ok), `payload[1..4]` = u32 BE checksum; mismatch returns code 9 |
| 7    | finish/reset| —                                      | (no check in app) |

## Update flow (UpdatePrinterESC.update)

1. `10 FF E0 AA AA` + sleep 1000
2. sendComm(2) until response type == 2 (10-iteration guard; see the table above)
3. `10 FF FF <rand>` handshake (written **after** the type-2 loop in the decompiled source,
   followed by a second type-2 — recommend handshake-first; the source order may be a
   decompiler artifact)
4. sendComm(3, [flashSel, startAddr, endAddr])   // startAddress comes from `R.id.background`,
   which resolves to 0x01020000 in this build — not a literal constant
5. for each 256-byte packet: sendComm(4, [flashSel, pktIdx, lenHi, lenLo, data]), expect type 4
6. sendComm(6, [flashSel, start, end]) — compare returned u32 checksum against local
   checksum (plain byte sum of the whole image, DataOperate.check)
7. sendComm(2), then sendComm(7) — finish

Notes:
- Packets are raw (no encryption in this path; `Protocol_Encry` exists in UpdatePrinterESC
  but is not called by the AiYin update loop).
- File is split into 256-byte packets; last packet may be short (lenHi/lenLo carry it).
- `flashSel` is always 0 in this path — `startUpdate()` hardcodes `setFlashSel((byte) 0)`;
  no 6181 code path ever sets it to anything else.
- The entry point is `updatePrinterLuck(File, UpdateListener)` (6181 via `AiYinA4Device`),
  not two separate `$8`/`$2` entry points. Chain:
  `AiYinA4Device.updatePrinterLuck(File, UpdateListener)` →
  `AiyinFirmwareUpdater.doUpdateFirmware(File, UpdateListener)` → `UpdatePrinterESC`.
  Evidence: `recovered/from-chat/older/sources/luckprinter/sdk_new/device/aiyin/AiYinA4Device.java`
  (line 3 declares `updatePrinterLuck`, line 11 calls `doUpdateFirmware`) and
  `AiyinFirmwareUpdater.java` (the `doUpdateFirmware` body constructs the
  `UpdatePrinterESC` runner).
- Error codes on the ESC path are only the ints 0/6/7/8/9 (type-3 fail 7, type-4 fail 8,
  mismatch 9, early fail 6); the `LJOtaErrorCode` MD5/SIZE/SIGNATURE set belongs to a
  different (BT-class) OTA path.
- **Integrity model:** the only image check is the type-6 byte-sum — no MD5, no size, no
  signature. This is *not* an authenticated update channel.
- A 276-byte type-4 frame needs BLE MTU >= 279 or fragmentation.

## Cross-family note

`LJFirmwareNoEncryptUpdater` is **not** the same protocol — it uses `FF 01/02/03` with a
negotiated chunk size (no `1B 10` frame, no CRC32). Within the `1B 10` family the sibling
updaters are `normal/base/LJFirmwareUpdater`, `LJFirmwareEncryptUpdater` and
`YXFirmwareUpdater` (CRC-ish per-packet sums, no `1B 10` header). Worth cross-reading if the
6181 bootloader ever answers with an unexpected type.

## Open questions

- Is there a flash READ command type the app doesn't use? Not in the SDK. If it exists,
  it would allow dumping the running firmware directly. Only discoverable by fuzzing types
  in update mode (danger: could erase flash — do NOT fuzz type 3/4/6/7 payloads on the
  real device).
- Does `10 FF FF <rand>` echo the rand back? **ANSWERED: no** — the D11 Pro image audit
  (`ref-aiyin-d11pro-2.3.4-firmware-audit.json`, "diagnostic challenge/reply") shows the
  `10 FF FF nn` handler replies with the nibble fold
  `(((nn>>4)|(nn&15))<<4) | ((nn>>4)&(nn&15))` — the same transform the live diagnostic
  challenge returns in normal mode (`PRINTER-COMMAND-DICTIONARY.md` § 8,
  `sessions/AUDIT-2026-12-29.md` § 1.6; `sessions/AUDIT-BOOTLOADER-2026-12-29.md` § 5.1).
  Caveat: that evidence is from the D11 Pro image, not a 6181 image, but the APK updater
  is the same one, so it is the best available prior. `Random().nextInt(255)` also means
  the rand byte is never 0xFF.
- What does the type-2 response payload carry (bootloader version?)

## Audit status

A line-by-line audit against the decompiled SDK is in
`sessions/AUDIT-BOOTLOADER-2026-12-29.md` (414 lines): every wire byte was re-derived from
`Package()` / `analyzePacket()` in Python and found correct; the 12 glue defects it reports
(type-4 inner length, type-6 status byte, retry guard, handshake order, startAddress
provenance, `flashSel` hardcoded 0, entry point, unauthenticated update channel) are
incorporated above. Entry-point chain confirmed from the recovered sources:
`AiYinA4Device.updatePrinterLuck(File, UpdateListener)` →
`AiyinFirmwareUpdater.doUpdateFirmware(File, UpdateListener)` → `UpdatePrinterESC`
(`recovered/from-chat/older/sources/luckprinter/sdk_new/device/aiyin/AiYinA4Device.java`
lines 3/11; `AiyinFirmwareUpdater.java`).

Nothing in this spec is hardware-verified in update mode: only two live facts exist
(entry `10 FF E0 AA AA` -> re-enumeration `09e2:106d`; type-2 reply `PR:BOOT_MODE`).
