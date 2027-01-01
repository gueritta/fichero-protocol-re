# OPEN QUESTIONS & TEST PLAN

> Created 2026-12-22. Ordered by *value per test*, not by effort. Each item says what to
> send, what to expect, and what it would settle. Anything marked **BLOCKER** currently
> causes shipped drivers to fail.

## P0 — enable/stop pair is per device class, not per brand — rule + code

**Status:** rule corrected (see `PROTOCOL-6181.md` § "Enable / stop print job — PER DEVICE
CLASS"). **Code updated** in `9a8b957`: the `ble-web` job paths (`runJob`, the Feed button)
now use `prof.enable`/`prof.stop` from `DEVICES[...]` — per-class, not the hard-coded AiYin
pair. Only the PSDK **probe helpers** still use the bare `CMD.enable`/`CMD.stop` (diagnostic
probes, not the shipped job path). What remains unverified is the *behaviour* on a non-AiYin
class (a DP-L1S / `LuckP_D1X_` unit): the rule is smali-derived + community-anchored, but no
such device has been through the ink test here.

| class | enable | stop |
|---|---|---|
| `LuckP_D1X_`, `DP_L1S`, `DP_D1`, DingDang | `10 FF F1 03` | `10 FF F1 45` |
| `AiYin*`, `AiYin4777`, `CRAFTS_CO_4777`, `Fichero6181` | `10 FF FE 01` | `10 FF FE 45` |

Evidence: `com.lj.fichero` smali has **no** `F1 03` anywhere in 17.7k files;
`bxb100/rs-luck-jingle` `src/protocol/compiler.rs:42,56` emits `F1 03`/`F1 45` for
`LuckP_D1X_`; `lsongdev/luckjingle-d1-printer/printer.py` likewise. An earlier note
calling `F1` "the DingDang pair only" was wrong — it is a *class* split, and DingDang sits
in the same class as the `LuckP_D1X_` devices.

**Test (5 steps, 1 device each, ~10 min):**
1. ~~`10 FF 20 F0` (model) and `10 FF 20 F1` (firmware) — record the gb2312 strings.~~
   **DONE 2026-12-22** → `FICHERO_6181` / `V3.0.0_YC` (verified on paper by the printer's own
   info label; serial `D4132W3S2613109`). See `PROTOCOL-6181.md` § "Hardware verification".
2. Send the pair for the model you recorded, print a 3-row test bitmap.
3. If no ink: send the other pair on the same device. Record which one produced ink.
4. Record the ack bytes for each (FF01 / FF03) — `AA` is expected on the AiYin path.
5. Only then: wire model → pair selection into `ble-web/protocol.js`.

**New since 2026-12-22: the `FB xx` notification family** (see `PROTOCOL-6181.md`).
Not in smali; only on the wire. `FB 00` / `FB 02` alternate ~1.5 s apart during a print and
are the only status signal during a print (`10 FF 40` itself *does* answer between jobs:
single byte `06` idle / cover closed, `00` cover open — re-pinned 2027-01-01,
`sessions/BENCH-A-PSDK-LEFTOVERS-2027-01-01.md`). Also: the `AA` ack can
arrive **after** a 15 s wait (observed 1 s late on a 380 KB frame) — do not treat a timeout
as a rejection.

**Note:** `10 FF 40` status is not queried by any community driver, and on the 6181 firmware
(`V3.0.0_YC`) it **answers**: single byte `06` idle / cover closed, `00` cover open —
re-pinned 2027-01-01, 5× idle and 5× cover-open on one connection
(`sessions/BENCH-A-PSDK-LEFTOVERS-2027-01-01.md`), which **reverses** the C1/C2 `00`/`06`
reading (`sessions/FF10-C1-COVER-OPEN-2026-12-31.md`); the 2026-12-29 "silent" reading is
wrong. The earlier "`0xB9` latch"
reading was the **MTU announcement** `02 B9 00` (MTU 185), not a status byte — there is no
`0xB9` status latch. The blocked-device failure it described ("battery shows, paper feeds,
zero ink") is instead the **over-width lock-up** (a raster >1648 dots), recovered only by a
battery/watchdog reset, not by `10 FF 04` (which actually replies `OK`).

## P0 — credit flow control (FF03) — CLOSED 2026-12-29 (verified live; code still un-gated)

The vendor image stream is credit-gated: 2-byte grants `01 NN` on the notify
characteristic, `credit += NN`, chunk cost 20 B, sender keeps 1 credit in reserve, abort at
30 000 ms. Every community driver tested here bypasses it (fixed 50 ms or 0.3 s delays) or
uses fire-and-forget. Result: a full A4 page can stall mid-stream and no driver can tell
why.

**Test:** subscribe to **both** FF01 and FF03, log every FF03 frame with a timestamp, send
a 2300-row page, and check whether the stall point correlates with credit running out.
This is the single test that would let `ble-web` move from "works slowly" to "works".

**Result (live 2026-12-29, `probes/probe_credit.py` + `probes/probe_credit_page.py`):** on the awake 6181 the
credit path behaves exactly as the vendor smali describes.
- At connect, FF03 delivers `01 07` (credit **+7**) and `02 b9 00` (MTU **185**) unsolicited.
- A real credit-gated page (1648 dots × 64 rows = 13 192 B, **660 chunks of 20 B**) transferred
  with **no stall**: 660/660 chunks sent, **224 FF03 credit frames** during the page (rolling
  `01 03` top-ups — balance 4→7→10→spend→4…), **min balance before a chunk write = 1** (the
  "keep 1 in reserve" rule held; credit never hit zero), stop ack **`AA`** on FF01.
⇒ Credit keeps up with a page; the sender must gate on it (as documented) and never blast.
The earlier `ble-web` "works slowly / stalls" was the 20 B un-gated pacing, not a credit
shortage. The FF03 credit-flow-control question is **closed**; the fix for `ble-web` is to
implement the documented gating (wait `credit > 0`, keep 1 reserve), not to add a delay.

## P1 — raster framing on 6181 is settled; the 4777 is not

For the 6181 both formats are hardware-verified (`1F 10` zlib BE, `1D 76 30 00` LE — see
`PROTOCOL-6181.md`). The **4777 prints garbage** (session log 2026-12-22) and its class
`CRAFTS_CO_4777` is dual-mode:

- if the firmware model starts with `D1_LJ20C_` → delegates to a `PPD1` (Lujiang D1 path)
- otherwise → `BaseNormalDevice` default path

**Test order:** model string first (`10 FF 20 F0`). If `D1_LJ20C_`, the device is not a
Crafts&Co 4777 in behaviour — use the `LuckP_D1X_`/Lujiang lane. Then: try `1F 10` zlib
before implementing the `FC FF` envelope, which **has never been observed on the wire and
is probably a dead path** (see the caveat in `PROTOCOL-6181.md`). Do not implement it on
spec.

## P1 — density and speed — RESOLVED 2026-12-22 (0xMH D11s cross-audit)

`minDensity=0`, `maxDensity=4` for the 6181; base `minSpeed=0`, `maxSpeed=8`; gray levels
`[4, 8, 16]`. The commands exist in `BaseNormalDevice` (inherited by the 6181) and are
hardware-verified by 0xMH on the D11s, which shares that base class:

- set density `10 FF 10 00 nn` (`setDensityLuck`) / get `10 FF 11` (`getDensityLuck`)
- set speed  `10 FF C0 nn` (`setSpeedLuck`) / get `10 FF 20 A0` (`getSpeedLuck`)

See [COMMUNITY-0xMH-D11S-AUDIT.md](COMMUNITY-0xMH-D11S-AUDIT.md). **Confirmed live on the
6181 2026-12-29:** `10 FF C0 03` (speed set) replies `00 ff`; density get/set already
live-verified (0–5). The TiMini candidates `1F 11 <marker>` / `1D 47 59 gg` stay unverified and
are **not** the SDK's own density/speed path.

## P2 — blocked on evidence we do not have (2026-12-29 outcomes)

Two items were worked on 2026-12-29 and came back **negative for want of the evidence**, not
closed. Neither is a test to run here; both need a source we cannot reach from the Mac.

- **AiYin MetaPrint (`com.aiyin.metaprint`) OTA endpoint — RESOLVED 2026-12-31 (APK obtained;
  contract recovered; authenticated probe run).** The earlier "still unknown" state is
  superseded. The XAPK was obtained via the unblocked `apkpure.net` → `d.apkpure.net` →
  `data.winudf.com` (Tencent COS) door (`sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md`
  §9), and blutter decompiled its Dart AOT to recover the exact call (§12). The live surface on
  the metaprint host is `https://metaprint-api.iprtapp.com` with **`POST
  /api/v1/firmware/latest`** (JSON body keys `modes`,`sn`,`name`,`model`,`firmware`,`nn`,
  `mac_address`; response `VersionBean`), plus `POST /api/v1/firmware/upgradeN` and
  `POST /api/v1/firmware/upgrade`. `featureapiversion` is a local dict toggle, not a wire
  param. The model key for the FICHERO is **`FICHERO_6181`** (present in the shared AiYin
  `all_machine.json`; §11 corrects §9.3). **The auth blocker is gone — and so is the row:**
  a real AiYin account token was obtained and used (§12.10, commit `2922a40`);
  `POST /api/v1/firmware/latest` with the §12.3 body + `Authorization` returns **`200
  {"err":0}` with no `data` key** for `FICHERO_6181` (current and lower version) and for
  control `Yesido SP11`; empty `sn`/`nn`/`mac_address` still gives `400 Invalid request
  parameters`, `upgradeN` gives `500 Access unavailable`. §12.11 (commit `7ebf8d1`) sharpens
  it: `{"err":0}` with no `data` comes back for **every** model including nonsense
  `unknown-model-xyz`, so this is not a model lookup miss — the route never serves a row to
  this account class. `upgrade` is a post-flash **outcome write** (`sn`+`result`
  `SUCCESS|FAIL`), not a source; `x-metaprint-api-stg.iprtapp.com` is a separate tenant; the
  token does not cross hosts (`KICK_OUT` on `coreprint-api-stg`); OSS bucket
  `ayn-labelix-cn-shenzhen` → `403 AccessDenied`; `/api/v1/device/structure` 404,
  `/api/v1/dictionary/picker` 404, `/api/v1/public/device/info` 500. **Remaining blockers:
  a privileged account, a factory/after-sales endpoint, or an official vendor distribution
  channel.** Evidence: `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §9 (APK/byte path),
  §11 (siblings + `FICHERO_6181` key), §12 (blutter contract), §12.5–§12.9 (probes,
  guest-login disabled, no register route), §12.10–§12.11 (authenticated probe + negatives).
  **Is a 6181 image obtainable? NO** — not obtainable: auth passed, no firmware record
  exposed; the remaining routes are writes or account-bound. `FIRMWARE-RESEARCH.md` §7.1.
  **API close-out 2027-01-01** — the login response's own `access.backend` route registry
  (221 entries) lists only `/api/v1/firmware`, `/firmware/latest`, `/firmware/upgrade` (no
  hidden/admin route); the still-untried leads are enumerated in
  `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §3 (catalogue reads, device-binding,
  other AiYin apps, runtime capture).

- **`FF 10 a b c d` payload bytes — still undecoded; the D11 Pro image does not contain the
  frame.** T3 disassembled `NN0000007_D11Pro_V2.3.4` and found the D11 Pro emits only a
  **2-byte** `FF <state>` change report (state never `0x10`), and that its buffer-overrun
  path is an internal congestion latch (`0x00021070`, hysteresis `0x4ccc`/`0x3999`) that is
  never serialised onto the wire. The 6-byte report is an AiYin A4 / `Fichero6181`-family
  frame, and we have no 6181 image. Unblocks via: a 6181/A4 firmware image to disassemble,
  or a wire capture of a real `FF 10` while forcing an overrun on the 6181. Evidence:
  `sessions/FF10-SEMANTICS-2026-12-29.md`, re-confirmed + tightened (SDK never reads
  `b[2..5]`) in `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`; tracked as `ISSUES.md` §2
  (T3 result).

## P2 — unverified, low priority

- `1D 0C` vs `1B 4A 50` — **resolved 2026-12-22 (0xMH audit)**: both exist; `1D 0C` is the
  job-end position command, `1B 4A 50` the end-of-job dot feed. **Root cause of the Feed-80
  ~50 cm dump bisected 2026-12-29: `enable → 1D 0C` is a form-feed once the job is enabled**
  (`1B 4A 50` is a bystander); mitigated by ESC K rewind — see `ISSUES.md` §1.
- `10 FF 84 nn` vs the 6181's `10 FF 10 03 nn` paper type — **resolved 2026-12-22 (0xMH
  audit)**: per subclass. D11s = `10 FF 84 nn` (`AiYinNormalDevice.setLabelPaper`),
  6181 A4 = `10 FF 10 03 nn` (A40a). Both in the SDK.
- page markers `1B BB CC/BB/AA` — **resolved 2026-12-22**: `setMarkPrintFirst` /
  `setMarkPrintLast` / `setMarkPrintNotLast` (base class).
- reverse feed `1F 11 11 nn` — **resolved 2026-12-22 (Chiara DP-L1S audit)**: `1F 11 nn` is
  `adjustPositionAuto` (label auto-adjust, **[seen]** in smali); TiMini's 4-byte form was a
  mislabel of the 3-byte command + param.
- `10 0C` feed — claimed by the 0xMH D11s doc, **not in the SDK smali**; probe candidate.
  **Probed 2026-12-31 on the 6181 (`probes/probe_10_0c.py`, zero-paper)**: bare `10 0C`
  sent after a `10 FF 20 F0` pre-health (`FICHERO_6181`) returned **no FF01 reply** in 3 s,
  and post-health was still `FICHERO_6181` (printer responsive). No reply means the opcode
  is not a recognised query on the 6181 — silence, like the other unattested `10 FF xx`
  lanes. Paper movement was not observed by an operator, so "feed" is **unconfirmed and
  unsupported**; treat `10 0C` as silent/unknown and keep `1D 0C` + `1B 4A nn` as the 6181
  feed pair. Do not re-probe bare `10 0C` as a feed.
- Bootloader type 3 semantics — 0xMH says "prepare erase", our smali read says flash-range
  select (flashSel + start/end). Bootloader audit (`sessions/AUDIT-BOOTLOADER-2026-12-29.md`
  §1): type-3 "flash range" payload **Correct** (flashSel, start u32 BE, end u32 BE; 9-byte
  payload). **Adjudicated 2026-12-31 — verdict (c): undecidable from what is on disk**, see
  the audit's §10 "type-3 naming adjudication". The payload is definitely a `[start, end)`
  window (`DataOperate.startAddr`/`endAddr`, the same pair reused for the type-6 checksum);
  whether the bootloader erases on receipt has no witness here (no 6181/D11s bootloader image,
  no type-3 capture, 0xMH's label carries no anchor). Keep the no-fuzz warning — it holds
  under either reading.
- `10 FF 04` label — SDK name `setRecoveryLuck`; 0xMH calls it "factory reset". Our 6181
  test (2026-12-29): it **replies `OK`** and does not recover an over-width lock-up; it is a
  recovery command, not a factory reset, and not a lock-up reset. Treat as recovery, not reset.
- FCC cross-certification lead: Xiamen Deyin shares the register contact
  `986250419@qq.com` with Lujiang. Would confirm whether the two legal entities share
  hardware. Registry-only, no device test.

## Evidence hygiene — licence note

`bxb100/rs-luck-jingle` and `lsongdev/luckjingle-d1-printer` have no visible licence;
`spike0en/nothing_archive` is CC BY-NC. Quoting *facts about a wire format* from them is
fine and is what this repo does; copying their code is not. Keep every reference here
facts-only, with the file:line anchor so it can be re-checked.