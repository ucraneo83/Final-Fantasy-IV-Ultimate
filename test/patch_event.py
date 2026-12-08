"""Make a test ROM whose new game runs a short event script of your choice.

The opening event's first bytes are replaced (in a copy of the ROM) by the
given script, e.g. a map load and a special:
  python3 -I test/patch_event.py rom/ff4u.sfc rom/ff4u-test.sfc fec08c0b00fd32ff
(FE c0 8c 0b 00 = load map $C0 at 8c,0b; FD 32 = special $32 (prophecy);
FF = end). The opening event is long, so scripts of up to 64 bytes fit.
"""
import sys

OPENING = bytes.fromhex("fa2ce91cfd00fec08c0b00")


def main():
    src, dst, script = sys.argv[1], sys.argv[2], bytes.fromhex(sys.argv[3])
    rom = bytearray(open(src, "rb").read())
    i = rom.find(OPENING)
    assert i > 0 and rom.find(OPENING, i + 1) < 0, "opening event not found once"
    assert len(script) <= 64
    rom[i:i + len(script)] = script
    open(dst, "wb").write(rom)


if __name__ == "__main__":
    main()
