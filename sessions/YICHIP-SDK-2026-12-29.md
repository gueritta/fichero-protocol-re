# YICHIP vendor SDK found — YC16xx OTA bootloader source (2026-12-29)

Chased the Gitee mirror + YICHIP orgs after the USB bootloader reveal. The Gitee mirror
(`gitee.com/dengzhiqian/Yc3122`) is identical to the GitHub docs repo (no code). The
Gitee user also has a **`yc3121`** repo (README only, stub).

**The real find:** GitHub org **`Yichip-Microelectronics`** publishes a full vendor SDK:

- `Yichip-Microelectronics/16xx` — YC16xx **chip vendor SDK** (datasheets, EVB schematics,
  SDK libraries, module demos, **OTA bootloader source**)
- `Yichip-Microelectronics/YC3121` — README only (sibling chip, stub)
- `yichip/yc1021-bt-sdk` — another chip line (not pulled)

Cloned to `/tmp/yichip16xx` during this pass — `/tmp` is volatile and that path no longer
exists. The clone was re-fetched into the node-local `firmware-corpus/yichip16xx/` (HEAD
`68ce48a6171de86ec6b3e4b8f60b35a1f40d6e06`); the tree quoted below is that repo
(`Yichip-Microelectronics/16xx`), re-clone it if the node-local copy is unavailable.

## What the 16xx SDK contains

`SDK/ModuleDemo/OTA/ota_boot/user/` — the **vendor's own OTA bootloader, source-complete**:

| file | content |
|---|---|
| `main.c` | boot main: reads `flash_ota_flag` at a flag address; GPIO-held keys select BLE vs USB OTA; `OTA_Process` loop; **`GoToApp()`** — jump to the app |
| `updata_bt/ota_ble.c` | **BLE OTA**: `Ble_Cmd_Check` with head byte + cmd byte, commands PORROOL_VERSION_REQUEST, BUCK_SIZE_REQUEST, START_REQUEST, DATA_WRITE_CMD, DATA_WRITE_REQUEST, END_REQUEST; `EVTRESPOND` + `ResultCode` + payload |
| `updata_usb/usb_ota.c` | **USB OTA over HID**: HID OUT/IN endpoints; 64-byte reports; commands `0xC0BA` START (reply `ABC0 3A 00`), `0xC1BA` DATA (reply `ABC1` + → running checksum), `0xC2BA` END (reply `ABC2` + `0x55` on checksum match else `0xAA` + soft reset) |
| `updata_usb/hid/*` | HID descriptor (`usbd_desc.c` / `usbd_hid_core.c`) — this is the USB device identity in USB-OTA mode |
| `flash.c` / `flash.h` | OTA layout: `OTA_APP_ADDR 0x23000`, `OTA_FIRMWARE_LEN 100K`, `FLASH_OTA_FLAG_ADDR 0x3a000`, page 256 B, **BLOCK_A/BLOCK_B double-bank** (`UpdateFirmwareAddr`), CRC32 verify, `SectorErase` + `FLASH_Write` |

Key behaviors in the vendor USB-OTA:
- DATA writes a rolling 4 KB buffer to flash (`SectorErase`→`FLASH_Write`→read-back CRC32);
- END compares the PC checksum against a running sum of all data bytes; mismatch → soft
  reset; success → `SetAppFlag`, exit loop, `GoToApp`.
- Mode selection is sticky: a flash flag byte `0xAA` = USB, `0x55` = BLE, or a GPIO held low.

## How this relates to OUR bootloader (FICHERO_6181)

**Different protocol, same vendor architecture.** Our 6181's bootloader (external-verified
earlier this session: `10 FF FF <rand>` + `1B 10 …` framed type 2/3/4/6/7) is **NOT** this
16xx HID `ABxCx` OTA. It is a different Yichip-line BLE-OTA (the LuckJingle SDK's
`UpdatePrinterESC` `1B 10` framing). So this source is not our bootloader's code — but it
is very useful:

1. **Confirms the vendor's OTA design pattern**: mask-ROM/external bootloader + app, jump
   to app via a boot flag, double-bank flash, verify-by-checksum, **no flash-read command
   anywhere** (consistent with our "no read path" finding — the vendor OTA writes only).
2. **Proves the chip vendor ships the bootloader source and tools in its public SDK** —
   the YC3122's equivalent may exist under another Yichip repo (only the 16xx and YC3121
   stubs are public right now; YC3122 BSP is docs-only).
3. **Template for a USB-OTA tool** if we ever want one for the 6181: the shape is
   "start → stream data packets → checksum end → jump to app", which matches our
   `PROTOCOL-BOOTLOADER.md` type 3/4/6/7 exactly in spirit.

## Other Yichip accounts checked

- GitHub `Yichip-Microelectronics`: 16xx (full SDK), YC3121 (stub).
- GitHub `yichip`: `yc1021-bt-sdk` (other chip line).
- GitHub `Yichipppa`, `YichipPAN`, `yichipurus`: not Yichip the chip vendor.
- Gitee `dengzhiqian`: YC3122 docs, yc3121 stub.
- No YC3122 (ARM+M0/RISC-V) full SDK with a flash utility surfaced publicly.

## Tools — the Yichip `e` flash programmer + Windows HID OTA tool

`firmware-corpus/yichip16xx/SDK/util/tool/` (was `/tmp/yichip16xx`, gone) ships the vendor's own programming tools:

| file | what |
|---|---|
| **`e`** | **Linux x86-64 ELF, not stripped** — the Yichip ICE/flash programmer. Full command list from `e.exe` strings: `e <addr>` read, `e <addr> <data>` write, `e fr/fw/fe/fc/fi/fa` spi-flash read/write/erase/id, `e er/ew` eeprom, `e or/op/o/oc/os/od` **OTA read/upload/connect/device-list**, `e otr/otw/otp` OTP, `e efr/efw/efp` EFUSE, plus CPUA/CPUB debug (single-step, breakpoints, reset, PC read). `e_i`/`eeprom_e.dat` = an eeprom image. |
| `e.exe` | Windows build of the same tool (with the full usage banner). |
| **`hid_ota_tool.exe`** | 33 MB PyInstaller/Tcl GUI — the PC-side USB **HID OTA** flasher for the `AB C0/C1/C2 BA` protocol in `usb_ota.c`. |
| `dat2bin.exe/.py`, `gendat.exe` | image conversion helpers. |

### The `e` tool speaks a *different* USB/HDME protocol — and it has OTA read!

`e` is an x86-64 **Linux** binary (macOS can't exec it natively; no qemu/docker here). It
is **not stripped** → disassembled the OTA functions:

- `readota(addr, buf, len)` — chunked read, max **0x13 (19) bytes** per packet, cmd byte
  **0x04**, then `[len, addr16LE]`, over the USB device path `0x80` (`usbread(0x80, ...)`).
- `writeota(addr, buf, len)` — same chunking; packet = `[len+5, len, addr16LE, data…]`
  written to endpoint **0x81** via `usbread(0x81, …)` (note: same usbread helper).
- `infoota` / `crcota` — read 2 bytes at 0 (version?) and CRC of the OTA image;
  `ota()` = the session flow (read → crc → write → crc → verify).
- `OpenUsb` opens `/dev/hidraw%d` and uses HID-style reports; the USB IDs are not in
  strings (likely from the device) — so it is a **general Yichip ICE/hidraw tool**, not
  our printer's `1B 10` bootloader.

**Takeaway:** the chip vendor **does** have an OTA read path in its own `e` tool
(`readota`/`crcota`) — but on a **different bootloader protocol** (HID/hidraw, cmd 0x04),
not the `1B 10` framing our 6181's LuckJingle bootloader speaks. It confirms the vendor
design supports a read-ish path (crc) and gives the pattern for one, but it is not
directly usable against our device.

## Deeper dig — the vendor's "2nd-gen OTA" protocol spec (DOC/OTA BLE通讯协议说明.pdf)

Extracted the vendor PDF (`16xx/DOC/OTA BLE通讯协议说明.pdf`, 15 pages, © 2020, "YC1121 OTA
协议说明 / 二代 OTA 协议说明"). This is the **Yichip 2nd-gen OTA protocol** — the same
`0xBA`/`0xAB` family as `usb_ota.c`. It is **not** our 6181's `1B 10` framing, but it is the
vendor's own spec and is worth knowing:

**Framing** (LSB/MSB as noted):
- App → device: `0xBA` + `OTA_Flag` (1 B) + Payload.
- Device → app: `0xAB` + `ResultCode` (1 B) + `Rcv OTA_Flag` (1 B) + Payload.
- `ResultCode` 0x00 = success; others (0x01..0x07, 0xff) = failure kinds.

**Commands** (OTA_Flag values):

| flag | name | payload → reply |
|---|---|---|
| `0x10` | PORTOCOL_VERSION_REQUEST | — → 2 B protocol version |
| `0x11` | BUCK_SIZE_REQUEST | — → 2 B BUCK_SIZE + 2 B PACKET_MAX_LEN |
| `0x12` | WORK_MODE_REQUEST (unused) | — → 1 B mode (0x00 Normal, 0x01 OTA) |
| `0x13` | SWITCH_WORK_MODE_REQUEST (unused) | 1 B mode → reply flag; device reboots |
| **`0x14`** | **FLASH_CHECKSUM_REQUEST (unused)** | 4 B startAddr + 4 B length + 4 B CheckSum → 4 B device CheckSum (sum) |
| `0x15` | START_REQUEST | 1 B UpdateFlashMode → same |
| `0x16` | DATA_WRITE_CMD | PacketIndex 2 B + Length 1 B + payload (no reply) |
| `0x17` | DATA_WRITE_REQUEST | same, flush a BUCK (reply flag) |
| `0x18` | END_REQUEST | mode 1 B + length 4 B + CheckSum 4 B → reply; device reboots |

**Flash structure**: single-firmware scheme (Normal at 0x000000), code+const with a Zcode
region. Upgrade flow: connect → version → buck size → start → data (buck-sized) → end
(checksum) → verify+reboot.

**Relevance to us**:
- Same architecture family as the USB-OTA bootloader in the SDK; both are vendor-line
  OTA designs with a **checksum/verify range read** (`0x14` here; type 6 in ours) and
  **no bulk flash-read** command.
- Confirms: the vendor's OTA design has no "download firmware back" command — checksum
  only. So our "no flash-read path" conclusion is consistent with the vendor's own
  specs, not an artefact of the LuckJingle SDK.
- Our 6181's bootloader speaks the **LuckJingle `1B 10` type 2/3/4/6/7** protocol (live
  verified), which is a *different* Yichip-line design — the vendor 2nd-gen OTA above is
  for the 112D/跳绳/YC3020 line per the flow diagram, not our printer.

### `download.py` / `download.bat` / `fast_download.rom` — the vendor flash flow

The vendor's production programming recipe (util/): `e z` sync → `e p` stop CPU → IO
config → `e fa` flash power-up → `e fs 0` → `e fe 0 2000` erase → `e h fast_download.rom
c000` uploads a tiny **fast-download ROM** to RAM → `e r dpc 1000080` / `e r mstatus 00`
→ `e c` run → `e fp <file> 1000 f` program flash at fast baud → `e fw 0 001003` write
header → `e fr 1000 10` read-back verify → `e k` reset. (Windows `download.bat` same
flow.) `fast_download.rom` is a small (2.9 KB) ROM blob = the RAM-resident fast programmer.
This is the *ICE-programmer* path (needs the `e` tool over hidraw + the IDE debug
connector), not the OTA path.

## Authenticated GitHub search (gh as gueritta) — sibling printer repos found

`gh search repos` with the user's credentials surfaced the Yichip ecosystem:

| repo | what |
|---|---|
| **`InverseCubeSquared/yc3121-e210-label-printer-reversing`** | **fully reverse-engineered YC3121 label printer!** (E210, QLabel app) — protocol.md, usb.md, bluetooth.md, uart.md, REVERSE-LOG.md, C/Python drivers, CUPS filter. Same `Printer class 7/1/2` USB shape: VID:PID `08c5:4001`, strings **manufacturer `YICHIP`, product `YC3121 Printer demo`, serial `000000000004`** — the exact same product string + serial as our 6181's bootloader! |
| **`HorrorTroll/Yichip_YC3121`** | backup repo with **3 real YC3121 datasheets** (`Datasheet/*.pdf`, 82–98 pages, V1.0/V1.1/V1.7) — pulled; no OTA/boot chapter (datasheets are peripheral-level; USB chapter has full register spec). |
| `turmadorock/kapbom-ka1445-linux` | CUPS driver for a Kapbom KA-1445 58 mm YICHIP thermal printer (USB+BT) — another Yichip printer sibling, not pulled. |
| `Juan23456788977/yichip-rf-reaper` | HID/USB traffic analysis tool for YiChip RF devices (mouse dongles) — not pulled. |
| `yichip/yc1021-bt-sdk` | other chip line (YC1021), not pulled. |

### What the E210 reverse-engineering tells us (same YC3121 chip family)

- Its firmware speaks a **different command set** (own binary: `1C 21` density, `1B 19` raster
  row, `1B 69` print+advance, `1C 25` media type…) — not ESC/POS/TSPL/ZPL, and **not** our
  6181 `10 FF`/`1B 10` set. Interfaces: USB printer class + Bluetooth SPP + BLE + debug UART.
- Same USB descriptors + `YC3121 Printer demo` product string + `000000000004` serial — i.e.
  the product string is the **Yichip SDK default**, shared by any firmware built on the SDK.
- Their REVERSE-LOG mentions an `XWXL`/`com.print` SDK ("YXWL") that carries **YC3121 OTA
  firmware update commands with encrypted payloads** (`libPrinterNative.so`, `10 FF xx` family)
  — but the E210 doesn't use it (dead end for them). That's consistent with the idea that
  Yichip-line printers have vendor-specific OTA layers on top of the chip SDK — ours is the
  LuckJingle `1B 10` one.
- Debug UART on the board (~266667 baud, 3.3 V TTL) is **log output only** — no command
  interface (same conclusion as our earlier note about the BSP's `e` command needing the
  debug port; on these printer boards the UART is one-way).
- Their APK contains no firmware images; ours neither.

### Still not found

- No YC3122 (ARM+M0/RISC-V) full SDK with a flash utility — public Yichip repos are only
  `16xx`, `YC3121` (stub), `yichip/yc1021-bt-sdk`.
- No Yichip tool that speaks our `1B 10` type-3/4/6/7 protocol. That bootloader is the
  LuckJingle/OEM one (SDK smali `PROTOCOL-BOOTLOADER.md`), not a Yichip public tool.

---

## Full detail index (added post-handshake — `FIRMWARE-RESEARCH.md` §5/§6)

Everything below was extracted across the deep-dive rounds; the narrative sections above are
the chronological log. This index is the compact reference.

### `Yichip-Microelectronics/16xx` tree (`firmware-corpus/yichip16xx`, was `/tmp/yichip16xx`)

- `SDK/ModuleDemo/OTA/ota_boot/user/main.c` — boot main: reads `flash_ota_flag` from the flag
  address; GPIO-held keys select BLE vs USB OTA; `OTA_Process` loop; `GoToApp()` jumps to app.
- `updata_usb/usb_ota.c` — HID OTA: 64-B reports; `0xC0BA` START → `ABC0 3A 00`;
  `0xC1BA` DATA → `ABC1` + rolling checksum; `0xC2BA` END → `ABC2` + `0x55` on checksum match
  else `0xAA` + soft reset. DATA writes a rolling 4 KB buffer (`SectorErase` → `FLASH_Write` →
  read-back CRC32); END compares PC checksum against running sum.
- `updata_bt/ota_ble.c` — BLE OTA: `Ble_Cmd_Check` head+cmd bytes; commands VERSION, BUCK_SIZE,
  START, DATA_WRITE, DATA_WRITE_REQUEST, END; `EVTRESPOND` + `ResultCode` + payload.
- `updata_usb/hid/*` (`usbd_desc.c`, `usbd_hid_core.c`) — the HID-descriptor identity of
  USB-OTA mode.
- `flash.c` / `flash.h` — `OTA_APP_ADDR 0x23000`, `OTA_FIRMWARE_LEN 100K`,
  `FLASH_OTA_FLAG_ADDR 0x3a000`, page 256 B, `BLOCK_A/BLOCK_B` double bank
  (`UpdateFirmwareAddr`), CRC32, `SectorErase` + `FLASH_Write`. Flag byte `0xAA` = USB,
  `0x55` = BLE (sticky mode selection).
- `DOC/OTA BLE通讯协议说明.pdf` — 15 pages, © 2020, "YC1121 OTA 协议说明 / 二代 OTA 协议说明":
  app→device `0xBA` + OTA_Flag + payload; device→app `0xAB` + ResultCode + Rcv OTA_Flag +
  payload. ResultCode `0x00` success, `0x01..0x07`/`0xff` failure kinds. OTA_Flag commands:
  `0x10` PORTOCOL_VERSION, `0x11` BUCK_SIZE (+ PACKET_MAX_LEN), `0x12` WORK_MODE,
  `0x13` SWITCH_WORK_MODE (device reboots), **`0x14` FLASH_CHECKSUM (startAddr u32, length u32,
  CheckSum u32 → device CheckSum)**, `0x15` START (UpdateFlashMode 1 B), `0x16` DATA_WRITE_CMD
  (PacketIndex 2 B + Length 1 B + payload, no reply), `0x17` DATA_WRITE_REQUEST (reply flag),
  `0x18` END (mode 1 B + length 4 B + CheckSum 4 B → reply, device reboots). Flash: single
  firmware at 0x000000, code+const with a Zcode region. Upgrade flow: connect → version →
  buck size → start → data (buck-sized) → end (checksum) → verify+reboot.
- `SDK/util/tool/e` — Linux x86-64 ELF, **not stripped**: Yichip ICE/flash programmer.
  Command surface (from `e.exe` usage): `e <addr>` read, `e <addr> <data>` write,
  `e fr/fw/fe/fc/fi/fa` spi-flash read/write/erase/id, `e er/ew` eeprom,
  `e or/op/o/oc/os/od` OTA read/upload/connect/device-list, `e otr/otw/otp` OTP,
  `e efr/efw/efp` EFUSE, CPUA/CPUB debug (single-step, breakpoints, reset, PC read).
  Disassembled OTA funcs: `readota(addr, buf, len)` chunks max **0x13 (19) B**, cmd byte
  **0x04**, `[len, addr16LE]` via `usbread(0x80, …)`; `writeota` = `[len+5, len, addr16LE,
  data]` via `usbread(0x81, …)`; `infoota`/`crcota` read 2 B at 0 and the OTA image CRC;
  `ota()` = read → crc → write → crc → verify. `OpenUsb` opens `/dev/hidraw%d`, HID reports;
  USB IDs not in strings (from the device) ⇒ general Yichip ICE tool, not our printer.
- `SDK/util/tool/e.exe` — Windows build of the same tool (full usage banner).
- `SDK/util/tool/hid_ota_tool.exe` — 33 MB PyInstaller/Tcl GUI, PC-side HID OTA flasher.
- `SDK/util/tool/dat2bin.exe/.py`, `gendat.exe` — image conversion helpers.
- `SDK/util/download.py` / `download.bat` / `fast_download.rom` — the ICE-programming recipe:
  `e z` sync → `e p` stop CPU → IO config → `e fa` flash power-up → `e fs 0` →
  `e fe 0 2000` erase → `e h fast_download.rom c000` (2.9 KB RAM fast programmer) →
  `e r dpc 1000080` / `e r mstatus 00` → `e c` run → `e fp <file> 1000 f` program →
  `e fw 0 001003` write header → `e fr 1000 10` read-back verify → `e k` reset.
- `e_i` / `eeprom_e.dat` — an eeprom image.

### Accounts checked (negative results)

`Yichip-Microelectronics/YC3121` (README stub), `yichip/yc1021-bt-sdk` (other chip line),
`Yichipppa` / `YichipPAN` / `yichipurus` (not the chip vendor), Gitee `dengzhiqian`
(`Yc3122` docs + `yc3121` stub). No YC3122 full SDK with a flash utility is public.

### Comparator table — vendor OTA designs vs ours

| | ours (6181) | 16xx USB OTA | 16xx 2nd-gen BLE | `e` tool OTA |
|---|---|---|---|---|
| framing | `1B 10 …` | HID 64-B reports | `0xBA`/`0xAB` + flag | HID cmd 0x04, 19-B chunks |
| start | type 3 (range) | `0xC0BA` | `0x15` | `writeota` |
| data | type 4, 256 B | `0xC1BA` | `0x16`/`0x17` | `[len+5, len, addr16LE, data]` |
| checksum | type 6, u32 sum | `0xC2BA` → `0x55` ok | `0x14` checksum, `0x18` end | `crcota` |
| finish | type 7 | END → soft reset | `0x18` → reboot | `ota()` verify |
| flash read | none | none | checksum only (`0x14`) | `readota` (19-B, cmd 0x04) |
