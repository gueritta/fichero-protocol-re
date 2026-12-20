# PROTOCOL — BLE transport & image framing (shared by 6181 and 4777)

Status of every item below: **[seen]** = read directly from vendor smali in `com.lj.fichero`
(`apktool` decode of `classes.dex` + `classes2.dex`). Nothing here is guessed.

Sources:
- `smali_classes2/Z9/f.smali` — BLE connection/characteristic manager (fastble wrapper)
- `smali_classes2/Z9/a.smali` — `BleScanAndConnectCallback`: characteristic discovery
- `smali/com/clj/fastble/BleManager.smali`, `.../BleConnector.smali`, `.../SplitWriter.smali`
- `smali_classes2/com/luckprinter/sdk_new/device/normal/base/PrinterImageProcessor.smali`
- `smali/C5/C.smali` — JZLib wrapper ("compressForPrint")

---

## 1. GATT profile — **[seen]**

**Service**
- `0000ff00-0000-1000-8000-00805f9b34fb` (matched with `startsWith("0000ff00")` on
  `BluetoothGattService.getUuid().toString()`).

**Characteristics** (discovered by *property*, then matched by UUID prefix):
| Role | UUID prefix | Property bit used | Field |
|---|---|---|---|
| Write (commands, pixel data) | **`0000ff02`** in practice — the string `0000ff02` does NOT appear in the dex; the code takes *whichever* characteristic in `FF00` has the WRITE property | `0x4` (WRITE) | `Z9/f;->m` |
| Notify (device → host, primary) | **`0000ff01`** | `0x10` (NOTIFY) | `Z9/f;->n` |
| Notify (device → host, secondary) | **`0000ff03`** | `0x10` (NOTIFY) | `Z9/f;->o` |

Connection is considered ready only when **service `l` + m + n + o are all non-null**
(`Z9/f.smali` around lines 120–135).

**Notify enable** — both notify chars are enabled via fastble `BleManager.notify(...)`:
- `ff01` → enabled, wait up to **5 000 ms** (`0x1388` ms latch)
- `ff03` → enabled, wait up to **15 000 ms** (`0x3a98` ms latch)

So a client must subscribe to **both** FF01 and FF03 (CCCD = `01 00`), and FF01 is the
primary response channel.

**No vendor/service UUID beyond `FF00`.** No `E7810A71-…` string anywhere in the dex —
that UUID (seen in community repos) is NOT used by this app/SDK path.

---

## 2. Write semantics — **[seen]**

`Z9/f` calls fastble:

```
BleManager.write(bleDevice, serviceUuid, charUuid /* ff02 */, data,
                 /*p5=*/true, /*p6=*/true, /*interval=*/0, BleWriteCallback)
```

- fastble `BleManager.write` 8-arg: `(dev, svc, chr, data, boolean bigData, boolean sendNextWhenLastSuccess, long intervalMs, cb)`
  - `bigData = true` → if `data.length > splitWriteNum` → **SplitWriter.splitWrite**
  - `sendNextWhenLastSuccess = true` → next chunk is sent **only after the previous write callback succeeds**
    (i.e. paced by the GATT write response, not by a timer)
  - `intervalMs = 0` → no fixed delay between chunks

- **`splitWriteNum` default = 20 bytes** (`0x14`, `BleManager.smali` line ~106 —
  fastble's field default).

- **Write type**: neither `BleManager.write` nor `BleConnector.writeCharacteristic` calls
  `setWriteType()`, so the Android default applies — **WRITE_TYPE_DEFAULT = write with response**.
  → The printer answers each 20-byte chunk; that response drives pacing.

**⇒ Effective transmission rule: 20-byte chunks, write-with-response, next chunk after
the previous GATT write completes, zero fixed inter-chunk delay.**

The community "100-byte chunks / 40 ms" pacing figure is **NOT** in this vendor path. It is
likely an artifact of a different implementation/MTU assumption. `splitWriteNum` may be
raised at runtime by `BleManager.setSplitWriteNum(int)` (`BleManager` line ~2224) — this SDK
does not expose that call; the effective value is 20.

---

## 3. Image payload framing (compressed print blocks) — **[seen]**

Entry: `PrinterImageProcessor.getBitmapByteArrayCompress(Bitmap, compressWay, isNewCommand)`.

Pipeline:
1. `Bitmap.getWidth/getHeight`; row stride in bytes `v7 = ceil(width/8)`.
2. Build `byte[10]` header.
3. Encode the bitmap 1-bit-per-pixel into `rowBytes * height` array (`v14`), **bit order: MSB-first
   within each byte** (loop `v10` over stride, inner loop `v2` 0..7 with `Color.red/green/blue/…`).
4. Compress the whole raster array:
   - `compressWay == 1` → `com.print.libnative.Compress.codeLihu(byte[])` (native `libPrinterNative.so`)
   - `compressWay == 0` (default) → `C5.C.a(byte[])` = **JZLib deflate, level 6, windowBits 12**
     ("JZLibUtil compressForPrint")
   - other → `Compress.codeESC` / `codeCPCL` / `codeTSPL` (native terminal-command compressors)
5. `arraycopy` compressed bytes into `header(10) + [4-byte length] + payload`:
   - `intToByteArray4LowToHeight(len)` when `compressWay == 2` → little-endian length
   - `intToByteArray4(len)` otherwise → big-endian 4-byte length
   - final buffer = **10-byte header + compressed stream** (header includes the 4-byte length at [6..9]
     in the non-newCommand path; `p0 = 10` is the offset where the compressed stream starts).

**10-byte header layout** — derived from the index assignments in smali
(indices: `[0]=v2=0`, `[1]=v5=1`, `[2]=v17=2`, `[3]=v1=3`, `[4]=v3=4`, `[5]=v13=5`,
`[6..9]` = the 4-byte length, see `:goto_2` block):

```
offset  size  value
  0      1     0x1F            (magic A, "new command"/compressWay!=2)
  1      1     0x10            (magic B)
  2      1     rowBytes>>8     (big-endian;  rowBytes = ceil(width/8))      [goto_2 branch]
  3      1     rowBytes&0xFF
  4      1     height>>8       (big-endian;  height = bitmap height rows)
  5      1     height&0xFF
  6..9   4     compressed payload length (big-endian)                      (header[6..9])
 10..    n     zlib (deflate) stream of the 1bpp raster
```

- **Alternate header** when `compressWay == 2` (`v8 = true`): magic becomes **`0x1D 0xFE`**
  and the two 16-bit fields are stored **little-endian** (`rem` first, then `div`):
  `[2]=rowBytes&0xFF, [3]=rowBytes>>8, [4]=height&0xFF, [5]=height>>8`.
- The `0x1F 0x10` path is the default (compressWay 0/1) — the one relevant to 6181/4777.

**Bit order within each raster byte** — MSB first (bit 7 = leftmost pixel). White/black selection
via the per-pixel `Color.red/green/blue` luminance test in the same method (`getBitmapByteArrayCompress`
& `ditherFloydSteinberg` for the dithered variants).

---

## 4. What this closes / what's left

| Item | Status |
|---|---|
| GATT service UUID `FF00` | ✅ **[seen]** |
| Write char `FF02` (property-discovered) | ✅ **[seen]** |
| Notify chars `FF01`, `FF03` + notify order/latch times | ✅ **[seen]** |
| Chunking = 20 B, write-with-response, callback-paced, 0 delay | ✅ **[seen]** |
| Image framing `1F 10` header + 4-byte length + JZLib deflate | ✅ **[seen]** |
| Alternate `1D FE` header for compressWay=2 | ✅ **[seen]** |
| Actual `compressWay` value used by 6181 / 4777 at runtime | ✅ **[seen]** both stay at default **0** (neither `Fichero6181` nor `CRAFTS_CO_4777` / `LuckP_D1` / `AiYinA4Device` calls `setCompressWay`; only newer models like MT40/MT50/T210, APL86, DP_* do) |
| ⇒ header path for both devices | ✅ **`1F 10` big-endian** + JZLib deflate (`C5.C.a`), *not* the `1D FE` variant |
| `libPrinterNative.so` model list (contains `LuckP_D1S`, `L12`, etc.) | ✅ **[seen]** (strings) |

## 5. Model table found in `libPrinterNative.so` (strings) — **[seen]**

One long comma-separated native model list contains (excerpt):
`T80, FlashToy, mysave, PR40, Y486BT, Y428BT, Y50, L13, ZP202, ZP301, F2_, L3, PPL3H,
IJOY PRINTER, D810, Y813BT, YP30, C80, A318BT, Y318BT, Q318ABT, QR380A, RH-40BT, Y8Pro,
RW401AP, P44S, Y486AP, L12, KodakLabel, LabelPrinter, P15, LuckP_D1S, P80, LTK-380,
I-P-01, A80, ITP04, A50, Y3, Y2, L50, D2, YP11, ZP201, P11, F2_Pro, iShip, Y528BT, Y468 …`

`LuckP_D1S` is the native-side sibling of the 4777's `LuckP_D1` — consistent with the
4777 being a D1-family device. The native lib has **no BLE/GATT code** (only zlib/deflate,
`decompressionString`, and the `Compress_code*` entry points), so all UUIDs live in dex.
