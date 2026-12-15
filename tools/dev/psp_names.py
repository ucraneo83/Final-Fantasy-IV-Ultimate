"""Survey: unpack every LZSS blob found at a 2048-aligned offset of PAC1.BIN
(u32 unpacked size, then the stream) and collect the file names its
containers list (ASCII runs with an extension), by extension and by name
prefix. Prints counts and name patterns only (structure, no content).
Slow (whole archive): python3 -I tools/dev/psp_names.py [max_MB]"""
import os
import re
import struct
import sys
from collections import Counter
sys.path.insert(0, 'tools')
from psp_pac import unlzss, D  # noqa: E402

limit = (int(sys.argv[1]) if len(sys.argv) > 1 else 400) << 20
size = os.path.getsize(D + 'PAC1.BIN')
ext, prefix, blobs, total = Counter(), Counter(), 0, 0
names = set()
with open(D + 'PAC1.BIN', 'rb') as f:
    data = f.read(min(size, limit))
pos = 0
while pos + 8 < len(data):
    n = struct.unpack_from('<I', data, pos)[0]
    if 16 <= n <= 8 << 20:
        out = unlzss(data, pos + 4, min(n, 1 << 16))     # the head is enough for names
        found = re.findall(rb'[A-Za-z0-9_]{2,40}\.[a-z0-9]{2,4}\x00', out)
        if found or out[:4].isalnum():
            blobs += 1
            total += n
            for nm in found:
                s = nm[:-1].decode()
                if s not in names:
                    names.add(s)
                    ext[s.rsplit('.', 1)[1]] += 1
                    prefix[re.match(r'[A-Za-z]+', s).group(0)[:12] if re.match(r'[A-Za-z]+', s) else '?'] += 1
    pos += 0x800
print('blobs with names or a magic: %d, unpacked %d MB (scanned %d MB of %d)' % (
    blobs, total >> 20, len(data) >> 20, size >> 20))
print('distinct names:', len(names))
print('extensions:', ext.most_common(20))
print('name prefixes:', prefix.most_common(60))
open('build/psp/names.txt', 'w').write('\n'.join(sorted(names)) + '\n')
