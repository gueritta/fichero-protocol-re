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
