"""The summons (FF4 Advance): the SNES's summon sprites, tile for tile, with
Advance's pictures: the Lunar ones the Grimoires call (its Lunar monsters: the
same drawings in other colours) and Rydia's own, which Advance painted anew in 16
colours (until w73 they were the SNES's, in 8).

Each summon's sprite is the SNES's own layout (btlgfx/data/summon_tilemap.asm,
summon_frame.asm): 8x8 tiles at places in a 16-tile wide sheet, frames made of
16x16 sprites, mirrored. Every tile's place in the picture gives the pixels of
Advance's; the three palettes become one of 15 colours.

Writes build/u/lunar9.asm: Lunar9_n (4bpp tiles in the order of
SummonTilemap's), LunarPal9 (16 colours each), LunarPtr9 / LunarNum9.

Usage: python3 -I tools/gba_lunar.py <gba> <outdir> [--png out.png]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_ai  # noqa: E402
import gba_monsters as gm  # noqa: E402

# Grimoires LO, LL, LA, LS, LI, LR, LT, LB, LD: (summon, Lunar monster)
LUNAR = [(0x0B, None), (0x0C, None), (0x0D, None), (0x05, None), (0x07, None),
         (0x06, None), (0x08, None), (0x10, None), (0x09, None)]
# formations: 729 Bahamut 730 Leviathan 731 Odin 732 Asura 733 Dragon 734 Ifrit 735 Ramuh ..
NAMES = {0x0B: "Lunar Odin", 0x0C: "Lunar Leviathan", 0x0D: "Lunar Asura", 0x05: "Lunar Shiva",
         0x07: "Lunar Ifrit", 0x06: "Lunar Ramuh", 0x08: "Lunar Titan", 0x10: "Lunar Bahamut", 0x09: "Lunar Dragon"}


# Rydia's own summons, by the SNES's number: Advance's pictures (numbers of its graphics
# table). The three faces of Asura are three summons on one set of tiles.
OWN = [("Goblin", [0]), ("Bomb", [85]), ("Cockatrice", [36]), ("Mindflayer", [63]), ("Chocobo", [305, 306]),
       ("Shiva", [307, 308]), ("Ramuh", [311, 312]), ("Ifrit", [309, 310]), ("Titan", [272, 303]), ("Dragon", [325]),
       ("Sylph", [313, 337, 338]), ("Odin", [188, 295, 296]), ("Leviathan", [189, 297]), ("Asura 1", [192, 300, 301]),
       ("Asura 2", [192, 300, 301]), ("Asura 3", [192, 300, 301]), ("Bahamut", [190, 298])]


def records(path):
    """{number: bytes} of a ripped table whose equal records share labels."""
    out, cur = {}, []
    for line in open(path):
        m = re.match(r"\w+_([0-9a-f]{4}):", line)
        if m:
            if cur and out[cur[-1]]:
                cur = []
            cur.append(int(m[1], 16))
            out[cur[-1]] = []
        elif ".byte" in line:
            for v in re.findall(r"\$([0-9a-f]{2})\b", line):
                for k in cur:
                    out[k].append(int(v, 16))
    return out


def table(path, label, n):
    t = open(path).read()
    t = t[t.index("\n" + label + ":") + len(label) + 2:]
    return [int(v, 16) for v in re.findall(r"\$([0-9a-f]{2})\b", re.sub(r"@\w+:", "", t))[:n]]


def tile3(b):
    return [sum(((b[2 * y + p] if p < 2 else b[16 + y]) >> (7 - x) & 1) << p for p in range(3))
            for y in range(8) for x in range(8)]


def used(which, s):
    """The frames of summon s (the mist dragon's second one is never shown)."""
    return list(dict.fromkeys(which[4 * s:4 * s + 4]))[:1 if s == 9 else 4]


def quantize(count):
    """{colour: pixels} -> {colour: one of at most 15}"""
    rgb = lambda c: (c & 31, c >> 5 & 31, c >> 10 & 31)  # noqa: E731
    group = {c: [c] for c in count}
    while len(group) > 15:
        best = None
        ks = sorted(group)
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                na, nb = (sum(count[c] for c in group[k]) for k in (a, b))
                d = sum(w * (x - y) ** 2 for w, x, y in zip((3, 6, 1), rgb(a), rgb(b))) * na * nb / (na + nb)
                if best is None or d < best[0]:
                    best = d, a, b, na, nb
        _, a, b, na, nb = best
        members = group.pop(a) + group.pop(b)
        n = sum(count[c] for c in members)
        mean = [round(sum(rgb(c)[k] * count[c] for c in members) / n) for k in range(3)]
        key = mean[0] | mean[1] << 5 | mean[2] << 10
        group[key] = members + group.pop(key, [])
    return {c: k for k, v in group.items() for c in v}


def convert(g):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data = os.path.join(here, "btlgfx", "data")
    maps, frames = records(os.path.join(data, "summon_tilemap.asm")), records(os.path.join(data, "summon_frame.asm"))
    gfx = records(os.path.join(here, "btlgfx", "gfx", "monster_gfx5.asm"))
    which = table(os.path.join(here, "btlgfx", "btlgfx_data.asm"), "_13fa9d", 68)
    size = table(os.path.join(here, "btlgfx", "btlgfx_data.asm"), "SummonSpritePosTbl", 68)
    names = lunar_ids(g)
    out = []
    for s, name, ids in [(s, NAMES[s], gba_ai.pictures(names[NAMES[s]])) for s, _ in LUNAR] + \
            [(s, *o) for s, o in enumerate(OWN)]:
        w, h = size[4 * s + 2:4 * s + 4]
        order = [(n, v) for n, v in enumerate([v for v in maps[s] if v < 0x80])]
        at = {v: n for n, v in order}
        gs = {0x0D: 0x0E, 0x0F: 0x0E, 0x10: 0x0D}.get(s, s)      # (SummonGfxPtrs)
        src = [v for k in sorted(gfx) if k >= gs for v in gfx[k]]      # (a set may go on in the next one's)
        old = [tile3(src[24 * n:24 * n + 24]) for n in range(len(order))]
        pics = []
        for i in ids:
            rec, kind, pw, ph = gm.gfx_record(g, i)
            pal = gm.palette(g, rec)
            if kind in (2, 3):
                ts, ps = gm.picture(g, i)
            else:
                ts, ps = gm.tiles(g, rec), [0] * (pw * ph)
            if not any(any(t) for t in ts):
                continue
            pics.append({(8 * (k % pw) + q % 8, 8 * (k // pw) + q // 8): pal[16 * ps[k] + ts[k][q]]
                         for k in range(pw * ph) for q in range(64) if ts[k][q]})
        if name == "Sylph":                     # (Advance's picture is two of them, one over the other; the
            pics = [{(x, y + 64): c for (x, y), c in p.items() if y < 16} for p in pics]      # SNES's figure one,
        new = [None] * len(order)               # shown three times: the last is where its tiles are looked for)
        for f in used(which, s):
            place = {}
            for k, cell in enumerate(frames[f][:w * h]):
                if cell == 0xFF:
                    continue
                for j in range(4):
                    v = cell + (j & 1) + 16 * (j >> 1)
                    if v in at:
                        place[at[v]] = (16 * (w - 1 - k % w) + 8 * (j & 1), 16 * (k // w) + 8 * (j >> 1))
            full = {(x + q % 8, y + q // 8) for n, (x, y) in place.items() for q in range(64) if old[n][q]}
            here0 = [(len(full & p.keys()), i, 0, 0) for i, p in enumerate(pics)]
            best = max(here0) if max(here0)[0] >= 0.98 * len(full) else max(((len(full & {(x + dx, y + dy) for x, y in p}) * 2 - len(p), i, dx, dy)
                        for i, p in enumerate(pics) for dx in range(-48, 49, 8) for dy in range(-32, 33, 8)))
            _, i, dx, dy = best
            p = {(x + dx, y + dy): c for (x, y), c in pics[i].items()}
            cover = {(x + q % 8, y + q // 8) for (x, y) in place.values() for q in range(64)}
            print("%-15s frame %02x picture %d at %d,%d: %d of %d pixels in place, %d lost" % (
                name, f, i, dx, dy, len(full & p.keys()), len(full), len(p.keys() - cover)))
            for n, (x, y) in place.items():
                if new[n] is None:
                    new[n] = [p.get((x + q % 8, y + q // 8)) for q in range(64)]
        new = [t or [None] * 64 for t in new]
        count = {}
        for t in new:
            for c in t:
                if c is not None:
                    count[c] = count.get(c, 0) + 1
        to = quantize(count)
        pal = [0] + sorted(set(to.values()))
        out.append((s, [[0 if c is None else pal.index(to[c]) for c in t] for t in new], pal + [0] * (16 - len(pal)),
                    [(f, frames[f][:w * h], w) for f in used(which, s)], at))
    return out


def lunar_ids(g):
    import gba_text
    t, s = gba_text.load_table(g), gba_text.strings(g)
    first = next(i for i in range(len(s)) if safe(gba_text, g, s[i], t) == "Zeromus EG") - 260
    return {safe(gba_text, g, s[first + m], t): m for m in range(224, 283)}


def safe(gba_text, g, s, t):
    try:
        return gba_text.decode(g, s, t)
    except Exception:
        return ""


def main():
    g = open(sys.argv[1], "rb").read()
    gba_ai.load(g)
    out = convert(g)
    lines = ["; the summons of the Grimoires (tools/gba_lunar.py)"]
    room, seen = 0, {}
    for n, (s, ts, pal, _, _) in enumerate(out):
        b = b"".join(gm.snes_4bpp(t) for t in ts)
        assert len(b) <= 128 * 32
        room -= len(b) * (b not in seen)
        if n in (0, 5, 9) or room < 0:
            seg = 0 if n == 0 else seg + 1
            lines.append('.segment "ex_lunar%d"' % seg)
            room = (0x8000) - len(b)
        if b in seen:                           # (Asura's faces)
            lines.append("Lunar9_%d := Lunar9_%d" % (n, seen[b]))
            continue
        seen[b] = n
        lines.append("Lunar9_%d:" % n)
        lines += ["        .byte   " + ",".join("$%02x" % v for v in b[i:i + 16]) for i in range(0, len(b), 16)]
    print("summons: %d, %d KB, segments ex_lunar0-%d" % (len(out), sum(map(len, seen)) // 1024, seg))
    lines += ['.segment "ex_mgfvp"', "LunarPal9:"]
    lines += ["        .word   " + ",".join("$%04x" % c for c in pal) for _, _, pal, _, _ in out]
    lines += ["LunarNum9:                              ; bytes"]
    lines += ["        .word   " + ",".join(str(32 * len(ts)) for _, ts, _, _, _ in out)]
    lines += ["LunarPtr9:"] + ["        .faraddr Lunar9_%d" % n for n in range(len(out))]
    open(os.path.join(sys.argv[2], "lunar9.asm"), "w").write("\n".join(lines) + "\n")
    if "--png" in sys.argv:
        from PIL import Image
        im = Image.new("RGB", (9 * 100, 9 * 90), (0, 90, 60))
        for n, (s, ts, pal, fr, at) in enumerate(out):
            for r, (f, cells, w) in enumerate(fr[:3]):
                for k, cell in enumerate(cells):
                    for j in range(4):
                        v = cell + (j & 1) + 16 * (j >> 1)
                        if cell == 0xFF or v not in at:
                            continue
                        for q, c in enumerate(ts[at[v]]):
                            if c:
                                x = 16 * (w - 1 - k % w) + 8 * (j & 1) + q % 8
                                y = 16 * (k // w) + 8 * (j >> 1) + q // 8
                                im.putpixel((n % 9 * 100 + x, n // 9 * 270 + r * 90 + y), tuple((pal[c] >> 5 * e & 31) * 8 for e in range(3)))
        im.resize((1800, 1620), 0).save(sys.argv[sys.argv.index("--png") + 1])


if __name__ == "__main__":
    main()
