"""Find SNES data tables in the FF4 Advance ROM (P2 survey).

For a ripped SNES table (a list of records), takes runs of known values and
looks for them in the GBA ROM at any record size (stride): a value field
of the SNES record may sit at another offset and in another width there,
so every (field, width, stride) is tried and the best-matching base is
reported.

Usage: python3 -I tools/gba_find.py vanilla_gba/ff4a.gba <ripped.asm> <label>
           [field offset] [width 1|2]
"""
import collections
import re
import struct
import sys


def rip(path, label):
    src = open(path).read()
    out = []
    for m in re.finditer(r"^%s_[0-9a-f]{4}:\n((?:[A-Za-z_]\w*:\n)*)((?:\s+\.byte[^\n]*\n)+)" % label,
                         src, re.M):
        out.append(bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2))))
    return out


def values(recs, off, width):
    vals = []
    for r in recs:
        if len(r) >= off + width:
            vals.append(r[off] if width == 1 else r[off] | r[off + 1] << 8)
        else:
            vals.append(None)
    return vals


def search(g, vals, widths=(1, 2, 4), strides=range(1, 129), probe=12, need=10):
    """Bases where >= need of probe consecutive values match (numpy)."""
    import numpy as np
    found = collections.Counter()
    for k in range(0, len(vals) - probe):
        run = vals[k:k + probe]
        if None in run or len(set(run)) < probe // 2 or max(run) < 2:
            continue
        break
    else:
        return found
    b = np.frombuffer(g, dtype=np.uint8).astype(np.uint32)
    n = len(b)
    for w in widths:
        if max(run) >= 1 << (8 * w):
            continue
        # value of width w at every byte offset
        v = b[:n - 3].copy()
        if w >= 2:
            v |= b[1:n - 2] << 8
        if w == 4:
            v |= (b[2:n - 1] << 16) | (b[3:n] << 24)
        m = len(v)
        for s in strides:
            if s < w:
                continue
            span = (probe - 1) * s
            if span >= m:
                break
            cnt = np.zeros(m - span, dtype=np.uint8)
            for j in range(probe):
                cnt += v[j * s:j * s + m - span] == run[j]
            for p in np.nonzero(cnt >= need)[0]:
                found[(int(p) - k * s, s, w)] = int(cnt[p])
    return found


def main():
    g = open(sys.argv[1], "rb").read()
    recs = rip(sys.argv[2], sys.argv[3])
    offs = [int(sys.argv[4])] if len(sys.argv) > 4 else range(max(len(r) for r in recs))
    width = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    print("%d records" % len(recs))
    for off in offs:
        vals = values(recs, off, width)
        res = search(g, vals)
        for (base, s, w), hit in sorted(res.items(), key=lambda x: -x[1])[:3]:
            print("field +%d (w%d): GBA 0x%06X stride %d as u%d (%d/12)" % (off, width, base, s, 8 * w, hit))


if __name__ == "__main__":
    main()
