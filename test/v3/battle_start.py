"""The first seconds of battles, with five characters and many formations:
- the text's tiles stay out of BG1's lower map ($6800-$6FFF) until the
  monsters have slid in (they showed as garbage in the fade-in);
- the "/" of each character's HP is a "/" whenever it is drawn (its cell was
  typeset again with its own tile id taken for a letter);
- the party's names and the monsters' look the same all the time (after some
  redraws other text came up in their tiles).
The first two seen by the player on 2026-12-21, by no test. Shots battle_start_*.png.
Run from the repo root: python3 -I test/v3/battle_start.py [formation ...]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from retro import Retro, CORES  # noqa: E402
import walk_steps_lib as ws  # noqa: E402

ROM = 'build/test/v3/pool/battle_start.sfc'
SRC = os.environ.get('BS_ROM', 'rom/ff4u.sfc')
FORMS = [int(a, 0) for a in sys.argv[1:]] or [0, 9, 0x20, 0x35, 0x48, 0x7A, 0x90, 0xA5, 0xC8, 0xDC, 0xF0]
KEYS = ['a', 'a', 'down', 'a', 'a', 'down', 'down', 'a', 'down', 'right', 'b', 'b', 'up', 'a']
bad = fights = looks = most = 0
for form in FORMS:
    s = 'fe00101c00' + ('fdf0' if form >= 512 else '') + 'ec%02xff' % (form & 0xFF)
    subprocess.run(['python3', '-I', 'test/patch_event.py', SRC, ROM, s], check=True)
    e = Retro(CORES['.sfc'], ROM, 'build/test/v3')
    up, low, slash, black, ref, names, live = None, set(), set(), 0, {}, set(), 0
    for f in range(4400):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        if f == 1330:
            C = bytes(e.wram()[0x1000:0x1040])
            for k, (cid, cls) in enumerate([(1, 0), (2, 1), (6, 5), (4, 3), (7, 6)]):
                m = bytearray(C)
                m[0:2] = bytes([0x40 | cid, cls])
                e.poke(0x1000 + 64 * k, bytes(m))
            e.poke(0x1440, bytes(b for n in range(24) for b in (0xCE + n % 12, 9)))   # (a full item list)
        if up and f - up > 130 and (f - up) % 26 == 0:       # commands, targets, lists
            e.press(KEYS[(f - up) // 26 % len(KEYS)], 3)
        e.run()
        if f < 1340:
            continue
        W = e.wram()
        if W[0x1DE80] | W[0x1DE81] << 8 != 0x5642 or W[0x2007] | W[0x2008] << 8 == 0:
            if up and f - up > 60:
                break                                        # (over)
            continue
        dark = max(e.rgb()[2]) < 9
        if up is None:
            black += dark
            if dark or black < 5:
                continue
            up = f
            fights += 1
        if f - up > 1500:
            break
        if f - up > 60 and max(e.rgb()[2]) < 200:            # (won: the battle fades out; a fight that ended
            break                                            # in the window was read as names that change)
        if (f - up) % 40 == 39:                              # nobody falls
            for k in range(5):
                e.poke(0x2007 + 0x80 * k, bytes([200, 0]))
        pal = W[0xED64:0xED68]                               # (whose turn it is: yellow, a grey shadow)
        v = bytes(e.vram())
        if f - up < 36:                                      # (empty: one word all over)
            m = [v[k:k + 2] for k in range(0x6800 * 2, 0x7000 * 2, 2)]
            blank = max(set(m), key=m.count)
            if any(x != blank for x in m):
                low.add((f - up, sum(x != blank for x in m)))
        if f - up in (3, 30, 200, 900):
            e.frame_png('build/test/v3/battle_start_%03x_%d.png' % (form, f - up))
        for k in range(5):                                   # the party's lines in the window's map

            def cell(x):
                t = v[2 * (0x7040 + 0x40 * k + x)] | v[2 * (0x7040 + 0x40 * k + x) + 1] << 8
                t = 2 * (0x5000 + 8 * (t & 0x3FF))
                return v[t:t + 16]
            if f - up < 40:
                continue
            look = b''.join(cell(x) for x in range(14, 20))
            slant = cell(25)
            looks += 1
            if ref.setdefault(k, look) != look:
                names.add((f - up, k))
            shown = v[2 * (0x7058 + 0x40 * k)] != 0xFF       # (a member there)
            if shown and ref.setdefault(-1, slant) != slant: # (all five the same)
                slash.add((f - up, k))
        own = W[0x1DB40:0x1DB40 + 2 * 362]
        live = max(live, sum(own[2 * n] | own[2 * n + 1] << 8 > 0 for n in range(362)))
    if up is None:
        print('--   formation %d: no battle' % form)
        continue
    most = max(most, live)
    if bytes(pal) != bytes.fromhex('ce39bf2f'):
        bad += 1
        print('BAD  formation %d: the active name\'s shadow and colour %s' % (form, bytes(pal).hex()))
    if low or slash or names:
        bad += 1
        print('BAD  formation %d: text in the map at %s, "/" changed at %s, a name at %s (%d tiles owned)' % (
            form, sorted(low)[:4], sorted(slash)[:4], sorted(names)[:4], live), flush=True)
    del e
print('%d battles, %d looks at a line, at most %d of 362 tiles owned' % (fights, looks, most))
print('-> ok' if not bad and fights > 8 else '-> %d BAD' % bad)
