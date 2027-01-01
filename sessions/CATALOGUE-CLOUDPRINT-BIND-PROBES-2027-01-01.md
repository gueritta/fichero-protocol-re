# CATALOGUE READS + CLOUD-PRINT BINDING + SIBLING APPS — 2027-01-01 (NEXT-RUN prompt, leads 1–3)

> Follow-up to `NEXT-RUN-FIRMWARE-API-PROMPT.md` (the paste-able prompt whose leads 1–4 were the
> only API-side items left open in `FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §3).
> Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`. **READ-ONLY on the vendor
> side**: HTTP `GET`/`POST` probes only, one request per endpoint/hypothesis (plus explicit
> controls), nothing flashed, no device touched, no account created.
> Auth: the same metaprint account token as §12.10 (`/tmp/mp_token.txt`, not reproduced here).
> Headers on every probe: `x-locale: zh_CN`, `x-locale-fallback: en_US`, `x-time: <epoch_s/60>`,
> `x-platform: APP`, `x-app-version: 2.6.6`, `x-device-info: android`, `Authorization: <token>`.
> Host: `https://metaprint-api.iprtapp.com` unless stated.

## 1. Bottom line

- **Lead 1 (catalogue reads) — all five routes are LIVE and return real data**, but **none carries
  a firmware field**: no version, no `link`/`download_url`, no OTA state. New model metadata
  recorded below (notably: the `FICHERO_6181` model row exists in the A4 model-classification with
  `id 1346648368436350976`, and its device structure is 14 rows). **Lead closed.**
- **Lead 2 (device binding) — the surface is live and can be mapped, and the answer is that no
  free bind flow exists.** The server itself requires `device_secret` **or** `verify_code`
  (`400 设备密钥或验证码至少提供一个`); a code attempt is rejected generically
  (`400 设备不存在或无权限`) for the USB SN, the label SN and a nonsense SN alike. Both acceptable
  inputs are produced by the physical printer (BLE secret, or a code pushed to a *cloud-online*
  printer — `FICHERO_6181` has `ENABLE_NET='0'`). **Lead closed.**
- **Lead 3 (AiYin/LuckJingle siblings) — no new firmware endpoint or host.** `com.lj.fichero`
  1.1.23 (sha256 `8469847f…`) talks only to `api.fichero.luckjingle.com` /
  `api.gj.luckjingle.com` (both already closed); its AiYin updater lives in Java
  (`com.luckprinter.sdk_new.device.aiyin.*`, incl. `Fichero6181`) with **no** firmware URL;
  `com.dingdang.newprint` (Luck Jingle 2.7.25) is the same picture (Java SDK → the same two
  closed LuckJingle endpoints, §4.2). **Lead closed.**
- **Lead 4 (runtime capture)** — not attempted (needs the operator's phone); it is now the only
  untried item in the prompt's list, and it is an operator task, not a tool task.
- **Verdict unchanged: the 6181 `.bin` is not obtainable by this route.** `FIRMWARE-RESEARCH.md`
  §7.1/§7.2 stand; §7.3 records this pass.

---

## 2. Lead 1 — the five server-advertised catalogue reads (all live)

These paths come from the login's `data.access.backend` registry (`ACCESS-BACKEND-ROUTES-2027-01-01.txt`)
and had never been called. Three of the five are **not** in the 2.6.6 AOT client at all
(`query-capabilities`, `device/list`, `hardware/specifications`), so their contracts were only
discoverable by trying a plain authenticated `GET`; two are real client calls whose exact
`queryParameters` maps were re-read from the AOT before the probe:

| Route | AOT evidence (2.6.6 blutter tree) | Probe |
|---|---|---|
| `/api/v1/device-prefix/list` | `app_util.dart:7906` `NetClient::get`, mapper `<List<String>>`, no query params (`0x1751250`) | **200**, 761 B |
| `/api/v1/classification/structures` | `app_classification.dart:915` (`loadClassifications`, `queryParameters {parent, position:"HOME", model}`) and `:2200` (`loadPocketClassifications`, `{parent:"POCKET"}`), `NetClient::get`, mapper `List<ClassificationBean>` | **200** |
| `/api/v1/device/list` | not in the client | **200**, 742 050 B |
| `/api/v1/hardware/specifications` | not in the client | **200**, 256 773 B |
| `/api/v1/model-classification/query-capabilities` | not in the client | **200**, 251 975 B |

Raw responses kept in `/tmp/l1/*.json` (scratch, not committed). Shapes and content:

### 2.1 `/api/v1/device-prefix/list` → `{"err":0,"data":[<string>…]}` — 114 prefixes

`["PP","B20","Q2",…,"A40","A41",…,"FICHERO","A40 Pro",…,"A40a",…,"A40x",…,"A40s",…,"A40e",…,"A4L",…]`
— the Bluetooth/name **prefix** list only (no id, no attributes, no firmware). Confirms the
A40/`FICHERO` family naming (`FICHERO`, `A40a`, `A40`, `A40e`, `A40w`, `A40s`, `A40x`, `A40 Pro`).

### 2.2 `/api/v1/classification/structures` → `{"err":0,"data":[ClassificationBean…]}`

- `?parent=POCKET` → 16 top-level nodes (`POCKET_SEAL`, `POCKET_GRAFFITI`, `TODO`, `SCHEDULE`,
  `BUSINESSCARD`, `EXCHANGECARD`, …) — template categories.
- `?parent=&position=HOME&model=FICHERO_6181` → 5 top-level nodes
  (`TATTOO_TWO`, `COLOR`, `POCKET`, `A4`, `SIGN`), 26 685 B — the same 5 groups as with any
  model (the `model` param did not change the answer). Template taxonomy only — **no device or
  firmware record anywhere in it**.

### 2.3 `/api/v1/device/list` → 742 050 B, 4 391 property rows, 343 device names, 59 properties

**This is the real device-structure feed** (per-model capability rows, `device_id` = the model's
`id` in the catalogue):

- top properties: `PAPER_TYPE`, `COMMAND`, `DPI`, `ENABLE_COMPRESS`, `WIDTH_PRINT_HEAD_MAX`,
  `BT_TYPE`, `PRINT_AFTER`, `ENABLE_POSITION`, `ENABLE_ENABLE`, `ENABLE_NET`, `PRINT_AFTER_DOT`,
  `REVERSE`, `DENSITY_MAX/MIN`, `SPEED_MAX/MIN`, `OFFSET_*`, `LOW_BATTERY_VALUE`,
  `ENABLE_CALIBRATION`, `APP`, `CUSTOMIZED_MODEL`, `LOCATION`, … plus two firmware-adjacent ones:
  - `FIRMWARE_MIN` — **1 row only** (`MBP-16W` = `1.0.0`),
  - `FIRMWARE_MIN_15DENSITY` — 38 rows,
  - `IS_CHECK_VERSION` — 19 rows (values `0`/`1`); referenced in the client as attribute keys
    `FIRMWARE_MIN` / `FIRMWARE_MIN_15DENSITY` (`asm/metaprint/utils/attribute_util.dart:2081/2131`).
  - These are **gating thresholds / flags**, not a version record and not a download link.

**`FICHERO_6181` — 14 rows, `device_id = 1346648368436350976`** (this is the model's full device
structure as the server serves it):

| property | value |
|---|---|
| `CLASSIFICATION` | `A4` |
| `COMMAND` | `ESC` |
| `DPI` | `203` |
| `WIDTH_PRINT_HEAD_MAX` | `208` |
| `PRINT_AFTER_DOT` | `24` |
| `PAPER_TYPE` | `CONTINUE`, `HOLE` |
| `BT_TYPE` | `IVT` |
| `ENABLE_COMPRESS` | `1` |
| `ENABLE_POSITION` | `1` |
| `ENABLE_NET` | `0` (no network → no cloud path) |
| `ENABLE_ENABLE` | `1` |
| `REVERSE` | `0` |
| `CUSTOMIZED_MODEL` | `1` |

(Sibling `A40a`, `device_id 1196350579601969152`: same rows **minus** `CUSTOMIZED_MODEL`.
`FICHERO_5836`, `device_id 1265580447799316480`: 10 rows, `CLASSIFICATION SIGN`,
`PRINT_AFTER_DOT 72`, `ENABLE_COMPRESS 0`.)
**No firmware field of any kind** in the per-model device structure — no version, no link, no
`nn`, no OTA flag beyond the `FIRMWARE_MIN*` thresholds above (and `FICHERO_6181` has neither).

### 2.4 `/api/v1/hardware/specifications` → 328 paper/consumable specs

`{code, paper_model, paper_type, width/height, padding, cover, mask_link, purchase_url, …}`
— media catalogue (labels, `SIGN`, …). **No device or firmware record.**

### 2.5 `/api/v1/model-classification/query-capabilities` → 7 groups, capability trees

Groups: `AI`, `A4` (39 models), `POCKET` (27), `WRONG` (4), `SIGN` (23), `COLOR` (7), `TATTOO` (4).
The `FICHERO_6181` model row (A4 group, `seq 99`) is:

```json
{"barcode_img":"","bluetooth_prefix":"FICHERO_6181","customized_model":"1",
 "id":"1346648368436350976","img":"","name":"FICHERO_6181","seq":99}
```

Note it carries **no `capabilities` key** (nor `small_paper_width_capability`) — 28 of the 39 A4
models do (e.g. `A40a` and `A40` each have 22 capabilities) — and its `id` equals the
`device/list` `device_id`. `FICHERO_5836` is the same shape inside the `SIGN` group.
The only URLs in this payload are OSS icon/banner images (`oss-proa/oss-prob.iprtapp.com/*.png`).
**No firmware field.**

### 2.6 Lead 1 verdict

All five routes are account-readable and answer with real catalogues; **none exposes a firmware
version, an OTA state, or a download link** — the only firmware-adjacent data in the whole set is
the per-model `FIRMWARE_MIN` / `FIRMWARE_MIN_15DENSITY` threshold and `IS_CHECK_VERSION` flags
(rows for other models only). **Lead closed.**

---

## 3. Lead 2 — device-binding hypothesis (surface mapped, no free flow exists)

The account has never bound a printer (`cloud-print/devices` is empty). Every route below was one
request; contracts were read from the 2.6.6 AOT first.

| # | Request | Answer | Reading |
|---|---|---|---|
| 2.1 | `GET /api/v1/cloud-print/devices` (AOT `cloud.dart:2281`, `NetClient::get`, mapper `List<DeviceBean>`) | **200 `{"err":0}`** | no bound devices (expected) — same empty-envelope style as `firmware/latest` |
| 2.2 | `GET …/api/v1/cloud-print/devices` on `cprint-api.iprtapp.com` | **404** | the cloud-print routes live on the metaprint tenant, not on cprint |
| 2.3 | `POST /api/v1/cloud-print/check-device` `{name:"FICHERO_6181_BLE", printer_sn:"D4132W352613109"}` (AOT `printer_link_bottom_sheet/util.dart:1080`, body `{name, printer_sn}` → `CheckBean{bind,current_user_bind,name}`) | **200 `{"err":0,"data":{"bind":false,"current_user_bind":false}}`** | device free to bind — but see the control |
| 2.4 | same with nonsense SN `SN0000000001` (**control**) | **200** — **identical** | `check-device` is selector-insensitive → **it does not tell us the SN is known**; 2.3 carries no information |
| 2.5 | `POST /api/v1/cloud-print/device-token` `{"printer_sn":"D4132W352613109"}` (AOT `app_util.dart:2243`, `NetClient::post`) | **400 `{"err":1,"code":1,"msg":"设备未绑定"}`** | the device-token gate is **binding** |
| 2.6 | `GET /api/v1/device-app/device/state?refreshState=true&timeoutSeconds=10` (AOT `cloud.dart:2019`, `NetClient::getCloudPrint`) | **500 `{"err":1,"code":1,"msg":"无法访问"}`** | same "route unavailable" 500 as `public/device/info` — needs a bound device token |
| 2.7 | `POST /api/v1/cloud-print/bind-device` `{printer_sn, model:"FICHERO_6181", category:"A4", verify_code:"", bluetooth_name:"FICHERO_6181_BLE"}` (AOT `printer_link/cloud/logic.dart:417` = **`device_secret`** variant, `:750` = **`verify_code`** variant; body is `Map<String,String>` with keys `printer_sn, model, category, device_secret|verify_code, bluetooth_name`) | **400 `{"err":1,"code":1,"msg":"设备密钥或验证码至少提供一个"}`** | **the server itself requires `device_secret` or `verify_code` — there is no code-free bind flow** |
| 2.8 | `POST …/bind-device` with `verify_code:"000000"` (USB SN) | **400 `{"err":1,"code":1,"msg":"设备不存在或无权限"}`** | generic reject |
| 2.9 | same with the label SN `D4132W3S2613109` | **400** — identical | SN-form independent |
| 2.10 | same with nonsense SN `SN0000000001` (**control**) | **400** — identical | the message is **generic** → carries no SN information |
| 2.11 | `POST /api/v1/public/device/push-verify-code` `{"deviceId":"1346648368436350976"}` (AOT `printer_link/cloud/logic.dart:939`, `NetClient::postCloudPrint`; this is the "send the code to the printer" step — locale keys `print_verify_code_send_too_frequent`, `print_verify_code_daily_send_limit_exceeded`) | **500 `{"err":1,"code":1,"msg":"无法访问"}`** | the code-push path is unavailable (no bound cloud device; and the 6181 is a BT-only model: `ENABLE_NET='0'`, §2.3) |

**Where the two accepted inputs come from (AOT):**

- `device_secret` — a static string field (`StoreStaticField(0x1e0c)` at
  `asm/metaprint/plugins/printer.dart:2994`, inside `PrinterManager::onReceive`), built from bytes
  **received from the printer over BLE** (`_StringBase::createFromCharCodes`); it is then read by
  the bind body at `printer_link/cloud/logic.dart:0x1c0d00c`. **Only the physical printer can
  supply it.**
- `verify_code` — typed by the user in `DeviceCloudAddLogic.bindDevice` (empty ⇒ local
  `hint_code` toast, `0x1c0dbd8`); the app can ask the server to push one to the printer
  (`/api/v1/public/device/push-verify-code`), which needs the printer online in the cloud.

⇒ **No free (secret/code-free) bind flow exists.** Binding SN `D4132W352613109` is not possible
from the API alone; it is gated on the physical device (BLE secret or a cloud-online printer).
The follow-up step the prompt asked for ("bind, then re-run `firmware/latest`") therefore cannot
be reached. **Lead closed — device-holder boundary, not a paywall/PII boundary.**

---

## 4. Lead 3 — sibling apps, firmware endpoints only

### 4.1 `com.lj.fichero` (LuckJingle / Karsten, the Fichero-branded app) — 1.1.23

- Acquired from APKPure the same way as §9/§11 (§11.6 path):
  `GET d.apkpure.net/b/XAPK/com.lj.fichero?version=latest` → 302 → `data.winudf.com/XAPK/…`,
  104 447 904 B, sha256 **`8469847fd6ee07dc67a31f962be19d7664edfeba475ce5311fa418e13a08ef2d`**
  (matches the hash recorded in `audit/DEEPSEARCH-AUDIT-2026-12-31.md` §5.6). Scratch `/tmp/l3`.
- Split: `com.lj.fichero.apk` (base, `classes.dex` + `classes2.dex`) +
  `config.arm64_v8a.apk` (`lib/arm64-v8a/libapp.so`, 13 370 248 B, Dart AOT).
- **Dart side (`libapp.so` string table, 30 908 strings): no firmware surface at all** —
  `grep -i firmware` = **0 hits**; the only `/api/apis/...` literals are
  `app/flutter/{folder,label,public}`, `oss/upload/flutter`, `auth/{email_register,get_email_code,get_phone_code,password_login,phone_register}`,
  `printing`, `public`, `task-center{,/check-in}`, `thirdParty/asr`, `thirdParty/ocr/structure`.
  Hosts: `api.fichero.luckjingle.com`, `api.gj.luckjingle.com`, `test.fichero.luckjingle.com`
  — all three already closed (`sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md`).
- **Java side (the AiYin printer SDK is Java here, not Dart):**
  `com.luckprinter.sdk_new.device.aiyin.{Fichero6181,Fichero6181$1..4,AiYinA4Device,A40a,D11s,D12,D82S,D83,AiYinB24,AiYin4777}`,
  `com/…/aiyin/firmupdate/AiyinFirmwareUpdater`, `JFirmwareEncryptUpdate`, the model string
  `FICHERO_6181`, `com.lj.api.bean.FirmWare{,$MediaBean}`, the route literals
  `public/firmware` and `public/getAppUpdateInfo`, and
  `https://api.gj.luckjingle.com/api/sdk/check2` + `https://api.fichero.luckjingle.com/`
  (`…:443/api/apis/public/webview/appArticles/{1,2}`).
  **No other host, no download URL** — the updater is the local `1B 10` flasher already audited;
  the two network endpoints it can reach are the two already-closed LuckJingle ones
  (`public/firmware` empty envelope for every selector, `check2` = AsKey validator).

### 4.2 `com.dingdang.newprint` (Luck Jingle) — 2.7.25

- Acquired the same way: `GET d.apkpure.net/b/XAPK/com.dingdang.newprint?version=latest` →
  `Luck Jingle_2.7.25_APKPure.xapk`, 147 286 835 B, sha256
  **`ccac2bc3d998c1bf3631a246bcc65c272ee8d097be9fee953b404367d1dcb362`** (this is the artifact as
  served; the audit already noted the published hash for this package is wrong). Split: base APK
  (5 dex) + `config.armeabi_v7a.apk` (`lib/armeabi-v7a/libapp.so`, Dart AOT). Scratch `/tmp/l3`.
- **Dart side — no firmware surface** (`grep -i firmware` = 0 on 50 139 strings). `/api/apis/...`
  routes are the same LuckJingle set as §4.1 plus `/api/apis/app/ai/chat/*`,
  `membership/status`, `recharge/balance`, `public/appConfig`, `public/article`. Hosts:
  `api.fichero.luckjingle.com`, `api.gj.luckjingle.com`, `test.fichero.luckjingle.com`.
- **Java side — same two closed channels.** `public/firmware` with its query builder fragment
  `&version=2&firmwareVersion=&sn=&phoneModel=&printerType=&sdkVersion=&systemVersion=&userEmail=&userFrom=2&userId=`
  (the endpoint closed in `FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §1 row 1) and
  `https://api.gj.luckjingle.com/api/sdk/check2` (§1 row 2). The SDK's OTA classes are all local
  BLE flashers: `LJFirmwareUpdater`, `LJFirmwareEncryptUpdater`, `LJFirmwareNoEncryptUpdater`,
  `YXFirmwareUpdater`, `HYFirmwareUpdater`, `com.luckprinter.sdk_new.device.aiyin.firmupdate.AiyinFirmwareUpdater`;
  the model string `FICHERO_6181` is present. Extra hosts are support/AI, not firmware:
  `api.website.luckjingle.com` (notice/ticket), `aikefu.luckjingle.com` (customer service),
  `tattoo.luckjingle.com` (preview).
- **No new firmware endpoint or host.**

### 4.3 `com.aiyin.corecreate` — nothing new reachable

Already decompiled in the §11 pass (`/tmp/q1b/cc_arm/lib/arm64-v8a/libapp.so`): its firmware
routes are exactly `/api/v1/firmware/latest` + `/api/v1/firmware/upgradeN`, hosts
`cprint-api.*` (+ `-stg`, `coreprint-api-stg.iprtapp.com`) and the metaprint hosts. Every one of
those combinations has now been probed (§11.5, §12.5, §12.8.3, `HOST-FAMILY-AOT-SWEEP-2027-01-01.md` §2.2):
`cprint-api` 404s the route for a known model too; `coreprint-api-stg` accepts the parameter shape
and stops at the auth check (`KICK_OUT`) — a different auth realm, the metaprint token does not
cross. No new host, no new route, no reachable tenant.

---

## 5. What this closes / what is left

| Item | State after this pass |
|---|---|
| `access.backend` catalogue reads (5) | **closed** — live, real data, no firmware field (§2) |
| cloud-print binding surface | **closed** — mapped; server requires `device_secret`/`verify_code`; no free bind; device-token and device-app routes need a bound device (§3) |
| `com.lj.fichero` firmware endpoints | **closed** — Dart side has no firmware route; Java side reaches only the two already-closed LuckJingle endpoints (§4.1) |
| `com.dingdang.newprint` firmware endpoints | **closed** — same two already-closed LuckJingle channels, no new host (§4.2) |
| `com.aiyin.corecreate` | **closed** — no new route/host; its `upgradeN` is 500/unavailable on the live tenant (§4.3) |
| **Runtime capture** (official app on a phone, paired printer, proxied update check) | **UNTRIED — the only item left**; needs the operator's phone |

**Nothing was flashed, no device was written, no account was created, no credential was guessed
beyond single labelled controls.**

## 6. Verdict

The firmware image is still **not obtainable** through the web-API surface. Three of the four
untried leads in `FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md` §3 are now closed, each with a
definitive server-side reason, and the fourth (runtime capture) is an operator-phone task.
`FIRMWARE-RESEARCH.md` §7 is updated with this pass.
