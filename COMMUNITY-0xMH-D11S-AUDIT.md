# Audit: 0xMH/fichero-printer (D11s) vs our 6181 findings

Date: 2026-12-22 · Repo audited: https://github.com/0xMH/fichero-printer (`docs/PROTOCOL.md`)
Basis: apktool smali dump of `com.luckprinter.sdk_new` + our hardware-verified PROTOCOL-6181.md

**Verdict: MATCH.** The D11s doc is a faithful, hardware-verified companion to our 6181 work.
Both devices share `BaseNormalDevice`; AiYin/D11s-specific commands live in `AiYinNormalDevice`,
our A4 commands in the A40a/A4 subclass — exactly the per-class rule our README already states.

## Claim-by-claim verification

| 0xMH claim | Verdict | SDK evidence (smali) |
|---|---|---|
| enable/stop per-class rule (AiYin `10 FF FE 01`/`FE 45`) | MATCH | `AiYinNormalDevice.enablePrinterLuck`/`stopPrintJobLuck` |
| `10 FF 20 F0` model | VERIFIED | `BaseNormalDevice.printerModelLuck` |
| `10 FF 20 F1` firmware | VERIFIED | `printerVersionLuck` |
| `10 FF 20 F2` serial | VERIFIED | `printerSNLuck` |
| `10 FF 20 EF` boot version | VERIFIED | `getDeviceBoot` |
| `10 FF 50 F1` battery → [status, percent] | VERIFIED | `getBatteryLuck`; `lambda$getBatteryLuck$7` reads byte1 as percent |
| `10 FF 40` status bitmask bits 0–6 | VERIFIED | `printerStatusLuck`; `lambda$printerStatusLuck$6`: b0 printing, b1 cover, b2 no paper, b3 low batt, b5 charging, overheat = b4‖b6 |
| error reply `FF nn` bits 0–3 | VERIFIED | `AiYinUploadErrorCode.getUploadErrorCode`: len==2, [0]==0xFF, bits → codes 2/1/0/3 |
| `10 FF 11` get density | VERIFIED | `getDensityLuck` |
| `10 FF 13` get shutdown time | VERIFIED | `getShutTimeLuck` |
| `10 FF 70` get-all, pipe-delimited | VERIFIED | `printerInfoLuck`; parser accepts 2/3/4/6/11 `\|` fields |
| `10 FF 10 00 nn` set density | VERIFIED | `setDensityLuck` (5-byte array) |
| `10 FF 84 nn` paper type | VERIFIED (D11s subclass) | `AiYinNormalDevice.setLabelPaper`; **6181 A4 uses `10 FF 10 03 nn`** (A40a subclass). Both in SDK — closes our P1 paper-type item, both were "right" |
| `10 FF 12 HH LL` set shutdown, BE | VERIFIED | `setShutTimeLuck`: hi = p1/0x100, lo = p1%0x100 |
| `10 FF C0 nn` speed | VERIFIED | `setSpeedLuck` (`const -0x40` = 0xC0) |
| `10 FF 04` "factory reset" | OPCODE VERIFIED, LABEL DOUBTFUL | `BaseNormalDevice.setRecoveryLuck`. Our hardware test: sent while 6181 stuck, did **not** clear state (PROTOCOL-6181.md §state-stuck). "Recovery command", not proven factory reset |
| print sequence density→paper→12×00→`FE 01`→raster→`1D 0C`→`FE 45` | MATCH | `AiYinNormalDevice.printOnce`: `setLabelPaper(2)`→`printerWakeupLuck` (**exactly 12×0x00**)→enable→`sendBitmap` (`1D 76 30` header, `PrinterImageProcessor`)→`1B 4A` feed→stop. Our hardware-verified 6181 sequence has identical shape (paper opcode per subclass) |
| `1D 0C`, `1B 4A nn` feeds | VERIFIED | `printerPositionLuck` = `1D 0C`; `printLineDotsLuck` = `1B 4A nn` |
| batch markers `1B BB CC/AA/BB` | VERIFIED | `setMarkPrintFirst`=CC, `setMarkPrintLast`=BB, `setMarkPrintNotLast`=AA |
| bootloader `10 FF E0 AA AA`→`10 FF FF [rand]`→`1B 10` frames, types 2/3/4/6/7 | MATCH | our PROTOCOL-BOOTLOADER.md. Wording differs: they say type 3 = "prepare erase", our smali read = flash-range select (flashSel+start/end). Same opcode; keep our no-fuzz warning |
| `10 0C` feed | NOT IN SDK | only `1D 0C`/`1B 4A` exist in our dump. Test on hardware before documenting |

## SDK commands absent from their doc

- `10 FF 20 A0` get speed (`getSpeedLuck`)
- `10 FF B0` get time format (`getTimeFormat`)
- `1F 80 p1 p2` generic paper type (`doSetPaperType`, base-class path, unused by AiYin print flow)

## Repo actions

- OPEN-QUESTIONS.md P1: close density (`10 FF 10 00 nn`/`10 FF 11`), speed (`10 FF C0 nn`/`10 FF 20 A0`),
  shutdown (`10 FF 12 HH LL` BE/`10 FF 13`), `1D 0C`, batch markers, paper type (per-subclass).
- PROTOCOL-6181.md: add `FF nn` error bitmask table and the b0–b6 status table (already implied by λ$6).
- Keep `10 FF 04` as `setRecoveryLuck`; do not copy 0xMH's "factory reset" label.
- `10 0C`: unverified candidate; probe on 6181 before writing into docs.
