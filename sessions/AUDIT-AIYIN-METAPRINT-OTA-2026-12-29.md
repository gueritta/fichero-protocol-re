# AUDIT — AiYin MetaPrint (com.aiyin.metaprint) OTA endpoint via APK decompile

_2026-12-29. Follow-up to `sessions/AUDIT-YC3122-FIRMWARE-LEADS-2026-12-29.md` §1 item 14
("pull the AiYin app via ADB, jadx to find firmware endpoint"). Attempted on the Mac;
**the APK could not be obtained in this session, so no decompile, no endpoints, no query.**
Branch stopped as instructed — this file documents exactly where it stands._

## 1. Status

- **APK: NOT obtained.** No file on disk, no download succeeded.
- Decompile: not attempted (nothing to decompile). jadx/apktool are not installed on the
  Mac anyway; only `unzip`/`strings`/`java` are present, so the fallback plan was
  `strings classes*.dex | grep -iE 'firmware|ota|update|api.*aicloud|aiyin'`.
- Endpoint extraction: not performed.
- Read-only API query: not performed.
- **Nothing was flashed, written, or queried against any device.** Read-only web fetches only.

## 2. What was tried to obtain the APK

| Method | Result |
|---|---|
| Disk scan `find ~ -iname '*aiyin*' -o -iname '*metaprint*'` | **No `.apk` anywhere on the Mac.** Matches are all prior corpus artifacts: D11 Pro `.bin`, the two "Aiyin YC3122p Firmware and Tools.pdf" attachments, and the recovered LuckPrinter SDK sources. No file containing "metaprint" at all. |
| `adb devices` | `adb` is **not installed** on this Mac (`which adb` → not found); no device attached. |
| brew tools | `brew list` shows **no jadx, no apktool** (checked via `which` too). |
| curl → apkcombo.com (app page + search) | **HTTP 403** Cloudflare "Just a moment…" challenge. |
| curl → apkpure.com (app page + search, incl. `m.` mobile host) | **HTTP 403** Cloudflare challenge. |
| curl → apkmirror.com search | **HTTP 403** Cloudflare challenge. |
| curl → apk.support (app page + search) | connection failure (000), no data. |
| curl → uptodown search | HTTP 404 (no such path for "aiyin"). |
| curl → androidapksfree.com search | HTTP 403. |
| `visit_web` (built-in page fetcher) → apkpure search | **Works** where curl is blocked. Search for `com.aiyin.metaprint` returned a hit: app page `https://apkpure.com/aiyin/com.aiyin.metaprint`. |
| `visit_web` → the app page | Page renders: **the app exists on APKPure** (see §3). The "Download AiYin latest version apk" element is a page link, not a direct APK URL; the direct download was not reached before the interrupt. |

Conclusion: the Cloudflare challenge blocks every scriptable mirror from curl; only the
interactive-style page fetcher got through, and it stopped one step short of the actual
APK bytes.

## 3. What IS established (APKPure catalog metadata)

From `https://apkpure.com/aiyin/com.aiyin.metaprint` (fetched 2026-12-29):

- App: **AiYin** — "The thermal printer printing tool" (package `com.aiyin.metaprint`).
- Latest version: **2.6.6**, "Last updated on Dec 20, 2026".
- Developer listed: **Jiato**; uploaded by "Łâ Đo" (community upload).
- Requires **Android 7.0+**; category Tools; old versions 2.6.5 / 2.6.4 visible on the page.

This is a positive existence signal (the metaprint APK is publicly mirrored, and it is
under active release cadence as of Dec 2026), but **no APK bytes were downloaded**, so
there is no sha256, no dex, no strings, and no endpoint evidence to report.

## 4. Verdict

**Path 1 remains UNTESTED.** It is *plausible and now better-scoped*: the metaprint app
exists on APKPure at a known URL and is being updated (v2.6.6, 2026-12-20), so a future
session that gets past Cloudflare (real-browser automation, e.g. Playwright, or a physical
Android device with adb) can obtain it and grep the dex for an OTA host — possibly a
different backend than the Fichero app's LuckJingle API we already exhausted
(`FIRMWARE-SOURCE-SEARCH-2026-12-29.md`). But as of this session, **no evidence was
produced that changes the prior conclusion** ("no public 6181 firmware, nothing served by
the known endpoints").

## 5. What remains unknown

- Whether metaprint uses an OTA endpoint at all distinct from
  `api.fichero.luckjingle.com` / `api.gj.luckjingle.com` (the com.lj.fichero backends).
- If it does, whether that endpoint would serve a `FICHERO_6181` / YC3122-P row.
- APK sha256 and which backend hosts are actually embedded in the dex (not checked).

## 6. Next attempt (not executed)

1. Obtain the APK via the `browser` package (Playwright, real Chromium) on
   `https://apkpure.com/aiyin/com.aiyin.metaprint/download` (Cloudflare usually passes a
   real browser), or install `android-platform-tools` + attach a phone.
2. Record sha256; unzip; `strings classes*.dex | grep -iE 'firmware|ota|upgrade|update|http'`;
   follow any new API host with a read-only guest-token query for the 6181 (never flash).

## 7. Addendum (same session, main agent) — the app's API host IS visible without the APK

While re-checking the Play Store listing for `com.aiyin.metaprint`
(`https://play.google.com/store/apps/details?id=com.aiyin.metaprint&hl=en`, HTTP 200,
1,221,297 B saved to `/tmp/play_metaprint.html`), the page embeds the app's privacy-policy
URL, which exposes its backend host **`metaprint-api.iprtapp.com`**:

    https://metaprint-api.iprtapp.com/api/v1/agreement/preview?locale=en_US&type=PRIVACY_...

Read-only probes of that host (no auth, no writes):

| Request | Result |
|---|---|
| `GET /api/v1/agreement/preview?locale=en_US&type=PRIVACY_POLICY` | **200** — host is live |
| `GET /api/v1/firmware` | 404 |
| `GET /api/v1/ota` | 500 |
| `GET /api/v1/version` | 404 |
| `GET /api/v1/upgrade` | 500 |
| `GET /api/v1/device/firmware` | 500 |
| `GET /api/v1/resources/firmware` | 500 |

⇒ The metaprint backend is a real, separate host (`iprtapp.com`, i.e. IPRT — the same vendor
name that appears in the ShippingPrinter driver and the PSDK cross-check), **not** the
LuckJingle APIs. No firmware endpoint was confirmed by path guessing: the 500s are
generic handler errors for unknown routes, not evidence of an OTA API. The endpoint list
would have to come from the APK itself (step §6.1). This narrows §5's first unknown:
the backend host is different; whether it carries an OTA row for the 6181 is still unknown.

## 8. Second attempt (T1, same day) — APK still NOT obtainable; path 1 blocked by Cloudflare on every byte-serving host

_Executed on the macos node `core-1798182353567-92afc272e040454a9198d66a2980b059`. Read-only
HTTP only; nothing downloaded, nothing flashed, nothing written to any device._

### 8.1 Outcome

**No APK/XAPK bytes obtained. No sha256. No dex. No endpoint grep.** The metadata work in
§2–§3 and §7 stands; the Cloudflare wall now stands between us and the *bytes*, not just the
app page, and this was proven per-host rather than assumed.

### 8.2 Every fetch path tried, with status

| Path | Host | Result |
|---|---|---|
| Mac `curl` `/` | `apkpure.com`, `d.apkpure.com`, `tapi.apkpure.com`, `i.apkpure.com` | **403** (Cloudflare `cf-mitigated: challenge`, `Just a moment...`, 5.5 KB interstitial) |
| Mac `curl` `/b/XAPK/com.aiyin.metaprint?versionCode=81&...` | `d.apkpure.com` | **403** `cf-mitigated: challenge` (`HEAD` also 403) |
| Mac `curl` `/custom/com.apkpure.aegon-*.apk?_fn=...&as=...` (the signed link the DOM exposes) | `d.apkpure.com` | **403** `cf-mitigated: challenge` — the signature is not the gate, Cloudflare is |
| Mac `curl` `/` and `/b/...` | `api.pureapk.com` | **404** (reachable! but this host serves the *ad/RTB* API, not APKs — `/b/` is not a route here) |
| Mac `curl` `/b/APK/...` (plain-APK variant) | `d.apkpure.com` | **403** |
| Mac `curl` `apkpure.com/api/download?package=...` | `apkpure.com` | **403** |
| Mac `curl` alt hosts | `download.apkpure.com` **403**, `dl.` / `cdn.` **000** (no DNS), `static.apkpures.xyz` **404** | no mirror |
| `visit_web` (built-in fetcher, passes CF on pages) → app page / versions / download page | `apkpure.com` | **renders OK** (this is how §2–§3 got metadata). Confirms all available builds are **XAPK**, no plain APK: 2.6.6 XAPK 208.5 MB, 2.6.5 XAPK 225.4 MB, 2.6.4 XAPK 225.2 MB, 2.6.1 XAPK 204.5 MB, 2.5.1 XAPK 182.2 MB |
| `visit_web` → CDN download URL | `d.apkpure.com` | **empty body** (fetcher does not follow to the binary) |
| `download_file` → `https://d.apkpure.com/b/XAPK/com.aiyin.metaprint?versionCode=81&nc=arm64-v8a&sv=24` | `d.apkpure.com` | **HTTP 403** |
| Playwright `browser:goto` → download page (both `/download` and `/download/2.6.5`) | `apkpure.com` | **page renders** (title "Download AiYin 2.6.5 Android APK File"); DOM exposes `d.apkpure.com/b/XAPK/...` links |
| Playwright `browser:click` on the 2.6.4 Download anchor (real in-page click) | `d.apkpure.com` | **no download, no new tab, nothing in ~/Downloads** — the browser host is a remote Linux box, not this Mac |
| Playwright `browser:run_code` `fetch(CDN, {mode:'no-cors', credentials:'include'})` | `d.apkpure.com` | **opaque / failed** (network_requests shows `TypeError: Load failed` on the same URL) |
| Playwright `browser:run_code` hidden-`iframe` navigation to CDN | `d.apkpure.com` | **timeout, no load event** |
| `visit_web` mirrors | `apk.support` (both `/app/` and `/download-app/`) → **empty**; `apkfab.com` → **Cloudflare challenge**; `apkcombo.com` → **Cloudflare challenge**; `apkmirror.com` → **Cloudflare challenge**; `apkpure.net` → **403 Forbidden** | all dead |
| `visit_web` → `play.google.com/.../details?id=com.aiyin.metaprint` | Google Play | **renders** (the §7 route — metadata + sibling app IDs, listed below) — but Google Play does not serve APK bytes |
| Mac `curl` → `metaprint-api.iprtapp.com` agreement endpoint (re-check of §7) | iprtapp.com | **empty** from this node's fetcher this run (host itself is live per §7) |

Tooling on this Mac (unchanged from §2): `unzip`, `strings`, `curl`, `java` present;
**`jadx`, `apktool`, `baksmali`, `adb` all absent**, and no `*.apk` anywhere on disk
(`/tmp`, `~/Downloads` scanned — only prior corpus artifacts, incl. the §7
`/tmp/play_metaprint.html`, 1,221,297 B).

### 8.3 Verdict — path 1 is blocked from this Mac, definitively

The blocker is **Cloudflare's bot challenge on the byte-serving hosts** (`d.apkpure.com`,
`download.apkpure.com`, and every mirror). The challenge is not content-specific and not
signature-specific: the page HTML is reachable by the built-in `visit_web` fetcher and by
Playwright (they solve/are granted the challenge at the *page* level), but the **binary
CDN** is a separate Cloudflare zone that neither the Mac's `curl` (403 `cf-mitigated:
challenge`), nor the built-in fetcher (empty), nor the remote Playwright host (fetch
"Load failed", iframe timeout, click produces no file) can pass. And even if the remote
Playwright host *did* pass, it is a Linux box in the Operit cloud — a download there would
not land on this Mac.

There is also a second, smaller problem worth recording: **APKPure no longer serves a plain
APK for this app at all.** Every version from 1.8.3 through 2.6.6 is an **XAPK** (a zip of
split APKs + manifest, 180–225 MB). Even a successful download would have needed `unzip`
of the XAPK and then `unzip` of the base `.apk` inside it to reach `classes*.dex` — doable
with the tools present, but it means the target is the XAPK, not an APK.

### 8.4 What WOULD unblock it (in order of likelihood)

1. **Any host that isn't Cloudflare-fronted.** The apkpure mirror ecosystem is entirely
   behind Cloudflare; a mirror outside it (or an archive/CDN copy) would work from this Mac
   with plain `curl` + `unzip`. None was reachable this session.
2. **A real desktop browser with a full JS challenge solve and download handling**, running
   *on the Mac* (Chrome/Safari via AppleScript or a local Playwright with a headed
   Chromium), so the downloaded XAPK lands in `~/Downloads`. The remote Playwright host
   cannot deliver bytes to this machine. The `cf_clearance` cookie from the page zone does
   not transfer to the separate CDN zone across hosts, which is why the 403 persists despite
   the page rendering.
3. **The vendor's own distribution.** The app's backend is `metaprint-api.iprtapp.com`
   (§7) and the Play listing names the developer **Jiato** with support email
   `bioaxyz@gmail.com`; a release APK/XAPK from the vendor (site, OTA manifest, or the
   Play *sideload* path) would bypass APKPure entirely. Sibling app IDs seen on the Play
   page — `com.aiyin.hithereconnect`, `com.aiyin.corecreate`, `com.aiyin.config_wifi`,
   `com.aiyin.aiyinprintservice` (plus `com.ayprint.fyhd`, `in.kahub.labelexpert`) — are
   potential *other* entry points for a dex that names the OTA host, if any of them is
   fetchable.
4. **`adb` + a physical Android device** with the app installed (or a Play install):
   `adb pull` of the base APK is the oldest and most reliable route; it needs
   `adb` on the Mac (absent, per §2) and the phone.

Since the download path was attempted and failed, per the grinding limit this session
stops here. **Path 1 remains UNTESTED — the firmware endpoint is still unknown.**

## 9. Third attempt (Q2, 2026-12-31) — XAPK OBTAINED; OTA firmware endpoints extracted

_Executed on macos node `core-1798182353567-92afc272e040454a9198d66a2980b059` (verified
reachable:true, canExecute:true, currentNodeId == target). Read-only fetches only; nothing
flashed, nothing written to any device._

### 9.1 Outcome — bytes landed on the Mac, path 1 is UNBLOCKED

The blocker recorded in §8.3 was **not** Cloudflare per se, it was the *host*. APKPure has a
second, non-`apkpure.com` front door that is **not** behind the Cloudflare bot challenge and
that redirects its byte stream to a **Tencent COS bucket** (`data.winudf.com`):

    https://apkpure.net/aiyin/com.aiyin.metaprint/download   ->  302  ->
    https://d.apkpure.net/b/XAPK/com.aiyin.metaprint?version=latest  ->  302  ->
    https://data.winudf.com/XAPK/Y29tLmFpeWluLm1ldGFwcmludF84NF9lZTU1MjRlMA?filename=AiYin_2.6.6_APKPure.xapk&full_size=218666200&...

Plain `curl` on the Mac, browser UA + `Referer: https://apkpure.net/...`, streamed the full
`content-length: 218666200` bytes. The `d.apkpure.net` leg answers `302` (signs the COS URL);
the COS leg answers `206` for byte ranges, so an interrupted transfer resumes with a second
curl against the *location* URL (`-C -` against the 302 leg fails with "server doesn't
support byte ranges" — the range must be sent to `data.winudf.com`).

    ~/.local  ->  /tmp/metaprint.xapk

| Artifact | Bytes | sha256 |
|---|---|---|
| `/tmp/metaprint.xapk` (AiYin 2.6.6, versionCode 84, `AiYin_2.6.6_APKPure.xapk`) | 218,666,200 | `4bcaaad06057ab42ab66a7f92c8335e7fc5a33faa4369d5293f91f66d6b92d73` |
| `/tmp/mp_x/com.aiyin.metaprint.apk` (base APK, from the XAPK) | 90,401,571 | `ec10825ef0c1833e623c8de6341ed8fae09e89b91a9059a353f9b64ba47a606f` |
| `/tmp/mp_x/config.arm64_v8a.apk` (arm64 split, holds `libapp.so`) | 127,355,301 | `52af82f355c754da1157c1ace3517210b99ef76d6c430baf52d52e60f8035434` |
| `/tmp/mp_arm/lib/arm64-v8a/libapp.so` (Dart AOT, 35 MB) | 34,997,168 | — |

### 9.2 Every fetch path tried this run, with result

| Path | Host | Result |
|---|---|---|
| Playwright `browser:goto` download page + `run_code` DOM scrape | `apkpure.com` | **renders**; DOM exposes `d.apkpure.com/b/XAPK/com.aiyin.metaprint?...` only |
| Mac `curl` `/b/XAPK/com.aiyin.metaprint?version=latest` + browser UA + Referer | `d.apkpure.com` | **403** `cf-mitigated: challenge` (5.5 KB "Just a moment…") — unchanged from §8 |
| Mac `curl` `/custom/com.apkpure.aegon-3208537.apk?_fn=…&as=…&k=…` (full signed URL, all Sec-Fetch headers) | `d.apkpure.com` | **403** `Just a moment…` — signature is not the gate |
| Playwright `fetch(CDN, {mode:'no-cors', credentials:'include'})` | `d.apkpure.com` | **opaque** (status 0, blob 0) — the page zone's cookie does not cover the CDN zone |
| Browser-host identity probe: `fetch('http://127.0.0.1:8765/')` and `http://10.215.220.175:8765/` against a localhost server started on the Mac | — | **both `Load failed`** → confirms the Playwright host is the remote Linux box (`UA=X11; Linux x86_64`), NOT this Mac. Downloading there would never land here |
| `~/Downloads` re-scan | — | **empty of any apk/xapk** — the MCP browser never wrote a file on this Mac |
| Mac `curl` mirror sweep (`apkpure.net`, `apkfab.com`, `apkcombo.com`, `apkmirror.com`, `apk.support`, `apkmonk.com`, `apksos.com`, `apkfollow.com`, `androidapksfree.com`, `apksum.com`) | — | `apkpure.net` **200**, `apksum.com` 200, `androidapksfree.com` 301, rest 403/000 |
| **Mac `curl` → `apkpure.net` `/download` page** | `apkpure.net` | **200 (267 KB) — not Cloudflare-gated**, exposes `d.apkpure.net` links |
| **Mac `curl` → `d.apkpure.net/b/XAPK/com.aiyin.metaprint?version=latest`** | `d.apkpure.net` → `data.winudf.com` | **302 → 200, `application/xapk-package-archive`, 218,666,200 bytes — SUCCESS** (first attempt cut at 182 MB by a 90 s timeout; resumed with `-C -` against the COS location URL, `206`, +36.2 MB to completion) |

### 9.3 What the dex / Dart AOT actually contains — the OTA endpoints

The package is a **Flutter** app. The base APK's four `classes*.dex` hold only the platform
shell and third-party SDKs (HMS, Alipay, WeChat, camera, ffmpeg, onnxruntime) — **no app API
host, no `/api/v1/...` paths, and no `iprtapp` hit at all**. The Dart code is AOT-compiled into
`lib/arm64-v8a/libapp.so` inside the `config.arm64_v8a` split. Grepping that (byte offsets are
file offsets inside `libapp.so`, since it is a flat string table — there are no line numbers):

**Firmware / OTA endpoints (the answer we were after):**

| Endpoint | `libapp.so` byte offset |
|---|---|
| `/api/v1/firmware/latest` | 2,447,678 |
| `/api/v1/firmware/upgradeN` | 3,741,474 |

**API base hosts (`libapp.so` byte offsets):**

| Host | offset | role |
|---|---|---|
| `https://cprint-api.iprtapp.com` | 5,744,153 | **prod API base** |
| `https://cprint-api-stg.iprtapp.com` | — | staging |
| `https://cprint-api.aynapp.aiyin.com` / `.aiyinprinter.com.cn` / `.ai-yin.cn` / `.ai-yin.com.cn` (+ `-stg.`) | — | regional aliases of the same API |
| `https://analysis-api.iprtapp.com` (+ `-cn`, `-stg`) | — | analytics |
| `https://fs.iprtapp.com` | — | font/static assets (`/font-stroke/…`) |
| `https://oss.iprtapp.com`, `oss-proa/oss-prob/oss-deva.iprtapp.com` | — | object storage (icons, template images) |
| `https://aiyinprint.aiyin.com/` | — | vendor web |

**Query parameters the firmware call is built from** (string table, `libapp.so`):
`printerModel`, `firmwareVersion`, `firmwareType`, plus the response model `FirmwareBean`
(`FirmwareBean.fromJson`), and the UI strings "There is no firmware update version for the
current printer." / "Er is geen firmware-updateversie voor de huidige printer." — i.e. the call is
per-(model, current version) and the app shows a "no update" state when the server has no row.

Also present: `com.printer.sdk.operate.UpdateFirmware` in `classes2.dex` and
`classes3.dex` (the bundled Bluetooth-printer SDK's own upgrade path, with
`isValidFirmwareHeader` / `firmwareBytes` / `firmwareVersion`), and `@PJL FIRMWARE VERSION=`
(PJL printer-status query). Neither names a host.

**Note on `metaprint-api.iprtapp.com` (§7):** it does **not** appear anywhere in the app —
not in any `classes*.dex`, not in `libapp.so`, not in the Flutter asset JSON. The §7 host came
from the Play listing's privacy-policy URL (a web backend), and the app's own API base is
`cprint-api.iprtapp.com`. The `/api/v1/firmware/*` routes live on `cprint-api`, not on
`metaprint-api` — which is why §7's path guessing on `metaprint-api` returned 404/500.

**Model-name check:** `libapp.so` contains no `6181` / `YC3122` / `FICHERO` string. The
printer-model catalogue (`assets/flutter_assets/assets/beans/all_machine.json`, 267 KB) lists
non-Fichero models (P6, K911, M1S, A4 printer, Yesido SP11, BWBUP-PT01D, …) with
`bluetooth_prefix` values — FICHERO is not in it. This app is the *generic AiYin/IPRT* printer
app, **not** the Fichero app.

### 9.4 Read-only probes of the discovered endpoint (no auth, no writes)

| Request | Result |
|---|---|
| `GET https://cprint-api.iprtapp.com/api/v1/firmware/latest` | **404** `Not Found` (handler needs query params) |
| `GET …?printerModel=FICHERO&firmwareVersion=1.0` | **404** `Not Found` |
| `GET …?printerModel=6181&firmwareVersion=1.0` | **404** `Not Found` |

The 404 (not 500) says the host is live and routes exist, but the exact parameter set/format
(`firmwareType`? a device `sn`/`mac`? an auth header?) is not satisfied by a bare model+version
query. Determining the true contract would need either reading the request builder in the AOT
code (hard without `jadx`/`blutter`) or an authenticated session. **No firmware binary was
fetched and no device was touched.**

### 9.5 Verdict

**Path 1 is now RESOLVED at the discovery level.** The OTA surface is:

    base  https://cprint-api.iprtapp.com
    routes GET /api/v1/firmware/latest   (libapp.so @ 2447678)
           GET /api/v1/firmware/upgradeN (libapp.so @ 3741474)
    params printerModel + firmwareVersion (+ firmwareType); response model FirmwareBean

What is still **unanswered**: whether `cprint-api.iprtapp.com` serves a firmware row for a
FICHERO 6181 / YC3122-P device. Two things argue against it: (a) the model catalogue bundled
in the app does not list FICHERO at all, and (b) the host rejects the bare
model+version query. The vendor backend in §7 (`metaprint-api.iprtapp.com`) is a *different*
service and is not referenced by the app.

**Blocker removed:** the byte-serving path. Use `apkpure.net` (page) + `d.apkpure.net`
(302) + `data.winudf.com` (COS, supports ranges) with a browser UA and a `apkpure.net`
Referer — do **not** use `apkpure.com` / `d.apkpure.com` (Cloudflare 403).

**Next step that would finish this (not executed):** decompile `libapp.so` Dart AOT (blutter)
to read the request builder for `/api/v1/firmware/latest` and learn the exact auth header and
param encoding, then issue one read-only query for the 6181. Alternatively, a fresh read of
`libapp.so` around offsets 2,447,678 / 3,741,474 (the string table interleaves Dart names,
so the adjacent identifiers name the calling class).
