# BLE `getKey` → `device_secret` on the 6181 — tested, NEGATIVE (2027-01-01)

> Continuation of the binding lead in `sessions/CATALOGUE-CLOUDPRINT-BIND-PROBES-2027-01-01.md` §3.
> Question: the server wants `device_secret` **or** `verify_code` for
> `POST /api/v1/cloud-print/bind-device`; can the bench 6181 give us `device_secret` over BLE?
> Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`. **Read-only**: two 4-byte query
> frames over BLE, a wakeup and an enable; **no raster, no motor, nothing flashed**; health check
> `10 FF 20 F0` before and after.
> Script: `probes/probe_getkey.py`.

## 1. Answer

**No.** The printer answers `10 FF 20 00` with **nothing on FF01** (only the routine FF03 credit
frames `01 03`) and stays ALIVE (`FICHERO_6181` on health). Two runs: plain, and after
`10 FF FE 01` enable. So this model has no `device_secret` to hand out, and with `verify_code`
already unreachable (needs a cloud-online printer; `ENABLE_NET='0'`) **the bind cannot be
performed at all** — the binding hypothesis is now closed from both halves.

## 2. How the app gets `device_secret` (2.6.6 blutter tree)

| Step | Evidence |
|---|---|
| state armed | `readMark = ReadMark.OPERATE_GET_KEY` (static `0x1fd4`) — `readmark` enum index **0x22** (`[pp+0x4cb30] Obj!ReadMark@23871e1`), set at `views/bottom_sheet/printer_link/wifi/logic.dart:0x1c1a838` and `.../wifi/esc_config/logic.dart:0x1c15060` — both in the **WiFi cloud-print link** flow, immediately before `PrinterManager().esc().clear().getKey().write()` |
| request | `BasicESC::getKey()` (`psdk_fruit_esc/src/esc_base.dart:0x1c15624`) pushes an `EGetKey` arg; `EGetKey.header()` (`psdk_fruit_esc/src/args/egetkey.dart:0x20bf178`) returns the ints **[0x20, 0x1FE, 0x40, 0]** |
| reply | `PrinterManager::onReceive` dispatches on `readMark.index` through the `_Int32List(39)` jump table at `[pp+0x21798]` (base `0x14a90b0`, `br x3` at `0x14a9150`): index **0x22 → offset 0x18ac → `0x14aa95c`**, which does `readMark = NONE; device_secret = String.fromCharCodes(<received bytes>)` → `StoreStaticField(0x1e0c)` (`0x14aa980`). The same static is read by the bind body at `printer_link/cloud/logic.dart:0x1c0d00c` (`device_secret` key) |
| mapping cross-check | table index 0x0a (OPERATE_PRINTERNN) → `0x14a96ec`, which fires `PrinterNnEvent`; index 0x1c (OPERATE_LEARN_GAP) → `0x14aa578`, which fires `PrinterLearnGapEvent` — both match their enum names, so the index → block mapping is right |

**Only `getKey()` sends it** (`grep '23871e1'` across the tree = the two WiFi sites only).

## 3. Recovering the wire frame — the PSDK `<<1` rule (new)

The metaprint `psdk_fruit_esc` arg headers store **every wire byte shifted left by one**;
`byte = int >> 1`. Validated against commands we already know on the wire from earlier passes:

| arg class | header ints | `>>1` → wire | matches |
|---|---|---|---|
| `EModel` | 20 FE 40 1E0 | `10 FF 20 F0` | the documented model / liveness query ✅ |
| `EEnable` | 20 FE 1FC 2 | `10 FF FE 01` | `enablePrinterLuck` ✅ |
| `EStopJob` | 20 FE 1FC 8A | `10 FF FE 45` | `stopPrintJobLuck` ✅ |
| `EPaperType` | 20 FE 20 6 | `10 FF 10 03` | `setA40aPaperTypeNoCallback` ✅ |
| `EState` | 20 FE 80 | `10 FF 40` | status query ✅ |
| `ELocation` | 36 C2 | `1B 61` | ESC/POS `ESC a` (align) ✅ |
| `ELineDot` | 36 94 | `1B 4A` | ESC/POS `ESC J` (feed dots) ✅ |
| `EPosition` | 3A 18 | `1D 0C` | `GS FF` (position) ✅ |
| **`EGetKey`** | **20 FE 40 0** | **`10 FF 20 00`** | ← the probe below |

So the metaprint app and the LuckJingle SDK speak the **same `10 FF …` wire dialect**; the
metaprint layer is just a Dart implementation of it. (Maps every future metaprint command to a
wire frame by halving its header ints.)

## 4. Bench probe — two runs, both silent

`probes/probe_getkey.py` (address found by name `FICHERO_6181_BLE`, macOS UUID
`AA4BF518-17EA-96E0-116C-9287F8B73C91`), FF01 + FF03 notify, MTU 500:

Run 1 — plain:

| t | action | capture |
|---|---|---|
| 1.2 s | `00`×12 wakeup | FF03 `01 07`, `02 b9 00` |
| 1.7 s | `10 FF 20 F0` (health pre) | **FF01 `FICHERO_6181`** → ALIVE |
| 5.0 s | **`10 FF 20 00`** | FF03 `01 03` only — **no FF01 payload** (waited 5 s) |
| 10.3 s | `10 FF 20 F0` (health post) | **FF01 `FICHERO_6181`** → ALIVE |

Run 2 — after `10 FF FE 01` enable (the preamble the app uses around device commands):

| t | action | capture |
|---|---|---|
| 1.2 s | `10 FF 20 F0` | FF03 `01 03` + FF01 `FICHERO_6181` |
| 3.9 s | `10 FF FE 01` | — |
| 5.2 s | **`10 FF 20 00`** | nothing on FF01 for 8 s |
| 13.6 s | `10 FF 20 F0` | FF03 `01 03` + FF01 `FICHERO_6181` → ALIVE |

The `01 03` frames are the ordinary FF03 credit top-ups (documented in `PROTOCOL-6181.md`), not an
answer — the same frames appear on health rounds with no getKey in between.

**Cross-check:** the same frame had already been fired blind as a tier-1 getter on 2026-12-29
(`sessions/RE-RUN-2026-12-29-tier12.md` §1.7 `10 ff 20 00` → NO-REPLY, ALIVE) and is named
`EGetKey` in `ble-web/protocol.js:182`. Today's run adds the **why it matters** (it is the
`device_secret` read of the bind flow) and confirms the negative from the request side.

## 5. What this closes

| Bind input | Status |
|---|---|
| `device_secret` (BLE read) | **closed** — the 6181 does not answer `10 FF 20 00`; the app only ever asks for it on the **WiFi** printers (`ENABLE_NET='0'` for `FICHERO_6181` in `/api/v1/device/list`) |
| `verify_code` (code pushed to the printer) | **closed** earlier — `/api/v1/public/device/push-verify-code` → `500 无法访问`; needs a cloud-online printer |
| server gate | `POST /api/v1/cloud-print/bind-device` → `400 设备密钥或验证码至少提供一个` |

⇒ the cloud-print binding cannot be reached for this unit by any API-only route. The follow-up
"bind then re-run `firmware/latest`" stays **untested, and untestable** unless the printer is
provisioned with a key (WiFi model) or the vendor supplies one.

Nothing was flashed, no raster was sent, the printer stayed ALIVE after both runs.
