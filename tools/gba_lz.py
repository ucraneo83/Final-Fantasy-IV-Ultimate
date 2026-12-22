"""The GBA BIOS LZ77 format (its own file: the battle backgrounds, slow to
build, need only this of gba_world.py)."""
import struct


def lz77(g, off):
    hdr = struct.unpack_from("<I", g, off)[0]
    assert hdr & 0xFF == 0x10, hex(hdr)
    n, out, p = hdr >> 8, bytearray(), off + 4
    while len(out) < n:
        f = g[p]
        p += 1
        for b in range(8):
            if len(out) >= n:
                break
            if f & (0x80 >> b):
                x = g[p] << 8 | g[p + 1]
                p += 2
                d = (x & 0xFFF) + 1
                for _ in range((x >> 12) + 3):
                    out.append(out[-d])
            else:
                out.append(g[p])
                p += 1
    return bytes(out)
