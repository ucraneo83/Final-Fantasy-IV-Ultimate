"""FF4 Advance data changes for the ff4u build (P2, docs/notes/gba_data.md).

Reads the ripped SNES tables and the GBA ROM, and writes copies of the
tables with Advance's values where the GBA differs for the base game:
  attack_prop.asm   spell and attack power (GBA 0x0E64F4, 16-byte records,
                    +1 power), for the SNES entries $00-$AC
  item_price.asm    prices (GBA 0x0ECBE8, 20-byte records, u32 at +0) for
                    the SNES items $00-$FB, in the SNES encoding (x10, or
                    $80 + x1000)
Every change is printed. No GBA data is written to the repository: the
outputs go to build/u (untracked).

Usage: python3 -I tools/gba_data.py vanilla_gba/ff4a.gba build/u
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_text  # noqa: E402

ATTACK = 0x0E64F4
PRICE = 0x0ECBE8
NEW_ITEM_FIRST, NEW_ITEM_LAST, NEW_ITEM_SHIFT = 0xFC, 0x144, 0x10


def patch_table(path, label, fn, out):
    """Copy a ripped table, calling fn(index, bytearray) for each record."""
    src = open(path).read()
    k = [0]

    def rec(m):
        b = bytearray(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(3)))
        fn(int(m.group(1), 16), b)
        lines = "".join("        .byte   " + ",".join("$%02x" % x for x in b[i:i + 16]) + "\n"
                        for i in range(0, len(b), 16))
        return "%s_%s:\n%s%s" % (label, m.group(1), m.group(2), lines)
    src = re.sub(r"^%s_([0-9a-f]{4}):\n((?:[A-Za-z_]\w*:\n)*)((?:\s+\.byte[^\n]*\n)+)" % label,
                 rec, src, flags=re.M)
    open(out, "w").write(src)


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == gba_text.GAME_CODE, "not FF4 Advance (USA)"
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)

    def attack(i, b):
        if i > 0xAC:
            return
        power = g[ATTACK + i * 16 + 1]
        if power != b[1]:
            print("attack $%02X: power %d -> %d" % (i, b[1], power))
            b[1] = power
    patch_table("battle/data/attack_prop_jp.asm", "AttackProp", attack,
                os.path.join(outdir, "attack_prop.asm"))

    def price(i, b):
        if i >= 0xFC:
            return
        old = (b[0] & 0x7F) * 1000 if b[0] & 0x80 else b[0] * 10
        new = struct.unpack_from("<I", g, PRICE + i * 20)[0]
        if new == old:
            return
        if new % 1000 == 0 and new // 1000 < 128 and (new >= 1280 or new % 10):
            enc = 0x80 | new // 1000
        else:
            assert new % 10 == 0 and new // 10 < 128, (i, new)
            enc = new // 10
        print("item $%02X: price %d -> %d" % (i, old, new))
        b[0] = enc
    patch_table("menu/data/item_price_jp.asm", "ItemPrice", price,
                os.path.join(outdir, "item_price.asm"))
    item_proxy(g, outdir)


def item_proxy(g, outdir):
    """ItemProxy9: for ids $100-$1FF, an SNES item of the same kind (its
    category checks use it; names, stats and effects use the full id)."""
    rec = lambda i, o: g[PRICE + i * 20 - 4 + o]     # noqa: E731 (+0 icon class, +8 use type)
    first = {}
    special = {0x19, 0x46, 0x4C, 0x60, 0xC8, 0xCA}   # ids with checks of their own
    for i in range(1, 0xFC):
        if i not in special:
            first.setdefault(rec(i, 0), i)
    out = []
    for i in range(0x100, 0x200):
        gi = i - NEW_ITEM_SHIFT
        if not NEW_ITEM_FIRST <= gi <= NEW_ITEM_LAST:
            out.append(0)
        elif rec(gi, 0):
            out.append(first[rec(gi, 0)])            # equipment: same icon class
        else:
            out.append({2: 0xB0, 3: 0xD3}.get(rec(gi, 8), 0xEF))   # battle item, potion, key item
    lines = ["; item kinds of ids $100-$1FF (tools/gba_data.py)", "", "ItemProxy9:"]
    lines += ["        .byte   " + ",".join("$%02x" % x for x in out[k:k + 16]) for k in range(0, 256, 16)]
    lines.append(".export ItemProxy9")
    open(os.path.join(outdir, "item_proxy.asm"), "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
