"""Audit: how many vanilla sub-maps (0-$17E) are drawn from the GBA (MapRep9
in build/u/field9.asm: a word per SNES map, 0 = the vanilla picture)."""
import re
s = open('build/u/field9.asm').read()
i = s.index('MapRep9:')
body = s[i:i + 40000]
words = []
for line in body.split('\n')[1:]:
    if not line.strip().startswith('.word'):
        break
    words += re.findall(r'\$([0-9a-f]{4})', line)
words = words[:0x17F]
on = [k for k, w in enumerate(words) if w != '0000']
off = [k for k, w in enumerate(words) if w == '0000']
print('vanilla sub-maps: %d; GBA-drawn: %d; still SNES art: %d' % (len(words), len(on), len(off)))
print('SNES-art maps:', ' '.join('%03x' % k for k in off))
