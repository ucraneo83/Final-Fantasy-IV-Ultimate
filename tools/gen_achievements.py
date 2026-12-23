"""The achievements (docs/achievements_plan.md): tools/achievements.txt ->
build/u/achieve9.asm for ex/achieve9.asm (the checks) and menu/achieve9.asm
(the list): texts in menu codes, what each is checked from, icons (24 x 24,
a medal round a sprite of the GBA's) with a colour and a grey palette.

  python3 -I tools/gen_achievements.py <GBA ROM> <outdir> [sheet.png]
Needs build/gba/font_thin.wid and build/u/menu_glyph.bin (the text's width)."""
import re
import struct
import sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from PIL import Image, ImageDraw, ImageEnhance  # noqa: E402
import gba_monsters as M  # noqa: E402
import gba_names as N  # noqa: E402
import gba_sprites as S  # noqa: E402
import gba_text  # noqa: E402

ICON, NAME_CELLS, DESC_CELLS = 24, 20, 26
KINDS = ["none", "class", "world", "map", "kills", "switches", "anyswitch", "spells", "item", "treasures", "gil",
         "bestiary", "level", "event"]


def asm(path):
    return bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})\b", open(path).read()))


def taught(root, n):
    """the spells the story gives list n (event command $e2)"""
    s, out = open(root + "/field/data/event_script_jp.asm").read(), set()
    for m in re.finditer(r"EventScript_[0-9a-f]{4}:\n((?:\s+\.byte[^\n]*\n)+)", s):
        b = [int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m[1])]
        out |= {b[i + 2] for i in range(len(b) - 2) if b[i:i + 2] == [0xE2, n]}
    return out


def spell_list(root, kind, n):
    s = open("%s/battle/data/spell_list_%s_jp.asm" % (root, kind)).read()
    b = re.search(r"_%04x:\n((?:\s+\.byte[^\n]*\n)+)" % n, s)[1]
    b = [int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", b)]
    b = b[:b.index(0xFF)]
    return set(b[1::2] if kind == "learned" else b)


def treasures(root):
    """the vanilla game's treasure bits: (all, of the underground half)"""
    bits = set()
    for half in (0, 1):
        s = open("%s/field/data/map_triggers%d_jp.asm" % (root, half + 1)).read()
        prop = open(root + "/field/data/map_prop_jp.asm").read()
        for m in re.finditer(r"MapTriggers%d_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)*)" % (half + 1), s):
            b = [int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m[2])]
            n = int(m[1], 16) + 256 * half
            p = re.search(r"MapProp_%04x:\n\s+\.byte\s+([^\n]+)" % n, prop)
            if not p:
                continue
            base = [int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", p[1])][12]
            k = 0
            for i in range(0, len(b) - 4, 5):
                if b[i + 2] == 0xFE:
                    bits.add((half, base + k))
                    k += 1
    return bits


# ---------------------------------------------------------------- the icons
def rgb(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3, 255)


def map_sprite(spr, i):
    t, p, _ = spr[i]
    pal = [rgb(p[2 * k] | p[2 * k + 1] << 8) for k in range(16)]
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for q in range(4):
        b = t[32 * q:32 * q + 32]
        for y in range(8):
            for x in range(8):
                c = sum((b[(pl >> 1) * 16 + 2 * y + (pl & 1)] >> (7 - x) & 1) << pl for pl in range(4))
                if c:
                    im.putpixel((q % 2 * 8 + x, q // 2 * 8 + y), pal[c])
    return im


def monster(g, m, box):
    rec, kind, w, h = M.gfx_record(g, m)
    pal, ts = M.palette(g, rec), M.tiles(g, rec)
    if kind in (2, 3):
        ts, pal = M.flatten(g, m, ts, pal, w, h)[:2]
    im = Image.new("RGBA", (w * 8, h * 8), (0, 0, 0, 0))
    for t in range(min(len(ts), w * h)):
        for k, c in enumerate(ts[t]):
            if c:
                im.putpixel((t % w * 8 + k % 8, t // w * 8 + k // 8), rgb(pal[c]))
    im = im.crop(im.getbbox())
    if box:                                  # the head: x, y, side in parts of the width
        x, y, s = (int(v * im.width) for v in box)
        im = im.crop((x, y, x + s, y + s))
        im = im.crop(im.getbbox())
    return im


def moon():
    im = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((1, 1, 16, 16), fill=(216, 208, 152, 255))
    d.ellipse((3, 0, 16, 13), fill=(248, 240, 192, 255))
    for x, y, r in ((6, 5, 2), (11, 9, 2), (7, 12, 1), (12, 4, 1)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(184, 168, 112, 255))
    return im


def chest():
    im = Image.new("RGBA", (16, 13), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 15, 12), 2, fill=(56, 24, 8, 255))
    d.rectangle((1, 1, 14, 4), fill=(208, 120, 40, 255))
    d.rectangle((1, 7, 14, 11), fill=(176, 88, 24, 255))
    d.line((1, 1, 14, 1), fill=(248, 184, 96, 255))
    for x in (3, 12):
        d.line((x, 1, x, 11), fill=(248, 216, 96, 255))
    d.rectangle((6, 4, 9, 8), fill=(248, 216, 96, 255))
    d.point((7, 6), fill=(56, 24, 8, 255))
    d.point((8, 6), fill=(56, 24, 8, 255))
    return im


def medal(art, gold, shrink):
    inner = 19
    if shrink and max(art.size) > inner:
        k = inner / max(art.size)
        art = art.resize((max(1, round(art.width * k)), max(1, round(art.height * k))), Image.LANCZOS)
        a = art.split()[3].point(lambda v: 255 if v >= 96 else 0)
        art = ImageEnhance.Contrast(ImageEnhance.Brightness(art.convert("RGB")).enhance(1.4)).enhance(1.4)
        art.putalpha(a)
    rim = [(64, 40, 8), (200, 150, 40), (250, 220, 120)] if gold else [(64, 8, 8), (176, 32, 32), (240, 128, 96)]
    im = Image.new("RGBA", (ICON, ICON), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, 23, 23), fill=rim[0] + (255,))
    d.ellipse((1, 1, 22, 22), fill=rim[1] + (255,))
    d.arc((1, 1, 22, 22), 150, 300, fill=rim[2] + (255,))
    d.ellipse((3, 3, 20, 20), fill=(96, 104, 150, 255) if shrink else (52, 60, 104, 255))
    mask = Image.new("L", (ICON, ICON), 0)
    ImageDraw.Draw(mask).ellipse((3, 3, 20, 20), fill=255)
    layer = Image.new("RGBA", (ICON, ICON), (0, 0, 0, 0))
    layer.paste(art, ((ICON - art.width) // 2, 3 + max(0, (18 - art.height) // 2)), art)
    clip = Image.new("RGBA", (ICON, ICON), (0, 0, 0, 0))
    clip.paste(layer, (0, 0), Image.composite(layer.split()[3], Image.new("L", (ICON, ICON), 0), mask))
    im.alpha_composite(clip)
    return im


def icon_data(im):
    base = Image.new("RGB", im.size)
    base.paste(im, mask=im.split()[3])
    q = base.quantize(colors=15, method=Image.MEDIANCUT)
    p = (q.getpalette() + [0] * 45)[:45]
    alpha, px = im.split()[3].load(), q.load()
    cols = [(0, 0, 0)] + [tuple(p[3 * i:3 * i + 3]) for i in range(15)]
    snes = lambda c: (c[0] >> 3) | (c[1] >> 3) << 5 | (c[2] >> 3) << 10  # noqa: E731
    grey = [int((0.30 * c[0] + 0.59 * c[1] + 0.11 * c[2]) * 0.55) for c in cols]
    tiles = bytearray()
    for t in range(9):
        tiles += M.snes_4bpp([0 if alpha[x, y] < 128 else px[x, y] + 1
                              for y in range(t // 3 * 8, t // 3 * 8 + 8) for x in range(t % 3 * 8, t % 3 * 8 + 8)])
    return bytes(tiles), b"".join(struct.pack("<H", v) for v in [snes(c) for c in cols] + [snes((v, v, v)) for v in grey])


# ---------------------------------------------------------------- main
def main():
    g, out = open(sys.argv[1], "rb").read(), sys.argv[2]
    root = __file__.rsplit("/", 2)[0]
    ptrs, dec = gba_text.strings(g), gba_text.load_table(g)
    names = {}
    for i in range(283):
        names.setdefault(N.ascii_name(g, ptrs, dec, N.MONSTER0 + i), []).append(i)
    items = {N.ascii_name(g, ptrs, dec, N.ITEM0 + i): i for i in range(252)}
    spells = [N.ascii_name(g, ptrs, dec, N.MAGIC0 + i) for i in range(72)]
    wid = open(root + "/build/gba/font_thin.wid", "rb").read()
    glyph = struct.unpack("<256H", open(root + "/build/u/menu_glyph.bin", "rb").read())
    bits = treasures(root)
    from gba_bestiary import ENTRIES
    spr = S.sprites(g, root)

    def mon(v):                              # "name" (the first of it) or "name@id"
        v, _, i = v.strip().partition("@")
        assert not i or int(i) in names[v], (v, names.get(v))
        return int(i) if i else names[v][0]
    width = lambda s: sum(3 if c == " " else wid[glyph[N.SNES_CODE[c]]] for c in s)  # noqa: E731

    def text(s, cells):
        bad = [c for c in s if c not in N.SNES_CODE]
        assert not bad, (s, bad)
        assert width(s) <= cells * 8, (s, width(s), cells * 8)
        out = [2, cells]
        for c in s:                          # digits: the glyph itself (their codes are 8x8 tiles)
            k = N.SNES_CODE[c]
            out += [4, glyph[k] & 255, glyph[k] >> 8] if c in "0123456789%" else [k]
        return out + [0]

    A = []
    for ln in open(root + "/tools/achievements.txt"):
        if ln.strip() and not ln.startswith("#"):
            name, desc, check, art = [v.strip() for v in ln.split("|")]
            A.append((name, desc, check.split(None, 1), art.split(None, 1)))
    L = ["; generated by tools/gen_achievements.py from tools/achievements.txt and the GBA ROM: do not edit", "",
         "ACH_COUNT = %d" % len(A), "ACH_SPELL_ROOM = 24"]
    L += ["ACH_K_%s = %d" % (k.upper(), 2 * i) for i, k in enumerate(KINDS)]
    code, args, info = ["AchCheck9:"], [], []
    byte = lambda b: ",".join("$%02x" % v for v in b)  # noqa: E731
    word = lambda b: ",".join("$%04x" % v for v in b)  # noqa: E731
    for i, (name, desc, chk, _) in enumerate(A):
        kind, arg = chk[0], chk[1] if len(chk) > 1 else ""
        assert kind in KINDS, chk
        ref = "0"
        if kind in ("class", "world", "map", "gil", "level", "event"):
            ref = str(int(arg, 0))
            if kind == "gil":
                ref = "%d" % (int(arg) >> 8)             # (in 256s, rounded up below)
                assert int(arg) % 256 == 64 and int(arg) == 1000000
        elif kind == "kills":
            ids = [mon(v) for v in arg.split(",")]
            args.append("AchArg9_%d: .word %s,$ffff" % (i, word([0x400 + 2 * m if m < 256 else 0x710 + 2 * (m - 256) for m in ids])))
            info.append("%s: monsters %s" % (name, ids))
        elif kind in ("switches", "anyswitch"):
            import gba_events as ev
            v = [ev.SW_CLEARED] if arg == "cleared" else sorted((ev.SW_DONE if arg == "trials" else ev.SW_COT_GATE).values())
            args.append("AchArg9_%d: .byte %s,$ff" % (i, byte(v)))
        elif kind == "spells":
            n = {"summons": 4, "black": 3, "white": 7, "ninjutsu": 12}[arg]
            # what is learned by level and by the story (not the four summons monsters drop)
            need = sorted(spell_list(root, "init", n) | spell_list(root, "learned", n) | taught(root, n))
            assert 0 < len(need) <= 24, need
            args.append("AchArg9_%d: .word $%04x\n        .byte %s,$ff" % (i, 0x1560 + 24 * n, byte(need)))
            info.append("%s: %s" % (name, ", ".join(spells[k] for k in need)))
        elif kind == "item":
            ref = "$%02x" % items[arg]
        elif kind == "treasures":
            ref = str(len(bits) * 8 // 10 + 1)
            info.append("%s: %s of %d (last underground bit $%02x)" % (name, ref, len(bits), max(b for h, b in bits if h)))
        elif kind == "bestiary":
            ref = str(ENTRIES * 8 // 10 + 1)
            info.append("%s: %s of %d" % (name, ref, ENTRIES))
        if kind in ("kills", "switches", "anyswitch", "spells"):
            ref = ".loword(AchArg9_%d)" % i
        code.append("        .word ACH_K_%s,%s            ; %s" % (kind.upper(), ref, name))
    L += [".define ACH_PLACES " + ",".join(str(i) for i, a in enumerate(A) if a[2][0] in ("world", "map")),
          ".define ACH_PASSING " + ",".join(str(i) for i, a in enumerate(A) if a[2][0] in ("class", "item", "gil", "level"))]
    L += code + args
    L += ["ACH_TREASURE_LAST = $%02x" % max(b for h, b in bits if h), "", "AchName9: .addr " + ",".join("ANm9_%d" % i for i in range(len(A))),
          "AchDesc9: .addr " + ",".join("ADa9_%d,ADb9_%d" % (i, i) for i in range(len(A)))]
    gfx, pals, sheet = b"", b"", Image.new("RGB", (len(A) * 26, 54), (0, 0, 96))
    for i, (name, desc, _, art) in enumerate(A):
        words, d = desc.split(), ["", ""]
        k = 0
        for w in words:
            t = (d[k] + " " + w).strip()
            if width(t) > DESC_CELLS * 8:
                k += 1
                assert k < 2, desc
                t = w
            d[k] = t
        L += ["ANm9_%d: .byte %s" % (i, byte(text(name, NAME_CELLS)))]
        L += ["ADa9_%d: .byte %s" % (i, byte(text(d[0], DESC_CELLS))), "ADb9_%d: .byte %s" % (i, byte(text(d[1], DESC_CELLS)))]
        if art[0] == "map":
            im, shrink = map_sprite(spr, int(art[1], 16)), False
        elif art[0] == "mon":
            v = art[1].split(":")
            im, shrink = monster(g, mon(v[0]), [float(x) for x in v[1].split(",")] if len(v) > 1 else None), True
        else:
            im, shrink = {"moon": moon, "chest": chest}[art[0]](), False
        im = medal(im, i == 0, shrink)
        sheet.paste(im, (i * 26 + 1, 1), im)
        t, p = icon_data(im)
        gfx, pals = gfx + t, pals + p
        for y in range(24):                               # (as the SNES shows it, grey)
            for x in range(24):
                b = t[(y // 8 * 3 + x // 8) * 32:]
                c = sum((b[(pl >> 1) * 16 + 2 * (y % 8) + (pl & 1)] >> (7 - x % 8) & 1) << pl for pl in range(4))
                if c:
                    sheet.putpixel((i * 26 + 1 + x, 28 + y), rgb(struct.unpack_from("<H", p, 32 + 2 * c)[0])[:3])
    for lab, b in (("AchGfx9", gfx), ("AchPal9", pals)):
        L.append(lab + ":")
        L += ["        .byte " + byte(b[k:k + 32]) for k in range(0, len(b), 32)]
    L += ["", ".export AchName9, AchDesc9, AchGfx9, AchPal9"]
    open(out + "/achieve9.asm", "w").write("\n".join(L) + "\n")
    open(out + "/achieve9.inc", "w").write("; (tools/gen_achievements.py)\nACH_COUNT = %d\n" % len(A))
    if len(sys.argv) > 3:
        sheet.resize((sheet.width * 2, sheet.height * 2), 0).save(sys.argv[3])
    print("%d achievements" % len(A))
    print("\n".join(info))


if __name__ == "__main__":
    main()
