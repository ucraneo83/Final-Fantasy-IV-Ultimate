"""W3: Advance's bestiary data -> build/u/bestiary9.asm (docs/bestiary_plan.md).

From the GBA ROM at build time (nothing of it is committed): the entries in
Advance's order (records at 0x0CBACA, 16 bytes, monster id at +0; 253
entries) and, per entry, from the monster tables (docs/notes/gba_data.md):
HP (+4 u32), Strength (attack power +13), Defense (defense power +16),
Magic (spell power +25), Magic Def. (magic defense power +19), Gil (+10),
EXP (+8), the four treasure slots (0x0FB0AC +2; SNES item ids), the type
(+27), weakness (0x0FBE38 +1), resistance or absorb (+0: bit 7 absorb) and
the status immunities (+4, +5).

  python3 -I tools/gba_bestiary.py <ff4a.gba> <outdir>"""
import os
import struct
import sys

ORDER = 0x0CBACA
ENTRIES = 253
MONSTERS = 0x0F9110             # 28-byte records
MON_ITEMS = 0x0FB0AC            # 12 bytes: u16 rate, 4 x u16 items
MON_ELEM = 0x0FBE38             # 8 bytes
NEW_MONSTER_FIRST = 224         # GBA 224-282 -> SNES $100-$13A
NEW_ITEM_FIRST, NEW_ITEM_LAST, NEW_ITEM_SHIFT = 0xFC, 0x144, 0x10


def snes_monster(m):
    return m if m < NEW_MONSTER_FIRST else 0x100 + m - NEW_MONSTER_FIRST


def snes_item(i):
    return i + NEW_ITEM_SHIFT if NEW_ITEM_FIRST <= i <= NEW_ITEM_LAST else i


def main():
    g = open(sys.argv[1], "rb").read()
    out = sys.argv[2]
    ids, hp, stat, gilexp, items, kinds = [], [], [], [], [], []
    for e in range(ENTRIES):
        m = struct.unpack_from("<H", g, ORDER + 16 * e)[0]
        r = g[MONSTERS + 28 * m:][:28]
        it = struct.unpack_from("<4H", g, MON_ITEMS + 12 * m + 2)
        el = g[MON_ELEM + 8 * m:][:8]
        ids.append(snes_monster(m))
        hp.append(struct.unpack_from("<I", r, 4)[0])
        stat.append((r[13], r[16], r[25], r[19]))
        gilexp.append(struct.unpack_from("<HH", r, 10)[0:1] + struct.unpack_from("<H", r, 8))
        items.append([snes_item(i) for i in it])
        absorb = el[0] & 0x7F if el[0] & 0x80 else 0
        resist = 0 if el[0] & 0x80 else el[0]
        kinds.append((r[27], el[1], resist, absorb, el[4], el[5]))
    lines = ["; Advance's bestiary (tools/gba_bestiary.py from the GBA ROM): entries in",
             "; Advance's order", "", "BEST9_COUNT = %d" % ENTRIES, "",
             "; SNES monster id of each entry", "Best9Mon:"]
    lines += ["        .word   " + ",".join("$%04x" % v for v in ids[k:k + 8]) for k in range(0, ENTRIES, 8)]
    lines += ["; HP (3 bytes)", "Best9Hp:"]
    lines += ["        .faraddr " + ",".join("%d" % v for v in hp[k:k + 8]) for k in range(0, ENTRIES, 8)]
    lines += ["; Strength, Defense, Magic, Magic Def.", "Best9Stat:"]
    lines += ["        .byte   " + ",".join("%d" % x for x in s) for s in stat]
    lines += ["; Gil, EXP", "Best9GilExp:"]
    lines += ["        .word   %d,%d" % ge for ge in gilexp]
    lines += ["; treasure: the four slots (SNES item ids; the last is the rare one)", "Best9Item:"]
    lines += ["        .word   " + ",".join("$%04x" % i for i in it) for it in items]
    lines += ["; type (Insect, Mage, Ghoul, Dragon, Undead, Pudding, Giant, Mech: bits",
              "; 0-7), weakness, resistance, absorb (Fire, Ice, Lightning, Darkness,",
              "; Holy, Throw: bits 0-5), status immunities (2 bytes)", "Best9Kind:"]
    lines += ["        .byte   " + ",".join("$%02x" % x for x in k) for k in kinds]
    lines.append(".export BEST9_COUNT, Best9Mon, Best9Hp, Best9Stat, Best9GilExp, Best9Item, Best9Kind")
    open(os.path.join(out, "bestiary9.asm"), "w").write("\n".join(lines) + "\n")
    print("bestiary: %d entries" % ENTRIES)


if __name__ == "__main__":
    main()
