# PROTOCOL — Crafts&Co / Fichero A4 `FICHERO_6181` (AiYin family)

> Source of truth: **vendor `com.lj.fichero` APK, decompiled from `classes2.dex`** (jadx dropped the
> plain classes; smali recovered via apktool). Every byte below is marked **[seen]** (read directly from
> vendor smali) or **[inferred]** (community repo, cross-checked).

## Device identity & hierarchy (seen)

- App package: `com.lj.fichero`, SDK: `com.luckprinter.sdk_new` (LuckPrinter).

- `com.luckprinter.sdk_new.device.aiyin.Fichero6181` **extends** `AiYinA4Device`
  **extends** `normal.base.BaseA4Device` **extends** `BaseNormalDevice` **extends** `BaseDevice`.
- The 6181 is the **AiYin** family, pairing with aliases in the same package:
  `A40a`, `D82S`, `D83` (and `D12`/`D11s` for the small AiYin-family label printers).
- Constructor: `setMinDensity(0)`, `setMaxDensity(4)`, `setEndLineDot(0x50 /*80*/)`.

## Print geometry (seen)

| Field | Value | Source |
|---|---|---|
| DPI | 203 (= "200 dpi" tier) or 304 (= "300 dpi" tier) | `A4DotSize` |
| dpi multiplier | 8 (200) / 12 (300) dots/mm | `BaseDevice.getDpiMultiplier()` |
| Width 210 mm (A4) | **1616** dots @200dpi, 2400 @300dpi | `WIDTH_210_200DPI` |
| Width 216 mm (US letter) | **1648** dots @200dpi, 2496 @300dpi | `WIDTH_216_200DPI` |
| Height 297 mm | **2300** dots @200dpi, 3480 @300dpi | `HEIGHT_297_200DPI` |
| Height 279 mm (11") | 2160 @200dpi, 3240 @300dpi | `HEIGHT_279_200DPI` |
| Height 148 mm | 1108 / 1692 | `HEIGHT_148_*` |
| Height 355 mm | 2768 / 4152 | `HEIGHT_355_*` |

> **Correction to earlier note:** the 6181 is *not* a fixed-206-byte device. The `A4DotSize` table
> above lists the SDK's declared raster widths (1616 dots = the 210 mm A4 tier, 1648 = the 216 mm
> letter tier); these are **SDK declarations, not the physical head**.
>
> **Head width, hardware-settled 2026-12-29:** the real head is **1648 dots (206 B/row, 216 mm)**.
> A 1648-dot raster prints and acks `OK`; there is **no 210 mm head**. The `210 mm → 1678 dots`
> figure (from the earlier `PRINT-SCALE-FIX.md` revision) is what locks the printer up — see the
> HARD LIMIT box in § 2. `MAX_WIDTH_DOTS` must be 1648, and 1648 = 216 mm (not 210 mm). A raster
> wider than 1648 dots causes a lock-up, not a clean rejection.
>
> ⚠ **Raster placement is NOT a fixed 1:1 from the head's left edge (visual test 2026-12-29).**
> `probes/probe_align.py` printed a 1648-dot row with 64 black dots at the LEFT, then 64 at the
> RIGHT: on paper the ink landed **~2 mm in from each paper border** — i.e. the 1648-dot raster
> was **centred** on the ~210 mm paper ((1678−1648)/2 ≈ 15 dots ≈ 1.9 mm per side), not anchored
> left. Earlier full-black 1648-dot bands printed with the uninked strip on *one* side and then
> on the *other* with the paper NOT moved — so the placement is not stable between jobs (or the
> leftover ~4 mm is distributed differently run to run). Consequence: a sub-paper-width raster
> cannot be guaranteed edge-to-edge; zero-pad would need a raster as wide as the paper (1678)
> — which is the width that locks the printer up. `probes/probe_align.py`.

## Byte commands (seen from smali `array-data`)

`B3.c` is the BLE/transport dispatcher; `.e(cb, bytes)` = write-without-response, `.d(...)` = write-with-response.

### Enable / stop print job (AiYin pair)

```
enablePrinterLuck()  ->  10 FF FE 01        (array: 0x10 0xFF 0xFE 0x01)
stopPrintJobLuck()   ->  10 FF FE 45        (array: 0x10 0xFF 0xFE 0x45)
stopPrintJobLuckSimple() -> 10 FF FE 45

```

### Enable / stop print job — PER DEVICE CLASS (the rule, not the pair)

> **There is no single "Lujiang" enable pair.** The pair is chosen by *device class*, and
> getting it wrong is silent: the printer accepts the bytes, feeds paper, and never inks.
> This is the single most common bug in third-party drivers.

| Device class (family) | Enable | Stop | Evidence |
|---|---|---|---|
| `LuckP_D1X_` (D1/D1X, JinglePro D1) | `10 FF F1 03` | `10 FF F1 45` | `bxb100/rs-luck-jingle` `src/protocol/compiler.rs:42,56`; `lsongdev/luckjingle-d1-printer/printer.py` |
| `DP_L1S` (Crafts&Co 3128) | `10 FF F1 03` | `10 FF F1 45` | `ChiaraCannolee/thermal-pocket-printer-basic/print.py:480,506`; Reddit + BotBerg writeups |
| `DP_D1` | `10 FF F1 03` | `10 FF F1 45` | same community lineage as above |
| DingDang (Cintia dialect) | `10 FF F1 03` | `10 FF F1 45` | `tjorim/thermalprinter-ble`-adjacent dialect; also the `10 FF F1` family |
| `AiYin*` — incl. **`Fichero6181`** | `10 FF FE 01` | `10 FF FE 45` | `com.lj.fichero` smali `AiYinA4Device`; grep of 17.7k smali files finds **no** `F1 03` |
| `AiYin4777` | `10 FF FE 01` | `10 FF FE 45` | `com.lj.fichero` smali (4777 path) |
| `CRAFTS_CO_4777` | `10 FF FE 01` | `10 FF FE 45` | `com.lj.fichero` smali (4777 path) |

How to read this:

- **`10 FF F1 03 / 45` is NOT "Luck = F1, AiYin = FE" by vendor.** `10 FF F1 03` does
  **not** exist anywhere in `com.lj.fichero` (the AiYin/Fichero app); grep across the
  full 17.7k-file smali tree returns no match, and `AiYinA4Device` carries only
  `10 FF FE 01` / `10 FF FE 45`. So the F1 pair is the *other* lineage — the
  `LuckP_D1X_` / `DP_*` / DingDang lane — not a different word for the same thing.
- Conversely `10 FF FE 01` fails on DP-L1S / Crafts&Co 3128: that is exactly the
  "battery shows, paper feeds, zero ink" failure.
- **Diagnostic consequence:** a driver that hard-codes one pair is correct for every
  device in one row group and silently broken for every device in the other. Pick the
  pair from the reported model/firmware (`10 FF 20 F0` / `10 FF 20 F1`), not from a
  constant, or try both.
- `10 FF F1 45` == `stopPrintJob`. Both lineages use the same `0x45` stop suffix; only
  the class byte differs (`F1` vs `FE`).

Ack behaviour differs too: on the AiYin/6181 path the stop is answered by `AA` on FF01
(see the 2026-12-20 hardware record), and `AiYinA4Device$6.isFilter()` matches
`data[0] == 0xAA` or the string `"OK"`.

### Paper type - per subclass (both **[seen]** in SDK; cross-audited vs 0xMH D11s doc 2026-12-22)

```
6181 A4 (A40a subclass):
setA40aPaperTypeNoCallback(n) ->  10 FF 10 03 nn
    nn = 1  roll      (printOnce)
    nn = 2  tag/label (printTagOnce)
    nn = 3  fanfold   (printFolderOnce)
    nn = 4  tattoo    (printTattooOnce)

D11s (AiYinNormalDevice subclass):
setLabelPaper(n)             ->  10 FF 84 nn
    nn = 0  tag      (printTagOnce)
    nn = 2  normal   (printOnce)
```

Both opcodes exist in the SDK; which one applies follows the device subclass, not the brand.

### Generic paper type (base class, byte `1F 80`)

```
doSetPaperType(p1, p2) ->  1F 80 p1 p2     (array: 0x1F 0x80 xx yy)

```

### Printer → host notifications — `FB xx` (seen on the wire 2026-12-22, **not** in smali)

```
FB 00   idle / ready        (observed alternating with FB 02, ~1.5 s apart during a print)
FB 02   printing / busy     (hypothesis — value not yet correlated with a known state)
```
Arrives on the notify characteristic (FF03 in the ble-web log). **Not found in
`com.lj.fichero` smali** — this family is visible only on the wire. It is the only status
signal we have that works when `10 FF 40` is silent (see the 2026-12-22 run: `10 FF 40`
returned nothing, `FB` kept coming).

### Ack timing — `AA` can arrive late

`AA` on FF01 is the per-frame accept ack (see the 2026-12-20 record). It is **not always
prompt**: in the 2026-12-22 full-page run the driver's 15 s wait expired at 21:03:50 and
`AA` arrived at 21:03:51 (1 s late). A fixed 15 s timeout for a 380 KB frame is too tight —
wait on the write callback, or wait longer. Do not treat a timeout as a rejection.

### Wakeup / end-line feed (base class, `BaseNormalDevice`) — **[seen]**

```
printerWakeupLuck()      ->  00 00 00 00 00 00 00 00 00 00 00 00   (12 x 0x00)
printLineDotsLuck(n)     ->  1B 4A nn      (nn = dot count; 6181 end-line = 0x50 = 80)

```
`printLineDotsLuck` is called with `getEndLineDot()` at the end of a job.

### Transport frame (sendDataNew, base) - RE only, NEVER observed on the wire

```
header  FC FF          (array: 0xFC 0xFF)
length  u16 BE  (payload+1)
cmd + data + xorEndByte   (checksum = XOR of previous bytes)

```

> **Status: read from smali, NOT observed on any capture.** Every hardware-verified
> exchange in this file is raw command bytes written to `0xFF02` - `10 FF FE 01`,
> `1F 10 ...`, `1D 76 30 00 ...`, `1B 4A 50` - all went out unwrapped and the printer
> accepted them. No frame starting `FC FF` has ever been seen on FF01/FF02/FF03.
> Treat `sendDataNew` as a possibly-dead path (older transport, or firmware-gated).
> Do not implement it unless a capture shows it.
>
> **Update 2026-12-22 (Chiara DP-L1S audit):** `FC FF` also prefixes a bare 8-byte
> command — `setPlatform()` sends `FC FF 00 02 45 02 00 46` through the normal write path
> (array in `BaseNormalDevice.setPlatform`, **[seen]**). The `sendDataNew` envelope above
> remains unobserved; the platform-ID command itself is real.

## Print sequence (seen, `AiYinA4Device` / `BaseLujiangNormalDevice`)

For every job (roll/tag/fanfold/tattoo):

1. `setA40aPaperTypeNoCallback(n)` → `10 FF 10 03 nn`

2. `printerWakeupLuck()`

3. `enablePrinterLuck()` → `10 FF FE 01`

4. `sendBitmap(bitmap)` → rasterize + frame, streamed via `B3.c.e`

   **Frame format — BOTH are valid on the 6181 (settled 2026-12-22).** Two wire
   formats have each been hardware-verified end-to-end (see "Hardware verification"
   below); the `isCompress` flag does NOT select between them.

   ```
   A) compressed:   1F 10 | rowBytes u16 BE | height u16 BE | compLen u32 BE | zlib(level 6) bits
   B) uncompressed: 1D 76 30 00 | rowBytes u16 LE | height u16 LE | raw 1-bit data
   ```

   Format B is the GS v 0 family; byte order is LITTLE-endian for both u16 fields
   (`PrinterImageProcessor.getBitmapByteArray` writes rem-int then div-int, i.e. low
   byte first) and the payload is `rowBytes*height` bytes with no zlib and no length
   field. It is `1D 76 30 00` — note the extra `00` mode byte the smali writes, which
   is why the header is 8 bytes, not 7.

   A D11s hardware-verified reference confirms the `1D 76 30 mm xL xH yL yH` form.
   The earlier `fichero6181-uncompressed.xml` sent the header BIG-endian
   (`00 CA 00 08`) so geometry decoded as rowBytes=0xCA00 / height=0x0800 -> garbage
   -> no ink; the `1F 10` path is BIG-endian, the opposite. That malformed probe was
   the whole "uncompressed doesn't work" confusion — the LE variant
   (`fichero6181-uncompressed-LE.xml`) prints.
5. `printLineDotsLuck(getEndLineDot())` — end-of-job line feed = **80 dots** for the 6181

6. `stopPrintJobLuck(cb)` → `10 FF FE 45` (awaits filter-match ack)

## Flow control — credit protocol (seen, `Z9/f` + `Z9/d` + `Z9/a`)
The vendor image stream is **credit-gated**, not fire-and-forget. nRF Connect bypasses this,
which is why the 30-write full-page macro stalled after chunk 22.

- **Channel:** notify frames on the *same* notify characteristic the app registers `Z9/d` on
  (`Z9/f` calls `BleManager.notify(...)` with the notify callback `Z9/d`).

- **Grant frame:** exactly 2 bytes, `01 NN` → handler does `credit += NN & 0xFF` and logs
  `addCredit:%d, credit:%d`; anything else is ignored by this path.

- **Semaphore:** `Z9/f.r` = `AtomicInteger` credit, **starts at 0** at construct,
  `set(0)` on disconnect (`Z9/a` line ~672). No code path ever seeds it → the printer must
  send the first `01 NN` before any image byte can move.

- **Chunk cost:** `Z9/f.p = 0x14` (20 B). Each loop iteration takes `packCount = ceil(remaining/20)`
  packs, clamps it to `credit-1` when `credit > packCount` (`if-lt; add-int/lit8 -0x1`), so the
  sender **always keeps 1 credit in reserve**; the actual write length is
  `min(packCount*20, remaining)`. After the write: `credit -= packCount` (`neg-int; addAndGet`)
  and log `after send credit:%d`. Credits therefore count **packs of 20 B**, not bytes.

- **Wait / abort:** if `credit == 0` at loop top → log `waiting credit > 0...`, spin until
  `credit > 0` or `nanoTime - start > 0x6FC23AC00` (**30 000 ms**) → log
  `wait credit timeout...` and set the abort flag (`Z9/f.j`). Other abort strings:
  `session error !!!`, `writing abort !!!`, `write content end!`.

- **Per-write:** `BleManager.write(...)` + `CountDownLatch.await(10 000 ms)`; a write that
  never completes counts as an abort for that chunk.

- **Session guard:** `Z9/f.q` = session counter (`addAndGet(1)` on connect). A packet loop
  whose captured session id `!= q` logs `session error !!!` and bails.

### Consequences for a standalone driver (no vendor app)

1. Register the notify callback first (both CCCDs), and **wait for an `01 NN` grant** before
   the first image chunk — with credit 0 the vendor itself would spin for 30 s and abort.

2. Budget: `credits_needed = ceil(frame_bytes / 20)`; a 2300-row 1616-dot page (~486 B
   zlib) needs ~25 credits. If the printer only grants a bounded window (e.g. 20–24),
   the sender must stop and wait for the next `01 NN` instead of blasting 30 writes.

3. `FF 10 xx xx xx xx` (6 B, overrun report) is a separate signal: nonzero payload →
   `markDiscardingData()` for 60 s, and printer-status queries return
   `PrinterStatusData.isDiscarding = 1`; all-zero payload resets the state.

4. `01 03` (the reply seen on FF03 after `10 FF FE 01`) is **not** a credit grant — the grant
   frame is exactly `01 NN` and our observed bytes were `01 03`… which *does* match the shape.
   **Open point:** whether the connection's notify path is FF01, FF03, or both; the credit
   probe must record which UUID delivered `01 NN`.

## Density / speed (seen)

- `minDensity=0`, `maxDensity=4` (6181); base default `minSpeed=0`, `maxSpeed=8`.

- Gray levels default list `[4, 8, 16]`.

## Live probe 2026-12-29 — speed / recovery / diagnostic / mode / width / FC FF (zero paper)

Run from the Mac over bleak (`probe_gaps.py`); closes several "static only" statuses above:

| Command | Hex | Live result (6181, `V3.0.0_YC`) |
|---|---|---|
| Speed set | `10 FF C0 03` | ✅ replies `00 ff` (was 🔬 static) |
| Recovery | `10 FF 04` | ✅ replies `OK` (was 🔬 static) |
| Diagnostic | `10 FF FF nn` | ✅ replies the nibble transform exactly per firmware formula (`00→00`, `0f→f0`, `f0→f0`, `ff→ff`, `55→55`, `aa→aa`) |
| Mode | `10 FF 30 27 nn` (nn 0..15) | ❌ **all silent, no reply** |
| Width set | `10 FF 15 lo hi` (1616/1648/1678/1700) | ❌ **all silent, no reply** |
| `FC FF` family (cover-open get/set, platform, vendor 30-lane) | `FC FF 00 …` framed | ❌ **no reply** on all |

`10 FF 15` (width) and the `FC FF` framed path answer nothing → the bridge **cannot** read
head width from the printer (width is a per-request render parameter), and `FC FF` is not a
usable channel on this unit. The **one** previously-static command now hardware-confirmed is
the diagnostic `10 FF FF nn` nibble transform.

## Status vs inference

- `10 FF FE 01` / `10 FF FE 45` / `10 FF 10 03 nn` / `10 FF 84 nn` / `1F 80 xx yy`: **seen** (vendor smali).

- `FC FF` envelope: **RE only, never observed on the wire** - see the caveat at the
  transport-frame section. Not evidence.
- 1616/1648/2300 dot constants: **seen** (`A4DotSize`).

- "206 bytes/row" and "2360 rows/sheet": re-labeled — actual is 1648 dots (206 B) @ 200 dpi,
  height 2300 rows for 297 mm (2360 was an approximation / wrong tier).
- Back-feed "walk" command: **resolved 2026-12-22** — `printerPositionLuck()` is `1D 0C`, a 2-byte position command with no operand; there is **no** reverse-feed command in the 6181 SDK. See § "Smali re-read 2026-12-22".

## Hardware verification — 2026-12-20 ✅ (nRF Connect 4.29.1, phone)

Device `FICHERO_6181_BLE` @ `98:52:11:00:28:E8` (advert name is `FICHERO_6181_BLE`, not `FICHERO_6181`).
GATT: service `0xFF00` with `0xFF01` NOTIFY, `0xFF02` WRITE+WRITE_NO_RESPONSE, `0xFF03` NOTIFY.
Also present: unrelated Microchip/ISSC serial-profile service `49535343-fe7d-4ae5-8fa9-9fafd205e455`.

Job sent verbatim to `0xFF02` (each write = one dialog write, write-with-response):

| # | Command | Result |
|---|---|---|
| 1 | `10 FF 10 03 01` (paper: roll) | accepted |
| 2 | `00` ×12 (wakeup) | accepted |
| 3 | `10 FF FE 01` (enable) | **printer reply `01 03` on FF03** |
| 4 | `1F 10 00 CA 00 08 00 00 00 17 78 9C … 25 06` (33 B, one write) | **printed** — 8 rows × 202 B of `FF 00 FF 00…` came out as a comb stripe |
| 5 | `1B 4A 50` (feed 80 dots) | paper advanced |
| 6 | `10 FF FE 45` (stop) | **printer reply `AA` on FF01** |

⇒ End-to-end **verified**: header geometry (`rowBytes` u16 BE, `height` u16 BE, `compLen` u32 BE + zlib
level 6) decoded exactly; `0xAA` is the ack byte that `AiYinA4Device$6.isFilter()` looks for
(`data[0] == 0xAA` or string `"OK"`).

Notable deviations from the vendor path, both harmless here:

- the 33-byte frame was sent as **one write** (vendor `SplitWriter` chunks at 20 B / MTU 23);

- writes used **write-with-response** (the SDK uses write-without-response for the image stream, `B3.c.e`).

Notes: `nRF Connect` writes default to write-with-response — for a big raster, chunk at 20 B to be safe.
`FF03` reply `01 03` arrived after the enable command and stayed as the last value (no further FF03 traffic);
`FF01` only carried `AA` at the stop step. Both CCCDs must be enabled to see them.

## Panic / abort path (best-effort — no dedicated cancel opcode)

There is **no cancel/abort opcode** in the SDK surface: the smali has only `enablePrinterLuck`
(`10 FF FE 01`) and `stopPrintJobLuck` (`10 FF FE 45`); the vendor app's own "abort" is a
host-side flag (`Z9/f.j`) the printer never hears about. The abort is therefore the **stop**
command plus a session re-seat:

```
10 FF FE 45     STOP      — abort the job (the only command that ends printing)
00 x12          wakeup    — re-seat the session
10 FF FE 01     enable    — clean job state
10 FF FE 45     STOP      — close again (→ AA)
10 FF 20 F0     liveness  — model query → FICHERO_6181 proves responsive
```

**Host side:** the "print queue" is the app's own buffer — nothing on the printer to clear.
Drop pending rasters locally; the wire side only needs the above.

**Live test 2026-12-29 (`probe_panic.py`)** — a 1648×200-dot page (25 mm) streamed
credit-gated, abort fired mid-stream (chunk 1000/2061 ≈ half):
- commands accepted; the `STOP` does not add any feed (0 mm overhead);
- liveness right after the abort → **NO REPLY** for ~2-3 s, then **all 10 commands answer**
  (battery 83%) — the device settles back to a usable state;
- the ~half already streamed **looked cut short** (operator: "looks effective"), i.e. ink
  stops near the abort point — *observed, not measured to the mm*.

⇒ Use as a panic: it ends the job and returns the printer to an answerable state within a
few seconds. Caveat: the ink-cut point was not measured precisely, and whether stale raster
bytes can linger in the head is untested. Script: `probe_panic.py`.

## Actionable path (unchanged)

- The 6181 is an A4/letter **AiYin-family** document printer, best served by a CUPS driver
  (e.g. `JeanneD4RK/fichero-6181-cups-docker`) on arm64/amd64 Linux rather than a phone.

## Status query `10 FF 40` and the status byte (seen 2026-12-22; **silent on the 6181 live 2026-12-29**)
`BaseNormalDevice.printerStatusLuck(cb)` sends exactly `10 FF 40` (3 B) via `B3/c.e`
(ReadDataCallback with `hanyin/d` pswitch 5 → `lambda$printerStatusLuck$6`) and decodes
**reply byte[0] bitwise**. **Live note 2026-12-29:** on the 6181 firmware (`V3.0.0_YC`)
`10 FF 40` returns **nothing** (silent), so the bit table below is **smali-derived only** —
not a status channel that works on this unit:

| bit | field |
|---|---|
| 0 | isPrinting |
| 1 | isOpen (cover) |
| 2 | isLackPaper |
| 3 | isLackElec |
| 4 | isOverheat |
| 5 | isRecharge |
| 6 | (gate: error if bit6 or bit4 set) |

`PrinterHelper.getStatusBeforePrint` maps the status to a refuse-print code:
3 = lackElec, 0 = lackPaper, 1 = open, 2 = overheat, **7 = isDiscarding** (takes
priority over the rest).

Also seen: a **3-byte notification `02 B9 00` on FF03** (after re-enabling FF03
notifications). **Correction (2026-12-29, live):** `02 B9 00` is the **MTU announcement**
frame — `02 lo hi` = MTU = lo | (hi<<8) = `0x00B9` = **185** — *not* a status byte and
*not* a latch (see `PROTOCOL-TRANSPORT.md` § 2 and `PRINTER-COMMAND-DICTIONARY.md` § 0 for
the `02 lo hi` credit/MTU framing). The earlier reading of `0xB9` as
isPrinting|isLackElec|isOverheat|isRecharge was a misread of the MTU frame. There is no
`0xB9` "blocked latch"; the actual blocked state (from an over-width raster) is a full device
lock-up recovered only by a battery/watchdog reset (~40 min), not by any command.

## Hardware verification — 2026-12-22 ❌ (regression: same job, no ink)
Re-ran the **byte-exact 2026-12-20 job** (`fichero6181-single33.xml`, 17 writes, the
33-byte `1F 10` frame as ONE write):
paper `10 FF 10 03 01` → `00`×12 → enable `10 FF FE 01` → frame (1 write) → `1B 4A 50`
→ stop `10 FF FE 45`.
Result: **paper fed, no ink, no `AA` on FF01** (the vendor's `isFilter` for the bitmap
ack accepts `0xAA` or `"OK"`). FF03 stayed at `01 03`; no `AA` ever arrived.
Chunking is therefore **not** the cause — the identical single-write frame that printed
on 2026-12-20 now produces nothing.

Other failed probes the same day (all fed paper, no ink):

- `fichero6181-page.xml` / `-page-slow.xml` (2300-row `1F 10` zlib, chunked)

- `fichero6181-small.xml` (1616×8 comb, 46-byte frame, chunked)

- `fichero6181-uncompressed.xml` (98 writes, `1D 76 30` 1624-byte frame) — ran to
  frame 81 → feed → stop, no ink, no `AA`

## Hardware verification — 2026-12-22 ✅ (power-cycle cleared the state)

> **Superseded 2026-12-29:** the "`0xB9` latch" read below misidentified the MTU announcement
> frame `02 B9 00` (MTU = 185) as a status byte. There is no `0xB9` status latch; see the
> correction in § "Status query `10 FF 40`" above and `sessions/AUDIT-2026-12-29.md` § 1.4. The
> *practical* conclusion — that an over-width/blocked device is only recovered by a
> battery/watchdog reset, not by `10 FF 04` — stands and is re-confirmed by the 1678→1648
> lock-up of 2026-12-29. Historical observations below are kept verbatim.

After the failed probes above the printer was **power-cycled by the user**, then the
same job was re-sent from the nRF macro list: **ink printed** (8-row `FF 00` comb,
first ink since 2026-12-20). Nothing about the frame, chunking or command sequence
changed between the failed run and this one — the only difference is the restart.

Conclusion: the 12-22 failures were a **latch state**, not a frame-format problem.
Evidence chain:

- `10 FF 40` returned status `0xB9` = isPrinting=1, isLackElec=1, isOverheat=1,
  isRecharge=1.
- With that status the printer feeds paper but emits no dots and sends **no `AA`**
  ack for the bitmap; FF03 stays `01 03`.
- `10 FF 04` (`setRecoveryLuck`) and re-enabling notifications did not clear it.

- A power cycle clears it and the byte-identical job prints.

### Durable fix (operational rule, not a code change)

1. `10 FF 40` before every job (the SDK's `getStatusBeforePrint` does this).

2. Treat a status byte with **bit0 (isPrinting) set while no job is running**, or
   any of isLackElec / isOverheat set, as a **blocked device**: do not send the frame.
   Report it and tell the user to power-cycle the printer (~5 s off).
3. The D11s reference (`PROTOCOL` doc supplied 2026-12-22) puts **bit6 = overheated**
   and says `0x00` = ready; our smali decode puts bit4 = overheat and gates on bit4 or
   bit6. **Resolved by the smali re-read (§ "Smali re-read 2026-12-22" below):**
   `isOverheat = bit4 || bit6` and the two tables agree **bit-for-bit** — there is no
   disagreement. Treat a set overheat bit (4 or 6) as a blocker.
4. `10 FF 04` is **not** a sufficient reset; it was sent and the state persisted.
   The D11s doc calls it factory-reset/reset — unverified on the 6181 (see the cross-audit
   [COMMUNITY-0xMH-D11S-AUDIT.md](COMMUNITY-0xMH-D11S-AUDIT.md): the SDK name is
   `setRecoveryLuck`, "recovery command", not a proven factory reset).

### Post-restart status byte (confirmed 2026-12-22)
After the power cycle, `10 FF 40` → FF03 reads **`01 03`** — the 2-byte credit
grant (`01 nn`), the same frame seen right after the 2026-12-20 clean start.
So the healthy idle state is `01 03`, **not** a `02 xx xx` status push. The
earlier `02 B9 00` was a status *push* with 0xB9 set; the printer returns to
`01 03` when it has nothing to report.
Also: enabling FF03 notifications (the CCCD on FF03) is what makes the reply
visible; FF01 carries `00` in idle and the `AA` per-frame ack during a job.

### Uncompressed `1D 76 30` (LE) frame — hardware verified 2026-12-22 ✅
On the post-restart healthy printer, `fichero6181-uncompressed-LE.xml` ran:
`10 FF 10 03 01` paper -> 12x `00` -> `10 FF FE 01` enable -> **1624-byte `1D 76 30`
frame in 82 chunks of 20 B** (`1D 76 30 00 CA 00 08 00` header = rowBytes 202 LE,
height 8 LE) -> `1B 4A 50` feed -> `10 FF FE 45` stop.
Result: **FF01 = `AA`** (bitmap ack), FF02 last `10-FF-FE-45`, FF03
`01-03` -- i.e. the printer accepted the frame and printed.

So both frame formats are valid on the 6181:

| framing | header | endianness |
|---|---|---|
| `1F 10` + zlib | `1F 10` rowBytes height compLen | big-endian |
| `1D 76 30` raw | `1D 76 30 00` rowBytes height | little-endian |

The earlier `fichero6181-uncompressed.xml` (BE header) was malformed -- that was
the whole "uncompressed doesn't work" confusion. The `AA` ack only appears when
the printer is healthy: it is a reliable accept signal.

## Hardware verification — 2026-12-22 (model / firmware / battery read) ✅

`ble-web/` (connected `FICHERO_6181`, service `FF00`), over 127.0.0.1:8090.
All replies arrived as notifications on **FF03**; the log recorded each raw frame twice
(FF01 + FF03 both subscribed, same payload) — the timestamp is identical.

| Query | Reply (raw hex) | Decoded |
|---|---|---|
| `10 FF 20 F0` model | `46 49 43 48 45 52 4F 5F 36 31 38 31` | **`FICHERO_6181`** |
| `10 FF 20 F1` firmware | `56 33 2E 30 2E 30 5F 59 43` | **`V3.0.0_YC`** |
| `10 FF 50 F1` battery | `02 29` | status `02`, percent `0x29` = **41** |
| `10 FF 40` status | *(no reply)* | "No status reply (may be idle/blocked)" |

### What this settles

- **Model string confirmed by the device itself**: `FICHERO_6181`. The advertise name is
  `FICHERO_6181_BLE` (2026-12-20 note) but the *firmware* model string is the bare
  `FICHERO_6181`. The reporter uses this to pick the device class.
- **Firmware = `V3.0.0_YC`** — a `V`-prefixed version with a `_YC` vendor suffix, NOT the
  `D1_LJ20C_` prefix that would route the 4777 to the Lujiang `PPD1` path. So this 6181 is
  the plain `AiYin` lane, i.e. the `10 FF FE 01/45` pair, which is what it has always used.
- **Battery 41 %**, status byte `02`. Consistent with the `10 FF 50 F1` → `[status, percent]`
  format documented from the D11s lineage; the percent byte is direct (`0x29` = 41), no
  nibble swap.
- **`10 FF 40` returned nothing** — only a `00` notify at 20:59:45 before the driver gave
  up at 20:59:47. This is the idle state: no status frame at all, **not** the `02 B9 00`
  latch. So the printer is currently healthy and the latch is not set.

### The firmware-version query is what the class table needed

`OPEN-QUESTIONS.md` P0 step 1 said "record the gb2312 strings". Done: `FICHERO_6181` /
`V3.0.0_YC`. The per-device-class table in this file is now anchored on the device's own
model string, not only on smali class names — which is exactly the input the 4777
dual-mode `D1_LJ20C_` test needs.

### Print run 2026-12-22 — `FB xx` progress family (NEW, undocumented) ✅

Same connection, framing `1D 76 30` raw, 1616 dots wide, chunk 20, threshold 169.
Log timeline (ble-web, 21:03–21:04):

```
[21:03:32] notify FB 02
[21:03:34] stream done in 15547 ms          <- 202B x 1885 rows = 380778 B, 19039 chunks
[21:03:50] No AA ack within 15 s
[21:03:51] job sent
[21:03:51] notify AA
[21:03:51] notify FB 00
[21:03:52] notify FB 02
[21:04:19] job 202B x 1885 rows, framing=raw
[21:04:19] frame 380778 bytes (19039 chunks)
```

Then a continuous heartbeat at ~1.5 s intervals while printing:

```
[21:06:21] notify FB 00
[21:06:21] notify FB 02
[21:06:23] notify FB 00
[21:06:23] notify FB 02
... (repeats)
```

**`FB xx` is a 2-byte notification family never documented before this run.** It was not in
`PROTOCOL-6181.md`, `PROTOCOL-TRANSPORT.md` or `ble-web/protocol.js` (grep: 0 hits).
Observed values: `FB 00` and `FB 02`, alternating, ~1.5 s apart, starting right after the
`AA` accept ack and continuing for the whole print.

Working hypothesis (not confirmed): `FB 00` = idle/ready, `FB 02` = printing/busy. The
alternating pair reads like a polled state heartbeat. It's the closest thing to a
"still alive" signal we've seen — and it's **independent of `10 FF 40`**, which stayed
silent in the earlier probe. If that holds, `FB` is the cheap status channel the
community drivers were missing.

**What else this run settled:**
- **The 15 s `AA` timeout is too tight.** The driver logged `No AA ack within 15 s` at
  21:03:50, then `AA` arrived at 21:03:51 — **1 s late**. The ack is real; the wait window
  is just short for a 380 KB frame. Raise the wait or wait on the write callback instead.
- **Full-page transfer works at 20-byte chunks**: 380 778 B in 15 547 ms ≈ 24.5 KB/s.
  No credit stall observed — the FF03 credit protocol was never needed for this page
  (though that may be because it was never exercised).
- **`FB` started before the `AA` ack** (21:03:32, before the stream-done at 21:03:34), so
  the frame family is not gated on the ack.

### Self-test label printed — model/FW confirmed on paper ✅

The post-run print was the printer's **own info label** (photo 2026-12-22). It carries:

| Field | Value |
|---|---|
| `B/T` | `FICHERO_6181` |
| `F/W` | `V3.0.0_YC` |
| `S/N` | `D4132W3S2613109` |
| QR | Download APP / Not Connected / More information about FICHERO |

**This confirms both BLE query decodes on paper**: `10 FF 20 F0` → `FICHERO_6181` and
`10 FF 20 F1` → `V3.0.0_YC` are exactly what the firmware prints for itself. No encoding
artifact — the byte-level decode was correct.

The **serial** is new — never queried over BLE. `10 FF 70` (all-info, pipe-delimited
`BT_NAME|MAC_CLASSIC|MAC_BLE|FIRMWARE|SERIAL|BATTERY`) is the candidate command to read it.
Note: the SDK parser accepts 2/3/4/6/11 `|` fields and maps them by count, so the field
list is device/firmware dependent (6-field form: [0]=BT, [3]=FW, [4]=SN, [5]=battery).

## Smali re-read 2026-12-22 — five gaps closed (apktool tree, `com.luckprinter.sdk_new`)

Second pass over `/sdcard/Download/fichero-work/apktool` (`smali_classes2`), answering the
four open questions from the wire run plus one bonus.

### Serial number command — `10 FF 20 F2` **[seen]**
```
printerSNLuck(ResultCallback<String>)
  -> 10 FF 20 F2          (4 B: 0x10 -0x1 0x20 -0x0E)
```
Sibling of model `10 FF 20 F0` and firmware `10 FF 20 F1`. Reply is read with
`BaseDevice.byteToString` and trimmed, then `setSn(...)` — i.e. the label value
`D4132W3S2613109` should come back as a plain ASCII/GB2312 string. **Never sent to the 6181.**
`10 FF 70` (`printerInfoLuck`) is the pipe-delimited all-params command — a different, 3-byte
command; its reply is `split("\\|")` into `PrinterAllParamData` (2 fields when short).

### Reverse feed — `1B 4B <dots>` (ESC K) — the real rewind, **hardware-verified 2026-12-29**

```
1B 4B <dots>     ESC/POS ESC K — retract <dots> dots (~8 dots/mm @ 203 dpi; e.g. 1B 4B 28 = 5 mm)
```

In the session envelope: `00 x12 (wakeup) -> 10 FF FE 01 (enable) -> 1B 4B <dots> -> 10 FF FE 45 (stop)`.
Live-confirmed: `1B 4B ff` (255 dots ≈ 32 mm) visibly rewound; 500/300/600 mm rewinds
(16/10/19 × `1B 4B nn`) all worked; over-rewind recovers by feeding forward with
`1B 4A <dots>` (same envelope). `10 FF 81 nn` (EBackLineDot) and `1F 11 nn` are **no-ops** on
this unit. Scripts: `probes/probe_rewind.py`, `probes/probe_feedforward.py`.

### Reverse feed — `1D 0C`, and it is NOT a reverse feed **[seen]**
```
printerPositionLuck()  ->  1D 0C      (2 B: 0x1D 0x0C)
```
Called from the job-end paths (`BaseNormalDevice:3784`, `:4140`) right before
`adjustPositionAuto(0x50)` and `stopPrintJobLuck`. It is a single 2-byte position/feed
command, **not** a byte-count-taking reverse feed — the `nn` operand that the TiMini report
shows for `1F 11 11 nn` does not exist here.

What is actually called at job end on this device:
```
printerPositionLuck()          -> 1D 0C
adjustPositionAuto(0x50)       -> 1F 11 50  (auto-adjust label position, n=80)
printLineDotsLuck(0x50)        -> 1B 4A 50   (same opcode; overridden, delegates to super)
stopPrintJobLuck(cb)           -> 10 FF FE 45
```
So the "back-feed walk" line in § Open questions is resolved: **no reverse feed exists in the
6181 SDK** (smali). The **firmware** does implement one though — `1B 4B <dots>` (ESC K), found
by probe and hardware-verified 2026-12-29 (see the section above). `1F 11 nn` is
`adjustPositionAuto` (label auto-adjust) — confirmed in smali 2026-12-22 (Chiara DP-L1S
audit); TiMini's `1F 11 11 nn` was a mislabel of `1F 11` + param.

### `isOverheat` — bit 4, OR'd with bit 6 gate **[seen]**
`lambda$printerStatusLuck$6` reads `byte[0]` once and shifts out each bit:
```
bit0 -> isPrinting      bit3 -> isLackElec
bit1 -> isOpen          bit4 -> v6  (overheat)
bit2 -> isLackPaper     bit5 -> isRecharge
bit6 -> gate
if (bit6 == 1 || bit4 == 1) v0 = 1
setIsOverheat(v0)
```
So `isOverheat = bit4 || bit6` — the JS `!!(b & 0x10) || !!(b & 0x40)` in
`protocol.js:77` is **correct** and the "bit6 gate/overheat disagreement" note can be dropped.

### Status byte — full bit table **[seen]**

`printerStatusLuck` (`10 FF 40`), `lambda$printerStatusLuck$6` reads `byte[0]` once:

| bit | SDK field | 0xMH D11s label |
|---|---|---|
| 0 | isPrinting | printing |
| 1 | isOpen | cover open |
| 2 | isLackPaper | out of paper |
| 3 | isLackElec | low battery |
| 4 | overheat (alt) | overhead (alt) |
| 5 | isRecharge | charging |
| 6 | overheat | overheated |

`isOverheat = bit4 || bit6`. SDK table and the D11s doc agree bit-for-bit.

### Error reply — `FF nn` bitmask **[seen]**

`AiYinUploadErrorCode.getUploadErrorCode`: a 2-byte reply starting with `FF` is an error;
`nn` bits map to SDK error codes (bit0 → 2, bit1 → 1, bit2 → 0, bit3 → 3). 0xMH's D11s
hardware labels: bit0 overheat, bit1 cover open, bit2 out of paper, bit3 low battery.
On the 6181 treat any `FF nn` reply as an error; the per-bit labels are unverified here.

### Base-class command inventory — cross-audited vs the 0xMH D11s doc 2026-12-22 **[seen]**

All in `BaseNormalDevice`, inherited by both the 6181 and the D11s (hardware-tested on
D11s by 0xMH). Full claim-by-claim table:
[COMMUNITY-0xMH-D11S-AUDIT.md](COMMUNITY-0xMH-D11S-AUDIT.md).

| purpose | command | SDK method |
|---|---|---|
| model | `10 FF 20 F0` | printerModelLuck |
| firmware | `10 FF 20 F1` | printerVersionLuck |
| serial | `10 FF 20 F2` | printerSNLuck |
| boot version | `10 FF 20 EF` → **live 2026-12-29 (USB): `V1.00`** | getDeviceBoot |
| battery | `10 FF 50 F1` → reply `[status, percent]` | getBatteryLuck |
| status | `10 FF 40` | printerStatusLuck |
| get density | `10 FF 11` | getDensityLuck |
| set density | `10 FF 10 00 nn` | setDensityLuck |
| get shutdown | `10 FF 13` | getShutTimeLuck |
| set shutdown | `10 FF 12 HH LL` (BE minutes) | setShutTimeLuck |
| get speed | `10 FF 20 A0` | getSpeedLuck |
| set speed | `10 FF C0 nn` | setSpeedLuck |
| get time format | `10 FF B0` | getTimeFormat |
| get all (pipe-delimited) | `10 FF 70` | printerInfoLuck |
| recovery (NOT a proven factory reset) | `10 FF 04` | setRecoveryLuck |
| mark first / last / not-last | `1B BB CC` / `1B BB BB` / `1B BB AA` | setMarkPrintFirst / setMarkPrintLast / setMarkPrintNotLast |
| set print width | `10 FF 15 lo hi` (**LE**) | printerSetWidth |
| set printer mode | `10 FF 30 27 nn` | setPrinterMode |
| set heating level | `1F 70 01 nn` | setHeatingLevel |
| adjust label position | `1F 11 nn` | adjustPositionAuto |
| set platform ID | `FC FF 00 02 45 02 00 46` | setPlatform |

### Compression — `setCompress(false)` confirmed, no runtime flip **[seen]**
`AiYinA4Device.<init>` line 19: `const/4 v0, 0x0` → `invoke-virtual setCompress(Z)`. There is
no other `setCompress` call on the 6181 path. The Fichero app's "Compression: on" toggle in the
UI therefore does **not** route through `isCompress`; it almost certainly selects a
compression *way* (`setCompressWay`, a separate int field set by MT40/MT50/T210/BaseLujiangNewA4,
not by AiYinA4Device). The differential test (print with the toggle on/off, diff frames) is
still the only way to settle which framing the toggle actually picks.

### `FB xx` — not in the SDK at all **[negative]**
Zero `0xFB` constants anywhere under `com.luckprinter.sdk_new` (the only `0xfb` hits in the
APK are `PrinterEnum` ordinals for `D400_PRINTER`, plus unrelated zxing/mlkit/okhttp tables).
The only frame-type byte-discriminators the SDK has are `-0x56` (`0xAA`, the ack filter in
`AiYinA4Device$1/$6` and every other device's `isFilter`) and `isDiscardingDataReport`
(`FF 10 ..`, 6 bytes). So `FB 00` / `FB 02` are produced by the **firmware** and ignored by the
vendor app — the app has no handler and no filter for them. They stay a wire-only, host-side
discovery (hypothesis unchanged: `FB 00` idle, `FB 02` busy).

### Device class confirmed — `Fichero6181 extends AiYinA4Device` **[seen]**
`PrinterEnum.FICHERO_6181_PRINTER` → `const-class aiyin/Fichero6181`, name prefix
`FICHERO_6181`. Its `printOnce` is exactly:
```
setA40aPaperTypeNoCallback(1)
printerWakeupLuck()             -> 00 x12
enablePrinterLuck()             -> 10 FF FE 01
sendBitmapWaitOk(bmp, cb)       -> BaseNormalDevice.sendBitmap(...)
   (on success: no further call — the feed/stop come from the job path, see above)
```
Constructor: `setMinDensity(0)`, `setMaxDensity(4)`, `setEndLineDot(0x50)`.

**Consequence for `ble-web`:** the enable pair is `10 FF FE 01` / `10 FF FE 45` (as documented),
and a bare `1B 4A 50` feed without a preceding `enablePrinterLuck()` is not a path the app ever
takes — it sends `enable → bitmap → (ack) → position → 80-dot feed → stop`.

### Still open

(Open items live in `OPEN-QUESTIONS.md` — this is only the 6181-specific residue.)

- `10 0C` feed — claimed by the 0xMH D11s doc, **not in the SDK smali**; probe candidate.
- Gray raster `1D 47 59 gg` — named by TiMini-Print, not found in `com.lj.fichero` smali;
  unverified on the 6181. See [COMMUNITY-TIMINI-PRINT.md](COMMUNITY-TIMINI-PRINT.md).
- The `10 FF F1 03/45` pair is **not** an 6181 bug: it belongs to the `LuckP_D1X_`/DP_*/DingDang
  class (per-device-class table above); do NOT 'fix' the 6181 to F1.
- TiMini-Print paces BLE writes with a flat **50 ms** delay; ours is callback-paced 0 ms. Both
  work; a driver that does not await the write callback should use the 50 ms default.
