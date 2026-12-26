"""The way back ($172c, 3 bytes a floor from $172e) when it is full: 64 floors in. The
SNES began again at 0, and the next way out led to a place made of whatever lay before the
list. Here (ex/dash9.asm WayFull9) the second floor is forgotten, the world outside stays.
A scene's map changes put floors on it as doors do: 70 of them, from an almost full one.
Then Teleport must lead to the last floor, Exit to the world.

  python3 test/v3/way_back.py [rom]
"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3']
from retro import Retro, CORES
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
P = 'build/test/v3/pool/way_%d.sfc' % os.getpid()
FLOORS = 62                                     # there before the scene; it adds four

bad = []


def say(ok, what):
    print(('ok   ' if ok else 'BAD  ') + what)
    if not ok:
        bad.append(what)


# from a room of Baron castle, wait, three more rooms
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, P,
                'e70be801fec08c0b00e9ff' + 'fe24' + '0f1000' + 'fe2a' + '081000' + 'fe24' + '0f1200' + 'ff'],
               check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], P, 'build/test/v3')
os.remove(P)
way = lambda: (e.wram()[0x172C], bytes(e.wram()[0x172E:0x17EE]))        # noqa: E731
full = b'\xfb\x26\x9e' + b''.join(bytes((0x24, k, 0x10)) for k in range(1, FLOORS))
put, before = False, None
for f in range(6000):
    if f in (700, 800, 900):
        e.press('start' if f < 900 else 'a', 3)
    e.run()
    W = e.wram()
    if not put and f > 950 and W[0x1700] == 3 and W[0x1702] == 0xC0:
        e.run(60)
        e.poke(0x172C, bytes((3 * FLOORS, 0)) + full)
        put, before = True, (e.wram()[0x17EE:0x1800])
    if put and W[0x1702] == 0x24 and W[0x1707] == 0x12 and not W[0xB1 + 0x600]:
        break
e.run(200)
n, w = way()
rows = [w[k:k + 3] for k in range(0, n, 3)]
say(put and n == 0xBD, 'the list holds %d floors' % len(rows))
say(rows[:1] == [full[:3]], 'the world outside is still the first')
say(rows[1:2] == [full[9:12]] or rows[1:2] == [full[6:9]], 'the oldest floors after it are gone: %s' % (rows[1].hex() if len(rows) > 1 else ''))
say([r[0] for r in rows[-3:]] == [0xC0, 0x24, 0x2A], 'the last three: %s' % ' '.join(r.hex() for r in rows[-3:]))
say(bytes(e.wram()[0x17EE:0x1800]) == bytes(before or b''), 'nothing past the list is touched')


def spell(k):
    """the menu's: 3 Teleport, 4 Exit"""
    e.press('x', 4)
    e.run(90)
    e.poke(0x1A03, bytes((k,)))
    e.press('b', 4)
    e.run(4)
    e.poke(0x1A03, bytes((k,)))
    for _ in range(1500 if k == 4 else 300):
        e.run()
        if e.wram()[0x1700] == 0:
            break
    W = e.wram()
    return W[0x1700], W[0x1702], W[0x1706], W[0x1707]


last = rows[-1] if rows else b'\0\0\0'
got = spell(3)
say(got[0] == 3 and got[1:] == (last[0], last[1] & 0x3F, last[2]), 'Teleport: to %02x %d,%d' % got[1:])
e.run(120)
got = spell(4)
say((got[0], got[2], got[3]) == (0, 0x26, 0x9E), 'Exit: to world %d %d,%d' % (got[0], got[2], got[3]))
print('-> ' + ('%d BAD' % len(bad) if bad else 'ok'))
