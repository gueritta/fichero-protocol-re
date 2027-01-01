# FIRMWARE-SOURCE-SEARCH — deep search for a FICHERO_6181 firmware source (2026-12-29)

> **Superseded in part (2026-12-31) — read before trusting §3/§5.** The LuckJingle
> `public/firmware` / `check2` channels below were the *best-at-the-time* picture. They are
> **now superseded** by the recovered AiYin/IPRT OTA contract and its authenticated verdict
> (`FIRMWARE-RESEARCH.md` §7.1, `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md`
> §12.5–§12.11): the real route is
> `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` (seven-key JSON body →
> `VersionBean.link`), and **with a real account token it returns `200 {"err":0}` with no
> `data` for every model** — auth passed, no firmware record exposed. The §3
> `data.media.files` reading and §5 "only live channel" claim below are stale and corrected
> by this addendum + §7.1. The rest (D11 Pro archive, channel-by-channel negatives) stands.

> **Question:** is there any public firmware image / source for the FICHERO_6181 (AiYin A4,
> YICHIP YC3122-P) anywhere?
> **Answer: no.** Every channel searched came back empty for the 6181. One official AiYin
> *binary* was found — for a **different** model (D11 Pro) — and is now on disk for
> format analysis. Nothing hardware-verified; all read-only HTTP/scans.

## 1. Channels searched (all negative for 6181)

| Channel | What was tried | Result |
|---|---|---|
| **LuckJingle firmware API** | `GET api.fichero.luckjingle.com/api/apis/public/firmware` with a fresh guest token (`tourist_login`), and `api.gj.luckjingle.com` mirror | HTTP 200 `{"msg":"success","code":200,"message":"success","status":200}` — **no `data`, no `media.files`, no URL**, for every selector tried: empty, A40, D11s, D11 Pro, FICHERO_5836, FICHERO_5622, FICHERO_6181, CraftA4, IP-801, `type=1`, `printerCategorys=2`, `model=9`, real `sn`/`bluetooth_name` (`D4132W352613109` / `FICHERO_6181_BLE`), `version=V3.0.0_YC`. Also `POST` → 405. |
| **SDK check** | `POST https://api.gj.luckjingle.com/api/sdk/check2` form `sn, softwareVersion, mac, model, bluetoothname` | `{"success":true,"code":200,"result":"校验成功"}` — no firmware row, i.e. **up to date / nothing published** |
| **Machine catalog** | `GET …/api/apis/printing/v1/machine` (fichero + gj hosts) | measured 13 models / 7 machines; **FICHERO_6181 = id 9 in the model list** (a different table), `types: ["FICHERO_6181"]`, `printerCategorys: 2`, size UUID `…`, sketch `50*15,50*30,50*40,50*50`; no firmware/media field (corrected per `sessions/AUDIT-BOOTLOADER-2026-12-29.md` §6) |
| **Swagger / api-docs** | `GET /v3/api-docs`, `/v2/api-docs`, `/swagger-resources` on both hosts | reachable (35 / 38 paths) but **no firmware/upgrade/model endpoint exposed**; only AI-chat + test-user routes (`/dev-api/…`) — nothing to download |
| **Fichero.eu site** | `/wp-json/wp/v2/media?per_page=100` (74 items) + `/fr/6181-pilotes/`, `/en/6181-drivers/`, `/en/faq/`, all upload dirs | only **drivers** (`ShippingPrinter_3.1.4.500` Windows/macOS, `Linux.zip`), product images, the 6181 manual PDF. **No firmware .bin / .zip, no OTA section on the FAQ.** |
| **GitHub code search** (`gh`, user gueritta) | `FICHERO_6181 firmware`, `FICHERO_6181`, `Fichero6181`, `V3.0.0_YC`, `6181 firmware aiyin`, `Aiyin firmware bin`, `aiyin ota firmware`, `LuckPrinter firmware`, `luckjingle firmware` | only protocol docs and our own repo. No firmware image. `0xMH/fichero-printer` has the `1B 10` write-up but **no firmware file**; its updater stub `firmwareUpgrade()` throws "not implemented". |
| **Web search** (DDG lite) | `"FICHERO_6181" firmware`, `Fichero6181 firmware OR bin OR zip`, `Fichero 6181 firmware download`, `Fichero A4 6181 firmware mise à jour` | only driver pages / the Dilaaw desktop client. No firmware. |
| **D11 Pro official page** | `help.aiyin.com` article 73000639530 → `https://help.aiyin.com/helpdesk/attachments/73121179351` | **downloaded** (61 405 B zip). See §2. |

## 2. The one official AiYin binary we *did* get (D11 Pro — NOT the 6181)

`NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` → one `.bin`, **107 032 bytes**,
sha256 `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1`.

- Raw ARM Thumb, little-endian; loads at **0x01020000** (consistent with the APK's
  `UpdatePrinterESC` default start address; internal pointers like `0x0102e26d` at file
  offset 0x100 agree).
- Identity strings at file 0xc044: `V1.00\0  D11 Pro\0  2.3.4\0`; also `D110Ufw` at 0xc8bc
  and the IEEE-1284 ID `MFG:AiYin ;CMD:XPP,XL;MDL:D11 Pro;CLS:PRINTER;DES…` at 0x1a1ba.
- **No AiYin OTA container header** in this file: byte 0 is code (`49 48 00 47` = Thumb
  `…`), **no `0x18` magic at offset 0** — the `FirmwareUpdater.svelte` "modern firmware
  header 0x18 / version at 0x14–0x15" heuristic does **not** match this image. It is the
  raw application image the `1B 10` flow writes at start 0x01020000.
- Not encrypted/compressed; no signature block obvious at the end.
- **Not the 6181** — must not be flashed. Use is: format reference of the AiYin `1B 10`
  target image (what the 6181 bootloader would expect if a 6181 image ever appeared).

## 3. What this proves about "how to catch a 6181 image"

- The Fichero app's own check (`api.gj.luckjingle.com/api/sdk/check2` with our real
  `sn/mac/model/bluetoothname/softwareVersion`) says **"校验成功"** = up to date, so the
  vendor side currently has **nothing to serve** for this device. The `public/firmware`
  endpoint returning a bare success envelope for every selector — including real SN — is
  read as "no firmware row published" (as observed 2026-12-22), not a broken query: the
  machine catalog still answers normally on the same token.
- The API shape stays: a future 6181 OTA would appear as `data.media.files` from
  `GET …/public/firmware` (see `PROTOCOL-BOOTLOADER.md` "Distribution chain").
  **⟵ STALE (2026-12-31) — superseded.** The LuckJingle `public/firmware` flow is *not*
  the live route. The recovered contract is `POST /api/v1/firmware/latest → VersionBean.link`
  on the metaprint host; see `FIRMWARE-RESEARCH.md` §7.1. Do not treat `data.media.files`
  as the future-OTA shape.
- Watch points if we want to catch one later: re-poll `check2` / `public/firmware` with
  the real serial (both were exercised today and both were empty); the fichero.eu media
  API (WordPress) lists every uploaded file and currently has no firmware.

## 4. Artifacts — persisted (2027-01-01), the `/tmp` originals are gone

The working copies were written to `/tmp/fwsrc/…` during this pass; `/tmp` is volatile and
those paths no longer exist. The firmware bytes were persisted into the workspace:

- `downloads/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` (61 405 B, sha256 `2bf15ad088670c4d7d3974f846929ee10a5551bc93bc2f20004e84ba2bde38e5`)
  — the vendor attachment; unzips to the `.bin`
- `downloads/d11x/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` (107 032 B, sha256
  `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1`; same hash as
  `fichero-protocol-re/corpus/d11pro/…`)
- `downloads/d11pro.zip.404-HTML-NOT-A-ZIP` — a 404 HTML body, **not** a zip (the attachment
  download was retried without the Freshdesk hash and landed on the 404 page; renamed so it
  cannot be mistaken for an artifact); do not treat it as an artifact
- `corpus/d11pro/` in the repo mirrors the same `.bin` (study-only, see `corpus/README.md`)

Not persisted (and not recoverable from `/tmp`): `machines.json` (fichero machine catalog,
fetched 2026-12-29; the catalog is re-fetchable from the public `printing/v1/machine` endpoint),
`token.txt` (guest token, ephemeral by design), the `0xMH/fichero-printer` clone (a GitHub
repo; re-clone to recover), and the D11 Pro static audit JSON, which is still in the repo:
`recovered/latest/sources/ref-aiyin-d11pro-2.3.4-firmware-audit.json` (from 2026-11-16:
identity, 10 FF dispatch, diagnostic challenge, ring buffer).

## 5. Open / next

- No 6181 image, no 6181 source, no public `1B 10` bootloader.
- If a 6181 `.bin` ever appears, the D11 Pro file gives the expected shape (raw ARM image
  at 0x01020000, identity strings near the end, no header) — and the bootloader flow from
  `PROTOCOL-BOOTLOADER.md` is the writer.
- The LuckJingle `public/firmware` + `check2` re-poll **was** the only live channel that
  could flip this answer; nothing else on the web currently carries it.
  **⟵ STALE (2026-12-31) — superseded.** The authoritative channel is now the metaprint OTA
  (`POST /api/v1/firmware/latest`), and it is negative even authenticated (§7.1): the
  route returns an empty envelope for every model, so re-polling `public/firmware` is no
  longer the watch point. Remaining paths are a privileged/factory account or a
  non-metaprint vendor distribution channel.
