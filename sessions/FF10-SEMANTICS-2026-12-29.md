# FF 10 payload semantics — D11 Pro firmware static analysis (T3, ISSUES #2)

Node: macos `core-1798182353567-92afc272e040454a9198d66a2980b059`. Read-only, no device writes.
Image: `corpus/d11pro/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin`
(sha256 `ddbeaec7…9cbb1`, 107032 B, ARM Thumb LE, load base `0x01020000`, file offset = addr − base).
Tooling: Capstone 5.0.7 via `/Users/camille/fichero-venv/bin/python` (REA CLI unusable, Node 26.4.0).
Scratch: `/tmp/ff10/{dz.py,refs.py,callers.py,walk.py}` (disassembler, literal-pool ref finder, BL caller scanner) — `/tmp` is volatile, these are gone and were never committed; the verdict below is the record.

## Verdict

**Cannot decode the four `FF 10 a b c d` payload bytes from this image — because this image does
not contain a 6-byte `FF 10` report at all.** What the D11 Pro firmware actually has on the
`FF xx` line is a **2-byte** `FF <state>` change report, plus a bounded receive ring with a
high-water/low-water congestion latch that is never serialised onto the wire. The 6-byte
`FF 10 a b c d` frame is an **AiYin A4 / 6181-class** report (the SDK's
`BaseNormalDevice.isDiscardingDataReport` checks `len==6 && b[0]==0xFF && b[1]==0x10`), and the
D11 Pro image carries no counterpart. Missing evidence: a 6181/A4 firmware image (or a wire
capture of `FF 10`), not more D11 Pro disassembly.

## Evidence

### 1. All references to the congestion latch `0x00021070` (thread 1 — closed)

Literal-pool word `0x00021070` exists once, at `0x0102fa44`. Four code refs, all in one area:

| addr | role |
|---|---|
| `0x0102faa4` | `if (latch == 0) latch = 1`  (setter; `ldrb r0,[0x21070]; cmp #0; movs r0,#1; strb r1`) |
| `0x0102fab8` | `if (latch == 1) latch = 0`  (clearer) |
| `0x0102faae` | store side of the setter (`strb r0,[r1]` with r1 = `0x00021070`) |
| `0x0102fa26` | reader: `if (latch != 0 && 0x10264e4() != 0) { len = 0x10264d8(buf); 0x102fd84(buf, len, 1); }` |

`0x0102fa18` (the reader's function) is called from exactly one site, `0x01032a0e`, whose function
`0x01032a14` is itself a cold-start/reset routine (it zeroes ~12 RAM words at `0x21010..0x21048` and
runs the `10 FF FE` init stream). It drains a 0x41-byte **queue at `0x0002d300`** (`0x010329a4` /
`0x010329ba` copy from the ring, `0x00021024` head, `0x00021034` byte count) and pushes each byte
through `0x0102fda8` (a byte-wise send helper). It never builds an `FF 10` header: it transmits
raw queued bytes, so it is a generic deferred-reply drain, not the overrun reporter.

### 2. The bounded receive ring and its two thresholds (thread 3 — closed)

* Ring storage `0x00025374`, length 0x6000, head `0x00020078`, occupancy `0x00020080`,
  in-flight flag `0x000210bc`, transport selector `0x00020074`.
* **Producer** `0x0102fe58(byte, unit)`: blocking, returns 0 while `unit != current`;
  at occupancy `0x5fc0` returns 2; above `0x4ccc` (high-water) it calls `0x0102fab8` (clears the
  latch), sets `0x00020086 = 0x32` (50) and returns 1 **after dropping the byte**
  (`0x0102fea8..0x0102feb0` — this is the *overrun* behaviour). Literals: `0x0102ff30 = 0x5fc0`
  (0x5fff elsewhere), `0x0102ff34 = 0x4ccc`.
* **Consumer** `0x01023200..0x01023238`: pops from the head, decrements occupancy, and when
  occupancy drops **below `0x3999`** (literal `0x01023254 = 0x3999`) while a "was-high" byte
  `0x00020085` is set, clears that byte and calls `0x0102faa4` (low-water → re-arm).
* So the latch is a pure internal hysteresis flag (high ≥ 0x4ccc ↔ low < 0x3999). It is **read by
  exactly one function** (`0x0102fa18` above) and **never written into any frame**.

### 3. The `FF xx` reporter is 2 bytes, never 6 (thread 4 — closed, negative)

* `0x01028784` is the only `FF xx` report builder in the image. It reads a 4-byte template
  `ff 00 00 00` at `0x01034c90` (`template_offset 0x14c90`), copies `buf[0]` (a state byte) into
  `buf[1]`, and sends **length 2** through `0x01024134` (transport send): r1 = 2, r2 = 0x10 when
  transport `0x00020f69 == 1`, or r2 = 0x80 when it is 2. The only caller of `0x01024134` in the
  whole image is this routine (`0x010287ae` / `0x010287c2`).
* The state byte (`0x00020948`-adjacent latches, arg of `0x01028610`) is set from a fixed set of
  values only: 0, 1, 3, 5, 6, 9, 0xb, and 0xff — **0x10 is not among them** (`0x0102dd00..`,
  `0x0102ece2` passes 0xff). No code path can emit `FF 10` here.
* The remaining `FF <n>` senders in the image are **host→printer** command builders, not
  reports: `0x01032a14` (`10 FF FE 01`-style init), `0x0102a4e0` (`1B 10` handler),
  `0x0102b9b8`/`0x0102ba66`/`0x0102bb10`/… build `10 FF FE xx` / `1B 4A` streams byte-wise with
  `0x0102fda8`.

### 4. Exhaustive search for the 4 payload bytes (thread 4 — negative)

* No `ff 10` byte pair exists anywhere in the image's data/template region
  (`0x14b00..end`); the only data hit, `0x0103a16f`, is a 16-bit table (`02f0 1810 02f0 2a46 …`),
  not a frame.
* All 32 code-side `ff 10` byte hits (`0x1020a7f`, `0x1021519`, `0x1022109`, `0x10254ab`,
  `0x10268c1`, `0x102843d`, `0x1028521`, `0x1029f25`, `0x102a6b3`, `0x102a6d1`, `0x102be63`,
  `0x102c413`, `0x102c5ab`, `0x102c5c1`, `0x102ccdf`, `0x102d87f`, `0x102d897`, `0x102f533`,
  `0x102f53d`, `0x102fa6d`, `0x102fa89`, `0x1030383`, `0x10303bb`, `0x1030939`, `0x1030adb`,
  `0x1030c5f`, `0x1030c64`, `0x1031443`, `0x1032795`, `0x10327cb`, `0x10327fb`) are the opcode
  pair `bl …; pop {…,pc}` (`…ff 10 bd …`), i.e. compilers' epilogues — not constants.
* No `movs rX,#0xff` + `strb` + `movs rY,#0x10` sequence exists (checked every 2-byte offset),
  i.e. no code writes `FF` then `10` as header bytes of any buffer.
* No 6-byte frame is built for any `FF xx` sender: the only 6-byte-capable builders in the image
  are the `01 xx` / `05`/`06` channel frames at `0x01022150`, `0x010221bc`, `0x0102227c`, and the
  `1B 4A`-prefixed frame writers — none has `0xFF` as a leading byte.

### 5. Consequence for ISSUES #2 / PROTOCOL-6181

The `FF 10 a b c d` six-byte overrun report observed by the vendor SDK therefore belongs to the
**AiYin A4 (`Fichero6181`) firmware family**, whose image we do not have. The D11 Pro's own
flow-control signal is *not* an on-wire frame: it is a local congestion latch
(`0x00021070`) with hysteresis 0x4ccc/0x3999 inside the shared 0x6000-byte receive ring, and the
only `FF xx` report the D11 Pro emits is the 2-byte `FF <state>` change notification.

## What evidence is still missing (to close ISSUES #2)

1. A **6181/A4 firmware image** (the thing that actually emits the 6-byte frame) — disassemble the
   `FF 10` report builder there, the way `0x01028784` was traced here.
2. Failing that, a **wire capture of a real `FF 10`**: request an overrun (send a raster burst well
   past the ring budget) and record the 4 payload bytes; correlating their value against the
   number of bytes already sent distinguishes a dropped-byte counter from a reason-code/status
   word. Vendor smali gives no help: `isDiscardingDataReport` only tests length and the two
   header bytes.
