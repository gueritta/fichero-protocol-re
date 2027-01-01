# FICHERO_6181 Printer API — Command Subset Dictionary

> Compiled 2026-12-29 from the recovered source tree (`recovered/final/`), the SDK decompile
> (`sources/luckprinter/sdk_new/`), the firmware audit (`sources/ref-aiyin-*.json`), and the
> hardware-verified notes (`ble-web`, `fichero-bridge/`). Every subset's **verification status**
> is tagged: ✅ = verified on hardware, 🧪 = swept/probed live but inconclusive, 🔬 = static
> (decompiled SDK / firmware disassembly only), ❌ = no reply observed on the 6181.

The printer is a 1-bit direct-thermal head (nominal **203 dpi**, 1648-dot / 216 mm width,
`FICHERO_6181` model). All commands are written to the BLE **`FF02`** write characteristic and
answered on **`FF01`** notify; flow control lives on **`FF03`** notify.

---

## 0. Transport / GATT layer

| Item | Value |
|---|---|
| Service UUID | `0000ff00-0000-1000-8000-00805f9b34fb` |
| Write char (`FF02` / DATA) | `0000ff02-0000-1000-8000-00805f9b34fb` |
| Notify char (`FF01` / replies+ack) | `0000ff01-0000-1000-8000-00805f9b34fb` |
| Notify char (`FF03` / credit+MTU) | `0000ff03-0000-1000-8000-00805f9b34fb` |
| Default MTU | 20 bytes (grows after `02 lo hi` MTU announcement, e.g. `02 B9 00` → 185) |
| Chunk size | `min(mtu − 3, 180)` bytes per packet |
| Credit frames | `01 xx` → credit += xx · `02 lo hi` → MTU = lo \| (hi<<8) |

> **UUID matching gotcha (✅ fixed):** the full UUID *ends* in `…34fb`, so the notify
> characteristics must be matched on the **embedded** short form (`ff01`/`ff03` contain),
> never `endsWith("ff01")`. This was the bug that made the native WebView path never receive
> credit/acks. (`BleBridge.kt`, `webBleTransport.ts` commit `dc2fbee`.)
>
> **Vendor PSDK confirms the same profile (2027-01-01):** `ibridge.framework` (iOS) enumerates
> FF00/FF01/FF02/FF03 and the Android `com.printer.psdk…ConnectionImplBle` hard-codes service
> `0000FF00…` with chars `0000FF02` (write) / `0000FF01` (notify). Its wakeup payload is
> `00` × **1024** (our 12-zero prefix is enough). See
> `sessions/BEEPRT-AIYIN-SDK-240223-AUDIT-2027-01-01.md`.

---

## 1. Job choreography (the print sequence, ✅ hardware-verified)

Ordered sequence used for every print job (source: `webBleTransport.ts` `printPages`,
`bridge.py` `print_pages`, `Fichero6181.java` `printOnce`):

| # | Command | Hex | Purpose |
|---|---|---|---|
| 1 | Wakeup | `00` × 12 | 12 zero bytes to wake the head |
| 2 | Enable | `10 FF FE 01` | enter print mode |
| 3 | Paper type | `10 FF 10 03 01` | select media (1 = label) |
| 4 | *(optional)* density | `10 FF 10 00 <d>` | set burn level 0–5 (bridge only) |
| 5 | Raster | `1D 76 30 00 wL wH hL hH <bitmap>` | GS v 0 bit-image block, credit-gated |
| 6 | Feed | `1B 4A 50` | ESC J 80 (feed/cut to label gap) |
| 7 | Stop | `10 FF FE 45` | end job → expect `0xAA` / `OK` ack |

**Paper type values** (`10 FF 10 03 <n>`, from `Fichero6181.java`):
| n | Meaning |
|---|---|
| 1 | label (default in Studio) |
| 2 | tag |
| 3 | folder |
| 4 | tattoo |

> ✅ **Live sweep 2026-12-29 (`sessions/RE-RUN-2026-12-29-tier12.md`, tiers 1–2, zero paper):**
> `10 FF 10 03 nn` accepted (silent, latched) for `00, 01, 02, 03, 04, 06`; `05` is accepted
> but read-back reports `04` (aliased); `07..0F` and `FF` answer ASCII `ER` (`45 52`) and the
> media type is unchanged. Read-back is `10 FF 85` → one byte = current type (`01` baseline).
> New valid code beyond 1–4: **`06`**. `1F 80 01 <p2>` (base-class `doSetPaperType`) is a
> **no-op** on the 6181 (all values silent, read-back unchanged).

**Stop ack matching** (`completionOk` / `Printer.stop_ack`, ✅ refined): success = a frame whose
first byte is `0xAA`, or the ASCII text `OK`. Must **tolerate interleaved `FB xx` status frames**
(live capture: `fb 00 aa fb 02`). An `FF`-headed frame is an **error**, not success. The SDK
source of truth is `AiYinA4Device.stopPrintJobLuck.isFilter`.

---

## 2. GS v 0 raster block (✅)

`1D 76 30 00` header, then 16-bit little-endian `wBytes` and `height`, then the raw 1-bit
bitmap (`wBytes × height` bytes). **MSB-first rows, 1 = black dot.** `wBytes = ⌈width/8⌉`.

- `1D 76 30 00` = `GS v 0` (raster bit image, normal mode).
- Width-agnostic: `wBytes`/`height` travel in the header, so any head width works.
- The transport layer builds the header; `printPages` expects a bitmap *without* the header.
- 16-bit fields → max `wBytes ≤ 65535`, `height ≤ 65535`.

**Nominal 6181 geometry:** 1648 dots = 206 B/row (203 dpi, 216 mm). (Note: the Studio's
`MAX_WIDTH_DOTS` was later corrected to `210 mm × 203/25.4 ≈ 1678` — see `PRINT-SCALE-FIX.md`;
the *wire* default remains 1648.)

> 🚨 **HARD LIMIT — never send a raster wider than 1648 dots.** Live 2026-12-29: a **1678-dot**
> GS v 0 block (210 B/row) caused the printer to stop granting credit and then **lock up
> completely** — no reply to model/recovery/stop/feed, and the physical button, USB‑C power and
> lid sensor all dead. Same failure mode as the earlier 1702-dot incident. The real head is
> **1648 dots**; a 1648-dot stripe printed and acked `OK` cleanly. Always clamp `widthDots ≤ 1648`
> (see `MAX_SAFE_DOTS` in `probe_width_ink.py`). Recovery from the lockup is not documented
> (battery-drain / long-press only).

---

## 3. Identity / query commands (✅ hardware-verified, replied on `FF01`)

| Name | Hex | Reply | Used by |
|---|---|---|---|
| Model | `10 FF 20 F0` | ASCII `"FICHERO_6181"` | `readInfo`, `refresh` |
| Version | `10 FF 20 F1` | ASCII firmware string | `readInfo`, `refresh` |
| Serial | `10 FF 20 F2` | ASCII serial | `readInfo`, `refresh` |
| Battery | `10 FF 50 F1` | 2 bytes big-endian /100 (e.g. `00 5B` = 91%) | `readInfo`, `refresh` |
| Info (multi-field) | `10 FF 70` | `model\|ble-mac\|classic-mac\|version\|serial\|battery%\|?` (7th field) | `refresh_extended` |
| Shut-time | `10 FF 13` | 2 bytes BE minutes (e.g. `00 14` = 20) | `refresh_extended` |
| Density get | `10 FF 11` | `<d> 0F 00 FF` — first byte = register (0–5) | `refresh_extended` |

> **`10 FF 70` 7th field is NOT the density register** — it stays `20` through every density
> set (probe 2026-12-25). Its meaning is unknown; do not read it as density.

---

## 4. Density register (✅ probed live)

| Name | Hex | Range | Reply |
|---|---|---|---|
| Density set | `10 FF 10 00 <d>` | **0–5** accepted · 6–8 → `ER` | `OK` on success, `ER` on out-of-range |

Probed on hardware (`_probe_density.py`, 2026-12-25): register accepts **0..5**, rejects 6..8.
The SDK ctor (`Fichero6181`) declares `setMinDensity(0)/setMaxDensity(4)`. The Studio UI slider
is **1–10** and maps to the 0–5 register (`round(d*5/10)`) plus a 0–10 render threshold — a
known UI/register mismatch left as-is.

---

## 5. Speed & status commands (partially ❌ / 🧪)

| Name | Hex | Result on 6181 |
|---|---|---|
| Speed get | `10 FF 20 A0` | ❌ **no reply** on this firmware → speed stays `null` |
| Speed set | `10 FF C0 03` | ✅ **replies `00 ff`** (live 2026-12-29, `probe_gaps.py --group F`) |
| Status | `10 FF 40` | ✅ **answers** — single byte on `FF01` (~0.9 s): **`06` = idle / cover closed, `00` = cover open**. Re-pinned 2027-01-01 (5× idle → `06`×5; 5× cover-open → `06,06,06,00,00`, `sessions/BENCH-A-PSDK-LEFTOVERS-2027-01-01.md`). The 2026-12-29 "silent" reading is wrong; media-empty bits not decoded |

---

## 6. Mode / width / misc device commands (🧪 swept live, mostly no reply)

From `_probe_commands.py` — the full SDK surface never exercised live:

| Name | Hex | SDK source (`BaseNormalDevice`) | Live result |
|---|---|---|---|
| Info | `10 FF 70` | `printInfoLuck :742` | ✅ replied |
| Status | `10 FF 40` | `printerStatusLuck :770` | ✅ single byte: `06` idle / `00` cover-open (re-pinned 2027-01-01, 5× each) |
| Density get | `10 FF 11` | `getDensityLuck :570` | ✅ replied |
| Shut-time | `10 FF 13` | `getShutTimeLuck :587` | ✅ replied |
| Speed get | `10 FF 20 A0` | `getSpeedLuck :591` | ❌ no reply |
| Density set | `10 FF 10 00 02` | `setDensityLuck :825` | ✅ `OK`/`ER` |
| Speed set | `10 FF C0 03` | `setSpeedLuck :911` | ✅ replies `00 ff` (live 2026-12-29) |
| Mode | `10 FF 30 27 nn` | `setPrinterMode :899` — `27` = fixed sub-selector, `nn` = value (unrecovered) | ❌ **no reply, nn 0..15 all silent** (live 2026-12-29) |
| Width set | `10 FF 15 lo hi` (LE) | `printerSetWidth :763` — **1648 = `70 06`** (⚠️ `68 06` = 1640, not 1648) | ❌ **no reply** (1616/1648/1678/1700 all silent) |
| Recovery | `10 FF 04` | `setRecoveryLuck :903` | ✅ replies `OK` (live 2026-12-29) |
| Mark first | `1B BB CC` | `setMarkPrintFirst :856` | ❌ no reply |
| Mark notlast | `1B BB BB` | `setMarkPrintNotLast :861` | ❌ no reply |
| Mark last | `1B BB AA` | `setMarkPrintLast :866` | ❌ no reply |
| Feed | `1B 4A 50` | `printLineDotsLuck` (known-good) | ✅ |
| Rewind | `1B 4B <dots>` | ESC/POS ESC K (not in SDK smali; found by probe) | ✅ retract `<dots>` dots, ~8 dots/mm — envelope REQUIRED (`00x12 → 10 FF FE 01 → 1B 4B n → 10 FF FE 45`). Live 2026-12-29: 255 dots ≈ 32 mm rewound; 500/300/600 mm all worked |
| Rewind (no-op) | `10 FF 81 <n>` / `1F 11 <n>` | `EBackLineDot` / `adjustPositionAuto` | ❌ no effect on the 6181 (no reply, paper does not move) |
| Model | `10 FF 20 F0` | `printerModelLuck` (known-good) | ✅ |
| OpenScreenArg | `10 FF 60 00` / `10 FF 60 01` | (PSDK leftover — screen off / screen on) | ❌ **no reply** (live 2027-01-01, health ALIVE after) |
| ENfcPaper | `10 FF 35 12` | (PSDK leftover) | ❌ **no reply** (live 2026-12-29 + re-test 2027-01-01) |
| ENfcUID | `10 FF 35 21` | (PSDK leftover) | ❌ **no reply** (live 2026-12-29 + re-test 2027-01-01) |
| ENfcUsedLength | `10 FF 35 22` | (PSDK leftover) | ❌ **no reply** (live 2027-01-01) |
| ENfcRestLength | `10 FF 35 23` | (PSDK leftover) | ❌ **no reply** (live 2027-01-01) |
| BT-type GET | `1F B2 10` | (PSDK leftover — **read only**, never `1F B2 11` SET) | ❌ **no reply** (live 2026-12-29 + re-test 2027-01-01) |
| BT-MAC candidate | `10 FF 20 F3` | (thermoprint family candidate) | ❌ **no reply** — no MAC payload; `10 FF 70` stays the only MAC carrier (live 2027-01-01) |

> **Key finding:** `10 FF 15` (width set) answers **no reply** on the 6181, so the bridge
> **cannot learn** the head width from the printer — width is a per-request render parameter,
> not a device read.

---

## 7. Framed `FC FF` command family (🔬 static — SDK `H.d.a` / `BaseDevice.sendDataNew`)

These use a **different framing**: `FC FF <len BE16> <opcode> <payload> <xor>`, where the last
byte is the XOR of all preceding bytes. Only the **cover-open detection** sub-commands are
known; the rest of the `FC FF` family is OTA/platform (not in the normal print path).

| Name | Hex (framed) | SDK source | Live on 6181 |
|---|---|---|---|
| Cover-open get | `FC FF 00 01 13 11` | `getCoverOpenDetection :553` | ❌ no reply |
| Cover-open set 1 | `FC FF 00 02 13 01 13` | `setCoverOpenDetection :806` | ❌ no reply |
| Platform set | `FC FF 00 02 45 02 00 46` | `setPlatform :894` | ❌ no reply |
| Vendor 30-lane | `FC FF 00 02 30 10 21` / `30 11 20` / `30 12 23` | (vendor PSDK, not in Fichero dump) | ❌ no reply |

> **Live 2026-12-29:** the 6181 answers **none** of the framed `FC FF` family (cover-open,
> platform, vendor 30-lane) — same silence as width/mode. So the framed path is not a usable
> channel on this unit.

> **Length field = len(opcode+payload)**, XOR = XOR of all preceding bytes (whole-frame XOR = 0).
> ⚠️ Earlier drafts showed cover-open get as `…13 46` and set as `…00 01 13 01 47` — both wrong
> (bad length on set, bad XOR on both). The `_probe_commands.py` `_frame()` helper computes the
> XOR at runtime and is the authority; the platform row above is correct (XOR 0x46, whole-frame 0).

`H/d.java` `a()` (the framed read path) also decodes the reply: on `FC FF … FF EE` header it
returns a sub-byte code (0–6) — used for OTA/protocol status, not printing.

---

## 8. Firmware / OTA (🔬 static — `_probe_commands.py` + firmware audit)

Diagnostic challenge/reply located in the D11 Pro firmware disassembly (`0x010272c4`):

| Name | Hex | Response expression |
|---|---|---|
| Diagnostic challenge | `10 FF FF nn` | `(((nn>>4)\|(nn&15))<<4) \| ((nn>>4)&(nn&15))` |

✅ **Live-verified 2026-12-29** (`probes/probe_gaps.py --group F`): the 6181 answers the diagnostic
challenge exactly per the formula — `00→00`, `0f→f0`, `f0→f0`, `ff→ff`, `55→55`, `aa→aa`.
This is the **one** previously-static command that is now hardware-confirmed.

`LJOtaErrorCode` (OTA result codes, interface constants):

| code | meaning |
|---|---|
| 0 | `PROTOCOL_PARSE_ERROR` |
| 1 | `FILE_SIZE_ERROR` |
| 2 | `FILE_MD5_ERROR` |
| 3 | `SAME_MD5_ERROR` |
| 4 | `OTA_TIMEOUT_ERROR` |
| 5 | `SIGNATURE_ERROR` |
| 6 | `NOT_SUPPORT` |

`10 FF FE` dispatch (firmware): `FE` selects a handler consuming `01` (set job state) or `45`
(update deferred completion) — matching the enable/stop commands above.

---

## 9. Unsolicited reports decoded off the reply stream (✅ refined)

These arrive on `FF01` interleaved with replies mid-raster, and **must be stripped** before the
ack check or they corrupt it.

| Frame | Hex shape | Meaning | Source |
|---|---|---|---|
| Discarding data | `FF 10 a b c d` (6 bytes) | head threw incoming bytes away (buffer overrun); non-zero payload latches "discarding"; job must abort | `ble-web` + `AiYinA4Device` |
| Upload error | `FF nn` (2 bytes, n≠0) | **error code**, first set bit wins: `01→2`, `02→1`, `04→0`, `08→3`; `FF 00` is NOT an error | `AiYinUploadErrorCode` |
| Status frame | `FB xx` | 2-byte status interleaved around the ack (e.g. `fb 00 aa fb 02`) | live capture |
| Fault bitmask | `10 FF 40` reply | bitfield: `0x02` cover, `0x04` paper, `0x08` battery, `0x10`+`0x40` hot | `ble_transport.py` audit |

**Error-code mapping** (`AiYinUploadErrorCode.getUploadErrorCode` and `UploadErrorCode`):
`01→2 (overheat)`, `02→1 (cover)`, `04→0 (paper)`, `08→3 (battery)`. (Note the SDK also has a
`getUploadErrorCode` with a second mapping `FF 01→0, FF 02→1, FF 03/13→2, FF 04→3`, plus a
`ParsePrintErrorSensorReport` for 16-byte `FC FF 00 0A 45 FE` frames carrying paper/cover/
voltage/retract sensor readings.)

---

## 10. Head widths the SDK declares (✅ documented, `GET /head-widths`)

| Dots | B/row | Description / source class |
|---|---|---|
| 96 | 12 | aiyin D11s/D12, MPC15/MPC16 |
| 384 | 48 | 200-dpi receipt head: AiYin4777/B24, `BaseDevice.getPrintWidth` |
| 576 | 72 | 300-dpi receipt head (`BaseDevice.getPrintWidth`) |
| 640 | 80 | sheet label QR_386A |
| 800 | 100 | sheet label QR_Y480 |
| 864 | 108 | sheet labels D100/TB41/ITPP941/ITPP130B, `BaseLujiangNewSheetDevice` |
| 1616 | 202 | `A4DotSize.WIDTH_210_200DPI` |
| **1648** | **206** | `A4DotSize.WIDTH_216_200DPI` — **FICHERO_6181** / `AiYinA4Device` (default) |
| 2400 | 300 | `A4DotSize.WIDTH_210_300DPI` |
| 2496 | 312 | `A4DotSize.WIDTH_216_300DPI` |

`A4DotSize` heights (for completeness): 1108/1692/2160/3240/2300/3480/2768/4152 dots at
200/300 dpi × 148/279/297/355 mm.

---

## 11. Different-family / NOT implemented subset (flag only)

| Family | Commands | Status |
|---|---|---|
| CRAFTS&CO\|4777 | enable/stop **`10 FF FE 01` / `10 FF FE 45`** (AiYin pair, per `PROTOCOL-4777.md` — `CRAFTS_CO_4777 extends LuckP_D1` → `BaseNormalDevice`), compressed raster `1D FE …` / `1F 10 …` (zlib) | ⚠️ different SDK family; not the `F1 03/45` (Lujiang/DingDang) pair |
| Gap-stock (`10 FF 84 00` / `10 FF 84 02`) | D11s subclass — **but ✅ live 2026-12-29: the 6181 answers `OK` to both** (`sessions/RE-RUN-2026-12-29-tier12.md` 2.6/2.7); read-back `10 FF 85` → `02` after either | ⚠️ accepted, but feed/gap *effect* not yet exercised — tier 5 question |
| `1D 0C` (GS FF) | D11s `label_rows` tail | ⚠️ 6181 uses `1B 4A 50`, never `1D 0C` |

---

## 12. HTTP/bridge API surface (what the printer API is exposed *through*)

`fichero-bridge/bridge.py` endpoints (port 8096 default):

```
GET  /status          {"online","battery","model","paper","version","serial"}
GET  /api/printer     status + {"density","speed","shutTimeMin"}      (Studio)
GET  /health          {"ok": true}
GET  /head-widths     {"default":1648,"widths":{dots:description}}
POST /print           ?copies=N&bw=0|1&width=…&text=A|B      body=PDF
POST /print-pages     {"pages":[[b64_bitmap,wBytes,height],…],"copies":1,"density":0..5}
POST /api/cancel      feed + stop (best-effort abort)
```

The Studio's `printerClient.ts` is the single client that wraps both backends
(Web Bluetooth `webble` + HTTP `bridge`), selected by `detectTransport()`.

---

## Verification-status summary

- ✅ **Verified live:** model/version/serial/battery, info `10 FF 70`, shut-time `10 FF 13`,
  density get/set (0–5), the full job choreography (`wakeup/enable/paper-type/raster/feed/stop`),
  stop-ack `AA`/`OK` with `FB xx` interleaving, credit gating, MTU announce.
- ✅ **Status `10 FF 40` re-pinned (live 2027-01-01, `sessions/BENCH-A-PSDK-LEFTOVERS-2027-01-01.md`):**
  it **answers** — a single byte on `FF01` in ~0.9 s. 5× idle (cover closed) → `06` every time;
  5× cover-open → `06, 06, 06, 00, 00` (flips to `00` once the lid is actually open). So
  **`06` = idle/cover-closed, `00` = cover-open** — the reverse of the C1/C2 reading, and the
  2026-12-29 "silent" note is wrong. Only one byte, so a wide bitfield does not come from this
  getter; media-empty/battery/hot bits remain undecoded (look at `FB xx`/`ff xx` frames).
- ❌ **PSDK leftovers all silent (live 2027-01-01, tiers 1–2):** `10 FF 60 00`/`60 01`
  (OpenScreenArg), `10 FF 35 22` (ENfcUsedLength), `10 FF 35 23` (ENfcRestLength),
  `10 FF 20 F3` (BT-MAC candidate), plus the re-tests `10 FF 35 12`, `10 FF 35 21`, `1F B2 10`
  → **NO REPLY**, health `FICHERO_6181` ALIVE after each. The family is absent on `V3.0.0_YC`.
- ❌ **No reply on 6181** (live 2026-12-29): speed get `10 FF 20 A0`, width set `10 FF 15`
  (1616/1648/1678/1700 all silent), **mode `10 FF 30 27 nn` (nn 0..15 all silent)**,
  markers `1B BB CC/BB/AA`, **entire framed `FC FF` family** (cover-open, platform, vendor 30-lane).
- ❌ **PSDK "new command" getters all absent on `V3.0.0_YC`** (live 2026-12-29, tiers 1–2
  `sessions/RE-RUN-2026-12-29-tier12.md`): `10 FF 33 00`, `10 FF 31 01`, `10 FF 31 03`,
  `10 FF 35 21`, `10 FF 35 12`, `10 FF 50 F0`, `10 FF 20 00`, `10 FF 74`, `1F B2 10` → all
  NO-REPLY. `1F 80 01 <p2>` (generic paper type) → all NO-REPLY, no state change.
  `10 FF 85` (`EGetPaperTypeQ3`) is the one getter that answers: `01`.
- ✅ **Paper-type sweep (live 2026-12-29, zero paper):** `10 FF 10 03 nn` accepts
  `00/01/02/03/04/06` silently (read-back = value); `05` → accepted but read-back `04`;
  `07..0F` and `FF` → ASCII `ER`; `10 FF 84 00`/`02` → `OK` on the A4.
- ✅ **Newly live-verified 2026-12-29:** speed set `10 FF C0 03` → `00 ff`; recovery `10 FF 04`
  → `OK`; diagnostic `10 FF FF nn` → nibble transform exactly per formula.
- ✅ **Identity confirms no width field:** `10 FF 70` = `FICHERO_6181|<mac>|<mac>|V3.0.0_YC|<sn>|<batt>|20`
  and the individual queries — none carries a head-width value (battery 75–76% live, density reg `01`).
- 🔬 **Still static only:** OTA error codes (`LJOtaErrorCode`), the `27` operand meaning of the
  mode command (no reply so unfalsifiable), `FC FF` reply decode.
- ⚠️ **Not implemented / different family:** 4777 compressed raster, `1D 0C`.
  (Gap-stock `10 FF 84` moved out of this list — the 6181 answers `OK`, see §11.)

---

## 13. Probe tooling (re-run the open gaps on hardware)

Two companion scripts live in the workspace root. They need `bleak` (installed in
`~/fichero-venv` on the Mac). **On the Mac** they run from the Operit2 terminal *provided*
Operit2's Info.plist carries `NSBluetoothAlwaysUsageDescription` (patched 2026-12-29 — see
below); otherwise CoreBluetooth SIGABRTs the child process on TCC.

> **Mac TCC note (2026-12-29):** the shell is hosted by `Operit2.app`, which is therefore
> the TCC *responsible process*. Its Info.plist had no Bluetooth usage string → any
> `BleakScanner` call aborted with exit 134 (namespace TCC). Fixed by adding
> `NSBluetoothAlwaysUsageDescription` to `/Applications/Operit2.app/Contents/Info.plist`,
> re-signing `--force --deep -s - --entitlements <preserved>` and relaunching Operit2. A
> future Operit2 update overwrites the patch (re-apply). Verified working: scan sees
> `FICHERO_6181_BLE` at `AA4BF518-…`, connect MTU 500, model reply `FICHERO_6181`.

| Script | Paper | What it probes |
|---|---|---|
| `probe_psdk_leftovers.py` | **zero** | W2 / bench session A: the PSDK-leftover sweep in one BLE connection — `10 FF 60 00/01`, `10 FF 35 12/21/22/23`, `1F B2 10` (GET only), `10 FF 20 F3`, then `10 FF 40` ×5 idle + ×5 cover-open (operator cue, `--skip-cover` to omit). Hard-refuses `10 FF 03` / `1F B2 11` / `1F 90 01`; health `10 FF 20 F0` after **every** probe (1 retry after 3 s, then abort). Result 2027-01-01: all eight getters NO REPLY, `10 FF 40` answers `06`/`00`. |
| `probe_gaps.py` | **zero** | Re-attacks every 🔬/🧪/❌ gap: `--group A` mode `30 27 nn` brute-force (nn 0..15, OK vs ER), `B` width hypotheses 1616/1648/1678/1700, `C` status `10 FF 40` under 3 physical states, `D` vendor `FC FF 30 10/11/12`, `E` framed cover-open/platform, `F` speed/recovery/markers/diagnostic, `G` identity dump. Query/set only — no raster, no feed. |
| `probe_width_ink.py` | **~2 mm per width** | Prints ONE thin full-black stripe (`--rows` dots tall, default 16 ≈ 2 mm) and measures ink width with a ruler. **Hard-clamped to `MAX_SAFE_DOTS = 1648`** — any width >1648 is refused (exit 3) because it locks up the printer. `--dry-run` shows the exact bytes offline. |
| `probe_credit.py` | **zero** | The FF03 credit-flow-control probe (OPEN-QUESTIONS P0): subscribes FF01+FF03, timestamps every FF03 `01 NN` credit grant and `02 lo hi` MTU frame, and reports whether credit is pushed unsolicited or gated on an in-flight raster. No raster/feed. `--poke` sends `10 FF 40` + wakeup mid-watch to see if they provoke credit. |
| `probe_alive.py` | **zero** | Liveness/command check: sends the identity/query set (model, version, serial, battery, density, shuttime, info, speed-set, recovery, status) and reports per-command REPLY vs NO REPLY. Use it to tell "device wedged" from "notify subscription broken". |
| `probe_notify_diag.py` | **zero** | Notify diagnostics: prints FF01/FF03 characteristic properties, whether `start_notify` succeeds, and both write types for a model query — isolates a dead notify path. |
| `probe_credit_page.py` | **~8 mm** | The credit-gated **page** test: sends a 1648-dot × 64-row raster in 20 B chunks with the documented credit gate (wait `credit > 0`, keep 1 reserve, abort at 30 s), logging every FF03 frame. Result 2026-12-29: no stall — 660/660 chunks, 224 FF03 frames, min balance 1, acks `AA`. |
| `probe_panic.py` | **~12-25 mm** | Tests the panic/abort path: streams a real page, fires `STOP → wakeup → enable → STOP → model query` mid-stream (`--abort-after N`). Result 2026-12-29: commands accepted, printer answers again after ~2-3 s; ink cut near the abort point (operator "looks effective", not measured). **There is no cancel opcode** — STOP + session re-seat is the whole abort. |
| `probe_align.py` | **~4 mm** | Raster placement test: a 1648-dot row with 64 black dots at the LEFT, then at the RIGHT. Result 2026-12-29: ink landed **~2 mm in from each paper border** → the 1648-dot raster is **centred** on the ~210 mm paper (not left-anchored). Sub-paper-width rasters can't be guaranteed edge-to-edge; zero-pad needs 1678 (lock-up width). |

**Credit probe result (live 2026-12-29, awake 6181):** right after connect the FF03 channel
delivers `01 07` (credit **+7**) and `02 b9 00` (MTU **185** — the "0xB9" that was once misread
as a status latch; it is the MTU announce). Credit is granted unsolicited at connect, not gated
on an in-flight raster. The full identity/query set re-verified live: model/version/serial/
battery(90%)/density(01)/shuttime(20min)/info/speed-set(`00 ff`)/recovery(`OK`)/status(`00`) all
answer. A transient mid-window dropped the link (one run: `Service Discovery has not been
performed yet`) and commands came back NO REPLY until it recovered — that is the
blocked/recovering behaviour, **not** a protocol finding; don't report "device silent" as a
result.

Usage:
```
~/fichero-venv/bin/python probes/probe_gaps.py --group A
~/fichero-venv/bin/python probes/probe_width_ink.py --widths 1648 --rows 16
~/fichero-venv/bin/python probes/probe_credit.py --address AA4BF518-17EA-96E0-116C-9287F8B73C91 --seconds 25
~/fichero-venv/bin/python probes/probe_alive.py
```
