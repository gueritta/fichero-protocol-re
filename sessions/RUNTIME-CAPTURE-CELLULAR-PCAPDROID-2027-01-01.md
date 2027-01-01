# RUNTIME CAPTURE — PCAPdroid VPN capture on cellular: what the Fichero app really sends (2027-01-01)

> Run on the Android phone node (`core-1798472378812-e789e609f3c342d8b3a770726561642a`,
> Xiaomi 2512BPNDAG, Android 16), **on mobile data** (Wi-Fi off). Answer to the operator's
> question "can't we try to intercept what exactly is sent to the server when I connect or
> when I try to update?" — and to "can't we do this on cellular?".
> Raw file: `sessions/RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap` (55 796 B, 177 packets).
> Re-parse with `tools/pcap_summary.py`.

## Why this route (the Wi-Fi proxy idea was dead)

- `system_tools:get_system_setting global/wifi_on` = `0`; `modify_system_setting global/http_proxy`
  is refused (no `WRITE_SECURE_SETTINGS`) → no system-wide proxy.
- Dart's `HttpClient` ignores the Android global proxy anyway, so even a Wi-Fi proxy would only
  have seen the Java/LuckJingle SDK side.
- **A `VpnService` capture works on any network**, cellular included: PCAPdroid v2.0.5
  (`com.emanuelef.remote_capture`, GitHub release APK 17 641 994 B, installed via the Operit
  installer; VPN consent granted by the operator). No root, no CA, no proxy.

## Capture setup

| item | value |
|---|---|
| tool | PCAPdroid v2.0.5, capture mode VPN, dump = PCAP file |
| file | `PCAPdroid_01_Jan_03_22_08.pcap` (copied here as `RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap`) |
| linktype / snaplen | 101 (LINKTYPE_RAW) / 32768 |
| window | **03:22:08.209 → 03:22:51.150 CET** (43 s), 177 packets |
| phone addresses | `10.215.173.1` (VPN iface), DNS via `10.215.173.2` |
| app under test | `com.lj.fichero` ("Fichero Printer"), logged in as `catadioptrie@gmail.com`, bench `FICHERO_6181_BLE` bonded |
| limits | **no TLS decryption** (system CA store needs root, and Flutter's Dart stack would not trust a user CA anyway) → hostnames via DNS + TLS SNI, connection timing, record sizes; **bodies not visible**, plain-HTTP = 0 |

## What went over the wire (all times CET)

| time | event |
|---|---|
| 03:22:08.209 | DNS `_dns.resolver.arpa` type 64 — Android Private-DNS (DDR) probe, phone-level, not the app |
| 03:22:13.025 | DNS **`api.fichero.luckjingle.com`** → `8.209.91.220` |
| 03:22:13.088–.089 | **5 simultaneous TLS connections** to `8.209.91.220:443` (sports 34030 / 34046 / 34050 / 34056 / 34064); ClientHello 517 B, ALPN offered `h2` + `http/1.1`, SNI = `api.fichero.luckjingle.com` |
| 03:22:13.1–.2 | 4 of them (34030/34046/34050/34064) each send **an identical tiny request** (client app-data ≈ 142 B in 4 TLS records: 46+37+35+24) → response 606 or 677 B → **RST** (connection discarded). The 5th (34056) sends ≈ 758 B (437+65+92+92+72) and **stays open**: 677 / 1237 / 526 / 2898 / 350 B back |
| 03:22:32 | mDNS `224.0.0.251:5353` ×6 (12 + 308×3 + 310×2 B) — local multicast discovery, no server involved |
| 03:22:35.831 | DNS **`api.gj.luckjingle.com`** → `43.114.181.181` |
| 03:22:36.114 | **ONE** TLS connection (sport 52114) to `43.114.181.181:443`: a single **297 B** client request → 668 / 44 / 218 B back → FIN 03:22:51 |
| 03:22:35 / .38 / .39 | on the still-open 34056 connection: **three identical 154 B requests → 340 B replies** (~3 s apart) — a poll on the business host |

Totals: 10 flows, **2 external hosts, both already known**, 0 plain-HTTP, 0 QUIC/UDP-443, 0 MQTT,
no download (largest server→client blob 2 898 B).

## Attribution

- **`api.gj.luckjingle.com` = the firmware check.** The only app-side endpoint on that host is
  `POST /api/sdk/check2` (`PROTOCOL-BOOTLOADER.md` §16; `sessions/CHECK2-REPOLL-2026-12-29.md`).
  It was hit **once**, at 03:22:36 — i.e. exactly when the operator tapped the update check —
  and nothing followed: no URL fetch, no second host, no download. That is the wire-level
  confirmation of `result:"校验成功"` → the app's "you're on the latest firmware" toast.
- **`api.fichero.luckjingle.com` = the LuckJingle business API**; the 5-way burst at 03:22:13 is
  the app/device page loading (4 identical cache-friendly GET-ish calls + 1 session call that
  then polls).
- ⇒ The update path is **one POST to `sdk/check2` and nothing else** on this device. No hidden
  host, no alternate OTA channel (no OSS/CDN, no push/MQTT, no QUIC), no plaintext traffic.

## What this settles and what it does not

- **Settles:** the static conclusion holds on the wire — the Fichero app has exactly the two
  LuckJingle hosts we already mapped, and its own update check produces no firmware URL for
  `FICHERO_6181` (nothing to fetch, so no URL exists to steal).
- **Does not settle:** request/response **bodies**. Seeing those needs TLS plaintext, which
  means either a system-trusted CA (root) or an instrumented build (frida-gadget repackaging,
  hooking BoringSSL / Dart's HTTP stack). Not worth it: the same two endpoints and their
  payload fields are already recovered from the Dart AOT.
- **One small unknown left:** which endpoint the 4 identical 606/677-byte *business-API* calls
  hit (startup fetch, not firmware-related). Only bodies or a pinned-UI re-capture would name it.

## Optional cheap follow-up (if we ever need the bodies or exact endpoint names)

Start PCAPdroid → **do nothing for ~10 s** (idle baseline) → tap the update check **once** →
wait 10 s → stop. That isolates the single `check2` burst between two quiet windows; while the
printer stays idle the `34056`-style poll keeps running, so the check is easy to spot.
