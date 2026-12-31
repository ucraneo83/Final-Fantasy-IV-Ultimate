"""The field's YES / NO box as on Advance (ex/yesno9.asm): 40 x 36 pixels under
the text's right corner, with the hand and the inn's Gil in one frame, gone in
one; the text stays while the hand moves; the inn's answers in the same window
with the Gil; the price paid; people behind the box; what was under the hand's
tiles, colours and sprites put back; no question of the story has a portrait on
its last page (the box uses the portraits' tiles); one that follows a portrait's page (Cecil's
broken vase): nothing of the map in the text, the box and the hand whole.

  python3 -I test/v3/yesno.py [rom [inn|people|story|vase]]"""
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path[:0] = [os.path.join(ROOT, 'test')]
from retro import CORES, Retro  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/'
INN = 'fe0b0f0700'                      # a map with little in the way
# the story's YES / NO texts ($F8 n): the clerics' door, Namingway, the voice in
# the mist, Fabul's king, Asura, Leviathan, the dancer
STORY = (0x1B, 0x00, 0x8D, 0x9A, 0x51, 0x52, 0x97)
TOP, LEFT = 95, 200                     # the box's first line and column
bad = []


def check(ok, what):
    print('ok  ' if ok else 'BAD ', what, flush=True)
    if not ok:
        bad.append(what)


class Game:
    def __init__(self, name, cmd):
        rom = OUT + 'yesno_%s_%d.sfc' % (name, os.getpid())
        subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'test/patch_event.py'), ROM, rom, INN + cmd + 'ff'], check=True)
        self.e = Retro(CORES['.sfc'], rom, 'build/test/v3')
        os.remove(rom)
        for f in range(5000):
            if f % 40 == 0:
                self.e.press('a', 3)
            self.e.run()
            W = self.e.wram()
            if W[0x6DF] == 1 and W[0x1702] == 0x0B:
                return
        sys.exit('the event did not start')

    def pic(self):
        w, h, d = self.e.rgb()
        return np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3).astype(int)

    def white(self, y0, y1, x0, x1):
        return (self.pic()[y0:y1, x0:x1].min(-1) > 225)

    def box(self):
        a = self.white(TOP + 1, TOP + 2, LEFT + 2, LEFT + 38)     # its top line
        return bool(a.all())

    def gil(self):
        return bool(self.white(196, 197, 138, 238).all())

    def text(self):
        return self.white(20, 88, 8, 190).copy()

    def hand(self):
        """0 YES, 1 NO, None: by its sprites"""
        W = self.e.wram()
        y = {W[0x301 + 4 * i] for i in range(128) if W[0x302 + 4 * i] == 0xF0 and W[0x303 + 4 * i] & 0x31 == 0x31
             and W[0x300 + 4 * i] == LEFT - 8}
        return {103: 0, 115: 1}.get(min(y)) if y else None

    def until(self, cond, n=400):
        for f in range(n):
            if cond():
                return f
            self.e.run()
        return None

    def key(self, b, n=16):
        self.e.press(b, 4)
        self.e.run(n)


def state(e):
    """what the box borrows: vram under the hand, BG3's left screen, sprites, colours"""
    v = e.vram()
    o = bytearray(e.wram()[0x300:0x520])
    for i in range(128):
        if o[4 * i + 1] >= 0xE0:                             # (off: whatever is left there)
            o[4 * i:4 * i + 4] = bytes(4)
    return (bytes(v[2 * 0x5F00:2 * 0x5F40]), bytes(v[2 * 0x2880:2 * 0x2A80]), bytes(o), bytes(e.wram()[0xCDB:0xEDB]))


def inn():
    g = Game('inn', 'dc02')                                  # 200 Gil a night
    e = g.e
    check(g.until(lambda: e.wram()[0x6DF] == 8) is not None, 'the text opens')
    e.run(4)                                                 # (Mesen at full speed draws every second picture:
    blank = g.pic()[89:]                                     #  one can be a frame old, the box still opening)
    s0 = state(e)
    seen = None
    for _ in range(120):
        e.run()
        now = (g.box(), g.gil(), bool((g.pic()[103:119, 192:200] != blank[14:30, 192:200]).any()))
        if any(now):
            seen = now
            break
    check(seen == (True, True, True), 'box, Gil and hand in one frame: %s' % (seen,))
    e.run(20)
    a = g.pic()
    e.frame_png('build/test/v3/yesno_inn.png')
    n = (a[89:] != blank).any(-1)
    ys, xs = np.nonzero(n[:100])                              # (not the Gil)
    check((ys.min() + 89, xs.min(), xs.max()) == (TOP, 192, 239) and ys.max() + 89 <= TOP + 35, 'box and hand: lines %d-%d, columns %d-%d' %
          (ys.min() + 89, ys.max() + 89, xs.min(), xs.max()))
    ink = g.white(TOP + 4, TOP + 32, 208, 232)
    ys, xs = np.nonzero(ink)
    check((ys.min(), xs.min()) == (4, 0) and ys.max() == 22, 'its letters: from line %d to %d' % (ys.min(), ys.max()))
    t = g.text()
    check(t.sum() > 200 and g.hand() == 0, 'the hand at YES')
    for want in (1, 0, 1):
        g.key('down' if want else 'up')
        same = (g.text() == t).all()
        check(g.hand() == want and same, 'the hand at %s, the text there' % ('NO' if want else 'YES'))
    e.press('b', 2)
    gone = g.until(lambda: not g.box(), 30)
    check(gone is not None and g.hand() is None and g.gil(), 'B: box and hand gone, the Gil there')
    check(g.until(lambda: (g.text() != t).any() and g.text().any(), 40) is not None, 'the answer')
    check(g.gil() and e.wram()[0x6DF] == 8, 'in the same window, with the Gil')
    s1 = state(e)
    dif = [(k, i, s0[k][i], s1[k][i]) for k in (2, 3) for i in range(len(s0[k])) if s0[k][i] != s1[k][i]]
    check(s1[0] == s0[0], "the tiles under the hand's are back")
    check(s1[2] == s0[2] and s1[3] == s0[3], 'the sprites and colours too %s' % dif[:8])
    e.run(20)
    g.key('a', 60)
    check(e.wram()[0x6DF] == 0 and not g.gil() and not any(e.vram()[2 * 0x2A00:2 * 0x2A80]), 'all closed')
    check(e.wram()[0x16A0] == 0, 'nothing paid')
    # YES, without the money and with it
    g = Game('poor', 'dc02')
    e = g.e
    g.until(g.box)
    e.run(20)
    t = g.text()
    g.key('a', 2)
    check(g.until(lambda: not g.box(), 30) is not None and g.until(lambda: (g.text() != t).any() and g.text().any(), 40) is not None and
          g.gil(), 'YES without the Gil: the answer in the same window')
    e.run(30)
    g.key('a', 60)
    check(e.wram()[0x6DF] == 0 and not g.gil(), 'closed')
    g = Game('rich', 'dc02')
    e = g.e
    e.poke(0x16A0, (1234567).to_bytes(3, 'little'))
    g.until(g.box)
    e.run(20)
    e.frame_png('build/test/v3/yesno_rich.png')
    check(g.white(204, 214, 176, 232).sum() > 60, 'seven digits of Gil')
    g.key('a', 80)
    left = int.from_bytes(e.wram()[0x16A0:0x16A3], 'little')
    check(left == 1234367 and e.wram()[0x6DF] == 0 and not g.gil(), 'YES: 200 paid (%d left), all closed' % left)


def people():
    g = Game('people', 'dc02')
    e = g.e
    g.until(lambda: e.wram()[0x6DF] == 8)
    e.save_state(OUT + 'yesno_people.state')
    for x, y in ((192, 88), (192, 100), (192, 112), (192, 124), (197, 108)):
        e.load_state(OUT + 'yesno_people.state')
        for j in range(4):
            e.poke(0x300 + 4 * (100 + j), bytes((x + 8 * (j & 1), y + 8 * (j >> 1), j, 0x20)))
        e.poke(0x500 + 25, b'\0')
        before = e.wram()[0x490:0x4A0]
        g.until(g.box)
        e.run(8)
        a = g.pic()
        edge = a[TOP + 4:TOP + 32, LEFT:LEFT + 8]              # white frame, or the hand
        # colour there: somebody shows through (the frame, window, hand are grey or blue)
        warm = ((edge[..., 0] - edge[..., 1]) > 24).sum() + ((edge[..., 0] - edge[..., 2]) > 24).sum()
        g.key('b', 20)
        check(warm == 0 and e.wram()[0x490:0x4A0] == before, 'one at %d, %d: behind the box, and back after (%d)' % (x, y, warm))
    os.remove(OUT + 'yesno_people.state')


def story():
    for n in STORY:
        g = Game('q%02x' % n, 'f8%02xf2d0fff2d1' % n)             # YES: switch $d0, NO: $d1
        e = g.e
        for f in range(1500):
            e.run()
            if g.box():
                break
            if e.wram()[0x6DF] == 8 and f % 70 == 69:
                e.press('a', 3)
        W = e.wram()
        check(g.box() and not W[0x1AF55] and not W[0x1AF5C] and g.hand() == 0, 'question $%02x: box, hand, no portrait' % n)
        e.run(10)
        no = n & 1
        g.key('b' if no else 'a', 60)
        check(e.wram()[0x129A] & 3 == 1 + no and e.wram()[0x6DF] == 0, '  its %s' % ('NO' if no else 'YES'))



def vase():
    """a portrait's page, then the question: until 2026-12-30 what was under the portrait was not put
    back while the box was up: two strips of the map in the text, no lower edge, half a hand"""
    sys.path[:0] = [os.path.join(ROOT, 'test', 'v3'), os.path.join(ROOT, 'tools')]
    import trial_cecil as tc
    h = Game('hand', 'dc02')                                 # (first: there is one emulator at a time)
    h.until(h.box)
    h.e.run(20)
    hand = bytes(h.e.vram()[2 * 0x5F00:2 * 0x5F40])
    r = tc.Room(370, 'yesno_vase')
    r.go(5, 10)
    r.go(9, 5)
    g = Game.__new__(Game)
    e = g.e = r.e
    e.press('up', 3)
    faces = 0
    for _ in range(60):
        if not (e.wram()[0x6DF] == 8 and e.wram()[0x1AF55]):
            e.press('a', 3)
        for _ in range(25):
            e.run()
            faces += e.wram()[0x1AF55] != 0
        if faces:
            break
    e.press('a', 3)
    check(faces and g.until(g.box, 60) is not None, "the vase: a portrait's page, then the question")
    e.run(20)
    e.frame_png('build/test/v3/yesno_vase.png')
    a, W = g.pic(), e.wram()
    warm = (a[21:88, 4:236, 0] - a[21:88, 4:236, 2] > 12).sum() + (a[21:88, 4:236, 1] - a[21:88, 4:236, 2] > 12).sum()
    check(not W[0x1AF55] and not W[0x1AF5C] and not warm, 'nothing of the map in the text (%d)' % warm)
    low = [y for y in range(TOP + 30, TOP + 36) if g.white(y, y + 1, LEFT + 9, LEFT + 37).all()]
    check(bool(low), "the box's lower edge: line %s" % low)
    check(bytes(e.vram()[2 * 0x5F00:2 * 0x5F40]) == hand, "the hand's tiles as at the inn")
    e.press('b', 4)
    check(g.until(lambda: not g.box(), 40) is not None and g.hand() is None, 'answered: box and hand gone')


for act in {'inn': [inn], 'people': [people], 'story': [story], 'vase': [vase]}.get(sys.argv[2] if len(sys.argv) > 2 else '', [inn, people, story, vase]):
    act()
print('-> ok' if not bad else '-> %d BAD' % len(bad))
sys.exit(bool(bad))
