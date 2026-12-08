"""Map the fields of a SNES table onto its GBA records and list the changes.

Usage: python3 -I tools/gba_layout.py vanilla_gba/ff4a.gba <ripped.asm> <label>
           <gba base (hex)> <stride> [name base: GBA string index of entry 0]

For each byte of the SNES record, the GBA record offset whose byte equals
it most often (over all records) is its field; fields that match in most
records are reported with the records where they differ.
"""
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from gba_find import rip  # noqa: E402


def main():
    g = open(sys.argv[1], "rb").read()
    recs = rip(sys.argv[2], sys.argv[3])
    base, stride = int(sys.argv[4], 16), int(sys.argv[5])
    names = None
    if len(sys.argv) > 6:
        import gba_text
        ptrs, dec = gba_text.strings(g), gba_text.load_table(g)
        n0 = int(sys.argv[6])
        names = lambda i: gba_text.decode(g, ptrs[n0 + i], dec)  # noqa: E731
    gr = [g[base + i * stride:base + (i + 1) * stride] for i in range(len(recs))]
    width = max(len(r) for r in recs)
    for f in range(width):
        best = None
        for o in range(stride):
            for mask in (0xFF, 0x7F, 0x3F):
                hit = sum(1 for s, r in zip(recs, gr) if len(s) > f and (s[f] & mask) == (r[o] & mask))
                tot = sum(1 for s in recs if len(s) > f)
                if best is None or hit > best[0]:
                    best = (hit, o, mask, tot)
        hit, o, mask, tot = best
        diffs = [i for i, (s, r) in enumerate(zip(recs, gr)) if len(s) > f and (s[f] & mask) != (r[o] & mask)]
        print("SNES +%d -> GBA +%d (mask %02X): %d/%d match" % (f, o, mask, hit, tot))
        if 0 < len(diffs) <= 12:
            for i in diffs:
                print("    %3d %-16s SNES %02X GBA %02X" % (i, names(i)[:16] if names else "", recs[i][f], gr[i][o]))


if __name__ == "__main__":
    main()
