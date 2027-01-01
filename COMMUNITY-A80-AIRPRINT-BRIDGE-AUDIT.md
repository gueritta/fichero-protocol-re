# Cross-check — A80 AirPrint bridge (`BrentIO/a80-airprint-bridge`)

Third-party open-source ESP32-S3 AirPrint→BLE bridge for the **A80** portable A4 thermal
printer, plus its reverse-engineered notes (`DEVICE.md`, `PROTOCOL.md`) — read 2027-01-01
(main `d983a39`, docs dated 2026-11-12/13). An independent implementation of the **same
10-FF command family** as the 6181: a second witness for our smali-derived facts, and a
few new candidates. Everything here is **[external]** unless marked; nothing was sent to
a 6181 for this audit.

## 1. The device

| | |
|---|---|
| Model / brands | A80 (aixiqee, IOOIOO, FlashLabel, …), 203 dpi, 1-bit raster only; A80H = 300 dpi |
| Maker | Xiamen Print Future Technology Co. (FCC ID 2A6FW-A80, 2023-06-01); siblings C80, D80/D80 Pro, Y8/Y8 Pro, Y80, ST80K, T8810, A81/A81H, L81/L81H |
| Firmware | main `V1.08`, boot loader `1.01`, BT module `_231113_r1389` |
| Chips | BT **Barrot BR8051A01** (own MCU+flash, AT commands to main); main **unconfirmed** — Artery AT32F403AR suggested from a C80 photo; sibling filings C801/ST80 show **Yichip YC3122** (`YC3122-1`) |
| Interfaces | USB-C (USB Printer Class 7/1/2; IEEE-1284 `MFG:YXWL;MDL:A80;CMD:XPP,XL;CLS:PRINTER;`) + BLE/SPP, same byte stream |
| Head (measured) | **1664 dots = 208 B/row = 208 mm**; narrower images centred, a 1728-dot raster clipped evenly both sides |
| Firmware availability | none published (same wall as the 6181) |

## 2. Same protocol family — the command surface matches ours

The A80 uses the same `10 FF …` commands, the same `GS v 0` raster and the same FF00 / FF01
/ FF02 / FF03 BLE layout (FF02 = job data, FF01 = replies, FF03 = flow control `01 nn`
credits + `02 lo hi` packet size).

| A80 (verified there) | 6181 (our evidence) |
|---|---|
| `10 FF 20 F0` model → `A80` | same → `FICHERO_6181` ✅ |
| `10 FF 20 F1` firmware → `V1.08` | same → `V3.0.0_YC` ✅ |
| `10 FF 20 F2` serial | same ✅ |
| `10 FF 20 EF` boot loader → `1.01` | same → `V1.00` ✅ |
| `10 FF 40` status `00` ready / `01` printing / `02` cover / `04` no paper / `08` low battery; cover open reads `06` | same bitfield (`06` seen live on cover open) ✅ |
| `10 FF 50 F1` battery → `00 nn` | same command; 6181 reply `02 29` = status + percent ✅ |
| `10 FF 11` darkness read → `dd 0f 00` | same layout `<d> 0F 00 FF` ✅ |
| `10 FF 13` get / `10 FF 12 HH LL` set auto-off | same ✅ |
| `10 FF 10 00 dd` per-job darkness | same, 0–5 accepted ✅ |
| `10 FF C0 nn` speed setter (untested there) | live `10 FF C0 03` → `00 ff` ✅ |
| `10 FF 84 nn` paper type setter (untested there) | live `84 00`/`02` → `OK` ✅ |
| `1F 80 01 <m>` media type (10 roll, 20 label, 30 fold, 40 tattoo) | we swept 0x10/0x20/0x40/0x50/… — no reply, no state change ✅ shape |
| `10 FF 70` info → `NAME\|MAC\|LE MAC\|FW\|SERIAL\|BATT` | same, plus an extra 7th field ✅ |
| `GS v 0` + `1B 4A nn` feed + `10 FF FE 45` stop; `4F 4B` OK | same ✅ |
| pushed events: `ff 02` cover open, `ff 01` cover closed no paper, `aa` reloaded | same family (we saw a bare `FF01 06` on cover-open) ✅ |

Independent confirmation of the status-bit map, the query layouts, and the credit-gated BLE
model (`01 07` at connect, one credit per packet; packet size in `02 lo hi` — A80 `02 f4 00`
= 244 B, 6181 `02 b9 00` = 185 B).

## 3. Differences and new facts

- **Start is `10 FF F1 03` on the A80** (the "Lujiang" enable) while its stop is `10 FF FE 45`
  — a mixed pair. Our README calls the pair per device class (`F1 03`/`F1 45` vs
  `FE 01`/`FE 45`); the A80 shows the **stop is shared, the start differs**. It also sends
  `00 × 128` NULs before the job (we use `00 × 12`).
- **`1D 0C` (GS FF) = "feed to next gap/mark"** for non-continuous media in the A80 stream.
  On the 6181 the SDK's `printerPositionLuck()` emits `1D 0C` but our flow never sends it
  (we use `1B 4A 50`). Semantics now witnessed on a sibling.
- **`1F 11 51`** is sent only for Label/Fold media by the A80; on the 6181 `1F 11 nn` was a no-op.
- **ESC K (`1B 4B`) retracts on the 6181** (255 dots ≈ 32 mm, live 2026-12-29) but does
  nothing (and swallows bytes) on the A80 — per-device quirk, do not generalise.
- **`10 FF 40` bit names**: bit0 printing, bit1 cover open, bit2 no paper, bit3 low battery,
  bit4/bit6 overheat — matches our reading (`0x02 cover, 0x04 paper, 0x08 battery, 0x10+0x40 hot`).
- **Power timer**: any command restarts the A80's auto power-off timer (BLE idle does not);
  a job sent while the cover is open is silently discarded yet still gets `OK`. Same
  "OK = received, not printed" caveat we carry.
- **`10 FF 70` 7th field**: A80 parses `10 FF 70` as 6 fields with the 6th = battery %. Our
  6181 string ends `…|<batt>|20`, and our `10 FF 13` reads 20 min (the field stayed 20
  through density sets). Strong candidate: **the unknown 7th field = auto power-off
  minutes**. Confirm by changing `10 FF 12` and re-reading `10 FF 70` (not done).

## 4. New probe candidates for the 6181 (not yet tried)

1. **`1F 90 01 <mm>`** — the A80 vendor driver sends `1F 90 01 D2` for 572 pt (A4 → 210 mm)
   and `1F 90 01 D8` for 589 pt (Letter → 216 mm): "page width in mm". It is not in our SDK
   dump and we have never sent it. Given the 1648 / 216 mm / head-width debate, worth a
   zero-cost probe.
2. **`10 FF 30 10`** — Bluetooth module version (A80 answers `_231113_r1389`). We tried
   `10 FF 30 11` (silent) and `10 FF 30 27 nn` (silent); `30 10` never.
3. `1F 80 01 30` (fold) was not in our p2 sweep (0x10/0x20/0x21/0x40/0x50/0x00/0x01/0x80 were).

## 5. Head width — the 1664-dot clue

A80 measured head = **1664 dots (208 B/row, 208 mm)**; its driver page is 572 pt ≈ 1612 dots
(A4) / 589 pt ≈ 1660 dots (Letter); a 1728-dot raster is clipped evenly on both sides.
Independently, the AiYin cloud `device/list` row for FICHERO_6181 says
**`WIDTH_PRINT_HEAD_MAX = 208`** (mm). Our "hardware-settled" 1648 dots is the *largest
width we tried that printed and acked OK* — 1664 was never tried (1678 locked the printer).
So **1664 dots is the likely real 6181 head width**: an open question for a careful bench
test, not a licence to exceed `MAX_SAFE_DOTS = 1648`.

## 6. Overflow / truncated-raster recovery — new hypothesis for our silent-until-power-cycle

A80's documented failure after too-fast / un-credited writes: the printer is left
**mid-`GS v 0` waiting for rows** and then "swallows every later byte, including queries, as
image data" — it looks hung. Recovery without a power cycle: send zero bytes (blank rows)
until the image completes (e.g. 208 × 60 B), then `10 FF 40` answers again.

That fits what our 6181 did after the 2026-12-31 overrun rasters (silent on `10 FF 20 F0` and
queries until power-cycled). Under this hypothesis the printer was not wedged — it was still
waiting for the rest of the announced raster. Completing the `GS v 0` with blank rows should
revive it without a power cycle (**untested**; it would feed paper — keep within the safety
rules).

## 7. Not here

- No A80 firmware image (V1.08) — none published; same situation as the 6181 `.bin`.
- **No `FF 10` / discarding-data frame anywhere in the A80 docs (grep: 0 hits)** — no effect
  on ISSUES §2.
- Different design from the 6181 (separate Barrot BT module, AT32-like unconfirmed main
  MCU) — its firmware is not a substitute. The sibling C801/ST80 filings do use **YC3122**
  — one more YC3122 sighting in the A4 class.

## Sources

- <https://github.com/BrentIO/a80-airprint-bridge/blob/main/DEVICE.md>
- <https://github.com/BrentIO/a80-airprint-bridge/blob/main/PROTOCOL.md>
- <https://github.com/BrentIO/a80-airprint-bridge/blob/main/firmware/main/printer.c>
- <https://github.com/BrentIO/a80-airprint-bridge/blob/main/README.md>
