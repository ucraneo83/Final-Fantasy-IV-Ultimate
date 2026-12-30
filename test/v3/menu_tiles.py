"""The menus' letters stay what they are, however long one scrolls (ex/menu_vwf.asm Sweep): the achievements gone
through three times, down one by one and up again: the title and the count are the same picture at every row, and
each page looks each time as it did the first time. (Until w72 the 21st row down made the title a piece of a
description: the pool of 512 letter tiles was empty, and tiles on the screen were given away.) The bestiary's hand is
on its row in every frame the list can be seen; behind grey words the windows' shades change no more than two lines
from where they change beside them (ex/grad9.asm; until w72 up to five).

  python3 -I test/v3/menu_tiles.py [rom]
"""
import ctypes
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3']
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/mtiles'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, OUT + '.sfc', 'fe2a080a00ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], OUT + '.sfc', 'build/test/v3')
e.flat, bad = False, 0
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()


def ok(good, what):
    global bad
    print('ok  ' if good else 'BAD ', what, flush=True)
    bad += not good


def press(k, n=1, w=16):
    for _ in range(n):
        e.press(k, 3)
        e.run(w)


def look():
    w, h, d = e.rgb()
    return np.frombuffer(bytes(d), np.uint8).reshape(h, w, 3).astype(int)


press('x', 1, 90)
ctypes.memmove(e.lib.retro_get_memory_data(0) + 0x4746, b'\xff\xff\xff\x07', 4)
press('down', 7)
press('a', 1, 90)
a = look()
ok((a[..., 2] > 100).mean() > .5, 'the list is there: %d%% of the picture is a window' % (100 * (a[..., 2] > 100).mean()))
top, pages, wrong, other = look()[8:26, 16:248].copy(), {}, set(), set()
for n, k in enumerate(['down'] * 54 + ['up'] * 54 + ['r', 'l', 'r', 'r'] * 9):
    row = 0 if not n else row
    if k in ('down', 'up'):
        row = (row + (1 if k == 'down' else -1)) % 27
    else:
        t = row // 5 * 5 + (5 if k == 'r' else -5)
        row = 0 if t > 26 else 25 if t < 0 else t
    press(k, 1, 20)
    a = look()
    if (a[8:26, 16:248] != top).any():
        wrong.add(n)
    now = a[30:220, 60:248]                                  # (without the hand, which blinks nowhere here)
    if (pages.setdefault(row, now.copy()) != now).any():
        other.add(n)
ok(not wrong, 'the title through %d steps: another picture at %s' % (n + 1, sorted(wrong)[:8]))
ok(not other and len(pages) == 27, 'the %d rows, each the same every time: not at %s' % (len(pages), sorted(other)[:8]))

press('b', 1, 90)
press('up')
press('a', 1, 90)
press('up')                                                  # Config: Bestiary
e.press('a', 3)
hands, dark = set(), False
for f in range(150):
    e.run()
    a = look()
    dark = dark or a.max() == 0
    if dark and a.max() > 40:                                # (the list, coming up)
        hands.add(tuple(e.oam()[0:2]) if hasattr(e, 'oam') else tuple(e.wram()[0x300:0x302]))
ok(len(hands) == 1, "the bestiary: the hand at %s while it is to be seen" % sorted(hands))

# every monster's two pages: the right side of their window has no gap
p = e.lib.retro_get_memory_data(0)
for at in [*range(0x4400, 0x4600, 2), *range(0x4710, 0x4746, 2)]:  # (the kills go by Advance's number, 256 on are apart)
    ctypes.memmove(p + at, (9999).to_bytes(2, 'little'), 2)
press('b', 1, 120)
press('a', 1, 120)
press('a', 1, 120)
gaps, slow = [], 0
for i in range(253):
    for page in 'ab':
        a = look()
        if (a[8:212, 254] != 255).any():
            gaps.append('%d%s' % (i + 1, page))
        press('a', 1, 34)
    if e.wram()[0x1b80] != i:
        gaps.append('%d: not this one' % (i + 1))
    if i == 252:
        break
    e.press('r', 3)
    for f in range(240):                                     # (the cursor moves at once; the picture after it)
        e.run()
        if e.wram()[0x1b80] != i:
            break
    slow = max(slow, f)
    e.run(70)
ok(not gaps, "the bestiary's 253 entries: %d pages with a gap in the window's side: %s" % (len(gaps), gaps[:6]))

# the shades behind grey words: Magic, a list that cannot be used here
e = Retro(CORES['.sfc'], OUT + '.sfc', 'build/test/v3')
e.flat = False
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.poke(0x1000, bytes((0x80 | 16, 5)))
e.poke(0x1560 + 24 * 7, bytes(range(1, 25)))
press('x', 1, 90)
press('down')
press('a', 1, 60)
press('a', 1, 90)
a = look()


def steps(x):
    c = [tuple(v) for v in a[74:180, x]]
    return {c[i]: i for i in range(len(c)) if c[i][2] > 90 and max(c[i][:2]) < 70 and (not i or c[i] != c[i - 1])}


side, lag = steps(14), []
W = e.wram()
for y in range(10, 22):                                      # (cells with a grey word, their free lines)
    for x in range(4, 28):
        if W[0xB601 + 64 * y + 2 * x] >> 2 & 7 == 1:
            c = [tuple(v) for v in a[8 * y - 1:8 * y + 7, 8 * x + 7]]
            b = [tuple(v) for v in a[8 * y - 1:8 * y + 7, 14]]
            lag.append(max(sum(p != q for p, q in zip(c, b) if p[2] > 90 and max(p[:2]) < 70), 0))
ok(len(lag) > 40 and max(lag) <= 2 and len(side) > 8, 'grey words: %d cells, at the most %d lines of another shade' % (len(lag), max(lag or [99])))
# the portraits' five palettes stay theirs in every screen (until w73 the arrows of Equipment had the fifth one)
press('b', 3, 90)
for k, (c, j) in enumerate(((11, 9), (16, 5), (17, 11), (18, 12), (20, 1))):
    e.poke(0x1000 + 64 * k, bytes((0x80 | c, j, 50, 0, 0, 0, 0)) + (999).to_bytes(2, 'little') * 4)
press('x', 1, 90)
faces, lost = e.wram()[0xA160:0xA200], []
ok(all(faces[32 * k:32 * k + 32].strip(b'\0') for k in range(5)), 'five portraits have their palettes')
for row, name in ((1, 'Magic'), (2, 'Equipment'), (3, 'Status')):
    for who in range(5):
        press('down', row)
        press('a', 1, 60)
        press('down', who)
        press('a', 1, 90)
        now = e.wram()[0xA160:0xA200]
        lost += ['%s, %d: palette %d' % (name, who, 3 + k) for k in range(5) if now[32 * k:32 * k + 32] != faces[32 * k:32 * k + 32]]
        press('b', 1, 90)
        press('b', 1, 90)
        press('b', 1, 90)
        press('x', 1, 90)
ok(not lost, 'the portraits keep their colours in Magic, Equipment and Status: %s' % lost[:5])
# no two windows of a screen share a row side by side of nothing: the lower one's light would show in the upper one
import glob  # noqa: E402
import re  # noqa: E402
TOGETHER = [('TrGotWindow', 'TrBagWindow', 'ShDescWindow'), ('TrGotWindow', 'TrAskWindow', 'ShDescWindow'),
            ('ShBarWindow', 'ShBagWindow', 'ShDescWindow'), ('ShBarWindow', 'ShBag2Window', 'ShList2Window', 'ShDescWindow'),
            ('ShBarWindow', 'ShListWindow', 'ShPartyWindow', 'ShDescWindow'), ('I9BarWindow', 'I9FrameWindow', 'I9DescWindow'),
            ('E9BarWindow', 'E9CharWindow', 'E9ListWindow', 'E9DescWindow'), ('S9TopWindow', 'S9PageWindow'),
            ('MgKindWindow', 'MgListWindow', 'I9DescWindow'), ('StFaceWindow', 'StBarWindow', 'FtListWindow', 'I9DescWindow'),
            ('Cfg9TitleWindow', 'Cfg9MainWindow', 'Cfg9HelpWindow'), ('B9TitleWindow', 'B9SlainWindow', 'B9ListWindow', 'B9KeyWindow')]
rows = {m[1]: (int(m[2]), int(m[2]) + int(m[3]) + 1) for f in glob.glob('menu/*9.asm')
        for m in re.finditer(r'(\w+):\s+def_window \d+,(\d+),\d+,(\d+)', open(f).read())}
both = [(a, b) for t in TOGETHER for a, b in zip(t, t[1:]) if rows[b][0] <= rows[a][1]]
ok(not both, 'windows one above the other share no row: %s' % both)
print('the longest wait for R: %d frames' % slow)
print('-> ok' if not bad else '-> %d BAD' % bad)
