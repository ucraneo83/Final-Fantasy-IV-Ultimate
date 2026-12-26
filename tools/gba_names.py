"""English names for the ff4u build, from the user's FF4 Advance ROM (P1 V2).

Writes, under <outdir> (untracked: GBA names and graphics):
  window_gfx.asm    WindowGfx with the Latin letters, digits and punctuation
                    redrawn from the GBA 8-pixel font (thin), ink 3, shadow 2
  item_name.asm, magic_name.asm, attack_name.asm, monster_name.asm,
  status_name.asm, battle_cmd_name.asm, class_name.asm, char_name.asm
                    the SNES tables with the same labels and sizes, in
                    English: the GBA name shortened to the SNES field when it
                    is longer (spaces dropped, then vowels from the right)
  long_names.asm    the full GBA names in GBA codes, by SNES id, for the
                    proportional text (LongItemName ... pointer tables)
  menu_text.inc     the menu labels as references "$03, n" (the naming
                    grid rows stay 10 raw codes)
  menu_labels.asm   label n (tools/text_map.json: GBA label by index, or
                    our wording): "$02, cells" (fit in the Japanese width,
                    read by the menu VWF) + English codes + $00
  menu_glyph.bin    SNES code -> GBA glyph code, u16 (0 = draw the 8x8 tile)

English text in the SNES fields uses the Japanese character set's Latin
codes ($42-$5B A-Z, $5C-$75 a-z, $80-$89 0-9, ! ? % / : . - and space) plus
the punctuation below put on kana codes English does not use.

Usage: python3 -I gba_names.py <gba> <outdir>
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_text  # noqa: E402

# ASCII -> SNES code (Japanese character set; extra punctuation on kana)
SNES_CODE = {" ": 0xFF, "!": 0xC4, "?": 0xC5, "%": 0xC6, "/": 0xC7, ":": 0xC8,
             ".": 0xC1, "-": 0xC2, "'": 0x8A, ",": 0x8B, "&": 0x8C, "(": 0x8D,
             ")": 0x8E, '"': 0x8F, "+": 0x90, "#": 0x91, "*": 0x92, ";": 0x93,
             "=": 0x94, "<": 0x95, ">": 0x96, "~": 0x97, "_": 0x98}
for i in range(26):
    SNES_CODE[chr(65 + i)] = 0x42 + i
    SNES_CODE[chr(97 + i)] = 0x5C + i
for i in range(10):
    SNES_CODE[chr(48 + i)] = 0x80 + i
PAD = 0xFF

ITEM0, MAGIC0, ATTACK0, MONSTER0 = 3997, 4853, 4925, 4395
GBA_ITEM_REC = 0x0ECBE8                       # 20-byte item records (price at +0)
NEW_ITEM_FIRST, NEW_ITEM_LAST = 0xFC, 0x144   # the GBA's new items
NEW_ITEM_SHIFT = 0x10                         # ff4u id = GBA id + $10
NEW_MONSTERS = 59                             # GBA monsters 224-282 -> $100-$13A
# SNES battle command -> GBA command name (the GBA list is in another order)
CMD = [4352, 4354, 4356, 4359, 4360, 4353, 4355, 4361, 4365, 4367, 4366, 4357,
       4358, 4362, 4363, 4364, 4369, 4368, 4370, 4376, 4371, None, 4372, 4373,
       4374, 4375, 4382, 4383, 4378, 4377, None, None]
# 32 on: with the prizes of the trials (ex/cmd9.asm CmdAlias9), items $116-$11C
CMD9 = [4387, 4389, 4390, 4388, None, 4391, None]
# SNES class -> GBA class name (the GBA list is in character order)
CLASS = [3227, 3228, 3230, 3232, 3233, 3229, 3234, 3235, 3236, 3239, 3231, 3240,
         3237, 3238]
# SNES status slot -> GBA status name
STATUS = {0: 4770, 1: 4769, 2: 4768, 3: 4767, 4: 4766, 5: 4765, 6: 4764, 7: 4763,
          8: 4776, 9: 4775, 10: 4774, 11: 4773, 12: 4772, 13: 4771, 14: 4707,
          17: 4778, 23: 4777, 26: 4780, 27: 4779}
# SNES name slot -> GBA name (244 + GBA character), Golbez and Anna by text
CHAR = [244, 245, 247, 249, 250, 246, 251, 252, 253, 248, 254, 255, "Golbez", "Anna"]
# the only names wider than their field even when drawn proportionally
SHORT = {"Mind Flayer": "MindFlyr", "Magnetic Radiation": "Magnet Ray"}


ITEM_ORDER = """ce-dd 142 de-e1 e4-e6 ed e2-e3 e7-ea b0-c7 c9-cd 40-41 139 c8
10d-115 ee-fb 13a-140 143 46 60 eb-ec 141 1-6 fc 127-128 7-e 121 f-15 ff 120
16-18 1c-22 3d 4c 102-103 12d 19-1b 3f 101 23-2a 104 42-43 12a 31-32 3b-3c 3e
fe 12b 2b-30 122-123 38-3a 47-48 12c 49-4b 100 105 44-45 fd 129 144 4d-53 125
54-5f 126 33-37 124 61-6c 12e 6d-80 11b-11f 81-9b 116-11a 12f-138 9c-af
106-10c"""


def ascii_name(g, ptrs, dec, i):
    s = gba_text.decode(g, ptrs[i], dec)
    s = s.replace("{156}", " ")                 # a line break joins words
    s = re.sub(r"\{[0-9A-F]{3}\}", "", s).strip()
    s = re.sub(r" {2,}", " ", s)
    return s


def shorten(s, n):
    s = SHORT.get(s, s)
    if len(s) <= n:
        return s
    s2 = s.replace(" ", "")
    if len(s2) <= n:
        return s2
    chars = list(s2)
    for i in range(len(chars) - 1, 0, -1):          # drop vowels from the right
        if len(chars) <= n:
            break
        if chars[i] in "aeiou" and chars[i - 1] != " ":
            del chars[i]
    return "".join(chars)[:n]


def encode_field(s, n, pad=PAD):
    b = bytes(SNES_CODE.get(c, SNES_CODE["?"]) for c in shorten(s, n))
    return b + bytes([pad] * (n - len(b)))


def asm_table(label, entries, comment):
    lines = [".list off", "", "; " + comment, "", label + ":", ""]
    for i, b in enumerate(entries):
        lines.append("%s_%04x:" % (label, i))
        for k in range(0, len(b), 16):
            lines.append("        .byte   " + ",".join("$%02x" % x for x in b[k:k + 16]))
        lines.append("")
    lines.append(".list on")
    return "\n".join(lines) + "\n"


def rip_bytes(path, label):
    s = open(path).read().split(label + ":")[1]
    return bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", s))


def rip_entries(path, prefix):
    s = open(path).read()
    return {int(m.group(1), 16): bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2)))
            for m in re.finditer(prefix + r"_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)+)", s)}


STAR = 0xB5
YN_TILES = [*range(0xCA, 0xD5)]              # (kana, as the others)
GAUGE = 0xB6                                 # (12 kana ids: ex/btl_vwf.asm BtlKanaIds)


def font(g, outdir):
    """WindowGfx with GBA glyphs for every character of SNES_CODE."""
    wgfx = bytearray(rip_bytes("menu/gfx/window_gfx_jp.asm", "WindowGfx"))
    base = 0x3D69D0                          # thin 8-pixel font (gba_font.py)
    n = struct.unpack_from("<H", g, base + 10)[0]
    offs = struct.unpack_from("<%dI" % n, g, base + 0x10C)
    enc = {ch: code for code, ch in gba_text.load_table(g).items()}
    for ch, tile in SNES_CODE.items():
        if ch == " ":
            continue
        p = base + offs[enc[ord(ch)]]
        w, rb = g[p], g[p + 1]
        x0 = max(0, (8 - w) // 2)
        rows = []
        for r in range(8):
            row = g[p + 2 + r * rb:p + 2 + (r + 1) * rb]
            px = [(row[i // 4] >> (2 * (i % 4))) & 3 for i in range(rb * 4)]
            p0 = p1 = 0xFF                    # background: colour 1 (plane 0)
            p1 = 0
            for i, v in enumerate(px):
                x = x0 + i
                if x > 7 or not v:
                    continue
                bit = 0x80 >> x
                if v == 2:                    # shadow: colour 2
                    p0 &= ~bit
                    p1 |= bit
                else:                         # ink: colour 3
                    p1 |= bit
            rows += [p0 & 0xFF, p1]
        wgfx[tile * 16:tile * 16 + 16] = bytes(rows)
    # the field's gil window, drawn once in the GBA font (proportional) on kana
    # tiles English does not use
    for word, tile0, cells in (("Gil", 0xEC, 2),):
        rows = [[1] * (cells * 8) for _ in range(8)]
        x = 0
        for ch in word:
            p = base + offs[enc[ord(ch)]]
            w, rb = g[p], g[p + 1]
            for r in range(8):
                row = g[p + 2 + r * rb:p + 2 + (r + 1) * rb]
                for i in range(rb * 4):
                    v = (row[i // 4] >> (2 * (i % 4))) & 3
                    if v and x + i < cells * 8:
                        rows[r][x + i] = 3 if v == 1 else 2
            x += w
        for c in range(cells):
            t = bytearray()
            for r in range(8):
                p0 = p1 = 0
                for i in range(8):
                    v = rows[r][c * 8 + i]
                    p0 |= (v & 1) << (7 - i)
                    p1 |= (v >> 1) << (7 - i)
                t += bytes((p0, p1))
            wgfx[(tile0 + c) * 16:(tile0 + c + 1) * 16] = t
    # the YES / NO box (ex/yesno9.asm) in the menus' font, as on Advance: YES 3 x 2 cells, its
    # letters 4 lines down, NO 2 x 1; the Gil window's top, its frame at the
    # cells' top (the window font's is 4 lines down)
    import gba_font
    _, thin = gba_font.read_font(g, gba_font.FONTS["font_thin"])
    cells = []
    for word, w, h, top in (("YES", 3, 2, 4), ("NO", 2, 1, 0)):
        px, x = [[1] * (8 * w) for _ in range(8 * h)], 0
        first = min(y for ch in word for y, r in enumerate(thin[enc[ord(ch)]][1]) if any(r))
        for ch in word:
            cw, rows = thin[enc[ord(ch)]]
            for y, r in enumerate(rows):
                for i, v in enumerate(r):
                    if v:
                        px[y - first + top][x + i] = 3 if v == 1 else 2
            x += cw
        cells += [[px[8 * r + y][8 * c:8 * c + 8] for y in range(8)] for r in range(h) for c in range(w)]
    old = lambda t: [[(wgfx[16 * t + 2 * y] >> 7 - x & 1) | (wgfx[16 * t + 2 * y + 1] >> 7 - x & 1) << 1   # noqa: E731
                      for x in range(8)] for y in range(8)]
    cells += [old(t)[4:] + old(u)[:4] for t, u in ((0x16, 0x19), (0x17, 0xFF), (0x18, 0x1A))]
    for t, px in zip(YN_TILES, cells):
        wgfx[16 * t:16 * t + 16] = b"".join(
            bytes(sum((r[x] >> p & 1) << 7 - x for x in range(8)) for p in (0, 1)) for r in px)
    open(os.path.join(outdir, "yesno_tiles.inc"), "w").write(
        "YN_YES = $%02x\nYN_NO = $%02x\nYN_GTL = $%02x\n" % (YN_TILES[0], YN_TILES[6], YN_TILES[8]))
    # the battle's time gauge (ex/gauge9.asm), as Advance draws it: its ends, the
    # bar 0-8 pixels of 8, the full gauge's line (1 window, 2 frame, 3 edge or bar)
    # (no 3 in the ends on the middle line: there it is the bar's colour)
    end = ["11111122", "11111223", "11112231", "11112221", "11112231", "11111223", "11111122", "11111111"]
    end2 = ["23111111", "22311111", "12231111", "12221111", "12231111", "22311111", "23111111", "11111111"]
    bars = [["2" * 8, "1" * 8] + [c * n + "1" * (8 - n) for c in "232"] + ["1" * 8, "2" * 8, "1" * 8] for n in range(9)]
    full = ["2" * 8, "1" * 8, "1" * 8, "3" * 8, "1" * 8, "1" * 8, "2" * 8, "1" * 8]
    for k, t in enumerate([end, end2] + bars + [full]):
        wgfx[(GAUGE + k) * 16:(GAUGE + k + 1) * 16] = b"".join(
            bytes((int("".join(str(int(c) & 1) for c in r), 2), int("".join(str(int(c) >> 1) for c in r), 2))) for r in t)
    # the Save and Load screens' star, a cleared game's (menu/save9.asm)
    star = ["11132111", "11132111", "33333332", "13333321", "11333211", "11323211", "13211321", "12111211"]
    wgfx[STAR * 16:(STAR + 1) * 16] = b"".join(
        bytes((int("".join(str(int(c) & 1) for c in r), 2), int("".join(str(int(c) >> 1) for c in r), 2))) for r in star)
    lines = [".list off", "", ".define WindowGfxSize $1000", "", "WindowGfx:", ""]
    for k in range(0, len(wgfx), 16):
        lines.append("        .byte   " + ",".join("$%02x" % x for x in wgfx[k:k + 16]))
    lines.append(".list on")
    open(os.path.join(outdir, "window_gfx.asm"), "w").write("\n".join(lines) + "\n")


# Advance names every map (GBA text 2327 + GBA map id, "Not Used n" for the
# unused ids); the main menu's location window and the title on entering a
# map show the name of the GBA map that the SNES map is drawn from (gba_field's
# rep_plan; others keep the SNES title).
LOC_TEXT0 = 2327


def slot_of(c):
    """SNES name slot ($1500 + slot * 6) of GBA character c (CHAR)."""
    return next(k for k, v in enumerate(CHAR) if v == 244 + c)


def location_names(g, ptrs, dec, enc):
    """LocMap9: per SNES map (512) its name + 1 (0: none); LocName9: the
    names (.faraddr), LocBrk9: where each one's second line starts."""
    import gba_field as gf
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rom = gf.Rom(g)
    best = {}                       # (the maps' plan: with the match of G0 alone the Tower of
    for m, parts in gf.rep_plan(root, rom, gf.SnesMaps(root), []):      # Zot's second floor was
        for k, _, _ in parts:                                           # Castle Baron's)
            k = gf.WIDE[k][0] if k in gf.WIDE else k
            if k < 345 and not gba_text.decode(g, ptrs[LOC_TEXT0 + k], dec).startswith("Not Used"):
                best[m] = k
                break
    names, ids, brks = [], {}, []
    per_map = [0] * 515                 # (and the worlds: GBA maps 0-2)
    best.update({512 + k: k for k in range(3)})
    for m in range(515):
        if m not in best:
            continue
        raw = gba_text.decode(g, ptrs[LOC_TEXT0 + best[m]], dec)
        # a character's name ({158} + GBA character): "$06 $10 + slot", the name
        # from RAM ($1500 + slot * 6) at draw time (menu/main9.asm ML9Copy)
        raw = re.sub(r"\{(15[89A-F]|16[0-3])\}", lambda mm: "\x06%c" % chr(0x110 + slot_of(int(mm.group(1), 16) - 0x158)), raw)
        parts = [re.sub(r" {2,}", " ", re.sub(r"\{[0-9A-F]{3}\}", "", t)).strip() for t in raw.split("{156}")]
        key = tuple(parts)
        if key not in ids:
            out, brk = bytearray(), 0
            for n, part in enumerate(parts):
                if n:
                    brk = len(out)
                for ch in part:
                    if ord(ch) >= 0x100:                # (the slot after $06)
                        out.append(ord(ch) - 0x100)
                    elif ch == "\x06":
                        out.append(0x06)
                    elif ch in SNES_CODE:
                        out.append(SNES_CODE[ch])
                    elif ord(ch) in enc:
                        out += bytes((0x04, enc[ord(ch)] & 0xFF, enc[ord(ch)] >> 8))
                if n + 1 < len(parts):
                    out.append(SNES_CODE[" "])
            out.append(0)
            ids[key] = len(names)
            names.append(bytes(out))
            brks.append(brk)
        per_map[m] = ids[key] + 1
    lines = ["", "; the main menu's location names (tools/gba_names.py location_names)",
             ".pushseg", '.segment "ex_menu2"', "LocMap9:"]
    lines += ["        .byte   " + ",".join("%d" % v for v in per_map[k:k + 16]) for k in range(0, 512, 16)]
    lines.append("LocWorld9:\n        .byte   " + ",".join("%d" % v for v in per_map[512:]))
    lines.append("LocBrk9:")
    lines += ["        .byte   " + ",".join("%d" % v for v in brks[k:k + 16]) for k in range(0, len(brks), 16)]
    lines.append("LocName9:")
    lines += ["        .addr   LocName9_%d" % k for k in range(len(names))]
    for k, b in enumerate(names):
        lines.append("LocName9_%d:\n        .byte   %s" % (k, ",".join("$%02X" % x for x in b)))
    lines.append(".popseg")
    # the same names as glyphs, $FF ends, for the title on entering a map
    # (ex/fld_vwf.asm); 0: one with a character's name (the SNES title does it)
    lines += [".pushseg", '.segment "ex_ach"', "LocGlyph9:"]
    whole = [" ".join(key) for key in ids]
    assert all(enc[ord(c)] < 0xFF for t in whole for c in t if ord(c) >= 0x20 and ord(c) < 0x100)
    lines += ["        .addr   %s" % ("0" if "\x06" in t else "LocGlyph9_%d" % k) for k, t in enumerate(whole)]
    lines += ["LocGlyph9_%d:\n        .byte   %s" % (k, ",".join("$%02X" % enc[ord(c)] for c in t) + ",$FF")
              for k, t in enumerate(whole) if "\x06" not in t]
    lines.append(".popseg")
    assert len(names) < 255
    print("location names: %d maps, %d names" % (sum(1 for v in per_map if v), len(names)))
    return lines


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == gba_text.GAME_CODE, "not FF4 Advance (USA)"
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    ptrs = gba_text.strings(g)
    dec = gba_text.load_table(g)
    name = lambda i: ascii_name(g, ptrs, dec, i)     # noqa: E731
    font(g, outdir)

    long_tables = {}

    # items: icon + 8
    jp = rip_entries("btlgfx/text/item_name_jp.asm", "ItemName")
    ent = []
    for i in range(256):
        icon = jp[i][0] if jp[i][0] != 0xFF else 0xFF
        ent.append(bytes([icon]) + encode_field(name(ITEM0 + i) if i else "", 8))
    # ids $100-$1FF (9-bit item ids, docs/p3_plan.md): GBA item g is id
    # g + NEW_ITEM_SHIFT; icon from the GBA item record (4 bytes before its
    # price), name shortened like the others
    gba_icon = {0: 0xFF}
    for gi in range(1, 0xFC):                 # GBA icon class -> SNES icon tile
        if jp[gi][0] != 0xFF:
            gba_icon[g[GBA_ITEM_REC + gi * 20 - 4]] = jp[gi][0]
    ent9 = []
    long_hi = []
    for i in range(256, 512):
        gi = i - NEW_ITEM_SHIFT
        if NEW_ITEM_FIRST <= gi <= NEW_ITEM_LAST:
            icon = gba_icon.get(g[GBA_ITEM_REC + gi * 20 - 4], 0xFF)
            ent9.append(bytes([icon]) + encode_field(name(ITEM0 + gi), 8))
            long_hi.append(ITEM0 + gi)
        else:
            ent9.append(bytes([0xFF] * 9))
            long_hi.append(None)
    long_tables["LongItemName"] = [None] + [ITEM0 + i for i in range(1, 256)] + long_hi
    open(os.path.join(outdir, "item_name9.asm"), "w").write(
        asm_table("ItemName9", ent9, "items $100-$1FF: icon + 8 (tools/gba_names.py)")
        + ".export ItemName9\n")
    open(os.path.join(outdir, "item_name.asm"), "w").write(
        asm_table("ItemName", ent, "item names: GBA, shortened to icon + 8 (tools/gba_names.py)")
        .replace(".list off\n", ".list off\n\n.define ItemNameSize $0900\n.define ItemNameArrayLength 256\n", 1))

    # spells: icon + 5
    jp = rip_entries("btlgfx/text/magic_name_jp.asm", "MagicName")
    ent = [bytes([jp[i][0]]) + encode_field(name(MAGIC0 + i), 5) if i else jp[i] for i in range(72)]
    long_tables["LongMagicName"] = [MAGIC0 + i for i in range(72)]
    open(os.path.join(outdir, "magic_name.asm"), "w").write(
        asm_table("MagicName", ent, "spell names").replace(
            ".list off\n", ".list off\n\n.define MagicNameSize $01B0\n.define MagicNameArrayLength 72\n", 1))

    # monster attacks: 8 (real ones; the dummy entries keep their bytes)
    jp = rip_entries("btlgfx/text/attack_name_jp.asm", "AttackName")
    ent = [encode_field(name(ATTACK0 + i), 8) if i < 116 else jp[i] for i in range(184)]
    long_tables["LongAttackName"] = [ATTACK0 + i if i < 116 else None for i in range(184)]
    open(os.path.join(outdir, "attack_name.asm"), "w").write(
        asm_table("AttackName", ent, "monster attack names").replace(
            ".list off\n", ".list off\n\n.define AttackNameSize $05C0\n.define AttackNameArrayLength 184\n", 1))

    # monsters: 8 (one block, as the rip)
    mon = b"".join(encode_field(name(MONSTER0 + i), 8) for i in range(224))
    # ids $100-$13A: the GBA's new monsters 224-282 (9-bit ids, P3 M0)
    long_tables["LongMonsterName"] = ([MONSTER0 + i for i in range(224)] + [None] * 32 +
                                      [MONSTER0 + 224 + k if k < NEW_MONSTERS else None
                                       for k in range(256)])
    open(os.path.join(outdir, "monster_name.asm"), "w").write(
        ".list off\n\n.define MonsterNameSize $0700\n\nMonsterName:\n" +
        "\n".join("        .byte   " + ",".join("$%02x" % x for x in mon[k:k + 16])
                  for k in range(0, len(mon), 16)) + "\n.list on\n")
    mon9 = b"".join(encode_field(name(MONSTER0 + 224 + k) if k < NEW_MONSTERS else "", 8)
                    for k in range(256))
    open(os.path.join(outdir, "monster_name9.asm"), "w").write(
        "; monster names, ids $100-$1FF (tools/gba_names.py)\n\nMonsterName9:\n" +
        "\n".join("        .byte   " + ",".join("$%02x" % x for x in mon9[k:k + 16])
                  for k in range(0, len(mon9), 16)) + "\n.export MonsterName9\n")

    # commands: 5; classes: 6; characters: 6
    def fixed(label, path, n, size, ids, extra=None):
        jp = rip_bytes(path, label)
        ent = []
        for i in range(n):
            t = ids[i]
            if t is None:
                ent.append(jp[i * size:(i + 1) * size])
            else:
                ent.append(encode_field(name(t) if isinstance(t, int) else t, size))
        return ent
    ent = fixed("BattleCmdName", "menu/text/battle_cmd_name_jp.asm", 32, 5, CMD)
    long_tables["LongCmdName"] = CMD + CMD9
    open(os.path.join(outdir, "battle_cmd_name.asm"), "w").write(
        asm_table("BattleCmdName", ent, "battle command names").replace(
            ".list off\n", ".list off\n\n.define BattleCmdNameSize $00A0\n.define BattleCmdNameArrayLength 32\n", 1))
    ent = fixed("ClassName", "menu/text/class_name_jp.asm", 14, 6, CLASS)
    long_tables["LongClassName"] = CLASS
    open(os.path.join(outdir, "class_name.asm"), "w").write(
        asm_table("ClassName", ent, "class names").replace(
            ".list off\n", ".list off\n\n.define ClassNameSize $0054\n.define ClassNameArrayLength 14\n", 1))
    ent = fixed("CharName", "menu/text/char_name_jp.asm", 14, 6, CHAR)
    open(os.path.join(outdir, "char_name.asm"), "w").write(
        asm_table("CharName", ent, "character names").replace(
            ".list off\n", ".list off\n\n.define CharNameSize $0054\n.define CharNameArrayLength 14\n", 1))

    # statuses: null-terminated, at most 8
    jp = rip_entries("btlgfx/text/status_name_jp.asm", "StatusName")
    ent = []
    for i in range(32):
        if i in STATUS:
            s = shorten(name(STATUS[i]), 8)
            ent.append(bytes(SNES_CODE[c] for c in s) + b"\0")
        else:
            ent.append(jp.get(i, b"\0"))
    long_tables["LongStatusName"] = [STATUS.get(i) for i in range(32)]
    open(os.path.join(outdir, "status_name.asm"), "w").write(
        asm_table("StatusName", ent, "status names").replace(
            ".list off\n", ".list off\n\n.define StatusNameSize $%04X\n.define StatusNameArrayLength 32\n"
            % sum(len(b) for b in ent), 1))

    # full GBA names for the proportional text, in the menu VWF's codes:
    # SNES codes where the character has one, else "$04, lo, hi" (a GBA
    # glyph code); $00 ends
    lines = ["; full GBA names by SNES id (tools/gba_names.py)", ""]
    strings = {}
    for label, ids in long_tables.items():
        lines.append(label + ":")
        for t in ids:
            lines.append("        .faraddr %s" % ("LongNone" if t is None else "LongStr_%d" % t))
            if t is not None:
                strings[t] = True
    lines.append("LongNone:\n        .byte   $00")
    for t in sorted(strings):
        out = bytearray()
        codes = list(gba_text.codes(g, ptrs[t], 0x0C))
        chars = [(c, chr(dec[c])) for c in codes if c in dec]
        while chars and chars[0][1] == " ":
            chars.pop(0)
        while chars and chars[-1][1] == " ":
            chars.pop()
        for c, ch in chars:
            if ch in SNES_CODE:
                out.append(SNES_CODE[ch])
            else:
                out += bytes((0x04, c & 0xFF, c >> 8))
        out.append(0x00)
        lines.append("LongStr_%d:\n        .byte   %s" % (t, ",".join("$%02x" % x for x in out)))
    lines.append(".export " + ", ".join(long_tables))
    open(os.path.join(outdir, "long_names.asm"), "w").write("\n".join(lines) + "\n")
    # menu labels
    import json
    tm = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "text_map.json")))
    lines = ["; menu labels (tools/gba_names.py from tools/text_map.json): each is",
             "; \"$03, n\", label n of MenuLabel (build/u/menu_labels.asm, bank $B6)"]
    labels = []
    for key, v in sorted(tm["menu_label"].items()):
        text = name(v["gba"]) if "gba" in v else v["en"]
        if "line" in v:                     # one line of a GBA text ({156} ends a line)
            raw = gba_text.decode(g, ptrs[v["gba"]], dec).split("{156}")[v["line"]]
            text = re.sub(r" {2,}", " ", re.sub(r"\{[0-9A-F]{3}\}", "", raw)).strip()
        text = text.replace("\\pad", "\x00")
        if key.endswith(tuple("_ALPHA_STR%d" % i for i in range(1, 9))):
            # naming grid: 10 raw codes a row, read by index ($00 = no letter)
            b = [0x00 if ch == "\x00" else SNES_CODE.get(ch, SNES_CODE["?"]) for ch in text]
            b = (b + [0x00] * 10)[:10]
        else:
            b = [0x02, v["cells"]] + [0x04, 0, 0] * v.get("lead", 0)   # (GBA spaces, after a button)
            for part in re.split(r"(\\t\d+)", text):      # \tN: on at cell N
                if part.startswith("\\t"):
                    b += [0x05, int(part[2:])]
                    continue
                for ch in part:
                    b.append(0xFF if ch == "\x00" else SNES_CODE.get(ch, SNES_CODE["?"]))
            labels.append((key, b + [0x00]))
            b = [0x03, len(labels) - 1]
            if key.endswith("_SHOP_STR") or key.startswith("HANDEDNESS"):
                # fixed 4-byte entries (shop.asm, equip.asm, status.asm)
                b = b + [0x00, 0x00]
        lines.append(".define %s %s" % (key, ",".join("$%02X" % x for x in b)))
    open(os.path.join(outdir, "menu_text.inc"), "w").write("\n".join(lines) + "\n")
    assert len(labels) <= 256
    lines = ["; menu labels: \"$02, cells\" + SNES codes (tools/gba_names.py)", "", "MenuLabel:"]
    lines += ["        .addr   ML_%s" % key for key, b in labels]
    lines += ["ML_%s:\n        .byte   %s" % (key, ",".join("$%02X" % x for x in b)) for key, b in labels]
    open(os.path.join(outdir, "menu_labels.asm"), "w").write("\n".join(lines) + "\n")
    # battle messages and battle dialogue (text_map: GBA index), in the battle
    # VWF's codes: SNES codes, "$04 lo hi" GBA glyph, "$06 t" a variable
    # (t: 0/1 number $359a/$359d, 2 character in battle, 3 item, 4 spell or
    # attack, $10 + n the name of character n); $00 ends
    import gba_ai
    gba_party = [0, 1, 5, 2, 9, 3, 4, 6, 7, 8, 10, 11]   # {158}.. -> SNES name
    enc = {ch: code for code, ch in dec.items()}
    lines = ["; GBA battle messages and dialogue (tools/gba_names.py)", ""]
    for label, sec, jp_file, jp_label in (
            ("BtlMsgText", "battle_msg", "btlgfx/text/battle_msg_jp.asm", "BattleMsg"),
            ("BtlDlgText", "battle_dlg", "btlgfx/text/battle_dlg_jp.asm", "BattleDlg")):
        jp = rip_entries(jp_file, jp_label)
        n = len(jp)
        lines.append(label + ":")
        extra = gba_ai.MSG_EXTRA if sec == "battle_dlg" else [0x1FF]     # (the new monsters': $BA ..; Deadly's: 59)
        assert n == (186 if sec == "battle_dlg" else 59)
        lines += ["        .faraddr %s_%d" % (label, i) for i in range(n + len(extra))]
        lines += [".pushseg", '.segment "ex_ai9"']
        for i in range(n + len(extra)):
            ent = tm[sec].get(str(i)) if i < n else {"gba": [extra[i - n]]}
            jpvars = [] if i >= n else [jp[i][k + 1] & 0x7F for k in range(len(jp[i]) - 1) if jp[i][k] == 0x06]
            out = bytearray()
            if ent and sec == "battle_msg" and i == 30:
                out += bytes((0x06, 0, SNES_CODE["/"], 0x06, 1))
            elif ent:
                text = gba_text.decode(g, ptrs[ent["gba"][0]], dec)
                for tok in re.findall(r"\{[0-9A-F]{3}\}|.", text):
                    if tok[0] == "{":
                        c = int(tok[1:4], 16)
                        if 0x158 <= c <= 0x163:
                            out += bytes((0x06, 0x10 + gba_party[c - 0x158]))
                        elif c in (0x17B, 0x17E) and jpvars:
                            out += bytes((0x06, jpvars.pop(0)))
                        elif c == 0x156:
                            out.append(0xFF)
                        continue
                    if tok in SNES_CODE:
                        out.append(SNES_CODE[tok])
                    elif ord(tok) in enc:
                        out += bytes((0x04, enc[ord(tok)] & 0xFF, enc[ord(tok)] >> 8))
            out.append(0)
            lines.append("%s_%d:\n        .byte   %s" % (label, i, ",".join("$%02X" % x for x in out)))
        lines.append(".popseg")
    open(os.path.join(outdir, "battle_text.asm"), "w").write("\n".join(lines) + "\n")
    # map titles (text_map: GBA index or our English), SNES codes / $04
    lines = ["; map titles (tools/gba_names.py)", "", "FldMapTitleTbl:"]
    # 0-120: the SNES titles; 128-137: the new areas' (P4: GBA area names
    # 2677-2686, shown on maps $17F+ through MapExt9 +23); 121-127 empty
    lines += ["        .faraddr FldMapTitle_%d" % i for i in range(138)]
    brk = [0] * 138
    for i in range(138):
        if 121 <= i < 128:
            v = {"en": ""}
        elif i >= 128:
            t = gba_text.decode(g, ptrs[2677 + i - 128], dec)
            v = {"en": re.sub(r" {2,}", " ", re.sub(r"\{[0-9A-F]{3}\}", " ", t)).strip()}
        else:
            v = tm["map_title"].get(str(i), {"en": ""})
        def codes(t):
            # a character's name ({158} + GBA character) as one mark: "$06
            # $10 + slot" (ex/btl_vwf.asm Var, menu/main9.asm ML9Name)
            t = re.sub(r"\{(15[89A-F]|16[0-3])\}", lambda m: chr(0x110 + slot_of(int(m.group(1), 16) - 0x158)), t)
            return re.sub(r" {2,}", " ", re.sub(r"\{[0-9A-F]{3}\}", "", t))
        text = v["en"] if "en" in v else name(v["gba"][0])
        if "gba" in v and re.search(r"\{(15[89A-F]|16[0-3])\}", gba_text.decode(g, ptrs[v["gba"][0]], dec)):
            text = codes(gba_text.decode(g, ptrs[v["gba"][0]], dec).replace("{156}", " ")).strip()
        # where the GBA breaks the title in two lines ({156}): the menu's
        # location window (menu/main9.asm) draws the rest on a second line
        cut = None
        src = v["gba"][0] if "gba" in v else 2677 + i - 128 if i >= 128 else None
        if src is not None:
            first = gba_text.decode(g, ptrs[src], dec).split("{156}")
            if len(first) > 1:
                cut = len(codes(first[0]).strip()) + 1
        out = bytearray()
        for k, ch in enumerate(text):
            if k == cut:
                brk[i] = len(out)
            if ord(ch) >= 0x110:
                out += bytes((0x06, ord(ch) - 0x100))
            elif ch in SNES_CODE:
                out.append(SNES_CODE[ch])
            elif ord(ch) in enc:
                out += bytes((0x04, enc[ord(ch)] & 0xFF, enc[ord(ch)] >> 8))
        out.append(0)
        lines.append("FldMapTitle_%d:\n        .byte   %s" % (i, ",".join("$%02X" % x for x in out)))
    lines.append("; per title: the byte where its second line starts (0: one line); in")
    lines.append("; bank $88 with the menu code that reads it (menu/main9.asm)")
    lines.append(".pushseg")
    lines.append('.segment "ex_menu2"')
    lines.append("FldMapTitleBrk:")
    lines += ["        .byte   " + ",".join("%d" % b for b in brk[k:k + 16]) for k in range(0, 138, 16)]
    lines.append(".popseg")
    lines += location_names(g, ptrs, dec, enc)
    open(os.path.join(outdir, "map_title.asm"), "w").write("\n".join(lines) + "\n")
    # item descriptions (menu, items $CE-$E6): "$02 17" (the window's cells)
    # + SNES codes / $04, $00 ends; the GBA's soft breaks {183} are spaces
    lines = ["; item descriptions (tools/gba_names.py)", "", "ItemDescU:"]
    lines += ["        .faraddr ItemDescU_%d" % i for i in range(48)]
    for i in range(48):
        v = tm["item_desc"].get(str(i), {"en": ""})
        if "en" in v:
            text = v["en"]
        else:
            text = gba_text.decode(g, ptrs[v["gba"][0]], dec).replace("{183}", "")
            text = re.sub(r"\{[0-9A-F]{3}\}", " ", text)
            text = re.sub(r" {2,}", " ", text).strip()
        if text == "Test":
            text = ""
        out = bytearray((0x02, 26))              # (the Items screen's window)
        for ch in text:
            if ch in SNES_CODE:
                out.append(SNES_CODE[ch])
            elif ord(ch) in enc:
                out += bytes((0x04, enc[ord(ch)] & 0xFF, enc[ord(ch)] >> 8))
        out.append(0)
        lines.append("ItemDescU_%d:\n        .byte   %s" % (i, ",".join("$%02X" % x for x in out)))
    # every item's description (P3 leftover): GBA string 1949 + GBA item id;
    # SNES ids $00-$FB are the GBA ids, $10C+ are GBA $FC+ (+$10, P3)
    desc_label, all_lines = {}, []

    wid = open(os.path.join(os.path.dirname(outdir), "gba", "font_thin.wid"), "rb").read()

    def wrap(text, px):
        """lines of at most px pixels (the menu's thin font)"""
        rows, row = [], ""
        for word in text.split():
            new = (row + " " + word).strip()
            if row and sum(wid[enc[ord(ch)]] for ch in new) > px:
                rows.append(row)
                row = word
            else:
                row = new
        return rows + [row]

    def desc_bytes(text):
        out = bytearray((0x02, 26))              # (the Items screen's window)
        for ch in text:
            if ch in SNES_CODE:
                out.append(SNES_CODE[ch])
            elif ord(ch) in enc:
                out += bytes((0x04, enc[ord(ch)] & 0xFF, enc[ord(ch)] >> 8))
        out.append(0)
        return bytes(out)
    lines.append(".export ItemDescU")
    open(os.path.join(outdir, "item_desc.asm"), "w").write("\n".join(lines) + "\n")
    lines = ["; every item's description (tools/gba_names.py; in ex_field)", "", "ItemDescAll:"]
    for sid in range(512):
        gi = sid if sid < 0xFC else (sid - 0x10 if 0x10C <= sid <= 0x154 else -1)
        text = ""
        if gi >= 0:
            text = gba_text.decode(g, ptrs[1949 + gi], dec).replace("{183}", "")
            text = re.sub(r"\{[0-9A-F]{3}\}", " ", text)
            text = re.sub(r" {2,}", " ", text).strip()
            if text.lower() in ("none", "test", "dummy"):
                text = ""
        b = b"".join(desc_bytes(x) for x in wrap(text, 208)) + b"\xff"
        if b not in desc_label:
            desc_label[b] = "ItemDescAll_%d" % len(desc_label)
            all_lines.append("%s:\n        .byte   %s" % (desc_label[b], ",".join("$%02X" % x for x in b)))
        lines.append("        .faraddr %s" % desc_label[b])
    lines += all_lines
    lines.append(".export ItemDescAll")
    # the Items screen's target window (menu/items9.asm): the descriptions of
    # the items used on a character ($CE-$E1), wrapped to its 8 cells
    lines += ["", ".pushseg", '.segment "ex_menu2"', "ItemDescT9:"]
    body = []
    for sid in range(0xCE, 0xE2):
        text = gba_text.decode(g, ptrs[1949 + sid], dec).replace("{183}", "")
        text = re.sub(r"\{[0-9A-F]{3}\}", " ", text)
        lines.append("        .addr   ItemDescT9_%02X" % sid)
        body.append("ItemDescT9_%02X:" % sid)
        for row in wrap(text, 64):            # each line; $FF ends the list
            body.append("        .byte   " + ",".join("$%02X" % x for x in b"\x02\x08" + desc_bytes(row)[2:]))
        body.append("        .byte   $FF")
    lines += body
    # the spells' (menu/mag9.asm): GBA string 4781 + spell id; the ones used in
    # the menu ($0E-$1B) also for the target window
    def spell(i):
        text = gba_text.decode(g, ptrs[4781 + i], dec).replace("{183}", "") if 0 < i < 72 else ""
        text = re.sub(r" {2,}", " ", re.sub(r"\{[0-9A-F]{3}\}", " ", text)).strip()
        return "" if text.endswith("Dummy") else text
    lines += ["MagDescT9:"] + ["        .addr   MagDescT9_%02X" % i for i in range(0x0E, 0x1C)]
    for i in range(0x0E, 0x1C):
        lines.append("MagDescT9_%02X:" % i)
        for row in wrap(spell(i), 64):
            lines.append("        .byte   " + ",".join("$%02X" % x for x in b"\x02\x08" + desc_bytes(row)[2:]))
        lines.append("        .byte   $FF")
    lines += [".popseg", "", ".pushseg", '.segment "ex_portail"', "MagDesc9:"]
    lines += ["        .faraddr MagDesc9_%02X" % i for i in range(0x48)]
    for i in range(0x48):
        b = b"".join(desc_bytes(x) for x in wrap(spell(i), 208)) + b"\xff"
        lines.append("MagDesc9_%02X:\n        .byte   %s" % (i, ",".join("$%02X" % x for x in b)))
    lines += [".popseg", "", ".export MagDesc9, MagDescT9, Title9Gfx, Title9X", ".pushseg", '.segment "ex_title9"']
    # the title menu's texts (ex/title9.asm): the thin font, 8 tiles each, OBJ
    # tiles with colour 1 the ink, 2 the shadow
    gly = open(os.path.join(os.path.dirname(outdir), "gba", "font_thin.gly"), "rb").read()
    lines.append("Title9Gfx:")
    left = []                       # each text's x: its ink centred on the crystal (127.5)
    for text in ("New Game", "Load Game", "Extra", "Bestiary", "Music Player"):
        px, x = [[0] * 80 for _ in range(8)], 0
        for ch in text:
            c = enc[ord(ch)]
            for y in range(8):
                ink, sh = (int.from_bytes(gly[32 * c + 4 * y + o:32 * c + 4 * y + o + 2], "little") for o in (0, 2))
                for b in range(16):
                    if x + b < 80:
                        px[y][x + b] = 1 if ink >> (15 - b) & 1 else 2 if sh >> (15 - b) & 1 else px[y][x + b]
            x += wid[c]
        ink = [b for b in range(64) if any(row[b] == 1 for row in px)]
        left.append(int(127.5 - (ink[0] + ink[-1]) / 2 + 0.5))
        for t in range(8):
            q = b"".join(bytes(sum((px[y][8 * t + b] >> p & 1) << (7 - b) for b in range(8)) for p in (0, 1)) for y in range(8))
            lines.append("        .byte   " + ",".join("$%02X" % v for v in q + bytes(16)))
    lines += ["Title9X:", "        .byte   " + ",".join("%d" % v for v in left)]
    # Advance's order for Sort: measured (every item sorted on the GBA,
    # 2026-12-21), as ranges of GBA ids: usable, battle, key items, then the
    # weapons and armor by kind
    order = []
    for r in ITEM_ORDER.split():
        a, b = (r.split("-") + [r])[:2]
        order += range(int(a, 16), int(b, 16) + 1)
    lines += ["ItemOrder9:"]
    sids = [gi if gi < 0xFC else gi + 0x10 for gi in order]
    for i in range(0, len(sids), 12):
        lines.append("        .word   " + ",".join("$%03X" % x for x in sids[i:i + 12]))
    lines += ["        .word   $FFFF", ".popseg", ".export ItemDescT9, ItemOrder9"]
    open(os.path.join(outdir, "item_desc9.asm"), "w").write("\n".join(lines) + "\n")
    # SNES code -> GBA glyph code for the menu VWF
    enc = {ch: code for code, ch in gba_text.load_table(g).items()}
    glyph = [0] * 256
    for ch, code in SNES_CODE.items():
        glyph[code] = enc[ord(ch)]     # (the engines keep digits 8x8 in text)
    open(os.path.join(outdir, "menu_glyph.bin"), "wb").write(struct.pack("<256H", *glyph))
    print("names: %d tables, %d long names, %d labels" % (len(long_tables), len(strings), len(tm["menu_label"])))


if __name__ == "__main__":
    main()
