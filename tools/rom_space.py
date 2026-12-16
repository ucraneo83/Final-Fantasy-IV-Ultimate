"""ROM space of the last good link (docs/sequel_readiness.md rule 6): the free
bytes of every bank of ff4u.lnk (rom/ff4u.map), the total and the largest
free blocks. With --floor KB, exit 1 when the total is under it (make test),
so a phase cannot quietly use the room the next one needs.

python3 -I tools/rom_space.py [--floor KB] [--banks]
"""
import re
import sys


def free_by_bank(lnk="ff4u.lnk", mapf="rom/ff4u.map"):
    s = open(lnk).read()
    banks = re.findall(r"^\s+(bank_\w+): start = \$(\w+), size = \$(\w+)", s, re.M)
    use = {}
    for seg, b in re.findall(r"^\s+(\w+): load = (bank_\w+)", s, re.M):
        use.setdefault(b, []).append(seg)
    size = {name: int(sz, 16) for name, sz in
            re.findall(r"^(\w+)\s+[0-9A-F]{6}\s+[0-9A-F]{6}\s+([0-9A-F]{6})", open(mapf).read(), re.M)}
    return [(b, int(st, 16), int(sz, 16) - sum(size.get(x, 0) for x in use.get(b, [])), use.get(b, []))
            for b, st, sz in banks]


def main():
    args = sys.argv[1:]
    floor = int(args[args.index("--floor") + 1]) if "--floor" in args else None
    rows = free_by_bank()
    total = sum(f for _, _, f, _ in rows if f > 0)
    big = sorted(rows, key=lambda r: -r[2])[:5]
    if "--banks" in args:
        for b, st, f, segs in rows:
            if f > 0x1000:
                print("%s $%06x free $%04x %s" % (b, st, f, segs))
    print("ROM free: %d KB in %d banks; largest %s" % (
        total // 1024, sum(1 for r in rows if r[2] > 0),
        ", ".join("%s %d KB" % (b, f // 1024) for b, _, f, _ in big)))
    if floor is not None:
        ok = total // 1024 >= floor
        print("floor %d KB -> %s" % (floor, "ok" if ok else "FAIL"))
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
