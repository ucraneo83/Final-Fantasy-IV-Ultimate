"""Survey: the PSP archive's file names (build/psp/names.txt, made by
tools/dev/psp_names.py) grouped: per extension, the name patterns (digits
replaced by #) with counts and a sample. Names only."""
import re
from collections import Counter, defaultdict

names = open('build/psp/names.txt').read().split()
by_ext = defaultdict(Counter)
sample = {}
for n in names:
    stem, ext = n.rsplit('.', 1)
    pat = re.sub(r'\d+', '#', stem)
    by_ext[ext][pat] += 1
    sample.setdefault((ext, pat), n)
for ext in sorted(by_ext, key=lambda e: -sum(by_ext[e].values())):
    c = by_ext[ext]
    print('== .%s: %d files, %d patterns' % (ext, sum(c.values()), len(c)))
    for pat, k in c.most_common(45 if ext in ('lzs', 'bin', 'dat') else 28):
        print('   %4d  %-34s e.g. %s' % (k, pat, sample[(ext, pat)]))
