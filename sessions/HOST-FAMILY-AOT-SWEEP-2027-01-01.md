# HOST-FAMILY + AOT ENDPOINT SWEEP + GITHUB CODE SEARCH — 2027-01-01

> Follow-up to the "would better tools / a better model change the answer?" triage. The two
> cheap actions that needed the Mac node (it was unreachable at the time):
> (a) a full endpoint re-extraction from the existing blutter tree, and (b) the GitHub
> **code**-search facet (needs auth — `gh` is logged in as `gueritta`).
> Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`. **READ-ONLY** — HTTP
> `POST`/`GET` probes only; nothing flashed, no device touched, no account created.

## 1. Bottom line

- **New regional host family found and closed.** `net_host.dart` builds the metaprint base from
  a 5-domain suffix list, producing `metaprint-api-cn.iprtapp.com`,
  `metaprint-api.aynapp.aiyinprinter.com.cn`, `metaprint-api-cn.aynapp.aiyinprinter.com.cn`
  (all three live). None of them had been probed on the firmware route. **All four metaprint
  hosts answer `POST /api/v1/firmware/latest` with `200 {"err":0}` — same tenant, same empty
  answer.** Lead closed.
- 227 unique `/api/...` routes extracted from the AOT. Only `/api/v1/firmware/latest` and
  `/api/v1/firmware/upgrade` are firmware routes; nothing else is firmware-bearing.
- GitHub code search (11 queries, first run ever for this facet): **no 6181 image, no source**.
  Two vendor-adjacent repos surfaced — `LuckJingle-XM/luck_print_sdk` (headers only, no OTA
  code) and `pawelchcki/labeler` (independent parallel RE project that reproduces our
  negatives).
- **Verdict unchanged: 6181 `.bin` not obtainable; `FF 10` payload stays open.**

## 2. The metaprint host family (new)

`asm/metaprint/net/net_host.dart`:

- the suffix list is a 5-element constant
  `[iprtapp.com, aynapp.aiyinprinter.com.cn, aynapp.ai-yin.cn, aynapp.ai-yin.com.cn, aynapp.aiyinprinter.cn]`
  (`0x1442030`, `0x144206c`, `0x144439c`, `0x1444430`, `0x1444468`, `0x155a5a0`, `0x155a5dc`,
  `0x155a7ec`, `0x155aa24`);
- two closures interpolate it: `0x1444124 "https://metaprint-api."` + suffix and
  `0x1444178 "https://metaprint-api-cn."` + suffix;
- `LocaleUtil::isForeign` picks `metaprint-api-cn.*` for the CN locale and `metaprint-api.*`
  otherwise (`0x1444340`), with `CacheUtil::getHostCustom` override.

`sprint`-built cprint list (`esc_config/logic.dart`, `esc_config/view.dart`):
`[https://cprint-api.iprtapp.com, https://cprint-api.aynapp.aiyinprinter.com.cn,
https://cprint-api.aynapp.aiyin.com, https://cprint-api.aynapp.ai-yin.cn,
https://cprint-api.aynapp.ai-yin.com.cn]` and the same five with `-stg`.

OSS list (`net_host.dart` `0x14423d4` / `0x1442478`):
`[https://oss-proa.iprtapp.com, https://oss-labelix-cn.iprtapp.com, https://oss-proa.aynapp.aiyinprinter.com.cn]`
and `[https://oss-prob.iprtapp.com, https://oss-labelix-intl.iprtapp.com, https://oss-prob.aynapp.aiyinprinter.com.cn]`.

### 2.1 DNS (2027-01-01)

| host | resolves to |
|---|---|
| `metaprint-api.iprtapp.com` | 8.217.255.194 |
| `metaprint-api-cn.iprtapp.com` | 43.109.215.36 |
| `metaprint-api.aynapp.aiyinprinter.com.cn` | CNAME `cluster-hk0.ali.iprtapp.com` (HK) |
| `metaprint-api-cn.aynapp.aiyinprinter.com.cn` | 175.12.98.104 (mainland) |
| `metaprint-api.aynapp.aiyin.com` / `.ai-yin.cn` / `.ai-yin.com.cn` / `.aiyinprinter.cn` | **NXDOMAIN** |

### 2.2 Probes — the whole family is the same tenant

`POST /api/v1/firmware/latest`, body
`{"modes":["TIP","FORCE"],"sn":"D4132W352613109","name":"FICHERO A4","model":"FICHERO_6181","firmware":"3.0.0","nn":"AA:BB:CC:DD:EE:FF","mac_address":"AA:BB:CC:DD:EE:FF"}`,
`Authorization: <the §12.10 metaprint token, still valid>`, both `x-locale` `zh_CN` and `en_US`:

| host | result (both locales) |
|---|---|
| `metaprint-api.iprtapp.com` | **200 `{"err":0}`** (baseline re-check) |
| `metaprint-api-cn.iprtapp.com` | **200 `{"err":0}`** |
| `metaprint-api.aynapp.aiyinprinter.com.cn` | **200 `{"err":0}`** |
| `metaprint-api-cn.aynapp.aiyinprinter.com.cn` | **200 `{"err":0}`** |

Same body/token against the cprint family and the staging tenant:

| host | result |
|---|---|
| `cprint-api.iprtapp.com` | 404 Not Found |
| `cprint-api.aynapp.aiyinprinter.com.cn` | 404 Not Found |
| `cprint-api-stg.aynapp.aiyinprinter.com.cn` | 404 |
| `coreprint-api-stg.iprtapp.com` | 400 `KICK_OUT / 请登入账户` (different realm, §12.11.4) |
| `cprint-api.aynapp.aiyin.com` / `.ai-yin.cn` / `.ai-yin.com.cn` | NXDOMAIN |

Bucket / auxiliary host roots (GET `/`):

| host | result |
|---|---|
| `fs.iprtapp.com/` | **403** AccessDenied (Aliyun OSS bucket) |
| `oss-prob.iprtapp.com/` | **403** AccessDenied |
| `oss-labelix-cn.iprtapp.com`, `oss-labelix-intl.iprtapp.com`, `oss-proa.aynapp.aiyinprinter.com.cn` | NXDOMAIN |
| `analysis-api.iprtapp.com/` | 200 `{"service":"spectra","status":"ok","version":"0.1.0"}` (analytics) |
| `store.aiyin.com/` | 200 storefront HTML |
| `aiyinprint.aiyin.com/` | 302 |

⇒ the "maybe the CN/HK host serves the CN-market 6181 firmware row" hypothesis is **negative**;
these are the same backend behind regional names.

## 3. Endpoint inventory — 227 unique `/api/...` routes

Reproducible:
`grep -rhoE '/api/[A-Za-z0-9_/{}.$:-]+' /tmp/mpb_out/asm /tmp/mpb_out/{pp,objs}.txt | sort -u`

- **firmware**: exactly two routes in 2.6.6 — `/api/v1/firmware/latest` and
  `/api/v1/firmware/upgrade`. `upgradeN` (the 500 route from the earlier pass) is **not** a
  literal in this build.
- **firmware-adjacent, examined and not a source**:
  - `/api/v1/version/latest` — app-version check, not firmware;
  - `/api/v1/oss/presigned` — `RequestUploadClient.getUploadFileUrl(filename)` (`net_client.dart`
    `0x142b19c`, body map `{filename}` → `OssBean`): an **upload** presign keyed by a
    client-supplied filename, no read/arbitrary-key path observed;
  - `/api/v1/device-app/{device/state,print-jobs,files/upload-token}` — cloud-print device API;
  - `/api/v1/cloud-print/*` (bind-device, device-token, devices, …), `/api/v1/public/device/info`,
    `/api/v1/device-prefix/list`, `/api/v1/scenario/model-scenarios` — all 404/500 in earlier passes.
- Everything else is app feature surface (templates, education, wrong-book, seal, tattoo, ….),
  unrelated to firmware.

## 4. GitHub code search — the facet that had never been run

`gh api search/code` (`gueritta`), 11 queries:

| query | total | firmware-relevant hit |
|---|---|---|
| `FICHERO_6181` | 65 | 0xMH/fichero-printer, our repo, `REVANOX/printhub`, `Dilaaw/fichero-desktop` — clients only |
| `Fichero6181` | 22 | same set + `casper-aurai/fichero-printer`, `TomasKliner/Fishero` (D11s clients) |
| `PR:BOOT_MODE` | 6 | **only our repo** |
| `luckprinter` | 254 | `LuckJingle-XM/luck_print_sdk`, `dimer47/PocketPrinter5890`, `ussdeveloper/niibot-ble-app`, `Traangas/LiDL-Mini-Pocket-Printer-ESP32`, `opentlp/opentlp`, `bookwyrm-builds/iocane`, … — clients / SDK headers |
| `iprtapp` | 52 | `prtmax/psdk-examples` (already known), domain lists |
| `NN0000007` | 30 | `pawelchcki/labeler` audit json + our repo |
| `D11Pro firmware` | 61 | same |
| `AiYinA4` | 16 | our repo / `fichero-webserver` only |
| `yc3122 firmware` | 128 | RT-Thread BSP copies, niimbot-wiki, our repo — no image |
| `aiyin firmware` | 2100 | clients (`remb0/label-studio`, ChiaraCannolee, 0xMH, InvCat, ussdeveloper, …) — no image |
| `FICHERO firmware` | 104 | Spanish "fichero" false positives + `hendr15k/fichero-printer` |

### 4.1 New repos inspected

- **`LuckJingle-XM/luck_print_sdk`** (124 files, `LuckBleSDK.framework` headers):
  tree grep for `firm|ota|.bin|updat|6181` → **0 hits**. No firmware, no update path.
- **`pawelchcki/labeler`** — an **independent parallel RE project** (Android + WASM, Rust core,
  "Fichero / D11s printers"). Same conclusions from the outside:
  - same D11 Pro image, same sha256 (`ddbeaec7…9cbb1`), own
    `docs/validation/aiyin-d11pro-2.3.4-firmware-audit.json`; its flasher screens that image
    out as a comparison sample; *"No real D11s firmware was obtained"*;
  - same LuckJingle metadata endpoint
    `https://api.fichero.luckjingle.com/api/apis/public/firmware` with query params
    `bluetooth_name, sn, model, version` — no firmware record returned;
  - *"does not resolve the `FF 10` discard payload"*; the four payload bytes *"should not be
    guessed"* — it only injects a synthetic `FF 10 01 00 00 00` in an emulator test;
  - ships an experimental SDK-derived flasher (bootloader frames/types/checksum/challenge,
    256-byte blocks, restart) for D11s — no 6181 image, no new `FF 10` evidence.
- `REVANOX/printhub` (51 files), `Dilaaw/fichero-desktop` (82 files) — clients only.

## 5. Verdict

| Question | State after this pass |
|---|---|
| 6181 firmware image obtainable? | **No** — same-tenant regional hosts closed; code search adds nothing; an independent project confirms from outside |
| `FF 10` payload semantics | **Open, unchanged** — no new evidence anywhere; 4 tested negatives + 2 static negatives stand |
| New lead worth a bench run? | **None** from this pass |

Nothing was flashed, written to any device, or registered.
