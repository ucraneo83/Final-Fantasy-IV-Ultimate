"""Advance's weapons (ex/eff9.asm Hit9*, tools/gba_hits.json): every weapon of the game,
in the right hand and in the left (bows with arrows), strikes the monster of battle 717
three times. Its colours and its sound must be Advance's, its hit must run through its pictures if
Advance drew it anew, and the next turn must come with no sprite left behind.

  python3 test/v3/hits.py [item ..] [-j N]       (hexadecimal, ours: Advance's + $10 from $FC on)
"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import effects
import trial_story as ts
from retro import Retro, CORES
JS = json.load(open('tools/gba_hits.json'))
OF = {int(k, 16) + 16 * (int(k, 16) >= 0xFC): v for k, v in JS['of'].items()}
SND = {int(k, 16) + 16 * (int(k, 16) >= 0xFC): set(v) for k, v in json.load(open('tools/gba_hit_sounds.json')).items()}
BLOWS = {0, 7, 8, 0x0B, 0x25, 0x2C, 0x77, 0x78, 0x79, 0x7C}
PIC, ON, ANY = 0x1CD89, 0x1CDFC, 0x1CDFE


def tables():
    t = open('build/u/eff9.asm').read()
    num = lambda s: [int(v, 16) for v in re.findall(r'\$([0-9a-f]+)', s)]     # noqa: E731
    cut = lambda a, b: t[t.index(a + ':') + len(a) + 1:t.index(b + ':')]      # noqa: E731
    of = num(cut('Hit9Of', 'Hit9Ptrs'))
    pal = num(cut('Hit9Pal', 'Eff9Tint'))
    return of, pal


def one(a):
    item, hand = a
    of, pal = tables()
    p = 'build/test/v3/pool/hit_%d.sfc' % os.getpid()
    open(p + '0', 'wb').write(effects.rom_with(0xE1, False))
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', p + '0', p, 'e70be801fdbde714e710e711fec08c0b00fdf0eccdff'],
                   check=True, stdout=subprocess.DEVNULL)
    bow, arrow = item in range(0x4D, 0x54) or item == 0x135, item in range(0x54, 0x60) or item == 0x136
    q = [item & 255, (40 if arrow else 1) | (item >> 8) << 7]
    other = [0x54, 40] if bow else [0x4D, 1] if arrow else [0, 0]
    both = q + other if hand == 0 else other + q
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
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
                e.poke(0x1010 + 0x40 * k, b'\x40')
                e.poke(0x1015 + 0x40 * k, b'\2')
                e.poke(0x1033 + 0x40 * k, bytes(both))
        W = e.wram()
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == 717 and W[0x2007] | W[0x2008]:
            break
    turns, pics, col, off, tail = 0, set(), set(), None, 0
    was, heard = 0, set()
    drawn = of[4 * item + 2]                     # (one that misses strikes again)
    for n in range(1, 4800):
        e.poke(0xF413, b'\xee')
        if n % 40 == 1:
            e.press('a', 2)
        else:
            e.run()
        W = e.wram()
        if n % 8 == 0:
            for b in range(0x2000, 0x2280, 0x80):
                if W[b + 9] | W[b + 10]:
                    e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
            e.poke(0x2287, (60000).to_bytes(2, 'little'))
        on = W[ON] in (0x5A, 0x5C)              # ($5C: a thrown one's)
        if on and W[PIC] < 254:
            pics.add(W[PIC])
        if was:
            col.add(bytes(W[0xEF32:0xEF40]))
        fighting = W[0x34C2] & 0x80 == 0 and W[0x34C4] & 0x80 and W[0x33C2] != 0xFF
        if fighting and W[0xCD] < 0x80 and W[0xF413] != 0xEE:
            heard.add(W[0xF413])
        if was and not fighting:
            turns += 1
        was = fighting
        if turns and W[0x2283] & 0xC0:              # (the weapon killed it, or made it stone)
            turns, off = 3, 0
            break
        if turns >= 3 and (pics or not drawn):
            tail += 1
            if tail == 60:
                off = sum(W[0x341 + 4 * i] < 0x90 and W[0x342 + 4 * i] >= 0xA0 and W[0x343 + 4 * i] & 0xE == 0xE for i in range(72))
                break
    os.remove(p)
    os.remove(p + '0')
    row = of[4 * item:4 * item + 4]
    want = b''.join(v.to_bytes(2, 'little') for v in pal[8 * row[1] + 1:8 * row[1] + 8])
    h = JS['hits'][row[2] - 1] if row[2] else None
    need = len({t for t in h['time'] if h['pics'][t]}) if h else 0
    ok = turns >= 3 and off == 0 and want in col and (len(pics) >= need - 2 and pics if h else not pics)
    due = SND.get(item)
    if due and not (due <= heard and not heard & BLOWS - due):
        return item, hand, False, 'sounds %s, Advance %s' % (sorted(heard), sorted(due))
    return item, hand, bool(ok), '%d turns, %d of %d pictures, %s sprites left, %s' % (
        turns, len(pics), need, off, 'its colours' if want in col else 'OTHER COLOURS')


if __name__ == '__main__':
    args = sys.argv[1:]
    jobs = int(args.pop(args.index('-j') + 1)) if '-j' in args else 6
    ids = [int(a, 16) for a in args if a != '-j']
    todo = [n for n in (ids or sorted(OF)) if n in OF]
    bad = []
    with ProcessPoolExecutor(jobs) as ex:
        for n, h, ok, note in ex.map(one, [(n, h) for n in todo for h in ((0, 1) if ids or n % 4 == 0 else (0,))]):
            if not ok or ids:
                print('%s %03x %s: %s' % ('ok  ' if ok else 'FAIL', n, ('right', 'left')[h], note), flush=True)
            bad += [] if ok else ['%x' % n]
    print('hits: %d weapons, %d hits, wrong: %s -> %s' % (len(todo), len(JS['hits']), bad, 'FAILED' if bad else 'ok'))
