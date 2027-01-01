# GATHER — firmware-related material across both nodes and all workspaces (2026-12-29)

> Scope: sweep of the Mac node and the Android node for everything firmware-related
> (YC3122 chip, bootloader, vendor SDKs, AiYin/NIIMBOT images, audits), plus the
> cross-device map. Read-only; no hardware touched.

## 0. Bottom line

- The firmware corpus exists in **two places that are not the same set**: the repo docs
  (synced to both nodes) and the recovered/audit material kept only in the workspace tree
  and in `/sdcard` on the phone.
- **The only real gap is that the bootloader audit's 12 corrections were never folded into
  `PROTOCOL-BOOTLOADER.md`** — the living spec still carries them (§3 below).
  **⟵ RESOLVED 2027-01-01**: all 12 are now folded into `PROTOCOL-BOOTLOADER.md`, each marked
  `[corrected — audit §…]` in place, with the Audit status table at the end of the spec.
- Nothing in the firmware area is hardware-verified beyond the two live bootloader facts
  (`10 FF E0 AA AA` entry → `09e2:106d`, type-2 `PR:BOOT_MODE`).

## 1. What exists where

| Material | Mac | Phone |
|---|---|---|
| `fichero-protocol-re/` (docs + 12 `sessions/` + `probes/` + `ble-web/`) | ✅ git repo, `main` @ `8d7ad55` | ✅ same content, **no `.git`** |
| `downloads/yc3122-bsp/` (YC3122 docs: `md/{PWR,GPIO,Crypt,I2c,Charge}.md`, manual images incl. `simYC3122AC用户手册`) | ✅ 31.5 MB, docs-only | ✅ 31.5 MB |
| `Aiyin YC3122p Firmware and Tools.pdf` (262 839 B) | ✅ ×2 (`.operit/attachments`) | ✅ ×2 + `/sdcard/Download/` copy |
| SDK firmware updater sources (`AiyinFirmwareUpdater.java`, `LJFirmwareUpdater.java`, `LJFirmwareNoEncryptUpdater.java`) | ✅ ×3 copies under `recovered/` | ✅ ×3 copies |
| `ref-aiyin-d11pro-2.3.4-firmware-audit.json` | ✅ ×3 | ✅ ×2 |
| bootloader audit (`audit-protocol-bootloader.md`, 414 lines) | ✅ `recovered/from-chat/older/` | ✅ same |
| `audit-fichero-protocol-re.md` (336 lines), `audit-findings-retest.md` (165), `verify-fichero-protocol-re-claims.md` (293) | ✅ | ✅ |
| `/tmp/niim/B31_2.26.bin` (125 364 B, NIIMBOT) + `niimbot_fw.hexpat` | ✅ **volatile** → moved 2026-12-29 into `firmware-corpus/niim/` | ✗ |
| `/tmp/fwsrc/a42/` (driver compare payloads) | ✅ **volatile** → moved 2026-12-29 into `firmware-corpus/a42/` | ✗ |
| `firmware-corpus/` — node-local, Mac (`MANIFEST.md` index): `niim/` (`B31_2.26.bin`, `niimbot_fw.hexpat`, `tools_idx.html`), `d11pro/` (`NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` + zip), `a42/` (`REPORT-a42-driver-compare.md`), `rt-bsp/` (RT-Thread `bsp/yichip`, HEAD `a9d6e96`), `yichip16xx/` (16xx SDK, HEAD `68ce48a6`), `rea-captures/` | ✅ **persisted 2026-12-29 (later)** | ✗ (node-local only) |
| `/sdcard/rea/` — raw BLE captures `app_to_printer.bin`, `printer_to_app.bin`, `jadx-out/`, `Fichero_driver_linux/` | ✅ captures mirrored 2026-12-29 (later) → `firmware-corpus/rea-captures/` | ✅ phone-only (source) |
| `/sdcard/Documents/back_operit/` — 12.4 GB chat/backup archives (`operit-chats-*.sqlite*`, `operit-snapshot-*.opsnapshot`, rescue zip) | ✗ | ✅ phone-only |
| `/sdcard/Documents/rea-reverse-engineer-anything/` (REA skill source, 94 KB) | ✗ (Mac has `leanrea`) | ✅ phone-only |
| `fichero-protocol-re/.git` | ✅ | ✗ |

Node identity: Mac `core-1798182353567-92afc272e040454a9198d66a2980b059`
(`…/identity-1798182335284-23a21762/thermalprint_REA`), phone
`core-1798472378812-e789e609f3c342d8b3a770726561642a`
(`…/identity-1798472366645-29bc854b/thermalprint_REA`).

## 2. Firmware facts as currently held (unchanged from `FIRMWARE-RESEARCH.md`)

- **No FICHERO_6181 image exists publicly** — `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md`
  records every channel negative (LuckJingle `public/firmware` + `check2` with the real
  serial, swagger, fichero.eu media, GitHub, web). Re-polling `check2` is the only live channel.
  **⟵ STALE (2026-12-31) — superseded.** The live route is the metaprint OTA
  (`POST /api/v1/firmware/latest`), negative even authenticated (`FIRMWARE-RESEARCH.md` §7.1);
  a full second pass is `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md`.
- **The only downloaded firmware bytes are other devices'**: NIIMBOT `B31_2.26.bin`
  (study-only) and the official AiYin `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin`
  (107 032 B, D11 Pro). Both are now persisted in the node-local `firmware-corpus/`;
  the D11 Pro `.bin` was re-fetched with its sha256 verified against the recorded audit
  hash (`ddbeaec7…`).
- **Chip-level picture is static**: YC3122 BSP docs, ROM API (`rom_api.h`), the
  `0x01000120` download-flag block (`enc_write_download_flag`, OTP-keyed QAES), the
  FAL partition table (POS reference design, **not** this printer), SVD `DEBUG_EN`/`ROM_SW`
  locks. None verified on the 6181.
- **Bootloader write path (types 3/4/6/7) never exercised** — by design, `§8` safety rules.

## 3. The outstanding defect: the bootloader audit was never applied

`sessions/AUDIT-BOOTLOADER-2026-12-29.md` (copied into the repo this session from
`recovered/from-chat/older/audit-protocol-bootloader.md`) is a line-by-line audit of
`PROTOCOL-BOOTLOADER.md` against the decompiled SDK (`Package()`, `analyzePacket()`,
`UpdatePrinterESC`, `AiyinFirmwareUpdater`); it re-implemented the framing in Python and
derived frames rather than eyeballing. Verdict: **all wire bytes correct, the glue wrong in
12 places**. Checked against the current doc — still uncorrected:

| # | Defect (audit §) | Current doc says |
|---|---|---|
| 1 | type-4 carries a 7-byte inner header → inner dlen 263, not 256 (`§2.2`) | `PROTOCOL-BOOTLOADER.md:50` "256B" |
| 2 | type-6 has a status byte `payload[0] == 0` (`§2.4`) | `payload[0..3] = u32 BE checksum` |
| 3 | "type 2 retried up to 10x" is a broken guard, not a retry count (`§2.1`) | line 48 |
| 4 | handshake is written *after* the type-2 loop (`§2.1`) | step 2 before the loop |
| 5 | `startAddress 0x1020000` is `R.id.background`, not a literal (`§3`) | line 59 |
| 6 | `LJFirmwareNoEncryptUpdater` is a different protocol; no CRC32, no `1B 10` (`§4`) | "same `1B 10` frame family" |
| 7 | guards are `len ∈ [13,320]`, `dlen ≤ 300` (`§2.3`) | `0x12C` / `0x140` |
| 8 | machine count measured 13 models / 7 machines (`§6`) | "14 machines" |
| 9 | `flashSel` hardcoded 0 in this path (`§6.7`) | implies multi-bank |
| 10 | entry point is `updatePrinterLuck(File, UpdateListener)` (`§6.8`) | `AiYinA4Device$8` / `AiYinNormalDevice$2` |
| 11 | `LJOtaErrorCode` belongs to a different OTA path (`§6.9`) | cited as this path's |
| 12 | only check is a byte-sum — no MD5/size/signature; not authenticated (`§6`) | silent |

`sessions/AUDIT-2026-12-29.md` and `recovered/latest/audit/audit-findings-retest.md` §6 record
the same: not re-tested, "the type-4 inner-length and type-6 status-byte items are the two
that would hang an implementer and remain open".

## 4. Skills / tooling state (for the record)

- Mac: `leanrea` (aicodeking/leanrea) installed + visible.
- Phone: `reverse-engineer-anything` (REA v41) copied into
  `extensions/device/skills/`, visible; the Rea MCP server is installed with cached tools
  but not exposed as a callable package in this session.
  **⟵ UPDATED 2027-01-01: `Rea` is now enabled and callable** (`use_package Rea`, 207 tools,
  `mcp list` → 1, runtime running). The next smali/firmware audit is routed through it — see
  `../NEXT-AUDIT-ROUTING.md`.

## 5. Next actions (not done)

1. Apply the 12 bootloader-audit corrections to `PROTOCOL-BOOTLOADER.md`.
   **⟵ DONE 2027-01-01**: all 12 are folded into the spec, each marked
   `[corrected — audit §…]` in place + the Audit status table at the end of the file.
2. ~~Persist the volatile `/tmp` artifacts…~~ **DONE (2026-12-29, later):** the corpus is
   persisted node-locally as `firmware-corpus/` (`rt-bsp/`, `yichip16xx/` re-fetched;
   `d11pro/`, `niim/`, `a42/` moved out of `/tmp`; D11 Pro sha256 verified), and
   `FIRMWARE-RESEARCH.md` now cites `firmware-corpus/…` instead of `/tmp/…`.
3. ~~Optionally copy `/sdcard/rea/` captures and the REA skill source onto the Mac side.~~
   **PARTLY DONE (2026-12-29, later):** the BLE captures (`app_to_printer.bin`,
   `printer_to_app.bin`, `bt_transcript.txt`) were copied to
   `firmware-corpus/rea-captures/`; the REA skill source remains phone-only.

## 6. Update (2026-12-29, later same day) — corpus persisted node-locally

§5 action 2 is done: the volatile `/tmp` set now lives on the Mac under
`…/data/local_workspaces/thermalprint_REA/firmware-corpus/` (root spelled out in
`FIRMWARE-RESEARCH.md` "Artifact locations", indexed by `MANIFEST.md`). The three artifacts
that were **gone** were **re-fetched**: `rt-bsp` (sparse clone of `RT-Thread/rt-thread`,
`bsp/yichip`), `yichip16xx` (clone of `Yichip-Microelectronics/16xx`), and the D11 Pro
`.bin` + `.zip` (from the `help.aiyin.com` attachment), whose `.bin` sha256
`ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` matches the recorded
audit hash. `niim/` and `a42/` were moved out of `/tmp` into the same corpus; the phone's
raw BLE captures were copied into `rea-captures/`.

Final corpus layout: `niim/` (`B31_2.26.bin`, `niimbot_fw.hexpat`, `tools_idx.html`),
`d11pro/` (`NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` + `d11pro.zip`), `a42/`
(`REPORT-a42-driver-compare.md`), `rt-bsp/` (RT-Thread `bsp/yichip`: `yc3122-pos`,
`yc3121-pos`, `tools`; HEAD `a9d6e96c6416ca23053903005d96f7964caa4ee0`), `yichip16xx/`
(Yichip-Microelectronics 16xx SDK; HEAD `68ce48a6171de86ec6b3e4b8f60b35a1f40d6e06`),
`rea-captures/` (`app_to_printer.bin`, `printer_to_app.bin`, `bt_transcript.txt`),
`MANIFEST.md`.

Small samples (`corpus/d11pro/`, `corpus/niim/`) are mirrored in the repo — git `768289d`
(`corpus/`); the docs updates land as git `a2d0b56` (`main`). The vendor clones stay
node-local (not synced, not committed).

---

## 7. ADDENDUM (2026-12-29, T1 + T3, folded into the docs by T5) — two negative results, no new firmware

Both follow-ups ended negative for missing evidence. Neither changes §2's bottom line: **no
6181 image exists anywhere**, so nothing in the firmware area moved to "verified".

- **T1 — AiYin MetaPrint APK/OTA path: BLOCKED, endpoint still unknown.** No APK/XAPK bytes
  are obtainable from this Mac. Cloudflare's bot challenge 403s every byte-serving host
  (`d.apkpure.com`, `download.apkpure.com`, and all mirrors) for `curl`, the built-in page
  fetcher (empty body) and the remote Playwright host (fetch "Load failed", click produces no
  file, and it is a Linux box that could not deliver bytes to the Mac anyway); APKPure also
  no longer serves a plain APK for this app — all builds 1.8.3–2.6.6 are **XAPK** (180–225 MB
  zips of split APKs). What *is* established: the app exists (v2.6.6, 2026-12-20, developer
  Jiato) and its backend is `metaprint-api.iprtapp.com` — visible without the APK from the
  privacy-policy URL on the Play listing, and **not** the LuckJingle APIs; the host is live,
  but path guessing confirmed no firmware/OTA route (404/500). Unblocks via a non-Cloudflare
  mirror, a headed browser on the Mac, the vendor's own distribution, or `adb pull` from a
  phone. Full record: `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §7–§8.

- **T3 — `FF 10 a b c d` payload semantics: cannot decode from the D11 Pro image; the image
  has no such frame.** Static Capstone disassembly of `NN0000007_D11Pro_V2.3.4` (the corpus
  `.bin`, sha256 `ddbeaec7…9cbb1`) shows the sole `FF xx` reporter (`0x01028784`) builds a
  **2-byte** `FF <state>` change report and the state values it can pass never include
  `0x10`; the code-side `ff 10` byte hits are all `bl …; pop {…,pc}` epilogues, and no data
  or write sequence produces the pair. The buffer-overrun behaviour in this image is an
  internal congestion latch (`0x00021070`, hysteresis `0x4ccc`/`0x3999`, set/cleared in the
  receive-ring producer/consumer, read only by a deferred-reply drain) that never becomes a
  wire frame. ⇒ the 6-byte overrun report belongs to the **AiYin A4 / `Fichero6181` family**,
  whose image we lack. Full record: `sessions/FF10-SEMANTICS-2026-12-29.md`; `ISSUES.md` §2
  carries the T3 result; `OPEN-QUESTIONS.md` P2 "blocked on evidence we do not have" holds
  both T1 and T3.

Missing evidence to close either: a **6181/A4 firmware image** (or a live `FF 10` wire capture
under a forced overrun), and a fetchable metaprint APK/XAPK. Neither exists as of this
addendum.

---

## 8. ADDENDUM (2026-12-31, Q1/Q2/T1 + docs reconcile) — the metaprint OTA path is RESOLVED; firmware payload blocked only on auth

This supersedes §7's "endpoint still unknown" for the metaprint OTA question. Summary of what
changed (all evidence in `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md`):

- **The APK/XAPK was obtained** (§9, commit `16f513d`): the earlier Cloudflare dead-end was a
  *host* problem, not a hard block. `apkpure.net` → `d.apkpure.net` → `data.winudf.com`
  (Tencent COS) serves the bytes to a plain Mac `curl` with a browser UA + `apkpure.net`
  Referer. metaprint 2.6.6 XAPK = 218 666 200 B, sha256 `4bcaaad0…`.
- **The model key is `FICHERO_6181`** (§11, commit `b72a8bc`), correcting the earlier §9.3
  claim that the catalogue "does not list FICHERO": `all_machine.json` (byte-identical in
  `com.aiyin.metaprint` and `com.aiyin.corecreate`) contains `FICHERO_6181` (A4) and
  `FICHERO_5836` (SIGN). The earlier grep missed it.
- **The exact request contract** (§12, commit `9e45538`, via blutter decompile of the Dart AOT):
  `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` *(host corrected 2027-01-01 — the live tenant is metaprint, see §12.10)*, JSON body
  `modes`/`sn`/`name`/`model`/`firmware`/`nn`/`mac_address` (response `VersionBean`);
  headers `x-locale`, `x-locale-fallback: en_US`, `x-time` (epoch/60),
  `x-platform: APP`, `x-app-version`, `x-device-info`, `Authorization` (when cached),
  `x-session-id` — no sign/nonce/HMAC. This **refutes** §10's (and §9's) GET + query-param
  read on every axis.
- **Blocker for the actual `.bin`:** **not the token.** The authenticated call returns
  `{"err":0}` with **no `data`** for every model (incl. `FICHERO_6181` and nonsense
  `unknown-model-xyz`), so the `.bin` is not reachable even with a valid `Authorization`
  token — the blocker is the absence of any served firmware record to this account class
  (see §12.10–§12.11).

The `FF 10 a b c d` semantics (ISSUES §2) is unchanged: still blocked on a 6181/A4 firmware
image (not reachable through the API — §12.10–§12.11) or a live overrun capture. No firmware
row/binary obtained, no device touched, nothing flashed.

---

## 9. ADDENDUM (2026-12-31, T1 + T3 final outcomes, folded by T2) — the evidence gap is closed as a *negative*: contract resolved, image not obtainable read-only

Both remaining items of PLAN-NEXT are now **documented outcomes**, not unknowns. The gap did
not close with a firmware image — it closed by proving the last step needs a human credential.

- **T1 — the firmware request contract is RESOLVED; the only blocker is an `Authorization`
  token.** `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §12 (re-verified §12.8):
  `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` *(host corrected 2027-01-01)*, JSON body
  `modes`/`sn`/`name`/`model`/`firmware`/`nn`/`mac_address`, headers `x-locale`,
  `x-locale-fallback: en_US`, `x-time` (epoch s ÷ 60), `x-platform: APP`, `x-app-version`,
  `x-device-info`, `Authorization` (omitted when empty), `x-session-id`; **no sign/nonce/HMAC**;
  response `VersionBean`, download field **`link`**; model key `FICHERO_6181`. Probes:
  staging (`coreprint-api-stg.iprtapp.com`) → `400 {"err":1,"code":"KICK_OUT","msg":"请登入账户"}`
  (the param shape is accepted, the handler stops at auth); prod → 404 for the route and for
  every `/api/v1/auth/*` route; guest login (`/api/v1/auth/login-guest`) is **server-side
  disabled** (`系统配置错误`), and there is no registration route — a token needs a real
  mailbox/phone + CAPTCHA (§12.9). **Answer to "is a FICHERO_6181 image obtainable?" — no,
  not read-only.** Recorded as `FIRMWARE-RESEARCH.md` §7.1 and the §7 table row.
- **T3 — `FF 10 a b c d` semantics: documented NEGATIVE, still open.** The D11 Pro image has
  no 6-byte `FF 10` frame at all: the only `FF xx` reporter (`0x01028784`) is a **2-byte**
  `FF <state>` report whose state byte never takes `0x10`, no 6-byte `FF`-led frame builder
  exists, the overrun path is an internal congestion latch that never serialises, and the
  vendor SDK (`BaseNormalDevice.isDiscardingDataReport`) only tests
  `len==6 && b[0]==0xFF && b[1]==0x10` and never reads `b[2..5]`. Missing evidence: a
  6181/A4 image (not reachable through the API — §12.10–§12.11) or a live capture with forced overrun.
  Full record `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`; `ISSUES.md` §2 updated in place.

Nothing was obtained, flashed or written to any device by either pass. No 6181 image exists on
either node; the corpus is unchanged (D11 Pro + NIIMBOT only). See `FIRMWARE-RESEARCH.md` §7.1
for the consolidated verdict.

**Post-addendum (2026-12-31, commits `2922a40` / `7ebf8d1`):** the auth gate above was
**passed** — a real AiYin account token was obtained and `POST
https://metaprint-api.iprtapp.com/api/v1/firmware/latest` returns `200 {"err":0}` with no
`data` for **every** model (incl. `FICHERO_6181` and nonsense `unknown-model-xyz`), while the
remaining firmware routes are writes or account-bound and OSS is `403` — so **the obtainability
verdict stands: 6181 image obtainable? no** (not obtainable — auth passed, no firmware record
exposed); `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §12.10–§12.11.
