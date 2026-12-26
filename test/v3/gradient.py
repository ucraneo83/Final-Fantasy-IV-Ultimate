"""The windows' gradient, as on Advance (ex/grad9.asm): 16 shades of the Window Color over each
window's height. The colours follow the rule measured on Advance (its default blue, a bright green, a
red); in the main menu, Config, the dialogue box, a battle's windows; in every frame: while a box opens,
turns its page and closes, while the menu opens, scrolls and changes page, none is flat; the hand's
colours stay; the SNES game's old default becomes Advance's.

  python3 test/v3/gradient.py [--shots]
"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

LEVEL = [0, 4, 9, 13, 18, 22, 27, 31]                   # (menu/config9.asm Cfg9CompOf)


def ramp(levels):
    """R, G, B 0-7 -> the light and the dark end (of 31)"""
    base = [4 * v + 3 * (c == 2) for c, v in enumerate(levels)]
    return [min(30, b + 7) for b in base], [max(0, b - 7.5) for b in base]


def start(n, ev, colour=None):
    rom = 'build/test/v3/pool/grad_%s.sfc' % n
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    e.flat = False
    for f in range(1200):
        if f in (700, 800, 900):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        if colour is not None and f == 1000:
            e.poke(0x16AA, colour.to_bytes(2, 'little'))
            e.poke(0x0CDD, colour.to_bytes(2, 'little'))
    return e


def column(e, x, y0, y1):
    w, _, p = e.rgb()
    return [tuple(v >> 3 for v in p[3 * (w * y + x):3 * (w * y + x) + 3]) for y in range(y0, y1)]


def follows(got, levels, slack=1.6):
    """from light to dark, by the rule"""
    light, dark = ramp(levels)
    n = len(got)
    for i, c in enumerate(got):
        for k in range(3):
            want = light[k] + (dark[k] - light[k]) * i / n
            if abs(c[k] - want) > slack + 31 / 16:
                return False
    return len(set(got)) >= 12 and all(a >= b - 1 for a, b in zip([c[2] for c in got], [c[2] for c in got][1:]))


def flat(e, x, y0, y1):
    return len(set(column(e, x, y0, y1))) < 8


def menu(_):
    out = []
    for name, colour, levels in (('blue', 0x3000, (0, 0, 5)), ('green', 27 << 5, (0, 6, 0)), ('red', 22 | 9 << 10, (5, 0, 2))):
        e = start('m' + name, 'fe2a080a00ff', colour)
        e.press('x', 3)
        e.run(150)
        if name == 'blue':
            v = e.wram()[0x16AA] | e.wram()[0x16AB] << 8
            out.append((v == 0x5800, 'the old default is Advance\'s: $%04x' % v))
        out.append((follows(column(e, 150, 4, 218), levels), 'menu, %s: the whole window' % name))
        if '--shots' in sys.argv:
            e.frame_png('build/test/v3/grad_%s.png' % name)
        bad = 0
        for k in 'down down down down down down a down down down b up up up a b'.split():
            e.press(k, 2)
            for f in range(60):
                e.run()
                lit = max(v for c in column(e, 150, 0, 224) for v in c)
                if lit > 20:                            # (not while it fades)
                    bad += flat(e, 150, 40, 200)
        out.append((bad == 0, 'menu, %s: %d flat frames' % (name, bad)))
    return out


def dialogue(_):
    out, seen, bad = [], 0, 0
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', 'build/test/v3/pool/grad_d2.sfc',
                    'fe2a080a00f005f005f810ff'], check=True)
    e = Retro(CORES['.sfc'], 'build/test/v3/pool/grad_d2.sfc', 'build/test/v3')
    e.flat = False
    for f in range(2200):
        if f in (700, 800, 900) or f > 1300 and f % 90 == 0:
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        w = e.wram()
        if f > 1000 and w[0x600 + 0xDF] == 8 and (14, 14, 14) not in column(e, 200, 20, 84):     # (whole)
            seen += 1
            if not follows(column(e, 200, 20, 84), (0, 0, 5), 2.6):
                bad += 1
    out.append((seen > 200 and not bad, 'dialogue: %d of %d frames not shaded' % (bad, seen)))
    return out


def battle(_):
    out = []
    e = start('b', 'fe6c080800ec01ff')
    e.run(250)
    out.append((follows(column(e, 140, 146, 212), (0, 0, 5), 2.6), 'battle: the windows below'))
    bad = 0
    for k in 'a b down down a b up up'.split():
        e.press(k, 2)
        for f in range(40):
            e.run()
            bad += flat(e, 200, 176, 212) and len(set(column(e, 200, 176, 212))) < 5
    out.append((bad == 0, 'battle: %d flat frames' % bad))
    e.press('start', 3)
    e.run(20)
    out.append((len(set(column(e, 100, 66, 84))) >= 5, 'PAUSE'))
    e.press('start', 3)                                      # .. and a message (the lists of its lines
    e.run(40)                                                # run only while one shows: GradTop9)
    seen = []
    for f in range(6000):
        W = e.wram()
        for m in range(5):
            if W[0x2009 + 128 * m] | W[0x200A + 128 * m]:
                e.poke(0x2007 + 128 * m, b'\1\0')
        if W[0xEF9C] == 0 and W[0xEF9B] == 0:                # one is open
            seen.append(len(set(column(e, 128, 11, 27))))
            if len(seen) == 12:
                e.frame_png('build/test/v3/pool/grad_msg.png')
                break
        e.run()
    out.append((len(seen) == 12 and min(seen) >= 5, "a battle's message: %s shades" % (seen or 'none came:')))
    return out


if __name__ == '__main__':
    n = 0
    with ProcessPoolExecutor(3) as ex:
        jobs = [ex.submit(t, 0) for t in (menu, dialogue, battle)]
        for res in (j.result() for j in jobs):
            for c, t in res:
                n += not c
                print('ok  ' if c else 'BAD ', t, flush=True)
    print('-> ' + ('%d BAD' % n if n else 'ok'))
