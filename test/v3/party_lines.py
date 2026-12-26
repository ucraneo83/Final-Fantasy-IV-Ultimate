"""party_lines.py [--pics FILE]: the lines Advance picks by who is in the party
(tools/gba_cast.py party_lines): each dialogue shown with the one it asks for
and without; the two must differ, and neither may be empty. So the last scenes'
(LINES there: scripts 536-539), all their pages: Kain, Rosa, Rydia, Edge with
Cecil, or Edward, Yang, Palom, Porom."""
import json, os, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ['test', 'test/v3', 'tools']
import gba_cast
import gba_text
import trial_story as ts
import walk
from retro import Retro, CORES
CHAR = {5: 0x11, 11: 0x0E}


def cases():
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    m = json.load(open('tools/dlg_map.json'))
    names = {'%s:%s' % (b, k): v for b in ('e1', 'e2') for k, v in m[b].items()}
    names.update(('map:%s:%s' % (i, k), v) for i, e in m['map'].items() for k, v in e.items())
    said = gba_text.strings(g)
    words = lambda ts: [gba_text.decode(g, said[t], gba_text.load_table(g)) for t in ts]  # noqa: E731
    return {k: v for k, v in gba_cast.party_lines(g, names).items()
            if len({str(words(ts_)) for _, ts_ in v}) == len(v)}       # (Baron's king: twice the same)


def shot(a):
    """The party's classes put in memory, the dialogue by an event -> its picture."""
    key, n, classes = a
    last = key in gba_cast.LINES
    kind, *w = key.split(':')
    mp, cmd = 14, ''
    if kind == 'map':
        mp, cmd = int(w[0]), 'ef%02x' % int(w[1])
    elif kind == 'e1':
        cmd = '%s%02x' % (('f0', 'f1')[int(w[0]) >> 8], int(w[0]) & 255)
    else:
        cmd = 'f6%02x' % int(w[0])
    ev = 'e70be801fdbde714e710fe%02x0808%02xc78f' % (mp & 255, 0x80 if mp > 255 else 0) + cmd + 'ff'
    rom = 'build/test/v3/pool/pl_%d.sfc' % os.getpid()
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    seen = []
    for f in range(3300 if last else 1900):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        if last and f >= 1900 and f % 200 == 100:
            e.press('a', 3)
        e.run()
        if last and f >= 1899 and f % 200 == 99:
            w, h, q = e.rgb()
            seen.append(bytes(q)[3 * 256 * 16:3 * 256 * 60])
        W = e.wram()
        if f > 1000 and (W[0x1701] << 8 | W[0x1702]) == mp:
            for s, c in enumerate((list(classes) + [0] * 5)[:5]):
                b = 0x1000 + 64 * s
                e.poke(b, bytes((1 if c else 0, c)))
    os.remove(rom)
    w, h, q = e.rgb()
    q = bytes(q)
    return key, n, w, h, (q, seen)


if __name__ == '__main__':
    todo, all_ = [], cases()
    for key, v in all_.items():
        for n, (cs, _) in enumerate(v):
            want = [c for _, c in cs]
            todo.append((key, n, [9] + want))
    todo += [(key, n, p) for key in gba_cast.LINES for n, p in enumerate(([9, 5, 1, 11, 12], [9, 4, 6, 7, 10 if key == 'e2:140' else 8]))]
    got, pages = {}, {}
    with ProcessPoolExecutor(8 if '-j' not in sys.argv else int(sys.argv[sys.argv.index('-j') + 1])) as ex:
        for k, n, w, h, (q, seen) in ex.map(shot, todo):
            got[k, n], pages[k, n] = (w, h, q), seen
    bad = []
    for key in gba_cast.LINES:
        a, b = pages[key, 0], pages[key, 1]
        ink = [sum(1 for i in range(0, len(p), 3) if p[i] > 200 and p[i + 1] > 200 and p[i + 2] > 200) for p in (a[0], b[0])]
        ok = a != b and min(ink) > 100
        print('ok  ' if ok else 'FAIL', key, 'the last scenes', ink, sum(x != y for x, y in zip(a, b)), 'pages differ')
        bad += [] if ok else [key]
    for key, v in all_.items():
        box = [got[key, n][2][3 * 256 * 16:3 * 256 * 60] for n in range(len(v))]
        white = [sum(b[i] > 200 and b[i + 1] > 200 and b[i + 2] > 200 for i in range(0, len(b), 3)) for b in box]
        ok = len(set(box)) == len(box) and min(white) > 150
        print('ok  ' if ok else 'FAIL', key, white, [ts_ for _, ts_ in v])
        bad += [] if ok else [key]
    todo = [t for t in todo if t[0] in all_]
    if '--pics' in sys.argv:
        from PIL import Image, ImageDraw
        o = Image.new('RGB', (4 * 258, 80 * ((len(todo) + 3) // 4)))
        for i, (key, n, _) in enumerate(todo):
            w, h, q = got[key, n]
            o.paste(Image.frombytes('RGB', (w, h), q).crop((0, 0, 256, 68)), (i % 4 * 258, i // 4 * 80 + 12))
            ImageDraw.Draw(o).text((i % 4 * 258, i // 4 * 80), '%s %d' % (key, n), fill=(255, 255, 0))
        o.save(sys.argv[sys.argv.index('--pics') + 1])
    print('party lines: %d dialogues, wrong: %s -> %s' % (len(all_) + len(gba_cast.LINES), bad, 'FAILED' if bad else 'ok'))
