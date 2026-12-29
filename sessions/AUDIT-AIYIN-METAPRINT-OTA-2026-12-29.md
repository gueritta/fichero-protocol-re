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
