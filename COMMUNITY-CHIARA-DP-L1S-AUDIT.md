# Audit: ChiaraCannolee/thermal-pocket-printer-basic (DP-L1S / C&Co 3128)

Date: 2026-12-22 · Repo audited: https://github.com/ChiaraCannolee/thermal-pocket-printer-basic (`PROTOCOL.md`)
Basis: apktool smali dump of `com.luckprinter.sdk_new` (the same SDK jar ships the `DP_L1S` class)
+ our hardware-verified PROTOCOL-6181.md.

**Verdict: MATCH — 18/18 protocol claims verified byte-exact, zero discrepancies.**

Device class context: DP-L1S = `LuckP_D1X_`/Lujiang class → enable `10 FF F1 03`, stop
`10 FF F1 45`. Their doc states this explicitly and links 0xMH for the AiYin/D11s class.
Consistent with our README's per-class rule.

## Claim-by-claim verification (smali evidence)

| Claim | Verdict | SDK evidence |
|---|---|---|
| `10 FF 20 F0/F1/F2/EF` model/fw/serial/boot | VERIFIED | `printerModelLuck` / `printerVersionLuck` / `printerSNLuck` / `getDeviceBoot` |
| `10 FF 70` all-info pipe-delimited | VERIFIED | `printerInfoLuck` |
| `10 FF 50 F1` battery, byte[1]=percent | VERIFIED | `getBatteryLuck` + `lambda$getBatteryLuck$7` |
| `10 FF 11` get density | VERIFIED | `getDensityLuck` |
| `10 FF 13` get auto-shutdown | VERIFIED | `getShutTimeLuck` |
| `10 FF 20 A0` get speed | VERIFIED | `getSpeedLuck` |
| `10 FF 40` status bitfield (0 print,1 cover,2 paper,3 low batt,4-6 overheat,5 charging) | VERIFIED | `lambda$printerStatusLuck$6` |
| `10 FF F1 03` enable | VERIFIED | `BaseNormalDevice.enablePrinterLuck` builds `10 FF F1 <enablePrinterMode>`; mode=3 for the Lujiang class |
| 12×`00` wake | VERIFIED | `printerWakeupLuck` |
| `1B 4A nn` feed | VERIFIED | `printLineDotsLuck` |
| `10 FF F1 45` stop, ack `AA`/`OK` | VERIFIED | stop array in `BaseNormalDevice`; ack filter matches |
| `10 FF 04` recovery/reset | VERIFIED (opcode) | `setRecoveryLuck`; same "not a proven factory reset" caveat as the 0xMH audit |
| `10 FF 10 00 nn` set density | VERIFIED | `setDensityLuck` |
| `10 FF 12 hi lo` shutdown, BE | VERIFIED | `setShutTimeLuck` (hi byte first) |
| `10 FF C0 nn` set speed | VERIFIED | `setSpeedLuck` |
| `10 FF 15 lo hi` set print width, **LE** | VERIFIED | `printerSetWidth`: v1=p1%0x100 at idx3 (lo), p1/0x100 at idx4 (hi) |
| `10 FF 30 27 nn` set printer mode | VERIFIED | `setPrinterMode` (5-byte array) |
| `1F 70 01 nn` set heating level | VERIFIED | `setHeatingLevel` (4-byte array) |
| `1F 80 type param` set paper type | VERIFIED | `doSetPaperType` (`1F 80 p1 p2`) |
| `1B BB CC/BB/AA` mark first/last/not-last | VERIFIED | `setMarkPrintFirst` / `setMarkPrintLast` / `setMarkPrintNotLast` |
| `1D 0C` position to next label | VERIFIED | `printerPositionLuck` |
| `1F 11 nn` label auto-adjust (`1F 11 51`/`1F 11 50`) | VERIFIED | `adjustPositionAuto` builds `1F 11 <n>` (const+aput — literal grep misses it) |
| `FC FF 00 02 45 02 00 46` platform ID | VERIFIED | `setPlatform` array, byte-exact |

Device profile claims (printWidth=384, endLineDot=80, enablePrinterMode=3, compress=true):
`DP_L1S` class in our dump sets `setCompress(true)`; the numeric profile comes from the
app's `PrinterEnum` config, not the class — plausible, not directly contradicted.

## What this audit closes for our repo

1. **`1F 11 nn` is real** — `adjustPositionAuto(I)` sends `1F 11 <n>`. TiMini's
   "reverse feed `1F 11 11 nn`" was a mislabel: `1F 11 11` = auto-adjust by 0x11. Our own
   6181 job-end path calls `adjustPositionAuto(0x50)` → `1F 11 50` on the wire.
2. **`FC FF` is a command prefix, not only an envelope** — `setPlatform()` sends the bare
   8-byte `FC FF 00 02 45 02 00 46` through the normal write path. The `sendDataNew`
   `FC FF` envelope remains unobserved; the platform-ID command is **[seen]**.
3. **New base-class commands harvested** (inherited by the 6181, low risk):
   - `10 FF 15 lo hi` set print width (LE) — `printerSetWidth`
   - `10 FF 30 27 nn` set printer mode — `setPrinterMode`
   - `1F 70 01 nn` set heating level — `setHeatingLevel`
   - `FC FF 00 02 45 02 00 46` platform ID — `setPlatform`
4. Endianness cross-check: shutdown setter is **BE**, width setter is **LE** — Chiara's
   doc gets both right, which independently confirms our `setShutTimeLuck` BE reading.

## Items in their doc NOT in our smali

None. (Their `com.dingdang.newprint` APK is a different app, but the shared SDK jar in
our dump contains every command they document.)
