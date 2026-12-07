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


if __name__ == "__main__":
    main()
