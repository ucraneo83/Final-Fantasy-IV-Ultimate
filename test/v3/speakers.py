"""Every speaker Advance gives a portrait has his own, Golbez (code $179) too
(until 2026-12-22 the last speaker's face stayed by his words): his talk with
the party in the Tower of Zot, page by page, against the codes of the text.
  python3 -I test/v3/speakers.py [rom]"""
import json
import re
import subprocess
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/speakers.sfc'
T = [q.rstrip('\n').split('\t', 1)[-1] for q in open('build/gba/text.en.txt')]
D = json.load(open('tools/dlg_map.json'))
want, face = [], 0
for x in D['e1']['230'] + D['e1']['231']:
    for page in T[x].split('{16C}'):
        for c in re.findall(r'\{(1[678][0-9A-F])\}', page):
            c = int(c, 16)
            face = c - 0x16C if 0x16D <= c <= 0x179 else 0 if c in (0x17A, 0x182) else face
        want.append(face)
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, OUT, 'fe980f1800f0e6f0e7ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], OUT, 'build/test/v3')
got, last = [], None
for f in range(3200):
    if f in (900, 1100):
        e.press('start')
    elif f == 1300:
        e.press('a')
    elif f > 1500 and f % 40 == 0:
        e.press('a', 3)
    e.run()
    W = e.wram()
    if W[0x6DF] != 8:
        last = None
    elif f % 40 == 36 and not W[0x1AF5A]:                    # (a page at rest)
        w, h, px = e.rgb()
        key = b''.join(
            bytes(px[3 * (w * y + 46):3 * (w * y + 232)]) for y in range(21, 64))
        if key != last:
            last = key
            got.append(W[0x1AF55])
print('speakers wanted', want, 'shown', got)
print('->', 'ok' if got == want and 13 in got else '1 BAD')
sys.exit(not (got == want and 13 in got))
