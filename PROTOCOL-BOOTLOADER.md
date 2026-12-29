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
len at [10..11] (u16 BE, max 0x12C), payload from [12], checksum = byte sum over all but last.
Length guard: 13 <= len <= 0x140.

## Command types

| type | name        | payload                                | response |
|------|-------------|----------------------------------------|----------|
| 2    | hello/query | —                                      | type 2 (retried up to 10x at start) |
| 3    | flash range | flashSel, startAddr u32 BE, endAddr u32 BE | type 3 (0xMH D11s doc calls this "prepare erase" — semantics unresolved, keep the no-fuzz rule) |
| 4    | data packet | flashSel, pktIdx u32 BE, lenHi, lenLo, 256B | type 4 |
| 6    | checksum    | flashSel, startAddr u32 BE, endAddr u32 BE | type 6, payload[0..3] = u32 BE checksum |
| 7    | finish/reset| —                                      | (no check in app) |

## Update flow (UpdatePrinterESC.update)

1. `10 FF E0 AA AA` + sleep 1000
2. `10 FF FF <rand>` handshake
3. sendComm(2) until response type == 2 (max 10 attempts)
4. sendComm(3, [flashSel, startAddr, endAddr])   // startAddress field defaults to 0x1020000
5. for each 256-byte packet: sendComm(4, [flashSel, pktIdx, lenHi, lenLo, data]), expect type 4
6. sendComm(6, [flashSel, start, end]) — compare returned u32 checksum against local
   checksum (plain byte sum of the whole image, DataOperate.check)
7. sendComm(2), then sendComm(7) — finish

Notes:
- Packets are raw (no encryption in this path; `Protocol_Encry` exists in UpdatePrinterESC
  but is not called by the AiYin update loop).
- File is split into 256-byte packets; last packet may be short (lenHi/lenLo carry it).
- The SDK exposes firmware update from AiYinA4Device$8 and AiYinNormalDevice$2.

## Cross-family note

The same `1B 10` frame family is used by the sibling updaters in the SDK —
`normal/base/LJFirmwareUpdater`, `LJFirmwareNoEncryptUpdater`, `LJFirmwareEncryptUpdater`,
`YXFirmwareUpdater` (CRC32-based), `hanyin/HYFirmwareUpdater` (CRC32) — i.e. one bootloader
design across the whole Lujiang lineup. Worth cross-reading if the 6181 bootloader ever
answers with an unexpected type.

## Open questions

- Is there a flash READ command type the app doesn't use? Not in the SDK. If it exists,
  it would allow dumping the running firmware directly. Only discoverable by fuzzing types
  in update mode (danger: could erase flash — do NOT fuzz type 3/4/6/7 payloads on the
  real device).
- Does `10 FF FF <rand>` echo the rand back? Unverified. (Note: outside update mode this
  same `10 FF FF nn` prefix is the **diagnostic challenge**, whose reply is a live-verified
  nibble transform — `(((nn>>4)|(nn&15))<<4) | ((nn>>4)&(nn&15))` — not an echo; see
  `PRINTER-COMMAND-DICTIONARY.md` § 8 and `sessions/AUDIT-2026-12-29.md` § 1.6. The two are
  context-dependent and must not be conflated.)
- What does the type-2 response payload carry (bootloader version?)
