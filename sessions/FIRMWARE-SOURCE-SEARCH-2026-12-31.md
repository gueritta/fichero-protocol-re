# FIRMWARE-SOURCE-SEARCH — 6181 firmware image, second pass (2026-12-31)

> **Question:** is there a reachable, verifiable source of the **FICHERO_6181 / AiYin A4**
> firmware image (the artifact that would decode the 6-byte `FF 10 a b c d` report)?
> **Verdict: NOT OBTAINABLE.** No 6181/A4 image exists on any channel below. What *was*
> found for the first time: a vendor CDN that serves the shipping-driver family (with a
> `FICHERO 6181` device record, no `.bin`), the vendor's **public PSDK source** with
> example firmware images for *other* models, and a second AiYin-family `.bin` whose
> container is the same `BLZIB` shape a 6181 image would take.
>
> All work read-only: no binary executed, no device touched, no account created, no
> paywall crossed. Everything below was fetched 2026-12-31 (CET) from the Mac node.

## 1. Verdict

**Not obtainable.** Exhaustive negatives in §4; the three closest artifacts in §3.

- The 6181 has **no public firmware distribution** at all: not on the vendor site, not on
  the Fichero dealer site, not in any APK/XAPK, not in the shipping-driver installers, not
  in the OTA API, not on GitHub/grep.app, not on the Wayback Machine.
- The two **reachable** things that mention the 6181 are both *driver-side*:
  `ShippingPrinter` macOS `.pkg` (a `FICHERO 6181.ppd` + `rastertolabel` filter, no image)
  and the Windows `Shipping_Printer_Driver_3.3.6.624.exe` device table (a
  `FICHERO 6181 | USBPRINT\FICHERO_61811977` record among 1933 records, no image).
- The OTA route stays a dead end from the earlier pass (`metaprint-api…/firmware/latest`
  → `200 {"err":0}`, no `data`, for every model). Nothing in this pass contradicted that;
  see §4.8.

**Confidence:** every "reachable" claim in §2 was actually fetched on this node with the
size/sha256 shown (except where marked *not fetched*). Every "negative" claim is a URL that
was actually requested and its answer recorded.

## 2. Candidates (ordered by relevance)

| # | URL | type | size (bytes) | sha256 | reachable? | notes |
|---|---|---|---|---|---|---|
| 1 | `https://www.aiyin.com/vendor/download.php?file=Shipping_Printer_Driver_3.3.6.624.exe` | Windows updater/driver installer (PE32, Inno-style) | 12 185 888 | `dd1578dcfa6d2998ce6e33bec361b221e162ca2de27a8c7309066f8164fd7df2` | **yes**, no auth | Embeds a device-descriptor table (`<Driver name=… usbname=…>`), **1933 records**, incl. `FICHERO 6181` → `USBPRINT\FICHERO_61811977`. **No firmware `.bin`, no `.bin` refs, no upgrade code path.** Vendor site `Driver Download` page links it. |
| 2 | `https://www.aiyin.com/vendor/download.php?file=ShippingPrinter-Printer-Driver_macos_3.3.6.614.pkg` | macOS CUPS driver package | *not fetched* (HEAD 405; GET redirects) | — | yes (200 via redirect, see 4.1) | Same family as `ShippingPrinter-Printer-Driver_3.1.4.500` below. |
| 3 | `https://fichero.eu/wp-content/uploads/2025/10/ShippingPrinter-Printer-Driver_3.1.4.500.zip` | macOS `.pkg` in zip (CUPS driver) | 4 928 094 | `46b72a3fdaa914539be7b488aa834def7e40d92ef3c0a78565128b686d002e0f` | **yes**, no auth | The file we already had. Payload = 79 PPDs incl. **`FICHERO 6181.ppd`** (`*ModelName: "FICHERO 6181"`, `*cupsModelNumber: 24`, `*FileVersion: "3.1.4.500"`) + `rastertolabel` (Mach-O universal). **No `.bin`, no firmware bytes** (`strings` on the filter: only CUPS `printer-firmware-*` attribute names). |
| 4 | `https://fs.iprtapp.com/proc/aiyin/driver/win/BOE_Printer_Driver_3.3.6.562.exe` | Windows driver installer | 10 735 392 | `75c8bf115f016aad8b52d6964b9cf36d85bdcebb623c8965ce630b76e82f50c5` | **yes**, no auth | Linked from `aiyinprint.aiyin.com`. `BOE_Printer_Driver` — BOE-branded sibling (BWBUP-PT01D/PT02 PPDs). No `.bin`. |
| 5 | `https://fs.iprtapp.com/proc/aiyin/driver/mac/BOE-Printer-Driver_macos_3.3.6.562.pkg` | macOS driver pkg | 1 199 324 | `8d551348d1574c9afc699f4f0cdf31d287a50e8dbd23dea0fba1acbb1826c29e` | **yes**, no auth | Payload: `BOE/Filter/rastertolabel` + `BWBUP-PT01D.ppd`, `BWBUP-PT02.ppd`. No `.bin`. |
| 6 | `https://fs.iprtapp.com/proc/aiyin/android/latest/aiyin.apk` | Android app (AiYin metaprint) | 512 458 442 | *not fetched* (HEAD 200) | yes | Linked from the vendor landing page. Same app family as #7. |
| 7 | APKPure AiYin 2.6.6 XAPK (`com.aiyin.metaprint`) | Android XAPK | 218 666 200 | `4bcaaad06057ab42ab66a7f92c8335e7fc5a33faa4369d5293f91f66d6b92d73` | yes (earlier pass, `/tmp/metaprint.xapk`) | **Scanned this pass**: 2216 entries, large assets are fonts/images/onnx model; the only `.bin`-ish files are `DebugProbesKt.bin` (1.7 KB) and `AssetManifest.bin`. **No 6181/YC3122 string, no firmware blob.** |
| 8 | `https://www.aiyin.com/vendor/download.php?file=5-BEEPRT%20Printer%20Tool%20V6.02.zip` | Windows "Printer Tool" (firmware-able service tool) | 609 619 | `2da684d489749d0114c5a97518aeb3d136b75c86a53f119aa7bf99a602557534` | **yes**, no auth | `PrinterSetupUtility.exe` + `LibUsbDotNet.dll` + libusb-win32 DFU driver. Strings: `UpdateDFU`, `Update588ADC`, `UpdateADC`, `UpdateZIKU`, `FirmwareVersion`, `*.bin` file dialog. **This is an updater that takes a `.bin` you supply; it ships none.** No 6181 string. |
| 9 | `https://github.com/prtmax/psdk-examples` (clone, 324 MB) | vendor public PSDK examples | 324 MB | — | **yes**, no auth | `github.com/prtmax` = iprt/AiYin org (linked from `iprtapp.com/psdk`). Contains **example firmware images for other models** (not 6181): `jd250` `.bin`, `mc240v219/220.PRTU`, `x8prov1099hd.PRTU`, `by482ver436.PRTU`, `NN0000581_T61_V4.99RC_KTA_20260526.PRTU`, `DL-Q2 V1.12(.MH).PRTU`, `QR-888 …ALLAY`, `v138868/85.RM`, `zero_compressed.bin`. **No 6181, no Fichero, no YC3122.** |
| 10 | `https://raw.githubusercontent.com/prtmax/psdk-examples/main/ios-native-objectivec/AYPrinterDemo/AYPrinterDemo/Files/ota/JD_250WF_II2.07.36_20260807.bin` | **AiYin-family firmware image (other model)** | 1 128 226 | `6ac0a94d50c3196305179e94b5290b98ab994facb1052eb3cb937bef71478b49` | **yes** | Container: `7a6c69625f636f6d70726573736564 0a` = `"zlib_compressed\n"` + 22 zero pad + zlib stream at offset **32** → 2 261 316 raw bytes, head `0800001 0000000 52 544f53…` (`RTOS`), internal string `JD-250WF(X2600)`. **This is the container shape a 6181 image would take** (a 6181 `.bin` we ever get should be checked for this header). 217 × `FF 10` byte pairs occur in the *compressed* stream — accidental, not evidence. |
| 11 | `https://raw.githubusercontent.com/prtmax/psdk-examples/main/ios-native-objectivec/AYPrinterDemo/AYPrinterDemo/Files/ota/NN0000581_T61_V4.99RC_KTA_20260526.PRTU` | firmware, other model | 362 544 | `089f8982d84994ed12eb033c0e6a4e7fe55f152bc8a40a5377afec3b2f7e0f43` | **yes** | `.PRTU` = another AiYin container (head `88ea0120 45a10008 …`); format differs from the `.bin`. |
| 12 | `https://www.aiyin.com/software-download/` | vendor software page | — | — | **yes** | Links `fs.iprtapp.com/proc/labelexpert/…`, IPRT BarTender, and the BEEPRT Printer Tool (#8). **No firmware download section.** |
| 13 | `https://www.iprtapp.com/psdk/` | vendor **public SDK docs** (PSDK 69da2efa1040) | — | — | **yes** | Command reference (CPCL/ESC/ESC-POS/TSPL/RGB/EMAPI) + link to `github.com/prtmax/openapps`, `prtmax/psdk-examples`. `reference/compatibility` mentions "OTA 通用框架" (a generic OTA framework) but publishes **no firmware and no 6181 model table**. |
| 14 | `https://aiyinprint.aiyin.com/apps/landing/` | vendor app landing page | 12 107 | — | **yes** | Download links only (android apk, iOS, HarmonyOS, Windows/macOS drivers) — all on `fs.iprtapp.com`. |

`sha256` values are of the exact bytes fetched on 2026-12-31 by the Mac node (curl, browser UA).

### 2.1 The Fichero model record found in the vendor driver (new, but image-free)

From `Shipping_Printer_Driver_3.3.6.624.exe`'s embedded device table:

```
FICHERO 6181 | USBPRINT\FICHERO_61811977      (6 FICHERO lines total in the installer)
```

and from `ShippingPrinter-Printer-Driver_3.1.4.500`'s CUPS payload:

```
*FileVersion: "3.1.4.500"   *ModelName: "FICHERO 6181"   *cupsModelNumber: 24
```

These are **driver device-IDs**, not firmware. They confirm the model is still serviced by
the vendor in Dec 2026 — and that the vendor's *only* 6181 artefact anywhere is a PPD.

## 3. "Next best" (what is closest, and what is still missing)

1. **`BEEPRT Printer Tool V6.02` (#8)** — the vendor's own Windows service tool
   (`PrinterSetupUtility.exe`) with `UpdateDFU` / `Update588ADC` / `UpdateADC` / `UpdateZIKU`
   handlers and a `*.bin` picker. It is an **updater that would take a 6181 `.bin`**, and it
   talks USB-Direct via libusb-win32 (works with the bootloader identity `09e2:106d`
   exposed by the 6181 after `10 FF E0 AA AA`). **Missing: the `.bin` itself.** Nothing
   inside it names the 6181; the handler set is the four chip-serial-era DFU dialects, so
   it is not even certain to speak the 6181's `1B 10` frame format (our own
   `PROTOCOL-BOOTLOADER.md` is the only spec of that).
2. **`prtmax/psdk-examples` (#9/#10)** — the vendor's public PSDK repo, with working OTA
   examples and **real AiYin `.bin`/`.PRTU` images**. It gives the exact container
   (`"zlib_compressed\n"` + pad + zlib, or `.PRTU`) a 6181 image would arrive in, and the
   OTA helper headers (`AYOtaHelper.h`, `AYOtaHelperCPCL.h`). **Missing: any 6181/A4
   sample** — the repo's model set is JD-250WF, MC240, X8Pro, BY482, T61, DL-Q2, QR-888,
   v138868 — nothing from the `FICHERO_*` / YC3122 line. Its presence does not imply the
   6181 uses the same container.
3. **The vendor's OTA API + account class** (unchanged from the 2026-12-31 earlier pass) —
   `POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` with a valid token
   answers `200 {"err":0}` with **no `data`** for `FICHERO_6181`, for a lower version, for a
   control model, and for nonsense. Closed. The only way left through that door is a
   **privileged/factory account or an after-sales endpoint that is not in the app** — i.e.
   "needs privileged account, not self-serve". Do not pursue.

**Practical takeaway for the RE goal:** the 6181 firmware cannot be obtained; the
`FF 10` payload must be decoded from a **live overrun capture** on the device
(`sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md`) or from a service-tool `.bin` the vendor
would have to hand over. Do not expect the web to produce it.

## 4. Exhaustive negatives (each was actually requested this pass)

### 4.1 Vendor/family sites
| URL | result |
|---|---|
| `https://www.aiyin.com/` | 200 (578 799 B) — marketing site; nav → Driver Download / Software Download only |
| `https://www.aiyin.com/driver-download/` | 200 — 25 `vendor/download.php?file=…` links (drivers); **no firmware link** |
| `https://www.aiyin.com/software-download/` | 200 — Text2Label, BEEPRT Printer Tool, BarTender, Labеlexpert; **no firmware** |
| `https://www.aiyin.com/wp-json/wp/v2/search?search=firmware` | 200, 20 hits — all blog posts (marketing), **zero firmware files** |
| `https://www.aiyin.com/wp-json/wp/v2/search?search=6181` | 200, `[]` |
| `https://www.aiyin.com/wp-json/wp/v2/media` (offsets 0/100/200/300, 400 items) | 200 — **only images** (webp/png/jpeg/svg); no zip/exe/bin media at all |
| `https://www.aiyin.com/sitemap_index.xml` | 200 — 7 sitemaps (post/page/**download**/faq/product/…); `download-sitemap.xml` = **1.1 MB**, 39 unique EN download pages |
| `https://www.aiyin.com/download-sitemap.xml` | 200 — the 39 download entries are **all drivers + instruction manuals** (A4L driver, A40s/A4L manuals). grep `firmware|6181|fichero` → **0** (only `a4l` driver/manual + `a40s`) |
| `https://www.aiyin.com/wp-json/wp/v2/download?per_page=100` (custom post type `download`) | 200 — **39 entries**: drivers (Windows/macOS/Linux, by brand) + manuals; `search=6181` → `[]`, `search=FICHERO` → `[]`, `search=firmware` → `[]`, `search="A4 printer"` → 1 (A4L driver). **No firmware entry exists in the vendor's own CMS.** |
| `https://www.aiyin.com/wp-json/wp/v2/faq?search=6181|FICHERO|firmware` | 200 — `[]` for all three |
| `https://www.aiyin.com/wp-json/wp/v2/posts?search=6181` | 200 — `[]`; `search=firmware` → 16 blog posts (marketing) |
| `https://download.aiyin.com/…` (the Qiniu/R2 host a `vendor/download.php` link redirects to) | **403 AccessDenied** on `/` and `/Downloads/` (bucket-level; presigned URLs only — a bare key fetch is 403) |
| `https://download.aiyin.com/Downloads/*` guessed keys — 22 probes: `6181.bin`, `FICHERO_6181.bin`, `FICHERO_6181_V3.0.0_YC.bin`, `A4.bin`, `AiYin_A4.bin`, `FICHERO_6181.zip`, `firmware.zip`, `Firmware/`, `6181`, `FICHERO_6181`, … | **403 on every one** (bucket refuses unauthenticated reads; no positive hit, no way to enumerate) |
| `http://download.fy-hd.com/` (metaprint APK host from the landing page) | 403 AccessDenied (bucket root) |
| `https://www.ayprint.com/`, `https://www.ayprint.com/robots.txt` | no DNS (000) — `com.ayprint.fyhd`'s brand has no live site |
| `https://www.a-print.com/` | 200 (Wix, 811 KB) — unrelated brand |
| `https://www.aiyin.com/robots.txt` | 200 — only `Disallow /wp-admin/ …`, sitemap pointer |
| `https://www.aiyin.com/?s=firmware` | 200 (187 941 B) — same blog hits |
| `https://aiyinprint.aiyin.com/` → `/apps/landing/` | 302→200 — app + driver links (`fs.iprtapp.com`); **no firmware** |
| `https://store.aiyin.com/` | 200 but empty shell (ICP footer only) |
| `https://www.iprtapp.com/` | 200 — links `psdk/`, `hub.iprtapp.com`, `prtmax` GitHub, `aiyinprint`; **no firmware** |
| `https://hub.iprtapp.com/` | 200, 6 975 B — Next.js "爱印开放平台" shell; no content without JS |
| `https://help.aiyin.com/support/home` (Freshdesk) | 200 — solution folders exist (BEEPRT/A41-style drivers) |
| `…/support/search/solutions?term=6181` | 200 — **"Sorry! nothing found for 6181"** |
| `…/support/search/solutions?term=fichero` | **nothing found** |
| `…/support/search/solutions?term=firmware` | **nothing found** |
| `…?term=A4` | 6 articles — all driver-install articles, no firmware |
| `https://www.fichero.eu/` → `https://fichero.eu/` | 200 (145 398 B) — dealer site |
| `https://fichero.eu/en/6181-drivers/` | 200 (72 467 B) — **3 links, all drivers**: `Linux.zip`, `ShippingPrinter-Printer-Driver_3.1.4.500.zip`, `Shipping_Printer_Driver_3.1.4.500_new-1.zip`; grep for `firmware`/`update` in the page: **0 hits** |
| `https://fichero.eu/wp-json/wp/v2/media?per_page=100` (full) | 200 — ~74 items: **all images / 5 zips** (5622-6897 Windows v1.1.3.7, 5622-6897 macOS v2.0.8, ShippingPrinter 3.1.4.500, Shipping_Printer 3.1.4.500 new-1, Linux.zip). **No firmware, no bin.** |
| `…/media?search=firmware` | 200 `[]` |
| `…/media?mime_type=application/zip` | the 5 zips above only |
| `http://iprtax.com/` | no DNS (000) |
| `https://www.iprt.com/` | 200 (114 B blank) — unrelated squatter |
| `https://support.iprtapp.com/` | no DNS (000) |
| `https://aic|app|patch|ota|fw|oss|oss-labelix-intl.iprtapp.com/` | **no DNS** (curl 6) |
| `https://fs.iprtapp.com/` and `/?` | 403 (bucket root) |
| `https://fs.iprtapp.com/proc/`, `/proc/aiyin/`, `/proc/aiyin/driver/win/` … | 200 empty / 404 — bucket is `ayn-orbithub-cn-shenzhen.oss-cn-shenzhen.aliyuncs.com`; `?list-type=2` → **403 AccessDenied, anonymous not authorised to `oss:ListObjects`** → cannot enumerate; only guessable keys |
| `https://fs.iprtapp.com/proc/aiyin/firmware/`, `/ota/`, `/proc/firmware/` | **404** (NoSuchKey) |
| `https://fs.iprtapp.com/proc/aiyin/android/latest/version.json`, `aiyin.apk.json` | 404 |

### 4.2 Code / archives
| query | result |
|---|---|
| GitHub code search `FICHERO_6181` (63 hits) | only protocol repos: `0xMH/fichero-printer`, `gueritta/fichero-protocol-re`, `REVANOX/printhub` (`printhub/printers.py`), `casper-aurai/fichero-printer`, `Dilaaw/fichero-desktop` — **no firmware** |
| GitHub code search `Fichero6181` (21) | same set, docs only |
| GitHub code search `V3.0.0_YC` (21) | our repo + `Dilaaw/fichero-desktop` `examples/serve.rs` — no image |
| GitHub code search `aiyin firmware` (2076), `6181 firmware aiyin` (89), `luckprinter` (253), `metaprint firmware` (101) | protocol/SDK text only; **no firmware file, no `.bin` blob** |
| GitHub repo search `FICHERO 6181` | 3 repos: `JeanneD4RK/fichero-6181-cups`, `…-cups-docker` (tree: `driver/Linux.zip` — the same Fichero Linux driver, `scripts/install-driver.sh`, `NOTICE.md`), `gueritta/fichero-protocol-re`. **No firmware.** |
| GitHub repo search `aiyin model json`, `metaprint all_machine`, `6181 aiyin` | total_count **0** |
| grep.app `FICHERO_6181` | 2 hits: `Dejniel/TiMini-Print` `printer_models_unsupported.json` (`"unsupported_todo_luck_aiyin_a4_fichero_6181"`, prefix `FICHERO_6181`) and `0xMH/fichero-printer` `docs/PROTOCOL.md`. **No image.** |
| grep.app `IPRT psdk firmware` | 0 hits |
| `github.com/orgs/prtmax/repos` (the iprt/AiYin org) | 14 repos, none is a firmware repo (`psdk-examples`, `psdk-go`, `archive`, `runall`, `dio_log`, `matting`, `svg_to_png`, `share_plus`, `get_storage`, `colorocket`, `cocoapods-specs`, `photo_manager`×2, `frequent_answer_question_widget`). `psdk-examples` tree scanned: **no 6181/Fichero file** |
| `git clone prtmax/psdk-examples` + `grep -rli 6181|fichero` | hits are only `.so`/unicode escapes (`U+6181` in font tables) — **not a model reference** |

### 4.3 Wayback Machine
`http://web.archive.org/cdx/search/cdx?url=fichero.eu&matchType=domain&output=json` →
**429 Too Many Requests** (after a 45 s wait), then 200 with 501 rows; filtering for
`.bin/.zip/.exe/.pkg/.apk/firmware/upload` returns **only theme images and plugin JS** —
no firmware was ever archived from `fichero.eu`. (Same endpoint for `iprtapp.com` returned
an empty body.)

### 4.4 Search engines
`html.duckduckgo.com` (curl, POST): `"FICHERO_6181" firmware` → **No results found**.
`fichero 6181 firmware`, `aiyin 6181 firmware bin`, `iprt 6181 firmware`,
`YC3122 printer firmware bin`, `metaprint firmware download`, `aiyin A4 printer firmware` →
only driver pages (`fichero.eu/en/6181-drivers/`, `treexy.com/…/fichero-6181/`),
`aiyin.com/driver-download`, `help.aiyin.com` driver articles, `zhiqiandeng/Yc3122`
(GitHub), `ayinprinter.cn/download.html` (a different Chinese brand), and unrelated
`RW 6181` router pages. **No firmware link on any of them.** Bing (curl) → JS-gated, no
result markup.

### 4.5 Third-party driver databases
`https://treexy.com/products/driver-fusion/database/printers/shippingprinter/fichero-6181/`
→ 200; "1 available driver … Version 3.1.4.500 … 4.06 MB … INF `shippingprinternew.inf`",
"Download this driver with Driver Fusion". **Driver only, gated by Driver Fusion install,
no firmware.**

### 4.6 Fichero app / APK channel (re-check of the earlier pass's XAPK)
- `com.aiyin.metaprint` 2.6.6 XAPK (218 666 200 B, sha256 `4bcaaad0…`) is on disk at
  `/tmp/metaprint.xapk`; its base APK has 2216 entries. `libapp.so` strings contain
  `/api/v1/firmware/latest`, `/api/v1/firmware/upgradeN`, `FirmwareBean`, `firmwareVersion`,
  `firmwareType`, `firmware_id`, `downloadURL` — and hosts `cprint-api(-stg).iprtapp.com`,
  `metaprint-api(-cn).iprtapp.com`, `fs.iprtapp.com`, `oss*.iprtapp.com`, `store.aiyin.com`.
  **No 6181 / `FICHERO` model string, no `V3.0.0_YC`, no `YC3122`, no firmware file.**
- APKPure page `https://apkpure.com/cn/aiyin/com.aiyin.metaprint` renders (200 via
  `visit_web`) but the CDN bytes are Cloudflare-403 from this Mac (earlier pass §8.3);
  the `apkpure.net` front door (`d.apkpure.net` → `data.winudf.com`) is how the XAPK was
  obtained earlier and still 200/302.
- `apkcombo.com` → Cloudflare interstitial; `apkmirror` 403 (earlier pass).

### 4.7 Driver bundles scanned for an embedded image
- `ShippingPrinter-Printer-Driver_3.1.4.500.zip` → `ShippingPrinter.pkg` → xar payload:
  79 `*.ppd` + `Filter/rastertolabel`. `strings rastertolabel | grep -iE 'firmware|\.bin|6181'`
  → only CUPS `printer-firmware-name/-patches/-version` **attribute names**, no data.
- `BOE_Printer_Driver_3.3.6.562.exe` (PE32) — `unzip` fails (not a zip; Inno/NSIS-like);
  `strings | grep -iE 'firmware|upgrade|\.bin'` → nothing.
- `sp336624.exe` `strings | grep -oiE '[a-z_-]*\.bin'` → **zero** file-name hits.
- `sp314500.zip` (the original Fichero zip) → same as #3.

### 4.8 OTA API (unchanged)
`POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` with a valid AiYin account
token: `200 {"err":0}` and **no `data`** for `FICHERO_6181`, for a lower version, for a
control model (`Yesido SP11`) and for `unknown-model-xyz` → the service exposes no firmware
record to this account class. `/api/v1/firmware/upgradeN` → 500; `/api/v1/firmware/upgrade`
is a post-flash *outcome write*; OSS bucket `ayn-labelix-cn-shenzhen` → 403 AccessDenied.
See `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §12.10–§12.11. **Closed.**

## 5. What would change the answer

| Route | why it might work | what is needed |
|---|---|---|
| A vendor service/factory tool that *ships* a 6181 image | the vendor demonstrably has such tools (BEEPRT Printer Tool, IPRT PSDK); the PSDK repo ships images for 7 other models | a tool build whose `.bin` set includes an A4/6181 image — none found in the 3 tools we could fetch |
| Vendors' GPL/zouwu obligations | Yichip's YC3122 BSP is open (RT-Thread `bsp/yichip/yc3122-pos`), but the *printer application image* is proprietary | nothing published; no GPL firmware page exists on aiyin.com |
| Field service / after-sales endpoint | the OTA API answers only for an account class that gets rows | privileged vendor account — **not self-serve, stop** |
| Live overrun capture | works without any firmware (already the documented plan) | a `FF 10` frame from a forced overrun on the physical 6181 — see `sessions/FF10-OVERRUN-CAPTURE-PROCEDURE.md` |

## 6. Citations (all fetched 2026-12-31, CET; no archive.org copy exists for any of them)

1. `https://www.aiyin.com/driver-download/` — driver list incl. `Shipping_Printer_Driver_3.3.6.624.exe`, `ShippingPrinter-Printer-Driver_macos_3.3.6.614.pkg`, `shipping-Linux.zip`, `IPRT.zip`.
2. `https://www.aiyin.com/software-download/` — Text2Label, **BEEPRT Printer Tool V6.02**, IPRT BarTender, labelexpert.
3. `https://www.aiyin.com/vendor/download.php?file=Shipping_Printer_Driver_3.3.6.624.exe` — 12 185 888 B, sha256 `dd1578dc…`; contains `<Driver name="FICHERO 6181" usbname="USBPRINT\FICHERO_61811977" …/>` (1933 records).
4. `https://fichero.eu/en/6181-drivers/` — 3 driver links only.
5. `https://fichero.eu/wp-json/wp/v2/media?per_page=100` — 74 items, no firmware.
6. `https://www.aiyin.com/vendor/download.php?file=5-BEEPRT%20Printer%20Tool%20V6.02.zip` — 609 619 B, sha256 `2da684d4…`; `PrinterSetupUtility.exe` strings `UpdateDFU`, `Update588ADC`, `UpdateADC`, `UpdateZIKU`, `FirmwareVersion`.
7. `https://github.com/prtmax/psdk-examples` — 3169 tree entries; OTA samples `…/Files/ota/JD_250WF_II2.07.36_20260807.bin` (1 128 226 B, sha256 `6ac0a94d…`, container `"zlib_compressed\n"` + zlib@32 → 2 261 316 B, `RTOS`, `JD-250WF(X2600)`) and `NN0000581_T61_V4.99RC_KTA_20260526.PRTU` (362 544 B, sha256 `089f8982…`).
8. `https://www.iprtapp.com/psdk/` — PSDK 69da2efa1040 docs; `github.com/prtmax` org link.
9. `https://aiyinprint.aiyin.com/apps/landing/` — download links on `fs.iprtapp.com`.
10. `https://github.com/JeanneD4RK/fichero-6181-cups` — CUPS packaging of the same Fichero driver (`driver/Linux.zip`), no firmware.
11. `https://grep.app/api/search?q=FICHERO_6181` — 2 hits, both protocol/config text.
12. `https://treexy.com/products/driver-fusion/database/printers/shippingprinter/fichero-6181/` — driver 3.1.4.500 database entry only.
13. `http://web.archive.org/cdx/search/cdx?url=fichero.eu&matchType=domain…` — 501 rows, images/JS only.
14. `https://help.aiyin.com/support/search/solutions?term=6181|fichero|firmware` — nothing found.
15. `https://apkpure.com/cn/aiyin/com.aiyin.metaprint` — 2.6.6 XAPK listing (bytes via `apkpure.net`/`data.winudf.com`).
16. `sessions/AUDIT-AIYIN-METAPRINT-OTA-2026-12-29.md` §12.10–§12.11 — OTA API `200 {"err":0}` no `data` for every model.
17. `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-29.md` — first pass (LuckJingle API, Swagger, fichero.eu, GitHub, DDG, D11 Pro).

## 7. Artefacts on this Mac (scratch, not committed)

> **2027-01-01: all these `/tmp/…` paths are gone** (`/tmp` is volatile). What was worth
> keeping is now in `downloads/`: the two BEEPRT/PSDK-family archives
> `downloads/beeprt-portal/files/BEEPRT_AIYIN label printer SDK240223.zip` (the PSDK audit
> image, sha256 `cfaeafe5…`) and `downloads/ShippingPrinter-Printer-Driver_3.1.4.500.zip`
> (+ `downloads/extracted/…pkg`). The `.bin` candidates (`/tmp/ayfw/…`) were all negative
> for 6181 and are not persisted; they are re-obtainable from their vendor URLs.

`/tmp/sp336624.exe`, `/tmp/sp314500.zip`, `/tmp/sp314/`, `/tmp/tools2/` (BEEPRT tool),
`/tmp/fwsrc2/` (BOE exe+pkg), `/tmp/ayfw/` (jd250.bin, zero_compressed.bin, t61.prtu),
`/tmp/psdkex/` (clone), `/tmp/metaprint.xapk` + `/tmp/mp_x/` + `/tmp/mp_arm/` (earlier pass).
