"""Advance's sounds of the battle effects: from the logs of its sound engine (build/eff/s_aNN_0.pkl: every
start of a sound and every new picture while a monster uses attack NN) to tools/gba_effect_sounds.json:
per attack [[frames after its first picture, the SNES's number of the sound], ..]. Advance's song numbers
are the SNES's; four of them have a new recording under another number (NEW).

  python3 tools/dev/effect_sounds.py
"""
import json
import os
import pickle
import re
import struct

TABLE, COUNT = 0x3DC894, 221
NEW = {133: 0x68, 137: 0x50, 144: 0x29, 146: 0x36}
SONG = 0x8681384                                # (the battle won or lost: no part of it)

if __name__ == '__main__':
    g = open('vanilla_gba/ff4a.gba', 'rb').read()
    num = {struct.unpack_from('<I', g, TABLE + 8 * k)[0]: k for k in reversed(range(COUNT))}
    sfx = [int(v, 16) for v in re.findall(r'\.byte\s+\$(\w\w)', open('btlgfx/data/attack_sfx.asm').read())]
    js, out = json.load(open('tools/gba_effects.json')), {}
    for h in sorted(js):
        p = 'build/eff/s_a%s_0.pkl' % h
        if 0x4D <= int(h, 16) < 0x5E or h == 'c1':
            continue                            # (the summons' shows have their own; the wall is silent)
        out[h] = [[0, sfx[int(h, 16) - 1]]]     # (not seen in that battle: the SNES's)
        if not os.path.exists(p):
            continue
        ev, pics, _ = pickle.load(open(p, 'rb'))
        f = [a for a, k in pics if k]
        if not f:
            continue
        end = next((b for b, k in pics if b > f[0] and not k and not any(b < a < b + 25 and q for a, q in pics)), pics[-1][0])
        out[h] = [[max(0, n - f[0] + 1) if n - f[0] > -4 else n - f[0] + 1, NEW.get(num[s], num[s])]
                  for n, pl, s in ev if f[0] - 40 <= n <= end + 5 and s != SONG and num[s] < 150]
        for s in out[h]:                        # (one frame before, with or after the picture: with it)
            if s[0] == 1:
                s[0] = 0
    with open('tools/gba_effect_sounds.json', 'w') as f:
        f.write('{\n' + ',\n'.join('"%s": %s' % (h, json.dumps(v)) for h, v in out.items()) + '\n}\n')
    print(len(out), 'attacks')
