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
import progress  # noqa: E402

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
        if i == 0x41:                           # Comet: on everybody and not divided, as Flare
            assert g[ATTACK + i * 16 + 12] == 8 and b[0] == 0xA0
            b[0] = 0xC0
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
    notes = progress.Notes("ff4", "gba_data")
    notes.total("new_item", range(NEW_ITEM_FIRST, NEW_ITEM_LAST + 1))
    for gi in range(NEW_ITEM_FIRST, NEW_ITEM_LAST + 1):
        notes.set("new_item", gi, "imported")            # ids + $10 (item_proxy)
    shops9(g, outdir, notes)
    monsters9(g, outdir)
    notes.total("new_monster", range(NEW_MONSTER_FIRST, NEW_MONSTER_FIRST + NEW_MONSTERS))
    for k in range(NEW_MONSTERS):
        notes.set("new_monster", NEW_MONSTER_FIRST + k, "imported")
    formations9(g, outdir, notes)
    notes.save()


def item_proxy(g, outdir):
    """ItemProxy9: for ids $100-$1FF, an SNES item of the same kind (its
    category checks use it; names, stats and effects use the full id)."""
    rec = lambda i, o: g[PRICE + i * 20 - 4 + o]     # noqa: E731 (+0 icon class, +8 use type)
    first = {}                                       # (+8 bit 5: two-handed)
    kind = lambda i: (rec(i, 0), rec(i, 8) & 0x20 if rec(i, 0) else 0)     # noqa: E731
    special = {0x19, 0x46, 0x4C, 0x60, 0xC8, 0xCA}   # ids with checks of their own
    for i in range(1, 0xFC):
        if i not in special:
            first.setdefault(kind(i), i)
    out = []
    for i in range(0x100, 0x200):
        gi = i - NEW_ITEM_SHIFT
        if not NEW_ITEM_FIRST <= gi <= NEW_ITEM_LAST:
            out.append(0)
        elif rec(gi, 0):
            out.append(first[kind(gi)])              # equipment: same icon class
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
    # ShopCase9: how the shop (menu/shop9.asm ShMark) puts an item on, by its
    # GBA kind and flags (code 0x806A584): 1 helmet, 2 armor, 3 arms, 4 a
    # weapon for any hand, 5 for both hands, 6 for the good hand, 7 shield,
    # 8 bow, 9 arrows, 0 not worn
    lines += ["", ".pushseg", '.segment "ex_menu2"', "ShopCase9:"]
    case = []
    for i in range(0x155):
        gi = i if i < 0xFC else i - 0x10
        k, f = (rec(gi, 0), rec(gi, 8)) if i and not 0xFC <= i < 0x10C else (0, 0)
        case.append({0x0F: 8, 0x10: 9, 0x13: 7, 0x14: 1, 0x15: 2, 0x16: 3}.get(
            k, (6 if f & 0x10 else 5 if f & 0x20 else 4) if 1 <= k <= 0x12 else 0))
    lines += ["        .byte   " + ",".join("%d" % v for v in case[j:j + 32]) for j in range(0, len(case), 32)]
    lines += [".export ShopCase9", ".popseg"]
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
SHOPS_FIRST = 0x0F0ED4  # the first two of them, in no order of the SNES's


def price_byte(p):
    """SNES ItemPrice encoding: bit 7 set = x1000, else x10 (rounded)."""
    if p % 1000 == 0 and 0 < p // 1000 < 128 and (p >= 1280 or p % 10):
        return 0x80 | p // 1000
    if p // 10 < 128:
        return max(1, p // 10) if p else 0
    return 0x80 | min(127, round(p / 1000))


def shops9(g, outdir, notes=None):
    """ShopTbl9: 48 shops x 8 u16 ids ($FFFF ends): SNES shops 0-32 and
    44-47 as ripped, GBA shops 33-43 (new; GBA ids $FC+ -> + $10; the
    ninth thing of the one shop with nine: ShopNinth9; a script's op 71 says
    the number + 2, two old lists stand before the first). ItemPriceU24: 24-bit prices of ids 0-511."""
    src = open("menu/data/shop_prop_jp.asm").read()
    snes = [bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m))
            for m in re.findall(r"^ShopProp_[0-9a-f]{4}:\n((?:\s+\.byte[^\n]*\n)+)", src, flags=re.M)]
    o, gba, cur = SHOPS, [], []
    while len(gba) < 44:
        v = struct.unpack_from("<H", g, o)[0]
        o += 2
        if v == 0xFF:
            gba.append(cur)
            cur = []
        else:
            cur.append(v)
    out = []
    if notes:
        # GBA shops 0-43 by content: the GBA renumbered the SNES shops (its
        # 0-32 are the SNES 0-32 stocks in another order, some twice); the
        # SNES events open SNES 0-32, the translated GBA maps' events GBA
        # 33-43 (in the unused SNES slots 33-43)
        S = [sorted(b for b in snes[j] if b != 0xFF) for j in range(33)]
        first, o = [[]], SHOPS_FIRST            # the two lists before (the SNES's odd ones, 3 and 12)
        while o < SHOPS:
            v = struct.unpack_from("<H", g, o)[0]
            o += 2
            first[-1:] = [first[-1], []] if v == 0xFF else [first[-1] + [v]]
        assert len(first) == 3 and not first[2], first
        G = [sorted(i + NEW_ITEM_SHIFT if i >= NEW_ITEM_FIRST else i for i in st[1:]) for st in first[:2] + gba]
        notes.total("shop", range(len(G)))
        for k, ids in enumerate(G):
            if 33 <= k - 2 <= 43:
                notes.set("shop", k, "imported")
            elif ids in S:
                notes.set("shop", k, "imported", "the stock of SNES shop %d" % S.index(ids))
            else:
                notes.set("shop", k, "kept_snes", "stock differs from every SNES shop")
        for j, st in enumerate(S):
            if st not in G and j not in (25, 32):       # (no event opens those two)
                near = max(range(len(G)), key=lambda k: len(set(st) & set(G[k])) - 0.1 * len(set(st) ^ set(G[k])))
                notes.check("shop", "SNES shop %d has no equal GBA shop (closest GBA %d: +%s -%s): "
                            "what does the GBA town open instead?" % (
                                j, near, " ".join("%x" % x for x in sorted(set(G[near]) - set(st))) or "none",
                                " ".join("%x" % x for x in sorted(set(st) - set(G[near]))) or "none"))
    for k in range(48):
        if 33 <= k <= 43:
            ids = [i + NEW_ITEM_SHIFT if i >= NEW_ITEM_FIRST else i for i in gba[k][1:]]
            if len(ids) > 8:
                assert k == 41 and len(ids) == 9, (k, ids)
                ninth = ids.pop()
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
    lines.append("ShopNinth9 = $%04x                   ; shop 41's ninth thing" % ninth)
    lines.append(".export ShopTbl9, ItemPriceU24, ShopNinth9")
    open(os.path.join(outdir, "shop9.asm"), "w").write("\n".join(lines) + "\n")



MONSTERS = 0x0F9110     # GBA monsters, 28 bytes (docs/notes/gba_data.md "Monsters")
MON_ITEMS = 0x0FB0AC    # 12 bytes: u16 drop rate, 4 x u16 item ids
MON_ELEM = 0x0FBE38     # 8 bytes: resist/absorb, weak, attack status x2, immunity x2
NEW_MONSTER_FIRST, NEW_MONSTERS = 224, 59   # GBA 224-282 -> ff4u $100-$13A


def rip_records(path, label):
    src = open(path).read()
    out = {}
    for m in re.finditer(r"((?:%s_[0-9a-f]{4}:\n)+)((?:\s+\.byte[^\n]*\n)+)" % label, src):
        b = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2)))
        for k in re.findall(r"%s_([0-9a-f]{4})" % label, m.group(1)):
            out[int(k, 16)] = b
    return [out[k] for k in sorted(out)]


def snes_optional(rec):
    """The optional groups of an SNES MonsterProp record: flag -> bytes."""
    out, k = {}, 10
    for bit, n in ((0x80, 3), (0x40, 3), (0x20, 1), (0x10, 1), (0x08, 1), (0x04, 1)):
        if rec[9] & bit:
            out[bit] = rec[k:k + n]
            k += n
    return out


def ai9(rom, outdir, scripts, csets, conds, acts, new_hp):
    """ai9.asm: the new monsters' AI (tools/gba_ai.py): AIScript9,
    AICondScript9, AICond9, AIAction9 ($FF-terminated lists, as the SNES
    tables) and AICondHP9 (thresholds 17+, 24 bits: low words, high bytes)."""
    def lists(label, items):
        out = [label + ":"]
        for it in items:
            out.append("        .byte   " + ",".join("$%02x" % v for v in it))
        return out
    lines = ["; the new monsters' AI (tools/gba_ai.py via tools/gba_data.py)", ""]
    lines += lists("AIScript9", scripts)
    lines += lists("AICondScript9", [bytes(c) + b"\xff" for c in csets])
    lines += lists("AICond9", conds)
    lines += lists("AIAction9", acts)
    lines += ["AICondHP9:"] + ["        .word   $%04x" % (v & 0xFFFF) for v in new_hp] + ["        .word   0"]
    lines += ["AICondHPHi9:", "        .byte   " + ",".join("$%02x" % (v >> 16) for v in new_hp + [0])]
    lines.append(".export AIScript9, AICondScript9, AICond9, AIAction9, AICondHP9, AICondHPHi9")
    from gba_ai import moon_table
    lines += ["", "MonMoon9:", "        .byte   " + ",".join("%d" % v for v in moon_table(rom))]
    open(os.path.join(outdir, "ai9.asm"), "w").write("\n".join(lines) + "\n")


def monster_proxies(g):
    """For each new monster: the SNES monster of most similar HP and attack
    (its AI, drops and, for sprites not converted yet, graphics)."""
    import math
    prop = rip_records("battle/data/monster_prop_jp.asm", "MonsterProp")
    stats = rip_records("battle/data/monster_stats.asm", "MonsterStats")
    out = []
    for k in range(NEW_MONSTERS):
        r = g[MONSTERS + (NEW_MONSTER_FIRST + k) * 28:][:28]
        hp = struct.unpack_from("<I", r, 4)[0]
        # ordinary monsters only: boss scripts change forms, call monsters
        # and expect their own battles
        pool = [j for j in range(1, 223) if not prop[j][0] & 0x80 and not prop[j][9] & 0x04]
        out.append(min(pool, key=lambda j: abs(math.log(struct.unpack_from("<H", prop[j], 1)[0] + 1)
                                               - math.log(hp + 1)) +
                       abs(stats[prop[j][3]][2] - r[13]) / 40))
    return out


def monsters9(g, outdir):
    """Records for the GBA's new monsters (ids $100-$13A): level, boss flag,
    HP (24 bits), XP, gil, attack / defense / magic defense / agility,
    elements and statuses, spell power and creature type from the GBA;
    MonsterStat9 / MonsterAgi9 have the GBA's own attack, defenses and
    agility (the records' indices into the SNES tables are only near them);
    the AI scripts, the drop set and the graphics are still a "proxy"
    SNES monster's (similar HP and attack) until their import (M1)."""
    prop = rip_records("battle/data/monster_prop_jp.asm", "MonsterProp")
    stats = rip_records("battle/data/monster_stats.asm", "MonsterStats")
    agil = rip_records("battle/data/monster_agility_jp.asm", "MonsterAgility")
    gfx = rip_records("btlgfx/data/monster_gfx_prop.asm", "MonsterGfxProp")

    def nearest(t):
        return min(range(len(stats)), key=lambda k: abs(stats[k][0] - t[0]) * 8 +
                   abs(stats[k][2] - t[2]) * 8 + abs(stats[k][1] - t[1]))

    import math
    import gba_ai
    scripts, csets, conds, acts, ai_refs, new_hp, notes, old_refs = gba_ai.build(g)
    ai9(g, outdir, scripts, csets, conds, acts, new_hp)
    recs, hp_hi, xp, gil, gp, ai_own, drops = [], [], [], [], [], [], []
    own = [g[MONSTERS + (NEW_MONSTER_FIRST + k) * 28:][:28] for k in range(NEW_MONSTERS)]
    for k in range(NEW_MONSTERS):
        i = NEW_MONSTER_FIRST + k
        r = g[MONSTERS + i * 28:MONSTERS + i * 28 + 28]
        el = g[MON_ELEM + i * 8:MON_ELEM + i * 8 + 8]
        hp = struct.unpack_from("<I", r, 4)[0]
        x, gl = struct.unpack_from("<HH", r, 8)
        atk = bytes([r[12], r[14], r[13]])             # SNES: multiplier, hit, power
        proxy = monster_proxies(g)[k]
        pr = prop[proxy]
        b = bytearray(10)
        b[0] = min(r[0], 127) | (0x80 if r[26] & 1 else 0)
        b[1:3] = struct.pack("<H", hp & 0xFFFF)
        b[3] = nearest(atk)
        b[4] = nearest(bytes([r[15], 0, r[16]]))
        b[5] = nearest(bytes([r[18], stats[pr[5]][1], r[19]]))
        ag = [j for j in range(len(agil)) if agil[j][:2] == bytes([r[21], r[22]])]
        b[6] = (pr[6] & 0xC0) | (ag[0] if ag else pr[6] & 0x3F)
        rate = struct.unpack_from("<H", g, MON_ITEMS + i * 12)[0] & 3
        b[7] = rate << 6 | (pr[7] & 0x3F)              # GBA rate; set (steal): proxy's
        drops.append([struct.unpack_from("<H", g, MON_ITEMS + i * 12 + 2 + 2 * j)[0] for j in range(4)])
        own_ai = True             # all converted (unmappable entries are left out)
        ai_own.append(1 if own_ai else 0)
        b[8] = ai_refs[k][0] if own_ai else pr[8]       # AIScript9 or the proxy's
        opt, flags = b"", 0
        if el[2] or el[3] or el[6]:
            flags |= 0x80
            opt += bytes([el[6], el[2], el[3]])
        if el[0] or el[4] or el[5]:
            flags |= 0x40
            opt += bytes([el[0], el[4], el[5]])
        if el[1]:
            flags |= 0x20
            opt += bytes([el[1]])
        if r[25]:
            flags |= 0x10
            opt += bytes([r[25]])
        if r[27]:
            flags |= 0x08
            opt += bytes([r[27]])
        react = (ai_refs[k][1],) if own_ai and ai_refs[k][1] is not None else \
            (tuple(snes_optional(pr).get(0x04, b"")) if not own_ai else ())
        if react:                                       # reaction script
            flags |= 0x04
            opt += bytes(react)
        b[9] = flags
        recs.append(bytes(b + opt).ljust(20, b"\0"))
        hp_hi.append(min(hp >> 16, 255))
        xp.append(x)
        gil.append(gl)
    lines = ["; the GBA's new monsters, ids $100-$13A (tools/gba_data.py)", "",
             "MonsterProp9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in rr) for rr in recs]
    lines += ["", "MonsterHpHi9:", "        .byte   " + ",".join("$%02x" % v for v in hp_hi)]
    lines += ["", "MonsterXP9:"] + ["        .word   " + ",".join("$%04x" % v for v in xp[k:k + 8])
                                     for k in range(0, NEW_MONSTERS, 8)]
    lines += ["", "MonsterGil9:"] + ["        .word   " + ",".join("$%04x" % v for v in gil[k:k + 8])
                                      for k in range(0, NEW_MONSTERS, 8)]
    lines += ["", "MonsterStat9:                          ; attack multiplier, hit rate, power; defense multiplier, defense; magic defense"]
    lines += ["        .byte   " + ",".join("%d" % r[j] for j in (12, 14, 13, 15, 16, 18, 19)) + ",0" for r in own]
    lines += ["MonsterAgi9:"] + ["        .byte   %d,%d" % (r[21], r[22]) for r in own]
    ff = [[d + NEW_ITEM_SHIFT if d >= NEW_ITEM_FIRST else d for d in dd] for dd in drops]
    lines += ["", "MonsterItems9:"] + ["        .byte   " + ",".join("$%02x" % (d & 0xFF) for d in dd) for dd in ff]
    lines += ["MonsterItemsHi9:"] + ["        .byte   " + ",".join("%d" % (d >> 8) for d in dd) for dd in ff]
    lines += ["", "MonsterAI9Own:", "        .byte   " + ",".join("%d" % v for v in ai_own)]
    # the original monsters whose script is Advance's (gba_ai.originals): 0, or 1 + the
    # record in MonsterPropA9
    olds = sorted(old_refs)
    lines += ["", "MonsterAiO9:", "        .byte   " +
              ",".join("%d" % (olds.index(m) + 1 if m in olds else 0) for m in range(224))]
    lines += ["", "MonsterPropA9:"]
    for m in olds:
        rec, (main, react) = prop[m], old_refs[m]
        n = sum(k for bit, k in ((0x80, 3), (0x40, 3), (0x20, 1), (0x10, 1), (0x08, 1)) if rec[9] & bit)
        b = bytearray(rec[:10 + n])
        b[8] = main
        b[9] = b[9] & ~0x04 | (0x04 if react is not None else 0)
        if react is not None:
            b.append(react)
        lines.append("        .byte   " + ",".join("$%02x" % v for v in bytes(b).ljust(20, b"\0")) + "        ; %d" % m)
    lines += ["", ".export MonsterAiO9, MonsterPropA9"]
    lines += ["", ".export MonsterProp9, MonsterStat9, MonsterAgi9, MonsterHpHi9, MonsterXP9, MonsterGil9, MonsterAI9Own"]
    open(os.path.join(outdir, "monster9.asm"), "w").write("\n".join(lines) + "\n")


FORMATIONS = 0x0FDEB8   # GBA formations: 751 u32 pointers to slot lists


def gba_formation(g, n):
    """[(group, GBA monster id, x, y)] of GBA formation n."""
    p = struct.unpack_from("<I", g, FORMATIONS + n * 4)[0] - 0x08000000
    out = []
    while True:
        grp, mid = struct.unpack_from("<HH", g, p)
        if grp == 0xFF:
            return out
        out.append((grp, mid, g[p + 4], g[p + 5]))
        p += 8


# The shape-shifter of Rosa's trial becomes one of four (Advance picks one as it
# changes): a formation each, one of them chosen as the battle starts
# (ex/vm9.asm BattleBg9). formation: (the GBA's, which of its monsters)
FORM_PICK = {724: (724, (0, 1)), 751: (724, (0, 2)), 752: (724, (0, 3)), 753: (724, (0, 4))}


def formations9(g, outdir, notes=None):
    """BattleProp9 (formations 512-767: the GBA's new ones 512-750) and
    BattleHi9 (bit 8 of each formation's three types, 768 formations; bit 3:
    its position set is in MonsterPosHi9, the vanilla table being full).
    Types and counts from the GBA (more than 3 of a monster take further
    type slots: the battle merges equal types and adds their counts);
    positions, flags and music are the GBA's own."""
    bp = rip_records("battle/data/battle_prop_jp.asm", "BattleProp")
    prop = rip_records("battle/data/monster_prop_jp.asm", "MonsterProp")
    pos = rip_records("battle/data/monster_pos.asm", "MonsterPos")
    free = [k for k in range(len(pos)) if k not in {r[5] for r in bp}]
    pos_hi = []
    import gba_monsters
    recs, hi = [], [0] * 768
    if notes:
        notes.total("formation", range(512, 751))
    for n in range(512, 768):
        src = FORM_PICK.get(n, (n,))[0]
        if src > 750:
            recs.append(bytes([0, 0xFF, 0xFF, 0xFF, 0, 0, 0, 0]))
            continue
        groups, places = {}, {}
        slots9 = gba_formation(g, src)
        if n in FORM_PICK:
            slots9 = [slots9[k] for k in FORM_PICK[n][1]]
        for grp, mid, x, y in slots9:       # (a group can hold several kinds)
            e = groups.setdefault((grp & 0x0F, mid), [mid, 0, grp & 0x10])
            e[1] += 1
            places.setdefault((grp & 0x0F, mid), []).append((mid, x, y))
        types = []
        for k in sorted(groups):
            mid, cnt, fl = groups[k]
            while cnt > 0:
                types.append((mid, min(cnt, 3), fl))
                cnt -= 3
        if notes:
            notes.set("formation", n, "imported" if len(types) <= 3 else "partial",
                      "" if len(types) <= 3 else "more than 3 monster kinds: cut to 3")
        types = types[:3]
        boss = any(g[MONSTERS + t[0] * 28 + 26] & 1 for t in types)
        counts = tuple(t[1] for t in types)

        def score(f):
            r = bp[f]
            ft = [t for t in r[1:4] if t != 0xFF]
            fc = tuple((r[4] >> (6 - 2 * k)) & 3 for k in range(len(ft)))
            fboss = any(prop[t][0] & 0x80 for t in ft if t < len(prop))
            return (len(ft) != len(types)) * 100 + (fboss != boss) * 50 + \
                sum(abs(a - b) for a, b in zip(fc, counts)) * 5 + (r[1] == 0) * 2
        tpl = bp[min(range(1, 512), key=score)]
        r = bytearray(tpl)
        # VRAM mold by type count (1: one 256-tile region; 2: 256 + 256;
        # 3: 128 each), whatever the template's
        mold = (0, 0, 1, 2)[len(types)]
        r[0] = (tpl[0] & 0x10) | mold | sum(0x80 >> k for k, t in enumerate(types) if t[2])  # (no back attack)
        r[4] = (0, 1, 3, 2)[g[0x0FC740 + 8 * src + 4] & 3]     # (a kind that is not there at first)
        for k in range(3):
            if k < len(types):
                mid = types[k][0]
                ff = mid if mid < NEW_MONSTER_FIRST else 0x100 + mid - NEW_MONSTER_FIRST
                r[1 + k] = ff & 0xFF
                hi[n] |= (ff >> 8) << k
                r[4] |= types[k][1] << (6 - 2 * k)
            else:
                r[1 + k] = 0xFF
        # positions: the GBA's (x, y) in 8-px tiles -> SNES $XY (top-left
        # tile at column X + 2, row Y): X = x, Y = y + 4, kept inside the
        # battle field (20 x 17 tiles) by the sprite's size; a new MonsterPos
        # set (unused indices, shared when equal); cursor set 0 (sorted order)
        # Monsters are BG1 tile rectangles on the SNES (sprites on the GBA):
        # one overlapping another is cut by it, so each goes to the free
        # place nearest its own (the GBA's if none is free).
        slots, taken, gtaken = [], [], []
        for k in sorted(places):
            for mid, x, y in sorted(places[k], key=lambda p: (p[2], p[1])):   # back rows first
                w, h = gba_monsters.gfx_record(g, mid)[2:4]
                # the GBA field is 20 tiles wide, as is the SNES one left of the
                # party (columns 2-21: X up to 15, X + w up to 20)
                X = max(0, min(x, 15, 20 - w))
                Y = max(0, min(y + 4, 17 - h, 15))
                cand = [(abs(cx - X) + abs(cy - Y), cx, cy)
                        for cx in range(0, max(1, min(16, 21 - w))) for cy in range(0, max(1, min(16, 18 - h)))]
                # (monsters that overlap on the GBA too stay where they are:
                # forms shown in turn at one place)
                apart = lambda a, b: (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]   # noqa: E731
                                      or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])
                others = [t for t, gt in zip(taken, gtaken) if apart((x, y, w, h), gt)]
                for _, cx, cy in sorted(cand):
                    if all(apart((cx, cy, w, h), t) for t in others):
                        X, Y = cx, cy
                        break
                taken.append((X, Y, w, h))
                gtaken.append((x, y, w, h))
                slots.append(X << 4 | Y)
        slots = (slots + [0xFF] * 8)[:8]
        if bytes(slots) in pos:
            r[5] = pos.index(bytes(slots))
        elif free:
            r[5] = free.pop(0)
            pos[r[5]] = bytes(slots)
        else:                       # the second table (BattleHi9 bit 3)
            if bytes(slots) not in pos_hi:
                pos_hi.append(bytes(slots))
            r[5] = pos_hi.index(bytes(slots))
            hi[n] |= 8
            assert len(pos_hi) <= 256
        r[7] = 0
        # Advance's own record (0x0FC740; its first 512 against the SNES's:
        # $80 no running away, $0800 .. $40, the song)
        _, _, b2, b3, b4 = g[0x0FC740 + 8 * src:][:5]
        r[0] &= ~0x10
        r[6] = (b3 >> 7) | (0x40 if b2 & 8 else 0) | (0x0C if b4 & 0x40 else 0x08 if b4 & 0x20 else 0x04 if b4 & 0x10 else 0)
        recs.append(bytes(r))
    print("monster position sets: %d in the second table" % len(pos_hi))
    lines = ["MonsterPos9:"] + ["        .byte   " + ",".join("$%02x" % v for v in pp) for pp in pos]
    lines.append(".export MonsterPos9")
    open(os.path.join(outdir, "monster_pos9.asm"), "w").write("\n".join(lines) + "\n")
    lines = ["; formations 512-767 (the GBA's 512-750) and bit 8 of every formation's",
             "; monster types (tools/gba_data.py)", "", "BattleProp9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in rr) for rr in recs]
    lines += ["", "BattleHi9:"] + ["        .byte   " + ",".join("$%02x" % v for v in hi[k:k + 16])
                                    for k in range(0, 768, 16)]
    lines += ["", "; monster position sets of formations with BattleHi9 bit 3 set",
              '.pushseg', '.segment "ex_evt9e"', "MonsterPosHi9:"]
    lines += ["        .byte   " + ",".join("$%02x" % v for v in pp) for pp in pos_hi or [b"\xff" * 8]]
    lines.append(".popseg")
    lines.append(".export BattleProp9, BattleHi9, MonsterPosHi9")
    open(os.path.join(outdir, "battle9.asm"), "w").write("\n".join(lines) + "\n")
    # the commands of a class, in Advance's order: the twins' Twin comes last
    cmds = rip_records("battle/data/class_cmd_jp.asm", "ClassCmd")
    for k in (7, 8):
        r = bytearray(cmds[k])
        r[2], r[3] = r[3], r[2]
        cmds[k] = bytes(r)
    open(os.path.join(outdir, "class_cmd.asm"), "w").write(
        "ClassCmd:\n" + "\n".join("        .byte   " + ",".join("$%02x" % v for v in r) for r in cmds) + "\n")

if __name__ == "__main__":
    main()

