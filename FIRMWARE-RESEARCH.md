# FIRMWARE-RESEARCH — what we know about the 6181's firmware / bootloader / chip

> Living research doc, started 2026-12-29 right after the bootloader handshake went live.
> Scope: everything the reverse-engineering has learned about **firmware, bootloader,
> chip-level flash and the vendor SDKs** — i.e. the material behind `PROTOCOL-BOOTLOADER.md`
> (which stays the *protocol spec* of the update wire). Dated evidence lives in `sessions/`.
> Companion docs: `PROTOCOL-BOOTLOADER.md` (spec), `sessions/USB-2026-12-29.md` (live USB log),
> `sessions/YC3122-BSP-2026-12-29.md` (chip BSP), `sessions/YICHIP-SDK-2026-12-29.md` (vendor SDK).

## 1. What the device is (settled)

| | |
|---|---|
| Product | FICHERO_6181 (AiYin family), app firmware `V3.0.0_YC`, boot version `V1.00` |
| SoC | **YICHIP (易兆微 / SynapseChip) YC3122** — ARM Cortex-M0 + RISC-V dual core, 192 MHz, 512KB/1MB/4MB flash, 320KB SRAM, SWD/ICE |
| OEM chain | YICHIP (silicon) → Aiyin (printer board/firmware) → LuckJingle/LuckPrinter SDK (apps) |
| Flash | QSPI, CPU base `0x1000000`, page 256 B, 2 banks, erase 512 B / 4 K / 32 K / 64 K blocks |

## 2. USB identities (live, 2026-12-29)

| Mode | VID:PID | Strings |
|---|---|---|
| Normal (app) | `353d:1251` | `W352613109` / `Printer` / `D4132W352613109` |
| **Update (bootloader)** | **`09e2:106d`** | **`Aiyin` / `YC3122 Printer demo` / `000000000004`** |

Both are Printer class 7 / subclass 1 / **protocol 2 (bidirectional)** with EP `0x01` bulk-OUT and
`0x81` bulk-IN, 64 B. The bootloader re-enumerates with its own identity after
`10 FF E0 AA AA`; the LED alternates red/green while it waits. BLE keeps advertising
`FICHERO_6181_BLE` in update mode.

The `YC3122 Printer demo` product string + `000000000004` serial are the **chip vendor's
YC3122-pos demo-BSP defaults** — a sibling YC3121 printer repo reports the same pair
(`InverseCubeSquared/yc3121-e210-label-printer-reversing`), so it is an SDK default, not a
printer-vendor name.

## 3. The update wire (spec → `PROTOCOL-BOOTLOADER.md`)

```
10 FF E0 AA AA                    enter update mode (device re-enumerates 09e2:106d)
10 FF FF <rand>                   handshake (4 B, accepted; no reply bytes)
1B 10 | lenHi lenLo | 00 00 | type | 00 00 00 | dlenHi dlenLo | payload | sum
```

| type | meaning |
|---|---|
| 2 | hello / query — **live reply `PR:BOOT_MODE`** (13 B payload) |
| 3 | flash range (flashSel, start, end) |
| 4 | 256-B data packet (flashSel, pktIdx, len, data) |
| 6 | checksum over [start,end) → u32 BE |
| 7 | finish / reset |

Live exchange (2026-12-29, `probes/probe_bootloader_usb.py`, handshake + type-2 only, **no
flash frames ever sent**):

```
1b 10 | 00 13 | 00 00 | 02 | 01 00 00 00 | 0d 00 | 50 52 3a 42 4f 4f 54 5f 4d 4f 44 45 | e2
   len 19   type 2  pktIdx 1   dlen 13        "PR:BOOT_MODE"                     sum ✓
```

- The reply comes after the **hello frame**, not after the handshake: handshake opens the
  session, the type-2 query draws the answer.
- A long-press power cycle is a verified instant exit back to normal mode (`353d:1251`,
  `FICHERO_6181` / `V3.0.0_YC` re-confirmed). The vendor type-7 finish frame is the other
  (untried) exit.
- Write path (types 3/4/6/7) is **never exercised** — see §8 safety.

## 4. The chip's own flash / boot mechanisms (vendor BSP)

From the RT-Thread mainline BSP `bsp/yichip/yc3122-pos` (`/tmp/rt-bsp`, sparse clone).

### ROM API (`libraries/core/rom_api.h`, YC3122_AB)

Thumb entry address + 1 for each ROM routine: QSPI read `0x59da+1`, write `0x58d8+1`,
sector-erase `0x5998+1`, block-erase `0x59a4+1`, block64 `0x59b0+1`, blank-check `0x66e4+1`,
prefetch `0x5388+1`, read-flash-id `0x5a44+1`, qspi-cmd `0x57ec+1`, enc-write-flash `0x6798+1`,
OTP read `0x5500+1` / write `0x5638+1`.

### Download flags (`libraries/sdk/yc_qspi.h`)

```c
#define BOOT_UART_DOWNLOAD_FLAG  0x5a5aa5a5
#define BOOT_USB_DOWNLOAD_FLAG   0xaa5555aa
#define BOOT_AUTO_SELECT_FLAG    0xffffffff
uint8_t enc_write_download_flag(uint32_t flag);
```

Reverse-engineered from the prebuilt `libyc_qspi.a` (raw ELF carved at offset 554, ARMv6-M,
not stripped): `enc_write_download_flag(flag)` zeroes a 32-byte buffer, then calls ROM
`enc_read_flash`/`enc_write_flash` at the fixed literal **`0x1000120`**, storing `flag` as
the first LE word, and returns the success boolean.

⇒ The vendor's "force download mode on next boot" flag is a **32-byte block at flash
`0x1000120`**; `BOOT_USB_DOWNLOAD_FLAG` = next boot comes up in USB download,
`BOOT_AUTO_SELECT_FLAG` (blank `0xffffffff`) = auto-select download instead of jumping to app.
This is the chip-side *mechanism*, distinct from the OEM's live `10 FF E0 AA AA` entry.

### FAL partition table (the POS reference design, *not* our printer's)

app `0x0` +128K | param `0x20000` +64K | download `0x30000` +128K | font `0x50000` +64K |
filesystem `0x60000` +128K. Flash read/write/erase in the BSP is plain SPI, no encryption;
`enc_*` is a separate SDK API wrapping the same ROM calls (32-byte alignment required).

## 5. The vendor SDK family — and why none of it is our bootloader

### `Yichip-Microelectronics/16xx` (YC16xx SDK, `/tmp/yichip16xx`)

- **`SDK/ModuleDemo/OTA/ota_boot/user/main.c`** — vendor OTA bootloader source: reads a flash
  OTA flag, GPIO-held keys select BLE vs USB OTA, `OTA_Process` loop, `GoToApp()`.
- **`updata_usb/usb_ota.c`** — USB OTA over **HID**: 64-B reports, commands `0xC0BA` START
  (reply `ABC0 3A 00`), `0xC1BA` DATA (reply `ABC1` + rolling sum), `0xC2BA` END (reply
  `ABC2`, `0x55` = checksum ok else `0xAA` + soft reset).
- **`updata_bt/ota_ble.c`** — BLE OTA variant.
- **`flash.c` / `flash.h`** — layout: `OTA_APP_ADDR 0x23000`, `FLASH_OTA_FLAG_ADDR 0x3a000`,
  page 256 B, **BLOCK_A/B double-bank**, CRC32 verify, `SectorErase` + `FLASH_Write`.
- **`DOC/OTA BLE通讯协议说明.pdf`** — vendor "2nd-gen OTA" spec: `0xBA` + OTA_Flag →
  `0xAB` + ResultCode + OTA_Flag; flags `0x10` portocol version, `0x11` buck size,
  `0x12` work mode, `0x13` switch work mode, **`0x14` flash checksum (start, len, checksum)**,
  `0x15` start, `0x16` data write cmd, `0x17` data write request, `0x18` end (reboot).
- **`SDK/util/tool/e`** — Linux x86-64 ELF (not stripped): the Yichip ICE/flash programmer.
  `e fr/fw/fe/fc/fi/fa` spi-flash read/write/erase/id, `e or/op/o/oc/os/od` OTA
  read/upload/connect/device-list, OTP/EFUSE, CPUA/CPUB debug. `readota` = chunks max 0x13
  (19) bytes, cmd `0x04`, `[len, addr16LE]` over `/dev/hidraw`; `writeota` = `[len+5, len,
  addr16LE, data]`. **Different protocol** (HID/hidraw, cmd 0x04), not our `1B 10`.
- **`SDK/util/download.py` / `download.bat` / `fast_download.rom`** — ICE-programmer recipe:
  `e z` sync → `e p` stop CPU → IO config → `e fa` flash power-up → `e fs 0` → `e fe 0 2000`
  erase → `e h fast_download.rom c000` (2.9 KB RAM-resident fast programmer) → `e r dpc
  1000080` / `e r mstatus 00` → `e c` run → `e fp <file> 1000 f` program → `e fw 0 001003`
  → `e fr 1000 10` verify → `e k` reset.
- **`hid_ota_tool.exe`** — 33 MB PyInstaller/Tcl GUI, PC-side USB-HID OTA flasher for the
  `AB C0/C1/C2 BA` protocol.

### `Yichip-Microelectronics/YC3121` — README stub.
### `yichip/yc1021-bt-sdk` — other chip line, not pulled.
### `zhiqiandeng/yc3122` (+ Gitee mirror `gitee.com/dengzhiqian/Yc3122`, `downloads/yc3122-bsp`)

Documentation-only (docsify): `md/PWR.md` (power domains, LPM, "did the code get out of ROM
boot?" FAQ, `e` command at the debug port), `Charge.md`, `GPIO.md` (SWD/JTAG on GPIO 57–61),
`I2c.md`, `Crypt.md` (hardware crypto API). **No bootloader chapter, no flash tool.**

### Sibling printer repo — `InverseCubeSquared/yc3121-e210-label-printer-reversing`

YC3121 E210 label printer, USB `Printer class 7/1/2`, strings `YICHIP` / `YC3121 Printer
demo` / `000000000004` — the same SDK-default product string + serial as our bootloader.
Own command set; REVERSE-LOG notes a YXWL/`com.print` SDK with encrypted YC3121 OTA
commands (`10 FF xx` family), debug UART is log-only (~266667 baud, 3.3 V TTL).
`HorrorTroll/Yichip_YC3121` holds 3 YC3121 datasheets (no OTA chapter).

## 6. What the vendor material settles (negative results included)

- **No flash READ command anywhere in the vendor OTA designs.** The only range read is a
  checksum (our type 6; vendor 2nd-gen `0x14`). Consistent across YC16xx, the 2nd-gen spec
  and our OEM bootloader ⇒ "no firmware dump path" is the vendors' design, not an artefact
  of the LuckJingle SDK.
- **The `1B 10` type 2/3/4/6/7 bootloader is the LuckJingle/OEM one**, not a Yichip public
  tool/protocol. No public source for the `PR:BOOT_MODE` bootloader; no public tool that
  speaks it; no published firmware image.
- **No firmware image ships in any vendor package.** Mac pkg / Windows installer / Android
  APK: no `.bin`. Desktop binaries (Windows DLLs, installer, Mac `rastertolabel`) carry no
  OTA bytes (`10 FF E0` / `10 FF FF` / `1B 10` / `1B 69` byte-scan → all false positives).
  The updater is Android-SDK-only (BLE + the USB bootloader path).
- **Distribution chain** (`PROTOCOL-BOOTLOADER.md`): LuckJingle endpoints
  (`api.fichero.luckjingle.com` firmware row, `api.gj.luckjingle.com/api/sdk/check2`).
  Observed 2026-12-22: V3.0.0_YC is current, no firmware row published.
- Flash access at the chip level is **unauthenticated** in the SDK; whatever protection
  exists is in the OEM bootloader's own command handler, not in the flash.
- The `10 FF FF nn` diagnostic challenge (normal mode) and the `10 FF FF <rand>` handshake
  (update mode) are **context-dependent** — do not conflate (see `PROTOCOL-BOOTLOADER.md`).

## 7. Open leads (static, unverified)

| Lead | Status |
|---|---|
| Flash-read command type in the OEM bootloader | Not in the SDK; would need type fuzzing — **forbidden** (type 3/4/6/7 payloads can erase flash) |
| `enc_write_download_flag` equivalent reachable over USB/BLE | No such command found in the OEM stack |
| Type-2 reply payload beyond `PR:BOOT_MODE` (bootloader version?) | Unknown |
| `10 FF E0 AA AA` idle timeout / auto-exit | Not measured; long-press power cycle is the verified exit |
| `PR:BOOT_MODE` bootloader source | Not public anywhere found |

## 8. Safety rules for anything firmware-related

1. **Never fuzz the bootloader.** Types 3/4/6/7 in update mode can erase flash. Read-only
   probes stop after the type-2 hello.
2. Entering update mode is opt-in and needs eyes on the printer (LED red/green = waiting).
3. Exit: long-press power cycle (verified, instant). No 40-min watchdog wait needed.
4. Never write `0x1000120` (`enc_write_download_flag`) from anything we control — there is
   no verified way back from a botched app jump.
5. Paper/width rules still apply (see `AGENT-PROMPT.md`) — a >1648-dot raster locks the
   printer for ~40 min.

## 9. Sources (primary, in order of evidentiary weight)

| Source | What it gave |
|---|---|
| Live USB probes (`probes/probe_usb.py`, `probe_bootloader.py`, `probe_bootloader_usb.py`) | identities, boot version `V1.00`, `09e2:106d` re-enumeration, `PR:BOOT_MODE`, exit by power cycle |
| `com.lj.fichero` APK smali `com.luckprinter.sdk_new/device/aiyin/firmupdate/` (`AiyinFirmwareUpdater`, `UpdatePrinterESC`, `DataAnalyzeESC`, `DataOperate`) | the `1B 10` frame layout, types 2/3/4/6/7, update flow, `LJOtaErrorCode`, download endpoints |
| RT-Thread `bsp/yichip/yc3122-pos` (`/tmp/rt-bsp`): `rom_api.h`, `yc_qspi.h`, `libyc_qspi.a` (carved ELF), `fal_cfg.h`, `fal_flash_yc3122_port.c`, README | chip/flash model, ROM API addresses, download-flag block at `0x1000120`, FAL partitions |
| `Yichip-Microelectronics/16xx` (`/tmp/yichip16xx`): `ota_boot/user/*`, `usb_ota.c`, `ota_ble.c`, `flash.h`, `DOC/OTA BLE通讯协议说明.pdf`, `SDK/util/tool/e`, `download.py`, `fast_download.rom`, `hid_ota_tool.exe` | vendor OTA architecture (HID `ABxCx`, 2nd-gen `0xBA`/`0xAB`), `e` ICE programmer, ICE download recipe, checksum-only design |
| `zhiqiandeng/yc3122` (`downloads/yc3122-bsp`) | chip docs: PWR/LPM/GPIO-SWD/I2C/Crypt, ROM-boot FAQ, SWD pins 57–61 |
| `InverseCubeSquared/yc3121-e210-label-printer-reversing`, `HorrorTroll/Yichip_YC3121` | sibling YC3121 printer: same SDK-default USB strings/serial, own command set, YXWL encrypted OTA note, datasheets (no OTA chapter) |
| Dated logs | `sessions/USB-2026-12-29.md`, `sessions/YC3122-BSP-2026-12-29.md`, `sessions/YICHIP-SDK-2026-12-29.md`, `sessions/FINDINGS-2026-12-29.md` |
