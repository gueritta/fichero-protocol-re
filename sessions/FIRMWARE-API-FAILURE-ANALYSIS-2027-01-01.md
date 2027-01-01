# FIRMWARE-API-FAILURE-ANALYSIS — why the web-API attempts did not yield the A40/FICHERO 6181 image

**Date:** 2027-01-01 · **Scope:** read-only synthesis of every API-point attempt 2026-12-22 → 2027-01-01,
plus one new read of the saved login response (`/tmp/login_ok.json`) that closes a previously open lead.
No new probes were sent for this document except local file reads.

Target: FICHERO 6181 = AiYin A4 family, SDK class `Fichero6181` (aliases `A40a`, `D82S`, `D83`;
shipping-driver PPD `A40a.ppd` ≡ `FICHERO 6181.ppd`; FCC platform "A40", grantee Xiamen AiYin 2BDL3-A40),
chip YC3122-P, firmware `V3.0.0_YC`, USB SN `D4132W352613109`, shipping-driver USB name `USBPRINT\FICHERO_61811977`.

---

## 1. What was tried, at API points (chronological, with the answer)

| # | When | Endpoint | Sent | Answer | Reading |
|---|---|---|---|---|---|
| 1 | 12-22 → 12-29 | `GET api.fichero.luckjingle.com/api/apis/public/firmware` | guest `tourist_login` bearer; every selector: `bluetooth_name`, `sn`, `model`, `version`; `FICHERO_6181`, real SN, `V3.0.0_YC`, D11s/D11 Pro/5836/5622/CraftA4/IP-801, `type`, `printerCategorys`, `model=9`, unfiltered | `200 {msg,code:200,message,status:200}` — **no `data`** | Empty envelope for *everything* → this channel never serves a row (selector-insensitive). `POST` → 405. |
| 2 | 12-29 / re-poll | `POST api.gj.luckjingle.com/api/sdk/check2` | form `sn, softwareVersion, mac, model, bluetoothname` | USB SN `D4132W352613109` → `{success:true, result:"校验成功"}`; label SN `D4132W3S2613109` → `{success:true, result:"输入的AsKey错误或不存在"}` | AsKey validator only: "up to date" / "unknown serial". **`success:true` even on the error path** — verdict lives in `result`. |
| 3 | 12-29 | Swagger (`/doc.html`, `/v2/api-docs`, `/v3/api-docs`) on both luckjingle hosts | — | no firmware endpoint documented | closed |
| 4 | 12-31 | `POST metaprint-api.iprtapp.com/api/v1/firmware/latest` | exact 7-key body + full header set, **no** sign/nonce | anonymous staging `coreprint-api-stg` → `400 KICK_OUT`; prod `cprint-api` → 404; with account token → **`200 {"err":0}` no `data`** | Contract right, auth gate passed, no row. |
| 5 | 12-31 | `POST …/api/v1/firmware/upgradeN` | same | `500 {"err":1,"code":1,"msg":"Access unavailable"}`; the literal does not exist in the 2.6.6 build | closed |
| 6 | 12-31 | `POST …/api/v1/firmware/upgrade` | — | **write**: `{sn, result: SUCCESS\|FAIL}` post-flash outcome report | not a source |
| 7 | 12-31 | `POST …/api/v1/auth/login-guest` | `{identify, salt:"1"}` | staging `400 系统配置错误` (disabled server-side), prod 404 | credential-free token path closed |
| 8 | 12-31 | `/api/v1/auth/login`, `send-verify-code`, `code-login`, `exist`, `reset-password`, `one-click-login`, `third-login*` | — | login OK on the **metaprint** host; registration needs a real mailbox/handset + image CAPTCHA | human-in-the-loop only |
| 9 | 12-31 | `/api/v1/auth/*` on `cprint-api` | — | 404 for all | tenant mismatch |
| 10 | 12-31 → 01-01 | metaprint family ×4 (`metaprint-api.iprtapp.com`, `-cn.iprtapp.com`, `…aynapp.aiyinprinter.com.cn`, `-cn.aynapp.aiyinprinter.com.cn`) | body+token, `zh_CN` and `en_US` | `200 {"err":0}` on all four, both locales | same tenant behind regional names |
| 11 | 01-01 | cprint family ×5 + `cprint-api-stg…`, `coreprint-api-stg…` | token | `404` / `400 KICK_OUT` | other realms / absent |
| 12 | 01-01 | `x-metaprint-api-stg.iprtapp.com`, `coreprint-api-stg.iprtapp.com` | login + token | `400 账户或密码错误` / `KICK_OUT` | **token does not cross tenants** |
| 13 | 12-31 → 01-01 | OSS roots: `oss-proa.iprtapp.com`, `oss-prob.iprtapp.com`, `fs.iprtapp.com`, `oss-labelix-*`, `oss-proa.aynapp.*` | `GET /` | `403 AccessDenied` (Aliyun bucket **`ayn-labelix-cn-shenzhen`**) or NXDOMAIN | object store private |
| 14 | — | `/api/v1/oss/presigned` | `{filename}` → `OssBean` | **upload** presign keyed by a client filename; no read/arbitrary-key path | not a source |
| 15 | 12-31 | `/api/v1/device/structure`, `/api/v1/dictionary/picker`, `/api/v1/public/device/info` | token | 404 / 404 / `500 Access unavailable` | closed |
| 16 | 12-31 | `/api/v1/version/latest` | `modes:["TIP","FORCE"]` | app-version check, not firmware; the `modes` list is a **2-element constant** in the AOT (`app_res.dart` 0x15611bc/0x15611c8) | no unexplored mode values |
| 17 | 01-01 | **227** `/api/...` routes extracted from the blutter tree | — | firmware surface in 2.6.6 = exactly `/api/v1/firmware/latest` + `/api/v1/firmware/upgrade` | client surface exhausted |
| 18 | 01-01 | **Server's own route registry** (`data.access.backend` in the login response, 221 entries — see §1.1) | — | firmware entries: `/api/v1/firmware`, `/api/v1/firmware/latest` (最新版本), `/api/v1/firmware/upgrade` (更新) — nothing else; no `meta_hidden` entries; all `type: BACKEND`, app `metaprint` | **server side advertises the same surface** → no hidden/admin firmware route |
| 19 | 01-01 | GitHub code search, 11 queries (`gh`, `gueritta`) | — | no image, no source; independent project `pawelchcki/labeler` repeats the same negatives | external corroboration |
| — | (non-API, for completeness) | help.aiyin.com Freshdesk (only D11 Pro zip), aiyin.com download CMS/sitemap (39 driver/manual entries), fichero.eu (3 driver links), `prtmax/psdk-examples` (7 other-model images), BEEPRT Printer Tool, driver bundles, Wayback, grep.app | — | **no 6181 image** | §7.1 / §7.2 of `FIRMWARE-RESEARCH.md` |

### 1.1 The saved login response (new in this analysis) — closes the last API-side unknown

`/tmp/login_ok.json` (43 673 B): `{err:0, data:{access:{backend:[221 entries]}, token, user}}`.
Each entry: `{app:"metaprint", path, name (zh), type:"BACKEND", meta_auth 0|1, meta_hidden, seq}`.

- `meta_hidden` is **never 1** (25 entries `0`, rest absent) → no hidden routes advertised.
- `meta_auth` is `1` on 17 entries, `0` on 17, absent on 187 (field only present on 34 of 221).
- The full path list (220 unique paths) is in `sessions/ACCESS-BACKEND-ROUTES-2027-01-01.txt`.
- Firmware: only `…/firmware`, `…/firmware/latest`, `…/firmware/upgrade`.
- Server-advertised paths **not** in the 227-route client inventory, and worth one cheap read-only
  look (model metadata may carry firmware fields): `/api/v1/model-classification/query-capabilities`,
  `/api/v1/device/list`, `/api/v1/hardware/specifications`, `/api/v1/classification/structures`,
  `/api/v1/device-prefix/list`. (None is a firmware route.)

---

## 2. Failure points

### 2.1 The decisive controls (why this is "no data", not "bad request")

- **nonsense model control** — `unknown-model-xyz` returns the identical `200 {"err":0}` (no `data`):
  the handler is **not** doing a model lookup that misses; the route yields the empty success
  **unconditionally for this caller**.
- **guard still fires** — empty `sn`/`nn`/`mac_address` → `400 {"err":1,"code":1,"msg":"Invalid request parameters"}`:
  the §12.3 validator runs on a live authenticated handler ⇒ we are truly past validation.
- **server registry agrees** — the login's own `access.backend` tree lists the same three firmware
  entries and no hidden/admin ones (§1.1).

### 2.2 Structural blockers (each one independently sufficient; none fixable by a better request)

| ID | Blocker | Evidence |
|---|---|---|
| S1 | **Account class is plain user.** | JWT `sub`: role `普通用户`, `builtin:"NONE"`, role id `1044876362151759872`, app `metaprint`, user id `2137953294352257024`. |
| S2 | **No firmware record is exposed to that class.** | `{"err":0}` no `data` × all models × 4 hosts × 2 locales; both other firmware routes are writes. |
| S3 | **Object store is private and key-chained.** | bucket `ayn-labelix-cn-shenzhen` 403 on listing; the only way in is `link` from the row (absent) or `/api/v1/oss/presigned` (upload-only). |
| S4 | **Auth surface closed to automation.** | `login-guest` disabled server-side; register needs mailbox/handset + image CAPTCHA; tokens are tenant-bound (KICK_OUT across realms). |
| S5 | **The older LuckJingle channel is a validator, not a feed.** | `check2` = AsKey/up-to-date answer; `public/firmware` = empty envelope for every selector. |
| S6 | **`校验成功` is ambiguous.** | It means both "known device, nothing newer" and "no firmware exists" — unresolvable through this channel. |

⇒ **The failure is data-availability / authorisation-class, not credentials, contract, headers, host or
region.** A `link` cannot be obtained from any of the endpoints this client can call.

### 2.3 Our own process failures (cost, not root cause — fix these in the next run)

| ID | What happened | Cost | Rule for next time |
|---|---|---|---|
| M1 | First pass probed the **wrong tenant + wrong contract**: `cprint-api` with a `GET`+query `printerModel/firmwareVersion/firmwareType` shape and `download_url` field. Correct: `metaprint-api` + `POST` JSON 7-key body + `VersionBean.link`. | 1 pass | Derive host+route+body from AOT string anchors *before* probing; never probe a guessed contract. |
| M2 | The account was first created for the **staging** host → `400 账户或密码错误`; it only worked on the metaprint hosts. | 1 pass | Create/log in on the same tenant as the route. |
| M3 | **Serial mismatch**: printed-label SN `D4132W3S2613109` vs USB iProduct SN `D4132W352613109` → `AsKey错误` read as a rejection. | 1 reading | Vendor APIs key on the **USB iProduct serial**. |
| M4 | Concluded "no row for `FICHERO_6181`" **before** running a nonsense-model control; the control changed the meaning from "model miss" to "endpoint empty for this caller". | 1 reading | Put a nonsense + known-good control in the *first* batch. |
| M5 | `check2` returns `success:true` on its error path (`result` carries the verdict). | trap | Never treat the `success` flag as the verdict on this vendor. |
| M6 | APK acquisition burned 2 passes on Cloudflare-challenged mirrors before the XAPK came through the local browser. | ~1 day | Use the operator's browser/device capture earlier. |
| M7 | Secrets and scratch live only in `/tmp` (`mp_token.txt`, `login_ok.json`, `mpb_out/`, `metaprint.xapk`). | fragility | /tmp is volatile. The JWT is long-lived (exp `2109787727` ≈ 2036) but the **password was never stored** → re-login needs the operator. |
| M8 | Repeated re-probes of the same closed negatives across passes (host family, OSS, staging). | latency | A closed negative is closed. Re-probe only with a new hypothesis. |

### 2.4 Misreadings that were corrected (do not re-introduce)

1. §10's GET/query contract (`download_url`) — **refuted**; the live one is §12's POST + `link`.
2. "The host is `cprint-api`" — **wrong**; the app's live tenant is `metaprint-api.*`.
3. "No firmware row for the 6181" — **under-determined**; sharpened to "empty for every model".
4. "Registration/auth is the blocker" — **false**; auth was obtained and passed (§12.10).

---

## 3. What is actually left open (after this analysis)

| Lead | State | Cost to test |
|---|---|---|
| `access.backend` route registry | **closed today** — same three firmware entries, no hidden routes (§1.1) | — |
| Unprobed server-advertised catalogue reads: `model-classification/query-capabilities`, `device/list`, `hardware/specifications`, `classification/structures`, `device-prefix/list` | **untried** (cheap GETs; model metadata, may carry firmware fields) | ~5 requests |
| **Device-binding hypothesis** — the account never bound the printer; `/api/v1/cloud-print/bind-device`, `device-token`, `device-app/{device/state,print-jobs,files/upload-token}` may be the ownership/AsKey gate (`check2`'s "AsKey" vocabulary) | **untried** | 5–15 requests, stop at any paywall |
| Other AiYin apps not swept for firmware endpoints: `com.aiyin.corecreate` (holds the FICHERO model record), `com.lj.fichero` v1.1.5/1.1.18/1.1.20/1.1.23, `com.dingdang.newprint` 2.7.x (Luck Jingle SDK) | **untried** for firmware endpoints (audited only for the `1B 10` updater) | 1 APK + jadx/blutter pass each |
| Runtime capture: pair the printer to a phone running the official app, capture update-check traffic | **untried** | needs the operator's phone |
| Live `FF 10` bench capture (not API) | negative ×4 | — |
| A privileged/factory account or vendor distribution channel | not self-serve — **stop** | — |

## 4. Skills / tooling fit for this job (installed now)

`skill list` → 8 installed skills; `mcp list` → **0** MCP servers on this Mac identity;
`subagents get_capacity` → 8/8 free.

| Skill | Fit | How to use it here | Caveat |
|---|---|---|---|
| **reverse-engineer-anything** (REA v41) | **High** | APK/Dart-AOT/firmware artifacts, evidence ledger. | ~~REA MCP is **not registered** (`mcp list` → 0)~~ **SUPERSEDED 2027-01-01: `Rea` is enabled and callable on this node** (207 tools, `mcp list` → 1, runtime running) — see `../NEXT-AUDIT-ROUTING.md`. Route the next smali/firmware audit through `Rea:inspect_android_package` / `Rea:analyze_function` / `Rea:search_bytes` etc. The old `npx -y rea-agents@latest` CLI fallback and `/tmp/REA_SKILL.md` (gone, `/tmp` volatile) are no longer needed. |
| **webapp-testing** (Playwright) | **Medium-High** | Browser fetches for Cloudflare-challenged hosts (that is how the XAPK landed); runtime request capture. | The `browser` package's Playwright previously ran on a remote Linux → verify where downloaded files actually land. |
| **subagents** | **High** | 8 concurrent, self-contained tasks: one host/app/query per agent. | No model parameter; tasks get no chat history → paste facts. |
| **multi-node-collaboration** | **High** | macos node (BLE + /tmp state) ↔ android node. | — |
| **pdf** | Medium | Vendor datasheets/PDFs. | — |
| **server-connect** | Low | Only if a Linux box is needed for binwalk/unblob/REA firmware tools. | — |
| frontend-design / theme-factory / PackageBuilder | none | — | — |

Enabled packages that matter (tool surface, not skills): `super_admin` (terminal/PTY), `operit_editor`
(package/skill/mcp CLI), `system_tools` + `com.operit.bluetooth_debug` (BLE), `workflow` (scheduled
re-polls), `browser` (22 Playwright tools), `plan_mode_tools`.
Gaps: no MCP registered; no binwalk/unblob/ghidra on macOS without `brew install`.

## 5. Verdict

- **No 6181/A40 firmware from any API point reachable by this account class — closed negative.**
- The one API-side lead that this session had not enumerated (`access.backend`) is now closed too.
- Remaining untried leads are: unprobed catalogue reads, device-binding, other AiYin apps, runtime capture.
  Everything else has been exercised and recorded.

## 6. Source coverage — what this analysis included (and what it did not)

**Included (read for this analysis):**
- `fichero-protocol-re/sessions/*.md` (all 29 files), `FIRMWARE-RESEARCH.md`, `ISSUES.md`,
  `OPEN-QUESTIONS.md`, `PROTOCOL-6181.md`, `PROTOCOL-BOOTLOADER.md`, `PLAN-NEXT.md`,
  `firmware-6181-findings.md`, `audit/DEEPSEARCH-AUDIT-2026-12-31.md`, `recovered/**`.
- Mac `/tmp` scratch: `login_ok.json`, `mp_token.txt`, `mpb_out/asm` (blutter AOT),
  `fwprobe.py`, `fwprobe2.py`, `pl_audit.json`, `metaprint.xapk`.

**Not included at write time:** the Mac Operit2 **chat database**
(`~/Library/Application Support/Operit2/runtime/identities/identity-1798182335284-23a21762/data/database/operit2.sqlite`,
258 MB — ~30 firmware-related chats incl. subagent chats such as “Recover /api/v1/firmware/latest request”,
“Re-poll LuckJingle firmware endpoint”, “Extract Metaprint APK OTA endpoint”, “Assess updated Metaprint firmware
research”). The session notes used here are the written outputs of those chats.

**Cross-check performed 2027-01-01 on a read-only copy of that DB** (`/tmp/operit_ro.sqlite`):
- no API probe result in the transcripts is missing from the session notes used here;
- the leads marked *untried* in §3 (`query-capabilities`, `hardware/specifications`, `bind-device`,
  `cloud-print`, `device-app`) appear in the transcripts **only inside AOT grep output / analysis text**,
  never as a live probe response → the “untried” label stands;
- chat-only host mentions (`img.fichero.luckjingle.com`, `api.gj.img.luckjingle.com`,
  `test.fichero.luckjingle.com`) are the LuckJingle asset CDN and a plain-HTTP mirror of the same DB,
  already recorded in `recovered/final/scraper/README.md` — nothing new.
