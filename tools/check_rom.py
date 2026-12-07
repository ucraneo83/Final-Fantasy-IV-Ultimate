"""Check a built ROM's CRC32 against the expected value.

Usage: python3 -I check_rom.py <rom.sfc> <crc32 hex>
"""
import sys
import zlib


def main():
    path, want = sys.argv[1], int(sys.argv[2], 16)
    got = zlib.crc32(open(path, "rb").read())
    if got == want:
        print(f"{path}: matches the original ROM ({got:08X})")
        return 0
    print(f"{path}: CRC32 {got:08X}, expected {want:08X}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
