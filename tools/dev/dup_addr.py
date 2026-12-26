"""Names in ex/, menu/ and the others that stand for the same RAM address (two uses of one
place: the battle's item list broke on one, 2026-12-26).

  python3 -I tools/dev/dup_addr.py            # lists them, those of DUPS (looked at) left out
"""
import collections
import glob
import re
seen = collections.defaultdict(list)
for f in sorted(glob.glob('ex/*.asm') + glob.glob('menu/*.asm') + glob.glob('btlgfx/*.asm') + glob.glob('battle/*.asm') + glob.glob('field/*.asm')):
    for n, line in enumerate(open(f), 1):
        m = re.match(r'([A-Za-z_]\w*)\s*:?=\s*\$(7[ef][0-9a-f]{4}|[0-9a-f]{4})\s*(?:;(.*))?$', line)
        if m:
            a = m[2] if len(m[2]) == 6 else '(%s) ' % f + m[2]      # (short ones: the file's own bank)
            seen[a].append((m[1], '%s:%d' % (f, n), (m[3] or '').strip()))
for a, v in sorted(seen.items()):
    if len({x[0] for x in v}) > 1:
        print('$' + a)
        for x in v:
            print('     %-16s %-28s %s' % x)
