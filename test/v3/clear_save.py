"""After THE END as on Advance (docs/w3_extras_menus_plan.md E1, ex/clear9.asm):
the moon's colours and the dust, step by step as measured on the GBA, the
messages of the doors, "Save cleared game data?" and its second question, the
save page, the star, the title, the cleared game loaded; the second time
without the moon and with the new doors only.

  python3 -I test/v3/clear_save.py [rom]"""
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(ROOT, 'test'), os.path.join(ROOT, 'tools')]
import gba_font  # noqa: E402
import gba_text  # noqa: E402
from retro import CORES, Retro  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/'
G = open('vanilla_gba/ff4a.gba', 'rb').read()
bad = []

# Advance's targets (31: as it is), each step 2 of 31 in 9 frames
LEGS = [(6, 16, 25), (31, 0, 0), (0, 23, 0), (31, 31, 0), (18, 0, 18)]
LAST = (12, 29, 29)


def check(ok, what):
    print('ok  ' if ok else 'BAD ', what, flush=True)
    if not ok:
        bad.append(what)


def steps():
    f, out = [31] * 3, [(31,) * 3]
    for t in [x for leg in LEGS for x in (leg, (31,) * 3)] + [LAST]:
        while tuple(f) != t:
            f = [min(a + 2, b) if a < b else max(a - 2, b) for a, b in zip(f, t)]
            out.append(tuple(f))
    return out


def rom_of(name, party, extra=''):
    """a new game whose first event is the credits (which end at once), with
    these characters"""
    d = bytearray(open(ROM, 'rb').read())
    m = list(re.finditer(rb'\x78\x22...\x20..\x22...\x4c', bytes(d), re.S))
    assert len(m) == 1, 'Special_39'
    d[m[0].start() + 1:m[0].start() + 5] = b'\xea' * 4
    a, b = OUT + 'clear0_%s_%d.sfc' % (name, os.getpid()), OUT + 'clear_%s_%d.sfc' % (name, os.getpid())
    open(a, 'wb').write(d)
    ev = 'fec08c0b00' + ''.join('e7%02x' % c for c in party) + extra + 'f256dafd39ff'
    subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'test/patch_event.py'), a, b, ev], check=True)
    os.remove(a)
    return b


class Game:
    def __init__(self, rom):
        self.e = Retro(CORES['.sfc'], rom, OUT)
        _, self.font = gba_font.read_font(G, gba_font.FONTS['font_dlg'])
        self.ptrs = gba_text.strings(G)

    def boot(self):
        for f in range(9000):
            if f % 40 == 0:
                self.e.press('a', 3)
            self.e.run()
            if self.e.wram()[0x128C] & 1 and self.e.wram()[0x1700] == 2:
                return True
            if self.e.wram()[0x128C] & 1 and f > 8000:
                break
        return False

    def pic(self):
        w, h, d = self.e.rgb()
        return np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3)

    def reads(self, t):
        """the first line of GBA string t is on the screen"""
        x, px = 0, []
        for c in list(gba_text.codes(G, self.ptrs[t])):
            if c >= len(self.font):
                break
            w, rows = self.font[c]
            px += [(y, x + i) for y, r in enumerate(rows) for i, v in enumerate(r) if v == 1]
            x += w
            if x > 190:
                break
        px = np.array(px)
        white = (self.pic() > 225).all(-1)
        ys, xs = np.nonzero(white[:40, :40])
        return any(white[px[:, 0] + y, px[:, 1] + x].all() for y, x in
                   {(int(b) - px[0][0], int(c) - px[0][1]) for b, c in zip(ys, xs)} if y >= 0 and x >= 0)

    def title(self):
        a = self.pic()
        return a[40:75, 20:230].max() > 180 and a[:20].max() < 9 and a[110:170, 110:146].max() > 150 and a[80:200, :90].max() < 9

    def until(self, cond, n=600):
        for f in range(n):
            if cond():
                return f
            self.e.run()
        return None

    def key(self, b, n=40):
        self.e.press(b, 4)
        self.e.run(n)

    def said(self, t, why):
        check(self.until(lambda: self.reads(t)) is not None, why)
        self.e.run(50)

    def asked(self, t, why):
        self.said(t, why)                           # and its box is open
        check(self.until(lambda: self.pic()[100:140].max() > 200) is not None, '(YES / NO)')
        self.e.run(12)


def moon(g):
    e = g.e
    pal = lambda: np.frombuffer(e.wram()[0x0CDB:0x0DDB], '<u2').astype(int)  # noqa: E731
    split = lambda p: np.stack([p & 31, p >> 5 & 31, p >> 10 & 31])          # noqa: E731
    n = g.until(lambda: g.pic().max() > 60)
    check(n is not None, 'the moon is there')
    base, seen, last = split(pal()), [(0, pal())], None
    puffs, dust0, dark, loud = set(), None, None, []
    for f in range(1, 2400):
        e.audio_peak = 0
        e.run()
        p = pal()
        if (p != seen[-1][1]).any():
            seen.append((f, p))
        W = e.wram()
        big = [(W[0x300 + 4 * i], W[0x301 + 4 * i]) for i in range(128) if W[0x301 + 4 * i] < 0xF0]
        if big and dust0 is None:
            dust0 = f
        if dust0 and W[0x1700] == 2:
            puffs |= {(W[0x300 + 4 * i], W[0x301 + 4 * i]) for i in range(128)
                      if W[0x301 + 4 * i] < 0xF0 and W[0x302 + 4 * i] == 0x40}
        if f % 10 == 0 and f > 200:
            loud.append((f, e.audio_peak))
        if g.pic().max() < 9 and f > 100:
            dark = f
            break
    want = steps()
    check(len(seen) == len(want), '%d steps of colour (Advance %d)' % (len(seen), len(want)))
    err = sum(int(abs(split(p) - np.array(w)[:, None] * base // 31).sum()) for (_, p), w in zip(seen, want))
    check(err == 0, 'its colours are Advance\'s (%d off)' % err)
    gaps = [b[0] - a[0] for a, b in zip(seen, seen[1:])]
    check(all(8 <= x <= 11 for x in gaps), '9 frames each (%d-%d)' % (min(gaps), max(gaps)))
    check(dust0 and abs(dust0 - 1525) < 12, 'the dust after %s frames (Advance 1525)' % dust0)
    check(dark and abs(dark - 2117) < 24, 'dark after %s (Advance 2117)' % dark)
    check(len(puffs) > 25 and min(x for x, y in puffs) >= 98 and max(x for x, y in puffs) <= 126 and
          min(y for x, y in puffs) >= 80 and max(y for x, y in puffs) <= 110, 'puffs at %d places by the ruins' % len(puffs))
    check(max(v for f, v in loud if f < dust0 - 10) < 100, 'silence before')
    check(min(max(v for h, v in loud if a <= h < a + 100) for a in range(dust0 + 10, dark - 110, 40)) > 1000, 'the rumble until the dark')


def first():
    rom = rom_of('a', (2, 6, 8, 9))                 # Kain, Rosa, Palom, Porom
    g = Game(rom)
    e = g.e
    check(g.boot(), 'the credits are over')
    moon(g)
    g.said(4323, 'the Lunar Ruins')
    ids = [e.wram()[0x1000 + 64 * k] & 31 for k in range(5)]
    door = {0: 0, 1: 4324, 11: 4324, 2: 4325, 6: 4326, 8: 4331, 9: 4331}
    want = []
    for i in ids:
        if door[i] not in want:
            want.append(door[i])
    for t in want:
        g.key('a')
        g.said(t, 'door %d' % (t - 4324))
    g.key('a')
    g.asked(4333, 'the question')
    a = g.pic()
    check(a[136:].max() < 9 and a[96:136, :190].max() < 9, 'on black')
    g.key('b')                                      # NO
    g.asked(4334, 'NO: the second question')
    g.key('a')                                      # (at NO)
    g.asked(4333, 'NO: the first again')
    g.key('a', 100)                                 # YES
    check(e.wram()[0x1B47] == 1 and g.pic()[:, 170:].max() > 200, 'YES: the save page')
    e.frame_png(OUT + 'clear_page.png')
    g.key('b', 100)
    g.asked(4334, 'B there: the second question')
    g.key('b')
    g.asked(4333, 'B: the first')
    party = e.wram()[0x1000:0x1140]
    s0 = e.sram()
    check(not any(s0[0x28C + 0x800 * k] & 1 for k in range(4)), 'nothing saved yet')
    g.key('a', 100)
    g.key('a', 100)                                 # the empty first one
    s = e.sram()
    check(s[0x7FE:0x800] == b'\xe4\x1b' and s[0x28C] & 1, 'a cleared game is saved')
    check(s[:0x140] == party, 'with the party')
    check((s[0x700], s[0x704], s[0x706], s[0x707]) == (2, 0, 28, 26) and s[0x72C] == 0, 'on foot before the Crystal Palace')
    check(s[0x724] == 1 and s[0x727] == 2, 'the Lunar Whale on the moon')
    check(s[0x4802:0x4804] == b'\xa5\x5a', 'marked for the Music Player')
    e.frame_png(OUT + 'clear_saved.png')
    g.key('a', 60)
    check(g.until(g.title, 900) is not None, 'the title')
    e.run(300)
    check(not e.wram()[0x06D3], '(the party not hidden)')
    g.key('start', 60)
    g.key('a', 140)                                 # Load Game
    e.frame_png(OUT + 'clear_load.png')
    star = g.pic()[52:64, 196:208].min(-1) > 200
    check(star.sum() > 15, 'the star (%d pixels)' % star.sum())
    g.key('a', 260)
    W = e.wram()
    check((W[0x1700], W[0x1706], W[0x1707]) == (2, 28, 26) and g.pic().max() > 120, 'loaded there')
    here = [i for i in range(128) if 104 <= W[0x300 + 4 * i] <= 128 and 88 <= W[0x301 + 4 * i] <= 120]
    check(len(here) >= 4, 'the party seen')
    e.frame_png(OUT + 'clear_loaded.png')
    g.key('x', 100)
    e.frame_png(OUT + 'clear_menu.png')
    g.key('b', 80)
    e.held.add(4)
    n = g.until(lambda: e.wram()[0x1700] == 3, 300)
    e.held.clear()
    check(n is not None, 'and one goes in (map $%02x)' % e.wram()[0x1702])
    os.remove(rom)


def second():
    # cleared before with Cecil and Kain (switches $60, $61); now Rosa too
    rom = rom_of('b', (2, 6), 'f260f261')
    g = Game(rom)
    for f in range(9000):
        if f % 40 == 0:
            g.e.press('a', 3)
        g.e.run()
        if g.e.wram()[0x128C] & 4:
            break
    seen = []
    for f in range(300):
        g.e.run()
        if g.e.wram()[0x1700] == 2:
            seen.append(f)
        if g.reads(4326):
            break
    check(not seen, 'the second time without the moon')
    g.said(4326, "only Rosa's door")
    g.key('a')
    g.asked(4333, 'then the question')
    g.key('down')
    g.key('a')
    g.asked(4334, 'NO: the second question')
    g.key('up')
    g.key('a', 60)
    check(g.until(g.title, 900) is not None, 'YES: the title, not saved')
    check(not any(g.e.sram()[0x28C + 0x800 * k] & 1 for k in range(4)), 'nothing saved')
    os.remove(rom)


for act in {'first': [first], 'second': [second]}.get(sys.argv[2] if len(sys.argv) > 2 else '', [first, second]):
    act()
print('-> ok' if not bad else '-> %d BAD' % len(bad))
sys.exit(bool(bad))
