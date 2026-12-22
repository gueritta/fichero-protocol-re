// fichero-protocol-re — protocol bytes for the Crafts&Co / Fichero printers.
// Source of truth: PROTOCOL-6181.md / PROTOCOL-4777.md (smali-derived).
// Every byte here is [seen] in the vendor app or verified on hardware.

export const CMD = {
  enable:   [0x10, 0xFF, 0xFE, 0x01],  // enablePrinterLuck — 6181 + 4777
  stop:     [0x10, 0xFF, 0xFE, 0x45],  // stopPrintJobLuck
  status:   [0x10, 0xFF, 0x40],        // printerStatusLuck — reply bitfield
  density:  (n) => [0x10, 0xFF, 0x10, 0x00, n],
  paper:    (p1, p2) => [0x1F, 0x80, p1, p2],
  feed:     (dots = 0x50) => [0x1B, 0x4A, dots],
  wakeup:   new Array(12).fill(0),
  model:    [0x10, 0xFF, 0x20, 0xF0],  // gb2312 model string
  firmware: [0x10, 0xFF, 0x20, 0xF1],  // gb2312 firmware string
  battery:  [0x10, 0xFF, 0x50, 0xF1],
  serial:   [0x10, 0xFF, 0x20, 0xF2],  // gb2312 serial string (printerSNLuck)
};

// 6181: 1616 dots (203 dpi) ; 4777: 384 dots (200 dpi)
export const DEVICES = {
  fichero6181: { label: 'FICHERO_6181 (A4, 1616 dots)', width: 1616, rowBytes: 202, dpi: 203, namePrefix: 'FICHERO_6181' },
  crafts4777:  { label: 'CRAFTS&CO|4777 (384 dots)', width: 384, rowBytes: 48, dpi: 200, namePrefix: 'CRAFTS&CO' },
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
