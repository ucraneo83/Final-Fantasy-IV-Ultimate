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
# SNES battle command -> GBA command name (the GBA list is in another order)
CMD = [4352, 4354, 4356, 4359, 4360, 4353, 4355, 4361, 4365, 4367, 4366, 4357,
       4358, 4362, 4363, 4364, 4369, 4368, 4370, 4376, 4371, None, 4372, 4373,
       4374, 4375, 4382, 4383, 4378, 4377, None, None]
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


def ascii_name(g, ptrs, dec, i):
    s = gba_text.decode(g, ptrs[i], dec)
    s = re.sub(r"\{[0-9A-F]{3}\}", "", s).strip()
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
    lines = [".list off", "", ".define WindowGfxSize $1000", "", "WindowGfx:", ""]
    for k in range(0, len(wgfx), 16):
        lines.append("        .byte   " + ",".join("$%02x" % x for x in wgfx[k:k + 16]))
    lines.append(".list on")
    open(os.path.join(outdir, "window_gfx.asm"), "w").write("\n".join(lines) + "\n")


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
    long_tables["LongItemName"] = [ITEM0 + i for i in range(256)]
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
    long_tables["LongMonsterName"] = [MONSTER0 + i for i in range(224)]
    open(os.path.join(outdir, "monster_name.asm"), "w").write(
        ".list off\n\n.define MonsterNameSize $0700\n\nMonsterName:\n" +
        "\n".join("        .byte   " + ",".join("$%02x" % x for x in mon[k:k + 16])
                  for k in range(0, len(mon), 16)) + "\n.list on\n")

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
    long_tables["LongCmdName"] = CMD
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

    # full GBA names for the proportional text (GBA codes, 0x0C ends)
    lines = ["; full GBA names by SNES id (tools/gba_names.py)", ""]
    strings = {}
    for label, ids in long_tables.items():
        lines.append(label + ":")
        for t in ids:
            lines.append("        .faraddr %s" % ("LongNone" if t is None else "LongStr_%d" % t))
            if t is not None:
                strings[t] = True
    lines.append("LongNone:\n        .byte   $0c")
    for t in sorted(strings):
        out = bytearray()
        for c in gba_text.codes(g, ptrs[t], 0x0C):
            if c < 0x80:
                out.append(c)
            else:
                out += bytes((0xC0 | c >> 6, 0x80 | (c & 0x3F)))
        out.append(0x0C)
        lines.append("LongStr_%d:\n        .byte   %s" % (t, ",".join("$%02x" % x for x in out)))
    lines.append(".export " + ", ".join(long_tables))
    open(os.path.join(outdir, "long_names.asm"), "w").write("\n".join(lines) + "\n")
    print("names: %d tables, %d long names" % (len(long_tables), len(strings)))


if __name__ == "__main__":
    main()
