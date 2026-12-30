"""Every menu screen of the game as a picture, with the longest names and the largest numbers, on sheets to look at
(build/test/v3/pool/ma_<part>_NN.png, twice as large as life): main, items, magic, equip, status, order, config,
achievements, save, title, extra, bestiary, music, shop, fat, name, treasure.
Run from the repo root: python3 -I test/v3/menu_all.py [part ..]
"""
import ctypes
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
from PIL import Image, ImageDraw  # noqa: E402
from retro import Retro, CORES  # noqa: E402

OUT = 'build/test/v3/pool/'
PICS, CUTS, PALS = [], [], {}


def boot(ev, frames=1760):
    rom = OUT + 'ma.sfc'
    subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    global e
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    for f in range(frames):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()


def picture():
    was, e.flat = e.flat, False                              # (the windows' gradient too)
    w, h, d = e.rgb()
    e.flat = was
    return Image.frombytes('RGB', (w, h), bytes(d))


def snap(tag):
    W = e.wram()
    for g in range(4):                                       # (which palettes the windows' texts have)
        for a in range(0xA600 + 0x1000 * g, 0xAE00 + 0x1000 * g, 2):
            if (W[a + 1] & 0x1C) > 4:
                PALS.setdefault((g, W[a + 1] >> 2 & 7), tag)
    PICS.append((tag, picture()))


def cut(tag, box):
    CUTS.append((tag, picture().crop(box)))


def sheets(part):
    global PICS, CUTS
    for f in os.listdir(OUT):
        if f.startswith('ma_%s_' % part):
            os.remove(OUT + f)
    for kind, L, cols, rows, z in (('p', PICS, 3, 2, 2), ('c', CUTS, 6 if part in SMALL else 3, 0, 1 if part in SMALL else 2)):
        if not L:
            continue
        w, h = L[0][1].size
        rows = rows or max(1, 900 // (h * z + 12))
        for n in range(0, len(L), cols * rows):
            s = Image.new('RGB', (cols * (w * z + 4), rows * (h * z + 14)), (60, 0, 60))
            d = ImageDraw.Draw(s)
            for i, (t, q) in enumerate(L[n:n + cols * rows]):
                x, y = i % cols * (w * z + 4), i // cols * (h * z + 14)
                s.paste(q.resize((w * z, h * z), Image.NEAREST), (x, y + 12))
                d.text((x + 2, y), t, fill=(255, 255, 0))
            s.save(OUT + 'ma_%s_%s%02d.png' % (part, kind, n // (cols * rows)))
    print(part, len(PICS), 'pictures,', len(CUTS), 'cut out', {'BG%d pal %d' % (b'\x02\x01\x04\x03'[g], p): t for (g, p), t in PALS.items()}, flush=True)
    PALS.clear()
    PICS, CUTS = [], []


def press(k, n=1, w=26):
    for _ in range(n):
        e.press(k, 3)
        e.run(w)


def member(slot, cid, cls, status=bytes(4), hand=0x80, full=True):
    b = 0x1000 + 64 * slot
    e.poke(b, bytes((hand | cid, cls, 99)) + status)
    if full:
        e.poke(b + 7, (9999).to_bytes(2, 'little') * 2 + (999).to_bytes(2, 'little') * 2)
        e.poke(b + 15, bytes((99,)) * 10)
        e.poke(b + 0x37, (9999999).to_bytes(3, 'little'))
        e.poke(b + 0x30, bytes((0x6D, 0x7C, 0x9D, 0x61, 1, 0x24, 1)))


def party(ids=((11, 9), (16, 5), (17, 11), (18, 12), (20, 1)), wide=True):
    for k, (c, j) in enumerate(ids):
        member(k, c, j)
    e.poke(0x16A0, (9999999).to_bytes(3, 'little'))
    e.poke(0x16A3, bytes((59, 59, 99, 0)))
    if wide:
        e.poke(0x1500, bytes([0x58] * 6))                    # Cecil: WWWWWW


def bag(ids, n=99):
    b = b''.join(bytes((x & 255, n | (x >> 8) << 7)) for x in ids)
    e.poke(0x1440, b[:96].ljust(96, b'\0'))


def field():
    boot('fe2a080a00ff')
    party()
    bag(range(0xCE, 0xCE + 48))
    e.save_state(OUT + 'ma.state')


def menu(row=None):
    e.load_state(OUT + 'ma.state')
    e.run(2)


def into(row, who=None, w=90):
    press('x', 1, 90)
    press('down', row)
    press('a', 1, w)
    if who is not None:
        press('down', who)
        press('a', 1, w)


def main_():
    field()
    press('x', 1, 90)
    snap('main')
    press('b', 1, 90)
    for k, st in enumerate((bytes((0x80, 0, 0, 0)), bytes((0x40, 0, 0, 0)), bytes((0x3F, 0, 0, 0)), bytes((0, 0xFF, 0, 0)),
                            bytes((1, 0, 0, 0)))):
        e.poke(0x1003 + 64 * k, st)
    press('x', 1, 90)
    snap('main, ailments')
    press('b', 1, 90)
    for m in range(0, 0x17F, 1):                             # (the longest place names)
        pass
    menu()
    for k in (1, 2, 4):
        e.poke(0x1000 + 64 * k, bytes(2))
    press('x', 1, 90)
    snap('main, two')
    for r in range(9):
        press('down')
        snap('main, row %d' % ((r + 1) % 9))


def items():
    field()
    every = [n for n in range(1, 0xFE)] + list(range(0x100, 0x160))
    for g in range(0, len(every), 48):
        menu()
        ids = every[g:g + 48]
        bag(ids)
        into(0)
        press('up')
        snap('items %03x' % ids[0])
        press('down')
        for i in range(48):
            cut('%03x' % (ids[i] if i < len(ids) else 0), BOX['items'])
            press('right' if i % 2 == 0 else 'left')
            if i % 2:
                press('down')
            if i % 16 == 15:
                snap('items %03x + %d' % (ids[0], i + 1))
        if g == 0:
            press('a')
            press('a', 1, 60)
            snap('items: whom')


def magic():
    field()
    for lst, ids in ((0, range(1, 25)), (5, range(1, 25)), (6, range(25, 49)), (7, range(1, 25)), (9, range(49, 73))):
        e.poke(0x1560 + 24 * lst, bytes(ids))
    for k in range(13):
        e.poke(0x1560 + 24 * k, bytes((1 + 24 * (k % 3) + j) for j in range(24)))
    e.save_state(OUT + 'ma.state')
    for who in range(5):
        menu()
        into(1, who)
        snap('magic, %d' % who)
        for kind in range(3):
            press('a')
            snap('magic %d, kind %d' % (who, kind))
            if who == 2:
                for i in range(24):
                    cut('kind %d, %d' % (kind, i), BOX['items'])
                    press('right')
                    if i % 3 == 2:
                        press('down')
                snap('magic %d, kind %d, end' % (who, kind))
            if kind == 0:
                press('a', 1, 40)
                snap('magic %d: whom' % who)
                press('b')
            press('b')
            press('right')


def equip():
    field()
    bag([0x61, 0x24, 0x6D, 0x7C, 0x9D] + list(range(1, 0x60)))
    e.save_state(OUT + 'ma.state')
    for who in range(5):
        menu()
        into(2, who)
        snap('equip, %d' % who)
        press('a')
        for slot in range(5):
            press('a', 1, 40)
            snap('equip %d, slot %d' % (who, slot))
            press('down')
            snap('equip %d, slot %d, next' % (who, slot))
            press('b')
            press('down')
        press('b')
        press('right')
        snap('equip %d, remove' % who)
        press('right')
        snap('equip %d, best' % who)


def status():
    field()
    for g in (((11, 9), (16, 5), (17, 11), (18, 12), (20, 1)), ((1, 0), (3, 2), (4, 3), (5, 4), (7, 6)),
              ((8, 7), (9, 8), (14, 10), (19, 13), (2, 1))):
        menu()
        party(g, False)
        into(3, 0)
        for k in range(5):
            snap('status %d' % k)
            press('a', 1, 70)
            snap('status %d, page 2' % k)
            press('a', 1, 70)
            press('r', 1, 90)


def order():
    field()
    into(4)
    snap('order')
    press('a')
    press('down')
    snap('order, picked')


def config():
    field()
    into(6)
    snap('config')
    for r in range(7):
        snap('config, row %d' % r)
        press('a', 1, 40)
        snap('config, row %d, A' % r)
        for k in range(6):
            press('right')
            if k in (0, 5):
                snap('config, row %d, right %d' % (r, k + 1))
        press('b', 1, 90 if r == 6 else 40)
        press('down')


def achieve():
    field()
    into(7)
    snap('achievements, none')
    press('b', 1, 90)
    p = e.lib.retro_get_memory_data(0)
    ctypes.memmove(p + 0x4746, b'\xff\xff\xff\x07', 4)
    press('a', 1, 90)
    for i in range(27):
        cut('%d' % i, BOX['achieve'])
        if i % 5 == 0:
            snap('achievements %d' % i)
        press('down', 1, 16)
    snap('achievements, end')


def save():
    field()
    e.poke(0x1A02, bytes([1]))
    press('x', 1, 90)
    press('up')
    e.poke(0x1A02, bytes([1]))
    snap('save row')
    press('a', 1, 90)
    snap('save, empty')
    press('a', 1, 90)
    snap('saved')
    press('a', 1, 90)
    snap('save, used')
    press('a', 1, 60)
    snap('save over?')
    press('b')
    press('b', 1, 90)
    press('b', 1, 90)
    keep = bytes(e.sram())
    for tag, map_ in (('floor', (3, 1, 0x7F + 100)), ('baron', (3, 0, 0x2A))):
        pass
    return keep


def title():
    keep = bytearray(save())
    for f in range(4):                                       # a cleared game with everything
        b = 0x800 * f
        if keep[b + 0x7FE:b + 0x800] == b'\xe4\x1b':
            keep[b + 0x28C] |= 1
            keep[0x4400:0x4600] = b'\xff' * 0x200 if False else keep[0x4400:0x4600]
            for i in range(253):
                keep[0x2400 + b + 2 * i:0x2402 + b + 2 * i] = (999).to_bytes(2, 'little')
            a = c = 0
            for k in range(0x7FA):
                a += (keep[b + k] | keep[b + k + 1] << 8) + c
                c, a = a >> 16, a & 0xFFFF
            keep[b + 0x7FC:b + 0x7FE] = a.to_bytes(2, 'little')
    e.lib.retro_reset()
    e.run(1)
    ctypes.memmove(e.lib.retro_get_memory_data(0), bytes(keep), len(keep))
    e.run(1100)
    snap('title')
    press('start', 1, 40)
    snap('title menu')
    e.save_state(OUT + 'mt.state')
    press('a', 1, 90)
    snap('load')
    press('b', 1, 60)
    e.load_state(OUT + 'mt.state')
    press('down')
    press('a', 1, 40)
    snap('extra')
    e.save_state(OUT + 'mx.state')
    press('a', 1, 90)
    snap('extra, 1')
    press('a', 1, 120)
    snap('extra, 1, A')
    for k in range(29):
        if k:
            press('r', 1, 40)
        snap('list %d' % k)
    e.load_state(OUT + 'mx.state')
    press('down')
    press('a', 1, 90)
    snap('extra, 2')
    press('down', 17, 8)
    snap('extra, 2, 17 down')
    press('down', 30, 8)
    snap('extra, 2, end')


def bestiary():
    field()
    p = e.lib.retro_get_memory_data(0)
    for i in range(253):
        ctypes.memmove(p + 0x4400 + 2 * i, (9999).to_bytes(2, 'little'), 2)
    into(6)
    press('up')
    press('a', 1, 90)
    snap('bestiary')
    press('a', 1, 120)
    for i in range(int(os.environ.get('BEASTS', 253))):
        cut('%d' % (i + 1), BOX['beast'])
        press('a', 1, 40)
        cut('%d b' % (i + 1), BOX['beast'])
        press('a', 1, 40)
        if i % 42 == 0:
            snap('monster %d' % (i + 1))
        press('r', 1, 50)


def shop():
    for n in eval(os.environ.get('SHOPS', 'range(46)')):
        boot('fe2a080a00ed%02xff' % n, 1340)
        for f in range(900):
            party()
            bag(range(1, 45))
            e.run()
            if e.wram()[0x1B75] == 5 and e.wram()[0x1B59] and e.wram()[0x188] == 0x0F and f > 60:
                break
        e.run(6)
        press('a', 1, 40)
        snap('shop %d, buy' % n)
        if n in (0, 3, 12):
            press('a', 1, 40)
            snap('shop %d, how many' % n)
            press('right', 1)
            press('up', 9, 6)
            snap('shop %d, many' % n)
            press('a', 1, 60)
            snap('shop %d, bought' % n)
            press('a', 1, 40)
            press('b')
            press('b')
            press('right')
            press('a', 1, 40)
            snap('shop %d, sell' % n)
            press('a', 1, 40)
            snap('shop %d, sell, how many' % n)


def fat():
    for ev, tag in (('d4', 'fat'), ('f800d9fff101', 'name')):
        boot('fe2a080a00%sff' % ev, 1340)
        for f in range(900):
            party()
            bag(range(0x10C, 0x13C))
            e.run()
            if f > 500:
                break
        snap(tag)
        press('a', 1, 60)
        snap(tag + ', A')
        press('a', 1, 60)
        snap(tag + ', A A')
        press('down', 2)
        press('right')
        press('a', 1, 60)
        snap(tag + ', on')
        press('b', 1, 60)
        press('down')
        press('a', 1, 60)
        snap(tag + ', other')


def treasure():
    boot('fe0f170800ff')
    party()
    bag(range(0x10C, 0x13C), 1)
    for k in ('up', 'a', 'a'):
        press(k, 1, 40)
    e.run(60)
    snap('treasure')
    for k in ('a', 'a', 'a', 'a', 'left', 'down', 'a'):
        press(k, 1, 40)
        snap('treasure, %s' % k)


BOX = {'items': (8, 186, 248, 222), 'achieve': (8, 170, 248, 222), 'beast': (0, 0, 256, 224)}
SMALL = {'bestiary'}
PARTS = {'main': main_, 'items': items, 'magic': magic, 'equip': equip, 'status': status, 'order': order, 'config': config,
         'achieve': achieve, 'title': title, 'bestiary': bestiary, 'shop': shop, 'fat': fat, 'treasure': treasure}
if __name__ == '__main__':
    for q in [a for a in sys.argv[1:] if a in PARTS] or PARTS:
        PARTS[q]()
        sheets(q)
