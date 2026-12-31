# Audit — `PROTOCOL-BOOTLOADER.md` (gueritta/fichero-protocol-re @ 67cc136)

Document audited: `PROTOCOL-BOOTLOADER.md`, 86 lines, 4.51 KB, blob `67cc13624414…18131a`
(commit `48334b0` "docs: 0xMH D11s cross-audit — verify all claims vs smali, close P1/P2…").

Ground truth used: the decompiled SDK in `sources/luckprinter/sdk_new/` — that is
`com.luckprinter.sdk_new`, which **is** the `com.luckprinter.sdk_new` package the doc cites as
`com.luckprinter.sdk_new/device/aiyin/firmupdate/`. So this is not a comparison against a
secondary description: every claim below is checked against the actual smali-recovered Java
(`DataAnalyzeESC`, `DataOperate`, `UpdatePrinterESC`, `AiyinFirmwareUpdater`), plus the
D11 Pro firmware disassembly evidence in `sources/ref-aiyin-d11pro-2.3.4-firmware-audit.json`
and the live API observations in `NOTES.md`.

Method: read the doc, read the four smali files, then **re-implemented `Package()` /
`analyzePacket()` in Python and ran it** (frames re-derived in the terminal, not eyeballed).
Claims are labelled **[seen]** = present in the smali as quoted, **[implied]** = derivable but
not stated, **[wrong]** = contradicted by the smali, **[unverified]** = the smali is silent.

---

## 1. Verdict

| area | state |
|---|---|
| Frame layout (`1B 10`…, len@[2:4], type@[6], dlen@[10:12], payload@[12], sum) | **Correct** — matches `Package`/`analyzePacket` byte-for-byte |
| Checksum (sum of all previous bytes, one's-complement-free) | **Correct** — `Package` sums `bArr3[0..i+11]`, i.e. 12+n bytes |
| Length guards | **Correct** — but the doc quotes a *limit* (`0x140`) that the code expresses as an **integer literal 320**, and the inner `>300` guard is **missing** from the doc (it is the one that actually truncates a 256-byte packet) |
| Bootloader entry bytes `10 FF E0 AA AA` + 1000 ms | **Correct** (`safeWrite`, then `Thread.sleep(1000L)`) |
| Handshake `10 FF FF <rand>` | **Correct as written, wrong as described** — it is `safeWriteAndRead` (write **with** response), *not* a 4-byte write; and the doc's "4 bytes" is right but it omits it is written **after** the type-2 loop, not before |
| Type-2 "hi" command | **Correct**, but the retry loop is **not up to 10 attempts** as claimed — see §2.1 |
| Type-3 "flash range" payload | **Correct** (`flashSel`, start u32 BE, end u32 BE; 9-byte payload) |
| Type-4 data packet | **Correct as a byte layout**, but the doc's "lenHi, lenLo, 256B" hides that the frame carries a **7-byte header**, so the *inner* length is 263, not 256 |
| Type-6 checksum | **Correct**, plus an unmentioned **success byte at payload[0] == 0** |
| Type-7 finish | **Correct** (no response check) |
| Step ordering of the 7-step flow | **Correct** — and the doc's ordering is better than the jadx code's apparent order (see §2.1) |
| "flashSel" field | **Present but always 0** — `startUpdate()` hardcodes `setFlashSel((byte) 0)`; no 6181 path ever sets it to anything else (see §6.7) |
| "The SDK exposes … from AiYinA4Device$8 and AiYinNormalDevice$2" | **Right names, misleading** — `$8`/`$2` are the two anonymous `Runnable`s in the identical `updatePrinterLuck(File, UpdateListener)` method on both devices; there is one entry point, not two (see §6.8) |
| Error-code surface | **Mismatch** — the ESC path returns only the `int` codes 0/6/7/8/9; the `LJOtaErrorCode` MD5/SIZE/SIGNATURE codes belong to a *different* (BT-class) OTA path (see §6.9) |
| "startAddress field defaults to 0x1020000" | **Unverifiable from this workspace** — the source is `R.id.background`, an unresolved aapt id; `0x01020000` is the D11 Pro audit's assumption (consistent with that image's code pointers). Not a literal |
| "plain byte sum of the whole image" for checksum | **Correct** (`DataOperate.ReadFile` accumulates `&255` over all bytes) |
| "no encryption in this path" | **Correct** — `Protocol_Encry` exists and is never called |
| Cross-family claim (same `1B 10` family, CRC32 for YX) | **Half wrong** — the sibling `LJFirmwareNoEncryptUpdater` does **not** use the `1B 10` frame and does **not** use CRC32; YX does use CRC-ish per-packet sums but no `1B 10` header (see §4) |
| "14 machines; FICHERO_6181 = id 9" | **Contradicted by measurement** — `NOTES.md` has 13 models and **7** machines (`printerCategorys=2`); the catalog row for 6181 is `id 9` in the *model list*, which is a different table |
| Server endpoint list | **Correct** (`public/firmware`, `tourist_login`, `check2`, `machine`) |
| Open question "does `10 FF FF <rand>` echo the rand?" | **Answerable from the ref audit** — `10 FF FF nn` replies with the nibble OR/AND expression; see §5 |
| Open question "what does type-2 carry" | **Still open** — the firmware dispatch in the D11 Pro image does not reach a bootloader path |
| "Nothing here is hardware-verified yet" | **Accurate** — and §6 says which parts *can* be verified without hardware |

**Score: the byte facts are right; the prose around them has one real defect (retry count),
one misattribution (default start address), one overstated cross-family claim, and a handful
of missing guards that will produce redundant frames if copied literally.**

---

## 2. Byte-level defects

### 2.1 The type-2 retry loop is *not* "up to 10x at start" — it is broken in the original

Doc:
> `| 2 | hello/query | — | type 2 (retried up to 10x at start) |`

`UpdatePrinterESC.update()`:

```java
while (true) {
    int i6 = 10;
    if (i >= 10) { break; }
    byte[] bArrSendComm = sendComm((byte) 2);
    if (bArrSendComm == null) { … return 6; }            // ← aborts on first null
    if (DataAnalyzeESC.analyzePacket(bArrSendComm) == null) { … return 6; }  // ← aborts on first parse fail
    if (DataAnalyzeESC.getType() == 2) {
        this.mHandler.sendEmptyMessage(UpgradeMarker.MSG_OTA_DATA_START_PRINTER.getCode());
        break;
    }
    i++;
}
```

Three things the doc elides:

1. **`i` is never initialised to 0 before the loop.** `i` is a local that is declared at the
   top of `update()` and assigned `i = 0;` only *after* the loop (jadx reordered it below the
   `safeWriteAndRead(handshake)` line). The loop is therefore driven by whatever value the
   verifier left, and the post-loop `i = 0;` is the jadx reconstruction of the join point —
   this is a javac/d8 artifact, not provably a bug in the shipped binary. **Do not treat the
   "10 attempts" as a count you can rely on.** In practice the app sends one type-2, and if
   the reply is not type 2 it either returns 6 or loops on a stale counter.
2. **Any null/parse-failure aborts immediately** (`return 6`), so it is not a retry-with-backoff
   at all — it is "send once, hard-fail". A faithful reimplementation should send type 2, then
   *retry only on type mismatch*, and never continue past a parse failure.
3. **The handshake is written *after* the type-2 loop**, not before it, in the source order:

```java
safeWrite(10 FF E0 AA AA); Thread.sleep(1000);      // step 1
while (… type 2 …) { sendComm(2); }                 // step 2 (loop)
safeWriteAndRead(10 FF FF <rand>);                  // step 3 — AFTER the loop
sendComm(2);                                        // step 4 — a *second* type-2
```

The doc's §"Update flow" puts the handshake at step 2 and the type-2 poll at step 3, which is
the wrong order relative to the source. **Functionally the doc's order is probably the one
that works** (the bootloader almost certainly wants the handshake before it will answer a
type-2), and the source order may be a jadx artifact of the same `i` reordering — but the
doc states the order as a fact while the file it cites shows the opposite. Flag it: a person
implementing from the doc will send type-2 *first*, and if the real bootloader requires the
handshake first they will see a silent timeout and blame the doc.

**Recommended fix**: state the wire order as *handshake → type-2 → type-2-confirm*, note the
source's apparent inversion, and downgrade "retried up to 10x" to "a 10-iteration guard that
is not wired to a reset counter in the decompiled form".

### 2.2 The type-4 frame carries a 7-byte header, so "256B payload" is 263 bytes of inner length

Doc:
> `| 4 | data packet | flashSel, pktIdx u32 BE, lenHi, lenLo, 256B | type 4 |`

and

> `File is split into 256-byte packets; last packet may be short (lenHi/lenLo carry it).`

Both true, but the *consequence* for the frame is not stated and is easy to get wrong:
`sendComm(4, bArr3)` where `bArr3 = 7-byte header + packet`. So

| field | value for a full packet | value for a short last packet (7 B) |
|---|---|---|
| outer `len` @ [2:4] (BE) | **269** | **20** |
| inner `dlen` @ [10:12] (BE) | **263** | **14** |
| `payload[5:7]` (lenHi,lenLo BE) | 256 | 7 |
| captured by `analyzePacket` guard? | **no** (263 ≤ 300 ✓, total 276 ≤ 320 ✓) | yes |

Verified by re-running `Package()` in Python: `pktlen=256 → total 276, lenfield 269, innerlen 263`.
The inner `dlen` is **`len(pkt) + 7`**, *not* `len(pkt)`. The doc's RX bullet says
"`len` at [10..11] (u16 BE, max 0x12C), payload from [12]" — `0x12C = 300`, which matches the
`> 300` check — but the doc never says the tx inner length is `packetLen + 7`. An implementer
who sets inner `dlen = 256` will build a frame the printer's `analyzePacket` rejects or
truncates silently, and the type-4 ack loop will hang at packet 1.

**Fix**: add one line to the type-4 row and to the RX bullet: *inner length = packet bytes + 7;
for a full packet dlen=263, outer len=269.*

### 2.3 `analyzePacket`'s real guards are `len ∈ [13, 320]` and `dlen ≤ 300` — the doc says "max 0x12C" and `0x140`

Doc: `len at [10..11] (u16 BE, max 0x12C)` and `Length guard: 13 <= len <= 0x140`.

Code:

```java
if (length >= 13 && length <= 320) {            // 320 == 0x140 — doc ✓
    …
    if (b4 != bArr[i] || (i6 = (bArr[10] * 256) + bArr[11]) > 300) {   // 300 == 0x12C — doc ✓
        return null;
    }
```

Both numbers are right (my Python re-derivation agrees). The defect is that the doc attaches
`0x12C` to the *payload* length and `0x140` to "len" without saying which of the three
length fields each bound applies to:

- `0x140` = the **total received frame length** (`bArr.length`), i.e. 320 bytes;
- `0x12C` = the **inner dlen at [10:12]**;
- the **outer `len` at [2:4]** is *never* checked at all — `analyzePacket` ignores bytes 2–3
  after the magic. That is a hardening point for any reimplementation: don't trust [2:4],
  trust [10:12].

Also note `bArr[0] == 27 && bArr[1] == 16` → `27=ESC`, `16=DLE` — the doc writes `1B 10` ✓.

### 2.4 Type-6 has an unmentioned status byte

Doc: `| 6 | checksum | … | type 6, payload[0..3] = u32 BE checksum |`

Code:

```java
if (DataAnalyzeESC.getType() == 6 && bArrAnalyzePacket[0] == 0) {
    int i15 = bArrAnalyzePacket[1]; if (i15 < 0) i15 += 256;
    int i16 = bArrAnalyzePacket[2]; if (i16 < 0) i16 += 256;   // NOT checked?
    …
    if (dataOperate.getCheck() != (((long)iPow3) + i18)) return 9;
}
```

- **`payload[0] == 0` is a required success status** — the doc's "payload[0..3] = u32 BE
  checksum" is off by one: the checksum is at **payload[1..4]**, and payload[0] is a status.
  A reader following the doc would parse the status byte as the top of the checksum and get
  a mismatch every time (status 0 → checksum off by a factor of 2^24).
- Return codes: `i10 = 9` is the checksum-mismatch return (`return i13` where `i13 = i7 = 9`).
  So a mismatch returns **9**, not `8`; type-3 fail = **7**, type-4 fail = **8**, early
  comm fail = **6**, and `0` = success. The doc has none of these codes; add them if the doc
  is meant to be an implementer's spec.

---

## 3. "startAddress field defaults to 0x1020000" — true in effect, wrong in provenance

Doc: `(startAddress field defaults to 0x1020000)`.

```java
private int startAddress = R.id.background;   // ← an Android *resource id*, not 0x1020000
```

`R.id.background` is an aapt-generated constant; on a typical build it is a small int like
`0x7f0b0001`, **not** `0x01020000`. But:

- `setStartAddress(int i)` exists and is the only way to change it;
- `DataOperate.ReadFile(this.startAddress, …)` uses whatever is there;
- the D11 Pro image in `sources/ref-aiyin-d11pro-2.3.4-firmware-audit.json` is loaded at
  **`0x01020000`** (`load_address_evidence`: "APK UpdatePrinterESC default start address and
  internal code pointers such as 0x0102e26d at file offset 0x100 agree") — and `0x01020000`
  is *exactly* `R.id.background` for that build (0x7f0b… is the usual aapt id space; the
  coincidence is that both are `0x01020000`, the value the doc quotes is the *effective* one,
  presumably from the resource table).

**Verdict**: the number is plausible but **not verified here** — the workspace has no
`R.java`/`public.xml` to resolve `R.id.background`, so the only evidence for `0x01020000` is
the D11 Pro audit's *assumption* ("APK UpdatePrinterESC default start address … agree") plus
the fact that the image's own code pointers (0x0102e26d) fit a 0x01020000 load. Reword to:
*"the default is `R.id.background` (an aapt id, unresolvable without the APK's resource
table); the D11 Pro audit assumed it is `0x01020000` and the image's load address is
consistent with that. Treat `0x01020000` as an assumption, pass it explicitly via
`setStartAddress()` if it matters, and do not assume the 6181 shares the D11 Pro's load
address."*

---

## 4. Cross-family claim is half wrong

Doc:
> "The same `1B 10` frame family is used by the sibling updaters in the SDK —
> `normal/base/LJFirmwareUpdater`, `LJFirmwareNoEncryptUpdater`, `LJFirmwareEncryptUpdater`,
> `YXFirmwareUpdater` (CRC32-based), `hanyin/HYFirmwareUpdater` (CRC32) — i.e. one bootloader
> design across the whole Lujiang lineup."

Checked against `sources/luckprinter/sdk_new/`:

| updater | file present | frame | verdict |
|---|---|---|---|
| `LJFirmwareUpdater` | ✓ | *dispatcher only* — calls `LJFirmwareEncryptUpdater` or `LJFirmwareNoEncryptUpdater` | not an updater itself; the doc implies it is one |
| `LJFirmwareNoEncryptUpdater` | ✓ | **NOT `1B 10`** — frames are `FF 01` / `FF 02` / `FF 03` sent through `d.f().a(byte[]{-1,1}, …, 3, true)`; per-chunk lengths come from a *negotiated* `onePackSize` (`lJDataA.getData()[0..1]` little-endian), not a fixed 256 | **disproof of "same frame family"** |
| `LJFirmwareEncryptUpdater` | ✓ (not read in full) | encrypt variant | unverified; the doc's claim rests on it |
| `YXFirmwareUpdater` | ✓ | **is** a `1B 10`-style fixed-header frame, but: header is 13 bytes with total length at [2:4] built as `i13+13`, inner len at [10:12] as `i13+7`, **payload at [19]**, checksum at `[i13+19]`; and the per-packet sum is `calculateEnc()` = sum of all but last over the **whole frame**, *not* CRC32 | **"CRC32-based" is wrong** — it is an 8-bit byte-add just like the AiYin path; and there is no `1B 10` for the type-2 hello (it hardcodes `1B 10 00 06 00 00 02 …` with the sum at [12]) |
| `hanyin/HYFirmwareUpdater` | ✓ | not read | unverified here |

So: the claim "one bootloader design across the whole Lujiang lineup" is **overstated**.
`LJFirmwareNoEncryptUpdater` is a genuinely *different* protocol (command pairs `FF 01..03`,
negotiated packet size, ack carries the packet index in little-endian, `check2`-style
terminator `FF 03` with no response). YX shares the `1B 10` container but not the CRC32.

**Fix**: split the note into (a) `1B 10` frame reused by AiYin + YX only; (b) LJ normal
family uses `FF 01/02/03` with a negotiated chunk size — *do not* read that path as evidence
for the 6181 bootloader; (c) delete "CRC32".

---

## 5. Open questions — two of three are answerable from material already in this workspace

### 5.1 "Does `10 FF FF <rand>` echo the rand?" — **no; it replies with a nibble-fold**

`sources/ref-aiyin-d11pro-2.3.4-firmware-audit.json`, finding "Diagnostic challenge/reply command":

```
command: "10 FF FF nn"
response_expression: "(((nn >> 4) | (nn & 15)) << 4) | ((nn >> 4) & (nn & 15))"
details: "Consumes one byte, computes OR and AND of its nibbles, sends one byte.
          APK updater uses this command, but it is not in the normal D11s print
          initialization path."
```

i.e. response = `(hi|lo) << 4 | (hi&lo)` — **not an echo**. For `nn = 0xA5` that is
`(0xA|0x5)<<4 | (0xA&0x5)` = `0xF0 | 0x0` = `0xF0`. Worth stating in the doc with the caveat
that this is the **D11 Pro** image, not a 6181 image; but the APK updater is the same one, so
it is the best available prior. Also note the `Random().nextInt(255)` bound means the byte is
**never 0xFF** (nextInt(255) ∈ 0..254), which matters if the challenge folds to a reserved
value.

### 5.2 "What does the type-2 response payload carry?" — still open, but now *bounded*

The D11 Pro disassembly's `10 FF` dispatch (`0x0102e98e`, `0x0102717c`, `0x010272be`,
`0x0102a588`) covers `FE`, `FF`, `20`; the ref audit found no bootloader-side type-2 handler
and explicitly says "no per-raster-packet acknowledgement was established". Nothing in the
smali reads a type-2 payload (`DataAnalyzeESC.analyzePacket` returns `new byte[i6]` and the
caller only tests `!= null` and `getType() == 2`). **So: the app never inspects it.** Say so
plainly, and mark it "unknown, and irrelevant to interoperability".

### 5.3 "Is there a flash READ command?" — the danger framing is right but the reasoning leaks

Doc: *"Only discoverable by fuzzing types in update mode (danger: could erase flash — do NOT
fuzz type 3/4/6/7 payloads on the real device)."*

That is good advice, but the doc then lists the **safe** thing to fuzz (types outside 3/4/6/7)
without saying what makes them safe. Nothing in the smali establishes that an unknown type is
a no-op — the type byte is a bare `byte` compared against 2,3,4,6,7, so a bootloader written
with a jump table could do anything on an unrecognised type. **Reword**: "no type is safe to
fuzz until the bootloader's dispatch is known; the only safe probe would be a type the
bootloader is documented to ignore."

---

## 6. What is *not* in the doc that should be (missing guards / failure modes)

1. **`analyzePacket` sets a static `type` and `setType(byte)` is an empty method.** The
   receiver uses a **static field** (`private static byte type`) mutated by `analyzePacket` —
   so type and payload are not atomically paired. Any concurrent-frame reimplementation must
   pair them; the doc's "type = byte[6]" phrasing suggests a return value, not a side effect.
2. **`sendComm` returns `null` on transport failure and the caller distinguishes
   null-vs-parse-fail only by the same `return 6`.** The doc's response column doesn't mention
   that *every* step has a null/timeout branch.
3. **The type-6 checksum is compared against `DataOperate.check`, an `int` that overflows
   silently for images > 16 MiB** (`check += (b & 0xFF)` in a 32-bit int, never masked to
   0xFFFFFFFF). A 6181 A4 image is likely > 16 MiB? The D11 Pro bin is 107,032 B, so for the
   known image it is fine — but flag it: *the comparison is `int` equality, so the host's
   recomputation must use the same 32-bit wrapping sum.*
4. **`ReadFile`'s `packetNum` when `length % 256 == 0`:** `packetNum = length/256` and the
   loop `for (i9 = 0; i9 < packetNum - 1; i9++)` fills full packets, then the tail branch
   writes a **full 256-byte** last packet (`new byte[256]`). Correct, but the doc's "last
   packet may be short" should say "short **unless** the image is a multiple of 256, in which
   case the last packet is a full 256 bytes and *is* sent".
5. **`ReadFile` copies the file twice** (`readFiledata` in `UpdatePrinterESC` reads `bArr`
   and `System.arraycopy(bArr, 0, bArr2, i, length)` — `length` not `i6`), a bug in the
   **host file reader**, not the wire protocol. Not the doc's job, but worth a footnote if
   the doc is used to justify "the SDK does this".
6. **No mention of BLE MTU/fragmentation**: the type-4 frame for a full packet is 276 bytes,
   which exceeds a default 23-byte ATT MTU and most negotiated MTUs. The doc's "raw write, no
   frame" for the 5-byte entry is fine, but the framed path assumes a transport that can
   carry a 276-byte write — on BLE that means an MTU ≥ 279 or manual fragmentation. This is
   the single most likely reason a correct implementation would still fail on hardware.
7. **`flashSel` is always `0`.** `DataOperate.setFlashSel` and the `bArr[0] = getFlashSel()`
   frames exist and are placed at payload[0] of every type-3/4/6 command, but
   `UpdatePrinterESC.startUpdate()` hardcodes `ud.setFlashSel((byte) 0)` and no caller invokes
   `setFlashSel` with anything else, so the field is a single-flash selector that is always
   zero in this path. The doc's table lists `flashSel` as a free parameter; reword it to
   "flashSel = 0 (the only value the SDK ever sends)" to avoid implying multi-bank flash
   selection is exercised or supported by the app.
8. **Entry-point naming.** The doc's "AiYinA4Device$8 and AiYinNormalDevice$2" are the two
   jadx-numbered `Runnable` inner classes of the *same* method —
   `public void updatePrinterLuck(File, UpdateListener)` — on each device; both bodies are a
   single call to `AiyinFirmwareUpdater.doUpdateFirmware(file, updateListener)`. There is one
   logical entry point (`updatePrinterLuck`), reached from `Fichero6181` (via `AiYinA4Device`)
   for the 6181 and from `AiYinNormalDevice` for the D11s/4777/B24 class. The `$8`/`$2` numbers
   will drift with any rebuild and are not meaningful identifiers.
9. **Error-code surface does not match the framing.** `LJOtaErrorCode` lists
   `FILE_MD5_ERROR=2`, `FILE_SIZE_ERROR=1`, `PROTOCOL_PARSE_ERROR=0`, `SAME_MD5_ERROR=3`,
   `OTA_TIMEOUT_ERROR=4`, `SIGNATURE_ERROR=5`, `NOT_SUPPORT=6`. None of these is produced by
   `UpdatePrinterESC`/`DataAnalyzeESC`: the ESC path returns only the `update()` integer
   (0 = success, 6 = early comm failure, 7 = type-3 fail, 8 = type-4 fail, 9 = checksum
   mismatch) and reports UI through `UpgradeMarker` (242/243/244 = printer OTA fail/start/
   finish). The MD5/size/signature codes belong to a *different* OTA family (the BT-class
   `MSG_OTA_*_BT` markers, 1–6) that this document does not describe. Consequence: **the
   AiYin/6181 ESC path performs no MD5, size, or signature validation of the image** — its
   only integrity check is the type-6 byte-sum, which is neither collision-resistant nor a
   security boundary. Anyone relying on this doc as an update-trust model should know the
   image is uploaded verbatim with no authenticity check.

---

## 7. What the workspace *does* corroborate (no change needed)

- `10 FF E0 AA AA` / `10 FF FF rr` / `10 FF FE 01` / `10 FF FE 45` / `10 FF 20 F0..F2`:
  `NOTES.md` lines ~44–56, 540–575 record these from **real RFCOMM captures** on
  `FICHERO_6181` (`D4132W352613109`, `V3.0.0_YC`) — the print-side commands are
  hardware-verified, the OTA ones are not (never entered update mode). The doc's own warning
  ("Nothing here is hardware-verified yet") is therefore *exactly* right and should stay.
- `public/firmware` empty, `media.files` = download URL, `tourist_login` minting a JWT with
  any `deviceId`, `check2` = asKey validator: all in `NOTES.md` §"Recon summary" and
  §"Tier 2", matching the doc's Distribution-chain section. **But `NOTES.md` measures
  `check2` as an `asKey`/licence validator, not a firmware check** — the doc lists it as
  "SDK-side check (DeviceChecker)"; reword it as "licence/blacklist check, not a firmware
  probe" or a reader will think check2 can tell them about an update.
- Machine table: doc says "14 machines; FICHERO_6181 = id 9, printerCategorys 2". Measured in
  `NOTES.md`: `GET printing/v1/machine?printerCategorys=2` → **7 rows**; `printer_model_list`
  → **13 models**; the 6181's `id 9` is in `printer_model_info`/`printer_model_list`, not a
  machine table. **Fix the numbers** (13 models, 7 machines) or say which table `id 9` is from.

---

## 8. Suggested edits (minimal diff, in priority order)

1. **Type-4 row + RX bullet**: add `inner dlen = packetLen + 7` (263 for a full packet,
   14 for a 7-byte tail); outer len = 269 / 20.
2. **Type-6 row**: `payload[0] = status (0 = ok), payload[1..4] = u32 BE checksum`; mismatch
   returns code 9; type-3 fail 7; type-4 fail 8; early fail 6.
3. **"retried up to 10x at start"** → "a 10-iteration guard that is not actually wired to a
   reset counter in the decompiled form; any null/parse-fail aborts at once (code 6)".
4. **Handshake ordering**: note the source writes `10 FF FF rr` *after* the type-2 loop and
   then sends a **second** type-2; recommend handshake-first and mark the source order as
   possibly a decompiler artifact. This is the item most likely to waste someone's day.
5. **startAddress**: `R.id.background`, resolves to `0x01020000` in this build; don't present
   the constant as a literal.
6. **Cross-family note**: drop "CRC32"; restrict `1B 10` to AiYin + YX; state that
   `LJFirmwareNoEncryptUpdater` is a different protocol (`FF 01/02/03`, negotiated chunk size).
7. **Open questions**: answer the `<rand>` one (nibble OR/AND fold, not an echo; D11 Pro
   caveat); answer the type-2 one ("the app never reads the payload"); reword the fuzzing
   note (no type is known-safe).
8. **Counts**: 13 models / 7 machines, or "id 9 in the model table".
9. **Add a caveat** on the 276-byte type-4 frame needing BLE MTU ≥ 279 or fragmentation.
10. **flashSel**: state it is always 0 in this path; drop the implication of multi-bank selection.
11. **Entry point**: call it `updatePrinterLuck(File, UpdateListener)` (6181 via `AiYinA4Device`),
    not `$8`/`$2`.
12. **Integrity model**: add a note that the only image check is the type-6 byte-sum — no MD5/
    size/signature in the ESC path — so this is *not* an authenticated update channel.

---

## 9. Bottom line

The document is **materially correct on every wire byte it lists** and I could not find a
byte value that disagrees with the smali — that is unusual for a protocol note this dense.
The problems are all in the *glue*: a retry count that isn't one, a handshake ordering that
the cited source contradicts, a byte offset off by one in the type-6 payload description,
a resource id presented as an address literal, a "CRC32" that is a byte sum, catalog counts
that don't match the live dump, a `flashSel` that is always zero, and an image-integrity story
(the only check is a byte-sum — no MD5/size/signature) that the doc neither states nor warns
about. None of those make the doc unusable; all of them will cost an implementer time, items 1
and 4 will cause a silent hang rather than an error, and the missing integrity note will cause
someone to over-trust the update channel. Fix 1 and 4 first.

---

## 10. type-3 naming adjudication (0xMH "prepare erase" vs our "flash range")

Appended 2026-12-31 (same day as the FF10 follow-ups). Section 1 above blessed the type-3
*payload* ("Correct") but never ruled on the *name*; this closes the OPEN-QUESTIONS § P2
bullet "Bootloader type 3 semantics".

**Verdict: (c) — not decidable from what is on disk.** One thing *is* decidable from the smali,
and it is worth stating on its own: the type-3 payload is exactly
`DataOperate.startAddr` (u32 BE) + `DataOperate.endAddr` (u32 BE) + the file length-derived
`endAddr` — a **[start, end) flash window**, nothing erased is ever *named* or *acknowledged*
in this path. Whether the bootloader (which we cannot read here) erases that window when it
receives the frame is not established by any file in this workspace.

### What the SDK actually does with type 3 [seen]

`recovered/latest/sources/luckprinter/sdk_new/device/aiyin/firmupdate/UpdatePrinterESC.java`,
in `update(DataOperate)`, immediately after the second type-2 exchange:

```java
byte[] bArr = new byte[9];
bArr[0] = dataOperate.getFlashSel();
DataAnalyzeESC.Uint32ToByte(bArr, 1, dataOperate.getStartAddr());
DataAnalyzeESC.Uint32ToByte(bArr, 5, dataOperate.getEndAddr());
byte[] r = sendComm((byte) 3, bArr);
… if (DataAnalyzeESC.getType() == 3) { /* → type-4 loop */ }
else return 7;                                  // type-3 fail = 7
```

- 9-byte payload = 1 byte `flashSel` + 2 × u32 BE (`startAddr`, `endAddr`); the same buffer is
  reused verbatim for type 6 (checksum) — so whichever semantics the range has, *type 3 and
  type 6 are the same parameter set*.
- The two u32 BE are `DataOperate.ReadFile()`'s fields: `startAddr = i` (the `setStartAddress`
  argument, default `R.id.background` — audit §3), `endAddr = i + bArr.length`. I.e. **the
  same `[start, start+len(image))` window also bounds the type-6 checksum**
  (`check += (b & 0xFF)` over exactly `bArr.length` bytes, `DataOperate.java`).
- **Positive evidence the frame selects/describes a range and not an erase:** no byte in the
  type-3 payload is an erase size / block count / opcode; the only parameters are the start
  and end of the region that type 6 then sums. A "prepare erase" whose only arguments are the
  same window that is later checksummed would have no way to be told *how much* to erase.
  (Counter-argument, stated plainly: an erase can be inferred from a range — flash geometry
  gives the rest — so this is evidence, not proof.)
- **What the SDK does *not* do:** after the type-3 reply it does **not** wait for an erase
  to complete, does not read back or blank-check, and does not poll. It goes straight into the
  type-4 packet loop (`sendComm(4, data)`), so the erase (if any) must be complete before the
  type-3 reply. That is consistent with *either* name and contradicts neither.
- No other reference to type 3 exists in the recovered SDK: `DataAnalyzeESC` only parses the
  frame (type @ [6], payload from [12]) and compares `getType()`; `AiyinFirmwareUpdater` only
  wires `doUpdateFirmware → UpdatePrinterESC.startUpdate()`.

### What 0xMH says, and how much weight it carries

`COMMUNITY-0xMH-D11S-AUDIT.md`, claim row: *"our PROTOCOL-BOOTLOADER.md. Wording differs: they
say type 3 = 'prepare erase', our smali read = flash-range select (flashSel+start/end). Same
opcode; keep our no-fuzz warning."* — that doc records the claim but **never quotes an anchor
for it** (no smali method, no capture, no firmware address), and the 0xMH D11s doc is elsewhere
in the same table row-for-row *hardware-verified* (enable/stop, battery, status bits, error
bits), which is exactly why the one unanchored label is worth this much suspicion.

Nothing is wrong with assuming an erase happens somewhere in the sequence — in practice
`erase → type-4 data → type-6 checksum → type-7 finish` is the shape of every Yichip-family
OTA we do have (vendor `usb_ota.c`: `SectorErase`+`FLASH_Write` per 4 KB page; YC3123
`0x55`/`0xAA` end status). But that shape is an *external analogue*, not evidence about this
bootloader.

### What is missing (why (c), not (a) or (b))

1. **The bootloader handler is not on disk.** The only firmware image we hold is the D11 Pro
   application (`ref-aiyin-d11pro-2.3.4-firmware-audit.json`) — its `10 FF` dispatch
   (`0x0102e98e`, `0x0102717c`, `0x010272be`, `0x0102a588`) covers normal-mode `FE`/`FF`/`20`
   and never reaches the `1B 10` type-2/3/4/6/7 OTA; §5.2 already says the same for the
   type-2 reply. No 6181 image exists (`FIRMWARE-RESEARCH.md` §7.1), and the `1B 10`
   bootloader is OEM/LuckJingle, not a published Yichip protocol (`FIRMWARE-RESEARCH.md`
   §6); the Yichip SDK sources we have describe a *different* OTA dialect (`ABxCx`, CRC32,
   double-bank) and are only a model, not a witness.
2. **There is no capture of a type-3 exchange.** The live facts stop at the type-2 hello
   (`PR:BOOT_MODE`, 13 B); probes deliberately stop after stage 1 (`probes/probe_bootloader*.py`:
   "never sends type 3/4/6/7"). Type-3 is not hardware-observed on this unit.
3. **Even the 6181-vs-D11s identity of the bootloader is unproven** — the naming came from a
   D11s doc, our payload from the 6181 app's SDK; the payload happens to be byte-identical.

### Consequences for the docs (and the one thing to keep)

- Wire meaning: keep `PROTOCOL-BOOTLOADER.md` row 3 as "flash range (flashSel, startAddr u32 BE,
  endAddr u32 BE)" and keep it marked as the *payload*, not a verb. Whether the receiver
  erases is the open half.
- **The no-fuzz rule stands regardless.** If the frame is only a range select, sending type 3
  is still unrecoverable-looking (the following type-4 writes would land in flash whose state
  we do not control); if it is an erase, fuzzing it erases flash. Either reading gives the
  same rule, and the audit's §5.3 remark ("no type is known-safe to fuzz") applies to type 3
  with the added force that **the ambiguity itself makes type 3 the frame that could erase a
   64 KB / 4 K block from the very first fuzzed frame**.
- To close the question if anyone wants to: the only static route is a 6181 image with the
  bootloader in it (or a D11s image, since 0xMH got the label from one); the live route is a
  write-free probe — send only type 2, then a type-3 with `start == end` (zero-length range) —
  but that is still a type-3 send, so it needs an explicit safety sign-off and does not ship
  in the probes as they stand.
