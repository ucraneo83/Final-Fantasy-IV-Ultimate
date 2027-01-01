"""Advance's battle effects (ex/eff9.asm, docs/notes/gba_effects.md): the monster of
battle 717 uses an attack on one of the party, then on himself. Each must run through
its pictures and its sound, show sprites, end, and leave the scenery's colours as they
were and no sprite behind.

  python3 test/v3/effects.py [attack ..] [-j N]      (hexadecimal; all without)
"""
import json
import os
import re
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import trial_story as ts
from retro import Retro, CORES, pool
JS = json.load(open('tools/gba_effects.json'))
SOUNDS = json.load(open('tools/gba_effect_sounds.json'))
SNDTAB = [int(v) for v in re.findall(r'\.word\s+(\d+)', open('build/u/eff9.asm').read().split('Eff9SndTab:')[1].split('Eff9Snd:')[0])]
V = 0x1CD80                                     # ex/eff9.asm E9_REC


def table():
    """which attacks are Advance's in this ROM"""
    rows = re.findall(r'\.faraddr (.*)', open('build/u/eff9.asm').read())[:193]
    return [n for n, r in enumerate(rows) if not r.startswith('0,')]


def rom_with(attack, on_self):
    t = open('build/u/ai9.asm').read()
    q = re.match(r'AIAction9:\n((?:\s+\.byte[^\n]*\n)+)', t[t.index('AIAction9:'):])
    old = bytes(int(v, 16) for v in re.findall(r'\$(\w\w)', q[1]))
    rom = bytearray(open('rom/ff4u.sfc', 'rb').read())
    at = rom.find(old)
    assert at > 0 and rom.find(old, at + 1) < 0
    unit, new = bytes((0xF9, 0x16, attack)) if on_self else bytes((attack,)), bytearray()
    for turn in old.split(b'\xff')[:-1]:
        o = bytearray()
        while len(o) + len(unit) <= len(turn):
            o += unit + (b'\xfe' if len(o) + len(unit) < len(turn) else b'')
        while len(o) < len(turn):
            o += b'\xe1' if not o or o[-1] == 0xFE else b'\xfe'
        new += o + b'\xff'
    rom[at:at + len(old)] = new
    return rom


def reflected():
    """the monster has Reflect and uses Fire on himself: the wall, then the fire on one of
    the party; his side and targets are as before afterwards"""
    return one((0x1D, True), True)


# never to be seen in a fight: why
UNSEEN = {}


def one(a, wall=False):
    attack, on_self, bare = (*a, False)[:3]                 # (bare: nobody is proof against anything)
    p = 'build/test/v3/pool/eff_%d.sfc' % os.getpid()
    open(p + '0', 'wb').write(rom_with(attack, on_self))
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', p + '0', p, 'e70be801fdbde714e710e711fec08c0b00fdf0eccdff'],
                   check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], p, 'build/test/v3')
    for f in range(1700):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if f > 880 and f % 4 == 0:
            ts.fix(e)
        if f > 880 and f % 10 == 0:
            for k in range(5):
                e.poke(0x1010 + 0x40 * k, b'\2')
                e.poke(0x1015 + 0x40 * k, b'\2')
        W = e.wram()
        # (any of them: the first place is empty, and until 2027-01-01 the first casts went unseen: some work but once)
        if f > 950 and (W[0x1800] | W[0x1801] << 8) == 717 and any(W[0x2007 + 128 * s] | W[0x2008 + 128 * s] for s in range(5)):
            break
    walls, sides, lists, heard, seen = 0, set(), set(), [], None
    pics, most, before, after, late, calm = set(), 0, None, None, 0, False
    limit = 12000 if bare else 2600                     # (Pig hits once in ten times)
    for n in range(limit + 2000):
        if n >= limit and not pics:                      # (a cast begun late is seen to its end)
            break
        e.run()
        W = e.wram()
        if wall:
            e.poke(0x2286, bytes([W[0x2286] | 0x20]))
            walls += W[V + 0x80] == 0xC1 and W[V + 9] == 0
            sides.add(W[0x34C4] & 0x80)
        if n % 8 == 0:
            for b in range(0x2000, 0x2280, 0x80):
                if W[b + 9] | W[b + 10]:
                    e.poke(b + 7, (9999).to_bytes(2, 'little') * 2)
                    e.poke(b + 3, bytes(4))
                if bare:
                    e.poke(b + 0x22, bytes(2))              # (no magic defence, immune to nothing)
                    e.poke(b + 0x2B, bytes(2))
            if bare:
                e.poke(0x22A2, bytes(2))
                e.poke(0x22AB, bytes(2))
                e.poke(0x22F0, bytes([W[0x22F0] & 0x7F]))    # (no boss)
            e.poke(0x2287, (60000).to_bytes(2, 'little'))
        bg, pic = bytes(W[0xED70:0xEDB0]), W[V + 9]     # (E9_PIC: $ff before and after)
        busy = W[V + 0x0C] not in (0, 255)              # (E9_LLEFT: the scenery's list runs)
        if not busy and not pics:
            before, calm = bg, True
        if busy and not pics and not W[0x34C2] & 0x80:  # (the monster's missed, one of the party casts something:
            calm = False                                #  not that one either)
        if not calm:                                    # (the first cast is under way: the next)
            continue
        now = W[V + 0x83] | W[V + 0x84] << 8            # (E9_SNDP: one more sound was sent)
        if busy and now == SNDTAB[attack] + 2 * len(heard) + 2:
            heard.append((n, W[0xF413]))
        if busy and pic < 254 and seen is None and W[V + 0x80] != 0xC1:     # (not the wall)
            seen = n
        if busy and pic != 255:
            pics.add(pic)
            lists.add(tuple(bytes(W[k:k + 4]) for k in range(0x340, 0x460, 4) if W[k + 1] < 0x90))
            most = max(most, sum(W[0x341 + 4 * i] < 0x90 for i in range(72)))
        if pics and not busy:
            late += 1
            if late == 30:
                after = bg
                break
        else:
            late = 0
    os.remove(p)
    os.remove(p + '0')
    q = JS['%02x' % attack]
    q = JS[q] if isinstance(q, str) else q
    want = len({k for k, _ in q['time']})
    if not pics and not wall:
        return attack, on_self, None, 'has no effect here'
    # (more sprite lists than pictures: one was cut by the nmi)
    torn = max(0, len(lists) - len(pics) - 2)
    ok = after is not None and after == before and len(pics) >= min(want, 3) and most > 0 and not torn
    # Advance's sounds, when it plays them
    due = SOUNDS.get('%02x' % attack, [])
    sound = [i for _, i in heard] == [i for _, i in due] and all(abs(n - (seen or 0) - t) <= 7 for (n, _), (t, _) in zip(heard, due))
    if not wall and not sound:
        return attack, on_self, False, 'sounds %s, Advance %s' % ([(n - (seen or 0), i) for n, i in heard], due)
    if wall:
        ok = bool(ok) and 30 < walls < 60 and sides == {0, 0x80}
        return attack, on_self, ok, 'the wall %d frames, %s' % (walls, sorted(sides))
    return attack, on_self, ok, '%d of %d pictures, %d torn, %d sprites at most, %s' % (
        len(pics), want, torn, most, 'the scenery as before' if after == before else 'THE SCENERY IS NOT AS BEFORE' if after else 'NO END')


if __name__ == '__main__':
    args = sys.argv[1:]
    jobs = int(args.pop(args.index('-j') + 1)) if '-j' in args else 6
    ids = [int(a, 16) for a in args if a != '-j']
    have = table()
    # (31-5E in a monster's script are the spells 01-2E on everybody)
    todo = [n for n in (ids or have) if n in have and not 0x31 <= n < 0x5F and n < 0xA9 and n != 0xC1]
    bad, never = [], []
    if not ids:
        _, _, ok, note = reflected()
        print('%s reflected: %s' % ('ok  ' if ok else 'FAIL', note), flush=True)
        bad += [] if ok else ['reflect']
    with pool(jobs) as ex:
        for n, s, ok, note in ex.imap(one, [(n, s) for n in todo for s in (False, True)]):
            if ok is None:
                never.append(n)
                continue
            if not ok or ids:
                print('%s %02x %s: %s' % ('ok  ' if ok else 'FAIL', n, 'on himself' if s else 'on the party', note), flush=True)
            bad += [] if ok else ['%02x' % n]
        # (those that missed, until 2027-01-01 let pass: at people without any defence)
        again = sorted({n for n in never if never.count(n) == 2})
        never = []
        for n, s, ok, note in ex.imap(one, [(n, s, True) for n in again for s in (False, True)]):
            if ok is None:
                never.append(n)
                continue
            print('%s %02x %s, without defence: %s' % ('ok  ' if ok else 'FAIL', n, 'on himself' if s else 'on the party', note), flush=True)
            bad += [] if ok else ['%02x' % n]
    never = sorted({'%02x' % n for n in never if never.count(n) == 2})
    for n in [n for n in never if n in UNSEEN]:
        print('ok   %s not shown: %s' % (n, UNSEEN[n]), flush=True)
    never = [n for n in never if n not in UNSEEN]
    print('effects: %d of %d attacks, %d played, not shown (they miss): %s, wrong: %s -> %s' % (
        len(have), len(JS), len(todo), ' '.join(never), bad, 'FAILED' if bad or never else 'ok'))
