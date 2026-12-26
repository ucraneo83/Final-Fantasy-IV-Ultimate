"""Advance's opening film at power-on (ex/intro9.asm, tools/gba_intro.py), against Advance itself:
at some moments of its scenes and pages the 240 x 160 pixels both show are the same (but for the
torches' and the clouds' own time); a button ends it, the title comes; the title left alone for
half a minute plays it again, and after its end the title is there; the memory it used is clear.

  python3 test/v3/intro_film.py [--shots]
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, 'test')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM, OUT = 'rom/ff4u.sfc', 'build/test/v3'
START = 995                             # Advance's frame of the film's first (A at 600)
MOMENTS = {705: 1, 1285: 12, 1805: 1, 2505: 1, 2905: 1, 3805: 1, 4205: 1, 5105: 1, 5705: 1, 6655: 1,
           7305: 1, 7955: 1, 8955: 1, 10055: 1}         # clock: per cent that may differ
CLOCK, PART = 0x16016, 0x1601A


def picture(e):
    w, h, p = e.rgb()
    return np.frombuffer(bytes(p), np.uint8).reshape(h, w, 3).astype(int)


def advance():
    e, out = Retro(CORES['.gba'], 'vanilla_gba/ff4a.gba', OUT), {}
    want = {m + d for m in MOMENTS for d in range(-3, 4)}
    for f in range(START + max(want) + 1):
        if f == 600:
            e.press('a', 4)
        e.run()
        if f - START in want:
            out[f - START] = picture(e)
    return out


def ours():
    e, out = Retro(CORES['.sfc'], ROM, OUT), {}
    e.skip_film = False
    clock = lambda: e.wram()[CLOCK] | e.wram()[CLOCK + 1] << 8      # noqa: E731
    f = 0
    while len(out) < len(MOMENTS) and f < 11500:
        e.run()
        f += 1
        if clock() in MOMENTS and clock() not in out:
            c = clock()
            e.run()
            out[c] = picture(e)
    for f in range(1500):               # .. to its end by itself
        e.run()
    clear = not any(e.wram()[0x16000:0x16720])
    return out, clear, picture(e)


def again():
    """skipped, then the title alone"""
    e = Retro(CORES['.sfc'], ROM, OUT)
    e.run(900)
    title = picture(e)
    first = bool(e.wram()[0x16010])
    for f in range(2600):
        e.run()
        if e.wram()[0x16010]:           # (the NMI it keeps)
            break
    e.run(300)
    film = picture(e)
    e.press('b', 3)
    e.run(700)
    for k in range(300):
        if (picture(e) == title).all():
            break
        e.run()
    return title, first, f, film, picture(e)


if __name__ == '__main__':
    bad = 0

    def ok(c, t):
        global bad
        bad += not c
        print('ok  ' if c else 'BAD ', t, flush=True)
    with ProcessPoolExecutor(3) as ex:
        a, b, c = ex.submit(advance), ex.submit(ours), ex.submit(again)
        A, (B, clear, last), (title, first, wait, film, back) = a.result(), b.result(), c.result()
    for m, most in MOMENTS.items():
        if m not in B:
            ok(False, 'at %d: not reached' % m)
            continue
        q = B[m][32:192, 8:248]
        d = min(float((np.abs(q - A[k]).max(-1) > 24).mean() * 100) for k in range(m - 3, m + 4))
        ok(d <= most, 'at %d: %.2f %% of the pixels differ' % (m, d))
    ok(clear, 'over: its memory is clear')
    ok(title.any() and not first, 'a button: the title')
    ok(1500 < wait < 2590, 'the title alone: the film after %d frames' % wait)
    ok((film[40] == film[40][0]).all() and film[150].std() > 0, '.. from its first page')
    ok((back == title).all(), 'a button: the title as before')
    ok(np.abs(last - title).max(-1).astype(bool).mean() < 0.05, 'after its end: the title')
    if '--shots' in sys.argv:
        from PIL import Image
        Image.fromarray(np.concatenate([film, back, last], 1).astype(np.uint8)).save(OUT + '/intro_film.png')
    print('-> ' + ('%d BAD' % bad if bad else 'ok'))
