"""The scenery's fade in battle (btlgfx/btlgfx.asm DecColor): each of a colour's three parts goes down by n
and stops at 0, whatever the others do. The SNES masks a green that reaches 0 with $3e1f: one of 16 and more
stays at 16 (green streaks on black at Zeromus, as the Crystal is used) and blue loses 16. The routine is taken
out of the ROM and run alone (test/rules/w65.py), no emulator; also shown to find the fault in the original.

  python3 -I test/v3/bg_fade.py [rom]
"""
import sys
sys.path.insert(0, 'test/rules')
from w65 import W65  # noqa: E402

HEAD = bytes.fromhex('85266427c220a5260a0a0a0a0a8528')     # sta $26 / stz $27 / longa / lda $26 / asl5 / sta $28


def wrong(rom):
    d = open(rom, 'rb').read()
    i = d.find(HEAD)
    assert i > 0 and d.find(HEAD, i + 1) < 0, 'DecColor: not there, or twice'
    c = W65(b'')
    c.ram[0x8000:0x8100] = d[i:i + 0x100]
    bad = []
    for n in range(1, 32):
        for a in range(32):
            for rgb in ((a, a, a), (a, 31, 0), (0, a, 31), (31, 0, a), (31, a, 5)):
                v = rgb[0] | rgb[1] << 5 | rgb[2] << 10
                c.ram[0], c.ram[1] = v & 255, v >> 8
                c.call(0x7E8000, a=n)
                got = c.ram[0] | c.ram[1] << 8
                if got != sum(max(q - n, 0) << 5 * k for k, q in enumerate(rgb)):
                    bad.append((n, rgb, got))
    return bad


rom = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
old, bad = wrong('rom/ff4-jp1.sfc'), wrong(rom)
print('scenery\'s fade: %d of 4960 wrong (the original: %d) %s-> %s' % (len(bad), len(old), bad[:3] or '', 'ok' if old and not bad else 'FAIL'))
sys.exit(not (old and not bad))
