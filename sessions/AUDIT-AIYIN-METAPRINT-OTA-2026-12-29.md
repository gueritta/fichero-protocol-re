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

> **2027-01-01: the `/tmp/…` paths named throughout §9–§12 no longer exist** (`/tmp` is
> volatile; the 218 MB XAPK, its splits and the blutter output were never committed and are
> not persisted). The hashes below remain the identity record: the XAPK is re-obtainable
> from `apkpure.net` per this section's recipe. Only the small text artifacts that were
> needed by the repo live in it (`sessions/firmware-corpus` equivalents do not exist for this
> pass).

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

---

## 10. Firmware request-builder contract — plain-binary read of `libapp.so` (blutter capped)

_Executed on macos node `core-1798182353567-92afc272e040454a9198d66a2980b059`. READ-ONLY;
scratch in `/tmp` only; this section is the **fallback** path — the blutter path was capped at
the orchestrator's request (its from-source Dart-VM build had reached ~228/640 object files
but was still far from running), so this pass reads the Dart AOT string table directly around
the known offsets. Nothing flashed, no host written._

Target binary: `/tmp/mp_arm/lib/arm64-v8a/libapp.so` (34 997 168 B, arm64 AOT, compressed
pointers — the metaprint 2.6.6 split). The string table is **flat** (no line numbers; Dart
class/function names and string literals are interleaved), so offsets below are file offsets
and adjacent identifiers here are *neighbours in the table*, not code-ordering proof.

### 10.1 Confirmed anchors (reproduces §9.3 exactly)

| Symbol | File offset in `libapp.so` |
|---|---|
| `/api/v1/firmware/latest` | 2 447 678 |
| `/api/v1/firmware/upgradeN` | 3 741 474 |
| `https://cprint-api.iprtapp.com` | 5 744 153 |
| `printerModel` | 2 612 916 |
| `firmwareType` | 3 633 307 |
| `firmwareVersion` | 3 797 173 |

Each of `printerModel` / `firmwareType` / `firmwareVersion` occurs **exactly once** in the whole
binary, i.e. each is the single canonical field name of the firmware request (they are not
shadowed by other features). They are the request *query-param* names (server-side names, as
§11.5 showed the hander rejects shapes lacking the right params with `请求参数错误`).

### 10.2 Response model `FirmwareBean` — schema recovered

`FirmwareBean` occurs at 3 085 996 and `FirmwareBean.fromJson` at 3 311 436 (the
`fromJson` factory = the server → app deserialiser). The download field and its neighbour:

| Symbol | File offset | meaning |
|---|---|---|
| `download_url` | 5 979 164 | the firmware **file** URL field (the actual `.bin` payload location) |
| `modelId` | 5 979 580 | adjacent — a model identifier in the same response block |

So `FirmwareBean` carries **`download_url`** (+ `modelId` and the version fields). The firmware
**binary is not returned inline** — the handler returns a JSON envelope whose `download_url`
points at the payload, which (given §9's `oss*.iprtapp.com` / `fs.iprtapp.com` buckets) is a
COS/object-storage object, fetched by a **second GET** to that URL. This resolves the "what does
the firmware call return" question from §9.5: metadata JSON first, then a plain file GET.

### 10.3 Network layer + feature version gate

The host sits immediately after the network-config source path and a version gate:

    package:metaprint/net/net_overrides.dart   @ 5 744 106
    featureapiversion                          @ 5 744 125
    https://cprint-api.iprtapp.com             @ 5 744 153

`featureapiversion` is the per-feature API-version switch that gates the request shape in
`net_overrides.dart` — i.e. the endpoint contract is **version-tagged** and the app-level
version sent to the server may be required for the handler to accept the call (consistent with
§11.5's `coreprint-api-stg` returning bare `请求参数错误` for every hand-crafted shape). This is
the single most likely missing piece of the parameter contract.

### 10.4 Verdict for §10

- **Request** = GET (the route names `…/latest` / `…/upgradeN` and the `FirmwareBean.fromJson`
  deserialiser are pull semantics) against `cprint-api.iprtapp.com`, query params
  `printerModel` + `firmwareVersion` + `firmwareType`.
- **Response** = JSON `FirmwareBean` whose **`download_url`** field names the actual firmware
  binary; the binary is then fetched by a second plain GET from that (object-storage) URL.
  `modelId` is a co-field in the same bean.
- **Still unresolved** (would need blutter/Dart-AOT code, not reachable by string offsets): the
  exact HTTP method/headers, whether `featureapiversion`/`firmwareType` are mandatory, and any
  auth/sign. The `coreprint-api-stg` 400 from §11.5 proves a live handler but an unsatisfied
  shape; **no firmware binary was obtained**, and no device was touched.
- On FICHERO 6181 specifically (§11 corrected §9.3): the model key **is** `FICHERO_6181` and it
  **is** in the shared catalogue, so the `printerModel=FICHERO_6181` query is the *right* key —
  the remaining unknown is purely the version/feature/auth parameters, not the model name.

---

## 11. Fourth pass (Q1b, 2026-12-31) — the AiYin/IPRT **siblings**; and a CORRECTION to §9.3

_Executed on macos node `core-1798182353567-92afc272e040454a9198d66a2980b059`
(verified reachable:true, canExecute:true, currentNodeId == target). HTTP GET only; nothing
flashed, no device written. All APK/XAPK bytes and unzip output live in `/tmp/q1b` only._

### 11.1 Bottom line — TWO findings, one of them corrects §9

1. **CORRECTION to §9.3.** §9.3 states "the model catalogue … does NOT list FICHERO" and
   "`libapp.so` contains no `6181` / `YC3122` / `FICHERO` string". **Both statements are wrong.**
   The metaprint asset `assets/flutter_assets/assets/beans/all_machine.json` (266 966 B,
   sha256 `a3b816f406ff78f65a697c4fc7bd1ff6dec2044fc194fdf3276ab6d2901914ee`) **does** contain a
   FICHERO row, and `lib/arm64-v8a/libapp.so` **does** contain the bare token `FICHERO`
   (offset 3 427 968). The earlier pass almost certainly grepped for the model string in a way
   that missed the JSON (or read a truncated extract); re-extracted directly from
   `/tmp/mp_x/com.aiyin.metaprint.apk`, both hits reproduce. Details in §11.3.
2. **The FICHERO companion app is `com.aiyin.corecreate` (“CoreCreate”).** It ships its own
   `all_machine.json` — **byte-identical** to the metaprint one (same 266 966 B, same sha256) —
   which is where `FICHERO_6181` / `FICHERO_5836` live. So the AiYin catalogue-wide model list is
   shared across the AiYin/IPRT Flutter apps; CoreCreate is **not** a distinct Fichero-only
   build, but it *is* the sibling that carries the FICHERO rows. Its OTA surface is the same
   family as metaprint's: `cprint-api.iprtapp.com` + `/api/v1/firmware/latest` /
   `/api/v1/firmware/upgradeN`, plus a **`coreprint-api-stg.iprtapp.com`** host not present in
   metaprint.

### 11.2 Sibling-by-sibling (all six IDs from the prior audit, plus three discovered in passing)

Every page fetched from the unblocked `apkpure.net` front door (browser UA, `Accept-Language:
en-US`). The `/x/<pkg>` form 404s/410s for most; the canonical `/slug/<pkg>` form is reached via
the 301 `location:` of `/x/<pkg>`. Store-page keyword scans are over the **rendered text** of the
listing (description, version, package, SHA-256 block).

| Package ID | Store slug | App name / dev | What it is | FICHERO in listing? |
|---|---|---|---|---|
| `com.aiyin.hithereconnect` | n/a — `/x/` → **404** | — | **Not on APKPure** (no listing). Dead ID for this purpose; nothing to download | n/a |
| `com.aiyin.corecreate` | `/corecreate/com.aiyin.corecreate` | **CoreCreate** — Jiato, v1.0.0, 165.2 MB, 2026-12-03 | AiYin/IPRT Flutter label-printing app (“Powerful editing and printing software”) | listing text: **no** — but its **bundled asset yes**, see §11.3 |
| `com.aiyin.config_wifi` | n/a — `/x/` → **410 Gone** | — | **Removed from APKPure**; a Wi‑Fi config utility, no app product page | n/a |
| `com.aiyin.aiyinprintservice` | `/ay-swiftprinter/com.aiyin.aiyinprintservice` | **AY SwiftPrinter** — Jiato, v1.0.7, 1.6 MB | Android print-service plug-in (USB/BT/network print for photos & PDF), 1.6 MB — a service, not an editor/OTA client | **no** |
| `com.ayprint.fyhd` | `/metaprint/com.ayprint.fyhd` | **MetaPrint** — Jiato, v1.5.4, 67.9 MB, **2024-08-09** (old) | Independent app, **different package** from `com.aiyin.metaprint`, but APKPure filed it under the `metaprint` slug | **no** |
| `in.kahub.labelexpert` | `/label-expert/in.kahub.labelexpert` | **Label Expert** — Jiato, v2.1.3, 126.9 MB, 2026-11-20 | Thermal/label printer tool (“Support courier printing. Thermal printer.”) | **no** |

Three further Jiato/AiYin print packages surfaced as “more from this developer” on those pages
and were listed for completeness only (no bytes pulled):

| Package ID | Store slug | App |
|---|---|---|
| `in.kahub.shiprinter.pro` | `/shipping-printer-pro/in.kahub.shiprinter.pro` | Shipping Printer Pro |
| `in.kahub.fgdsp` | `/shipping-printer/in.kahub.fgdsp` | Shipping Printer |
| `com.fyhd.deliprint` | `/printybunny/com.fyhd.deliprint` | PrintyBunny |

The **same developer “Jiato”** publishes all of `com.aiyin.metaprint`, `com.aiyin.corecreate`,
`com.aiyin.aiyinprintservice`, `in.kahub.labelexpert`, `in.kahub.shiprinter*` and
`com.ayprint.fyhd` — i.e. the whole AiYin/IPRT print stable is one publisher account.

An APKPure **search** for `fichero` (GET `https://apkpure.net/search?q=fichero`, 200) returns
exactly **one** app: `/fichero-printer-crafts-co/com.lj.fichero` “Fichero Printer - Crafts & Co”
(dev **Karsten International**) — the already-known LuckJingle app
(`api.fichero.luckjingle.com`). **No AiYin/IPRT sibling is branded “Fichero”.**
The developer page `apkpure.net/developer/jiato` is 404, so no full publisher listing was
available; the sibling set above is what the cross-links exposed.

### 11.3 The FICHERO model entry — file evidence

**Source asset** (identical bytes in both apps):

    assets/flutter_assets/assets/beans/all_machine.json   266 966 B
    sha256 a3b816f406ff78f65a697c4fc7bd1ff6dec2044fc194fdf3276ab6d2901914ee
    -> /tmp/mp_x/com.aiyin.metaprint.apk   (offset of "FICHERO_6181" = 27 375)
    -> /tmp/q1b/cc_x/com.aiyin.corecreate.apk (same offset 27 375, same sha256)

Top-level structure: a JSON array of **6** category objects, each
`{id,name,code,img,barcode_img,seq,state,capabilities[],models[]}`; **92** models in total
(category codes include `A4`, `SIGN`, `HOME`/`WEB`). The FICHERO rows are:

```json
{ "id": "1346648368436350976",
  "name": "FICHERO_6181",
  "bluetooth_prefix": "FICHERO_6181",
  "capabilities": [],
  "small_paper_width_capability": [],
  "customized_model": "1" }
```

— found under the **A4 printer** category (name `A4打印机`, code `A4`), and:

```json
{ "id": "1265580447799316480",
  "name": "FICHERO_5836",
  "bluetooth_prefix": "FICHERO_5836",
  "capabilities": [],
  "customized_model": "1" }
```

— under the **label/marking printer** category (name `标记打印机`, code `SIGN`).

**Model key = `FICHERO_6181`.** That is *both* the `name` and the `bluetooth_prefix` field value
(no separate numeric id in the catalogue; the `id` is a snowflake-style catalog key, not the
device model number). `customized_model: "1"` and empty `capabilities` — the row is a bare
placeholder with no capability list, consistent with a device added to the catalogue but not
fully productized.

**`libapp.so` side:** in metaprint's `lib/arm64-v8a/libapp.so` (34 997 168 B) the bare token
`FICHERO` occurs **once**, at file offset **3 427 968**, inside the Dart string table between
`_initAsyncStar@5048458` and `Flag: Clipperton Island` — i.e. a plain Dart string literal, not
a host or a route. CoreCreate's `libapp.so` (28 640 176 B, sha256
`3271e19a7a83482206426bcb5fc0ff133d7954683b2c6319b7fe8856ff04779a`) contains **no** `FICHERO`,
no `6181`, no `YC3122`, no `Y3122` — it reads the model row from the JSON asset instead.

### 11.4 OTA surface of CoreCreate (the FICHERO-holding sibling)

`libapp.so` string table of `com.aiyin.corecreate` (byte offsets are file offsets in the AOT
string table; the file is flat, no line numbers):

| Item | Value | Offset in CoreCreate `libapp.so` |
|---|---|---|
| route | `/api/v1/firmware/latest` | 2 261 980 |
| route | `/api/v1/firmware/upgradeN` | 3 485 476 |
| prod API base | `https://cprint-api.iprtapp.com` | 4 323 316 |
| staging-only host **new vs metaprint** | `https://coreprint-api-stg.iprtapp.com` | present (unique host list) |
| regional prod aliases | `cprint-api.aynapp.ai-yin.cn` / `ai-yin.com` / `aiyin.com` / `aiyinprinter.com` / `aiyinprinter.com.cn` (+ `-stg.`) | — |
| also present | `metaprint-api.iprtapp.com`, `metaprint-api-cn.iprtapp.com`, `analysis-api*.iprtapp.com`, `fs.iprtapp.com`, `oss-proa/prob.iprtapp.com`, `oss-labelix-{cn,intl}.iprtapp.com`, `store.aiyin.com` | — |

Query/model strings in the same file: `FirmwareBean`, `FirmwareBean.fromJson`, `FirmwareType`,
`FirmwareVersion`, `printerModel`, plus the same “There is no firmware update version for the
current printer.” UI string and 8 locale variants — i.e. **the firmware call shape is the same
as metaprint's** (per printerModel + current firmwareVersion + firmwareType). CoreCreate adds
`coreprint-api-stg.iprtapp.com` which metaprint never mentions.

### 11.5 Read-only probes for a FICHERO_6181 firmware row (GET only, no auth)

| Request | Result |
|---|---|
| `GET cprint-api.iprtapp.com/api/v1/firmware/latest?printerModel=FICHERO_6181&firmwareVersion=1.0.0` | **404** `Not Found` (9 B) |
| … `&firmwareType=1` added | **404** `Not Found` |
| … `?printerModel=FICHERO_6181` alone | **404** `Not Found` |
| `GET cprint-api.iprtapp.com/api/v1/firmware/upgradeN?printerModel=FICHERO_6181&firmwareVersion=1.0.0` | **404** `Not Found` |
| control: …`?printerModel=Yesido%20SP11&firmwareVersion=1.0.0` (a model that *is* in the catalogue) | **404** `Not Found` |
| `GET coreprint-api-stg.iprtapp.com/api/v1/firmware/latest?...` (any param set) | **400** `{"err":1,"code":1,"msg":"请求参数错误"}` (param error) |

Reading of the probes: on `cprint-api` the **404 is identical for a known-good catalogue model
(Yesido SP11) and for FICHERO_6181**, so the 404 is a *routing/param* rejection, not a
“model has no firmware” answer — it carries **no information** about the 6181 either way. On
`coreprint-api-stg` the route exists and the handler runs (400 = it saw the request and rejected
the parameter shape). **Neither host yielded a firmware row**, and no firmware binary was
fetched. Determining the true parameter contract still needs the request builder (blutter /
Dart AOT) or an authenticated session — unchanged from §9.5.

### 11.6 Artifacts downloaded this pass (all in `/tmp/q1b`, none committed)

| File | Bytes | sha256 |
|---|---|---|
| `/tmp/q1b/ayprint_fyhd.xapk` (`com.ayprint.fyhd` MetaPrint 1.5.4, XAPK) | 71 215 030 | `52d8ed1fb931201e8e07c1e8e62edb61cbe69c7b95076b66682284e6ffecbc28` |
| └ `fyhd_x/com.ayprint.fyhd.apk` (base) | 40 154 547 | `8895973a3aa9c73e02a29d2d609b34784a422378983997899af507bdf9e34b0e` |
| `/tmp/q1b/corecreate.xapk` (`com.aiyin.corecreate` CoreCreate 1.0.0 VC 2, XAPK) | 173 256 658 | `c6f01a5d518a84a105d63d9fe16a6f24ad8e9c27a30692b12ee7b28f54767b1e` — **equals APKPure's own published SHA-256 for the package** |
| └ `cc_x/com.aiyin.corecreate.apk` (base) | 67 932 052 | `57952034c48f1ac332d10be2f71d9029ea31e6021babcb36469f487e434d5175` |
| └ `cc_x/config.arm64_v8a.apk` (arm64 split, holds `libapp.so`) | 104 179 180 | `d673822a855430a834984703f5b437784f247eeb6612749bec1f40ec752c7a81` |
| └ `cc_arm/lib/arm64-v8a/libapp.so` (Dart AOT, 28 MB) | 28 640 176 | `3271e19a7a83482206426bcb5fc0ff133d7954683b2c6319b7fe8856ff04779a` |
| └ `cc_base/assets/flutter_assets/assets/beans/all_machine.json` | 266 966 | `a3b816f406ff78f65a697c4fc7bd1ff6dec2044fc194fdf3276ab6d2901914ee` |

The byte-serving path from §9.1 works unchanged for new package IDs:
`GET d.apkpure.net/b/XAPK/<pkg>?version=latest` → 302 → `data.winudf.com/XAPK/...` (COS), one
plain `curl`, browser UA + `Referer: https://apkpure.net/`, no ranges needed.

### 11.7 Negative results, stated definitively

- **`com.ayprint.fyhd` is NOT the Fichero app.** Grepped its whole base APK
  (`classes.dex`/`classes2.dex`/`classes3.dex`, `assets/`, `res/`): **zero** hits for
  `FICHERO`, `fichero`, `6181`, `YC3122`, `Y3122`, `YINCHEN`. What it *is*: an **HPRT-SDK** app
  (`omprinter/psdk/frame/ota/types/UpdatePrinter`, `HPRT_MODEL_*`, `hprt_printer_model_*`)
  talking to `http://pro-ay.fy-hd.com/api` plus `apipocket.feioou.com`, with an `Ota` SDK package
  `comprinter/psdk/frame/ota` and an `UpgradeMarker` enum. It has **no `all_machine.json`**, is a
  Java/Kotlin (not Flutter) build, and predates the AiYin Flutter apps (2024-08-09). The
  `/metaprint/` slug is an APKPure naming collision, **not** evidence of a Fichero build.
- **`com.aiyin.corecreate` is the sibling that carries the FICHERO model rows** — but the rows
  are the *shared* AiYin catalogue asset, byte-identical to the one already inside
  `com.aiyin.metaprint`, so CoreCreate adds no new Fichero-specific catalogue or host beyond
  `coreprint-api-stg.iprtapp.com`.
- **No AiYin/IPRT sibling is branded “Fichero”**, and APKPure's only `fichero` match is the
  LuckJingle app `com.lj.fichero` (Karsten International).
- **`YC3122` / `Y3122` do not appear in any of the three apps inspected** (metaprint,
  CoreCreate, com.ayprint.fyhd) in dex, assets or `libapp.so`. The `6181` token that appears in
  CoreCreate's `classes.dex` is an obfuscated-string line `6181#3,2:268` — coincidental, not a
  model reference.

### 11.8 Verdict

- The real FICHERO/YC3122 **model key is `FICHERO_6181`** (catalogue row id
  `1346648368436350976`, `bluetooth_prefix` = `FICHERO_6181`, category A4 printer) with sibling
  row `FICHERO_5836` (category SIGN). It lives in the **shared AiYin catalogue**
  `all_machine.json` bundled in **both** `com.aiyin.metaprint` and `com.aiyin.corecreate`.
- The app that carries it is the **AiYin/IPRT Flutter family** (publisher “Jiato”); the
  sibling specifically holding the FICHERO rows is **`com.aiyin.corecreate` (CoreCreate)**.
  There is **no separate Fichero-branded AiYin sibling**.
- OTA surface: `https://cprint-api.iprtapp.com` + `/api/v1/firmware/latest`,
  `/api/v1/firmware/upgradeN` (params printerModel + firmwareVersion + firmwareType), with the
  staging host `https://coreprint-api-stg.iprtapp.com` present only in CoreCreate.
- **No firmware row or binary was obtained for FICHERO_6181**: `cprint-api` 404s (for a known
  model too, so uninformative), `coreprint-api-stg` 400s on every parameter shape tried.
  **Blocker: the parameter contract of the firmware handler** — needs blutter/
  Dart-AOT decompilation of the request builder or an authenticated session. No device touched,
  nothing flashed.

---

## 12. Fifth pass (T1, 2026-12-31) — the EXACT request contract of `/api/v1/firmware/latest`, recovered by blutter

_Executed on macos node `core-1798182353567-92afc272e040454a9198d66a2980b059` (verified
`reachable:true`, `canExecute:true`, `currentNodeId == target` before starting). READ-ONLY:
`GET`/`POST` to two hosts, nothing flashed, no device touched, no device written. blutter
output and all scratch in `/tmp` only; this section is the only repo change._

### 12.1 Bottom line — §10's contract was WRONG on every axis that mattered

§9/§10 concluded: **GET**, base `https://cprint-api.iprtapp.com`, query params
`printerModel` + `firmwareVersion` + `firmwareType`, with `featureapiversion` "the single most
likely missing piece of the parameter contract". **All four claims are refuted by the actual
AOT code:**

| §10 claim | What the code actually does |
|---|---|
| method **GET** | method is **POST** (`NetClient::post` → `NetClient::request(method: "POST")`) |
| params are **query params** `printerModel`/`firmwareVersion`/`firmwareType` | params are a **JSON body map** with keys `modes`,`sn`,`name`,`model`,`firmware`,`nn`,`mac_address`. **`printerModel`/`firmwareVersion`/`firmwareType` are NOT in this request at all** — they are fields of the *device* bean (`DeviceBean`/`CloudDeviceBean`), never wire names on this route |
| `featureapiversion` is a **wire param** | it is a **local dictionary key** read by `AppRes::loadDictData("featureapiversion")` and compared to `"v3"` — a client-side API-version toggle (`_featureApiV3Cache`). It never leaves the app |
| response model for `/latest` is `FirmwareBean` | the `/latest` call site deserialises **`VersionBean`** (`TypeArguments: <VersionBean>`, `AllocateVersionBeanStub`). `FirmwareBean` belongs to the *cloud-device* flow (`Cloud::savaPrinterInfo`, `firstWhereOrNull`) |

### 12.2 Method — blutter (NOT a from-source Dart VM rebuild)

The §10 blocker was a from-source Dart-VM build that never finished. **It had in fact
already finished**: `/tmp/blutter_clone/build/dartvm3.11.1_android_arm64/libdartvm3.11.1_android_arm64.a`
(4 447 672 B, 272 objects, last ninja edge `86008→86762 libdartvm…a` present). Getting blutter
to *link* against it needed four path fixes, after which it built and ran end-to-end:

1. `cp build/…/libdartvm3.11.1_android_arm64.a packages/lib/`
2. headers: `cp -R dartsdk/v3.11.1/runtime/vm packages/include/dartvm3.11.1/vm` (plus
   `runtime/include/*` into `packages/include/dartvm3.11.1/include/` — `pch.h` does
   `#include <include/dart_api.h>`)
3. `cp build/…/dartvm3.11.1_android_arm64Config*.cmake build/…/CMakeFiles/Export/*/dartvmTarget*.cmake packages/`
4. `packages/dartvmTarget.cmake` computes `_IMPORT_PREFIX` by walking four `PATH` components
   up, which resolves to `/private/lib/…` when the target file sits in `packages/` — patched
   to a single `get_filename_component` so `${_IMPORT_PREFIX}/lib/…a` resolves.

Run: `~/fichero-venv/bin/python blutter.py --rebuild /tmp/mp_arm/lib/arm64-v8a /tmp/mpb_out`.
Dart version from the binary: **3.11.1**, snapshot `78da37fed6bf1489361a312568249f3f`,
flags `product no-code_comments no-dwarf_stack_traces_mode dedup_instructions no-asan no-msan
no-tsan no-shared_data arm64 android compressed-pointers`. Output: 309 MB of `asm/` over 223
libraries, `objs.txt` (4.6 MB), `pp.txt` (14.9 MB), `blutter_frida.js`. The whole decompile is
the **only** method used below — no capstone/strings guessing, no partial reads.

### 12.3 The request builder — `AppRes::_loadUpdateDeviceVersion`

Single call site in the whole binary: `asm/metaprint/utils/app_res.dart:9059` (instruction addr
`0x1b8f594`, `add x16, PP, #0x3b, lsl #12 ; [pp+0x3b3d0] "/api/v1/firmware/latest"`), inside
`static _ _loadUpdateDeviceVersion(...) async` at `0x1b8f358` (size `0x2d0`).

Body map construction, in order (each `r2 = "<key>"` immediately feeding `[]=()` on the same
`Map._fromLiteral`, `asm/metaprint/utils/app_res.dart` lines 8977–9032):

| Body key | instruction | source (DeviceBean field) | DeviceBean `toJson` name |
|---|---|---|---|
| `modes` | `0x1b8f4c8` | literal `["TIP","FORCE"]` (`0x1b8f48c`/`0x1b8f498`) | n/a — constant array |
| `sn` | `0x1b8f4e4` | `field_23` | `printerSn` |
| `name` | `0x1b8f500` | `field_7` | `name` |
| `model` | `0x1b8f518` | `field_2b` | `printerModel` |
| `firmware` | `0x1b8f530` | `field_27` | `printerVersion` |
| `nn` | `0x1b8f54c` | `field_2f` | `printerNn` |
| `mac_address` | `0x1b8f568` | `field_f` | `mac` |

`modes` is an **array literal** `["TIP","FORCE"]` built via `AllocateArray()/4` +
`AllocateGrowableArray` (`0x1b8f478`–`0x1b8f4c0`) and only inserted when some device flag is
set (`tbnz w0, #4` at `0x1b8f474` skips the whole block). The Bean-field names `printerSn` /
`printerModel` / `printerVersion` / `printerNn` / `mac` are at `asm/metaprint/bean/device_bean.dart`
lines 360–396 (`0x104850c`–`0x1048590`) and are **not** sent — the wire map renames them.

Guard before the call (`0x1b8f3a4`–`0x1b8f3d0`): the request is skipped and an empty
`VersionBean` returned unless **three** of the device's strings are non-empty — the fields at
`field_2b` (model), `field_27` (printerVersion) and `field_2f` (nn). That is exactly why the
first probe with empty `sn`/`nn`/`mac_address` got `请求参数错误`: the server needs them.

The call itself (`0x1b8f5b4`):

    bl #0x1428c5c  ; [package:metaprint/net/net_client.dart] NetClient::post

with `r4 = const [0x1, 0x5, 0x5, 0x2, data, 0x3, mapper, 0x4, showErrorToast, 0x2, null]` —
i.e. named arg **`data`** = the map, `mapper` = the `VersionBean` deserialiser, `showErrorToast`
= `false`. 

`NetClient::post` (`asm/metaprint/net/net_client.dart:2849`, addr `0x1428c5c`) stages the
method literal at `0x1428e48`:

    r16 = "POST"  ;  0x1428e48  ldr x16, [PP, #0x5e18] "POST"
    r0 = request()  ; 0x1428e58  bl #0x112d1b8  NetClient::request

and `NetClient::request` (`0x112d1b8`) defaults the method to `"Get"` (`0x112d2ac`) when the
named arg is absent — so the literal above is the proof of POST.

### 12.4 Headers — from `NetInterceptor.onRequest`

`asm/metaprint/net/net_interceptor.dart` builds the header map on every request (`0x1e61ee8`
–`0x1e62124`):

| Header | Value | evidence |
|---|---|---|
| `x-locale` | `LocaleUtil::getNetLocale()` | `0x1e61f08` |
| `x-locale-fallback` | **`en_US`** (hard-coded) | `0x1e61f30` / `r3 = "en_US"` |
| `x-time` | `TimeUtil::now_timestamp() / 60` — **epoch seconds ÷ 60, integer** | `0x1e61f5c` then `mov x1, #0x3c` (60) + `GDT[cid_x0+0xedaa]` |
| `x-platform` | **`APP`** | `0x1e61fe0` / `r3 = "APP"` |
| `x-app-version` | **`2.6.6`** (from a static field, falls back to the literal) | `0x1e62018` / `r3 = "2.6.6"` |
| `x-device-info` | `NetInterceptor::convertData(AppUtil._deviceInfo)` | `0x1e62078`/`0x1e62090` |
| `Authorization` | `CacheUtil::getToken()`, **only if non-empty** | `0x1e620c0`/`0x1e620d8`; empty-token path branches past it at `0x1e620ac` |
| `x-session-id` | a static field, only if non-empty | `0x1e62110` |

**No sign / nonce / HMAC / md5 header exists** — grepped `x-sign`, `sign`, `md5`, `HmacSHA`,
`x-nonce` across `asm/metaprint/net/`: zero hits. `x-time` is the only anti-replay-ish value
and it is just a minute counter, not a signature.

Base URL: `NetClient::baseUrl` (`0x11561b8`) → `CacheUtil::getHostCustom()` if it contains
`"http"`, else `CacheUtil::getHostCloudPrint()` if it contains `"http"`, else the literal
**`https://cprint-api.iprtapp.com`** (`0x1155cc4`, `[pp+0x80a8]`). Path is concatenated
directly (no version prefix added).

### 12.5 Read-only probes — the contract is CONFIRMED CORRECT

Every request below was one `curl`, no token, nothing written. `x-time` = `$(date +%s) / 60`.

**Prod `cprint-api.iprtapp.com` — 404 for every shape (route not exposed on the public gateway):**

| Request | Status / body |
|---|---|
| `POST /api/v1/firmware/latest` + full body (empty `sn`) | **404** `Not Found` |
| `POST /api/v1/firmware/latest?printerModel=FICHERO_6181` | **404** `Not Found` |
| `GET /api/v1/firmware/latest?printerModel=…&firmwareVersion=1.0.0` | **404** `Not Found` |

`cprint-api-stg.iprtapp.com` likewise **404** `Not Found`. The prod host answers 404 to the
route regardless of method or body — consistent with §11.5 and with this route being served
by the regional/custom hosts (`CacheUtil::getHostCustom`/`getHostCloudPrint`) rather than the
public prod gateway, **not** with a wrong contract.

**Staging `coreprint-api-stg.iprtapp.com` — the handler runs and shows the contract is right:**

| Request | Status / body |
|---|---|
| `POST /api/v1/firmware/latest`, body `{modes:[TIP,FORCE], sn:"", name:"", model:"FICHERO_6181", firmware:"1.0.0", nn:"", mac_address:""}` | **400** `{"err":1,"code":1,"msg":"请求参数错误"}` |
| … same with non-empty `sn`/`nn`/`mac_address` | **400** `{"err":1,"code":"KICK_OUT","msg":"请登入账户"}` — **auth required** |
| control: same body with `model`/`name` = `Yesido SP11` | **400** `{"err":1,"code":"KICK_OUT","msg":"请登入账户"}` — identical |

The transition from `code:1 请求参数错误` (parameter error) to `code:"KICK_OUT" 请登入账户`
(please log in) when `sn`/`nn`/`mac_address` are filled in is the proof: **the server accepted
the parameter shape as valid** and moved on to the auth check. `KICK_OUT` fires before any
model lookup, so it is identical for `FICHERO_6181` and for the known-good `Yesido SP11` — it
carries **no information** about the 6181 either way.

### 12.6 Decided vs still missing

**DECIDED (byte-offset / instruction-address evidence):**

    route     POST /api/v1/firmware/latest
    base      https://cprint-api.iprtapp.com  (overridable via hostCustom/hostCloudPrint)
    body      {"modes":["TIP","FORCE"],"sn":"<printerSn>","name":"<name>",
               "model":"<printerModel>","firmware":"<printerVersion>",
               "nn":"<printerNn>","mac_address":"<mac>"}      # JSON, content-type json
    headers   x-locale, x-locale-fallback: en_US, x-time: <epoch_s/60>,
              x-platform: APP, x-app-version: 2.6.6, x-device-info,
              Authorization: <token>  (omitted when empty), x-session-id
    auth      Bearer-style token from local cache; no sign/nonce/hmac
    response  VersionBean (NOT FirmwareBean) for this route
    gate      `featureapiversion` != wire param — local dict key compared to "v3"

**STILL MISSING — and it is now the ONLY blocker:**

- an **authenticated `Authorization` token**. Without one every staging call returns
  `KICK_OUT / 请登入账户`; the prod host 404s the route entirely. Obtaining a token needs an
  app account login (`CacheUtil::getToken` is a cache read; the login endpoint/write were out
  of scope for this read-only pass).
- consequently: **no firmware row, no `download_url`, no `.bin` was obtained.** No answer exists
  yet for whether a `FICHERO_6181` firmware row is present server-side.
- secondary (low value): the exact serialisation of `x-device-info` (`convertData` on
  `AppUtil._deviceInfo`) — not sent by any hand-made probe, so unverified; the `KICK_OUT`
  response arrived without it, so it is not what gates the auth check.
- `firmwareType` (`FirmwareType` enum, `objs.txt` at `0x2387d61/…d81/…da1`: `bluetooth=0`,
  `cloud=1`, `printer=2`) exists in the app and in `CloudDeviceBean`, but is **not** part of
  this route's body — §9/§10's assumption that it was a query param of `/latest` is wrong.

### 12.7 Verdict for §12

- **§9/§10's request contract is refuted and replaced:** the real call is a **POST** with a
  **JSON body** of seven keys (`modes`,`sn`,`name`,`model`,`firmware`,`nn`,`mac_address`), not a
  GET with `printerModel`/`firmwareVersion`/`firmwareType` query params. `featureapiversion`
  is a local UI/API-version toggle, not a wire parameter. The `/latest` response model is
  `VersionBean`.
- **The parameter contract is proven correct** by the staging host's transition from
  `请求参数错误` to `KICK_OUT / 请登入账户` once `sn`/`nn`/`mac_address` are populated.
- **Blocker, stated definitively:** an **authenticated account token**. With it the same POST
  returns the firmware row (and any `download_url`); without it the handler stops at the auth
  check. No firmware URL was returned by any probe, and nothing was flashed or written to a
  device.
- **Answer to "is a public FICHERO_6181 firmware .bin obtainable via this host?":**
  **indeterminate — not from an unauthenticated request.** The route is real and the parameter
  shape is now exact, but every unauthenticated call to it is rejected (staging: `KICK_OUT`
  auth required; prod: route 404). Reaching a `download_url` for `FICHERO_6181` requires a
  logged-in AiYin/IPRT account token, which this read-only pass did not obtain.

### 12.8 Independent re-verification of §12 (same node, second T1 run)

_Executed on macos node `core-1798182353567-92afc272e040454a9198d66a2980b059` (confirmed with
`list_core_nodes`: `currentNodeId == target`, `reachable:true`, `canExecute:true`). READ-ONLY:
two POSTs to the firmware route and two POSTs to the guest-login route; nothing flashed, no
device touched. Scratch in `/tmp` only; this section is the only repo change of this pass._

§12 was already present and committed (`9e45538`) when this pass started. Rather than
re-deriving the contract, this pass **re-checked every §12 claim against the blutter output on
disk** (`/tmp/mpb_out/asm`, 3 850 `.dart` asm files, `blutter_dartvm3.11.1_android_arm64` built
from the reused `/tmp/blutter_clone`) and re-ran the authoritative probe. **Every claim in
§12.1–§12.7 reproduces.** No correction is needed; the additions below are (i) the verification
itself and (ii) one new negative on the auth route.

**12.8.1 Tool path confirmed.** `blutter` (prebuilt from the reused partial clone; the
dartvm static lib `/tmp/blutter_clone/build/dartvm3.11.1_android_arm64/libdartvm3.11.1_android_arm64.a`
had finished, blutter linked in 22 ninja edges). `/tmp/mpb_run.log` records
`Dart version: 3.11.1, Snapshot: 78da37fed6bf1489361a312568249f3f, Target: android arm64`,
`libapp is loaded at 0x109c74000`. **No Dart VM was compiled from source in this pass**, and
**no capstone/strings fallback was needed**. Output: `objs.txt` 4 588 753 B, `pp.txt`
14 859 018 B, `asm/` over 223 libraries.

**12.8.2 Contract re-verified line-by-line against the asm:**

| §12 claim | re-checked evidence |
|---|---|
| single `/api/v1/firmware/latest` call site | `asm/metaprint/utils/app_res.dart:9059`, `0x1b8f594 r16 = "/api/v1/firmware/latest"`, inside `AppRes::_loadUpdateDeviceVersion` at `0x1b8f358` (size `0x2d0`) |
| body keys, in order | same file, `0x1b8f4c8 "modes"`, `0x1b8f4e4 "sn"`, `0x1b8f500 "name"`, `0x1b8f518 "model"`, `0x1b8f530 "firmware"`, `0x1b8f54c "nn"`, `0x1b8f568 "mac_address"` — each feeding `[]=()` (`__Map&…&_LinkedHashMapMixin::[]=`) |
| `modes` is an array literal | `0x1b8f48c "TIP"` / `0x1b8f498 "FORCE"` → `AllocateArray` → `AllocateGrowableArray`, inserted under `"modes"` |
| guard: 3 device strings must be non-empty | `0x1b8f3a4` loads `field_2b` (model), `0x1b8f3b4` `field_27` (printerVersion), `0x1b8f3c4` `field_2f` (nn); each `cbz` on the string length jumps to `0x1b8f3d4`, which returns an empty `VersionBean` |
| method POST | `0x1b8f5b4 bl #0x1428c5c NetClient::post`; `asm/metaprint/net/net_client.dart:2978` `0x1428e48 r16 = "POST"`; and `NetClient::request` defaults `method = "Get"` at `0x112d2ac` (`SetupParameters(…, dynamic method = "Get" …)` at `0x149e900`) — so the `post` literal is decisive |
| named args | `0x1b8f5ac r4 = const [0x1, 0x5, 0x5, 0x2, data, 0x3, mapper, 0x4, showErrorToast, 0x2, null]` |
| response model | `0x1b8f584 TypeArguments: <VersionBean>`; the closure at `0x1b8f628` calls `VersionBean::VersionBean.fromJson` (`0x1561318`) |
| base URL | `asm/metaprint/net/net_client.dart:2747` `0x1155cc4 r0 = "https://cprint-api.iprtapp.com"` (tail of `NetClient::baseUrlCloudPrint`) |
| headers | `asm/metaprint/net/net_interceptor.dart`: `0x1e61f08 "x-locale"`, `0x1e61f30 "x-locale-fallback"` with `0x1e61f38 r3 = "en_US"`, `0x1e61fb8 "x-time"` fed by `TimeUtil::now_timestamp()` ÷ `0x3c` (60), `0x1e61fe0 "x-platform"` with `0x1e61fe8 r3 = "APP"`, `0x1e6202c "x-app-version"` with `0x1e62018 r3 = "2.6.6"` fallback, `0x1e62090 "x-device-info"` from `NetInterceptor::convertData(AppUtil::_deviceInfo)`, `0x1e620d8 "Authorization"` from `CacheUtil::getToken()` **guarded by `cbz` on the token length at `0x1e620ac`**, `0x1e62110 "x-session-id"` guarded by `cbz` at `0x1e620f8` |
| no sign/nonce/hmac | grep over `asm/metaprint/net/` for `x-sign`/`sign`/`x-nonce`/`nonce`/`HmacSHA`/`secret`: **zero hits**. The only `"sign"` hits in the whole `asm/metaprint` tree are `bean/traffic_4g_order_bean.dart:538` and `utils/record_util.dart:8233/10178` — unrelated features |
| `featureapiversion` is a local key, not wire | `asm/metaprint/utils/app_res.dart:3001` `0x1466894 r1 = "featureapiversion"` → `AppRes::loadDictData` (`0x1430094`), result compared to `0x1466948 r16 = "v3"` (the `AppRes._featureApiV3Cache` `Map<String,bool>`, declared `app_res.dart:12`, offset `0x217c`). Never placed into any header map or body map |
| `VersionBean` fields | `asm/metaprint/bean/version_bean.dart`: `id`, `ctime`, `cuid`, `cuname`, `version`, `platform`, `state`, `time_release`, `level`, `remark`, `link`, `app`, `content`, `mode`, `tip_frequency`, `firmware` — note **`link`** is the download field here, **no `download_url`** in `VersionBean`; `download_url`/`modelId` belong to `FirmwareBean` (the cloud-device flow) |

**12.8.3 Probe re-run (this pass, one POST each, no token):**

| Request | Status / body |
|---|---|
| `POST https://coreprint-api-stg.iprtapp.com/api/v1/firmware/latest`, headers `x-platform: APP`, `x-app-version: 2.6.6`, `x-locale: en_US`, `x-locale-fallback: en_US`, `x-time: <epoch_s/60 = 29979121>`, body `{"modes":["TIP","FORCE"],"sn":"SN0000000001","name":"FICHERO A4","model":"FICHERO_6181","firmware":"1.0.0","nn":"AA:BB:CC:DD:EE:FF","mac_address":"AA:BB:CC:DD:EE:FF"}` | **400** `{"err":1,"code":"KICK_OUT","msg":"请登入账户"}` |
| `POST https://cprint-api.iprtapp.com/api/v1/firmware/latest` (same body/headers) | **404** `Not Found` |

Identical to §12.5 — the parameter shape is accepted and the handler stops at the auth check.

**12.8.4 NEW negative — the credential-free token path is closed too.** §12.6 named the blocker
as "an authenticated account token", which left open whether an anonymous token was obtainable
(the app has a guest-login). It is **not**:

| Item | Evidence |
|---|---|
| guest-login route exists in the app | `asm/metaprint/utils/user_util.dart:1129` `UserUtil::login_guest` (`0x174e37c`), `0x174e468 r16 = "/api/v1/auth/login-guest"`, body map `0x174e408 "identify"` (a **client-generated UUID** — `LoadStaticField(0x1e30)`, written with `Instance_Uuid` at `asm/metaprint/utils/app_util.dart:8410–8413`) + `0x174e420 "salt"` = `"1"`; result is a `LoginBean` → `CacheUtil::setToken` (`0x112ea08`) |
| probe, staging | `POST https://coreprint-api-stg.iprtapp.com/api/v1/auth/login-guest` with `{"identify":"<random uuid>","salt":"1"}` → **400** `{"err":1,"code":1,"msg":"系统配置错误, 请联系管理员"}` |
| probe, prod | `POST https://cprint-api.iprtapp.com/api/v1/auth/login-guest` (same body) → **404** `Not Found` |

So the only token source that needs no credentials is **server-side disabled** on staging
("system configuration error, contact admin") and the route is **absent** on prod. Every other
`/api/v1/auth/*` route in the app (`login`, `code-login`, `one-click-login`, `third-login`,
`third-login-check`, `exist`, `reset-password`) requires a real account. No other credential-free
token endpoint exists in the binary (`/api/v1/device-app/files/upload-token` needs auth,
`/api/v1/dictionary/picker` returns data not tokens).

**12.8.5 Verdict of this pass — §12 stands, blocker narrowed to one sentence.**

- The §12 contract is **confirmed exactly**: `POST /api/v1/firmware/latest`, base
  `https://cprint-api.iprtapp.com` (overridable via `hostCustom`/`hostCloudPrint`), JSON body
  `{modes:["TIP","FORCE"], sn, name, model, firmware, nn, mac_address}` populated from
  `AppUtil.curDevice`, headers `x-locale`, `x-locale-fallback: en_US`, `x-time: epoch_s/60`,
  `x-platform: APP`, `x-app-version: 2.6.6`, `x-device-info`, plus `Authorization` (omitted when
  empty) and `x-session-id` (omitted when empty); response `VersionBean` whose download field is
  **`link`**. No sign/nonce/hmac; `featureapiversion` is a local dictionary toggle compared to
  `"v3"` and is never sent.
- **Is a FICHERO_6181 firmware image obtainable? NO — not without a logged-in account.**
  The exact missing piece is **one valid `Authorization` token issued by
  `/api/v1/auth/login` for a real AiYin/IPRT account** (or an `x-session-id` session). The guest
  route that would have avoided credentials is disabled server-side (`系统配置错误`), and the
  prod host does not expose either route. No firmware row, no `link`/`download_url`, and no
  `.bin` was obtained by any probe in this or the previous pass; nothing was flashed, no device
  was written.
- The remaining gap is therefore **not** a reverse-engineering gap — the request contract is
  fully recovered and byte-evidenced — it is an **account/authentication** gap that a read-only
  pass cannot close.

### 12.9 Can an account be created? — the whole auth surface, probed (answer: NOT by this pass)

_Follow-up question to §12.8 ("can we create an account?"). Same macos node, same blutter asm
tree. READ-ONLY: `POST` probes only, no writes, no device touched, scratch in `/tmp`._

**Short answer: no — there is no self-service registration, and the one credential-free route
that would have produced a token is gated by a CAPTCHA and (for guest login) disabled.**
Account creation is possible only with a **real, verifiable e-mail address or phone number the
operator controls** — i.e. it needs a human with a mailbox, not a tool.

**12.9.1 There is NO register/signup route in the app.** Grepping the whole `asm/metaprint` tree
for `register`/`signup`/`sign-up`: the only hits are UI locale keys
(`home_household_register_print`, `hint_household_register_front_back` — unrelated "household
register" print templates) and `third_auth` platform SDK `registerWechat/QQ/Douyin`
(`theme/third_config.dart:53/100/111/122`). The complete `/api/v1/auth/*` surface is:

| Route | asm offset | what it needs |
|---|---|---|
| `/api/v1/auth/login` | `user_util.dart:3229` `0x1ad80a8` | body `username` + `password` (+ optional `xid`, `thaw`) |
| `/api/v1/auth/code-login` | `user_util.dart:3143` `0x1ad7fa8` | body `category`(`EMAIL`\|`PHONE`), `username`, `region`, `code` |
| `/api/v1/auth/login-guest` | `user_util.dart:1215` `0x174e468` | body `identify` + `salt:"1"` — **server-side disabled**, see §12.8.4 |
| `/api/v1/auth/one-click-login` | `user_util.dart:2174` `0x1778a48` | carrier one-click (needs a SIM) |
| `/api/v1/auth/third-login` / `third-login-check` | `user_util.dart:2542` `0x1ad3988` / `1466` `0x176f2b0` | WeChat/QQ/Douyin SDK token |
| `/api/v1/auth/exist` | `user_util.dart:2052` `0x176f980` | **404 on staging** (`{"err":1,"code":404}`) |
| `/api/v1/auth/reset-password` | `user_util.dart:3521` `0x1ada520` | needs an existing account + code |

`set-password`, `bind-phone-mail`, `bind-third-user`, `inspect`, `query-user-setting` are all
**post-login** routes (`/api/v1/user/*`) — they cannot bootstrap an account.

**12.9.2 The one credential-free path — `send-verify-code` — works and I completed its shape.**

| Step | Request | Result |
|---|---|---|
| captcha | `POST coreprint-api-stg…/api/v1/verify-code/generate-captcha` body `{"region":"US","username":"probe@example.com"}` | **200** `{"err":0,"data":{"background_image":"data:image/png;base64,iVBOR…"` — a real PNG captcha |
| send code | `POST …/api/v1/verify-code/send-verify-code` body `{"category":"EMAIL","username":"probe@example.com","region":"US","type":"1","x":"0000"}` | **200** `{"err":0,"data":true}` |
| code-login (bogus code) | `POST …/api/v1/auth/code-login` body `{"category":"EMAIL","username":"probe@example.com","region":"US","code":"000000"}` | **400** `{"err":1,"code":1,"msg":"验证码错误"}` |
| password login (bogus) | `POST …/api/v1/auth/login` body `{"username":"probe@example.com","password":"x"}` | **400** `{"err":1,"code":1,"msg":"账户或密码错误"}` |

Body contract of `send-verify-code` recovered from the asm (needed the missing `category` key —
without it every shape returned `请求参数错误`): `category` `0x1ad3f44` (`"PHONE"` `0x1ad3f60` /
`"EMAIL"` `0x1ad3f6c`), `username` `0x1ad3f88`, `region` `0x1ad3f98`, `type` `0x1ad3fa8`, `x`
`0x1ad3fbc` (the captcha answer, a double from the captcha widget). `code-login` body:
`category` `0x1ad7ec8`, `username` `0x1ad7eec`, `region` `0x1ad7f4c`, `code`, `xid`, `thaw`.

**12.9.3 Why this still does not create a usable account.** `send-verify-code` returning
`data:true` for an address I do not own is only an *acceptance* of the request — the code goes to
that mailbox, and `code-login` then requires the **actual 6-digit code**
(`验证码错误` above proves the gate). So the flow is complete and non-bypassable:

    captcha PNG → solve it → send-verify-code (code mails out) → code-login (needs the real code)
                                                                   → the ONLY way to mint a token

The `EMAIL`/`PHONE` identity must be **one the operator can actually read** (a real mailbox or
handset). There is no password-only signup, no anonymous token (guest route disabled, §12.8.4),
and the staging host is the only host exposing any of it (prod 404s all of `/api/v1/auth/*`).

**12.9.4 Verdict / what would be needed.** Creating an account is **out of reach for a read-only
automated pass** — not because the contract is unknown (it is now fully recovered above) but
because the last step needs a **human-controlled e-mail inbox or phone** plus solving one image
CAPTCHA. If someone does register through the app (or the web console) and provides the resulting
`Authorization` token, the §12.6 POST with the exact body of §12.3 would then return the
`VersionBean` row for `FICHERO_6181` and its `link` download URL — that is the only remaining
step between this audit and the firmware `.bin`. Nothing was created, nothing was written to any
device, no account was registered by this pass.

### 12.10 AUTHENTICATED PROBE — account works, gate passed, `{"err":0}` = no 6181 firmware row

_Follow-up: operator created an AiYin account (e-mail masked `****leto@gmail.com`; the password
was supplied and used once for the login below, and is not recorded here)._
Same macos node; READ-ONLY (`POST` only, no flashing, no device written). Scratch `/tmp`._

**12.10.1 The account exists — but on `metaprint-api.iprtapp.com`, not the staging host.**

| Host | `POST /api/v1/auth/login` with the supplied credentials |
|---|---|
| `coreprint-api-stg.iprtapp.com` | **400** `{"err":1,"code":1,"msg":"账户或密码错误"}` |
| `cprint-api.iprtapp.com` | **404** `Not Found` |
| `metaprint-api.iprtapp.com` | **200** `{"err":0,"data":{"access":{…},"token":"eyJhbGciOiJIUzUxMiJ9.…","user":{…}}}` |
| `metaprint-api-cn.iprtapp.com` | **200** same envelope |

So the account had been created on the **metaprint** API host (the host from §11.4's host list),
which is why §12.9's staging-only probes could not see it. Token: HS512 JWT, 1 974 chars;
`data.user.id = 2137953294352257024`, `email` masked `****leto@gmail.com`.

**12.10.2 The auth gate is passed — the contract of §12.3 is confirmed against a live handler.**
`POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest` with the §12.3 body **and**
`Authorization: <token>`:

| Request | Status / body |
|---|---|
| `model=FICHERO_6181`, `firmware=1.0.0`, `sn/name/nn/mac_address` filled | **200** `{"err":0}` |
| `model=FICHERO_6181`, `firmware=0.0.1` (lower version) | **200** `{"err":0}` |
| control `model="Yesido SP11"`, `firmware=1.0.0` | **200** `{"err":0}` |
| same route, `sn/nn/mac_address` emptied | **400** `{"err":1,"code":1,"msg":"Invalid request parameters"}` |
| `POST …/api/v1/firmware/upgradeN` same body + token | **500** `{"err":1,"code":1,"msg":"Access unavailable"}` |

The last-but-one row reproduces the §12.3 guard (empty `sn`/`nn`/`mac_address` ⇒
`Invalid request parameters`) on the now-authenticated host, and the first three go past it and
return the **success envelope with no `data` key**.

**12.10.3 Reading: `{"err":0}` with no `data` is the "no firmware exists" answer.** The
deserialiser at `net_response.dart:0x1443760` reads the `data` key and maps it through
`VersionBean.fromJson`; with `data` absent the wrapper yields no `VersionBean` and
`_loadUpdateDeviceVersion` falls to its empty-`VersionBean` branch (`app_res.dart:0x1b8f5cc`,
the same one the guard uses). So the handler ran, authorised the caller, ran the model lookup and
returned **no firmware row**.

**Verdict — 6181 firmware obtainable? NO.** With a valid account token and the exact §12.3
contract, the server answers `{"err":0}` (success, empty) for **`FICHERO_6181`** at both the
current and an older firmware version, and for the known-good control model `Yesido SP11`. That
is the definitive negative: **the metaprint API store holds no firmware row for `FICHERO_6181`**
(the row would carry `link`/`modelId` per §12.8.2), so there is no `link` to download and no
`.bin` to fetch. `upgradeN` is additionally closed (`Access unavailable`).

**Remaining gap, restated exactly:** not authentication, not the request contract — both are now
proven (a live authenticated call is in the table above). The gap is that **no firmware record for
this model exists on the AiYin metaprint API**, so no public 6181 image can be pulled from this
service at all. Nothing was flashed, nothing was written to a device, no firmware binary was
downloaded.

### 12.11 "Anything else to try?" — the avenues I checked before closing, all negatives

_Follow-up question. Same macos node, same `/tmp/mpb_out` blutter tree, same live account token
(§12.10). READ-ONLY `POST`/`GET` probes; nothing flashed, no device written._

I swept the remaining plausible avenues. **All are negatives**, and one of them is the
strongest evidence yet that the answer is structural, not a missing parameter:

**12.11.1 `{"err":0}` is returned for EVERY model — this route never returns a row to this
account class.** Same authenticated `POST /api/v1/firmware/latest` on
`metaprint-api.iprtapp.com`, only `model`/`name` varied:

| `model` | Response |
|---|---|
| `FICHERO_6181` | **200** `{"err":0}` |
| `FICHERO_5836` | **200** `{"err":0}` |
| `Yesido SP11` | **200** `{"err":0}` |
| `D11S` | **200** `{"err":0}` |
| `MTP-3` | **200** `{"err":0}` |
| `metaPrint` | **200** `{"err":0}` |
| `unknown-model-xyz` (nonsense) | **200** `{"err":0}` |

The nonsense model returns the identical empty envelope, so the handler is **not** doing a
model lookup that misses — it is returning the empty success unconditionally for this caller.
The earlier §12.10 reading ("no firmware row for 6181") still holds, but the sharper statement
is: *this endpoint yields `{"err":0}` with no `data` for any model, so no firmware metadata is
reachable through it at all* — whether because the firmware store is empty for these model
keys or because a caller-role/authorisation level above a plain user account is required
(cf. the `access.backend` route tree returned at login, whose `meta_auth`/`meta_hidden` flags
are 0). Either way, no `link` → no `.bin`.

**12.11.2 A third firmware route exists and is a WRITE, not a source.**
`asm/metaprint/views/printer/update/logic.dart:832` `0x1b9d34c r16 = "/api/v1/firmware/upgrade"`
— body `{"sn": <curDevice field_23>, "result": "SUCCESS"|"FAIL"}` (`0x1b9d2d4 "sn"`,
`0x1b9d30c "result"`, `0x1b9d320 "SUCCESS"` / `0x1b9d32c "FAIL"`). That is the post-flash
**outcome report**, not a firmware source; it takes nothing that would return a URL. Not probed
(it is a report write) and useless for obtaining an image either way.

**12.11.3 An undiscovered staging host.** `net_host.dart:0x155a3d0` /
`net_client.dart:0x144407c` carry **`https://x-metaprint-api-stg.iprtapp.com`** (not in the
§11.4 host list). Probed: login with the account → **400** `账户或密码错误`; `firmware/latest`
with the metaprint token → **400** `KICK_OUT / 请登入账户`. It is a separate user/tenant
namespace; the metaprint account and token do not carry over.

**12.11.4 The token does not cross hosts.** The metaprint token on
`coreprint-api-stg.iprtapp.com/api/v1/firmware/latest` → **400** `KICK_OUT / 请登入账户`, i.e.
the staging coreprint backend is a different auth realm (§12.10's account exists only on the
metaprint hosts).

**12.11.5 OSS buckets are private.** `GET https://oss-proa.iprtapp.com/` →
**403** `AccessDenied`, `<Code>AccessDenied</Code>` … `<HostId>ayn-labelix-cn-shenzhen.oss-cn-shenzhen.aliyuncs.com</HostId>`.
So the object store that hosts firmware objects is a real Aliyun bucket (**`ayn-labelix-cn-shenzhen`**,
the leaked bucket name) but anonymous listing is denied; only a server-minted signed URL
(`/api/v1/oss/presigned`, `net_client.dart:896` `0x142b23c`) or a `link` from the firmware row
would reach it, and neither is obtainable (12.11.1).

**12.11.6 Supporting catalogue endpoints are closed too.** With the token on the metaprint host:
`/api/v1/device/structure` → **404**; `/api/v1/dictionary/picker` → **404**;
`/api/v1/public/device/info` → **500** `Access unavailable`. (These were the plausible ways to
enumerate a firmware/model catalogue without the firmware route.)

**12.11.7 Verdict — nothing else in the app's surface leads to a 6181 image.**
Everything the metaprint client can call has now been exercised: the three `/api/v1/firmware/*`
routes (one source that returns empty for every model, two that are auth/outcome writes), the
`/api/v1/auth/*` surface (§12.9, only path needs a human inbox + CAPTCHA), the `/api/v1/oss/*`
signing route (needs an object key we cannot obtain), and the public/catalogue routes (404/500).
**The blocker is not a parameter, a header, a sign, a host, or a token — it is that no firmware
record for this model is exposed by this service to this account class.** The remaining routes
that could change that are all writes or account-bound: a different/privileged account, a
factory/after-sales endpoint not present in the metaprint client, or an official firmware
distribution channel (vendor/support) outside the API. Nothing was flashed; nothing written.
