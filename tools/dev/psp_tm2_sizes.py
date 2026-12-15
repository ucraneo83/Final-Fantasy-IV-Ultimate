"""Survey: sizes of the PSP archive's TIM2 pictures by name pattern. Scans
unpacked blobs for container directories (name, then data), finds each
named .tm2's TIM2 header ("TIM2", picture header: width, height, bpp) and
prints, per name pattern, the sizes seen. Structure only.
python3 -I tools/dev/psp_tm2_sizes.py"""
import os
import re
import struct
import sys
from collections import Counter, defaultdict
sys.path.insert(0, 'tools')
from psp_pac import unlzss, D  # noqa: E402

WANT = re.compile(rb'(fChara_\d+|TA_fChara_\d+_\d|bb_\d+|ms_\d+|sms_\d+|msd_\d+|face_ta_\d+|face_\d_\d+|'
                  rb'bchara_ta_\d+|bchara_\d_\d+|image_panel\d+|btl_weapon_\d+|ec_\d+)\.tm2\x00')
size = os.path.getsize(D + 'PAC1.BIN')
data = open(D + 'PAC1.BIN', 'rb').read()
seen = defaultdict(Counter)
dirs = Counter()
pos, blobs = 0, 0
while pos + 8 < len(data) and blobs < 100000:
    n = struct.unpack_from('<I', data, pos)[0]
    if 64 <= n <= 8 << 20:
        head = unlzss(data, pos + 4, 4096)
        if WANT.search(head) or head[:4] == b'TIM2':
            out = unlzss(data, pos + 4, n)
            blobs += 1
            if blobs <= 3:
                dirs[out[:16].hex(' ')] += 1
            names = [(m.start(), m.group(1).decode()) for m in WANT.finditer(out[:1 << 16])]
            tims = [m.start() for m in re.finditer(rb'TIM2', out)]
            # the k-th named picture is the k-th TIM2 of the blob (containers keep order)
            allnames = [m.start() for m in re.finditer(rb'[A-Za-z0-9_]{2,40}\.[a-z0-9]{2,4}\x00', out[:1 << 16])]
            if len(allnames) == len(tims) or True:
                for (npos, nm) in names:
                    k = allnames.index(npos) if npos in allnames else -1
                    if 0 <= k < len(tims):
                        t = tims[k]
                        # TIM2: 16-byte file header, then picture header: +0x20 from "TIM2":
                        # u32 total, u32 clut, u32 image, u16 header, u16 colours, u8 fmt, u8 mip,
                        # u8 clut type, u8 image type, u16 width, u16 height
                        cols, = struct.unpack_from('<H', out, t + 0x1E)
                        itype = out[t + 0x23]
                        w, h = struct.unpack_from('<HH', out, t + 0x24)
                        seen[re.sub(r'\d+', '#', nm)][(w, h, itype, cols)] += 1
    pos += 0x800
print('first blob heads:', list(dirs)[:3])
for pat in sorted(seen):
    print('%-18s %s' % (pat, seen[pat].most_common(6)))
