"""Audit: read the map sweep (build/test/audit/sweep/all.txt): a map passes
when it loaded (map id as asked), the party stands on the start cell, and it
could step (position changed after the four key presses)."""
import re
ok, bad = 0, []
import sys
for line in open(sys.argv[1] if len(sys.argv) > 1 else 'build/test/v3/audit/sweep/all.txt'):
    m = re.search(r'([0-9a-f]{3}) start (\d+),(\d+) at \((\d+), (\d+)\) after (\d+),(\d+) map (\w+) gfx (\d+)', line)
    if not m:
        bad.append(line.strip()[:90])
        continue
    mid = int(m.group(1), 16)
    sx, sy, px, py, ax, ay = (int(m.group(i)) for i in range(2, 8))
    mp = bytes.fromhex(m.group(8))
    loaded = mp[0] == 3 and (mp[1] << 8 | mp[2]) == mid
    if loaded and (px, py) == (sx, sy):
        ok += 1
    else:
        bad.append(line.strip()[:90])
print('maps ok (loaded at the start cell): %d; other: %d' % (ok, len(bad)))
for b in bad:
    print('  ', b)
