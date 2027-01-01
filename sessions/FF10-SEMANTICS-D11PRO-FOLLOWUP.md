# FF 10 payload semantics — D11 Pro follow-up (T3, ISSUES #2)

Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059` (list_core_nodes confirmed
`currentNodeId == target`, `reachable:true`, `canExecute:true`). **Read-only static analysis,
no hardware, no flashing, no device writes.**

Image: `corpus/d11pro/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin`, 107 032 B, ARM Thumb LE,
load base `0x01020000`, file offset = addr − base. sha256 re-verified this pass:
`ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1`.

Tooling: Capstone 5.0.7 via `/Users/camille/fichero-venv/bin/python`; scratch scripts in
`/tmp/ff10/{dz.py,refs.py,callers.py,walk.py}` (re-used from the prior attempt, re-run) —
`/tmp` is volatile, those scripts are gone (they were never committed; the shared scratch
scripts were re-derivable from the method notes in §3).

---

## 0. Answer to the question asked

**The four payload bytes are not decodable from this image, and this pass confirms the prior
negative — this image contains no 6-byte `FF 10 a b c d` frame at all, at any encoding.**
Everything the prior attempt found is re-confirmed and extended with one new, stricter
exhaustive check (§3.4) plus the vendor-SDK side of the story (§5). The verdict is unchanged:
the `FF 10 …` overrun report is an **AiYin A4 / `Fichero6181`-class** frame; its producer is
not in the D11 Pro firmware, so no amount of further disassembly of *this* image can yield a
field layout for `a b c d`.

---

## 1. Re-confirmed: the only `FF xx` reporter is 2 bytes

`0x01028784` (the sole `FF xx` report builder, called from exactly one site `0x0102ddc8`):

```
01028788  ldr r0,[pc,#0x44] ; [0x010287d0] = 0x01034c90  (template)
0102878a  ldr r0,[r0]                                   ; word 0x000000ff
0102878c  str r0,[sp]                                   ; buf[0]=ff buf[1..3]=00
0102878e  ldrb r0,[r4]            ; r4 = new state byte
01028790  ldr r1,[pc,#0x40] ; [0x010287d4] = 0x00020948  ; last-reported state
01028792  ldrb r1,[r1]
01028794  cmp  r0,r1
01028796  bne  0x0102879a        ; unchanged -> pop (no frame)
0102879a  ldrb r0,[r4]
0102879c  mov  r1,sp
0102879e  strb r0,[r1,#1]        ; buf[1] = state byte
010287a0  ldr r0,[pc,#0x34] ; [0x010287d8] = 0x00020f69  ; transport selector
010287a4  cmp  r0,#1
010287a8  movs r2,#0x10          ; channel/type 0x10
010287aa  movs r1,#2             ; **length 2**
010287ac  mov  r0,sp
010287ae  bl   0x01024134
...
010287b8  cmp  r0,#2             ; other transport
010287bc  movs r2,#0x80
010287be  movs r1,#2             ; **length 2**
010287c2  bl   0x01024134
```

* template word = `0x000000ff` (`0x01034c90`), i.e. `ff 00 00 00`;
* `0x01024134`'s *only* two callers in the image are the two above (`0x010287ae`,
  `0x010287c2` — `callers.py 0x01024134` → 2 callers), so no other frame of this family is
  ever built;
* at `0x01024134` the frame is `dst[0] = 0x20f8c-routed first byte`, `dst[1] = 0xff`
  (`01024178 movs r0,#0xff; strb r0,[r4,#1]`, later overwritten with the length high byte at
  `0102418a`), and length is `r5 + 2` where `r5` is the caller's `r1 = 2` — i.e. the wire
  payload is exactly 2 bytes.

### 1.1 The state byte domain still excludes 0x10

All 13 callers of the state setter `0x01028610` pass one of
`0, 1, 3, 4, 5, 6, 9, 0xb, 0xff` (§4 table of the prior doc; re-listed here from
`callers.py 0x01028610` + preceding `movs`):

| site | value |
|---|---|
| `0x1022904` | 6 |
| `0x1022914` | 0 |
| `0x102dd1c` | 9 |
| `0x102dd32` | 6 |
| `0x102dd3e` | 5 |
| `0x102dd58` | 0 |
| `0x102dd68` | 3 |
| `0x102dd78` | 4 |
| `0x102dd86` | (value loaded from `0x2094c` when ==1) |
| `0x102dd96` | 1 |
| `0x102dda6` | 0xb |
| `0x102ddb2` | 0 |
| `0x102ece4` | 0xff |

`0x10` is never passed, and the setter itself (`0x01028610`, full body read this pass) writes
only `0x20924` (state) / `0x2093d` / `0x2092f` — it has no path that could substitute 0x10.
Note the state byte in the frame is `buf[1]`; `0x10` in the wire position `FF 10` would have to
be the **second** byte, i.e. the state byte = 0x10 — not reachable.

## 2. The congestion latch is still purely internal (re-confirmed)

* latch `0x00021070`, three literal-pool refs: `0x0102fa44` (reader `0x0102fa26`),
  `0x0102fab4` (setter `0x0102faa4` + store `0x0102faae`), `0x0102fac8` (clearer `0x0102fab8`
  + store `0x0102fac2`). No literal word elsewhere in the image holds `0x00021070`.
* `0x0102faa4` has exactly 1 caller `0x01023238` (the consumer's low-water path);
  `0x0102fab8` has exactly 1 caller `0x0102fecc` (the producer's high-water path).
* the latch's only reader is `0x0102fa26` inside `0x0102fa18`, which drains a deferred-reply
  queue and calls `0x0102fd84` (byte-wise `0x0102fd84`→`0x0102fda8` send) — never serialises
  the latch into a frame.
* high-water drop behaviour re-read at `0x0102fe9a..0x0102fee4`: occupancy > `0x4ccc`
  (`[0x0102ff34]`) still **writes the byte and bumps occupancy** (the overrun path is the
  `0x5fc0` early-return-2 at `0x0102fe86..0x0102fe98`), and sets `0x00020086 = 0x32` (50) while
  clearing the latch. So the D11 Pro's "overrun" signal is a **50-unit countdown byte in RAM**
  (`0x00020086`) read by `0x0102b4cc` / `0x0102df96` / `0x0102fe26` / `0x0102ff10` — *not* a
  wire frame. This is the local stand-in for what the 6181 exports as `FF 10`.

## 3. Exhaustive negative checks (this pass, all machine-checked on the 107 032 B image)

1. **No `ff 10` template.** Data/template region (`>= 0x14800`): the only bytes `ff` followed
   by `00`/`10` are `0x01034c90` (`ff 00 00 00`) and `0x0103a16f`
   (`ff10 02 01 ff 0f 1a 02`) — the latter inside the 16-bit table
   `02f0 1810 02f0 2a46 1b02 f106 1202 2eff 1202 2eff 1002 01ff 0f1a 0206 1c10 0203`, a jump/
   switch table, not a frame.
2. **All 32 raw `ff 10` code hits** (`0x1020a7f … 0x10327fb`, enumerated in the prior doc)
   are the opcode pair `bl …; pop {…,pc}` — i.e. the bytes `…ff 10 bd…` of a Thumb epilogue,
   not constants. Re-verified by re-running the byte scan.
3. **No 6-byte `FF`-led frame writer exists.** A scan of every `movs #0xff` (147 sites) followed
   by a store shows only: buffer-offset arithmetic (`adds rX,#0x2d/#0x31` → `0x12c`/`0x130`
   style addressing), single-byte state stores to `0x20924`, and the 4-byte template above.
4. **New this pass — no "store 0xff then 0x10 into the same buffer consecutively" anywhere.**
   Scanning every `strb` whose preceding 8 instructions contain both a `movs #0xff` and a
   `movs #0x10` yields exactly **one** site, `0x0102f4c2`, and reading its block
   (`0x0102f494…0x0102f52a`) shows it builds an **`1B 10`** header, not `FF 10`:
   `0102f4ae movs r4,#0x1b; strb r4,[r1]`, `0102f4b2 movs r4,#0x10; strb r4,[r1,#1]` — first
   byte `0x1B`, then `0x10`, then a length word derived from `0x00020f2d`-style RAM and an XOR
   checksum at the tail (`0102f4fe ldrb r4,[r1,r2]; adds r4,r4,r3; uxtb r3,r4`) — this is the
   **`1B 10` ESC frame** (the firmware-update/`1B 10` command envelope), with nothing to do
   with `FF 10`.
5. **No size-6 buffer primitive builds an `FF` frame.** The 4 `memcpy`/`memset`
   (`0x0102039a` / `0x010203e8`) call sites with `r2 = 6` are at `0x01022cfa`, `0x01022d06`,
   `0x01022d16`, `0x01022d7a` — all copying a 6-byte block out of a RAM buffer
   (`0x0002d2a7`, `0x00020f6a`) as part of a status/identity reply, with the leading bytes
   taken from RAM, never from an `0xff` constant.
6. **The only frame builders that can emit 6 bytes are `01 xx`-led**, e.g. `0x01022150`
   (`movs r1,#5` → `[sp,#1]`, `strb r4,[r0,#2]`, `len = r4+3`, i.e. `01 05 <n>` and
   `01 06 <n>` at `0x010221bc`), `0x010220b8` (`movs r1,#9` at `[sp,#1]`, `01 09 <n>`), and
   `0x010220b8`'s siblings. None starts with `0xFF`.
7. **Every 6-byte-capable `FF` path in the image checks out as a 2-byte report** (§1), so the
   `FF`-led report family in this image is exactly one frame: `FF <state>`, length 2.

## 4. Where the D11 Pro's own flow control actually lives (for the record)

| layer | evidence |
|---|---|
| receive ring | `0x00025374`, len `0x6000`, head `0x00020078`, occupancy `0x00020080` |
| blocking producer | `0x0102fe58`, waits at occupancy `0x5fc0` (`[0x0102ff30]`), returns 2 |
| high-water producer | `0x0102fe9a…` compares occupancy against `0x4ccc` (`[0x0102ff34]`) |
| "overrun" latch mark | `0x00020086 = 0x32` (50) written at `0x0102fed2` and `0x0102ff12`, read at `0x0102b4cc` (as a pacing decision), `0x0102df96`, `0x0102fe26` |
| hysteresis flag | `0x00021070` set `0x0102faa4` (consumer low-water, occupancy `< 0x3999`), cleared `0x0102fab8` (producer high-water) |
| deferred-reply queue | `0x0002d300`, drained by `0x0102fa18` → `0x0102fd84` → `0x0102fda8` |

That is the complete `FF`-related surface of the D11 Pro image. Nothing in it encodes 4 payload
bytes.

## 5. Vendor-SDK side — the payload bytes are read by *nobody* we can see

* `BaseNormalDevice.isDiscardingDataReport([B)` (cited by `PROTOCOL-4777.md` §Flow control,
  verified in `recovered/latest/verification/verify-fichero-protocol-re-claims.md`:161):
  `len==6 && b[0]==0xFF && b[1]==0x10` — it **only** tests length + the two header bytes.
  There is no `b[2..5]` read there and none in the derived classes:
  `AiYinA4Device`, `Fichero6181` (full source read this pass from
  `recovered/latest/sources/luckprinter/sdk_new/device/aiyin/`, 289 lines) never touch the
  payload.
* The only place the SDK consumes *any* error payload is the **2-byte** `FF xx` upload error
  code, `AiYinUploadErrorCode.getUploadErrorCode(byte[])`: `b[0]==-1` → map `b[1]` bits
  (`&1`→2, `&2`→1, `&4`→0, `&8`→3). i.e. the SDK's whole `FF` error vocabulary is a **bitmask
  in a single byte**. If the 4 payload bytes of `FF 10` are a richer version of the same code
  space, the SDK gives no field map for them.
* `UploadErrorCode` (non-AiYin family) shows the same pattern for other models
  (`getAI50UploadErrorCodes` reads flags from `bArr[6]` of a `FC FF`-framed 8/16-byte packet;
  `parsePrintErrorSensorReport` reads four LE u16 sensors at offsets 7/9/11/13) — none of which
  matches the `FF 10` shape.
* `recovered/latest/sources/V3/f.java:97` and `V3/a.java:108` call
  `BaseNormalDevice.resetDiscardingDataState()` on **connect / disconnect only** — the host
  resets the latch on link loss, it does not parse a payload.
* Our own drivers match that: `webBleTransport.ts` `ingestReport` (l.293) sets `discarded =
  true` on `data[i]==0xff && data[i+1]==0x10` regardless of the remaining bytes, and
  `ble-web`'s `ingestReport` (see `audit-ble-transport-fragment.md` §5) does the same — the
  all-zero-payload "reset" behaviour recorded in `PROTOCOL-6181.md` §"Consequences for a
  standalone driver" is a **host-side inference**, not something the vendor SDK implements.

## 6. What evidence is missing (exactly)

To decode the four bytes, one of these is required — the D11 Pro image cannot supply it:

1. **A `Fichero6181` / A4 firmware image.** In it, find the `FF 10` reporter the way
   `0x01028784` was traced here: locate the literal/template holding the 6-byte frame, then
   walk the buffer writes that populate offsets 2–5. That gives the field layout
   (counter / reason bitfield / sequence).
   *Status:* blocked — T1's §12 of the metaprint audit concluded **no public firmware row is
   reachable** for `FICHERO_6181` (prod route 404, staging needs auth); no `.bin` exists.
2. **A live `FF 10` capture from a 6181** while an overrun is forced. Correlate the payload's
   4 bytes with the number of bytes already sent: a monotonically increasing value ⇒
   dropped-byte counter; a small enum with bits ⇒ reason bitfield; a constant-plus-counter
   pair ⇒ (reason, count). Requires the printer on the bench; **not safe to do by fuzzing the
   bootloader** and must stay within the raster-width limit (≤ 1648 dots).
3. **Any vendor doc / newer SDK** that parses `b[2..5]`. None of the three APKs on disk
   (`com.aiyin.metaprint`, `com.aiyin.corecreate`, `com.ayprint.fyhd`) ship the
   `com.luckprinter.sdk_new` Java layer (0 hits for `luckprinter` / `AiYinA4` / `DiscardingData`
   in their dex files, checked this pass), and the `com.lj.fichero` smali tree available in
   `recovered/` contains only 18 `.java` files (no `BaseNormalDevice.java`), so the payload
   consumers, if any, are not on disk either.

**Verdict unchanged: the four `FF 10 a b c d` payload bytes remain undecoded; the missing
artefact is a 6181/A4 firmware image (or a bench capture), not more D11 Pro disassembly.**
