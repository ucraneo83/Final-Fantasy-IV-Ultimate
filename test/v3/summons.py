"""The summons with Advance's shows (ex/eff9.asm SumFx9): one of the party calls each of
them on the monster of battle 717, twice. The show's pictures must be seen while the
figure stands there, the field be as before after it, the party be back, the last object
tile ($1FF: empty places of the party are drawn with it) be empty, and the next turn come.
The figure's tiles and colours are Advance's (tools/gba_lunar.py; the SNES's until w73).
The party's other attacks ($40-$4C): Advance's sounds, when it plays them.

  python3 test/v3/summons.py [attack ..] [-j N]      (hexadecimal, 40-5D)
"""
import contextlib
import io
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
sys.path[:0] = ['test', 'test/v3', 'tools']
import effects
import trial_story as ts
from retro import Retro, CORES
JS = json.load(open('tools/gba_effects.json'))
V = 0x1CD80
SPELL = {0x4D + k: 0x31 + k for k in range(14)}         # (Asura's three are one spell)
SPELL[0x5D] = 0x3F
NINJA = (0x40, 0x43, 0x45, 0x46, 0x47, 0x48, 0x4B, 0x4C)
SPELL.update({n: n for n in NINJA})


def want(n):
    e = JS.get('%02x' % n)
    e = JS[e] if isinstance(e, str) else e
    if not e:
        return 0
    e = e.get('mon', e)
    return len({k for k, _ in e['time']})


@lru_cache(None)
def figures():
    """per summon: Advance's tiles in the SNES's order, its 16 colours"""
    import gba_ai
    import gba_lunar
    import gba_monsters as gm
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    gba_ai.load(g)
    with contextlib.redirect_stdout(io.StringIO()):
        out = gba_lunar.convert(g)[len(gba_lunar.LUNAR):]
    return {s: (b''.join(gm.snes_4bpp(t) for t in ts), b''.join(c.to_bytes(2, 'little') for c in pal[1:])) for s, ts, pal, _, _ in out}


def one(n):
    p = 'build/test/v3/pool/sum_%d.sfc' % os.getpid()
    open(p + '0', 'wb').write(effects.rom_with(0xE1, False))
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', p + '0', p, 'e70be801fdbde714e710e711fec08c0b00fdf0eccdff'],
                   check=True, stdout=subprocess.DEVNULL)
    e, sp = Retro(CORES['.sfc'], p, 'build/test/v3'), SPELL[n]
    for f in range(1700):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if f > 880 and f % 4 == 0:
            ts.fix(e)
        if f > 880 and f % 10 == 0:
            for k in range(5):
                e.poke(0x1003 + 0x40 * k, bytes(4))
                e.poke(0x100F + 0x40 * k, b'\x60' * 10)
        W = e.wram()
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == 717 and W[0x2007] | W[0x2008]:
            break
    heard, first = [], None
    art = 0                                                  # 1: its tiles, 2: its colours seen
    pics, before, done, stood, was, end, tile, back = set(), None, 0, 0, False, 0, True, 0
    for f in range(1, 4200):
        W = e.wram()
        q = W[0x1822]
        e.poke(0x3302 + 0x1C * q + 4, bytes((0, 4)))
        e.poke(0x2C7A + 0x120 * q + 0xC0, bytes((0, sp)))
        if f % 24 == 0 and W[0x1823]:
            e.press(('down' if W[0x60] != 1 else 'a') if W[0x1823] == 1 else 'a', 2)
        else:
            e.run()
        W = e.wram()
        for k in range(5):
            b = 0x2050 + 0x80 * k
            # (on the monster; Asura's gift is the party's, on a monster Advance shows none)
            who = b'\0\x40' if n == 0x5A else b'\x80\0'
            if W[b + 1] == 2 and W[b + 2] == sp and bytes(W[b + 3:b + 5]) != who:
                e.poke(b + 3, who)
            if f % 8 == 0:
                e.poke(0x200B + 0x80 * k, (999).to_bytes(2, 'little') * 2)
        if f % 8 == 0:
            e.poke(0x2287, (60000).to_bytes(2, 'little'))
        on = W[0x34C2] & 0x80 == 0 and W[0x33C3] == 0x02 and W[0x33C2] == 0xF8 and W[0x33C4] == 0xC4
        if n in NINJA and not W[V + 0x80]:
            now, busy = W[V + 0x83] | W[V + 0x84] << 8, W[V + 0x0C] not in (0, 255)
            if busy and now == effects.SNDTAB[n] + 2 * len(heard) + 2:
                heard.append((f, W[0xF413]))
            if busy and W[V + 9] < 254 and first is None:
                first = f
            if first and not busy and f > first + 8:
                break
        figure = W[0xF320] not in (0, 0xFF)
        if before is None and W[0x1823] == 1:
            before = bytes(W[0xED70:0xEDB0])
        if on and figure:
            stood += 1
            for k in ((0x0D, 0x0E, 0x0F) if n == 0x5A else (n - 0x4D,)):
                tiles, pal = figures()[k]
                art |= (bytes(W[0xDBE6:0xDBE6 + len(tiles)]) == tiles) | (bytes(W[0xEED2:0xEEF0]) == pal) << 1
        if on and W[V + 0x80] and W[V + 9] < 254:
            pics.add(W[V + 9])
        if was and not on:
            done += 1
        was = on
        if done == 2:
            end += 1
            if end == 100:
                back = sum(W[0x301 + 4 * i] < 0x90 for i in range(88, 128))
                tile = any(bytes(e.vram())[2 * 0x1FF0:2 * 0x2000])
                break
    os.remove(p)
    os.remove(p + '0')
    if n in NINJA:
        due = effects.SOUNDS['%02x' % n]
        got = [(f - (first or 0), i) for f, i in heard]
        return n, [i for _, i in got] == [i for _, i in due] and all(abs(a - b) <= 7 for (a, _), (b, _) in zip(got, due)), \
            'sounds %s, Advance %s' % (got, due)
    W, need = e.wram(), min(want(k) for k in (0x5A, 0x5B, 0x5C)) if n == 0x5A else want(n)
    if done == 1 and W[0x2283] & 0xC0:                  # (it is stone: the battle is won)
        done, back, tile = 2, 40, False
    same = bytes(W[0xED70:0xEDB0]) == before
    ok = done == 2 and art == 3 and same and not tile and back >= 6 and (stood > 60 or n == 0x58) and len(pics) >= need * 0.6
    return n, ok, '%d times, tiles and colours as Advance: %s, %d of %d pictures, the figure %d frames, %d sprites of the party, %s%s' % (
        done, art == 3, len(pics), need, stood, back, 'the field as before' if same else 'THE FIELD IS OTHER', ', TILE 1FF' if tile else '')


if __name__ == '__main__':
    args = sys.argv[1:]
    jobs = int(args.pop(args.index('-j') + 1)) if '-j' in args else 5
    ids = [int(a, 16) for a in args if a != '-j']
    bad = []
    with ProcessPoolExecutor(jobs) as ex:
        for n, ok, note in ex.map(one, ids or sorted(SPELL)):
            if not ok or ids:
                print('%s %02x: %s' % ('ok  ' if ok else 'FAIL', n, note), flush=True)
            bad += [] if ok else ['%02x' % n]
    print('summons: %d, wrong: %s -> %s' % (len(ids or SPELL), bad, 'FAILED' if bad else 'ok'))
