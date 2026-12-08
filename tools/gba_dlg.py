"""Text in FF4 Advance codes for the ff4u dialogue VWF (build time).

Writes to <outdir> (untracked, made from the user's GBA ROM):
  names.bin     the 12 default character names (GBA strings 244-255), 8 bytes
                each: codes, then 0x0C, padded with 0x0C
  vwf_test.bin  test/vwf_test.txt encoded in GBA codes (D3 test text)

Codes are written as in the GBA ROM: 0x00-0x7F one byte, 0x80-0x7FF two
bytes (110xxxxx 10xxxxxx); 0x0C ends a string. In a text file, plain ASCII
is encoded with the GBA font's ASCII map, "{XXX}" is code XXX (hex) and
line breaks in the file are ignored (use {156}).

Usage: python3 -I gba_dlg.py <gba> <outdir> [test.txt]
       python3 -I gba_dlg.py --import <gba> <dlg_map.json> <out.asm>

--import writes the dialogue of the ff4u build: every SNES dialogue (event
banks 1 and 2, each map's NPC dialogue) as the GBA string(s) that
tools/dlg_map.json gives for it (several are joined with a page break), in
GBA codes, packed into the segments ex_dlg0-ex_dlg15 (one ROM bank each, no
string crosses a bank), with 24-bit pointer tables:
  DlgPtrE1   512 x 3 bytes   (event dialogue bank 1, ids 0-511)
  DlgPtrE2   256 x 3 bytes   (event dialogue bank 2)
  DlgPtrMap  384 x 3 bytes   (map -> that map's table of 3-byte pointers)
An SNES dialogue with no GBA string points to DlgMissing.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gba_text  # noqa: E402

NAMES = range(244, 256)
END = 0x0C


def put(out, c):
    if c < 0x80:
        out.append(c)
    else:
        assert c < 0x800, hex(c)
        out += bytes((0xC0 | c >> 6, 0x80 | (c & 0x3F)))


def encode(text, enc):
    out = bytearray()
    for tok in re.findall(r"\{[0-9A-Fa-f]+\}|.", text.replace("\n", "")):
        if tok.startswith("{"):
            put(out, int(tok[1:-1], 16))
        else:
            put(out, enc[ord(tok)])
    out.append(END)
    return bytes(out)


def raw_string(g, p):
    out = bytearray()
    for c in gba_text.codes(g, p, END):
        put(out, c)
    return bytes(out)


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == gba_text.GAME_CODE, "not FF4 Advance (USA)"
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    ptrs = gba_text.strings(g)
    names = bytearray()
    for i in NAMES:
        s = raw_string(g, ptrs[i])
        assert len(s) <= 7, (i, s)
        names += s + bytes([END] * (8 - len(s)))
    open(os.path.join(outdir, "names.bin"), "wb").write(names)
    if len(sys.argv) > 3:
        enc = {ch: code for code, ch in gba_text.load_table(g).items()}
        text = open(sys.argv[3], encoding="utf-8").read()
        open(os.path.join(outdir, "vwf_test.bin"), "wb").write(encode(text, enc))


PAGE = [0x16C, 0x156]
ITEM_NAME0 = 3997          # GBA string of item 0 ("None"); SNES ids 0-255 follow
BANK_BYTES = 0x8000
DLG_BANKS = 16


def import_dlg(gba_path, map_path, out_path):
    import json
    g = open(gba_path, "rb").read()
    assert g[0xAC:0xB0] == gba_text.GAME_CODE, "not FF4 Advance (USA)"
    ptrs = gba_text.strings(g)
    m = json.load(open(map_path))
    enc = {ch: code for code, ch in gba_text.load_table(g).items()}
    extra = {}
    extra_path = os.path.join(os.path.dirname(os.path.abspath(map_path)), "dlg_extra.txt")
    if os.path.exists(extra_path):
        for line in open(extra_path, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                key, text = line.rstrip("\n").split("\t", 1)
                extra[key] = encode(text, enc)
    cache = {}

    def text(ts):
        key = tuple(ts)
        if key not in cache:
            out = bytearray()
            for n, t in enumerate(ts):
                if n:
                    for c in PAGE:
                        put(out, c)
                for c in gba_text.codes(g, ptrs[t], END):
                    put(out, c)
            out.append(END)
            cache[key] = bytes(out)
        return cache[key]

    # every distinct string once, packed into banks
    labels, banks, used = {}, [[] for _ in range(DLG_BANKS)], [0] * DLG_BANKS

    def label(ts):
        key = tuple(ts)
        if key not in labels:
            b = text(ts)
            for i in range(DLG_BANKS):
                if used[i] + len(b) <= BANK_BYTES - 0x100:
                    break
            else:
                raise SystemExit("dialogue does not fit in %d banks" % DLG_BANKS)
            name = "DlgText_%d" % len(labels)
            labels[key] = name
            banks[i].append((name, b))
            used[i] += len(b)
        return labels[key]

    def ref(entry, key=None):
        if entry:
            return label(entry)
        if key in extra:
            return label_bytes(key, extra[key])
        return "DlgMissing"

    def label_bytes(key, b):
        if key not in labels:
            for i in range(DLG_BANKS):
                if used[i] + len(b) <= BANK_BYTES - 0x100:
                    break
            name = "DlgExtra_%d" % len(labels)
            labels[key] = name
            banks[i].append((name, b))
            used[i] += len(b)
        return labels[key]

    lines = ['; made by tools/gba_dlg.py --import (GBA text: do not commit)', '']
    tables = ['.segment "ex_dlgptr"', '']
    tables.append("DlgPtrE1:")
    for i in range(512):
        tables.append("        .faraddr %s" % ref(m["e1"].get(str(i)), "e1:%d" % i))
    tables.append("DlgPtrE2:")
    for i in range(256):
        tables.append("        .faraddr %s" % ref(m["e2"].get(str(i)), "e2:%d" % i))
    tables.append("DlgPtrMap:")
    maps = m["map"]
    for i in range(384):
        tables.append("        .faraddr %s" % ("DlgMap_%d" % i if str(i) in maps else "DlgMapNone"))
    tables.append("DlgMapNone:")
    tables += ["        .faraddr DlgMissing"] * 64
    counts = m["map_count"]
    for i in range(384):
        if str(i) not in maps:
            continue
        ent = maps[str(i)]
        n = max([int(k) + 1 for k in ent] + [counts.get(str(i), 0)])
        tables.append("DlgMap_%d:" % i)
        for j in range(n):
            tables.append("        .faraddr %s" % ref(ent.get(str(j)), "map:%d:%d" % (i, j)))
    # the placeholder, so a gap is visible in testing
    missing = encode("(no GBA text)", enc)
    lines += tables + ["", "DlgMissing:", "        .byte   " + ",".join("$%02x" % x for x in missing), ""]
    # {180}: GBA item names in SNES item order (GBA string 3997 + item id)
    lines.append("ItemNamePtr:")
    for i in range(256):
        lines.append("        .faraddr %s" % label([ITEM_NAME0 + i]))
    # {17E}: the ten digits, each as a two-byte code (the decoder accepts
    # two-byte forms of any code)
    digits = []
    for ch in "0123456789":
        c = enc[ord(ch)]
        digits += [0xC0 | c >> 6, 0x80 | (c & 0x3F)]
    lines.append("VwfDigits:")
    lines.append("        .byte   " + ",".join("$%02x" % x for x in digits))
    lines.append(".export ItemNamePtr, VwfDigits")
    for i, bank in enumerate(banks):
        lines.append('.segment "ex_dlg%d"' % i)
        for name, b in bank:
            lines.append(name + ":")
            for k in range(0, len(b), 16):
                lines.append("        .byte   " + ",".join("$%02x" % x for x in b[k:k + 16]))
        lines.append("")
    lines.append(".export DlgPtrE1, DlgPtrE2, DlgPtrMap")
    open(out_path, "w").write("\n".join(lines) + "\n")
    print("dialogue: %d strings, %d bytes in %d banks" % (
        len(labels), sum(used), sum(1 for u in used if u)))


if __name__ == "__main__":
    if sys.argv[1] == "--import":
        import_dlg(*sys.argv[2:5])
    else:
        main()
