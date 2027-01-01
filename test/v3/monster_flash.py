"""A monster about to act, and one that dies, as on Advance (ex/flash9.asm; filmed there 2026-12-31): before it acts
it keeps its colours and its outline (colour 1) turns to the opposite, twice, 7 frames on and 7 off; one that dies
takes Advance's purples, which stay as they are until it is gone. Until w76: the SNES's black figure, 4 and 4; and
purples for 8 colours only, the other 8 a magic's blues, going dark (seen by the user). Battle 1 (one palette a
monster, two of a kind: only the one that acts) and 513 (a boss with several).
Run from the repo root: python3 -I test/v3/monster_flash.py [rom]
"""
import struct
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
from retro import Retro, CORES  # noqa: E402

ROM = open(sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'rb').read()
AT = ROM.find(bytes.fromhex('fa2ce91cfd00fec08c0b00'))
PURPLE = struct.pack('<16H', *(c * 0x401 for c in (0, 8, 10, 10, 12, 12, 14, 14, 16, 16, 18, 18, 20, 20, 22, 24)))
bad = []


def ok(c, t):
    print('ok  ' if c else 'BAD ', t, flush=True)
    if not c:
        bad.append(t)


def battle(n, dies):
    s = bytes.fromhex('e70be801fdbde714e710e711fec08c0b00') + (b'\xfd\xf0' if n > 255 else b'') + bytes([0xEC, n & 255, 0xFF])
    r = bytearray(ROM)
    r[AT:AT + len(s)] = s
    p = 'build/test/v3/pool/mfl_%d.sfc' % n
    open(p, 'wb').write(r)
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
    on, own, death, was = [], None, [], None
    for f in range(4200):
        if f in (700, 900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
            continue
        if dies and f > 1900 and f % 24 == 0:
            e.press('a', 2)
        else:
            e.run()
        if f < 1500:
            continue
        W = e.wram()
        if f % 10 == 0:
            for a in range(0x2000, 0x2680, 0x80):
                if W[a + 7] | W[a + 8] and (a < 0x2280 or dies):
                    e.poke(a + 7, b'\x0f\x27' if a < 0x2280 else b'\x01\x00')
        pals = [bytes(W[0xED50 + 32 * k:0xED70 + 32 * k]) for k in range(8)]
        if f == 1700:
            own = pals
        if own and not death and len(on) < 800:
            other = W[0x7613 + 160] and pals[7]                 # the other screen: in palette 7
            on.append(other or [k for k in range(3, 7) if pals[k] != own[k]])
        if pals[7][:4] == PURPLE[:4] or (death and len(death) < 30):
            death.append(pals[7])
            if len(death) >= 30:
                break
        if not dies and len(on) >= 800:
            break
    return own, on, death


def opposite(a, b):
    return a[:2] == b[:2] and a[4:] == b[4:] and struct.unpack('<H', a[2:4])[0] == struct.unpack('<H', b[2:4])[0] ^ 0x7FFF


def runs(on):
    out = []
    for v in on:
        if out and out[-1][0] == bool(v):
            out[-1][1] += 1
        else:
            out.append([bool(v), 1])
    return out


def twice(on):
    """two flashes in a row, 7 frames each, 7 between (a frame now and then takes longer)"""
    r = runs(on)
    return any(r[i][0] and r[i + 2][0] and all(6 <= r[i + j][1] <= 10 for j in range(3)) for i in range(len(r) - 2))


own, on, _ = battle(1, False)
lit = [v for v in on if isinstance(v, bytes)]
ok(len(lit) > 12 and all(any(any(own[k][4:]) and opposite(v, own[k]) for k in range(3, 7)) for v in lit), 'battle 1: its own colours, the outline turned (%d frames)' % len(lit))
ok(twice(on) and not any(isinstance(v, list) and v for v in on), 'twice, 7 on, 7 off; the other one of its kind does not')
death = battle(1, True)[2]
ok(len(death) >= 30 and set(death) == {PURPLE}, "it dies in Advance's purples, all the time (%d frames)" % len(death))
own, on, _ = battle(513, False)
several = [v if isinstance(v, list) else [] for v in on]
ok(twice(several) and all(len(v) > 1 for v in several if v), 'a boss with several palettes: %s, twice' % [v for v in several if v][:1])
ok(len(on) > 150 and not several[150], 'and they are its own again')
print('-> %s' % ('%d BAD' % len(bad) if bad else 'ok'))
sys.exit(bool(bad))
