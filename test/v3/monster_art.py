"""The SNES's monsters are Advance's pictures (tools/gba_monsters.py old_gfx; until w73 they were
the SNES's, in 8 colours): each of them once in a battle, and what is in video memory (BG1's
tiles, the battle's tilemap and palettes) beside Advance's picture, dot by dot. A boss with
several forms comes in each of them (in the test's copy of the ROM it begins in that form).
And what they can be turned into, small, a toad, a pig, and an egg: in the 15 colours that
Advance's four pictures have to share here.
Run from the repo root: python3 -I test/v3/monster_art.py [part/parts | battle ...] [--sheet]
(--sheet: pictures of the battles, build/test/v3/pool/mart_NN.png)
"""
import re
import subprocess
import sys
import numpy as np
sys.path[:0] = ['test', 'tools']
from retro import Retro, CORES  # noqa: E402
import gba_data as gd  # noqa: E402
import gba_monsters as gm  # noqa: E402

POOL = 'build/test/v3/pool/'
g = open('vanilla_gba/ff4a.gba', 'rb').read()
REC = gd.rip_records('battle/data/battle_prop_jp.asm', 'BattleProp')
PROP = gd.rip_records('btlgfx/data/monster_gfx_prop.asm', 'MonsterGfxProp')
args = [a for a in sys.argv[1:] if a[0] != '-']
SHEET = '--sheet' in sys.argv


def kept(m):
    """The SNES's figure: a battle character, or a number without a picture"""
    p, (rec, kind, w, h) = PROP[m], gm.gfx_record(g, m)
    return not (m in gm.BOSSES or m in gm.REDRAWN or m in gm.ALONE or m in gm.PLACED) and (p[0] & 0xC0 or kind == 0xFF or m == 0xDF)


def forms(m):
    """{form: Advance's picture} of a boss, its own first"""
    f = {k: v[0] for k, v in {**gm.BOSSES.get(m, {}), **gm.REDRAWN.get(m, {}), **gm.ALONE.get(m, {})}.items()}
    f.update({k: i for k, (b, i) in gm.RECOLOURED.items() if b == m})
    f.update({k: i for k, (i, _) in gm.BORROWED.get(m, {}).items()})
    return dict(sorted(f.items(), key=lambda x: x[0] != PROP[m][0] & 63))


def turns():
    """every change of form in the monsters' scripts ($F0: type << 6 | form) that no table above has: {(monster, form)}"""
    import gba_ai as ai
    ai.load(g)
    moon, out = bytes(ai.moon_table(g)), set()
    for m in range(0xE0):
        try:
            scripts = ai.snes_scripts(m, 1 if moon[m] else 0)
        except IndexError:                                   # (the other actions' numbers: not his)
            continue
        todo = [a[i + 1] for s in scripts for _, a in s for i in range(len(a) - 1) if a[i] == 0xF0]
        for r in REC:
            if m in r[1:4]:
                for v in todo:
                    t = r[1:4][v >> 6] if v >> 6 < 3 else 0xFF
                    if t < 0xE0 and v & 63 not in forms(t) and v & 63 != PROP[t][0] & 63:
                        out.add((hex(t), v & 63))
    return out


def cover():
    left, out = {m for r in REC for m in r[1:4] if m < 0xE0 and not kept(m)}, []
    while left:
        n = max(range(512), key=lambda n: len(set(REC[n][1:4]) & left))
        left -= set(REC[n][1:4])
        out.append((n, None))
    for m in range(0xE0):                                    # (battle, (boss, form))
        out += [(next(n for n in range(512) if m in REC[n][1:4]), (m, f)) for f in forms(m) if f != PROP[m][0] & 63]
    return out + [(0, ('turned', k)) for k in range(4)]


TURNED = {0: (0x2283, 0x10), 1: (0x2283, 0x20), 2: (0x2283, 0x08), 3: (0x2285, 0x20)}      # (the first monster's status)


def turned(k):
    ts, pal = gm.turned(g)
    at, w = ((0, 2), (4, 2), (8, 4), (24, 4))[k]
    a = np.array(ts[at:at + w * w]).reshape(w, w, 8, 8).swapaxes(1, 2).reshape(w * 8, w * 8)
    r, c = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    a = a[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
    return np.where(a > 0, np.array(pal)[a], -1)


def picture(i):
    """Advance's picture i -> its dots as 15-bit colours, -1: clear"""
    rec, _, w, h = gm.gfx_record(g, i)
    ts, pal = np.array(gm.tiles(g, rec)[:w * h]), np.array(gm.palette(g, rec)) & 0x7FFF
    a = ts.reshape(h, w, 8, 8).swapaxes(1, 2).reshape(h * 8, w * 8)
    r, c = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    a = a[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
    return np.where(a > 0, pal[a], -1)


def field(e):
    """BG1 of the battle's upper part from video memory, as picture()"""
    v, W = np.frombuffer(bytes(e.vram()), np.uint8), e.wram()
    m = np.frombuffer(bytes(W[0x6CFD:0x6CFD + 0x480]), '<u2').reshape(18, 32)
    pal = np.frombuffer(bytes(W[0xED50:0xED50 + 0x100]), '<u2').astype(int) & 0x7FFF
    out = np.full((144, 256), -1)
    for y in range(18):
        for x in range(32):
            t = int(m[y, x])
            d = v[0x4000 + (t & 0x3FF) * 32:][:32]
            if not d.any():
                continue
            bits = np.unpackbits(d).reshape(32, 8)
            px = bits[0:16:2] + 2 * bits[1:16:2] + 4 * bits[16:32:2] + 8 * bits[17:32:2]
            if t & 0x4000:
                px = px[:, ::-1]
            if t & 0x8000:
                px = px[::-1]
            out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = np.where(px > 0, pal[(t >> 10 & 7) * 16 + px], -1)
    return out


def best(f, p):
    """How much of picture p stands in the field, at its best place: (part of its dots, x, y)"""
    H, W = p.shape
    big = np.full((144 + 2 * H, 256 + 2 * W), -2)
    big[H:H + 144, W:W + 256] = f
    on = np.argwhere(p >= 0)
    pick = on[np.random.default_rng(1).choice(len(on), min(60, len(on)), replace=False)]
    s = sum((big[y:y + 144 + H - 8, x:x + 256 + W - 8] == p[y, x]).astype(int) for y, x in pick)      # (60 dots first)
    r = (0, 0, 0)
    for k in np.argsort(s, axis=None)[::-1][:4]:
        y, x = np.unravel_index(k, s.shape)
        r = max(r, (float((big[y:y + H, x:x + W] == p)[p >= 0].mean()), int(x) - W, int(y) - H))
    return r


def main():
    lost = turns()
    if lost:                                                 # (Lugae's and the Lords', until w77: scraps)
        print('no picture for these forms: %s -> FAIL' % sorted(lost))
        sys.exit(1)
    todo = cover()
    if args and '/' in args[0]:
        k, n = map(int, args[0].split('/'))
        todo = todo[k - 1::n]
    elif args:
        todo = [(int(a), None) for a in args]
    tag = args[0].replace('/', '_') if args else 'all'
    base, state = POOL + 'mart_%s.sfc' % tag, POOL + 'mart_%s.state' % tag
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', base, 'fe00101c00ec08ff'], check=True)
    r0 = open(base, 'rb').read()
    at = r0.find(b''.join(REC[:8]))
    assert at > 0

    rows = re.findall(r'\.byte   (.*)', open('build/u/monster_gfxv9.asm').read().split('MonsterGfxPropV9:')[1])[:0xE0]
    prop = r0.find(b''.join(bytes(int(x[1:], 16) for x in q.split(',')) for q in rows))
    assert prop > 0

    def start(n, form, load=True, alone=None):
        r = bytearray(r0)
        if form and form[0] != 'turned':
            r[prop + 4 * form[0]] = 0x80 | form[1]
        rec = bytearray(REC[n])
        if alone is not None:                                # (who waits hidden until another has fallen)
            k = 6 - 2 * list(rec[1:4]).index(alone)
            rec[4] = 1 << k
        rec[0] &= 0x7F                                       # (nor in an egg)
        r[at + 64:at + 72] = rec                             # (battle 8 is the one the event starts)
        open(base, 'wb').write(r)
        e = Retro(CORES['.sfc'], base, 'build/test/v3')
        if load:
            e.load_state(state)
        return e
    e = start(*todo[0], load=False)
    for f in range(1290):
        if f in (900, 1100):
            e.press('start')
        e.run()
    e.save_state(state)
    del e
    bad, seen = 0, set()
    todo = [(n, form, None) for n, form in todo]
    j = -1
    while todo:
        n, form, alone = todo.pop(0)
        j += 1
        e = start(n, form, alone=alone)
        ids = [m for m in REC[n][1:4] if m != 0xFF]
        need = {m: (0,) for m in ids if m < 0xE0 and not kept(m)}
        pics = {m: picture(next(iter(forms(m).values())) if PROP[m][0] & 0x80 and PROP[m][0] & 63 in forms(m) else m) for m in need}
        if form and form[0] == 'turned':
            need, pics = {form: (0,)}, {form: turned(form[1])}
        elif form:
            need, pics = {form[0]: (0,)}, {form[0]: picture(forms(form[0])[form[1]])}
        if alone is not None:
            need, pics = {alone: need[alone]}, {alone: pics[alone]}
        for f in range(1100):
            if f == 10:
                e.press('a')
            if form and form[0] == 'turned':
                a, v = TURNED[form[1]]
                e.poke(a, bytes((e.wram()[a] | v,)))
            if f == 60:
                e.poke(0x1007, (9999).to_bytes(2, 'little') * 2)
            e.run()
            if f >= 420 and f % 40 == 20:                    # (a monster that acts flashes: look again)
                fl = field(e)
                for m in need:
                    if need[m][0] < 0.985:
                        need[m] = max(need[m], best(fl, pics[m]), best(fl, pics[m][:, ::-1]))      # (from behind: mirrored)
                if all(v[0] >= 0.985 for v in need.values()):
                    break
        if SHEET:
            e.frame_png(POOL + 'mart_%s_%02d.png' % (tag, j))
        for m, v in need.items():
            if form and form[0] == 'turned':
                if v[0] < 0.985:
                    bad += 1
                    print('BAD  turned %d: %.1f%% of its dots' % (form[1], 100 * v[0]), flush=True)
                continue
            if v[0] < 0.985 and alone is None:
                # (where his kind has a place of its own in video memory, if there is such a battle)
                todo.append((next((i for i in range(512) if m in REC[i][1:4] and REC[i][0] & 7), n), form, m))
                continue
            if v[0] < 0.985 and (form or m not in seen):
                bad += 1
                print('BAD  battle %d, monster %02x form %s: %.1f%% of Advance\'s dots, at %s' % (n, m, form and form[1], 100 * v[0], v[1:]), flush=True)
            seen.add(m)
        del e
    print('%d monsters in %d battles -> %s' % (len(seen), j + 1, 'ok' if not bad else '%d BAD' % bad))
    return bad > 0


if __name__ == '__main__':
    sys.exit(main())
