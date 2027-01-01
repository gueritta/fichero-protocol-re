# `firmware/latest` firmware-version sweep — still `{"err":0}`, no row (2027-01-01)

> Question from the operator: could a *different* `firmware` (current-version) value make
> `POST /api/v1/firmware/latest` return the latest row? Answer: **no** — the endpoint is
> version-insensitive (it already returned the empty success for nonsense models, §12.11.1).
> One token-authenticated POST per value, metaprint account token, read-only.

## What was sent

`POST https://metaprint-api.iprtapp.com/api/v1/firmware/latest`

```
{"modes":["TIP","FORCE"],"sn":"D4132W352613109","name":"FICHERO_6181_BLE",
 "model":"FICHERO_6181","firmware":"<varies>","nn":"98:52:11:00:28:E8",
 "mac_address":"98:52:11:00:28:E8"}
```

(device identifiers now the real ones: BLE MAC `98:52:11:00:28:E8`, BLE name `FICHERO_6181_BLE`;
the earlier passes used `AA:BB:CC:DD:EE:FF` and `FICHERO A4` — same answer either way).

| `firmware` | answer |
|---|---|
| `0.0.0` | `200 {"err":0}` (no `data`) |
| `0.0.1` | `200 {"err":0}` |
| `1.0.0` | `200 {"err":0}` |
| `2.0.0` | `200 {"err":0}` |
| `3.0.0` | `200 {"err":0}` |
| `V3.0.0_YC` (the printer's own version string) | `200 {"err":0}` |
| `3.0.1` | `200 {"err":0}` |
| `9.9.9` | `200 {"err":0}` |
| `""` (empty) | `400 {"err":1,"code":1,"msg":"请求参数错误"}` ← the §12.3 guard, unchanged |
| `0.0.0` + `model:"unknown-model-xyz"` (control) | `200 {"err":0}` |

## Reading

- Every non-empty version gets the identical empty success, from `0.0.0` to `9.9.9` and
  including the exact device string `V3.0.0_YC`; the guard still fires on an empty string
  (`请求参数错误`) so the handler is reached and validated.
- So there is no "send a lower version and get the row" behaviour to exploit: the handler has no
  row to return for this account class. This adds 9 more data points to §12.11.1 / §7.3.

## Side note — NN not fetched

Tried to read the printer's `nn` string first (`10 FF 20 F9`, ENN, which answers `NN0000531`
on other AiYin models per `VENDOR-PSDK-AIYIN-CROSSCHECK.md`): `BleakScanner` did not see
`FICHERO_6181_BLE` (it was connected to the phone app / idle), so the query was not sent.
Not needed for the verdict — `nn` is part of the same ignored payload.
