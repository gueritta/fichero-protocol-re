# FIRMWARE-RESEARCH — what we know about the 6181's firmware / bootloader / chip

> Living research doc, started 2026-12-29 right after the bootloader handshake went live.
> Scope: everything the reverse-engineering has learned about **firmware, bootloader,
> chip-level flash and the vendor SDKs** — i.e. the material behind `PROTOCOL-BOOTLOADER.md`
> (which stays the *protocol spec* of the update wire). Dated evidence lives in `sessions/`.
> Companion docs: `PROTOCOL-BOOTLOADER.md` (spec), `sessions/USB-2026-12-29.md` (live USB log),
> `sessions/YC3122-BSP-2026-12-29.md` (chip BSP), `sessions/YICHIP-SDK-2026-12-29.md` (vendor SDK),
> `sessions/USEDL-2026-12-29.md` (USB-download "usedl" static evidence).

## 1. What the device is (settled)

| | |
|---|---|
| Product | FICHERO_6181 (AiYin family), app firmware `V3.0.0_YC`, boot version `V1.00` |
| SoC | **YICHIP (易兆微 / SynapseChip) YC3122-P** — ARM Cortex-M0 + RISC-V dual core (per vendor docs; the split is not publicly confirmed — see §6), 192 MHz, 512KB/1MB/4MB flash, 320KB SRAM, SWD/ICE |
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

## Artifact locations

Node-local firmware corpus root (Mac):
`$HOME/Library/Application Support/Operit2/runtime/identities/identity-1798182335284-23a21762/data/local_workspaces/thermalprint_REA/firmware-corpus/`
— abbreviated `firmware-corpus/` throughout this doc; indexed by `firmware-corpus/MANIFEST.md`:

| dir | contents |
|---|---|
| `firmware-corpus/niim/` | NIIMBOT `B31_2.26.bin` + `niimbot_fw.hexpat` + `tools_idx.html` |
| `firmware-corpus/d11pro/` | D11 Pro `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` + `d11pro.zip` — `.bin` sha256 `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` (verified against the recorded audit hash) |
| `firmware-corpus/a42/` | A42 driver-compare report (`REPORT-a42-driver-compare.md`) |
| `firmware-corpus/rt-bsp/` | sparse clone of `RT-Thread/rt-thread` (sparse path `bsp/yichip`, `blob:none`, master) at HEAD `a9d6e96c6416ca23053903005d96f7964caa4ee0`: `yc3122-pos`, `yc3121-pos`, `tools` |
| `firmware-corpus/yichip16xx/` | clone of `Yichip-Microelectronics/16xx` at HEAD `68ce48a6171de86ec6b3e4b8f60b35a1f40d6e06` |
| `firmware-corpus/rea-captures/` | raw BLE captures copied from the phone's `/sdcard/rea/`: `app_to_printer.bin`, `printer_to_app.bin`, `bt_transcript.txt` |
| `firmware-corpus/MANIFEST.md` | corpus index |

The vendor clones (`rt-bsp`, `yichip16xx`) are large, so they live only in the node-local
corpus (not synced to other nodes, not committed to git). Small samples are mirrored inside
this repo under `corpus/` (NIIMBOT B31 + D11 Pro `.bin` + hexpat; see `corpus/README.md`).
Git: `768289d` added the repo `corpus/` mirror; `a2d0b56` is the docs baseline before this
update (`main`).

**Also in the workspace (2027-01-01):** `downloads/` holds the synced copies of the firmware
bytes — `downloads/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` (the 61 405 B vendor
attachment, sha256 `2bf15ad0…bde38e5`), `downloads/d11x/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin`
(the extracted 107 032 B image, sha256 `ddbeaec7…9cbb1`) and the PSDK archive
`downloads/beeprt-portal/files/BEEPRT_AIYIN label printer SDK240223.zip` (sha256
`cfaeafe5…4ae42`). `downloads/d11pro.zip.404-HTML-NOT-A-ZIP` is a 404 HTML body, **not** a zip
(renamed so nobody mistakes it for an artifact). These are copies;
the node-local `firmware-corpus/` remains the working tree.

## 4. The chip's own flash / boot mechanisms (vendor BSP)

From the RT-Thread mainline BSP `bsp/yichip/yc3122-pos` (`firmware-corpus/rt-bsp`, sparse clone).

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
`enc_read_flash`/`enc_write_flash` at the fixed literal **`0x01000120`**, storing `flag` as
the first LE word, and returns the success boolean.

⇒ The vendor's "force download mode on next boot" flag is a **32-byte block at flash
`0x01000120`**; `BOOT_USB_DOWNLOAD_FLAG` = next boot comes up in USB download,
`BOOT_AUTO_SELECT_FLAG` (blank `0xffffffff`) = auto-select download instead of jumping to app.
This is the chip-side *mechanism*, distinct from the OEM's live `10 FF E0 AA AA` entry.

### FAL partition table (the POS reference design, *not* our printer's)

app `0x0` +128K | param `0x20000` +64K | download `0x30000` +128K | font `0x50000` +64K |
filesystem `0x60000` +128K. Flash read/write/erase in the BSP is plain SPI, no encryption;
`enc_*` is a separate SDK API wrapping the same ROM calls (32-byte alignment required).

## 4b. USB-download ("usedl") — what public sources say

> **Static evidence only — none of this has been verified on our printer.** Collected
> 2026-12-29 from public GitHub repos that reverse-engineer the *same* YICHIP USB-download
> bootloader family (YC3121 / YC3123 keyboards and pads), not the FICHERO_6181. The 6181's
> live bootloader speaks `1B 10` (OEM); these sources describe the chip vendor's **HID**
> download dialect that the ROM bootloader runs *before* any app/OEM code. Useful as the
> missing "what the ROM actually does at 0x01000120 / on the USB block" picture, not as a
> spec for our device.

### Shared picture (YC3121 — `2kdjunior/Keyboard-firmware-flash`, `source/docs/YICHIP.md`)

Hall-effect keyboard boards (RongYuan, USB `3151:4015` family) that ship the same YICHIP
boot mechanism:

- **Power-on boot reads 4 bytes at flash `0x01000120`.** If blank (`0xFFFFFFFF`) it starts
  the app immediately with no check; otherwise it enters its USB update mode (re-enumerates
  e.g. `3151:4016`). — This is the same `0x01000120` block our BSP §4 pinned as the
  `enc_write_download_flag` target; the blank value is `BOOT_AUTO_SELECT_FLAG`.
- **App-side entry command** `7F 55 AA 55 AA` writes that flag and resets. (Our printer's
  app entry is the OEM `10 FF E0 AA AA`, a different layer.)
- **Update tool skips the first 64 KB** of the file and sends the rest via **HID `BA C0`**
  64-byte chunks, with `BA C2` carrying a plain byte-sum checksum; the boot **writes at
  `0x01010200`** and reads back each piece. **No read command exists.**
- Files are **plain ARM code, not signed**; the chip ROM **scrambles flash on write**
  ("secure flash") — reading flash externally from a matching 8BitDo pad returned only `FF`.

### YC3123 (YC3122 family) diverges — `sherlockholmese/monsgeek-linux`

- `docs/QMK-VIA-RESEARCH.md`: the **app handler 0x7f at `0x010220e0`** writes/verifies a
  boot request at `0x01000120` then resets; bundled bootloader descriptor **VID 0x3151
  PID 0x4016 rev 0x0729**; mapped **write base `0x01010200`**; bootloader transfer
  `0xC0BA`/`0xC2BA`, 64-byte chunks, checksum **low 24 bits**, verify sets **byte4 = 0x55
  (ok) / 0xAA (fail)**; no read.
- `docs/FIRMWARE.md`: **"YC3123 wide boot headers place the 32-bit block count at 8..11.
  Prepare uses B7; finish places the 32-bit sum at 12..15 and does not write the ordinary
  byte-length field. Completion predicate is reply byte2=0x55 rather than byte4"** — i.e.
  the **YC3123 (YC3122 family) boot protocol differs from YC3121's** (block count and
  checksum are 32-bit and differently positioned; the completion byte moves).
- Boot VID/PID candidates listed: `3151:4036`, `3151:502a`, `3151:504d`, `046a:012e`,
  `046a:0130`, `3151:4016`, `3151:5024`.

### Same HID dialect, third source — `dniminenn/sharkfin`, `docs/PROTOCOL.md` (Flashing)

- Boot entry `[0x7F, 0x55, 0xAA, 0x55, 0xAA]`; boot VID/PID table.
- Transfer init `[0xBA,0xC0,cntLo,cntHi,len0,len1,len2]`, data in 64-byte chunks, verify
  `[0xBA,0xC2,cntLo,cntHi,s0..s3,len0..len3]`; replies use opcode `0xAB`.
- **No USB dump** — "dispatcher has no read", matching the YC3121 note.

### Chip USB-block addresses (SVD, static)

| Chip | USB block base |
|---|---|
| YC3122 | `0xFB400` |
| YC3121 | `0xF6000` |

The vendor BSP `yc_qspi.h` (RT-Thread `bsp/yichip/yc3122-pos`, §4) remains the only public
place that names the `BOOT_UART_DOWNLOAD_FLAG` / `BOOT_USB_DOWNLOAD_FLAG` /
`BOOT_AUTO_SELECT_FLAG` constants.

### `enc_write_download_flag` — corrected picture (libyc_qspi.a disassembly)

The prebuilt `libyc_qspi.a` (`yc_qspi.o`, Thumb, LLVM-objdump) refines §4's summary:

- The literal is **`0x01000120`** (an earlier §4 draft had 0x1000120 — a missing zero; see
  the corrected §4 text above). The flag block is a **32-byte block at 0x01000120**
  (flash base + 0x120).
- The function is a full **read-modify-erase-write-verify**: `memset(buf,0,32)` → erase the
  32-byte granule (`enc_erase_flash_32byte`) → `buf[0..3] = flag` (LE) → `enc_write_flash`
  → read back → `memcmp`. Returns 0 on any failure. Bytes 4..31 are written as 0x00.
- The block is only ever touched through the `enc_*` path: `enc_write_flash` /
  `enc_read_flash` bracket the access with `FUNC_INIT_OTP` (0x5458) … `FUNC_DEINIT_OTP`
  (0x54b8) — the OTP key is loaded into the crypto engine. The SVD names that engine
  **QAES** (SM4/AES), and `MSYSCTRL.ROM_SW` locks `QAES regs` + `gpio_ICE`/`gpio_SWDAT`
  in production. So the flag word is stored **encrypted with an OTP key** and **cannot be
  set by a plaintext flash write**; only `enc_write_download_flag` (or the ROM's own
  download path) can.
- `enc_read_flash_fast` is a 0x20-byte trampoline calling **ROM 0x02ec** (undocumented;
  not in `rom_api.h`) — almost certainly the primitive the boot ROM itself uses to read the
  flag block at reset. `enc_read_flash` does the 32-byte-aligned loop with blank-check
  fallback. There is **no `FUNC_ENC_READ_FLASH_ADDR`** in `rom_api.h`; the encrypted-read
  entry is undocumented.
- `qspi_GetVersion()` returns constant `0x00010009`. `read_flash_size()` reads the JEDEC
  ID via `FUNC_READ_FLASH_ID` (0x5a44) and maps `0x13/0x14/0x15` → 512 KB / 1 MB / 4 MB.
- YC3121's BSP has **no `yc_qspi.h`, no `libyc_qspi.a`, no download-flag API at all** —
  the download-flag mechanism (and its 0x01000120 block) is a **YC3122-family addition**.
  (YC3121's `rom_api.h` does have `FUNC_ENC_WRITE_FLASH_ADDR` etc., so the encrypted-flash
  substrate existed earlier.)

### YC3122 SVD — what the ROM has to work with (static)

- USB peripheral at **0xFB400** (device-only register file: `USB_CONFIG`, `USB_INT_MASK`,
  `USB_ADDR`, RX/TX buffer regs; interrupt 0). No host mode, no DMA descriptors → the ROM
  bit-bangs a device controller for the bootloader identity.
- The SVD has **no BOOT/ROM/ENCRYPT peripheral block**; the boot ROM and QAES/OTP are
  reached only through the `FUNC_*` ROM entry points.
- `MSYSCTRL`: `DEBUG_EN` fixed to 0 in production ("debug port fused off") and `ROM_SW`
  locks QAES/gpio_ICE/gpio_SWDAT → the **only recovery path is the ROM bootloader**
  (consistent with §8 rule 4).

### ROM-download vs vendor second-stage — the two layers

- The chip-vendor ROM/policy layer is the `0x01000120` flag + QAES/OTP flash path. Public
  datasheets (YC3121, `HorrorTroll/Yichip_YC3121`) state the chip has an internal **secure
  BOOT program** that supports **RSA signature verification of firmware during download and
  at startup**, and expose a **ROM BOOT UART on GPIO0/GPIO1**; no ROM-USB protocol, VID/PID
  or host tool is published anywhere. The `BOOT_USB_DOWNLOAD_FLAG` constant proves a ROM
  USB path exists; its wire is unknown.
- The vendor second-stage bootloader (AiYin/LuckPrinter for our 6181, RongYuan for keyboards)
  is what we actually talk to: `1B 10` frames for the 6181; HID `BA C0/C2` for the keyboard
  families. Different code, different wire.

### YC16xx SDK — the other USB-download dialect (not ours)

From `Yichip-Microelectronics/16xx` (`firmware-corpus/yichip16xx`), for reference only:

- `ota_boot/user/main.c`: at power-on reads a **flash flag byte** at `FLASH_OTA_FLAG_ADDR
  0x3a000` (`0xaa` → USB OTA, `0x55` → BLE OTA) or a **GPIO key held low 50 ms**
  (`USB_OTA_PIN`/`BLE_OTA_PIN`). `ota_app` writes the flag then `SYSCTRL_SoftReset()`.
  `GoToApp()` clears the flag then jumps via `flash[OTA_APP_ADDR+24] + 0x80 | 0x01000000`.
- USB OTA device: HID `0x3151:0x6012`, EP `0x05`/`0x85`, 64-byte reports; `0xC0BA` start
  (reply `AB C0 3A 00`), `0xC1BA` data (58-B payload, `AB C1 <idx>`), `0xC2BA` end with
  `AB C2 <idx> <0x55|0xAA>`; 4 KB page buffer, sector erase + CRC32 readback; plain byte-sum.
- `e` ICE tool: hidraw device **`0x1937:0x1231`** (the adapter dongle, not the printer),
  commands `e z` sync, `e fp <file> <addr>` flash program, `e fr` read, `e fe` erase, etc.;
  chip-ID register `0x8000`. It programs through the ICE, **not** via any download flag.
  `download.py` loads `fast_download.rom` to `0xc000`, programs at `0x1000`, writes offset
  header `0x001003` at flash 0.
- Second-gen BLE OTA: `0xBA`/`0xAB` + flags `0x10..0x18` (0x14 = flash checksum), per the
  vendor PDF. None of this speaks `1B 10`; the 6181's frame protocol is the OEM's own.

### What this does / does not give us

- **Does:** the missing chip-side narrative — the ROM bootloader's HID download mode, the
  `0x01000120` boot-flag block in action, the "no read / secure-flash / plain-ARM" rules,
  and the YC3121→YC3123 protocol drift (32-bit vs 24-bit sums, block count placement,
  completion byte). It corroborates §4's `enc_write_download_flag` block and §6's "no
  flash READ anywhere" negative result across yet more independent implementations.
- **Does not:** tell us anything directly about the **6181's** live bootloader, which is
  the OEM `1B 10` type 2/3/4/6/7 protocol (no public source). The YC3123 "wide boot
  header" notes are the *closest* published match for a YC3122-family part, but they have
  not been confirmed against our device and must not be assumed.
- **App-side confirmation (added 2026-12-29):** the `com.lj.fichero` SDK surface contains
  **no** `7F 55 AA 55 AA`, **no** `BA C0/C2`, **no** write to the 0x01000120 block, no
  `usbdl`/`usedl` string, and no VID/PID table — its only update path is the `1B 10`
  frame set. The `1B 10` checksum is a plain **byte-sum over the whole image**, the image
  is a raw `.bin` (no header/magic/signature parsed in the AiYin path), and USB/BLE share
  the same commands (`10 FF E0 AA AA` over bulk-OUT `0x01` or BLE write `FF02`).

## 5. The vendor SDK family — and why none of it is our bootloader

### `Yichip-Microelectronics/16xx` (YC16xx SDK, `firmware-corpus/yichip16xx`)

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
  The updater is Android-SDK-only (BLE + the USB bootloader path). *Nuance (2026-12-29):*
  AiYin's support portal does publish one official binary for a **different** model —
  `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` (60 KB, D11 Pro) — see §4b/§9; not ours,
  not usable on the 6181, but it is a real container to dissect. *And the one live channel that
  could carry a 6181 row (`POST /api/v1/firmware/latest`, §7.1) was then probed **with** a real
  account token: it answers `{"err":0}` with no `data` for **every** model — so **a 6181 image
  is not obtainable** (answer: **no**); the blocker is no longer auth.*
- **Chip core wording:** `zhiqiandeng/YC3122` docs say "ARM Cortex-M0 + RISC-V dual core";
  the French ecosystem digest says "dual 32-bit RISC" and calls the split not public. The
  BSP/SVD used here is Cortex-M0 (`YC3122.svd` says Cortex-M0, 80 MHz; the RT-Thread port
  builds a `startup_rv32.s` too). Treat "Cortex-M0 + RISC-V" as vendor-doc-level, not
  silicon-confirmed.
- **Public Yichip security posture (static, not our device):** YC3121 datasheets state a
  chip-internal secure BOOT with RSA signature verification at download and startup; the
  YC3122 SVD shows `MSYSCTRL.DEBUG_EN` fused 0 and `ROM_SW` locking QAES/ICE/SWD; the
  French digest lists several YC3122 variants on China's security-chip registry plus
  anti-rollback on recent NIIMBOT models. None of this is verified on the 6181.
- **Distribution chain** (`PROTOCOL-BOOTLOADER.md`): LuckJingle endpoints
  (`api.fichero.luckjingle.com` firmware row, `api.gj.luckjingle.com/api/sdk/check2`).
  Observed 2026-12-22: V3.0.0_YC is current, no firmware row published.
- Flash access at the chip level is **unauthenticated** in the SDK; whatever protection
  exists is in the OEM bootloader's own command handler, not in the flash.
- The `10 FF FF nn` diagnostic challenge (normal mode) and the `10 FF FF <rand>` handshake
  (update mode) are **context-dependent** — do not conflate (see `PROTOCOL-BOOTLOADER.md`).

## 7. Open leads (static, unverified)

Dated sub-sections below (§7.1–§7.4) record the closed-out passes; the newest is **§7.4**
(vendor PSDK binaries from help.beeprt.net — no firmware in them, see also §9 sources).

| Lead | Status |
|---|---|
| Flash-read command type in the OEM bootloader | Not in the SDK; would need type fuzzing — **forbidden** (type 3/4/6/7 payloads can erase flash) |
| `enc_write_download_flag` equivalent reachable over USB/BLE | No such command found in the OEM stack |
| Type-2 reply payload beyond `PR:BOOT_MODE` (bootloader version?) | Unknown |
| `10 FF E0 AA AA` idle timeout / auto-exit | Not measured; long-press power cycle is the verified exit |
| `PR:BOOT_MODE` bootloader source | Not public anywhere found |
| ROM bootloader's HID "usedl" dialect (`BA C0/C2`, `7F 55 AA 55 AA`) on the 6181 | Only static public sources so far (YC3121/YC3123, §4b); not confirmed to exist behind our OEM `1B 10` layer. App-side audit found NO such path and NO flag-block write in the SDK surface (`sessions/USEDL-2026-12-29.md` §5) |
| Whether the 6181's `10 FF E0 AA AA` writes the ROM download flag (0x01000120 `BOOT_USB_DOWNLOAD_FLAG 0xaa5555aa`) or is purely an OEM-bootloader command | Unresolved; no public source ties the LuckPrinter entry to the ROM flag. The ROM-block write path (`enc_write_download_flag`) is not reachable from the app |
| Whether the ROM USB-download wire protocol (for `BOOT_USB_DOWNLOAD_FLAG`) equals the keyboard HID `BA C0/C2` dialect | Unresolved; no public ROM-USB tool/protocol/VID:PID exists. If it did match, the 6181 bootloader identity `09e2:106d` is a Printer-class device (7/1/2), not HID (3) |
| YC3123 "wide boot header" (32-bit block count at 8..11, sum 12..15, reply byte2=0x55) vs the 6181's `1B 10` frames | Pure hypothesis; never assumed. Closest published YC3122-family analogue |
| ROM secure boot (RSA verify at download/startup) on this part | Public YC3121 datasheets state it exists; not verified on the 6181. `MSYSCTRL.DEBUG_EN` fused 0 in production per SVD |
| Public official AiYin firmware archive (`NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip`, D11 Pro only) | **Re-fetched 2026-12-29** into `firmware-corpus/d11pro/` (mirrored in repo `corpus/d11pro/`); sha256 `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` **verified** against the recorded audit hash — 107 032-byte raw ARM image, entry 0x01020000, no header magic; its type-4 payload is a **263-byte frame with a 7-byte inner header** (flashSel, pktIdx u32 BE, lenHi, lenLo + 256 data bytes — `sessions/AUDIT-BOOTLOADER-2026-12-29.md` §2.2); format reference only, **not the 6181**; see `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md` |
| Any public FICHERO_6181 firmware image / source | **Searched 2026-12-29 → none** (LuckyJingle `public/firmware` + `check2` empty for real SN, Swagger no firmware endpoint, fichero.eu media drivers-only, GitHub/web nil). **2026-12-31 (T1, RESOLVED contract):** the AiYin/IPRT OTA surface is fully recovered — `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` (live host, §7.1), JSON body `modes`/`sn`/`name`/`model`/`firmware`/`nn`/`mac_address`, response `VersionBean` whose download field is **`link`** (not `download_url`); model key `FICHERO_6181`; headers `x-locale`, `x-locale-fallback: en_US`, `x-time` (epoch s ÷ 60), `x-platform: APP`, `x-app-version`, `x-device-info`, `Authorization`, `x-session-id`; **no sign/nonce/HMAC**. Auth gate: staging (`coreprint-api-stg.iprtapp.com`) accepts the param shape then answers `400 {"err":1,"code":"KICK_OUT","msg":"请登入账户"}`, prod 404s the route and so does every `/api/v1/auth/*` route; the credential-free `login-guest` is **server-side disabled** (`系统配置错误`). **2026-12-31 later (T1, authenticated probe, §12.10–§12.11):** a real AiYin account token was obtained and used — `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` with the §12.3 body + `Authorization` returns **`200 {"err":0}` with no `data` key** for `FICHERO_6181`, for a lower firmware version, for control `Yesido SP11`, **and for nonsense `unknown-model-xyz`** — i.e. the auth gate is passed but the route returns no firmware row to this account class, so no `link` and no `.bin`; the other two firmware routes are writes (`/api/v1/firmware/upgradeN` → 500, `/api/v1/firmware/upgrade` = post-flash outcome report), the OSS bucket is private (`403 AccessDenied`) and the catalogue routes are 404/500. ⇒ **not obtainable — auth passed, no firmware record exposed; remaining routes are writes or account-bound** (privileged account / factory-after-sales endpoint / vendor channel). See `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §9/§11/§12 (§12.5–§12.11) |

### 7.1 Firmware obtainability — settled 2026-12-31 (T1 + T3, re-run 2026-12-31 second pass)

**6181 image obtainable? no.** Second deep-web pass: `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md`
(vendor CDN `fs.iprtapp.com`, vendor PSDK repo `prtmax/psdk-examples`, BEEPRT Printer Tool,
shipping-driver bundles, Wayback, grep.app, helpdesk, APK scan) — all negative for the 6181;
closest artefacts are a driver device record (`FICHERO 6181 | USBPRINT\FICHERO_61811977`) and
an AiYin `.bin` container sample for another model. No image, no source, no `.bin`.

- The AiYin/IPRT firmware request contract is **resolved and byte-evidenced** (T1,
  `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §12, re-verified §12.8):
  `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` (the live host the app and
  the authenticated probe use; `cprint-api` / `coreprint-api-stg` are the staging/404 tenants), JSON body
  `{"modes":["TIP","FORCE"],"sn":…,"name":…,"model":"FICHERO_6181","firmware":…,"nn":…,"mac_address":…}`,
  headers `x-locale`, `x-locale-fallback: en_US`, `x-time` (epoch seconds ÷ 60),
  `x-platform: APP`, `x-app-version`, `x-device-info`, `Authorization` (omitted when
  empty), `x-session-id`; **no sign/nonce/HMAC**; response `VersionBean`, download field
  **`link`**. (§9/§10's `GET` + `printerModel`/`firmwareVersion`/`firmwareType` + `FirmwareBean
  .download_url` is refuted — that is the cloud-device `FirmwareBean` flow, not this route.)
- **The gate is auth, not reverse engineering** — and that gate was then found to be *passed,
  not sufficient* (next bullets). Anonymous `POST` with a filled body on
  `coreprint-api-stg.iprtapp.com` → `400 {"err":1,"code":"KICK_OUT","msg":"请登入账户"}`;
  the prod host `cprint-api.iprtapp.com` 404s the route, and so does every `/api/v1/auth/*`
  route on prod. The credential-free path is closed: `POST /api/v1/auth/login-guest`
  (`{"identify":<uuid>,"salt":"1"}`) → `400 系统配置错误, 请联系管理员` on staging, 404 on
  prod — **server-side disabled**. No self-service registration exists in the app; the only
  route that mints a token (`send-verify-code` → `code-login`) needs a real mailbox/handset
  the operator controls plus an image CAPTCHA (§12.9).
- **Auth is NOT the blocker — the token was obtained and the gate passed (§12.10,
  commit `2922a40`).** A real AiYin account (created on the **metaprint** hosts, not the
  staging coreprint host) yields a valid `Authorization` JWT; `POST
  https://metaprint-api.iprtapp.com/api/v1/firmware/latest` with the exact §12.3 body **and**
  that token returns **`200 {"err":0}` with no `data` key** — for `FICHERO_6181` at the
  current and at a lower version, and for the known-good control `Yesido SP11`. The
  `VersionBean` is therefore never handed out: no `link`, no `.bin`. (The
  empty-`sn`/`nn`/`mac_address` case still answers `400 Invalid request parameters`, which
  confirms the guard of §12.3 runs on a live, authenticated handler.)
- **Sharpened: the route returns the empty envelope for EVERY model (§12.11, commit
  `7ebf8d1`)** — including nonsense `unknown-model-xyz`, so it is **not** a model lookup miss:
  this endpoint yields `{"err":0}` with no `data` unconditionally for this caller, i.e. **no
  firmware record is exposed by this service to this account class**. Everything else in the
  app's surface is closed too: `/api/v1/firmware/upgradeN` → `500 Access unavailable`;
  `/api/v1/firmware/upgrade` is a post-flash **outcome write** (`sn` + `result`
  `SUCCESS|FAIL`), not a source; the staging host `x-metaprint-api-stg.iprtapp.com` is a
  separate tenant (login 400, the metaprint token gives `KICK_OUT` there and on
  `coreprint-api-stg`); the OSS bucket `ayn-labelix-cn-shenzhen.oss-cn-shenzhen.aliyuncs.com`
  → `403 AccessDenied`; `/api/v1/device/structure` 404, `/api/v1/dictionary/picker` 404,
  `/api/v1/public/device/info` 500.
- ⇒ **Verdict — not obtainable: auth passed, no firmware record exposed; the remaining routes
  are writes or account-bound** (a different/privileged account, a factory/after-sales
  endpoint not present in the metaprint client, or an official vendor distribution channel
  outside the API). Nothing was obtained, flashed or written to any device by any pass.
- **T3 — `FF 10 a b c d` payload semantics: still open, documented negative.** The D11 Pro
  image contains **no 6-byte `FF 10` frame at all** — the sole `FF xx` reporter
  (`0x01028784`) builds a **2-byte** `FF <state>` report whose state byte never takes `0x10`,
  no 6-byte `FF`-led frame builder exists, and the vendor SDK
  (`BaseNormalDevice.isDiscardingDataReport`) only tests `len==6 && b[0]==0xFF && b[1]==0x10`
  and never reads `b[2..5]`. ⇒ the four payload bytes stay undecoded; the missing artefact
  is a 6181/A4 firmware image (not reachable through the API — §12.10–§12.11) or a live
  `FF 10` capture with forced overrun. Evidence: `sessions/FF10-SEMANTICS-2026-12-29.md` and
  `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`; tracked as `ISSUES.md` §2.

### 7.2 Host-family + AOT endpoint sweep + GitHub code search (2027-01-01) — all negative

Second close-out pass once the Mac node came back (it had been unreachable). Full record:
`sessions/HOST-FAMILY-AOT-SWEEP-2027-01-01.md`.

- **Regional host family, new and closed.** `net_host.dart` builds the metaprint base from a
  5-domain suffix list; the resulting `metaprint-api-cn.iprtapp.com`,
  `metaprint-api.aynapp.aiyinprinter.com.cn`, `metaprint-api-cn.aynapp.aiyinprinter.com.cn`
  all resolve (43.109.215.36 / CNAME cluster-hk0.ali. / 175.12.98.104). **All four metaprint
  hosts return `200 {"err":0}` (no `data`) for `POST /api/v1/firmware/latest`** with the §12.10
  token, in `zh_CN` and `en_US` ⇒ same tenant, same empty answer. cprint aliases 404,
  `coreprint-api-stg` `KICK_OUT` (other realm). `fs.iprtapp.com` / `oss-prob.iprtapp.com` 403;
  `oss-labelix-*` / `oss-proa.aynapp.*` NXDOMAIN.
- **227 unique `/api/...` routes** from the blutter tree; firmware surface in 2.6.6 is exactly
  `/api/v1/firmware/latest` + `/api/v1/firmware/upgrade` (no `upgradeN` literal in this build).
  Firmware-adjacent and not a source: `/api/v1/version/latest` (app version),
  `/api/v1/oss/presigned` (upload presign `{filename}` → `OssBean`, no read path),
  `/api/v1/device-app/*`, `/api/v1/cloud-print/*`.
- **GitHub code search** (the previously un-run facet; `gh`, 11 queries) → no image, no source.
  New: `LuckJingle-XM/luck_print_sdk` (124 files, SDK headers only — 0 hits for firm/ota/bin/updat)
  and `pawelchcki/labeler` — an **independent parallel RE project** that repeats our negatives:
  same D11 Pro sha256, same `api.fichero.luckjingle.com/api/apis/public/firmware` endpoint
  (`bluetooth_name, sn, model, version`), *"No real D11s firmware was obtained"*, *"does not
  resolve the `FF 10` discard payload"*. `PR:BOOT_MODE` hits only this repo.
- **Verdict unchanged: no 6181 image, `FF 10` still open, no new bench lead.**
- **API-point close-out (2027-01-01):** failure analysis of every API attempt + the server's own
  route registry → `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` (registry dump:
  `sessions/ACCESS-BACKEND-ROUTES-2027-01-01.txt`). `data.access.backend` from the login
  response (221 entries, account role 普通用户) lists only `/api/v1/firmware`,
  `/api/v1/firmware/latest`, `/api/v1/firmware/upgrade` — **no hidden/admin firmware route**.
  Untried leads (analysis §3): 5 unprobed catalogue reads, device-binding/cloud-print,
  other AiYin apps, runtime capture. Next-run prompt: `../NEXT-RUN-FIRMWARE-API-PROMPT.md`.

### 7.3 Next-run pass — catalogue reads, cloud-print binding, sibling apps (2027-01-01) — all negative

Ran `../NEXT-RUN-FIRMWARE-API-PROMPT.md` leads 1–3 on the macos node. Full record:
`sessions/CATALOGUE-CLOUDPRINT-BIND-PROBES-2027-01-01.md`. **Still no 6181 image.**

- **The 5 server-advertised catalogue reads are LIVE (they had never been called):**
  `/api/v1/device-prefix/list` (114 prefixes), `/api/v1/classification/structures`,
  `/api/v1/device/list` (4 391 property rows / 343 models), `/api/v1/hardware/specifications`
  (328 media specs), `/api/v1/model-classification/query-capabilities` (7 groups).
  **None carries a firmware version, `link`/`download_url` or OTA state.** New model metadata:
  `FICHERO_6181` = `device_id`/`id 1346648368436350976`, A4 group, `bluetooth_prefix FICHERO_6181`,
  `customized_model 1`, **no `capabilities` key** (28/39 A4 models have one); its device
  structure = 14 rows (`COMMAND ESC`, `DPI 203`, `WIDTH_PRINT_HEAD_MAX 208`, `PRINT_AFTER_DOT 24`,
  `PAPER_TYPE CONTINUE|HOLE`, `BT_TYPE IVT`, `ENABLE_COMPRESS 1`, `ENABLE_POSITION 1`,
  **`ENABLE_NET 0`**, `ENABLE_ENABLE 1`, `REVERSE 0`, `CUSTOMIZED_MODEL 1`, `CLASSIFICATION A4`).
  The only firmware-adjacent rows in the whole device feed are per-model thresholds
  `FIRMWARE_MIN` (1 row, MBP-16W `1.0.0`), `FIRMWARE_MIN_15DENSITY` (38) and
  `IS_CHECK_VERSION` (19) — none on `FICHERO_6181`.
- **Cloud-print binding — mapped, and there is no free bind flow.** `cloud-print/devices` →
  `{"err":0}` (account has none); `cloud-print/check-device` → `{"bind":false,"current_user_bind":false}`
  **for our SN and for a nonsense SN alike** (selector-insensitive → no information);
  `cloud-print/device-token` → `400 设备未绑定`; `device-app/device/state` and
  `public/device/push-verify-code` → `500 无法访问`. `cloud-print/bind-device` **requires
  `device_secret` or `verify_code`** (`400 设备密钥或验证码至少提供一个`); a code attempt is
  rejected generically (`400 设备不存在或无权限`) for the USB SN, the label SN and a nonsense SN.
  Both accepted inputs come from the physical printer: `device_secret` is built in
  `PrinterManager::onReceive` from BLE-received bytes (`StoreStaticField(0x1e0c)`), the
  `verify_code` is typed by the user after `push-verify-code` reaches a cloud-online printer
  (impossible here — `ENABLE_NET 0`).
  **Bench follow-up (2027-01-01, `sessions/BLE-GETKEY-DEVICE-SECRET-2027-01-01.md`):** the
  `device_secret` read is `BasicESC::getKey()` → wire frame **`10 FF 20 00`** (the metaprint PSDK
  stores each wire byte `<<1`; validated on EModel/Enable/StopJob/PaperType/State/ESC-a/ESC-J/GS-FF).
  On the bench 6181 the frame gets **no FF01 reply** (only routine FF03 `01 03` credit frames),
  before and after `10 FF FE 01`; health `10 FF 20 F0` still answers `FICHERO_6181`.
  ⇒ **both bind inputs are unreachable**: `device_secret` (no answer) and `verify_code`
  (needs a cloud-online printer) — binding cannot be reached at all, so "bind then re-run
  `firmware/latest`" stays untested and untestable on this unit.
- **Sibling apps add no firmware endpoint/host.**
  `com.lj.fichero` 1.1.23 (sha256 `8469847f…`): Dart side has **zero** firmware strings and only
  the known LuckJingle hosts; the AiYin SDK is Java there (`com.luckprinter.sdk_new.device.aiyin.*`
  incl. `Fichero6181`, `AiyinFirmwareUpdater`) and reaches only `api.fichero.luckjingle.com`
  (`public/firmware`, closed) and `api.gj.luckjingle.com` (`sdk/check2`, closed).
  `com.dingdang.newprint` (Luck Jingle 2.7.25, sha256 `ccac2bc3…`): same two hosts, same
  `public/firmware` (`&version=2&firmwareVersion=&sn=&phoneModel=&printerType=&sdkVersion=…`),
  same `sdk/check2`; its `LJFirmware*/YXFirmware*/HYFirmware*/AiyinFirmwareUpdater` are all local
  BLE flashers; the extra hosts are support/AI ones (`api.website.luckjingle.com`,
  `aikefu.luckjingle.com`, `tattoo.luckjingle.com`).
  `com.aiyin.corecreate` (already decompiled): same `firmware/latest` + `upgradeN` on cprint /
  coreprint-stg / metaprint — all three combos already probed (`upgradeN` → 500 unavailable on
  the live tenant; stg is another auth realm).
- **LuckJingle/Fichero *user* token (2027-01-01, `sessions/LUCKJINGLE-USER-TOKEN-2027-01-01.md`):**
  every earlier probe of the LuckJingle firmware channel used a guest bearer. The Fichero-app auth
  contract is now mapped — `POST api.fichero.luckjingle.com/api/apis/auth/email_register` takes
  **`{email, code}`** (the field is `code`, not `emailCode`), a live app-requested code returns
  `data.token`. With that **real user token** `GET /api/apis/public/firmware` is still
  `200 {"msg":"success","code":200,…}` with **no `data`** (6181 selectors, no params, `type=1&printerCategorys=2&model=9`)
  and `sdk/check2` still says `校验成功` ⇒ **the login lever is closed too**.
- **Runtime check on the phone (2027-01-01, `sessions/RUNTIME-CHECK-ANDROID-APPS-2027-01-01.md`):**
  the operator launched `com.lj.fichero` ("Fichero Printer") on the Android phone with the bench
  `FICHERO_6181_BLE` BLE-bonded, connected it, tapped the app's own update check → **“we're on the
  latest firmware”**. No HTTP capture at that point (Dart ignores the Android global proxy; phone
  not rooted, no MITM CA path) — but the client-side verdict matches the API negatives
  (`public/firmware` empty guest+user, `check2` `校验成功`). (An earlier draft wrongly called
  `com.aiyin.metaprint` FICHERO-branded — corrected: that screenshot was `com.lj.fichero`, the
  app the check ran in.)
- **Wire-level capture of that check (2027-01-01, `sessions/RUNTIME-CAPTURE-CELLULAR-PCAPDROID-2027-01-01.md`,
  raw `sessions/RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap`, re-parse `tools/pcap_summary.py`):**
  PCAPdroid v2.0.5 VPN capture **on mobile data** (no root, no CA, no proxy — the Wi-Fi/system-proxy
  route was dead: `wifi_on=0`, `global http_proxy` write refused for lack of
  `WRITE_SECURE_SETTINGS`). In the 43 s window DNS+SNI show **exactly the two known hosts**:
  `api.fichero.luckjingle.com` (`8.209.91.220`) — a 5-connection burst at app/device-page load,
  4 of them an identical tiny request (606/677 B replies, then RST) plus 1 session connection
  that later polls 154→340 B; and **one** `api.gj.luckjingle.com` (`43.114.181.181`) connection
  carrying a single **297 B request** → 668/44/218 B reply, no follow-up fetch at all.
  `api.gj…` serves only `sdk/check2` for this app ⇒ **the update check is one POST to `check2`
  and nothing else**: no OTA host, no CDN/OSS, no MQTT, no QUIC/UDP-443, 0 plain HTTP, no
  download (largest server→client blob 2 898 B). Bodies stay invisible without TLS plaintext
  (needs root or an instrumented build) — but those endpoints/fields are already in the Dart AOT.
- **Older Fichero app builds — no new channel (`sessions/OLD-FICHERO-VERSIONS-SWEEP-2027-01-01.md`):**
  APKPure's direct endpoint (`d.apkpure.net/b/XAPK/com.lj.fichero?versionCode=N`, internal code
  sweep 1…189) archives **19 builds, 1.0.5 → 1.1.23**. Scanned every one (dex + libapp.so strings,
  asset list, >20 KB blobs): **same two LuckJingle hosts in all of them**, same `public/firmware`
  + `sdk/check2` strings, the same `com.lj.api.bean.FirmWare` bean back to 1.0.5, **zero Dart
  firmware strings**, **no bundled firmware blob** (only okhttp `publicsuffixes.gz` and Flutter's
  `AssetManifest.bin`). Only addition: `test.fichero.luckjingle.com` from 1.1.13, and more BLE
  flasher classes (`LJFirmwareEncrypt/NoEncryptUpdater`, `YXFirmwareUpdater`) from 1.1.18 — all
  local `1B 10` paths, no downloader. ⇒ no older version reveals a firmware host, URL or image.
- **CT / subdomain sweep — no hidden firmware host (`sessions/CT-SUBDOMAIN-SWEEP-2027-01-01.md`):**
  `crt.sh` for `luckjingle.com` (1222 certs, 72 names), `iprtapp.com` (598/53),
  `aiyinprinter.com.cn` (64/4) yields ~130 hostnames the AOT never mentions. All the live ones
  are websites/admins/drivers/OSS: `app.download.luckjingle.com` (app-download SPA, public API
  `appDownload/list` + `appVersion/list` + `manualsList`), `tp.download.luckjingle.com` (A4-8028
  driver page), `api.eu`/`api.cn.luckjingle.com` (admin SPA “luckjingle app管理”),
  `api.pp.luckjingle.com` (admin framework v3.8.0 banner), `pso.*` (cancel-account web apps),
  `guestkey.iprtapp.com` (visitor uni-app), `realtime-api`/`wiot` (hello), `fs`/`oss-deva`
  (403 OSS). `manualsList` is public and lists the **FICHERO_6181 manual PDF only**. No
  firmware/file host, no second API tenant with firmware data. **Remainder: ISSUES §2 (FF 10),
  a privileged/vendor account, or hardware flash read — nothing else is reachable.**

### 7.4 Vendor PSDK binaries (help.beeprt.net attachment 154007238554, 2027-01-01) — no firmware

`sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md`. The operator supplied the BEEPRT
helpdesk attachment `BEEPRT_AIYIN label printer SDK240223.zip` (2 603 987 B, sha256
`cfaeafe5…ae42`, Freshdesk 302 → `beeprt-help.attachments8.freshdesk.com/…/154007238554`).
It is the vendor **PSDK** drop (dated 2024-02-23): iOS ObjC frameworks **with binaries**
(`esc`, `tspl`, `cpcl`, `father`, `adapter`, `ibridge`, `appleble`, `fsc`) + the Android
`0.1.16-GA` jar + two demo apps — i.e. the same `prtmax/psdk-examples` family already logged
in §7.2 #9, but compiled.

- **No firmware image** (zero `.bin/.dfu/.hex/.img/.fw/.rom/.dat`; biggest non-binary files are
  demo JPEGs), **no OTA/update/flash command** in the 33-class ESC surface, and **no `FC FF`
  or `1B 10` frame** anywhere in the framework binaries (`esc/father/ibridge/appleble/cpcl/tspl`
  disassembly). The only OTA present is **Feasycom's BLE-module DFU** (`fsc.framework`:
  `checkDfuFile:`, `startOTA:withRestoreDefaultSettings:`, `otaProgressUpdate:`) — a `.dfu` the
  vendor does not ship, on Feasycom's own protocol, for the BLE module, not the printer app FW.
  ⇒ **obtainability verdict unchanged (no 6181 image).**
- **Positive side-effect:** the `esc.framework` header methods materialise their command bytes
  as immediates, so the whole PSDK `10 FF` table is now read out of the binary and matches
  `../VENDOR-PSDK-AIYIN-CROSSCHECK.md` byte-for-byte (`10 FF 20 F0/F1/F2`, `10 FF 30 10/11/12`,
  `10 FF 10 00/03`, `10 FF 40/50 F0/50 F1/60/70/81/12/13/03`, `10 FF FE 01/45`, `10 FF 35 12/21/22/23`,
  `1D 76 30`, `1B 4A`, `1B 61`, `1D 0C`, `1F B2 11`); wakeup is **1024 zero bytes**; the BLE
  GATT profile (`FF00` service, `FF02` write, `FF01` notify, `FF03` credit) is confirmed by
  both the iOS bridge and the Android jar.
- `FF 10 a b c d` (ISSUES §2) is untouched: the PSDK has no unsolicited-frame decoder.

## 8. Safety rules for anything firmware-related

1. **Never fuzz the bootloader.** Types 3/4/6/7 in update mode can erase flash. Read-only
   probes stop after the type-2 hello.
2. Entering update mode is opt-in and needs eyes on the printer (LED red/green = waiting).
3. Exit: long-press power cycle (verified, instant). No 40-min watchdog wait needed.
4. Never write `0x01000120` (`enc_write_download_flag`) from anything we control — there
   is no verified way back from a botched app jump. The
   block is stored **encrypted with an OTP key** (QAES/SM4 via the `enc_*` ROM path), so a
   plaintext flash write is not even a valid way to set it; see §4b.
5. Paper/width rules still apply (see `AGENT-PROMPT.md`) — a >1648-dot raster locks the
   printer for ~40 min.

## 9. Sources (primary, in order of evidentiary weight)

| Source | What it gave |
|---|---|
| Live USB probes (`probes/probe_usb.py`, `probe_bootloader.py`, `probe_bootloader_usb.py`) | identities, boot version `V1.00`, `09e2:106d` re-enumeration, `PR:BOOT_MODE`, exit by power cycle |
| `com.lj.fichero` APK smali `com.luckprinter.sdk_new/device/aiyin/firmupdate/` (`AiyinFirmwareUpdater`, `UpdatePrinterESC`, `DataAnalyzeESC`, `DataOperate`) | the `1B 10` frame layout, types 2/3/4/6/7, update flow, `LJOtaErrorCode`, download endpoints |
| RT-Thread `bsp/yichip/yc3122-pos` (`firmware-corpus/rt-bsp`): `rom_api.h`, `yc_qspi.h`, `libyc_qspi.a` (carved ELF), `fal_cfg.h`, `fal_flash_yc3122_port.c`, README | chip/flash model, ROM API addresses, download-flag block at `0x01000120`, FAL partitions |
| `Yichip-Microelectronics/16xx` (`firmware-corpus/yichip16xx`): `ota_boot/user/*`, `usb_ota.c`, `ota_ble.c`, `flash.h`, `DOC/OTA BLE通讯协议说明.pdf`, `SDK/util/tool/e`, `download.py`, `fast_download.rom`, `hid_ota_tool.exe` | vendor OTA architecture (HID `ABxCx`, 2nd-gen `0xBA`/`0xAB`), `e` ICE programmer, ICE download recipe, checksum-only design |
| `zhiqiandeng/yc3122` (`downloads/yc3122-bsp`) | chip docs: PWR/LPM/GPIO-SWD/I2C/Crypt, ROM-boot FAQ, SWD pins 57–61 |
| `InverseCubeSquared/yc3121-e210-label-printer-reversing`, `HorrorTroll/Yichip_YC3121` | sibling YC3121 printer: same SDK-default USB strings/serial, own command set, YXWL encrypted OTA note; YC3121 datasheets (91/82/98 pp): **secure BOOT with RSA verify at download/startup**, ROM BOOT UART on GPIO0/GPIO1, USB `0xf6000` |
| `2kdjunior/Keyboard-firmware-flash` (`source/docs/YICHIP.md`) | YC3121 keyboard HID "usedl": `0x01000120` boot flag, blank→app / set→USB update, `7F 55 AA 55 AA` entry, `BA C0/C2` 64-B chunks + byte-sum, write base `0x01010200`, no read, plain ARM + secure-flash scramble |
| `sherlockholmese/monsgeek-linux` (`docs/QMK-VIA-RESEARCH.md`, `docs/FIRMWARE.md`) | YC3123 (YC3122 family) HID boot: app 0x7f handler at `0x010220e0`, boot VID/PID `3151:4016` rev 0x0729, 24-bit checksum vs YC3123 wide 32-bit header (block count 8..11, sum 12..15, reply byte2=0x55), boot VID/PID candidate table |
| `dniminenn/sharkfin` (`docs/PROTOCOL.md`) | third HID dialect confirmation: entry `7F 55 AA 55 AA`, `BA C0/C2` transfer/verify, opcode 0xAB replies, "dispatcher has no read" |
| YC3122 / YC3121 SVD | USB block base `0xFB400` (YC3122) / `0xF6000` (YC3121); USB device-only register file; `MSYSCTRL` `DEBUG_EN`/`ROM_SW` fuse locks; QAES crypto engine |
| `libyc_qspi.a` disassembly (same RT-Thread BSP) | `enc_write_download_flag` correct literal `0x01000120`, 32-byte block, OTP-keyed encrypted (QAES/SM4), `enc_read_flash_fast` → undocumented ROM `0x02ec`; no download-flag API in YC3121 BSP |
| `0xMH/fichero-printer` `docs/PROTOCOL.md` | public write-up of the 6181's `1B 10` frame set (`FICHERO_6181` = AiYin A4, LuckPrinter SDK); independent of our APK dig |
| `com.lj.fichero` SDK audit (this session) | app surface: no `7F 55 AA 55 AA`, no `BA C0/C2`, no 0x01000120 write, no VID/PID table; `1B 10` checksum = plain byte-sum; image = raw `.bin` |
| `Aiyin YC3122p Firmware and Tools.pdf` (French, **11 pp**, 59 citations — real PDF at `downloads/pdf/Aiyin YC3122p Firmware and Tools.pdf`, sha256 `2fc9e2db…`) | secondary digest of the AiYin/YC3122-P ecosystem — no bootloader/usedl protocol; new: app base `0x01010000`, public D11 Pro `.zip`, Secure Boot RSA + anti-rollback posture, tool/PSDK names (`10 FF 20 F1`, `READC VERSION`, BEEPRT Printer Tool, IPRT PSDK) |
| `downloads/pdf/` — the three other real PDFs (same folder, `INDEX.md` there) | `FICHERO 6181 Firmware Image Sourcing.pdf` (18 pp), `FICHERO 6181 Public Firmware Sourcing.pdf` (27 pp), `YICHIP YC3122 Printer Firmware Guide.pdf` (17 pp) — the sourcing-pass reports; **the `pdf` skill must read these files, not the `*PASTE*.md` transcripts** |
| Firmware-source search (2026-12-29) | `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md` — all public channels negative; D11 Pro official .bin downloaded (107 032 B, ARM, 0x01020000) |
| Firmware-source search, 2nd pass (2026-12-31) | `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md` — vendor CDN `fs.iprtapp.com` + `download.aiyin.com` (bucket 403), `prtmax/psdk-examples` (7 other-model images, none 6181), BEEPRT Printer Tool (updater, ships no `.bin`), shipping-driver bundles, Wayback, grep.app, helpdesk, APK scan: all negative; only a driver device record `USBPRINT\FICHERO_61811977` + an AiYin `.bin` container sample (`"zlib_compressed\n"` header, JD-250WF) |
| AiYin MetaPrint 2.6.6 XAPK + blutter Dart-AOT asm (§9/§12/§12.8/§12.9) | the firmware request contract: `POST /api/v1/firmware/latest`, seven-key JSON body, `VersionBean` + `link`, the header set, no sign/nonce; auth gate on staging `KICK_OUT`, prod 404; guest login disabled; no register route |
| `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md` (T3) | D11 Pro negative re-confirmed + tightened: only a 2-byte `FF <state>` reporter, state byte ≠ `0x10`, no 6-byte `FF`-led frame builder, SDK never reads `b[2..5]` |
| BEEPRT/AIYIN PSDK binaries (`sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md`, §7.4) | vendor PSDK 240223 drop from help.beeprt.net: **no firmware, no printer-OTA, no `1B 10`/`FC FF`**; only Feasycom BLE-module DFU; gives the ESC `10 FF` command bytes from `esc.framework` disassembly (byte-exact with the published PSDK index) + GATT FF00/FF01/FF02 |
| Dated logs | `sessions/USB-2026-12-29.md`, `sessions/YC3122-BSP-2026-12-29.md`, `sessions/YICHIP-SDK-2026-12-29.md`, `sessions/FINDINGS-2026-12-29.md`, `sessions/USEDL-2026-12-29.md` |
