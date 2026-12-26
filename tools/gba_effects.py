"""Advance's battle effects for ex/eff9.asm (docs/notes/gba_effects.md).

tools/gba_effects.json says, in numbers, which of the ROM's drawings and palettes each
attack has and which of their tiles are where and when; the art is taken from the ROM here.
An attack: a sheet of up to 128 object tiles for $180-$1FF, a palette, pictures made of
16 x 16 and 8 x 8 sprites, how long each stays, how light the scenery is.

Usage: python3 -I gba_effects.py <gba> <out dir>    -> eff9.asm, eff9_<n>.bin
"""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gba_lz import lz77  # noqa: E402

LIST, END = 0x106238, 0x106B70
COMMON = 0x1E81D0, 0x1E8580                     # the battle's common drawing and its colours (the wall)
TINTS = 0x1E7CC4                                # 8 palettes: the shades who is hit is seen in
BANKS, ROOM = 24, 0x7F00
SHAKE = {"28", "55"}                                # the ground shakes (Quake)
MARK = bytes.fromhex("10325476" + "00" * 24 + "98badcfe")     # the tile that ends most drawings
SPRITES = 72                                    # 16-87 (btlgfx/sprite.asm ResetAnimSprites)


def snes(b):
    """an Advance tile (4 bits a pixel) as the SNES's"""
    out = bytearray(32)
    for y in range(8):
        for x in range(8):
            c = b[y * 4 + x // 2] >> 4 * (x & 1) & 15
            for p in range(4):
                if c >> p & 1:
                    out[(p >> 1) * 16 + 2 * y + (p & 1)] |= 0x80 >> x
    return bytes(out)


class Sheet:
    """128 tiles (the weapons' hits: 96), 16 a row, taken as 2 x 2 or alone. The very last
    stays empty: the places nobody has in the party are drawn with it ($1FF)"""

    def __init__(self, tiles=128):
        self.t, self.big, self.one, self.free, self.n = {}, {}, {}, [], 0
        self.end = tiles // 4 - 1

    def square(self):
        k, self.n = self.n, self.n + 1
        if k > self.end:
            raise OverflowError
        a = (k // 8 * 32) + k % 8 * 2
        return [a, a + 1, a + 16, a + 17][:4 - (k == self.end)]

    def put(self, tiles):
        kind = self.big if len(tiles) == 4 else self.one
        if tiles not in kind and len(tiles) == 1:       # (one of a square's will do)
            for a, b in self.t.items():
                if b == tiles[0]:
                    kind[tiles] = a
                    break
        if tiles not in kind:
            if len(tiles) == 4:
                at = self.square()
                if len(at) < 4:
                    raise OverflowError
            else:
                self.free = self.free or self.square()
                at = [self.free.pop(0)]
            for a, b in zip(at, tiles):
                self.t[a] = b
            kind[tiles] = at[0]
        return kind[tiles]

    def data(self):
        rows = (max(self.t) // 16 // 2 + 1) * 2
        return b"".join(self.t.get(a, bytes(32)) for a in range(rows * 16))


def build(e, draw, wide=False, tiles=128):
    """-> (sheet, [picture: [(x, y, tile, flip | 1 for 16 x 16)]]); wide: strips of 8 as
    16 x 16 with nothing in the other half (more tiles, fewer sprites)"""
    sh, cut = Sheet(tiles), [None] * len(e["parts"])
    # (the big ones first: their tiles serve the small ones too)
    for n, (w, h, flip, d, t, _) in sorted(enumerate(e["parts"]), key=lambda v: (min(v[1][:2]) < 16, v[0])):
        nums = t if isinstance(t, list) else range(t, t + w * h // 64)
        tiles = [draw[e["draw"][d]][32 * k:32 * k + 32] if k >= 0 else b"" for k in nums]
        tiles = [snes(b) if len(b) == 32 else bytes(32) for b in tiles]
        out, cw = [], w // 8
        step = 16 if w >= 16 and h >= 16 else 8
        if wide and step == 8 and max(w, h) >= 16:
            none = bytes(32)
            for q in range(0, max(w, h), 16):
                k = q // 8
                b = (tiles[k], tiles[k + 1], none, none) if h == 8 else (tiles[k], none, tiles[k + 1], none)
                if any(any(z) for z in b):      # (turned over, the empty half comes first)
                    x, y = (q, 0) if h == 8 else (0, q)
                    out.append((w - 16 - x if flip & 1 else x, h - 16 - y if flip & 2 else y, sh.put(b),
                                (flip & 1) << 6 | (flip >> 1 & 1) << 7 | 1))
            cut[n] = out
            continue
        for y in range(0, h, step):
            for x in range(0, w, step):
                at = y // 8 * cw + x // 8
                b = tuple(tiles[at + q] for q in ((0, 1, cw, cw + 1) if step == 16 else (0,)))
                if not any(any(q) for q in b):
                    continue
                px = w - step - x if flip & 1 else x
                py = h - step - y if flip & 2 else y
                out.append((px, py, sh.put(b), (flip & 1) << 6 | (flip >> 1 & 1) << 7 | (step == 16)))
        cut[n] = out
    pics = [[(x + a, y + b, t, f) for k, x, y in p for a, b, t, f in cut[k]] for p in e["pics"]]
    if e["kind"] == "flies":                    # x: how far on the way (of 256) and what is left
        (tx, ty), (ax, ay), pics = e["target"], (40, 68), []        # over; y: off that line
        for p in e["pics"]:
            pics.append([])
            for k, x, y in p:
                w, h = e["parts"][k][:2]        # (all pieces of an object as its middle)
                w = max(0, min(255, round(256 * (x + w / 2 - ax) / (tx - ax))))
                for a, b, t, f in cut[k]:
                    half = 8 if f & 1 else 4
                    side = max(-128, min(127, round(x + a + half - ax - (tx - ax) * w / 256)))
                    pics[-1].append((side * 256 + w, round(y + b + half - (ay + (ty - ay) * w / 256)), t, f))
    if max(map(len, pics)) > SPRITES:
        raise OverflowError
    return sh.data(), pics


def steps(rows):
    """(what, frames), 1-250 frames each; 0 frames: the end"""
    out = bytearray()
    for v, k in rows:
        while k:
            out += bytes((v, min(k, 250)))
            k -= min(k, 250)
    return bytes(out) + b"\xff\0"


NONE9, END9 = 255, 254                          # a hit's frame: nothing; it is over


def recolour(b, to):
    """an Advance tile in other colours (to: its 16 numbers)"""
    return bytes(to[v & 15] | to[v >> 4] << 4 for v in b)


def weapons(js, draw, pal, store):
    """-> lines: Hit9Of (4 bytes an item: drawing, palette, hit, its palette), Hit9Ptrs, Hit9Pal"""
    rows, asm, ptrs, at = {}, [], [], {}
    words = lambda i: struct.unpack("<16H", pal[i])        # noqa: E731
    maps = []
    for i, h in enumerate(js["hits"]):
        ps = [words(v[3]) for v in js["of"].values() if v[2] == i + 1]
        cols = list(h["cols"])
        to = {c: 8 + k for k, c in enumerate(cols)}
        if len(cols) > 8:                       # (the two that are most alike are one)
            rgb = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31)     # noqa: E731
            pairs = [(sum(abs(x - y) for x, y in zip(rgb(ps[0][a]), rgb(ps[0][b]))), a, b) for a in cols for b in cols if a < b]
            _, a, b = min(pairs)
            cols.remove(b)
            to = {c: 8 + k for k, c in enumerate(cols)}
            to[b] = to[a]
        maps.append(cols)
        ds = {d: recolour(draw[d], [to.get(c, 0) for c in range(16)]) for d in h["draw"]}
        e = dict(h)
        try:
            sheet, pics = build(e, ds, tiles=96)
        except OverflowError:
            sheet, pics = build(e, ds, True, 96)
        assert len(sheet) <= 96 * 32 and max(map(len, pics)) <= 40, (i, len(sheet))
        blob = [struct.pack("<B", len(p)) + b"".join(struct.pack("<hbBB", x, max(-128, min(127, y)), 0xA0 + t, f) for x, y, t, f in p)
                for p in pics]
        off, table = 14 + 2 * len(pics), b""
        for b in blob:
            table += struct.pack("<H", off)
            off += len(b)
        rec = struct.pack("<HBbHHH", len(sheet), 0, 0, off, 0, 14) + bytes((h["back"], 0, 0, 0))
        rec += table + b"".join(blob) + bytes(NONE9 if not pics[t] else t for t in h["time"]) + bytes([END9]) * (64 - len(h["time"]))
        (ri, ro), (si, so) = store(rec, "h"), store(sheet, "h")
        ptrs.append("        .faraddr Eff9_%d + $%04x, Eff9_%d + $%04x" % (ri, ro, si, so))

    def row(v):
        return rows.setdefault(tuple(v), len(rows))
    of = {}
    for n, (gfx, p, hit, hp) in js["of"].items():
        n = int(n, 16)
        n += 16 * (n >= 0xFC)                   # (ids + $10: gba_data.py)
        w = row(words(p)[:8])
        q = words(hp)
        of[n] = (gfx & 255 if gfx < 26 else 255, w, hit, row([q[c] for c in maps[hit - 1]] + [0] * (8 - len(maps[hit - 1]))) if hit else 0)
    asm += ["Hit9Of:"] + ["        .byte   $%02x,$%02x,$%02x,$%02x" % of.get(n, (255, 255, 0, 0)) for n in range(0x155)]
    asm += ["Hit9Ptrs:"] + ptrs
    # the blow's sound, where it is but one (0: its kind says, or its animation)
    snd = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_hit_sounds.json")))
    snd = {n + 16 * (n >= 0xFC): v[0] for n, v in ((int(k, 16), v) for k, v in snd.items()) if len(v) == 1}
    asm += ["Hit9Snd:                                ; (an item)"] + ["        .byte   $%02x" % snd.get(n, 0) for n in range(0x155)]
    # the SNES's palettes of weapons -> Advance's (the weapons they share say so)
    prop = [int(v, 16) for ln in open("btlgfx/data/weapon_anim_prop.asm") if ".byte" in ln
            for v in re.findall(r"\$([0-9a-fA-F]{2})\b", ln)]
    twin = {}
    for n, v in of.items():
        if n < 0x60:
            twin.setdefault(prop[4 * n], []).append(v[1])
    asm += ["Weap9Of:"] + ["        .byte   $%02x" % (max(set(twin[k]), key=twin[k].count) if k in twin else 255) for k in range(64)]
    asm += ["Hit9Pal:"] + ["        .word   " + ",".join("$%04x" % c for c in r) for r in rows]
    assert len(rows) < 255
    return asm


def main():
    gba, outdir = sys.argv[1:3]
    g = open(gba, "rb").read()
    u32 = lambda p: struct.unpack_from("<I", g, p)[0]  # noqa: E731
    draw, pal = [], []
    for p in range(LIST, END, 4):
        a = u32(p) - 0x8000000
        if 0 < a < len(g):
            if g[a] == 0x10:
                d = lz77(g, a)
                draw.append(d[8:-32] if d[-32:] == MARK else d[8:])
            elif g[a:a + 4] == b"\3\0\0\0":
                pal.append(g[a + 8:a + 40])
    draw.append(lz77(g, COMMON[0])[8:])
    pal.append(g[COMMON[1] + 8:COMMON[1] + 40])
    js = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_effects.json")))
    banks, left = [bytearray() for _ in range(BANKS)], []
    asm = ["; made by tools/gba_effects.py from the GBA ROM: do not commit", "", '.segment "ex_eff"', "Eff9Ptrs:"]
    where, sheets, body = {}, {}, []

    def store(b, name):
        i = next(i for i in range(BANKS) if len(banks[i]) + len(b) <= ROOM)
        at = len(banks[i])
        banks[i] += b
        return i, at
    sounds = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_effect_sounds.json")))
    adds = [(0, 0, 0)]                          # the washes: colours added to the scenery's
    todo = [(n, e) for n, e in js.items() if not isinstance(e, str)]
    todo += [(n + "m", dict(e["mon"], kind="target" if n == "c1" else "as it is")) for n, e in todo if "mon" in e]
    for n, e in todo:
        summon = 0x4D <= int(n[:2], 16) < 0x5E  # (the figure is there already, and the field dark)
        if summon:
            light = [[16, sum(k for _, k in e["time"])]]
            if e["wash"]:
                light = []
                for c, k in e["wash"]:
                    if tuple(c) not in adds:
                        near = min(adds, key=lambda a: sum(abs(x - y) for x, y in zip(a, c)))
                        if sum(abs(x - y) for x, y in zip(near, c)) <= 2:
                            c = near
                        else:
                            adds.append(tuple(c))
                    light.append([64 + adds.index(tuple(c)), k])
            e = dict(e, before=0, light=light)
        try:
            try:
                sheet, pics = build(e, draw)
            except OverflowError:
                sheet, pics = build(e, draw, True)
        except OverflowError:
            left.append(n)
            continue
        if sheet not in sheets:
            sheets[sheet] = store(sheet, n)
        si, so = sheets[sheet]
        # head 16: sheet (bank index, offset), its size, kind, up; then the lists' offsets
        lists = bytearray()
        head = 16
        ptab = head
        blob = [struct.pack("<B", len(p)) + b"".join(struct.pack("<hbBB", x, max(-128, min(127, y)), 0x80 + t, f) for x, y, t, f in p)
                for p in pics]
        off, table = head + 2 * len(pics), b""
        for b in blob:
            table += struct.pack("<H", off)
            off += len(b)
        if len(e["pal"]) > 1:                   # (picture 254: the second palette)
            t, row = 0, []
            for p, k in e["time"]:
                if t < e["swap"] < t + k:
                    row += [[p, e["swap"] - t], [254, 1], [p, t + k - e["swap"] - 1]]
                else:
                    row += [[254, 1]] * (t == e["swap"]) + [[p, k - (t == e["swap"])]]
                t += k
            e = dict(e, time=[q for q in row if q[1]])
        # (the pause before it is in part the time its tiles take: 512 bytes a frame)
        # (a sound of Advance's before the first picture: time for it)
        lead = max([0] + [-t for k in js if k == n[:2] or js[k] == n[:2] for t, _ in sounds.get(k, [])])
        e = dict(e, before=max(e["before"], lead))
        early = min(e["before"], len(sheet) // 512 + 1)
        time = steps(([[255, e["before"] - early]] if e["before"] > early else []) + e["time"])
        li = [list(v) for v in e["light"]]
        if early and li[0][1] > early:
            li[0][1] -= early
        light = steps(li)
        rec = struct.pack("<HBbHH", len(sheet), ("target", "field", "flies", "as it is").index(e["kind"]), e["up"], off, off + len(time)) + struct.pack("<H", ptab) + bytes((e["tint"] & 255, n[:2] in SHAKE)) + struct.pack("<H", 32 * e["pal"][-1])
        first = 0                               # (steps before the first picture)
        for k in range(0, len(time), 2):
            if time[k] < 254 or not time[k + 1]:
                break
            first += time[k + 1]
        assert first <= 64, (n, first)
        assert first + early <= 64, (n, first, early)
        rec += bytes((64 - first - early, early))   # (the sounds' clock, before and after the tiles)
        assert len(rec) == head
        lists = rec + table + b"".join(blob) + time + light
        where[n] = (store(bytes(lists), n), (si, so), e["pal"][0])
    for k in range(194):
        n = "%02x" % k
        n = js[n] if isinstance(js.get(n), str) else n
        if n in where:
            (ri, ro), (si, so), p = where[n]
            asm.append("        .faraddr Eff9_%d + $%04x, Eff9_%d + $%04x, Eff9Pal + %d" % (ri, ro, si, so, 32 * p))
        else:
            asm.append("        .faraddr 0, 0, 0")
    # the sounds: when (64: with the first picture), which
    asm.append("Eff9SndTab:")
    at, lst = {(): 0}, [255]
    for k in range(194):
        row = tuple(min(254, max(0, t + 64)) if q == 0 else s for t, s in sounds.get("%02x" % k, []) for q in (0, 1))
        if row not in at:
            at[row] = len(lst)
            lst += list(row) + [255]
        asm.append("        .word   %d" % at[row])
    asm.append("Eff9Snd:")
    asm += ["        .byte   " + ",".join("$%02x" % v for v in lst[i:i + 16]) for i in range(0, len(lst), 16)]
    asm.append("Eff9Mon:                                ; on monsters: another one (number, as Eff9Ptrs)")
    for k in range(194):
        n = "%02xm" % k
        if n in where:
            (ri, ro), (si, so), p = where[n]
            asm.append("        .byte $%02x" % k)
            asm.append("        .faraddr Eff9_%d + $%04x, Eff9_%d + $%04x, Eff9Pal + %d" % (ri, ro, si, so, 32 * p))
    asm.append("        .byte 0")
    assert len(adds) <= 96, len(adds)
    asm.append("Eff9Add:")
    asm += ["        .byte   %d,%d,%d" % a for a in adds]
    asm += weapons(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_hits.json"))), draw, pal, store)
    asm.append("Eff9Tint:")
    asm += ["        .word   " + ",".join("$%04x" % v for v in struct.unpack_from("<16H", g, TINTS + 32 * i)) for i in range(8)]
    asm.append("Eff9Pal:")
    asm += ["        .word   " + ",".join("$%04x" % v for v in struct.unpack("<16H", p)) for p in pal]
    for i, b in enumerate(banks):
        open(os.path.join(outdir, "eff9_%d.bin" % i), "wb").write(b)
        asm += ['.segment "ex_eff%d"' % i, 'Eff9_%d: .incbin "../build/u/eff9_%d.bin"' % (i, i)]
    open(os.path.join(outdir, "eff9.asm"), "w").write("\n".join(asm) + "\n")
    print("effects: %d of %d attacks, %d bytes; the SNES's own: %s" % (
        sum(1 for k in js if (js[k] if isinstance(js[k], str) else k) in where), len(js), sum(map(len, banks)), " ".join(left)))


if __name__ == "__main__":
    main()
