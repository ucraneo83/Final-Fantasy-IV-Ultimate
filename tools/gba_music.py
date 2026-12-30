"""The Music Player (Extra on the title, once a cleared game was saved), as on
Advance: its picture, its 46 titles in its order, the song each one plays.

Advance's screen is 240 x 160 with a list of ten and ten channels. Here it is
256 x 224: a cell more of crystal at each side, eighteen titles, the pattern
half as tall again, and the SNES's eight channels, two cells each.

  python3 -I tools/gba_music.py <gba rom> <outdir> [preview.png]  -> music9.asm

Mus9Tiles / Mus9Map: BG1 (tile 0 blank, then the pattern's quarter and a meter's
cell with 0-4 bars); Mus9Pal: the BG colours; Mus9Text / Mus9List: BG3, a row of
32 cells per title; Mus9Song: per title, the SNES song; Mus9Shade: per column of
the pattern from its middle, the bit planes of the curve's inner and outer line;
Mus9Row1 / Mus9Row2: per value, where those lines go in the quarter ($ffff:
nowhere); Mus9Fall: 4/5 of a difference.

With --spc <sound/data/spc_data.asm> <out>: the SNES sound program with one more
command, $91: the level of a channel, left and right (ex/music9.asm)."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_text  # noqa: E402
from gba_lz import lz77  # noqa: E402

PAL, TILES, MAP = 0x25F5CC, 0x261614, 0x263554
TITLES, COUNT = 6166, 46
# the SNES song of each title: every title recorded on both machines and their
# notes compared (2026-12-24), then the songs' use in both games' maps
SONGS = bytes.fromhex("01 14 13 09 2c 15 0d 27 08 30 04 25 1a 1d 0a 28 0f 12 0c 2e 23 2d 11 24 33 02"
                      "21 0b 18 32 05 17 16 06 20 22 19 1c 0e 31 1e 1b 07 35 36 37")
assert len(SONGS) == len(set(SONGS)) == COUNT
WIDE = (0, 1, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 7)
W, H, ROWS, LIST_X = 32, 28, 18, 13     # the list's first cell
PAT = 1                                 # the pattern's quarter: 3 rows of 5 tiles
METER = PAT + 15                        # a meter's cell: 0-4 bars
FIXED = METER + 5


def picture(g):
    """Advance's picture: rows of 240 colours (15 bits)"""
    pal = struct.unpack_from("<256H", g, PAL)
    gfx, m = lz77(g, TILES)[8:], lz77(g, MAP)[12:]
    out = [[0] * 256 for _ in range(160)]
    for cy in range(20):
        for cx in range(32):
            v = struct.unpack_from("<H", m, 2 * (32 * cy + cx))[0]
            t = 32 * (v & 1023)
            for y in range(8):
                for x in range(8):
                    sy, sx = 7 - y if v & 0x800 else y, 7 - x if v & 0x400 else x
                    b = gfx[t + 4 * sy + sx // 2] if t + 32 <= len(gfx) else 0
                    c = b >> 4 if sx & 1 else b & 15
                    out[8 * cy + y][8 * cx + x] = pal[16 * (v >> 12) + c] if c else 0
    return out


def compose(p):
    """the 256 x 224 picture"""
    # rows of crystal beside the boxes, for the left ones and for the right ones
    # (a row told twice is upside down the second time, so that it goes on)
    left = list(range(0, 64)) + list(range(63, 47, -1)) + list(range(64, 152))
    left += list(range(151, 151 - (216 - len(left)), -1)) + list(range(152, 160))
    right = list(range(0, 151)) + list(range(150, 85, -1)) + list(range(152, 160))
    assert len(left) == len(right) == 224
    out = []
    for y in range(224):
        a, b = p[left[y]], p[right[y]]
        # the outer cells drawn out to two
        out.append([a[k] for k in WIDE] + a[8:92] + b[92:232] + [b[239 - k] for k in reversed(WIDE)])
    # the boxes: title, pattern, meters
    for y in range(32, 80):
        for x in range(16, 96):
            out[y][x] = 0
    for y in range(80, 88):
        out[y][16:96] = p[64 + y - 80][8:88]
    navy = p[73][24]
    for ch in range(8):
        for y in range(16):
            r = out[88 + 16 * ch + y]
            # the label's 8 lines in the middle, Advance's plain blue around
            src = p[72 + 8 * ch + y - 4] if 4 <= y < 12 and (ch, y) not in ((0, 4), (0, 5)) else p[81]
            r[16:32] = src[8:24]
            r[32:96] = [0] * 64
    for y in range(216, 224):
        out[y][16:96] = p[152 + y - 216][8:88]
    for y in range(72, 216):
        out[y][104:240] = [navy] * 136
    # the list's own edges
    for y in range(72, 216):
        q = p[min(80, y)] if y < 144 else p[min(151, y - 64)]
        out[y][104:106] = q[96:98]
        out[y][236:240] = q[228:232]
    return out


def snes4(px):
    return b"".join(bytes(sum((px[y][x] >> pl & 1) << 7 - x for x in range(8)) for pl in (a, a + 1))
                    for a in (0, 2) for y in range(8))


def snes2(px):
    return b"".join(bytes(sum((px[y][x] >> pl & 1) << 7 - x for x in range(8)) for pl in (0, 1)) for y in range(8))


def words(v):
    return ["        .word   " + ",".join("$%04x" % x for x in v[k:k + 16]) for k in range(0, len(v), 16)]


def data(v):
    return ["        .byte   " + ",".join("$%02x" % x for x in v[k:k + 16]) for k in range(0, len(v), 16)]


def titles(g):
    """BG3: the titles' cells (tiles, map rows of 32), in the menu's thin font"""
    import gba_font
    _, thin = gba_font.read_font(g, gba_font.FONTS["font_thin"])
    ptrs = gba_text.strings(g)
    tiles, seen, rows = [bytes(16)], {bytes(16): 0}, []
    for k in range(COUNT):
        px, x = [[0] * 256 for _ in range(8)], 8 * LIST_X + 4
        for c in gba_text.codes(g, ptrs[TITLES + k]):
            w, glyph = thin[c]
            for y, line in enumerate(glyph[:8]):
                for i, v in enumerate(line):
                    if v:
                        px[y][x + i] = 3 if v == 1 else 2
            x += w
        if x > 236:
            raise SystemExit("gba_music: title %d is too long" % k)
        row = []
        for c in range(32):
            t = snes2([line[8 * c:8 * c + 8] for line in px])
            if t not in seen:
                seen[t] = len(tiles)
                tiles.append(t)
            row.append(0x2000 | seen[t])
        rows.append(row)
    return tiles, rows


# the curve's colour by its distance from the middle: outer line, inner line
SHADES = [0x001F, 0x253F, 0x319F, 0x3DFF, 0x4A5F, 0x56BF, 0x631F, 0x6F7F, 0x7BDF, 0x7FFF]
OUTER = "999999999" "88" "777" "66" "55" "444" "33" "222" "11" + "0" * 12
INNER = "9999999999999999" "88" "777" "66" "555" "44" "33" "222" "11" "00000"
BLACK, DARK, LIGHT, BAR = 0, 0x2108, 0x39CE, 0x1E1F


def main():
    g = open(sys.argv[1], "rb").read()
    outdir = sys.argv[2]
    pic = compose(picture(g))
    cells = {}
    for cy in range(H):
        for cx in range(W):
            cells[cx, cy] = [pic[8 * cy + y][8 * cx:8 * cx + 8] for y in range(8)]
    sets = {k: frozenset(c for r in v for c in r) - {0} for k, v in cells.items()}
    pals = []
    for s in sorted(set(sets.values()), key=lambda s: (-len(s), sorted(s))):
        if len(s) > 15:
            raise SystemExit("gba_music: %d colours in a cell" % len(s))
        best = min((q for q in pals if len(q | s) <= 15), key=lambda q: len(q | s) - len(q), default=None)
        if best is None:
            pals.append(set(s))
        else:
            best |= s
    if len(pals) > 2:
        raise SystemExit("gba_music: the picture takes %d palettes" % len(pals))
    pals = [[0] + sorted(q) for q in pals]
    tiles = [bytes(32)] * (PAT + 15)
    own = SHADES + [DARK, LIGHT, BAR]                   # the pattern's and meters' palette
    for n in range(5):                                  # a meter's cell: two grooves a side
        line = [1 + own.index(BAR) if x < 2 * n and not x & 1 else 0 for x in range(8)]
        groove = [[1 + own.index(DARK)] * 8, line, line, [1 + own.index(LIGHT)] * 8]
        tiles.append(snes4(groove + groove))
    seen, m = {}, []
    for t, b in enumerate(tiles):
        seen.setdefault(b, t)
    for cy in range(H):
        for cx in range(W):
            if 4 <= cy < 10 and 2 <= cx < 12:           # the pattern: four quarters
                x, y = cx - 7, cy - 7
                t = PAT + (x if x >= 0 else -1 - x) + 5 * (y if y >= 0 else -1 - y)
                m.append(t | 4 << 10 | (0x4000 if x < 0 else 0) | (0x8000 if y < 0 else 0))
            elif 11 <= cy < 27 and 4 <= cx < 12:
                m.append(METER | 4 << 10)
            else:
                n = next(k for k, q in enumerate(pals) if sets[cx, cy] <= set(q))
                px = [[pals[n].index(c) if c else 0 for c in r] for r in cells[cx, cy]]
                for flip in range(4):
                    q = [r[::-1] for r in px] if flip & 1 else px
                    b = snes4(q[::-1] if flip & 2 else q)
                    if b in seen:
                        m.append(seen[b] | (2 + n) << 10 | flip << 14)
                        break
                else:
                    b = snes4(px)
                    seen[b] = len(tiles)
                    tiles.append(b)
                    m.append(seen[b] | (2 + n) << 10)
    if len(tiles) > 512:
        raise SystemExit("gba_music: %d tiles" % len(tiles))
    ink, shadow = 0x77BD, 0x0842                        # the titles
    pal = [0] * 96
    pal[1:4] = [ink, shadow, ink]
    pal[80:84] = [0, ink, shadow, ink]
    for n, q in enumerate(pals):
        pal[32 + 16 * n:32 + 16 * n + len(q)] = q
    pal[65:65 + len(own)] = own
    text, rows = titles(g)
    if len(text) > 1024:
        raise SystemExit("gba_music: %d cells of titles" % len(text))
    shade = []
    for c in range(40):
        for s in (INNER, OUTER):
            v, bit = 1 + int(s[c]), 0x80 >> (c & 7)
            shade += [(bit if v & 1 else 0) | (bit << 8 if v & 2 else 0), (bit if v & 4 else 0) | (bit << 8 if v & 8 else 0)]
    row1, row2 = [], []
    for v in range(256):                                # (Advance: v * 22 / 256 - 9, 16 lines)
        y = (v * 33 >> 8) - 13
        for q, o in ((row1, y), (row2, y + 1)):
            q.append(160 * (o >> 3) + 2 * (o & 7) if 0 <= o < 24 else 0xFFFF)
    cursor = [snes4([[1 if 1 <= y < 7 and x != edge else 0 for x in range(8)] for y in range(8)]) for edge in (0, 8, 7)]
    out = ["; generated by tools/gba_music.py from the GBA ROM: do not edit", "",
           "MUS9_COUNT = %d" % COUNT, "MUS9_TILES = %d" % len(tiles), "MUS9_TEXT = %d" % len(text),
           "MUS9_PAT = %d" % PAT, "MUS9_METER = %d" % METER, "",
           ".pushseg", '.segment "ex_music"', "Mus9Tiles:"] + data(b"".join(tiles))
    out += ["Mus9Map:"] + words(m) + ["Mus9Pal:"] + words(pal) + ["Mus9Text:"] + data(b"".join(text))
    out += ["Mus9List:"] + words([v for r in rows for v in r]) + ["Mus9Song:"] + data(SONGS)
    out += ["Mus9Shade:"] + words(shade) + ["Mus9Row1:"] + words(row1) + ["Mus9Row2:"] + words(row2)
    out += ["Mus9Fall:"] + data([v * 4 // 5 for v in range(256)]) + ["Mus9Cursor:"] + data(b"".join(cursor))
    out += [".popseg", ""]
    open(os.path.join(outdir, "music9.asm"), "w").write("\n".join(out))


# the sound program's answer to a command it does not know is at $142f (mov
# $f4,x; ret); the room after its first block ($19a9-$1cff) is free
SPC_HOOK, SPC_END = 0x142F, 0x19A9
SPC_CODE = bytes((
    0xC8, 0x91, 0xF0, 0x0B,             # cmp x,#$91; beq level
    0xC8, 0x92, 0xF0, 0x2D,             # cmp x,#$92; beq three
    0xC8, 0x93, 0xF0, 0x42,             # cmp x,#$93; beq at
    0xD8, 0xF4, 0x6F,                   # done: mov $f4,x; ret
    0xE4, 0xF5, 0xC4, 0x28,             # level: mov a,$f5; mov $28,a (channel * 16)
    0x08, 0x08, 0xC4, 0xF2, 0xEB, 0xF3, # or a,#$08; mov $f2,a; mov y,$f3 (ENVX)
    0x6D, 0xE4, 0x28, 0xC4, 0xF2,       # push y; mov a,$28; mov $f2,a
    0xE4, 0xF3, 0xCF, 0xCB, 0xF5,       # mov a,$f3 (VOLL); mul ya; mov $f5,y
    0xEE, 0xAB, 0x28, 0xE4, 0x28,       # pop y; inc $28; mov a,$28
    0xC4, 0xF2, 0xE4, 0xF3, 0xCF,       # mov $f2,a; mov a,$f3 (VOLR); mul ya
    0xCB, 0xF6, 0xE4, 0x28, 0xC4, 0xF7, # mov $f6,y; mov a,$28; mov $f7,a
    0x2F, 0xD7,                         # bra done
    # $92, $93 (ex/intro9.asm): bytes into the sound memory, three a command, from the address given
    0x8D, 0x00, 0xE4, 0xF5, 0xD7, 0xE0, # three: mov y,#0; mov a,$f5; mov ($e0)+y,a
    0xFC, 0xE4, 0xF6, 0xD7, 0xE0,       # inc y; mov a,$f6; mov ($e0)+y,a
    0xFC, 0xE4, 0xF7, 0xD7, 0xE0,       # inc y; mov a,$f7; mov ($e0)+y,a
    0x60, 0x98, 0x03, 0xE0,             # clrc; adc $e0,#3
    0x98, 0x00, 0xE1, 0x2F, 0x04,       # adc $e1,#0; bra once
    0xBA, 0xF5, 0xDA, 0xE0,             # at: movw ya,$f5; movw $e0,ya
    0xD8, 0xF4, 0x3E, 0xF4, 0xF0, 0xFC, # once: mov $f4,x; - cmp x,$f4; beq -
    0x8F, 0x00, 0xF4, 0x6F))            # mov $f4,#0; ret


def branches():
    """the hand-made code's branches go to the starts they are meant for"""
    c, i, to = SPC_CODE, 0, []
    size = {0xC8: 2, 0xF0: 2, 0xD8: 2, 0x6F: 1, 0xE4: 2, 0xC4: 2, 0x08: 2, 0xEB: 2, 0x6D: 1, 0xCF: 1, 0xCB: 2, 0xEE: 1,
            0xAB: 2, 0x2F: 2, 0x8D: 2, 0xD7: 2, 0xFC: 1, 0x60: 1, 0x98: 3, 0xBA: 2, 0xDA: 2, 0x3E: 2, 0x8F: 3}
    while i < len(c):
        if c[i] in (0x2F, 0xF0):
            to.append(i + 2 + (c[i + 1] ^ 128) - 128)
        i += size[c[i]]
    done, level, three = 12, 15, c.index(bytes((0x8D, 0, 0xE4, 0xF5, 0xD7)))
    at = c.index(bytes((0xBA, 0xF5)))
    return i == len(c) and to == [level, three, at, done, at + 4, at + 6]


def film_sounds(at):
    """the opening film's own sounds (tools/gba_film_sounds.py; their samples come with the film,
    ex/intro9.asm): what plays them (their scripts, at `at`) and where they are looked for"""
    import gba_film_sounds as fs
    code, blocks = b"", []
    for k, s in enumerate(fs.SOUNDS):
        note = s["key"] - 12 * (s["key"] // 12)
        script = bytes((0xF2, 0, 0, s["volume"], 0xDB, 0x5F - k, 0xDC, 0, 0xDD, 0, 0xDA, s["key"] // 12, 15 * note, 0xF1))
        blocks.append((0xFD00 + 4 * s["as"], struct.pack("<HH", at + len(code), at + len(code) + len(script))))
        blocks.append((0x1E00 + 4 * (0x5F - k), struct.pack("<HH", s["at"], s["at"])))
        blocks.append((0xFF00 + 0x5F - k, b"\0"))
        code += 2 * script              # (on two channels, louder)
    return code, blocks


def note(n, ticks):
    """a script's note: 0-11, 12 a rest, 13 the last one held on"""
    return 15 * n + (192, 144, 96, 72, 64, 48, 36, 32, 24, 16, 12, 8, 6, 4, 3).index(ticks)


# two sounds only Advance has, played by its new maps (tools/gba_actors.py SOUNDS), written for the SNES's own samples:
# the long fall (131, two voices going down some 9 half tones in the time a fall takes: it is stopped) and the whirr
# (149, 466 Hz, an octave below at its start and its end). Commands: F2 volume (over so many ticks, to), DB sample,
# DC envelope, DD gate, DA octave, D6 pitch slide and D8 vibrato (after, over / each, by), E1 an octave up, F1 the end
SCENE_SOUNDS = {
    0x88: (bytes((0xF2, 0, 0, 0x80, 0xDB, 0, 0xDC, 0x0C, 0xDD, 0, 0xD6, 0, 0xFF, 0xF8, 0xDA, 5,
                  note(9, 192), note(13, 192), note(13, 96), 0xF1)),
           bytes((0xF2, 0, 0, 0x48, 0xDB, 0, 0xDC, 0x0C, 0xDD, 0, 0xD6, 0, 0xFF, 0xF8, 0xDA, 7,
                  note(8, 192), note(13, 192), note(13, 96), 0xF1))),
    0x89: (bytes((0xF2, 0, 0, 0x68, 0xDB, 0, 0xDC, 0x0C, 0xDD, 0, 0xD8, 0, 8, 0x60, 0xDA, 4, note(10, 12), 0xE1,
                  note(10, 72), note(13, 12), 0xE2, 0xF2, 0x18, 0, 0x10, note(10, 24), 0xF1)),
           bytes((0xF2, 0, 0, 0x50, 0xDB, 0, 0xDC, 0x0C, 0xDD, 0, 0xD8, 0, 9, 0x60, 0xDA, 4, note(10, 16), 0xE1,
                  note(10, 72), note(13, 8), 0xE2, 0xF2, 0x18, 0, 0x10, note(10, 24), 0xF1))),
}


def scene_sounds(at):
    """-> their scripts, to lie at `at`; where they are looked for: the table of 128 sounds ends at $FF00, places
    $88-$8F behind it are left alone by the songs (the film's two are $8B and $8C)"""
    code, blocks = b"", []
    for k, (one, two) in SCENE_SOUNDS.items():
        blocks.append((0xFD00 + 4 * k, struct.pack("<HH", at + len(code), at + len(code) + len(one))))
        code += one + two
    return code, blocks


def spc(src, dst):
    import re
    t = open(src).read()
    b = bytes(int(x, 16) for line in t.splitlines() if ".byte" in line for x in re.findall(r"\$([0-9a-fA-F]{2})", line))
    n, a = struct.unpack_from("<HH", b, 0)
    h = 4 + SPC_HOOK - a
    if a + n != SPC_END or b[h:h + 3] != bytes((0xD8, 0xF4, 0x6F)) or not branches():
        raise SystemExit("gba_music: not the sound program expected")
    first = bytearray(b[4:4 + n])
    first[h - 4:h - 1] = bytes((0x5F, SPC_END & 0xFF, SPC_END >> 8))
    more, blocks = film_sounds(SPC_END + len(SPC_CODE))
    scene, places = scene_sounds(SPC_END + len(SPC_CODE + more))
    code, blocks = SPC_CODE + more + scene, blocks + places
    if SPC_END + len(code) > 0x1D00 or b[-4:-2] != bytes(2):
        raise SystemExit("gba_music: no room in the sound program")
    rest = b[4 + n:-4] + b"".join(struct.pack("<HH", len(d), at) + d for at, d in blocks) + b[-4:]
    b = struct.pack("<HH", n + len(code), a) + bytes(first) + code + rest
    open(dst, "w").write("\n".join([".list off", ".define SPCDataSize $%04X" % len(b), "", "SPCData:", ""] + data(b) + ["", ".list on", ""]))


if __name__ == "__main__":
    if sys.argv[1] == "--spc":
        spc(*sys.argv[2:4])
    else:
        main()
