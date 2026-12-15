"""The PSP Complete Collection's archive: PAC0.BIN (index) + PAC1.BIN (data).

Extracted from the user's image by tools/psp_iso.py into build/psp (untracked;
never commit its contents). Layout as found by the 2026-12-15 survey
(docs/notes/psp_survey.md):

PAC0: u32 header size ($10), u32 n1, u32 n2, u32 ?; then n1 + 1 records of
$20 bytes (a name-hash tree), then file entries of $30 bytes: 16 bytes hash,
u16, u16, u32, u32, u32 offset in PAC1, u32 packed size, u32, u32, u32
unpacked size.
A packed file: u32 unpacked size, then an LZSS stream (Okumura: flag byte,
bit set = literal, else 2 bytes: 12-bit window position, 4-bit length - 3;
window 4096, start $FEE, zero filled).

  python3 -I tools/psp_pac.py list             # entries: offset, sizes
  python3 -I tools/psp_pac.py kinds            # unpack all, count by magic
  python3 -I tools/psp_pac.py get N out.bin    # unpack entry N
"""
import struct
import sys
from collections import Counter

D = 'build/psp/PSP_GAME/USRDIR/'


def unlzss(src, pos, out_size):
    win = bytearray(4096)
    w = 0xFEE
    out = bytearray()
    n = len(src)
    while len(out) < out_size and pos < n:
        flags = src[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= out_size or pos >= n:
                break
            if flags >> bit & 1:
                c = src[pos]
                pos += 1
                out.append(c)
                win[w] = c
                w = (w + 1) & 0xFFF
            else:
                if pos + 1 >= n:
                    pos = n
                    break
                b0, b1 = src[pos], src[pos + 1]
                pos += 2
                p = b0 | (b1 & 0xF0) << 4
                for k in range((b1 & 0x0F) + 3):
                    c = win[(p + k) & 0xFFF]
                    out.append(c)
                    win[w] = c
                    w = (w + 1) & 0xFFF
    return bytes(out[:out_size])


def entries():
    p0 = open(D + 'PAC0.BIN', 'rb').read()
    n1 = struct.unpack_from('<I', p0, 4)[0]
    base = 0x20 + 0x20 * n1
    out = []
    for a in range(base, len(p0) - 0x4F, 0x50):
        f = struct.unpack_from('<HHIIIIIII', p0, a + 32)
        out.append(dict(h1=p0[a:a + 16].hex(), h2=p0[a + 16:a + 32].hex(), a=f[0], b=f[1],
                        id=f[2], d=f[3], off=f[4], csize=f[5], e=f[6], g=f[7], usize=f[8]))
    return out


def get(e, f):
    f.seek(e['off'])
    raw = f.read(e['csize'])
    if e['csize'] == e['usize'] or len(raw) < 4:
        return raw
    n = struct.unpack_from('<I', raw, 0)[0]
    return unlzss(raw, 4, n)


def main():
    es = entries()
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'list':
        print(len(es), 'entries')
        for i, e in enumerate(es[:40]):
            print(i, e)
        print('packed total %d, unpacked total %d' % (sum(e['csize'] for e in es),
                                                     sum(e['usize'] for e in es)))
    elif cmd == 'get':
        with open(D + 'PAC1.BIN', 'rb') as f:
            open(sys.argv[3], 'wb').write(get(es[int(sys.argv[2])], f))
    elif cmd == 'kinds':
        kinds, sizes = Counter(), Counter()
        with open(D + 'PAC1.BIN', 'rb') as f:
            for e in es:
                d = get(e, f)
                m = d[:4]
                k = m.decode('latin1') if all(32 <= c < 127 for c in m) else m.hex()
                kinds[k] += 1
                sizes[k] += len(d)
        for k, n in kinds.most_common(40):
            print('%-10s %5d files %10d bytes' % (k, n, sizes[k]))


if __name__ == '__main__':
    main()
