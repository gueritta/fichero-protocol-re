# CHECK2-REPOLL — read-only re-poll of the LuckJingle firmware channels (2026-12-29)

> **Question:** re-poll the only live firmware channel (`check2` + `public/firmware`) with the
> real serial — is a `FICHERO_6181` / A4 image served now?
> **Verdict: still negative.** No firmware row, no URL, no version/size/sha. Nothing downloaded,
> nothing flashed; HTTP only, read-only, node = macos (`core-1798182353567-92afc272e040454a9198d66a2980b059`).

## 1. Fresh guest token

`POST https://api.fichero.luckjingle.com/api/apis/auth/tourist_login?deviceId=repoll-2026-12-29`
→ **HTTP 200**, `{"msg":"success","code":200,"data":{"token":"eyJ…"},"message":"success","status":200}`.
Token kept in `/tmp/t2_repoll/login.json` only (never written into the repo).

## 2. Endpoint re-polls (one attempt each; status + body recorded here)

### 2.1 SDK check — `POST https://api.gj.luckjingle.com/api/sdk/check2`

Form fields per `PROTOCOL-BOOTLOADER.md` § Distribution chain: `sn, softwareVersion, mac,
model, bluetoothname`. First attempt used the **label** serial `D4132W3S2613109`
(`PROTOCOL-6181.md` hardware-verification table) with `softwareVersion=V3.0.0_YC`,
`mac=` (empty), `model=FICHERO_6181`, `bluetoothname=FICHERO_6181_BLE`.

```
HTTP 200
{"success":true,"message":"输入的AsKey错误或不存在","code":200,
 "result":"输入的AsKey错误或不存在","timestamp":1798745425043}
```

`success` is **true even on this error path** — the verdict lives in `result`/`message`
(GB2312 decoded: "the AsKey entered is wrong or does not exist").

Retry of the **same** endpoint with the serial the prior session actually recorded
(`FIRMWARE-SOURCE-SEARCH-2026-12-29.md` §1 → `D4132W352613109`, i.e. the USB iProduct from
`FIRMWARE-RESEARCH.md` §2, digit `2` not letter `S`) and the identical other fields:

```
HTTP 200
{"success":true,"message":"校验成功","code":200,"result":"校验成功","timestamp":1798745429570}
```

→ identical to the 2026-12-22 record: **校验成功 = up to date, no firmware row for this device.**
Adding an explicit empty `asKey=` field does not change the AsKey verdict.

**Two things this re-poll settles that the prior record left fuzzy:**
1. The vendor keys on the **USB iProduct serial `D4132W352613109`**, not the printed label
   `D4132W3S2613109` (which the API rejects as an unknown AsKey). The prior session's
   check2 result was therefore taken with the correct serial — the negative stands.
2. The check2 response shape now carries a `timestamp` (ms epoch) field the 2026-12-22
   capture did not show; shape is `{success, message, code, result, timestamp}`.

### 2.2 Firmware row — `GET https://api.fichero.luckjingle.com/api/apis/public/firmware`

`Authorization: Bearer <token>`, query `bluetooth_name=FICHERO_6181_BLE`,
`sn=D4132W3S2613109`, `model=FICHERO_6181`, `version=V3.0.0_YC`:

```
HTTP 200
{"msg":"success","code":200,"message":"success","status":200}
```

**Bare success envelope — no `data`, no `data.media.files`, no URL** — same as every
selector tried on 2026-12-22/29. Nothing to record as version/size/sha256.

## 3. Verdict

| Channel | HTTP | Response shape | Firmware URL |
|---|---|---|---|
| `POST api.gj.luckjingle.com/api/sdk/check2` (sn `D4132W352613109`) | 200 | `{success, message, code, result:"校验成功", timestamp}` | **none** |
| `POST …/api/sdk/check2` (label sn `D4132W3S2613109`) | 200 | same keys, `result:"输入的AsKey错误或不存在"` | none (serial rejected) |
| `GET api.fichero.luckjingle.com/api/apis/public/firmware` | 200 | `{msg, code, message, status}` — **no `data`** | **none** |

**Still negative: no FICHERO_6181 / A4 image is served as of this re-poll.** `V3.0.0_YC`
is current. The distribution chain in `PROTOCOL-BOOTLOADER.md` is unchanged and remains
the only live channel to watch.
**⟵ STALE (2026-12-31) — superseded.** `check2`/`public/firmware` is *not* the only live
channel; the recovered route is `POST metaprint-api.iprtapp.com/api/v1/firmware/latest →
VersionBean.link`, and it is negative even authenticated (`FIRMWARE-RESEARCH.md` §7.1). See
the second pass `sessions/FIRMWARE-SOURCE-SEARCH-2026-12-31.md`.

## 4. Notes / limits

- Cap respected: one re-poll per endpoint; the only repeat was the check2 serial-swap
  diagnostic above (same endpoint, same day, to explain the AsKey verdict). No looping,
  no selector sweep — the 6181 selector sweep was already done negative on 2026-12-22/29.
- The `AsKey` wording in `result` shows check2 is an asKey validator; that vocabulary
  aligns with the 2026-12-29 bootloader audit (`NOTES.md` § Recon summary).
- Scratch: `/tmp/t2_repoll/{login.json,check2.json,fw.json}`. Nothing downloaded from the
  firmware endpoints; no file other than this note was touched.
