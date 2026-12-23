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

## Closest A4 relatives in the community (for further cross-audits)

- `M-Wham/m08f-printer` — M08F A4 (Phomemo/COLORWING/AIMO), USB `0483:5740`. The USB path
  speaks plain ESC/POS: `1B 40` init, GS v 0 raster with the same header layout as ours,
  `1D 56` cut, density via `GS ( K`. Useful as cross-transport corroboration of the raster
  path, not as a `10 FF` BLE reference.
- `xecaz/phomemo` — QUIN/Phomemo TP88, "M08F-class A4 unit, 203 dpi, 1728-dot head".
  Candidate for a full audit if we want the A4 community view of the `10 FF` family.

## Open items

- Probe `10 FF 81`, `10 FF 03`, `1D 56 00`, `10 FF 30 10/11/12` on the 6181 (`ble-web`
  raw-hex sender or a new verify batch).
- Re-probe `10 FF B0 01 01` vs bare `10 FF B0`.
- Check whether `1F 60 02 02` (vendor speed path) works on the 6181 where `10 FF C0` is
  smali-derived.
