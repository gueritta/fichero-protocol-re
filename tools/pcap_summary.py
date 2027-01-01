#!/usr/bin/env python3
"""pcap_summary.py — tiny dependency-free PCAP summariser (pure stdlib).

Built for the PCAPdroid captures of the Fichero app (linktype 101 = LINKTYPE_RAW,
but Ethernet/SLL/RAW IPv4+IPv6 all work). Prints:

  * DNS queries (UDP/53, qname + qtype)
  * every TCP/UDP flow with packet/byte counts and time span
  * TLS SNI extracted from the ClientHello of each flow
  * plain-HTTP request lines + Host header (if any)
  * per-flow packet timeline (sizes + TLS record kind) with --timeline

Usage:
    python3 pcap_summary.py capture.pcap
    python3 pcap_summary.py capture.pcap --timeline

No TLS decryption: SNI and record sizes only.
"""
import struct
import socket
import sys
import datetime
from collections import defaultdict


def load(fn):
    d = open(fn, 'rb').read()
    magic = d[:4]
    if magic not in (b'\xd4\xc3\xb2\xa1', b'\xa1\xb2\xc3\xd4', b'\xd4\x3c\xb2\xa1', b'\xa1\xb2\x3c\xd4',
                     b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d'):
        raise SystemExit('not a classic pcap: %r' % magic)
    ends = '<' if magic in (b'\xd4\xc3\xb2\xa1', b'\x4d\x3c\xb2\xa1') else '>'
    nsec = magic in (b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d')
    vmaj, vmin, tz, sig, snaplen, linktype = struct.unpack(ends + 'HHiIII', d[4:24])
    off, pkts = 24, []
    while off + 16 <= len(d):
        ts, tu, incl, _orig = struct.unpack(ends + 'IIII', d[off:off + 16])
        off += 16
        if incl > len(d) - off:
            break
        pkts.append((ts + (tu / 1e9 if nsec else tu / 1e6), d[off:off + incl]))
        off += incl
    return linktype, snaplen, pkts


def l3(pkt, linktype):
    if linktype == 1:                                   # Ethernet
        et = struct.unpack('!H', pkt[12:14])[0]
        i = 14
        while et == 0x8100:                             # VLAN
            et = struct.unpack('!H', pkt[i + 2:i + 4])[0]
            i += 4
        return pkt[i:] if et in (0x0800, 0x86dd) else None
    if linktype in (101, 228, 12):                      # RAW / RAW-IPv4
        return pkt
    if linktype == 113:                                 # Linux SLL
        return pkt[16:]
    return None


def decode(pkt, linktype):
    p = l3(pkt, linktype)
    if not p:
        return None
    if p[0] >> 4 == 4:
        ihl = (p[0] & 0xf) * 4
        proto = p[9]
        src, dst = socket.inet_ntoa(p[12:16]), socket.inet_ntoa(p[16:20])
        body = p[ihl:struct.unpack('!H', p[2:4])[0]]
    else:
        proto = p[6]
        src = socket.inet_ntop(socket.AF_INET6, p[8:24])
        dst = socket.inet_ntop(socket.AF_INET6, p[24:40])
        body = p[40:struct.unpack('!H', p[4:6])[0]]
    if proto == 6:
        sp, dp = struct.unpack('!HH', body[:4])
        thl = (body[12] >> 4) * 4
        return ('tcp', src, sp, dst, dp, body[thl:], body[13])
    if proto == 17:
        sp, dp = struct.unpack('!HH', body[:4])
        ul = struct.unpack('!H', body[4:6])[0]
        return ('udp', src, sp, dst, dp, body[8:ul], 0)
    return ('ip%d' % proto, src, 0, dst, 0, b'', 0)


def dns_qname(b):
    try:
        if len(b) < 13 or struct.unpack('!H', b[4:6])[0] == 0:
            return None
        i, parts = 12, []
        while True:
            n = b[i]
            i += 1
            if n == 0 or n & 0xc0:
                break
            parts.append(b[i:i + n].decode('ascii', 'replace'))
            i += n
        return '.'.join(parts), struct.unpack('!H', b[i:i + 2])[0]
    except Exception:
        return None


def sni(b):
    try:
        if len(b) < 6 or b[0] != 0x16 or b[5] != 1:
            return None
        i = 9 + 2 + 32
        i += 1 + b[i]                                   # session id
        i += 2 + struct.unpack('!H', b[i:i + 2])[0]     # cipher suites
        i += 1 + b[i]                                   # compression
        el = struct.unpack('!H', b[i:i + 2])[0]
        i += 2
        end = min(len(b), i + el)
        while i + 4 <= end:
            et, ln = struct.unpack('!HH', b[i:i + 4])
            i += 4
            if et == 0:
                p = i + 2
                while p + 3 <= i + ln:
                    t = b[p]
                    n = struct.unpack('!H', b[p + 1:p + 3])[0]
                    if t == 0:
                        return b[p + 3:p + 3 + n].decode('ascii', 'replace')
                    p += 3 + n
            i += ln
    except Exception:
        pass
    return None


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    fn = sys.argv[1]
    timeline = '--timeline' in sys.argv
    linktype, snaplen, pkts = load(fn)
    t0 = pkts[0][0]
    clock = lambda t: datetime.datetime.fromtimestamp(t).strftime('%H:%M:%S.%f')[:-3]
    print('file %s  linktype %d snaplen %d packets %d' % (fn, linktype, snaplen, len(pkts)))
    print('first %s  last %s  (local clock, %.1f s)' % (clock(t0), clock(pkts[-1][0]), pkts[-1][0] - t0))

    flows = defaultdict(list)
    dns, http = [], []
    for t, pkt in pkts:
        r = decode(pkt, linktype)
        if not r:
            continue
        proto, src, sp, dst, dp, pl, fl = r
        key = tuple(sorted([(src, sp), (dst, dp)]))
        flows[key].append((t - t0, (src, sp) == key[0], len(pl), pl[:1], fl, pl))
        if proto == 'udp' and dp == 53:
            q = dns_qname(pl)
            if q:
                dns.append((t, q[0], q[1]))
        if pl:
            if pl[:1] in (b'G', b'P', b'H') and pl.split(b' ', 1)[0].upper() in (b'GET', b'POST', b'HEAD', b'PUT'):
                host = ''
                for ln in pl.split(b'\r\n')[1:25]:
                    if ln.lower().startswith(b'host:'):
                        host = ln[5:].strip().decode('latin1')
                http.append((t, pl.split(b'\r\n', 1)[0].decode('latin1'), host))

    print('\n== DNS queries (%d)' % len(dns))
    for t, q, qt in dns:
        print('  %s  %s  type %d' % (clock(t), q, qt))

    print('\n== flows (%d)' % len(flows))
    sni_of = {}
    for key, evs in flows.items():
        for e in evs:
            s = sni(e[5])
            if s:
                sni_of[key] = s
    for key, evs in sorted(flows.items(), key=lambda kv: kv[1][0][0]):
        a, b = key
        pk = sum(len(e[5]) for e in evs)
        print('  %-24s <-> %-24s pkts=%4d payload=%6d  t+%6.2f..%6.2f  sni=%s'
              % ('%s:%d' % a, '%s:%d' % b, len(evs), pk, evs[0][0], evs[-1][0], sni_of.get(key, '')))

    print('\n== plain HTTP (%d)' % len(http))
    for t, line, host in http[:40]:
        print('  %s  %s  Host=%s' % (clock(t), line, host))

    if timeline:
        for key, evs in sorted(flows.items(), key=lambda kv: kv[1][0][0]):
            if not any(e[2] for e in evs):
                continue
            a, b = key
            print('\n=== %s:%d <-> %s:%d  (t+%.3f)' % (a[0], a[1], b[0], b[1], evs[0][0]))
            for (dt, fwd, l, first, fl, pl) in evs[:60]:
                tag = ''
                if first == b'\x16':
                    tag = 'TLS-HS rec=%d' % (pl[5] if len(pl) > 5 else -1)
                elif first == b'\x17':
                    tag = 'TLS-APP'
                elif first == b'\x14':
                    tag = 'TLS-CCS'
                elif l == 0:
                    tag = 'flags 0x%02x' % fl
                print('   %+8.3f %s len=%5d %s' % (dt, 'C>S' if fwd else 'S>C', l, tag))


if __name__ == '__main__':
    main()
