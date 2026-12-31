"""A spell the party's Reflect throws back onto a monster: he reacts as when it is cast on
him (battle/retal.asm DoRetal, battle/attack.asm AddRetal). As on Advance; on the SNES
only those it was cast on did, so a boss kept his form. Three fights of the story: one
who answers any magic ($af), one who answers fire ($e9), Milon Z., who counts the hits ($df).
Fire is cast on an ally with Reflect, then straight, then nothing is done: no answer then.

  python3 test/v3/reflect_react.py [rom]
"""
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import trial_story as ts
from retro import Retro, CORES
ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
FIRE = 0x1D


def one(a):
    """(the dice may throw every one of them onto $af's third, who has no answer: then once more
    with other dice; seen in w74)"""
    for turn in range(4):
        r = fight(a, 37 * turn)
        if r[2] or r[1] != 'back' or not r[3].startswith('0 fires, thrown back') or ' 0 frames' in r[3]:
            break
    return r


def fight(a, dice):
    b, kind = a
    p = 'build/test/v3/pool/react_%d.sfc' % os.getpid()
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, p, 'e70be801fdbde714e710e711fec08c0b00ec%02xff' % b],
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
                e.poke(0x1003 + 0x40 * k, bytes(4))
                e.poke(0x100F + 0x40 * k, b'\x60' * 10)
    t = bytes(e.wram()[0x1900:0x1A00])
    e.poke(0x1900, t[dice:] + t[:dice])
    hits, answers, thrown, acting, fell = 0, 0, 0, False, True
    # (nobody is brought back to life here: only the game can do that)
    for f in range(1, 2500):
        W = e.wram()
        q = W[0x1822]
        e.poke(0x3302 + 0x1C * q + 4, bytes((0, 4)))
        e.poke(0x2C7A + 0x120 * q + 0xC0, bytes((0, FIRE)))
        if kind != 'none' and f % 24 == 0 and W[0x1823]:
            e.press(('down' if W[0x60] != 1 else 'a') if W[0x1823] == 1 else 'a', 2)
        else:
            e.run()
        W = e.wram()
        for k in range(5):
            m = 0x2000 + 0x80 * k
            e.poke(m + 6, bytes([W[m + 6] | 0x20]) if kind == 'back' else bytes([W[m + 6] & 0xDF]))
            if W[m + 0x51] == 2 and W[m + 0x52] == FIRE:
                e.poke(m + 0x53, b'\0\x40' if kind == 'back' else b'\x80\0')
            if f % 8 == 0:
                e.poke(m + 0x0B, (999).to_bytes(2, 'little') * 2)
                if W[m + 9] | W[m + 10]:
                    e.poke(m + 7, (9999).to_bytes(2, 'little') * 2)
        if f % 8 == 0:
            for k in range(3):                      # (all that are there stay)
                m = 0x2280 + 0x80 * k
                if W[m + 7] | W[m + 8]:
                    e.poke(m + 7, (60000).to_bytes(2, 'little'))
        fire = W[0x33C2] == 0xF8 and FIRE in W[0x33C4:0x33C6] and W[0xCD] < 0x80
        now = (fire, W[0x33C2] != 0xFF and W[0x38B3] == 1)
        if now[0] and not now[1] and acting != 'fire' and f < 2000:
            hits += kind != 'back'
            acting, fell = 'fire', False
        elif acting == 'fire' and kind == 'back' and not fell and \
                any(W[0x3523] & 0x80 >> k and W[0x38AA + k] for k in range(8)):
            fell = True                         # (thrown onto one who has an answer: it falls on
            hits += 1                           # any of them, and $af's third has none)
        elif now[1] and acting != 'answer':
            answers += 1
            acting = 'answer'
        elif W[0x33C2] == 0xFF:
            acting = False
        thrown += W[0x3523] != 0 and fire
    os.remove(p)
    if kind == 'none':
        ok = not answers
    else:
        ok = hits and answers >= hits and bool(thrown) == (kind == 'back')
    return b, kind, bool(ok), '%d fires, thrown back %d frames, %d answers' % (hits, thrown, answers)


if __name__ == '__main__':
    bad = 0
    with ProcessPoolExecutor(4) as ex:
        for b, k, ok, note in ex.map(one, [(b, k) for b in (0xAF, 0xE9, 0xDF) for k in ('back', 'straight', 'none')]):
            print('%s $%02x %s: %s' % ('ok  ' if ok else 'FAIL', b, k, note), flush=True)
            bad += not ok
    print('-> ' + ('%d BAD' % bad if bad else 'ok'))
