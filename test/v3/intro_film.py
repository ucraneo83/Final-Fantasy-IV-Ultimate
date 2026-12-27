"""Advance's opening film at power-on (ex/intro9.asm, tools/gba_intro.py), against Advance itself:
at some moments of its scenes and pages the 240 x 160 pixels both show are the same (but for the
torches' and the clouds' own time); a button ends it, the title comes; the title left alone for
half a minute plays it again, and after its end the title is there; the memory it used is clear. The
crystal's glint and the falling chime are Advance's own sounds: their samples are whole in the sound memory
when they start, and they do play. The horizon of the text's pages stays as it is in every frame, those that
come late too (until w67 its first lines went dark for a frame, 10 times: the user's play test).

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
CLOCK, PART, PAGE = 0x16016, 0x1601A, 0x16030
GLINT, CHIME = 0x5F, 0x5E                # their samples (tools/gba_music.py)
SOUND = {502: GLINT, 6616: CHIME, 10441: GLINT}
PROGRAM = bytes.fromhex('20c0cdcfbde8005dafc8e0d0fb')   # the sound program's start, at $0800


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


def heard(e, sample):
    """the sample is whole, both effect channels play it"""
    p = OUT + '/intro_film_%d.state' % os.getpid()
    e.save_state(p)
    d = open(p, 'rb').read()
    os.remove(p)
    i = d.find(PROGRAM) - 0x800
    ram = d[i:i + 0x10000]
    at = int.from_bytes(ram[0x1E00 + 4 * sample:][:2], 'little')
    want = open('build/u/filmsnd9.bin', 'rb').read()
    n = 0xB300 - at
    return want.find(ram[at:at + n]) in (0, len(want) - n) and ram[0x2DD] == ram[0x2DF] == sample and ram[0x78] & 0xC0 == 0xC0


def ours():
    e, out = Retro(CORES['.sfc'], ROM, OUT), {}
    e.skip_film = False
    clock = lambda: e.wram()[CLOCK] | e.wram()[CLOCK + 1] << 8      # noqa: E731
    f, sound, line, dark = 0, {}, [], []
    while (len(out) < len(MOMENTS) or len(sound) < len(SOUND)) and f < 11500:
        e.run()
        f += 1
        if e.wram()[PAGE] == 1 and 100 < clock() < 10560:   # its lines a frame before, now, after: there and back
            w, h, p = e.rgb()
            row = np.frombuffer(bytes(p), np.uint8).reshape(h, w, 3)[[60, 108, 109]].max(-1).mean(1)
            line = line[-2:] + [(clock(), row)]
            if len(line) == 3:
                (_, a), (c, b), (_, d) = line
                if any(min(a[k], d[k]) - b[k] > 10 for k in (1, 2)) and min(a[0], d[0]) - b[0] < 5:
                    dark.append(c)
        else:
            line = []
        for c, s in SOUND.items():
            if c + 6 <= clock() < c + 12 and c not in sound:
                sound[c] = heard(e, s)
        if clock() in MOMENTS and clock() not in out:
            c = clock()
            e.run()
            out[c] = picture(e)
    for f in range(1500):               # .. to its end by itself
        e.run()
    clear = not any(e.wram()[0x16000:0x16720])
    return out, clear, picture(e), sound, dark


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
    with ProcessPoolExecutor(int(os.environ.get('FF4_JOBS', 3))) as ex:
        a, b, c = ex.submit(advance), ex.submit(ours), ex.submit(again)
        A, (B, clear, last, sound, dark), (title, first, wait, film, back) = a.result(), b.result(), c.result()
    for m, most in MOMENTS.items():
        if m not in B:
            ok(False, 'at %d: not reached' % m)
            continue
        q = B[m][32:192, 8:248]
        d = min(float((np.abs(q - A[k]).max(-1) > 24).mean() * 100) for k in range(m - 3, m + 4))
        ok(d <= most, 'at %d: %.2f %% of the pixels differ' % (m, d))
    for c, s in SOUND.items():
        ok(sound.get(c), 'at %d: %s' % (c, 'the glint' if s == GLINT else 'the chime'))
    ok(not dark, 'the horizon: no dark line' if not dark else 'the horizon goes dark for a frame at %s' % dark)
    ok(clear, 'over: its memory is clear')
    ok(title.any() and not first, 'a button: the title')
    ok(1500 < wait < 2590, 'the title alone: the film after %d frames' % wait)
    ok((film[40] == film[40][0]).all() and film[150].std() > 0, '.. from its first page')
    ok((back == title).all(), 'a button: the title as before')
    ok(((last.max(-1) > 0) != (title.max(-1) > 0)).mean() < 0.01, 'after its end: the title, in its place')
    if '--shots' in sys.argv:
        from PIL import Image
        Image.fromarray(np.concatenate([film, back, last], 1).astype(np.uint8)).save(OUT + '/intro_film.png')
    print('-> ' + ('%d BAD' % bad if bad else 'ok'))
