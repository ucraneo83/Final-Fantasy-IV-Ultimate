"""Leaving a room, one stands where Advance puts one: on the door, or a step
from it (tools/gba_field.py landings; asked by the user 2026-12-22). The
table against both games' exits, then two doors walked through: Baron's inn
(on the door, as both have it) and one the table moves.
  python3 -I test/v3/doors_out.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402
from retro import Retro, CORES  # noqa: E402

path = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
rom, snes = gf.Rom(open('vanilla_gba/ff4a.gba', 'rb').read()), gf.SnesMaps('.')
land = gf.landings(rom, snes, gf.rep_plan('.', rom, snes, []))
game = open(path, 'rb').read()
table = b''.join(bytes((n & 255, n >> 8, x, y, a, b)) for n, x, y, a, b in land)
bad = game.count(table) != 1
print('%s %d squares in the ROM' % ('BAD ' if bad else 'ok  ', len(land)))


def leave(n, x, y, want, k):
    """Into the door at x, y of map n from below, out again."""
    r = 'build/test/v3/pool/doors%d.sfc' % k
    ev = 'fe%02x%02x%02x%sff' % (n & 255, x, y + 1, '80' if n > 255 else '00')
    subprocess.run(['python3', '-I', 'test/patch_event.py', path, r, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], r, 'build/test/v3')
    seen, was = [], None
    for f in range(4200):
        W = e.wram()
        at = (W[0x1700], W[0x1701] << 8 | W[0x1702], W[0x1706] & 63, W[0x1707])
        if f > 1750 and at != was:
            seen.append(at)
            was = at
        inside = f > 1750 and at[1] != n
        if inside and len({s[1] for s in seen}) < 2:
            pass
        if f in (900, 1100):
            e.press('start')
        elif f == 1300:
            e.press('a')
        elif f > 1750:
            maps = [s[1] for i, s in enumerate(seen) if not i or seen[i - 1][1] != s[1]]
            if len(maps) >= 3:                      # back outside: nothing pressed
                break
            e.press('down' if inside else 'up', 1)
        e.run()
    e.run(60)
    W = e.wram()
    at = (W[0x1701] << 8 | W[0x1702], W[0x1706] & 63, W[0x1707])
    good = at == (n,) + want
    print('%s map $%03x, door %d,%d: out at %s, %s expected' % ('ok  ' if good else 'BAD ', n, x, y, at, want))
    return good


moved = {r[:3]: r[3:] for r in land}
for k, (n, x, y) in enumerate(((0x006, 5, 25), (0x14a, 25, 22))):
    bad |= not leave(n, x, y, moved.get((n, x, y), (x, y)), k)
print('->', 'BAD' if bad else 'ok')
sys.exit(bool(bad))
