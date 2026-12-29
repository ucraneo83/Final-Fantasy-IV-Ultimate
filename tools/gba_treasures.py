"""The SNES's lists of exits, events and treasures with Advance's treasures in
them (gba_field.py TREASURES): build/u/map_triggers1.asm, map_triggers2.asm.
    python3 -I tools/gba_treasures.py out1 out2
"""
import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_field as gf  # noqa: E402


def main():
    done = 0
    for n, out in zip((1, 2), sys.argv[1:3]):
        path, name = "field/data/map_triggers%d_jp.asm" % n, "MapTriggers%d" % n
        src, blocks = open(path).read(), gf.asm_blocks(path, name)

        def put(m):
            nonlocal done
            old = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-fA-F]{2})", m.group(3)))
            new = blocks[int(m.group(2), 16)]
            assert len(old) == len(new)
            if old == new:
                return m.group(0)
            done += sum(old[i:i + 5] != new[i:i + 5] for i in range(0, len(old), 5))
            return m.group(1) + "".join("        .byte   " + ",".join("$%02x" % x for x in new[i:i + 16]) + "\n"
                                        for i in range(0, len(new), 16))
        src = re.sub(r"(?m)^(%s_([0-9a-f]{4}):\n)((?:\s+\.byte[^\n]*\n)+)" % name, put, src)
        with open(out, "w") as f:
            f.write(src)
    assert done == len(gf.TREASURES), done
    print("treasures: %d as on Advance" % done)


if __name__ == "__main__":
    main()
