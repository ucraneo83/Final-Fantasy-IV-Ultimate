"""Every field sprite that takes a GBA walk sheet shows its back when it
walks up (tools/gba_sprites.py walk_fix): a GBA walk sheet (6+ frames) is
0-1 front, 2-3 back, 4-5 side, and the silhouettes alone cannot tell a front
from a back. Rosa (graphic 5, and the NPC Rosa before meeting Cid) had the
GBA's second front step as her back, so she walked up facing down
(2026-12-19); graphics 09, 0B, 0C, 10, 1E, 21, 29 and 2C had a front frame
too. For each SNES graphic whose GBA match is a walk sheet: front 0, back
2 (or 3), sides 4 and 5.
Run from the repo root: python3 -I test/v3/sprite_frames.py
"""
import sys
sys.path.insert(0, 'tools')
import gba_field as gf  # noqa: E402
import gba_sprites as gs  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
rom = gf.Rom(g)
ents = sorted(set((rom.u16(gs.SPRITES + 4 * i), rom.u16(gs.SPRITES + 4 * i + 2)) for i in range(271)))
pals = sorted(set(r for r, _ in ents))
match, snes = gs.sprite_match(g, '.')
walks = bad = 0
for gr, (fit, pr, fr, alts) in sorted(match.items()):
    for _, p, f in [(fit, pr, fr)] + [a[:3] for a in alts]:
        if p is None or fit < gs.MIN_FIT or len(f) < 4:
            continue
        k = pals.index(p)
        n = min((pals[k + 1] if k + 1 < len(pals) else p + 11) - p - 1, 10)
        if n < 6 or f[0] not in (0, 1) or f[2] not in (4, 5):
            continue
        walks += 1
        if f[1] not in (2, 3):
            bad += 1
            print('graphic %02x (GBA %d): frames %s, back is not a back frame' % (gr, p, f[:4]))
print('walk-sheet matches: %d, with a front frame as the back: %d' % (walks, bad))
print('-> ok' if walks > 40 and bad == 0 else '-> FAIL')
