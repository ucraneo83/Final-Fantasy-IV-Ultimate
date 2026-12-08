"""List or extract files from a PSP UMD image (ISO 9660, 2048-byte sectors).

The image is the user's own (vanilla_psp/); extracted files are copyrighted:
write them under build/ or vanilla_psp/ (both untracked), never commit them.

Usage:
  python3 -I psp_iso.py <iso>                      list: path, LBA, size
  python3 -I psp_iso.py <iso> <outdir> <path>...   extract the given files
                                                   (paths as listed)
"""
import os
import struct
import sys

SECTOR = 2048


def read(f, lba, size):
    f.seek(lba * SECTOR)
    return f.read(size)


def walk(f, lba, size, prefix=""):
    data = read(f, lba, size)
    p = 0
    while p < len(data):
        n = data[p]
        if n == 0:                      # rest of this sector is padding
            p = (p // SECTOR + 1) * SECTOR
            continue
        rec = data[p:p + n]
        ext, length = struct.unpack_from("<I", rec, 2)[0], struct.unpack_from("<I", rec, 10)[0]
        flags, nlen = rec[25], rec[32]
        name = rec[33:33 + nlen]
        p += n
        if name in (b"\0", b"\1"):
            continue
        name = name.decode("ascii", "replace").split(";")[0]
        path = prefix + "/" + name
        if flags & 2:
            yield from walk(f, ext, length, path)
        else:
            yield path, ext, length


def files(f):
    pvd = read(f, 16, SECTOR)
    assert pvd[1:6] == b"CD001", "not an ISO 9660 image"
    root = pvd[156:156 + 34]
    return walk(f, struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])


def main():
    with open(sys.argv[1], "rb") as f:
        listing = list(files(f))
        if len(sys.argv) == 2:
            for path, lba, size in listing:
                print(f"{path}\t{lba}\t{size}")
            return
        outdir, wanted = sys.argv[2], set(sys.argv[3:])
        for path, lba, size in listing:
            if path in wanted:
                out = os.path.join(outdir, path.lstrip("/"))
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "wb") as o:
                    o.write(read(f, lba, size))
                print(out, size)


if __name__ == "__main__":
    main()
