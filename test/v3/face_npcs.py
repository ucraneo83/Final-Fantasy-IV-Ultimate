"""A speaker's portrait on every busy map: each map with 6 characters or more
is loaded and a dialogue with Cecil's portrait (14) opened; the characters
below the window must look the same with and without the portrait (it took the
sprite entries of a map's 9th to 12th character, and palette 7: Baigan
vanished at the castle door, play-test 2026-12-21), and the portrait must be
drawn whole.
Run from the repo root: python3 -I test/v3/face_npcs.py [map ...]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from retro import Retro, CORES  # noqa: E402
import gba_field as gf  # noqa: E402
import walk_steps_lib as ws  # noqa: E402

S = gf.SnesMaps('.')
ROM = 'build/test/v3/pool/face_npcs%d.sfc' % os.getpid()
FACE_SHOWN = 0x1AF55
import re  # noqa: E402
src = open('field/data/npc_prop_jp.asm').read()
lists = {int(m[1], 16): m[2] for m in re.finditer(r'^NPCProp_([0-9a-f]{4}):(.*?)(?=^NPCProp_|\Z)', src, re.M | re.S)}
recs = {k: [b[q:q + 4] for q in range(0, len(b) - 3, 4)] for k, b in (
    (k, bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})', v))) for k, v in lists.items())}
count = {k: len(v) for k, v in recs.items()}


def crowd(mid, x, y):
    """the characters below the window, seen from x, y; the last ones count more"""
    return sum(1 + 3 * (n >= 8) for n, q in enumerate(recs[mid]) if abs((q[1] & 63) - x) <= 6 and -1 <= (q[2] & 63) - y <= 5)


maps = [int(a, 16) for a in sys.argv[1:]] or [m for m in range(1, 0x17F) if count.get(m, 0) >= 7
                                              and m != 0x15F]          # (unused, broken data)
bad = seen = 0
portrait = None
for mid in maps:
    c = S.cells(mid)
    best = max(((crowd(mid, x, y), x, y) for (x, y), (b0, b1, kind) in c.items()
                if b0 & 3 and not kind and not b1 & 0x90 and not any((q[1] & 63, q[2] & 63) == (x, y) for q in recs[mid])),
               default=None)
    if not best:
        continue
    _, x, y = best
    script = 'fe%02x%02x%02x%02x' % (mid & 0xFF, x, y, 0x80 if mid > 255 else 0) + 'e908f00eff'
    subprocess.run(['python3', '-I', 'test/patch_event.py', os.environ.get('FN_ROM', 'rom/ff4u.sfc'), ROM, script], check=True)
    e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
    plain, shown, hit, last, faces, after = {}, {}, set(), None, 0, 0
    for f in range(3200):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        if faces > 24 and f % 30 == 0 and e.wram()[0x6DF]:   # the pages, until it closes
            e.press('a', 3)
        if 1300 < f < 1400:
            e.poke(0x12E0, b'\xff' * 0x20)                    # everybody is there
        e.run()
        if f < 1330 or f % 4 > 1 and not faces:
            continue
        W = e.wram()
        oam = bytes(W[0x300:0x500])
        same, last = oam == last, oam
        if not same or W[0x1700] != 3 or max(e.rgb()[2]) < 200:
            continue
        v, face, pic = bytes(e.vram()), W[FACE_SHOWN], ws.picture(e)
        if not face and W[0x6DF]:
            continue                                         # (a page without one)
        for k in range(12):
            ents = (64 + 2 * k, 65 + 2 * k, 96 + 2 * k, 97 + 2 * k)
            m = ws.drawn(oam, v, ents)
            if m is None or not m.any():
                continue
            s = [oam[4 * q:4 * q + 4] for q in ents]
            x0, y0 = min(q[0] for q in s), min(q[1] for q in s) + 1
            if y0 < 97 or y0 > 206 or x0 > 220:
                continue
            (shown if face else plain).setdefault((k, b''.join(s)), pic[y0:y0 + 16, x0:x0 + 16][m])
        if face:
            faces += 1
            if faces == 12:
                e.frame_png('build/test/v3/pool/face_npcs_%03x.png' % mid)
            p = pic[21:53, 8:40]
            if portrait is None and faces > 4:
                portrait = p.copy()
            if 4 < faces < 20 and (np.abs(p.astype(int) - portrait.astype(int)).sum(-1) > 24).mean() > 0.02:
                hit.add('portrait')
        elif faces:
            after += 1
            if after > 70:
                break
    both = set(plain) & set(shown)
    n = len(both)
    for key in both:
        if (np.abs(plain[key].astype(int) - shown[key].astype(int)).sum(-1) > 24).mean() > 0.3:
            hit.add(key[0])
    seen += n > 0
    if hit or not faces:
        bad += 1
        print('BAD  $%03x: %s' % (mid, 'no portrait' if not faces else 'changed: %s' % sorted(map(str, hit))), flush=True)
    del e
os.remove(ROM)
print('%d maps, characters compared on %d' % (len(maps), seen))
print('-> ok' if not bad and seen > 10 else '-> %d BAD' % bad)
