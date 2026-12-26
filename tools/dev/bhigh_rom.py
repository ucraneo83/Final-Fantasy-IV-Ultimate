"""A test copy of the ROM that counts the hooks coming back with a dirty high
byte of A (tools/dev/bhigh_lint.py says why it matters): every jsl of the
SNES's banks $00-$03 to an exported routine of the extension goes through a
wrapper; b not 0 on the way back in 8-bit mode, 0 on the way in: its counter
(save ram $70:6200 + 2 n) goes up.
  python3 -I tools/dev/bhigh_rom.py in.sfc out.sfc sites.txt"""
import re
import sys

src, dst, sites = sys.argv[1:4]
CNT, PRE = 0x706200, 0x706500          # (free: docs/notes/sram9.md)
m = open('rom/ff4u.map').read()
sym = {}
for n, a in re.findall(r'(\w+)\s+([0-9A-F]{6})\s+\w+', m[m.index('Exports list by name'):]):
    sym.setdefault(int(a, 16), n)
r = bytearray(open(src, 'rb').read())


def at_file(b):                                  # (ExLoROM: banks $00-$7D are the second half)
    return (b & 0x7F) * 0x8000 + (0 if b & 0x80 else 0x400000)


free = [b for b in list(range(0x40, 0x70)) + list(range(0x81, 0x100)) if len(set(r[at_file(b):at_file(b) + 0x8000])) == 1]
bank = free[-1]
at, out = 0, []


def le(v, n):
    return bytes(v >> 8 * i & 255 for i in range(n))


for b in range(4):
    o = 0x400000 + b * 0x8000
    for i in range(0x7FFC):
        if r[o + i] != 0x22:
            continue
        t = r[o + i + 1] | r[o + i + 2] << 8 | r[o + i + 3] << 16
        if t not in sym or not (t >> 16 >= 0x80 or 0x20 <= t >> 16 < 0x70):
            continue
        k = len(out)
        c = b'\x08\xc2\x20\x48\xeb\x29\xff\x00\x8f' + le(PRE + 2 * k, 3) + b'\x68\x28'
        c += b'\x22' + le(t, 3)
        tail = b'\xaf' + le(CNT + 2 * k, 3) + b'\x1a\x8f' + le(CNT + 2 * k, 3)       # lda cnt / inc / sta cnt
        c += b'\x08\xc2\x20\x48\xeb\x29\xff\x00'                                     # php rep pha xba and #$ff
        c += b'\xf0' + le(6 + 7 + len(tail), 1)                                      # beq out
        c += b'\xaf' + le(PRE + 2 * k, 3) + b'\xd0' + le(7 + len(tail), 1)           # lda pre / bne out
        c += b'\xa3\x03\x29\x20\x00\xf0' + le(len(tail), 1) + tail                   # lda 3,s and #$20 beq out
        c += b'\x68\x28\x6b'
        f = at_file(bank) + at
        r[f:f + len(c)] = c
        r[o + i + 1:o + i + 4] = le(bank << 16 | 0x8000 + at, 3)
        at += len(c)
        out.append('%02x%04x %s' % (b, 0x8000 + i, sym[t]))
assert at < 0x8000 and len(out) < 0x180
open(dst, 'wb').write(r)
open(sites, 'w').write('\n'.join(out))
print(len(out), 'calls wrapped, bank %02x, %d bytes' % (bank, at))
