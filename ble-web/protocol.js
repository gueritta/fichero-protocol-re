// fichero-protocol-re — protocol bytes for the Crafts&Co / Fichero printers.
// Source of truth: PROTOCOL-6181.md / PROTOCOL-4777.md (smali-derived).
// Every byte here is [seen] in the vendor app or verified on hardware.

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

  getTimeFormat: [0x10, 0xFF, 0xB0],

  // setRecoveryLuck — deliberately labelled "recovery", NOT factory reset:
  // on the 6181 it does not clear the 0xB9 latch and only a power cycle restored printing.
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
  paper:    (p1, p2) => [0x1F, 0x80, p1, p2],    // base-class set paper type
  // AiYinNormalDevice label paper: 10 FF 84 nn ; AiYinA4Device A4 paper: 10 FF 10 03 nn
  paperA4:  (n = 1) => [0x10, 0xFF, 0x10, 0x03, n],

  // --- Lujiang-class enable/stop pair (DP-L1S / LuckP_D1X_ / DP_D1 / DingDang) ---
  // enablePrinterLuck builds 10 FF F1 <enablePrinterMode>, mode = 3 for Lujiang.
  lujiangEnable: [0x10, 0xFF, 0xF1, 0x03],
  lujiangStop:   [0x10, 0xFF, 0xF1, 0x45],
};

// 6181: 1616 dots (203 dpi) ; 4777: 384 dots (200 dpi)
// enable/stop are per-class: AiYin* uses 10 FF FE 01 / FE 45, Lujiang (DP-L1S etc.) uses
// 10 FF F1 03 / F1 45. The job path must never mix the two pairs.
export const DEVICES = {
  fichero6181: { label: 'FICHERO_6181 (A4, 1616 dots)', width: 1616, rowBytes: 202, dpi: 203, namePrefix: 'FICHERO_6181',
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
