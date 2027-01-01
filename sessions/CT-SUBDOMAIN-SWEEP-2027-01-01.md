# CT / subdomain sweep — 130 hostnames from the cert logs, none serves firmware (2027-01-01)

> Untried until now: the two LuckJingle/AiYin domains are old enough to be in the Certificate
> Transparency logs. `crt.sh` JSON sweep + DNS + root-URL probe — **no firmware host exists**.

## What was queried

```
https://crt.sh/?q=%25.<domain>&output=json
```

| domain | certs | distinct names |
|---|---|---|
| luckjingle.com | 1222 | 72 |
| iprtapp.com | 598 | 53 |
| aiyinprinter.com.cn | 64 | 4 |
| ai-yin.cn | 0 | 0 |

## What actually resolves (and what it is)

| host | answer | what it is |
|---|---|---|
| `download.luckjingle.com` | 403 | plain 403 |
| `app.download.luckjingle.com` | 200 | LuckJingle **app-download** SPA (Vite). Its bundle calls `/api/apis/public/{appDownload/list,appVersion/list,productSnRange/match,manualsList,euDeclarationList,consumable,…}` — no firmware |
| `tp.download.luckjingle.com` | 200 | “**A4-8028 Driver Download Center**” — Windows/Mac driver zips only |
| `api.eu.luckjingle.com`, `api.cn.luckjingle.com` | 200 | **admin SPA “luckjingle app管理”** (cert = `admin.app.luckjingle.com`; `api.eu` cert expired 2026-09-30) — not a mobile API |
| `api.pp.luckjingle.com` | 200 | “luckjingle后台管理框架 v3.8.0” (RuoYi-style admin backend banner) |
| `pso.fichero…`, `pso.gj…`, `pso.transkoi…` | 200 | small web apps (`Vite App` / `Luckjingle` / `TransKoi CancelAccount`) |
| `guestkey.iprtapp.com` | 200 | uni-app page titled “visitor” |
| `realtime-api.iprtapp.com` | 200 | `hello` (websocket-ish service) |
| `universal-api.iprtapp.com` | 404 | `{"err":1,"code":404,"msg":"Not Found"}` |
| `wiot.iprtapp.com` | 200 | `{"hello":"world"}` |
| `fs.iprtapp.com`, `oss-deva.iprtapp.com` | 403 | Aliyun OSS `AccessDenied` (same private bucket family as `oss-proa`) |
| `api.gj1…`, `api.luckjingle.com`, `pso.luckjingle.com`, `api.dj2…` | NXDOMAIN | — |

Also probed the public Fichero catalogue that the app-download SPA uses:
`GET api.fichero.luckjingle.com/api/apis/public/manualsList` → 8 manuals (incl. **FICHERO_6181**
English manual PDF, `type: FICHERO_6181`); `appDownload/list`, `appVersion/list`,
`euDeclarationList` → 401 (auth), and they are app/doc lists anyway.

## Reading

- CT adds ~130 hostnames that the AOT never mentions — but every live one is a website, admin
  console, driver page, app-download page or OSS bucket. **No firmware/file host, no other
  API tenant with firmware data.**
- Combined with §7.3 (API negatives, wire capture, old APK versions): the public LuckJingle /
  AiYin surface has no 6181 firmware anywhere reachable.

## What is still open (the honest remainder)

1. `ISSUES.md` §2 — `FF 10 a b c d` payload semantics (bench item; not a firmware source).
2. A privileged account (factory / after-sales) or an official vendor request — outside our
   reach, no privilege bypass attempted.
3. Hardware: open the printer and read the flash (SWD/UART) — the only technical route left to
   an actual 6181 image; not attempted, needs physical access, method unverified.
4. Guessing OSS object keys / admin logins — off limits, and the buckets answer 403.
