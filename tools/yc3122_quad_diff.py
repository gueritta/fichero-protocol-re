#!/usr/bin/env python3
"""Cross-device diff of the four downloadable YC3122 (Niimbot) images.

Input: the payloads (0x1C container header stripped, or use the raw .bin and
this script strips it).  Output: pairwise / four-way exact-run statistics.

  ~/fichero-venv/bin/python tools/yc3122_quad_diff.py B31.bin D110_M.bin D11_H.bin K2.bin

Method: content-defined matching with 16-byte anchors (exact byte runs, no
relocation awareness); print runs > 32 B are matched onward.  2027-01-01.
"""
import sys

MINLEN = 32
K = 16


def payload(path):
    d = open(path, 'rb').read()
    return d[0x1C:] if d[0] == 0x18 else d


def find_runs(A, B):
    idx = {}
    for i in range(len(A) - K):
        idx.setdefault(A[i:i + K], i)
    runs = []
    i = 0
    while i < len(B) - K:
        p = idx.get(B[i:i + K])
        if p is None:
            i += 1
            continue
        l = K
        while i + l < len(B) and p + l < len(A) and B[i + l] == A[p + l]:
            l += 1
        if l >= MINLEN:
            runs.append((p, i, l))
        i += l - K + 1 if l < 2000 else l
    return runs


def four_way(names, D):
    gs = {n: {D[n][i:i + K] for i in range(len(D[n]) - K)} for n in names}
    ref = D[names[0]]
    flagged = bytearray(len(ref) - K)
    rest = [gs[n] for n in names[1:]]
    for i in range(len(flagged)):
        g = ref[i:i + K]
        if all(g in s for s in rest):
            flagged[i] = 1
    runs = []
    i = 0
    while i < len(flagged):
        if flagged[i]:
            j = i
            while j < len(flagged) and flagged[j]:
                j += 1
            if j - i >= MINLEN:
                runs.append((i, j - i))
            i = j
        else:
            i += 1
    return runs


def main():
    paths = sys.argv[1:]
    if len(paths) != 4:
        sys.exit(__doc__)
    names = [p.rsplit('/', 1)[-1].split('__')[0].replace('.bin', '') for p in paths]
    D = {n: payload(p) for n, p in zip(names, paths)}
    for n in names:
        print('%-8s %7d bytes' % (n, len(D[n])))
    print('\npairwise exact runs (>=%d B):' % MINLEN)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            r = find_runs(D[a], D[b])
            cov = sum(x[2] for x in r)
            print('  %-7s vs %-7s runs=%4d matched=%6d (%4.1f%%) longest=%5d' %
                  (a, b, len(r), cov, 100 * cov / min(len(D[a]), len(D[b])), max((x[2] for x in r), default=0)))
    r4 = four_way(names, D)
    print('\n4-way shared on %s: %d runs, %d B = %.1f%%' %
          (names[0], len(r4), sum(l for _, l in r4), 100 * sum(l for _, l in r4) / len(D[names[0]])))
    print('top 15 4-way blocks (addr, len):')
    for off, l in sorted(r4, key=lambda x: -x[1])[:15]:
        print('   0x%08x %5d' % (0x01010000 + off, l))


if __name__ == '__main__':
    main()
