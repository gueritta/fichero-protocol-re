# Cross-check — TiMini-Print (`smeinecke/TiMini-Print`)

Third-party open-source implementation of the LuckPrinter families, read 2026-12-22 as an
**independent cross-check** of our smali-derived specs. Source of truth remains the
`com.lj.fichero` smali; everything here is **[inferred/external]** unless noted.

Repo paths referenced:

```
timiniprint/data/printer_models.json             (144 mapped models)
timiniprint/data/printer_models_unsupported.json (165 not-yet-mapped models)
timiniprint/data/printer_profiles.json           (129 profiles)
timiniprint/protocol/families/luck/core.py       (job builder + dialect)
timiniprint/protocol/families/luck/normal_a4.py  (A4 recipes/variants)
timiniprint/protocol/bitmap.py                   (1f10 zlib raster builder)
timiniprint/protocol/steps.py                    (reply expectations)
timiniprint/printing/runtime/luck_normal.py      (capability probing)
timiniprint/printing/runtime/session.py, send.py (step execution)
timiniprint/devices/*, transport bluetooth/*     (BLE profiles)
```

## 1. The 6181 is a *known* unsupported model in TiMini-Print

`printer_models_unsupported.json` (index 100):

```json
{ "model_key": "unsupported_todo_luck_aiyin_a4_fichero_6181",
  "profile_key_prediction": "d82",
  "origin_app_packages": ["com.dingdang.newprint"],
  "detections": [ { "prefixes": ["FICHERO_6181"] } ] }
```

- Model prefix **`FICHERO_6181`** (matches our BLE advert name `FICHERO_6181_BLE`).
- Predicted profile **`d82`** — i.e. TiMini-Print places the 6181 in the **AiYin A4 `D82` family**
  (`D82_`, `D82S_`, `D83_`, `A10_` all map to `d82`). This agrees with our smali
  (`Fichero6181 extends AiYinA4Device`, aliases `A40a`, `D82S`, `D83`).
- The origin app they record is **`com.dingdang.newprint`** — *not* `com.lj.fichero`.
  That is the same sibling app that popped up on this phone; both appear to ship the same
  LuckPrinter SDK with different brand wrappers.
- No `d82` profile exists in their `printer_profiles.json` yet (129 profiles, none `d82`) —
  i.e. the 6181 is recognised but the profile is still "todo".

## 2. Luck normal-family job sequence (their `build_steps`)

Their canonical order for `LUCK_NORMAL` / `LUCK_NORMAL_A4` (only the `query_interleaved`
variants — `lujiang_normal*` — do request/response on each step):

```
[density]        10 FF 10 00 nn            (optional; request.density)
[status query]   10 FF 40                  (query_interleaved only, expects reply[0]==0)
[paper type]     1F 80 01 <paper_mode>     (stage before_enable OR after_wakeup)
enable           10 FF FE 01
wakeup           00 x 12
[paper type]     (above, if stage is after_wakeup)
[adjust before]  1F 11 <marker>
[mark first]     1B BB CC                  (page_marker_flow FIRST_MIDDLE_LAST)
bitmap           <encoded raster>
[position]       1D 0C                     (finish_action "position" — tag/circle)
| [line feed]    1B 4A <dots>              (finish_action "line_feed" — roll/tattoo)
[adjust after]   1F 11 <marker>
[mark last]      1B BB BB  / mark_not_last 1B BB AA
finalize         10 FF F1 45               (expect OK or 0xAA)
```

- **Enable/finalize pair** in their dialect is `10 FF F1 03` / `10 FF F1 45` — *not* our
  `10 FF FE 01` / `10 FF FE 45`. They ship a separate dialect (`LUCK_NORMAL_DIALECT`) and a
  QIRUI variant that switches enable to `10 FF F1 02`. We have **never** seen `10 FF F1 xx`
  in `com.lj.fichero` — it stays **[external / unconfirmed]** on the 6181. The 6181 smali
  and all our hardware runs use `10 FF FE 01/45`.
- **Paper type** `1F 80 01 <mode>` where modes are `16 plain / 32 tag / 33 circle / 48 folder /
  64 tattoo / 80 black-tag` — same command shape as our `1F 80 p1 p2`, and their modes line
  up with our `nn=1..4` for the A4 paper-type command (different scale: ours is a 1..4 index
  in `10 FF 10 03 nn`, theirs is a bit-field-ish 16/32/48/64).
- **Position / feed**: `1D 0C` after a tag page, `1B 4A nn` after roll. Our verified job
  uses `1B 4A 50` (80 dots) only — consistent with their `line_feed` for roll/tattoo.
- **End-line dots** for `LUCK_NORMAL`: 80 @200dpi / 120 @300dpi; A4 family: 144 @200pdi /
  216 @300dpi; Lujiang A4 variant: 96. Our 6181 smali gave `setEndLineDot(0x50 /*80*/)`.
- **Reverse feed** `1F 11 11 nn`, **adjust** `1F 11 nn` — not yet located in our smali
  (we only had `printerPositionLuck` guessed); now named commands to look for.
- **Page markers** `1B BB CC` first / `1B BB BB` last / `1B BB AA` not-last — a distinct
  protocol feature we have not re-checked in the fichero smali.

## 3. Raster encoding — they default to RAW, not zlib

`luck/core.py: LuckNormalBitmapEncoder`:

```
LUCK_NORMAL_RAW  -> 1D 76 30 00 | rowBytes LE | height LE | 1bpp rows   (GS v 0, LE)
LUCK_NORMAL_GRAY -> 1D 47 59 gg | rowBytes LE | height LE | 4bpp nibbles
LUCK_NORMAL_COMPRESSED -> 1f10 zlib raster (build_1f10_zlib_raster)
```

- Their `_encode_raw` is **exactly** the little-endian GS v 0 header we confirmed on
  hardware (`1D 76 30 00 CA 00 08 00` = rowBytes 202 LE, height 8 LE) — independent
  confirmation of the endianness fix from `e9bf4b5`.
- Their default `LUCK_NORMAL_A4` pipeline is `LUCK_NORMAL_RAW` (BW1), while their
  `printer_profiles.json` for the A4 profiles (`luck_lujiang_a4`, `luck_a40`, `luck_a42_luckp`)
  says `default_image_pipeline.encoding = "luck_normal_compressed"`. Both are supported;
  our hardware runs have used both and printed.
- **Gray path**: `1D 47 59 gg` (`GS G g`?) — new command shape, not in our 6181 notes.
- Their `1f10` zlib builder lives in `protocol/bitmap.py: build_1f10_zlib_raster` — worth a
  read to compare byte-for-byte with our `1F 10 …` frame (already matches: BE header,
  4-byte compLen, zlib level 6).

## 4. Reply expectations → confirms our status/ack reading

`protocol/steps.py`:

- `STATUS_ZERO` → `reply[0] == 0`  ← exactly what our `10 FF 40` query decodes (bit0..6).
  So the reference expects the **status reply to have byte0 == 0 in the healthy state** — our
  observation of `0xB9` was a non-zero (blocked) status, and the post-restart `01 03` is the
  credit grant, seen on FF03 not as a status reply.
- `OK_OR_AA` → reply starts with `OK` (nulls stripped) or `0xAA` — matches our `AA` ack on
  FF01 for the bitmap/finalize step.
- `OK` → starts with `OK`.
- Their session sends a `10 FF 40` status query **before enable** on `query_interleaved`
  variants, and expects a `0` reply. That's the same order our operational rule recommends
  (`10 FF 40` first → if blocked, refuse and power-cycle).

## 5. Capability probing / queries

`runtime/luck_normal.py`:

```
LUCK_MODEL_QUERY_PACKET   = 10 FF 20 F0     -> model string (gb2312)
LUCK_VERSION_QUERY_PACKET = 10 FF 20 F1     -> firmware string (gb2312)
```

and from the D11s doc (2026-12-22): `10 FF 20 F0` model, `10 FF 20 F1` fw, `10 FF 50 F1`
battery `[status,percent]`, `10 FF 70` all-info pipe-delimited, `10 FF 11` density. Their
encoder also has `10 FF 10 00 nn` for density (same as our `setDensity`), `1F 11 nn`
adjust, `1F 11 11 nn` reverse feed.

- We never sent `10 FF 20 F0/F1` to the 6181 — **new probes** to consider (model string
  will confirm the `FICHERO_6181` / `D82` identity on the wire).
- `supports_gray = model_name.endswith("_GY")` — a `_GY` model suffix advertises gray.

## 6. Transport: chunk 20 B, delay 50 ms (their profile)

`tests/test_ble_transport_profiles.py` asserts for `LUCK_NORMAL` and `LUCK_NORMAL_A4`:

```
standard_chunk_cap = 20
standard_write_delay_ms = 50
```

- Our PROTOCOL-TRANSPORT.md derived **20 B chunks, callback-paced, 0 ms delay** from fastble
  `SplitWriter` in the vendor app. The community implementation adds a **50 ms** flat delay
  between 20-byte writes. Both are "20 B chunks"; the 50 ms is a safe default when you don't
  rely on the GATT write callback. Not a contradiction — a transport choice.
- `printer_profiles.json` `stream: {chunk_size: 300, delay_ms: 4}` for A4 profiles is their
  serial/SPP bulk stream setting, not the BLE 20-B rule (their BLE profile uses the constant
  table above).

## 7. What this does and does not change

- Confirms: 6181 = AiYin A4, `D82` family; `1D 76 30` LE; `1F 10` zlib BE; `10 FF 40` status
  and `AA` ack semantics; the credit-grant frame.
- New, unverified against `com.lj.fichero` smali: `10 FF F1 03/45` enable pair (their
  dialect), `1D 47 59 gg` gray raster, `1F 11 / 1F 11 11` adjust/reverse-feed, page markers
  `1B BB xx`, `10 FF 20 F0/F1` probes, 50 ms write delay.
- Still no `d82` profile in their repo — the 6181 remains a "todo" there; our protocol doc is
  ahead of them.

---

## 8. Second cross-check — `tjorim/thermalprinter-ble` (DingDang / "Cintia D80" family)

Repo: https://github.com/tjorim/thermalprinter-ble — an async Python BLE library whose own
reference docs say **"DingDang Printer Bluetooth Protocol"**. Same GATT profile as us
(service `0000ff00`, write `ff01`, notify `ff03`), but a *different* command dialect — this
explains the "same as ByteCintia D80 / a lucky jingle model / dingdang" question:

| | our 6181/4777 (Luck normal, `com.lj.fichero`) | tjorim (DingDang family) |
|---|---|---|
| init | `10 FF FE 01` | `10 FF 40`, `10 FF F1 03`, `10 FF 12 00 00` |
| finish | `10 FF FE 45` | `1B 4A 64` (+ zero pad), `10 FF F1 45` |
| raster | `1D 76 30` LE raw, `1F 10` zlib | `1B 2A 21` ESC `*` m=33, then `1B 4A 01` per line |
| image ack | `AA` on FF01 | `AA` on FF03 ("termination signal") |
| label mode | `1F 80 01 ..` paper type | `1A 0C FF` / `1A 0C 00` |
| feed | `1B 4A 50` | `1B 4A nn` (same opcode) |

So `10 FF F1 03/45` — which TiMini-Print also carries as its Luck-normal dialect — is the
**DingDang/Cintia** enable pair, not a Luck one. Our smali and all hardware runs use
`10 FF FE 01/45`, so this is yet another reason to keep `F1 xx` marked
**[external / unconfirmed on the 6181]** until grepped in the fichero dex (it is absent
from the 17.7 k smali files checked 2026-12-22 — the dex contains only `10 FF F1 45` in
`BaseLujiangA4Device` and `10 FF 20 F0/F1`, `10 FF 40`, `10 FF 70`, `10 FF 50 F1`, `10 FF 11`,
`10 FF 13`, `10 FF 04`, `10 FF 20 EF/A0/F2`, `10 FF B0` in `BaseNormalDevice`).
