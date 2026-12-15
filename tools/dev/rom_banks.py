"""Free space per ROM bank of ff4u.lnk: the segments each bank holds and the
bytes they used in the last good link (rom/ff4u.map)."""
import re
s = open('ff4u.lnk').read()
banks = re.findall(r'^\s+(bank_\w+): start = \$(\w+), size = \$(\w+)', s, re.M)
segs = re.findall(r'^\s+(\w+): load = (bank_\w+)', s, re.M)
use = {}
for seg, b in segs:
    use.setdefault(b, []).append(seg)
m = open('rom/ff4u.map').read()
size = {}
for name, start, end, sz in re.findall(r'^(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})\s+([0-9A-F]{6})', m, re.M):
    size[name] = int(sz, 16)
for b, st, sz in banks:
    used = sum(size.get(x, 0) for x in use.get(b, []))
    free = int(sz, 16) - used
    if free > 0x1000:
        print(b, '$%s' % st, 'free $%04x' % free, use.get(b, []))
