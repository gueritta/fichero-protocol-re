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
  (printerCategorys 2 → 7 machine rows; the 6181 is `id 9` in the *model* table
  `printer_model_list`, 13 models; sketches `50*15,50*30,50*40,50*50`)
  [corrected — audit §6 / §7: the earlier "14 machines" was a model-table count, not machines]

Observed 2026-12-22: V3.0.0_YC is current — no firmware row published, so no OTA .bin is
publicly downloadable right now. The flow above is how to catch the next one.

## Bootloader entry (raw write, no frame)

    10 FF E0 AA AA     enter update mode      (safeWrite, then 1000 ms sleep)

Then handshake (write-with-response, 4 bytes):

    10 FF FF <rand>    <rand> = random byte 0x00..0xFF

[corrected — audit §2.1: the handshake is written **after** the type-2 loop in the source, not
before it; see the ordered flow below. `Random().nextInt(255)` means `<rand>` is never 0xFF.]

## Framed exchange — DataAnalyzeESC.Package / analyzePacket

TX frame (p2 = payload length):

    1B 10 | lenHi lenLo | 00 00 | type | 00 00 00 | dlenHi dlenLo | payload | sum
            (u16 BE,          (outer len = dlen + 6)                 (u16 BE,   (sum of all
             len = p2+6)                                             p2)         previous bytes)

RX frame (analyzePacket): same shape — `1B 10 xx xx xx xx type xx xx xx lenHi lenLo payload sum`,
len at [10..11] (u16 BE), payload from [12], checksum = byte sum over all but last.
Length guards (smali, `analyzePacket`): `len` (total received frame) ∈ [13, 320] and inner
`dlen` at [10:12] ≤ 300 — the inner `> 300` guard is the one that actually truncates a
256-byte packet. The outer `len` at [2:4] is **never checked** by `analyzePacket`.
[corrected — audit §2.3: the guards are the integer literals 13 / 320 / 300 (the older prose
wrote them as `0x12C` / `0x140` and did not say which of the three length fields each bound
applies to).]

## Command types

| type | name        | payload                                | response |
|------|-------------|----------------------------------------|----------|
| 2    | hello/query | —                                      | type 2; the loop is a **broken guard**, not a retry count — `i` is never reset before it in the decompiled form, and any null reply / `analyzePacket` parse failure returns 6 at once, so it is effectively "send once, hard-fail" [corrected — audit §2.1; the earlier "retried up to 10x" was wrong] |
| 3    | flash range | flashSel, startAddr u32 BE, endAddr u32 BE | type 3 (0xMH D11s doc calls this "prepare erase" — semantics unresolved, keep the no-fuzz rule) |
| 4    | data packet | flashSel, pktIdx u32 BE, lenHi, lenLo, data | type 4 — the frame carries a 7-byte inner header, so inner `dlen = packetLen + 7` (263 for a full packet, 14 for a 7-byte tail); outer len 269 / 20 [corrected — audit §2.2: the inner length is **not** 256; an implementer who sends `dlen = 256` gets a frame `analyzePacket` rejects and the ack loop hangs on packet 1] |
| 6    | checksum    | flashSel, startAddr u32 BE, endAddr u32 BE | type 6 — `payload[0]` = status (0 = ok), `payload[1..4]` = u32 BE checksum; mismatch returns code 9 [corrected — audit §2.4: there is a status byte at `payload[0]`, so it is not a pure `payload[0..3]` u32 BE checksum field; reading it as one is off by one and never matches] |
| 7    | finish/reset| —                                      | (no check in app) |

## Update flow (UpdatePrinterESC.update)

1. `10 FF E0 AA AA` + sleep 1000
2. sendComm(2) until response type == 2 — a 10-iteration **guard**, not a retry counter
   (see the table above)
3. `10 FF FF <rand>` handshake (written **after** the type-2 loop in the decompiled source,
   followed by a second type-2 — recommend handshake-first; the source order may be a
   decompiler artifact) [corrected — audit §2.1: the handshake comes *after* the type-2 loop
   in the source, so the earlier "handshake, then poll" order was the doc's recommendation,
   not what the code does]
4. sendComm(3, [flashSel, startAddr, endAddr])   // startAddress default is `R.id.background`
   — an aapt resource id, **not** a literal; 0x01020000 is the D11 Pro audit's assumption and
   that image's load address is consistent with it, but the id is unresolvable here and the
   6181 need not share it — pass `setStartAddress()` explicitly if it matters
   [corrected — audit §3]
5. for each 256-byte packet: sendComm(4, [flashSel, pktIdx, lenHi, lenLo, data]), expect type 4
   — remember the 7-byte inner header: inner dlen = packetLen + 7 [corrected — audit §2.2]
6. sendComm(6, [flashSel, start, end]) — compare returned u32 checksum (`payload[1..4]`, after
   the `payload[0] == 0` status) against the local checksum (plain byte sum of the whole image,
   DataOperate.check — an `int` sum, wrap like the SDK does)
   [corrected — audit §2.4]
7. sendComm(2), then sendComm(7) — finish

Notes:
- Packets are raw (no encryption in this path; `Protocol_Encry` exists in UpdatePrinterESC
  but is not called by the AiYin update loop).
- File is split into 256-byte packets; last packet may be short (lenHi/lenLo carry it) —
  unless the image length is an exact multiple of 256, in which case the last packet is a
  full 256 bytes and *is* sent [audit §6.4].
- `flashSel` is always 0 in this path — `startUpdate()` hardcodes `setFlashSel((byte) 0)`;
  no 6181 code path ever sets it to anything else.
- The entry point is `updatePrinterLuck(File, UpdateListener)` (6181 via `AiYinA4Device`),
  not two separate `$8`/`$2` entry points [corrected — audit §6.8: `$8`/`$2` are jadx-numbered
  `Runnable`s inside that single method and drift with any rebuild]. Chain:
  `AiYinA4Device.updatePrinterLuck(File, UpdateListener)` →
  `AiyinFirmwareUpdater.doUpdateFirmware(File, UpdateListener)` → `UpdatePrinterESC`.
  Evidence: `recovered/from-chat/older/sources/luckprinter/sdk_new/device/aiyin/AiYinA4Device.java`
  (line 3 declares `updatePrinterLuck`, line 11 calls `doUpdateFirmware`) and
  `AiyinFirmwareUpdater.java` (the `doUpdateFirmware` body constructs the
  `UpdatePrinterESC` runner).
- Error codes on the ESC path are only the ints 0/6/7/8/9 (type-3 fail 7, type-4 fail 8,
  mismatch 9, early fail 6); the `LJOtaErrorCode` MD5/SIZE/SIGNATURE set belongs to a
  different (BT-class) OTA path, not to this one [corrected — audit §6.9].
- **Integrity model:** the only image check is the type-6 byte-sum — no MD5, no size, no
  signature. This is *not* an authenticated update channel; the image is uploaded verbatim
  [corrected — audit §6 item 12: the doc was previously silent on this, and the `LJOtaErrorCode`
  MD5/SIZE/SIGNATURE codes do not exist on this path].
- A 276-byte type-4 frame needs BLE MTU >= 279 or fragmentation.

## Cross-family note

`LJFirmwareNoEncryptUpdater` is **not** the same protocol — it uses `FF 01/02/03` with a
negotiated chunk size (no `1B 10` frame, no CRC32) [corrected — audit §4: the earlier
"one `1B 10` frame family across the whole Lujiang lineup" was overstated]. The `1B 10`
container is reused by AiYin + `YXFirmwareUpdater` only; `YXFirmwareUpdater` uses a byte-add
per-packet sum, **not** CRC32. `normal/base/LJFirmwareUpdater` is a dispatcher, not an
updater. Worth cross-reading if the 6181 bootloader ever answers with an unexpected type —
but do not read the LJ normal family as evidence for the 6181 bootloader.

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
are incorporated above, each marked `[corrected — audit §…]` at the point it applies:

| # | audit § | correction |
|---|---|---|
| 1 | §2.2 | type-4 inner `dlen` = packetLen + 7 (263), not 256 |
| 2 | §2.4 | type-6 `payload[0]` = status 0, checksum at `payload[1..4]` |
| 3 | §2.1 | type-2 loop is a broken guard, not "retried up to 10x" |
| 4 | §2.1 | handshake is written **after** the type-2 loop |
| 5 | §3 | startAddress is `R.id.background`, 0x01020000 is an assumption |
| 6 | §4 | `LJFirmwareNoEncryptUpdater` is a different protocol; no CRC32, no `1B 10` |
| 7 | §2.3 | guards are `len ∈ [13,320]`, `dlen ≤ 300` (not `0x12C`/`0x140`) |
| 8 | §6/§7 | 13 models / 7 machines, not "14 machines" |
| 9 | §6.7 | `flashSel` is hardcoded 0 in this path (no multi-bank) |
| 10 | §6.8 | single entry point `updatePrinterLuck(File, UpdateListener)` |
| 11 | §6.9 | `LJOtaErrorCode` belongs to a different OTA path |
| 12 | §6 | only a byte-sum check — no MD5/size/signature; unauthenticated |

Every **frame/wire-byte table row is unchanged** by this pass — only prose and glue around
them. Entry-point chain confirmed from the recovered sources:
`AiYinA4Device.updatePrinterLuck(File, UpdateListener)` →
`AiyinFirmwareUpdater.doUpdateFirmware(File, UpdateListener)` → `UpdatePrinterESC`
(`recovered/from-chat/older/sources/luckprinter/sdk_new/device/aiyin/AiYinA4Device.java`
lines 3/11; `AiyinFirmwareUpdater.java`).

Nothing in this spec is hardware-verified in update mode: only two live facts exist
(entry `10 FF E0 AA AA` -> re-enumeration `09e2:106d`; type-2 reply `PR:BOOT_MODE`).
