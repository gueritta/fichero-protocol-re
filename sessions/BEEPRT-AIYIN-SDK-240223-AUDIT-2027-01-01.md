# BEEPRT / AIYIN label-printer SDK 240223 — audit of the help.beeprt.net attachment (2027-01-01)

> Operator-supplied link: <https://help.beeprt.net/helpdesk/attachments/154007238554>
> (delivered as a workspace attachment `BEEPRT_AIYIN label printer SDK240223.zip`).
>
> **Firmware verdict: no image, no printer-OTA command — nothing changes.**
> The package is the vendor's **PSDK** (the same `psdk` family whose online command index we
> already crossed in `../VENDOR-PSDK-AIYIN-CROSSCHECK.md`), here as **compiled binaries**:
> iOS ObjC frameworks + an Android jar + two demo apps. Its value for this repo is the
> **byte-level confirmation of the `10 FF` ESC command table** (extracted from
> `esc.framework` disassembly, §3) — not firmware.

---

## 1. Provenance / what is in the zip

| Step | Value |
|---|---|
| URL | `https://help.beeprt.net/helpdesk/attachments/154007238554` → **302** to `beeprt-help.attachments8.freshdesk.com/data/helpdesk/attachments/production/154007238554/original/BEEPRT_AIYIN%20label%20printer%20SDK240223.zip` (Freshdesk helpdesk, no auth) |
| Archive | `BEEPRT_AIYIN label printer SDK240223.zip`, **2 603 987 B**, sha256 `cfaeafe5598d97194b15ea73cde295a600e0db60596dde2788a7e0b76ef4ae42` |
| Inner #1 | `psdk-examples-android-example-ios-native-objectivec-BleDemo.zip` (1 667 314 B) → `ios-native-objectivec/BleDemo`: ObjC demo + **`Frameworks/`**: `esc`, `tspl`, `cpcl`, `father`, `adapter`, `ibridge`, `appleble`, `fsc` — all **Mach-O arm64 binaries present** (e.g. `esc` 198 824 B) with full headers |
| Inner #2 | `psdk-examples-main-android-native-java-tspl-classic-buletooth-demo-en.zip` (936 227 B) → Java demo + `app/libs/fat-generic-tspl-bluetooth-classic-0.1.16-GA.jar` (291 302 B, 250 classes: `com.printer.psdk.tspl.*` + `frame.father.*` + BLE/classic transports) |

Both inner zips are the vendor's public **`prtmax/psdk-examples`** tree (already audited in
`FIRMWARE-SOURCE-SEARCH-2026-12-31.md` #9); this drop is dated **2024-02-23** and, unlike a
git checkout of the demo sources, it ships the **compiled** framework binaries.

Extraction note: macOS `unzip` chokes on one emoji-named asset (`write error (disk full?)` is
a filename problem, not disk) — `python3 -m zipfile` / `zipfile.ZipFile.extractall()` works.

App/version fingerprint: PSDK `0.1.16-GA` jar; iOS frameworks `esc-1`, `father`, `adapter`
(header timestamps 2022-10/11, author `aiyin` / `IPRT`) — i.e. the **same SDK generation** as
the online index (`psdk 69da2efa1040`).

## 2. Firmware / OTA search inside the package — negative

| Check | Result |
|---|---|
| Payload files (`.bin .dfu .hex .img .fw .rom .dat`) anywhere in the tree | **none** (`find` over the 556 extracted files) |
| Largest files | framework binaries + two demo JPEGs — no blob > 350 KB, nothing firmware-shaped |
| ESC command surface (`esc.framework`, 33 header classes, §3) | **no OTA / update / flash command** — the whole class list is printing, queries, feed, sensors, NFC |
| Constant grep of `esc / father / ibridge / appleble / cpcl / tspl` disassembly for the bootloader frames (`FC FF`, `1B 10`, `10 FF` outside `esc`) | **no `FC FF`, no `1B 10`** — only the `10 FF` immediates in `esc` (§3). The `1B 10` update envelope is a **LuckJingle/LuckPrinter** SDK thing, not AiYin PSDK |
| Demo sources (`*.m`, `*.java`, `*.xml`) for `firmware|ota|upgrade` | only label strings (`"version.printer_firmware"`, `"version.bluetooth_firmware"`) and Feasycom's BLE-module OTA (next row) |
| **The one OTA API that exists** | `fsc.framework` = **Feasycom** BLE-module SDK (`FscBleCentralApi.h`, © Feasycom 2017): `checkDfuFile:`, `startOTA:withRestoreDefaultSettings:`, `otaProgressUpdate:`. That is a **DFU of the Feasycom BLE module**, not the printer application firmware: it needs a `.dfu` file the vendor does not ship, and it speaks Feasycom's own DFU protocol, not the `10 FF` / `1B 10` wire |

⇒ Consistent with §7.1–§7.3 of `../FIRMWARE-RESEARCH.md`: **no FICHERO_6181 image in this
channel either**, and the PSDK has no printer-firmware update path at all.

## 3. What the binaries *do* give: the `10 FF` command table, byte-exact

Method: `objdump -d --macho esc.framework/esc` (5 937 lines), then each `-[<E…> header]`
method is decoded: the fixed command bytes are built with `mov w8,#0xff10` / `movk … lsl #16`
/ `sturb`, stored to a small stack buffer and handed to `NSData dataWithBytes:length:`
(3 bytes for the `10 FF xx` trio, 4 bytes for `10 FF xx yy`). Every row below is **read out of
the binary**, not from documentation.

| SDK class | `BasicESC` API | Header bytes | 6181 hardware status (our table) |
|---|---|---|---|
| `EWakeup` / `WakePrinterArg` | `printerWakeup` | **`00` × 1024** (`bzero 0x400`) | our 12-zero prefix is enough; SDK sends 1024 zeros |
| `EEnable` | `enablePrinter` | `10 FF FE 01` | ✅ |
| `EStopJob` | `printerStopJob` | `10 FF FE 45` | ✅ |
| `EModel` | `queryModel` | `10 FF 20 F0` | ✅ → `FICHERO_6181` |
| `EPrinterVersion` | `queryPrinterVersion` | `10 FF 20 F1` | ✅ → `V3.0.0_YC` |
| `ESN` | `querySn` | `10 FF 20 F2` | ✅ |
| `EName` | `queryName` | `10 FF 30 11` | ❌ silent on 6181 (BT name) |
| `EMac` | `queryMac` | `10 FF 30 12` | ✅ → MAC ×2 |
| `EVersion` | `bleVersion` | `10 FF 30 10` | ❌ silent — header comment: **蓝牙固件版本** = *Bluetooth* firmware version (so it is the BLE-module version, not the printer FW) |
| `EThickness` | `thickness:` | `10 FF 10 00` | ✅ density set (see enum note) |
| `EPaperType` | `paperType:` | `10 FF 10 03` | ✅ paper type |
| `EState` | `queryState` | `10 FF 40` | ✅ status bitfield |
| `EBatteryVolume` / `PrinterBatteryVolArg` | `printerBatteryVolume` | `10 FF 50 F1` | ✅ |
| `PrinterTempHumArg` | — | `10 FF 50 F0` | ❌ silent on 6181 |
| `EGetShutdownTime` | `getShutdownTime` | `10 FF 13` | ✅ |
| `ESetShutdownTime` | `setShutdownTime:` | `10 FF 12` + minutes | ✅ |
| `ELearnLabelGap` | `learnLabelGap` | `10 FF 03` | ⚠️ faults the A4 → `ER3` (label-only) |
| `EBackLineDot` | `backLineDot:` | `10 FF 81` + dots | ⚠️ accepted, no move on 6181 |
| `PrinterInfoArg` | `queryPrinterInfo` | `10 FF 70` | ✅ pipe-delimited info string |
| `OpenScreenArg` | — | `10 FF 60` + 1 byte `isOpen` | untested — header: **开启/关闭屏幕** = *screen on/off* (a display), **not** cover-open |
| `SetBTTypeArg` | — | `1F B2 11` (+1 byte) | untested (matches the published `1F B2 11` BT-type set) |
| `EImage` | `printImage:` | `1D 76 30` (GS v 0) | ✅ raster (header + w/h + data) |
| `PrintLinedotsArg` / `ELineDot` | `lineDot:` | `1B 4A` (ESC J) | ✅ feed (`1B 4A 50`) |
| `ELocation` | `location:` | `1B 61` | ✅ ESC a align (same byte the official CUPS filter emits) |
| `EPosition` | `printePosition` | `1D 0C` | ✅ |
| `ELine` | `line:` | `00 01` | undocumented on 6181 (two-byte header, same as the PSDK index) |
| `ENfcPaper` | `getNfcPaper` | `10 FF 35 12` | untested on 6181 |
| `ENfcUID` | `getNfcUID` | `10 FF 35 21` | untested |
| `ENfcUsedLength` | `getNfcUsedLength` | `10 FF 35 22` | untested |
| `ENfcRestLength` | `getNfcRestLength` | `10 FF 35 23` | untested |

Enum/range facts from the headers (`esc.framework/Headers/*.h`):

- `Thickness` = **0 / 1 / 2** (低 / 中 / 高) — the PSDK exposes only 3 levels, the 6181 register
  accepts 0–5 (probed). No conflict: the SDK just never uses 3–5.
- `PaperType` = **0 折叠黑标纸 / 1 连续卷筒纸 / 2 不干胶缝隙纸** (fan-fold black-mark / continuous
  roll / die-cut gap label). Differs from the LuckJingle `Fichero6181` mapping we probed
  (`1 label / 2 tag / 3 folder / 4 tattoo / 6`) — different SDK, different enum numbering.
- `EImage.Mode` = 0 normal / 1 double width / 2 double height / 3 both.

## 4. Transport layer confirmed from both sides

| Where | What it contains |
|---|---|
| `ibridge.framework` (iOS BLE bridge, strings) | `FF00`, `FF01`, `FF02`, `FF03` — the same service + 3 characteristics as our GATT table |
| `fat-generic-tspl-bluetooth-classic-0.1.16-GA.jar` → `…device.bluetooth.ble.ConnectionImplBle` (constant pool) | service `0000FF00-0000-1000-8000-00805f9b34fb`, characteristic `0000FF02…` (write) and `0000FF01…` (notify); classic SPP `00001101-…` |

So the vendor PSDK's BLE profile is **exactly** the 6181's (`FF00` service / `FF02` write /
`FF01` reply notify / `FF03` credit+MTU notify). Independent confirmation of
`../PRINTER-COMMAND-DICTIONARY.md` §0.

## 5. What it does **not** settle

- **`FF 10 a b c d` (ISSUES §2) — still open.** The PSDK has no unsolicited-frame decoder at
  all: every `BasicESC` call returns the raw reply payload (`T`) and leaves parsing to the host
  app (there is no `isDiscardingDataReport`-style predicate in `esc`/`father`). Nothing about
  the 6-byte `FF 10` report here.
- **No `10 FF 30 27 nn` (mode), `10 FF 15` (width), `10 FF 20 A0` / `10 FF C0 03` (speed),
  `10 FF 04` (restore), `10 FF 84/85` (gap) in the PSDK** — those live only in the
  LuckJingle `BaseNormalDevice` smali. The PSDK's `10 FF` surface is the table in §3.
- The PSDK ships **no** device/model table (which models implement which command) — the demo
  just calls the ESC API on whatever ESC printer is connected.

## 6. Scratch (Mac node, not committed)

`/tmp/beeprt-sdk/` — `allpy/` (python-zipfile extraction of both inner zips, 556 files),
`jarx/` (jar exploded), `/tmp/esc.dis`, `/tmp/father.dis`, `/tmp/ibridge.dis`, `/tmp/cpcl.dis`,
`/tmp/tspl.dis`, `/tmp/fsc.dis`, and the decoded header table `/tmp/esc_headers2.txt`.

## 7. The portal it came from (partial sweep) — help.beeprt.net

`help.beeprt.net` is a **Freshdesk KB** (BEEPRT = the AiYin export brand) that no earlier
pass covered. Quick look on 2027-01-01:

- `/support/solutions` → 18+ product categories (BY-480BT&E70BT, QR-368CBT…, **D11/D11s/D110e**,
  B21, BY-482, MP231, IP-801, AD240, QR-368/A70, QR-410S, IP-802, Rhebar Monitor, L11&L13,
  Rhebar Tools, PC Label Editing, EG-58DBT, EG-582BT, CG-58BT, RH-40…). The index page
  contains **no** "firmware"/"固件" string.
- `/support/search/solutions?term=…` (server-rendered, works with curl):
  `firmware` → 0 · `6181` → 0 · `D11pro` → 1 (unrelated Vietnamese D11 Mini how-to) ·
  **`SDK` → 1**: article `154000131640` "BEEPRT&Ayin Label Printer SDK Files(Android&IOS)"
  — created 2024-02-23 by *Mike XU*, **exactly one attachment**, `154007238554` = the zip
  audited here.
- The same article publishes the vendor contact: **Mike XU — `mike@beeprt.net`**,
  tel/WeChat/WhatsApp/Skype `+86 180 2010 7591` (plus the Freshdesk "Submit a ticket" form).
  That is the addressable legitimate route for asking about a 6181/A4 firmware or update
  tool (we did not contact anyone).
- Still to enumerate: every category → folder → article, collect all
  `/helpdesk/attachments/<id>` links and check them (and the `154007238554±N` id
  neighbours). Scheduled as **W1** in `../../PLAN-NEXT.md`.

## 8. Bottom line

- The BEEPRT helpdesk attachment is the **AiYin/BEEPRT PSDK** (ESC + TSPL + CPCL builders,
  iOS frameworks + Android jar, demo apps) — **not** a firmware package.
- It contains **no firmware image, no printer-OTA command and no `1B 10` / `FC FF` frame**;
  the only OTA present is Feasycom's **BLE-module DFU**. Firmware obtainability verdict
  (`../FIRMWARE-RESEARCH.md` §7.1) is **unchanged: not obtainable**.
- It **does** hand us the PSDK's ESC command bytes from the compiled framework — the table in
  §3 reproduces, byte-for-byte, every `10 FF` command we had derived from the PSDK docs and
  probed on hardware, plus the exact GATT profile (§4).
