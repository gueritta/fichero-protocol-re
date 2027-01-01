# Vendor PSDK crosscheck — AiYin official command index

Source: **AiYin PSDK open docs** — `https://iprtapp.com/psdk/command/esc` (overview) and
`https://iprtapp.com/psdk/command/esc/index` (full index). The index pins 322 source files
across 7 SDK languages (Dart, Go, Java, JavaScript, Objective-C, Rust, Swift; pins
`psdk 69da2efa1040`, `psdk-go 96a6e1e42d97`). This is the **vendor's own command surface**
for the AiYin device family — the same family as the `FICHERO_6181`
(`com.lj.fichero` → `AiYinA4Device`). Not smali-derived; everything below is as
published by the vendor and **must be probed on hardware before use**.

Caveat from the vendor docs themselves: presence in the index does not mean every printer
supports it; the 6181 runs firmware `V3.0.0_YC` and our smali dump is an older SDK
generation, so expect branch differences (e.g. our speed path `10 FF C0/20 A0` vs the
vendor's `1F 60 02 02`).

> **Binary confirmation (2027-01-01).** The vendor PSDK itself was later obtained as a
> compiled drop (`BEEPRT_AIYIN label printer SDK240223.zip`, help.beeprt.net Freshdesk
> attachment 154007238554 — iOS ObjC frameworks + Android jar). `esc.framework` builds the
> ESC headers as immediates, so the whole `10 FF` table above could be **read out of the
> binary**: every byte-exact row in this document is reproduced verbatim, and the GATT
> profile is confirmed (`ibridge` FF00/FF01/FF02/FF03; jar `ConnectionImplBle` service
> `0000FF00…`, chars `0000FF02`/`0000FF01`). Nuances the binaries add: the SDK's wakeup
> payload is **1024 zero bytes** (we use 12, enough), `EThickness` exposes only 0–2,
> `EPaperType` is its own 0/1/2 enum (≠ LuckJingle's 1–6), `OpenScreenArg` `10 FF 60` is
> *screen on/off* (a display — **not** cover-open), and `EVersion` `10 FF 30 10` is
> documented as the **Bluetooth (module) firmware version**. **No firmware image and no
> printer-OTA command exist in the PSDK** — the only OTA is Feasycom's BLE-module DFU
> (`fsc.framework`). Full record: `sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md`.

## Byte-exact matches with our smali-verified table

| PSDK command | Bytes | Ours |
|---|---|---|
| EWakeup | 12×`00` | wakeup ✓ |
| EEnable | `10 FF FE 01` | enable ✓ |
| EStopJob | `10 FF FE 45` | stop ✓ |
| EPosition | `1D 0C` | position ✓ |
| ELineDot | `1B 4A n` | feed ✓ |
| EState | `10 FF 40` | status ✓ |
| ESN / EModel / EPrinterVersion | `10 FF 20 F2 / F0 / F1` | serial / model / firmware ✓ |
| EBatteryVolume | `10 FF 50 F1` | battery ✓ |
| EGetShutdownTime / ESetShutdownTime | `10 FF 13` / `10 FF 12` | getShutdown / setShutdown ✓ |
| EThickness | `10 FF 10 00 n` | setDensity ✓ (PSDK name: thickness) |
| EPaperType | `10 FF 10 03 n` | paperA4 ✓ |
| EPaperTypeQ3 | `10 FF 84 n` | AiYinNormalDevice label paper ✓ |
| EInfo | `10 FF 70` | infoAll ✓ |
| ERestore | `10 FF 04` | recovery ✓ (official name: restore) |
| EImage | `1D 76 30 mode wLE hLE` | rawFrame ✓ |
| EImageA | `1F 10 wBE hBE lenBE [full zlib]` | zlibFrame ✓ (PSDK: "QR-285A special format") |

## New commands (absent from our dump — probe candidates)

| Command | Bytes | Meaning |
|---|---|---|
| EBackLineDot | `10 FF 81 n` | **retract n dots** (reverse feed) |
| ELearnLabelGap | `10 FF 03` | learn label gap |
| EGapSensor / ESetGapDac | `10 FF 05` / `10 FF 06 n` | gap sensor / gap DAC |
| ECut | `1D 56 00` | cut paper |
| ELineDotCut | `1D 56 42 01` | feed + cut |
| EResetA | `1B 40` | ESC/POS-style init |
| ELineRow | `1B 64 n` | feed n lines |
| ELocation | `1B 61 n` | alignment |
| ELine | `00 01` | line command |
| EVersion | `10 FF 30 10` | device version (distinct from `20 F1` FW) |
| EName | `10 FF 30 11` | **Bluetooth name** |
| EMac | `10 FF 30 12` | **Bluetooth MAC** |
| ENN | `10 FF 20 F9` | NN info variant |
| EGetKey | `10 FF 20 00` | key |
| EGetCmd / ESetCmd | `10 FF 74` / `10 FF 79 b` | cmd get/set |
| ESetCurrentTime | `10 FF 14 02 …` | set clock |
| EChangeSpeedA | `1F 60 02 02` | speed change (vendor path) |
| EBTType / SetBTType | `1F B2 10` / `1F B2 11` | BT type get/set |
| EBackPaperA | `1F 11 10 00 20` | paper back-feed variant (cf. our `1F 11 nn` auto-adjust) |
| PrinterTempHumArg | `10 FF 50 F0` | temperature/humidity |
| EEnableMode / EEnableGray | `10 FF BD n` / `10 FF BD 02` | enable mode / gray mode |
| EGetPaperTypeQ3 | `10 FF 85` | get Q3 paper type |
| ENfc* | `10 FF 35 12/21/22/23` | NFC paper/UID/used/rest length |
| EWifi* | `10 FF 31 01/02/03/06/07/0B…` | WiFi status/name/host/key/calendar/lang |
| EBindDevice / EGetDeviceInfo / EResetNetworkInfo | `10 FF 33 01/00/05` | bind / device info / network reset |
| OpenScreenArg | `10 FF 60` | open screen |

## Resolved mysteries

1. **`10 FF 30 11` is real** — it is the official `EName` Bluetooth-name getter, present in
   all 7 PSDK languages. The PeriPage A6 script used it; it was absent from *our older*
   `com.lj.fichero` dump, which is why it looked A6-specific. Same family, newer SDK.
2. **`10 FF 10` is a subcommand family** — `10 FF 10 00 nn` (thickness/density) and
   `10 FF 10 03 nn` (paper type) share the `10 FF 10` prefix. This resolves the earlier
   question of whether density and A4-paper were the same command.
3. **Compressed raster has two framings** — `1F 00` drops the first 2 bytes of the zlib
   stream (`PayloadLen = compressed.length − 2`); `1F 10` carries the full stream. Both
   use big-endian sizes, unlike the LE sizes of the `1D 76 30` raw path. Our `zlibFrame`
   implements the `1F 10` branch.
4. **`10 FF B0` may need a payload** — Go's `time.go` sends `10 FF B0 01 01`, our bare
   `10 FF B0` is silent on `V3.0.0_YC`. Re-probe with the payload
   (`getTimeFormatPsdk` in `protocol.js`) before declaring the command dead.

## Hardware verdicts — probed on the 6181 (firmware V3.0.0_YC, 2026-12-23)

Ran via `ble-web` "Verify PSDK probes" (reply capture + status check after each action;
log: `ble-web/session.log`). Baseline re-confirmed: the 11-getter sweep reproduced exactly
(9/11 answer; getSpeed and bare `10 FF B0` silent).

| Command | Reply / behaviour | Verdict |
|---|---|---|
| `10 FF 30 12` EMac | `98 52 11 00 28 E8` **repeated twice** (12 bytes = MAC×2, matches the doubled MAC field in `10 FF 70` all-info) | ✅ works |
| `10 FF 20 F9` ENN | `NN0000531` | ✅ works |
| `10 FF 85` EGetPaperTypeQ3 | `01` | ✅ works |
| `10 FF 81 10` EBackLineDot | status stays `00` (all clear) — paper retract not visually confirmed | ✅ accepted (but **no-op**, see below) |
| `1D 56 00` ECut | silent (no cutter on the A4 unit) | ⚠ no-op here |
| `10 FF 30 10` EVersion | silent | ❌ not on this firmware |
| `10 FF 30 11` EName | silent | ❌ not on this firmware (PeriPage-A6-firmware feature) |
| `10 FF 20 00` EGetKey, `10 FF 74` EGetCmd, `1F B2 10` EBTType, `10 FF 50 F0` temp/hum | silent | ❌ not on this firmware |
| `10 FF B0 01 01` (payload form) | silent | ❌ **mystery #4 settled: not a payload issue — `10 FF B0` simply does not exist on V3.0.0_YC** |

### ⚠ `10 FF 03` ELearnLabelGap faults the A4 6181 — do not re-run

Sending `10 FF 03` made the printer stop answering for ~10 s, then the device pushed an
**ASCII error: `45 52 33` = "ER3"**, followed by two `00` bytes (error cleared by itself).
"ER3" is a **newly observed error path** — the device pushes human-readable ASCII error
codes (`ERx`) asynchronously, distinct from the `FF nn` error replies in
`AiYinUploadErrorCode`. On the A4 sheet unit the label-gap calibration the command drives
has nothing to calibrate, so it faults and self-recovers. Treat `10 FF 03` as label-printer-only.

### `10 FF 81 n` EBackLineDot is a no-op on the 6181 (live 2026-12-29)

Retract was "accepted, not visually confirmed" on 2026-12-23. Follow-up 2026-12-29: after a
~50 cm feed dump, tried `10 FF 81 00/10/64/ff` (incl. repeated) and `1F 11 00/10/50` — **no
reply, paper did not move**. So `10 FF 81` retract is **not functional on this unit**.

**The FICHERO_6181 does have a working rewind**, but it is not this command: it is the
ESC/POS **ESC K `1B 4B <dots>`** (~8 dots/mm), wrapped in the session envelope
(`00x12 → 10 FF FE 01 → 1B 4B n → 10 FF FE 45`). Hardware-verified 2026-12-29 (255 dots ≈
32 mm rewound; 500/300/600 mm rewinds all worked) — see `PROTOCOL-6181.md` § "Reverse feed —
`1B 4B <dots>`". Over-rewind recovers by feeding forward with `1B 4A <dots>`.

## Closest A4 relatives in the community (for further cross-audits)

- `M-Wham/m08f-printer` — M08F A4 (Phomemo/COLORWING/AIMO), USB `0483:5740`. The USB path
  speaks plain ESC/POS: `1B 40` init, GS v 0 raster with the same header layout as ours,
  `1D 56` cut, density via `GS ( K`. Useful as cross-transport corroboration of the raster
  path, not as a `10 FF` BLE reference.
- `xecaz/phomemo` — QUIN/Phomemo TP88, "M08F-class A4 unit, 203 dpi, 1728-dot head".
  Candidate for a full audit if we want the A4 community view of the `10 FF` family.

## Open items

- Probe the remaining PSDK getters on the 6181: `10 FF 33 00` getDeviceInfo, `10 FF 31 01/03`
  WiFi status/name, `10 FF 35 xx` NFC getters, `10 FF 05` gapSensor.
- Probe the ESC/POS-side actions: `1B 40` init, `1B 64 n` feed lines, `1B 61 n` align,
  `1D 56 42 01` feed+cut, `1F 60 02 02` changeSpeedA.
- Print-path probes: direct ASCII text (enable + text bytes) and the `1F 00` compressed
  framing (zlib minus first 2 bytes).
- Deliberate (stateful, only with eyes on the printer): `10 FF BD 02` enableGray,
  `10 FF 14 02` setTime (payload encoding unverified — do not guess).
