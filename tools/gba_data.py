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
    proxies = item_proxy(g, outdir)
    eq = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))
          for m in re.findall(r"^EquipProp_[0-9a-f]{4}:\n(?:[A-Za-z_]\w*:\n)*((?:\s+\.byte[^\n]*\n)+)",
                              open("battle/data/equip_prop_jp.asm").read(), flags=re.M)]
    atk = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))
           for m in re.findall(r"^AttackProp_[0-9a-f]{4}:\n(?:[A-Za-z_]\w*:\n)*((?:\s+\.byte[^\n]*\n)+)",
                               open("battle/data/attack_prop_jp.asm").read(), flags=re.M)]
    es_index = element_status(g, outdir, eq, atk)
    equip_prop9(g, outdir, proxies, eq, es_index)
    item_mask9(g, outdir, proxies, eq)
    shops9(g, outdir)
    monsters9(g, outdir)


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
    return out


EQUIP = 0x0E5A0F                                 # 12-byte equipment records
STAT_MODS = [(3, 0), (5, 0), (10, 0), (15, 0), (5, -5), (10, -10), (15, -15), (5, -10)]


def stat_byte(bonus):
    """SNES stat modifier byte (bits 7-3: str, agi, vit, int, spi; 0-2: the
    EquipStatTbl pair) for the five GBA bonuses, or None."""
    if not any(bonus):
        return 0
    for k, (on, off) in enumerate(STAT_MODS):
        mask = 0
        for i, v in enumerate(bonus):
            if v == on:
                mask |= 0x80 >> i
            elif v != off:
                break
        else:
            if mask or off:
                return mask | k
    return None


ELEM = 0x0EC1BC         # 8 bytes per GBA item id: +0 element, +2/+3 status,
                        # +6 creature type, +7 flags (bits 0-2 = SNES +0 bits 7-5)


def gba_elem(g, gi):
    t = g[ELEM + gi * 8:ELEM + gi * 8 + 8]
    return bytes([t[0], t[2], t[3]]), t[6], t[7]


def new_equipment(g):
    """(ff4u id, GBA id, GBA equipment record offset) of the new equipment:
    the new items with an icon class take records 176-229 in item order."""
    out, n = [], 176
    for gi in range(NEW_ITEM_FIRST, NEW_ITEM_LAST + 1):
        if g[PRICE + gi * 20 - 4] and gi != 0x143:
            out.append((gi + NEW_ITEM_SHIFT, gi, EQUIP + n * 12))
            n += 1
    assert n == 230, n
    return out


def element_status(g, outdir, eq, atk):
    """ElementStatus with the new equipment's element/status sets added in
    slots no equipment or attack uses (from the top); returns triple -> index."""
    src = open("menu/data/element_status.asm").read()
    es = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))
          for m in re.findall(r"^ElementStatus_[0-9a-f]{4}:\n((?:\s+\.byte[^\n]*\n)+)", src, flags=re.M)]
    used = {r[4] & 0x7F for r in eq} | {r[4] & 0x7F for r in atk}
    index = {}
    for k in range(len(es)):
        if k in used:
            index.setdefault(es[k], k)
    free = [k for k in range(len(es) - 1, 0, -1) if k not in used]
    for _, gi, _ in new_equipment(g):
        t = gba_elem(g, gi)[0]
        if t not in index:
            k = free.pop(0)
            es[k] = t
            index[t] = k
    patch_table("menu/data/element_status.asm", "ElementStatus",
                lambda i, b: b.__setitem__(slice(0, 3), es[i]),
                os.path.join(outdir, "element_status.asm"))
    return index


def equip_prop9(g, outdir, proxies, eq, es_index):
    """EquipProp9: 8-byte SNES equipment records for ids $100-$1FF, from the
    GBA records (equipment table, 0x0EC1BC table, item record +16 spell);
    the proxy's record gives what the GBA keeps elsewhere (weapon +0 bits
    0-4, +4 bit 7 shield, +6 bow/arrow bits and class index)."""
    rec = lambda gi, o: g[PRICE + gi * 20 - 4 + o]     # noqa: E731
    out = [bytes(8)] * 256
    for i, gi, eo in new_equipment(g):
        r = bytearray(eq[proxies[i - 0x100]])
        q = g[eo:eo + 12]
        t, race, fl = gba_elem(g, gi)
        armour = rec(gi, 0) >= 0x13            # shields, helmets, armour, arms
        r[0] = (fl & 1) << 7 | (fl & 2) << 5 | (fl & 4) << 3 | (q[5] & 0x1F if armour else r[0] & 0x1F)
        r[1] = q[1]
        spell = 0 if armour else rec(gi, 16)
        r[2] = (0x80 if spell else 0) | (q[3] & 0x7F)
        r[3] = q[4] if armour else spell
        r[4] = (r[4] & 0x80) | es_index[t]
        r[5] = race
        sb = stat_byte([v - 256 if v > 127 else v for v in q[6:11]])
        if sb is not None:
            r[7] = sb
        out[i - 0x100] = bytes(r)
    lines = ["; equipment records of ids $100-$1FF (tools/gba_data.py)", "", "EquipProp9:"]
    lines += ["        .byte   " + ",".join("$%02x" % x for x in r) for r in out]
    lines.append(".export EquipProp9")
    open(os.path.join(outdir, "equip_prop9.asm"), "w").write("\n".join(lines) + "\n")


# GBA equipment u16 at +11 (its high byte is the next record's +0): bit ->
# SNES job (fitted on the SNES items, 173-174 of 175 each): GBA bits 0-13 are
# dark knight, dragoon, Rosa, child summoner, engineer, sage, prince, monk,
# Palom, Porom, ninja, lunarian, paladin, adult summoner
GBA_JOB_BITS = [0, 1, 5, 2, 10, 3, 4, 6, 7, 8, 12, 13, 9, 11]


def item_mask9(g, outdir, proxies, eq):
    """ItemMask9: who can equip ids $100-$1FF (16-bit SNES job masks).
    From the GBA equipment record's u16 job mask."""
    out = [0] * 256
    for i, gi, eo in new_equipment(g):
        gm = g[eo + 11] | g[eo + 12] << 8
        out[i - 0x100] = sum(1 << GBA_JOB_BITS[k] for k in range(14) if gm >> k & 1)
    lines = ["; who can equip ids $100-$1FF (tools/gba_data.py)", "", "ItemMask9:"]
    lines += ["        .word   " + ",".join("$%04x" % x for x in out[k:k + 8]) for k in range(0, 256, 8)]
    lines.append(".export ItemMask9")
    open(os.path.join(outdir, "item_mask9.asm"), "w").write("\n".join(lines) + "\n")


SHOPS = 0x0F0EEC        # GBA shops: u16 lists (kind, items..., $FF)


def price_byte(p):
    """SNES ItemPrice encoding: bit 7 set = x1000, else x10 (rounded)."""
    if p % 1000 == 0 and 0 < p // 1000 < 128 and (p >= 1280 or p % 10):
        return 0x80 | p // 1000
    if p // 10 < 128:
        return max(1, p // 10) if p else 0
    return 0x80 | min(127, round(p / 1000))


def shops9(g, outdir):
    """ShopTbl9: 48 shops x 8 u16 ids ($FFFF ends): SNES shops 0-32 and
    43-47 as ripped, GBA shops 33-42 (new; GBA ids $FC+ -> + $10; key
    items dropped first past 8). ItemPriceU24: 24-bit prices of ids 0-511."""
    src = open("menu/data/shop_prop_jp.asm").read()
    snes = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))
            for m in re.findall(r"^ShopProp_[0-9a-f]{4}:\n((?:\s+\.byte[^\n]*\n)+)", src, flags=re.M)]
    o, gba, cur = SHOPS, [], []
    while len(gba) < 43:
        v = struct.unpack_from("<H", g, o)[0]
        o += 2
        if v == 0xFF:
            gba.append(cur)
            cur = []
        else:
            cur.append(v)
    out = []
    for k in range(48):
        if 33 <= k <= 42:
            ids = [i + NEW_ITEM_SHIFT if i >= NEW_ITEM_FIRST else i for i in gba[k][1:]]
            while len(ids) > 8:
                key = [i for i in ids if 0xEC <= i < 0x100]
                ids.remove(key[-1] if key else ids[-2])
        else:
            ids = [b for b in snes[k] if b != 0xFF]
        out.append(ids + [0xFFFF] * (8 - len(ids)))
    lines = ["; shop stock, 9-bit ids (tools/gba_data.py)", "", "ShopTbl9:"]
    lines += ["        .word   " + ",".join("$%04x" % x for x in r) for r in out]
    enc = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))[0]
           for m in re.findall(r"^ItemPrice_[0-9a-f]{4}:\n(?:[A-Za-z_]\w*:\n)*((?:\s+\.byte[^\n]*\n)+)",
                               open(os.path.join(outdir, "item_price.asm")).read(), flags=re.M)]
    assert len(enc) == 256, len(enc)
    pr = [(b & 0x7F) * 1000 if b & 0x80 else b * 10 for b in enc]
    for i in range(0x100, 0x200):
        gi = i - NEW_ITEM_SHIFT
        pr.append(struct.unpack_from("<I", g, PRICE + gi * 20)[0]
                  if NEW_ITEM_FIRST <= gi <= NEW_ITEM_LAST else 0)
    lines += ["", "; prices of ids $000-$1FF, 24-bit (the SNES ones as ItemPrice encodes them)",
              "ItemPriceU24:"]
    lines += ["        .faraddr " + ",".join("$%06x" % min(x, 0xFFFFFF) for x in pr[k:k + 8]) for k in range(0, 512, 8)]
    lines.append(".export ShopTbl9, ItemPriceU24")
    open(os.path.join(outdir, "shop9.asm"), "w").write("\n".join(lines) + "\n")



MONSTERS = 0x0F9114     # GBA monsters: 28 bytes (+0 HP u32, +4 XP, +6 gil,
                        # +8 attack, +11 defense, +14 magic defense, +17 agility)
NEW_MONSTER_FIRST, NEW_MONSTERS = 224, 59   # GBA 224-282 -> ff4u $100-$13A


def rip_records(path, label):
    src = open(path).read()
    out = {}
    for m in re.finditer(r"((?:%s_[0-9a-f]{4}:\n)+)((?:\s+\.byte[^\n]*\n)+)" % label, src):
        b = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2)))
        for k in re.findall(r"%s_([0-9a-f]{4})" % label, m.group(1)):
            out[int(k, 16)] = b
    return [out[k] for k in sorted(out)]


def monsters9(g, outdir):
    """Interim records for the GBA's new monsters (ids $100-$13A): HP (24
    bits), XP, gil, attack, magic defense and agility from the GBA record,
    defense the nearest SNES entry; the rest (level, AI, elements, items,
    graphics) from a "proxy" SNES monster of similar attack and HP, until
    M1 decodes the GBA's tables."""
    prop = rip_records("battle/data/monster_prop_jp.asm", "MonsterProp")
    stats = rip_records("battle/data/monster_stats.asm", "MonsterStats")
    agil = rip_records("battle/data/monster_agility_jp.asm", "MonsterAgility")
    gfx = rip_records("btlgfx/data/monster_gfx_prop.asm", "MonsterGfxProp")

    def gba(i):
        return g[MONSTERS + i * 28:MONSTERS + i * 28 + 28]

    def snes_attack(r):
        return bytes([r[8], r[10], r[9]])

    def nearest(t, fixed=()):
        best = min(range(len(stats)), key=lambda k: sum(abs(stats[k][j] - t[j]) * (8 if j in fixed else 1)
                                                         for j in range(3)))
        return best

    import math
    recs, hp_hi, xp, gil, gp = [], [], [], [], []
    for k in range(NEW_MONSTERS):
        r = gba(NEW_MONSTER_FIRST + k)
        hp, x, gl = struct.unpack_from("<IHH", r, 0)
        atk = snes_attack(r)
        proxy = min(range(1, 224), key=lambda i: abs(struct.unpack_from("<H", prop[i], 1)[0] and
                                                     math.log(struct.unpack_from("<H", prop[i], 1)[0] + 1)
                                                     - math.log(hp + 1)) +
                    abs(stats[prop[i][3]][2] - atk[2]) / 40)
        b = bytearray(prop[proxy][:20].ljust(20, b"\0"))
        b[1:3] = struct.pack("<H", hp & 0xFFFF)
        b[3] = nearest(atk, (0, 2))
        b[4] = nearest(bytes([r[11], r[13], r[12]]), (0, 2))
        md = nearest(bytes([r[14], stats[prop[proxy][5]][1], r[15]]), (0, 2))
        b[5] = md
        ag = [i for i in range(len(agil)) if agil[i][:2] == bytes([r[17], r[18]])]
        if ag:
            b[6] = (b[6] & 0xC0) | ag[0]
        recs.append(bytes(b))
        hp_hi.append(min(hp >> 16, 255))
        xp.append(x)
        gil.append(gl)
        gp.append(gfx[proxy])
    lines = ["; the GBA's new monsters, ids $100-$13A: interim records (tools/gba_data.py)", "",
             "MonsterProp9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in rr) for rr in recs]
    lines += ["", "MonsterHpHi9:", "        .byte   " + ",".join("$%02x" % v for v in hp_hi)]
    lines += ["", "MonsterXP9:"] + ["        .word   " + ",".join("$%04x" % v for v in xp[k:k + 8])
                                     for k in range(0, NEW_MONSTERS, 8)]
    lines += ["", "MonsterGil9:"] + ["        .word   " + ",".join("$%04x" % v for v in gil[k:k + 8])
                                      for k in range(0, NEW_MONSTERS, 8)]
    lines += ["", "MonsterGfxProp9:"] + ["        .byte   " + ",".join("$%02x" % v for v in gg) for gg in gp]
    lines += ["", "NEW_MONSTERS = %d" % NEW_MONSTERS,
              ".export MonsterProp9, MonsterHpHi9, MonsterXP9, MonsterGil9, MonsterGfxProp9"]
    open(os.path.join(outdir, "monster9.asm"), "w").write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()

