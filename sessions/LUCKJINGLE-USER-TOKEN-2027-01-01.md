# LUCKJINGLE / FICHERO-APP ACCOUNT TOKEN — real user token obtained, `public/firmware` still empty (2027-01-01)

> Follow-up to `NEXT-RUN-FIRMWARE-API-PROMPT.md` lead 4's account route and to
> `sessions/CATALOGUE-CLOUDPRINT-BIND-PROBES-2027-01-01.md`: every earlier probe of the
> LuckJingle firmware channel used a **guest** `tourist_login` bearer. Operator supplied a real
> Fichero-app account; this pass logged in through the app's own endpoints and re-polled.
> HTTP only, read-only on the vendor side. Tokens live in `/tmp` only (never in the repo).

## 1. Bottom line

- **The Fichero/LuckJingle auth contract is now mapped** (and one wrong guess corrected):
  `POST /api/apis/auth/email_register` takes **`{email, code}`** — the code field is **`code`**,
  *not* `emailCode` (that spelling always answers `702`). Success →
  `{"msg":"success","code":200,"data":{"token":"<HS512 JWT, payload login_user_key>"},"status":200}`.
- **A real user token was obtained** (account `catadioptrie@gmail.com`, created by that call).
- **With the real user token the firmware channel is still empty**: `GET
  api.fichero.luckjingle.com/api/apis/public/firmware` → `200 {"msg":"success","code":200,
  "message":"success","status":200}` with **no `data`**, for the 6181 selectors *and* with no
  params at all — identical to the guest-token answer. `sdk/check2` with the user token is also
  unchanged (`校验成功`).
- ⇒ the login lever is **closed**: an authenticated Fichero-app user gets no firmware row. The
  LuckJingle channel stays an empty feed for this model.

## 2. The auth surface (probed, by host)

| call | `api.fichero.luckjingle.com` | `api.gj.luckjingle.com` |
|---|---|---|
| `POST …/api/apis/auth/password_login {email,password}` | **404** route absent | **401 `User does not exist/Incorrect password`** → route exists |
| `POST …/api/apis/auth/get_email_code {email,type}` | 200 (empty body) | 200 (empty body) |
| `GET …/api/apis/auth/get_email_code` | 405 (POST-only) | 405 (POST-only) |
| `POST …/api/apis/auth/get_email_code {email}` (no `type`) | **500** | — |
| `POST …/api/apis/auth/email_register {email,emailCode}` | `702 Invalid verification code` | `702 Verification code has expired` |
| `POST …/api/apis/auth/email_register {email,code}` | **200 + `data.token`** ✅ | (not needed) |
| `…/auth/login`, `/auth/email_login`, `/auth/code_login`, `/auth/emailLogin` | 404 | 401 (filter, no route) |

Notes:
- `get_email_code` requires `type` (`1` and `"1"` and `"LOGIN"` all accepted → no value validation).
  **Server-side requests return 200 but no mail is delivered** — the operator confirmed only
  codes requested **in the Fichero app itself** arrive. So the usable flow is: operator requests
  the code in the app → hands it over → API `email_register {email, code}` within its short TTL.
- Error wording differs per host: `fichero` says *Invalid verification code*, `gj` says
  *Verification code has expired* — both are `code:702`.
- Login = **register-or-login**: `email_register` with a live `code` returns a token whether the
  address was new or existing.
- Token shape: HS512 JWT, payload `{"login_user_key": "<uuid>"}` (session key, not a user id).

## 3. The firmware channel with the real user token — still empty

```
GET https://api.fichero.luckjingle.com/api/apis/public/firmware
    ?bluetooth_name=FICHERO_6181_BLE&sn=D4132W352613109&model=FICHERO_6181&version=V3.0.0_YC
Authorization: Bearer <user token>            -> 200 {msg:success, code:200, status:200}   (no data)
Authorization: Bearer <guest token>  (control) -> identical
    (no query params at all, user token)        -> identical
    ?type=1&printerCategorys=2&model=9          -> identical
POST https://api.gj.luckjingle.com/api/sdk/check2   (form sn/softwareVersion/mac/model/bluetoothname)
    with user token                              -> {success:true, result:"校验成功"}   (as before)
```

Same envelope as every guest probe → **this channel never carries a row for this model**, logged
in or not. (Consistent with the channel being an updater feed that only has entries for models
the vendor publishes firmware for; D11 Pro is the only public AiYin image.)

## 4. What this closes

| Item | State |
|---|---|
| LuckJingle/Fichero **user** token (vs guest) | **closed** — a real account token was obtained and used; `public/firmware` empty, `check2` unchanged |
| Fichero-app auth contract | **recovered** — `email_register {email, code}`; `get_email_code {email, type}` (server-side sends don't deliver) |
| remaining | runtime capture on the operator's phone (the last untried lead of the next-run prompt) |

Nothing was flashed or written to a device. The new account exists only on the vendor's side
(`catadioptrie@gmail.com`); its token is in `/tmp/lj_user_token.txt`, not in this repo.
