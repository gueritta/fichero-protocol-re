// fichero-protocol-re — protocol bytes for the Crafts&Co / Fichero printers.
// Source of truth: PROTOCOL-6181.md / PROTOCOL-4777.md (smali-derived).
// Every byte here is [seen] in the vendor app or verified on hardware.

// --- FF03 credit flow control (image stream) ------------------------------------------
// Sources: OPEN-QUESTIONS.md § "P0 — credit flow control (FF03)" and PROTOCOL-6181.md § "Flow
// control — credit protocol" (+ PROTOCOL-TRANSPORT.md § characteristics: FF01 + FF03 both
// subscribed). Live 2026-12-29: FF03 delivers `01 07` (credit +7) and `02 b9 00` (MTU 185) at
// connect; a 1648x64 page (13 192 B = 660 chunks of 20 B) ran with no stall, 224 rolling
// `01 03` grants, min balance before a chunk write = 1, stop ack AA. Rules implemented here:
//   * a grant is exactly `01 NN` (2 bytes) -> credit += NN  (vendor: credit += NN & 0xFF);
//   * `02 lo hi` is the MTU announcement (LE16), NOT a credit — never counted as one;
//   * one chunk costs 1 credit and is 20 B; the sender keeps 1 credit in reserve, so a chunk
//     may only go out while credit > 1 and consumes 1 (vendor: packs = min(packs, credit-1));
//   * credit starts at 0 on connect/disconnect and waits for the first `01 NN`;
//   * no grant -> wait, abort after 30 000 ms (vendor: 0x6FC23AC00 ns timeout);
//   * pacing is credit-driven only — no fixed delay (OPEN-QUESTIONS: "not to add a delay").
// `01 NN` is accepted from either notify channel: the docs record the grant on FF03, and
// PROTOCOL-6181.md § Flow control ¶4 leaves the delivering UUID open.
export const FF03 = {
  grant: 0x01, // 01 NN        -> credit += NN
  mtu:   0x02, // 02 lo hi     -> MTU (LE16) = lo | hi<<8, e.g. 02 B9 00 = 185
};
export const CREDIT = {
  CHUNK: 20,          // 0x14 — the vendor's splitWriteNum: one chunk = one credit
  RESERVE: 1,         // credits the sender must still hold after taking one
  TIMEOUT_MS: 30000,  // wait-credit abort, 0x6FC23AC00 ns
};

// Decode one FF03 notification. Returns null for anything that is not a frame we count.
export function decodeCredit(bytes) {
  if (!bytes || bytes.length < 2) return null;
  if (bytes[0] === FF03.grant) return { kind: 'grant', n: bytes[1] & 0xff };
  if (bytes[0] === FF03.mtu && bytes.length >= 3) {
    return { kind: 'mtu', mtu: bytes[1] | (bytes[2] << 8) }; // lo | hi<<8
  }
  return null;
}

// Sender-side credit gate. `notify(bytes)` is wired to the BLE notify callback (FF01/FF03),
// `write(bytes)` to the write characteristic (FF02) — one call per 20 B chunk, write-with-
// response, no added delay.
export function creditSender({ notify, write, timeoutMs = CREDIT.TIMEOUT_MS }) {
  const st = { credit: 0, mtu: null, sent: 0, chunks: 0, minBalance: Infinity, lastGrantAt: null,
               aborted: false, reason: '' };
  const waiters = [];
  const wake = () => { for (const w of [...waiters]) w(); }; // each re-checks the balance

  notify((bytes) => {
    const f = decodeCredit(bytes);
    if (!f) return;
    if (f.kind === 'grant') {
      st.credit += f.n;                       // credit += NN
      st.lastGrantAt = Date.now();
    } else {
      st.mtu = f.mtu;                         // MTU announce — not a credit
    }
    wake();
  });

  // Blocks until credit > RESERVE (one chunk can go out and 1 credit stays reserved).
  const waitCredit = () => new Promise((resolve) => {
    let done = false;
    const finish = (ok) => {
      if (done) return;
      done = true;
      clearTimeout(t);
      const i = waiters.indexOf(check);
      if (i >= 0) waiters.splice(i, 1);
      resolve(ok);
    };
    const t = setTimeout(() => finish(false), timeoutMs);   // 30 s abort
    const check = () => { if (st.credit > CREDIT.RESERVE) finish(true); };
    waiters.push(check);                      // re-checked on every grant
    check();                                  // and immediately, without waiting
  });

  // Image stream, credit-gated. Resolves to {aborted, reason, sent, chunks, minBalance}.
  async function send(bytes) {
    for (let off = 0; off < bytes.length; off += CREDIT.CHUNK) {
      if (!(await waitCredit())) {
        st.aborted = true;
        st.reason = `no credit for ${timeoutMs} ms at chunk ${st.chunks}/${Math.ceil(bytes.length / CREDIT.CHUNK)} (balance ${st.credit})`;
        break;
      }
      st.minBalance = Math.min(st.minBalance, st.credit); // balance before the chunk write
      st.credit -= 1;                                     // one chunk = one credit
      const slice = bytes.subarray(off, off + CREDIT.CHUNK);
      await write(slice);
      st.sent += slice.length;
      st.chunks += 1;
    }
    return { aborted: st.aborted, reason: st.reason, sent: st.sent, chunks: st.chunks,
             minBalance: st.minBalance, credit: st.credit, mtu: st.mtu };
  }

  return { notify, send, state: st, credit: () => st.credit, mtu: () => st.mtu, reset: () => {
    st.credit = 0; st.mtu = null; st.sent = 0; st.chunks = 0; st.minBalance = Infinity;
    st.lastGrantAt = null; st.aborted = false; st.reason = '';
  } };
}

// All bytes below are [seen] in the vendor smali (BaseNormalDevice unless noted) and/or
// hardware-verified on the 6181. Sources: PROTOCOL-6181.md, COMMUNITY-0xMH-D11S-AUDIT.md,
// COMMUNITY-CHIARA-DP-L1S-AUDIT.md.
export const CMD = {
  enable:   [0x10, 0xFF, 0xFE, 0x01],  // enablePrinterLuck — AiYin class (6181 + 4777)
  stop:     [0x10, 0xFF, 0xFE, 0x45],  // stopPrintJobLuck
  status:   [0x10, 0xFF, 0x40],        // printerStatusLuck — reply bitfield
  wakeup:   new Array(12).fill(0),     // printerWakeupLuck

  // --- info (gb2312 string replies) ---
  model:    [0x10, 0xFF, 0x20, 0xF0],  // printerModelLuck
  firmware: [0x10, 0xFF, 0x20, 0xF1],  // printerVersionLuck
  serial:   [0x10, 0xFF, 0x20, 0xF2],  // printerSNLuck
  boot:     [0x10, 0xFF, 0x20, 0xEF],  // getDeviceBoot
  infoAll:  [0x10, 0xFF, 0x70],        // pipe-delimited all-info (parser accepts 2/3/4/6/11 fields)
  battery:  [0x10, 0xFF, 0x50, 0xF1],  // getBatteryLuck — reply [status, percent]

  // --- density ---
  getDensity: [0x10, 0xFF, 0x11],
  setDensity: (n) => [0x10, 0xFF, 0x10, 0x00, n],
  density:    (n) => [0x10, 0xFF, 0x10, 0x00, n],  // legacy alias for setDensity

  // --- auto shutdown timer (minutes, 0 = off) ---
  getShutdown: [0x10, 0xFF, 0x13],
  setShutdown: (mins) => [0x10, 0xFF, 0x12, (mins >> 8) & 0xff, mins & 0xff], // setShutTimeLuck — BIG-endian

  // --- speed ---
  getSpeed: [0x10, 0xFF, 0x20, 0xA0],
  setSpeed: (n) => [0x10, 0xFF, 0xC0, n],

  // Vendor PSDK: Go's time.go sends 10 FF B0 01 01 (with payload). BOTH forms are
  // silent on V3.0.0_YC — not a payload issue, the command just doesn't exist there.
  getTimeFormat: [0x10, 0xFF, 0xB0],
  getTimeFormatPsdk: [0x10, 0xFF, 0xB0, 0x01, 0x01],

  // setRecoveryLuck — deliberately labelled "recovery", NOT factory reset:
  // on the 6181 it replies `OK` but does NOT recover an over-width lock-up (only a
  // battery/watchdog reset does). See PROTOCOL-6181.md + sessions/AUDIT-2026-12-29.md § 1.4.
  recovery: [0x10, 0xFF, 0x04],

  setWidth: (n) => [0x10, 0xFF, 0x15, n & 0xff, (n >> 8) & 0xff], // printerSetWidth — LITTLE-endian (lo,hi)
  setMode:   (n) => [0x10, 0xFF, 0x30, 0x27, n],                  // setPrinterMode
  setHeating: (n) => [0x1F, 0x70, 0x01, n],                       // setHeatingLevel
  autoAdjust: (n = 0x50) => [0x1F, 0x11, n],                      // adjustPositionAuto

  // Bare platform-ID command (FC FF is a real command prefix; the sendDataNew FC FF
  // *envelope* remains unobserved).
  platform: [0xFC, 0xFF, 0x00, 0x02, 0x45, 0x02, 0x00, 0x46],     // setPlatform

  // --- batch job markers (setMarkPrintFirst/NotLast/Last) ---
  markFirst:   [0x1B, 0xBB, 0xCC],
  markNotLast: [0x1B, 0xBB, 0xBB],
  markLast:    [0x1B, 0xBB, 0xAA],
  // --- positioning / feed ---
  position: [0x1D, 0x0C],               // printerPositionLuck (head back to start)
  feed:     (dots = 0x50) => [0x1B, 0x4A, dots], // printLineDotsLuck
  // ESC/POS ESC K — the real rewind (hardware-verified 2026-12-29, ~8 dots/mm). Needs the
  // session envelope (wakeup -> enable -> 1B 4B n -> stop). 1B 4B ff = 255 dots ≈ 32 mm.
  rewind:   (dots = 0x28) => [0x1B, 0x4B, dots], // ESC K n — retract n dots
  backFeed: (dots = 0x50) => [0x10, 0xFF, 0x81, dots], // EBackLineDot — accepted but a NO-OP on 6181
  feedLines: (n = 1) => [0x1B, 0x64, n], // ELineRow — feed n lines
  align:    (n = 0) => [0x1B, 0x61, n],  // ELocation — alignment (0 left / 1 center / 2 right)
  init:     [0x1B, 0x40],                // EResetA — ESC/POS-style init
  cut:      [0x1D, 0x56, 0x00],          // ECut — silent no-op on the 6181 (no cutter)
  feedCut:  [0x1D, 0x56, 0x42, 0x01],    // ELineDotCut — feed + cut
  // ⚠ 10 FF 03 faults the A4 6181: no reply for ~10 s, then ASCII error "ER3", self-clears.
  // Label-printer-only; do not re-run on the 6181.
  learnGap: [0x10, 0xFF, 0x03],          // ELearnLabelGap — learn label gap (vendor PSDK)
  gapSensor:[0x10, 0xFF, 0x05],          // EGapSensor
  setGapDac:(n) => [0x10, 0xFF, 0x06, n],// ESetGapDac

  // --- device identity extras (vendor PSDK: EVersion / EName / EMac / ENN) ---
  // Hardware (6181, V3.0.0_YC, 2026-12-23): btMac answers MAC repeated twice; nn answers
  // "NN0000531". devVersion and btName are SILENT on this firmware (btName is a
  // PeriPage-A6-firmware feature). getKey/getCmd/btType/tempHum also silent.
  devVersion: [0x10, 0xFF, 0x30, 0x10], // device version (distinct from 20 F1 printer FW)
  btName:     [0x10, 0xFF, 0x30, 0x11], // Bluetooth name — the PeriPage A6 script's getter
  btMac:      [0x10, 0xFF, 0x30, 0x12], // Bluetooth MAC — reply = MAC repeated twice
  nn:         [0x10, 0xFF, 0x20, 0xF9], // ENN info variant — reply "NN0000531"
  getKey:     [0x10, 0xFF, 0x20, 0x00], // EGetKey
  getCmd:     [0x10, 0xFF, 0x74],       // EGetCmd
  setCmd:     (b) => [0x10, 0xFF, 0x79, b], // ESetCmd
  tempHum:    [0x10, 0xFF, 0x50, 0xF0], // PrinterTempHumArg — temperature/humidity
  setTime:    (y, m, d, hh, mm, ss) => [0x10, 0xFF, 0x14, 0x02, y, m, d, hh, mm, ss], // ESetCurrentTime
  changeSpeedA: [0x1F, 0x60, 0x02, 0x02], // EChangeSpeedA — vendor PSDK speed path
  btType:     [0x1F, 0xB2, 0x10],       // EBTType (get); set = 1F B2 11
  backPaperA: [0x1F, 0x11, 0x10, 0x00, 0x20], // EBackPaperA — paper back-feed variant

  // --- network / NFC / device info (vendor PSDK, getters only) ---
  getDeviceInfo: [0x10, 0xFF, 0x33, 0x00], // EGetDeviceInfo
  wifiSta:       [0x10, 0xFF, 0x31, 0x01], // EGetWifiSta
  wifiName:      [0x10, 0xFF, 0x31, 0x03], // EGetWifiName
  nfcUID:        [0x10, 0xFF, 0x35, 0x21], // ENfcUID
  nfcPaper:      [0x10, 0xFF, 0x35, 0x12], // ENfcPaper

  paper:    (p1, p2) => [0x1F, 0x80, p1, p2],    // base-class set paper type
  // AiYinNormalDevice label paper: 10 FF 84 nn ; AiYinA4Device A4 paper: 10 FF 10 03 nn
  paperA4:  (n = 1) => [0x10, 0xFF, 0x10, 0x03, n],
  // 10 FF 10 is a subcommand family: 10 FF 10 00 nn = thickness (density),
  // 10 FF 10 03 nn = paper type (both above). Vendor PSDK: EThickness / EPaperType.
  paperQ3:   (n = 1) => [0x10, 0xFF, 0x84, n],    // EPaperTypeQ3 (label branch)
  getPaperQ3: [0x10, 0xFF, 0x85],                 // EGetPaperTypeQ3
  enableMode: (n = 0) => [0x10, 0xFF, 0xBD, n],   // EEnableMode
  enableGray: [0x10, 0xFF, 0xBD, 0x02],           // EEnableGray


  // --- Lujiang-class enable/stop pair (DP-L1S / LuckP_D1X_ / DP_D1 / DingDang) ---
  // enablePrinterLuck builds 10 FF F1 <enablePrinterMode>, mode = 3 for Lujiang.
  lujiangEnable: [0x10, 0xFF, 0xF1, 0x03],
  lujiangStop:   [0x10, 0xFF, 0xF1, 0x45],
};

// Panic / abort sequence — no dedicated cancel opcode exists; STOP ends the job and a
// session re-seat returns the printer to an answerable state. Verified live 2026-12-29
// (probe_panic.py): commands accepted, printer answers again after ~2-3 s. Zero feed.
// Host side: drop any pending rasters (the "queue" is the app's buffer, not the printer).
export const PANIC = [
  [0x10, 0xFF, 0xFE, 0x45],            // STOP — abort the job
  ...Array.from({length: 12}, () => 0x00), // wakeup 00 x12
  [0x10, 0xFF, 0xFE, 0x01],            // enable — clean job state
  [0x10, 0xFF, 0xFE, 0x45],            // STOP — close again (→ AA)
];
export const PANIC_LIVENESS = [0x10, 0xFF, 0x20, 0xF0]; // model query → FICHERO_6181

// 6181: 1648 dots (216 mm) — the real head (width >1648 locks the printer up) ; 4777: 384 dots (200 dpi)
// enable/stop are per-class: AiYin* uses 10 FF FE 01 / FE 45, Lujiang (DP-L1S etc.) uses
// 10 FF F1 03 / F1 45. The job path must never mix the two pairs.
export const DEVICES = {
  fichero6181: { label: 'FICHERO_6181 (A4, 1648 dots)', width: 1648, rowBytes: 206, dpi: 203, namePrefix: 'FICHERO_6181',
                 enable: [0x10, 0xFF, 0xFE, 0x01], stop: [0x10, 0xFF, 0xFE, 0x45] },
  crafts4777:  { label: 'CRAFTS&CO|4777 (384 dots)', width: 384, rowBytes: 48, dpi: 200, namePrefix: 'CRAFTS&CO',
                 enable: [0x10, 0xFF, 0xFE, 0x01], stop: [0x10, 0xFF, 0xFE, 0x45] },
};

// 1bpp, MSB-first, 1 = black
export function packRow(pixels, width) {
  const rowBytes = (width + 7) >> 3;
  const out = new Uint8Array(rowBytes);
  for (let x = 0; x < width; x++) {
    if (pixels[x]) out[x >> 3] |= 0x80 >> (x & 7);
  }
  return out;
}

// Little-endian GS v 0 raw frame — hardware-verified on the 6181 (2026-12-22).
// 1D 76 30 00 | rowBytes LE16 | height LE16 | raster rows
export function rawFrame({ rowBytes, height, rows }) {
  const head = new Uint8Array(8);
  head.set([0x1D, 0x76, 0x30, 0x00]);
  head[4] = rowBytes & 0xff; head[5] = (rowBytes >> 8) & 0xff;
  head[6] = height & 0xff;   head[7] = (height >> 8) & 0xff;
  const out = new Uint8Array(8 + rows.length);
  out.set(head, 0); out.set(rows, 8);
  return out;
}

// Big-endian 1F 10 + zlib frame (the compressed path the vendor app uses by default).
// 1F 10 | rowBytes BE16 | height BE16 | compLen BE32 | zlib(deflate level 6)
export async function zlibFrame({ rowBytes, height, rows }) {
  const comp = await deflate(rows, 6);
  const out = new Uint8Array(10 + comp.length);
  out.set([0x1F, 0x10]);
  out[2] = (rowBytes >> 8) & 0xff; out[3] = rowBytes & 0xff;
  out[4] = (height >> 8) & 0xff;   out[5] = height & 0xff;
  const n = comp.length;
  out[6] = (n >>> 24) & 0xff; out[7] = (n >>> 16) & 0xff;
  out[8] = (n >>> 8) & 0xff;  out[9] = n & 0xff;
  out.set(comp, 10);
  return out;
}

async function deflate(bytes, level) {
  // Browser/Android WebView: CompressionStream('deflate') = zlib wrapper (RFC 1950).
  const cs = new CompressionStream('deflate');
  const w = cs.writable.getWriter();
  w.write(bytes); w.close();
  const buf = await new Response(cs.readable).arrayBuffer();
  return new Uint8Array(buf);
}

// Decode of the 10 FF 40 status reply byte (BaseNormalDevice.lambda$printerStatusLuck$6).
export function decodeStatus(b) {
  return {
    isPrinting: !!(b & 0x01),
    isOpen: !!(b & 0x02),
    isLackPaper: !!(b & 0x04),
    isLackElec: !!(b & 0x08),
    isOverheat: !!(b & 0x10) || !!(b & 0x40), // smali: bit1 of the upper field and bit6
    isRecharge: !!(b & 0x20),
  };
}

// Decode of a FF nn error reply (AiYinUploadErrorCode.getUploadErrorCode):
// len==2 && byte0==0xFF, then byte1 bit -> SDK code: 0x01->2, 0x02->1, 0x04->0, 0x08->3.
// Returns null if the reply is not an error reply; -1 = unknown bit pattern.
export function decodeError(bytes) {
  if (!bytes || bytes.length !== 2 || bytes[0] !== 0xFF) return null;
  const b = bytes[1];
  if (b & 0x01) return 2;
  if (b & 0x02) return 1;
  if (b & 0x04) return 0;
  if (b & 0x08) return 3;
  return -1;
}

// 10 FF 50 F1 reply: [status, percent]. The SDK callback uses byte[1] as the percent
// (lambda$getBatteryLuck$7) — Java sign-extension requires & 0xff. byte[0] is read but unused.
export function decodeBattery(bytes) {
  if (!bytes || bytes.length < 2) return null;
  return { status: bytes[0], percent: bytes[1] & 0xff };
}

// Image -> 1bpp rows. Returns {rowBytes, height, rows}.
export function imageToRaster(imgData, width, threshold = 128, dither = false) {
  const { data, width: iw, height: ih } = imgData;
  const scale = width / iw;
  const h = Math.max(1, Math.round(ih * scale));
  const rowBytes = (width + 7) >> 3;
  const rows = new Uint8Array(rowBytes * h);
  const gray = new Float32Array(width * h);
  for (let y = 0; y < h; y++) {
    const sy = Math.min(ih - 1, Math.floor(y / scale));
    for (let x = 0; x < width; x++) {
      const sx = Math.min(iw - 1, Math.floor(x / scale));
      const i = (sy * iw + sx) * 4;
      gray[y * width + x] = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
    }
  }
  if (dither) {
    // Floyd–Steinberg
    for (let y = 0; y < h; y++) for (let x = 0; x < width; x++) {
      const i = y * width + x;
      const old = gray[i];
      const newp = old < threshold ? 0 : 255;
      const err = old - newp;
      gray[i] = newp;
      if (x + 1 < width) gray[i + 1] += err * 7 / 16;
      if (y + 1 < h) {
        if (x > 0) gray[i + width - 1] += err * 3 / 16;
        gray[i + width] += err * 5 / 16;
        if (x + 1 < width) gray[i + width + 1] += err / 16;
      }
    }
  }
  for (let y = 0; y < h; y++) for (let x = 0; x < width; x++) {
    if (gray[y * width + x] < threshold) rows[y * rowBytes + (x >> 3)] |= 0x80 >> (x & 7);
  }
  return { rowBytes, height: h, rows };
}
