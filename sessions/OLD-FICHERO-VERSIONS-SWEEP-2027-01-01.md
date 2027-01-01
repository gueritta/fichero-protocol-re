# OLD FICHERO APP VERSIONS — all 19 APKPure-archived builds (1.0.5 → 1.1.23): same two hosts, no firmware blob (2027-01-01)

> Question from the operator: "could we eventually check older Fichero app versions for a
> potential firmware?" — i.e. did an older `com.lj.fichero` know a different firmware host,
> endpoint, or ship a firmware image?
> **Answer: no.** Every archived version talks to the same two LuckJingle hosts with the same
> two firmware touchpoints, bundles no firmware file, and the `FirmWare` response bean is
> unchanged back to 1.0.5.

## How the versions were obtained

APKPure's direct-download endpoint is not behind the Cloudflare HTML challenge and takes an
internal numeric `versionCode` (not the Android versionCode):

```
GET https://d.apkpure.net/b/XAPK/com.lj.fichero?versionCode=<N>   → 302 data.winudf.com/XAPK/…
```

Sweeping N = 1…189 gave **19 archived builds** (codes not listed are absent from APKPure;
189 = current 1.1.23):

| APKPure code | version | size |
|---|---|---|
| 12 | 1.0.5 | 56 973 371 |
| 17 | 1.0.8 | 57 461 620 |
| 38 | 1.0.17 | 67 001 292 |
| 41 | 1.1.0 | 69 826 980 |
| 47 | 1.1.1 | 64 524 366 |
| 51 | 1.1.2 | 78 896 642 |
| 61 | 1.1.5 | 79 114 533 |
| 64 | 1.1.7 | 64 528 676 |
| 73 | 1.1.10 | 70 439 054 |
| 75 | 1.1.11 | 69 935 435 |
| 82 | 1.1.12 | 68 362 420 |
| 93 | 1.1.13 | 82 689 474 |
| 94 | 1.1.14 | 67 825 175 |
| 100 | 1.1.15 | 66 965 844 |
| 111 | 1.1.17 | 66 177 354 |
| 166 | 1.1.18 | 109 911 041 |
| 179 | 1.1.20 | 110 903 374 |
| 188 | 1.1.22 | 95 775 857 |
| 189 | 1.1.23 | 104 447 904 |

(1.0.0–1.0.4, 1.0.6–1.0.16, … gaps are not archived by APKPure — see caveats.)

## What was scanned (per version)

XAPK → base APK → all `classes*.dex` **and** `libapp.so` ASCII strings, plus the asset list and
any asset > 20 KB with a firmware-like extension (`.bin .hex .img .fw .dat .gz .zip .pak`).

## Results

| | 1.0.5 → 1.1.12 | 1.1.13 → 1.1.17 | 1.1.18 → 1.1.23 |
|---|---|---|---|
| LuckJingle hosts | `api.fichero.luckjingle.com`, `api.gj.luckjingle.com` | same **+ `test.fichero.luckjingle.com`** (a test host) | same as 1.1.13+ (plus the `:443/api/apis/public/webview/appArticles/{1,2}` URL constants) |
| firmware endpoint strings | `public/firmware`, `sdk/check2` | same | same |
| firmware Java classes | 1.0.5/1.0.8: `PrinterFirmwareUpdater`; 1.0.17+: `AiyinFirmwareUpdater`, `LJFirmwareUpdater`, `doUpdateFirmware` | same | + `LJFirmwareEncryptUpdater` / `LJFirmwareNoEncryptUpdater` / `YXFirmwareUpdater` / `HYFirmwareUpdater` |
| Dart (`libapp.so`) firmware strings | **0** | **0** | **0** |
| bundled blobs | `okhttp3/…/publicsuffixes.gz` (37 730 B) only | same | + `assets/flutter_assets/AssetManifest.bin` (22 077 B) |

More detail:

- **No new host ever appears for firmware/OTA/CDN/OSS.** The only "new" host across the whole
  history is `test.fichero.luckjingle.com` (1.1.13+), and the rest of each version's host list
  is third-party SDK noise (Tencent Bugly/beacon, Google Analytics/Firebase/ads, `fichero.eu`,
  `craftsandco.eu`, `bkimg.cdn.bcebos.com`…). No `aliyuncs`/`myqcloud` file host — the single
  `myqcloud` hit in 1.0.5 is a third-party JS (`tun-cos-1258344701.file.myqcloud.com/fp.js`).
- **No firmware image is bundled** in any version: the only >20 KB "blob" matches are the okhttp
  public-suffix table and, from 1.1.18, Flutter's `AssetManifest.bin`. No `.bin/.img/.fw` assets.
- **Same response model since 1.0.5:** `com.lj.api.bean.FirmWare` (+ `FirmWare$MediaBean`) exists
  in the oldest build, same class name as today — the `public/firmware` payload schema has not
  changed; the server simply never fills it for `FICHERO_6181`.
- **All firmware classes are BLE flashers**, not downloaders: `doUpdateFirmware*`,
  `LJFirmwareEncryptUpdater`, etc. are the local `1B 10` write path already audited.
- No extra `/api/...` **endpoint path** appears in old versions either (the `/api/…` string hits
  are Java package names like `com.luckprinter.sdk_new.api.…`, not URLs).

## Reading

Older app builds do not open a new door: the wire picture for the app's whole public history
(1.0.5 → 1.1.23) is the same two hosts, the same `public/firmware` + `sdk/check2`, a
version-independent firmware bean, and no bundled image. **No firmware can be obtained this way**
— consistent with the API negatives (§7.3) and the wire capture
(`sessions/RUNTIME-CAPTURE-CELLULAR-PCAPDROID-2027-01-01.md`).

## Caveats

- APKPure's archive is partial (19 of the ~50 codes in its own numbering); pre-1.0.5 builds are
  not available anywhere we found (Play Store serves only the latest; APKMirror/APKPure HTML are
  Cloudflare-blocked to curl; no Wayback snapshot).
- Comparison is string-level (hosts, endpoints, class names, asset list), not decompiled code —
  sufficient for constants like hosts/URLs (they must exist as strings), but a changed numeric
  parameter in the query would not be caught. The query shapes were already probed server-side
  (all empty successes), so that is not where a firmware would hide.

## Scratch

Raw scans on the Mac node: `~/ljv/bulk.json` (hosts, URLs, firmware strings, blobs per version),
`~/ljv/paths.json`, cached XAPKs `~/ljv/xapk_<code>.bin` (~1.3 GB, safe to delete).
