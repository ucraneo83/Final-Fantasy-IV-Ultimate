"""Experiment: how many BG tiles a battle really leaves free for the
background, per formation of the vanilla game (battle/data/battle_prop_jp.asm,
btlgfx/data/monster_gfx_prop.asm, monster_size.asm).

Tiles $000-$1FF belong to the monsters; a type takes w x h tiles (its
size record) and the rest is unused all battle. Now the
background takes only what lies above the highest monster tile of the mold
(160 / 288 / 416 tiles in all). With an exact free list it could take
160 + 512 - the tiles the formation's types use.

Prints the distribution over formations 0-511 of the tiles the background
could have (capped at 512: the GBA pictures have no more). Formations with
a boss-path monster (size id >= the table) are counted apart.
"""
import re
from collections import Counter


def table(path, label):
    s = open(path).read()
    return [[int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', body)]
            for name, body in re.findall(r'^(%s_[0-9a-f]{4}):\s*\n((?:\s*\.byte[^\n]*\n)+)' % label, s, re.M)]


size = table('btlgfx/data/monster_size.asm', 'MonsterGfxSize')
gfx = table('btlgfx/data/monster_gfx_prop.asm', 'MonsterGfxProp')
form = table('battle/data/battle_prop_jp.asm', 'BattleProp')
hist, boss, used_all = Counter(), 0, []
for f in form:
    types = [t for t in f[1:4] if t != 0xFF]
    used, is_boss = 0, False
    for t in types:
        if t >= len(gfx):
            is_boss = True
            continue
        s = gfx[t][1] & 0x3F
        if gfx[t][0] & 0x80 or s >= len(size) or len(size[s]) != 2:
            is_boss = True
            continue
        w, h = size[s]
        used += w * h
    if is_boss:
        boss += 1
        continue
    free = min(512, 160 + 512 - used)
    used_all.append(used)
    hist[free // 32 * 32] += 1
n = sum(hist.values())
print('formations: %d ordinary, %d with a boss-path monster' % (n, boss))
print('monster tiles used: mean %d, max %d' % (sum(used_all) / n, max(used_all)))
acc = 0
for k in sorted(hist, reverse=True):
    acc += hist[k]
    print('  background tiles >= %3d: %3d formations (%3d%%)' % (k, acc, 100 * acc // n))
