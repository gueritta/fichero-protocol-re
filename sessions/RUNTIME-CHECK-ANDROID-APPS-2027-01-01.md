# RUNTIME CHECK — official Fichero apps on the phone, update check says "latest" (2027-01-01)

> Last untried lead of `NEXT-RUN-FIRMWARE-API-PROMPT.md` (lead 4, runtime). Done at the **UI
> level** on the operator's Android phone with the bench 6181 BLE-bonded. No HTTP interception
> (see §4); no device write, nothing flashed.

## 1. Setup

- Node: android `core-1798472378812-e789e609f3c342d8b3a770726561642a` (`2512BPNDAG`).
- Installed apps that matter: `com.aiyin.metaprint` (**branded “FICHERO”** — the AiYin/MetaPrint
  app), `com.lj.fichero` (“Fichero Printer”, LuckJingle), `com.aiyin.aiyinprintservice`,
  `com.aiyin.config_wifi`, plus `moe.shizuku.privileged.api` / `no.nordicsemi.android.mcp`.
- Bluetooth: **`FICHERO_6181_BLE` 98:52:11:00:28:E8 is bonded** (`list_bluetooth_bonded_devices`).
- `global/http_proxy` does not exist on this ROM (unset), no root on the phone; the Operit node
  terminal is a proot Linux without Android system binaries.

## 2. What was done

1. `start_app com.aiyin.metaprint` was requested; the screenshot taken right after showed the
   **Fichero login screen** (email + emailed code, no password) — but that screen was
   `com.lj.fichero` (the operator had opened Fichero; `com.aiyin.metaprint` is *not*
   Fichero-branded). No claim is made about metaprint's UI; the runtime check below was done in
   `com.lj.fichero`, which is the app whose backend the account/token work used
   (`email_register` on `api.fichero.luckjingle.com`, `sessions/LUCKJINGLE-USER-TOKEN-2027-01-01.md`).
2. Launched `com.lj.fichero` (“Fichero Printer”) → home screen shows the printer **FICHERO_6181**,
   status “Not connected”. Operator connected the printer, opened the device/firmware entry and
   **tapped update** (logged in).
3. **The app answered: “we're on the latest firmware”** — no version offered, no download, no
   flash.

## 3. Reading

- This is the app's own verdict with a real printer attached and a logged-in account, and it
  matches the API negatives exactly: `public/firmware` returns an empty envelope (guest *and*
  user token) and `sdk/check2` answers `校验成功` for USB SN `D4132W352613109`.
- So the LuckJingle/Fichero feed has nothing newer than `V3.0.0_YC` for this unit — **the runtime
  path corroborates the closed negative**.

## 4. Not done — HTTP interception

- Not attempted: the app is Flutter (Dart `HttpClient` does not read Android's global HTTP proxy),
  the phone is not rooted and there is no system-CA path for a MITM CA on this ROM; TLS
  interception would have needed a root/CA install or a VPN-based capture app.
- Consequence: no wire capture of the update check — but the **client-side outcome** (“latest”)
  and the API-level answers line up, so nothing is left that a capture would change.
  (`x-session-id` / dynamic-header hunches are moot: the endpoint is selector-insensitive and
  returns no `data` for every model, including nonsense.)

## 5. State after this pass

| Lead | State |
|---|---|
| catalogue reads, cloud-print binding, sibling apps | closed (previous passes) |
| Fichero-app user token (LuckJingle) | closed — `public/firmware` empty with a real user token |
| **runtime check** | **done (UI level) — app says “latest”** |
| HTTP wire capture of the update check | not done (no MITM path on this phone); would not change the verdict |

Nothing was written to the printer in this pass.
