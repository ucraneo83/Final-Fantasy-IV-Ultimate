"""Decode the FF4 Advance (GBA, US) script from the user's own ROM.

The output is copyrighted game text: write it under build/ (untracked), never
commit it.

Format (same TOSE engine as FF5/FF6 Advance, see FF5 Ultimate and FF3
Ultimate tools/gba_text.py):
  * One TEXT bank at 0x2E3670: u32 0, "TEXT", u8 ver (1), u16 count (6287),
    u8 ?, u32 size, then u32 offsets (relative to the bank start) at +0x10.
  * Characters are frequency-ordered codes; 0x00-0x7F take one byte, 0x80-0x7FF
    take two bytes in UTF-8 style (110xxxxx 10xxxxxx).
  * Code 0x0C ends a string (FF5/FF6 Advance use 0x0D; in FF4 Advance 0x0D
    is a letter).
  * The dialogue font ("FONT" at 0x3D37C4) begins with an ASCII->code map
    (u16 per char, 0x00-0x7E, at FONT+8): the decode table for every plain
    ASCII glyph. The other two fonts (0x3D69D4, 0x3D8660) share the map.

Control codes, from their context in the script (to be confirmed by tracing
the GBA code):
  156       newline
  16C       wait for a key (end of a speaker's page)
  158-163   character name, in party order: Cecil, Kain, Rosa, Rydia, Cid,
            Tellah, Edward, Yang, Palom, Porom, Edge, FuSoYa
  16D-178   speaker portrait of the same 12 characters (16D + character)
  179       Golbez's
  17A       NPC speaker (no portrait), 182 narration/system message
  180       item name variable ("Found {180}.")
  033-05B   seen only in a few strings (around 3500-3600): another glyph set

Layout of the bank (indices; first survey, see docs/status.md):
  0-~240      blank/test entries        244-255     character names
  ~260-1300   field dialogue (first part)
  ~1300-1700  NPC/class labels, staff names
  ~1700-2700  messages, equipment descriptions, map titles (Cave of Trials
              B1-B8 at 2679-2686, Lunar Ruins at 2677)
  ~2700-3000  menu labels, extras (Bestiary, Music Room at 2564)
  ~3000-6287  more dialogue, item/spell/monster names, descriptions,
              Lunar Ruins messages (4323-4324)

Usage: python3 -I gba_text.py <gba> [first] [last]    -> "index<TAB>text" lines
"""
import atexit
import os
import struct
import sys
import zlib

FONT = 0x3D37C4
BANK = 0x2E3670
END = 0x0C
GAME_CODE = b"BZ4E"


def load_table(g, font=FONT):
    assert g[font:font + 4] == b"FONT"
    dec = {}
    for ch in range(0x7F):
        code = struct.unpack_from("<H", g, font + 8 + 2 * ch)[0]
        if code == 0xFFFF:
            break
        dec.setdefault(code, ch)
    return dec


def _strings(g, bank=BANK):
    assert g[bank + 4:bank + 8] == b"TEXT"
    count = struct.unpack_from("<H", g, bank + 9)[0]
    offs = struct.unpack_from(f"<{count}I", g, bank + 0x10)
    return [bank + o for o in offs]


class _Noted(list):
    """The strings, noting which ones a tool takes: build/strings/<tool>.<crc of its
    arguments>.txt, for the count of tools/gba_count.py (make progress)."""
    seen = None

    def __getitem__(self, k):
        if _Noted.seen is None:
            _Noted.seen = set()
            atexit.register(_note)
        if isinstance(k, int):
            _Noted.seen.add(k if k >= 0 else len(self) + k)
        return list.__getitem__(self, k)


def _note():
    d = os.environ["GBA_STRINGS"]
    os.makedirs(d, exist_ok=True)
    with open("%s/%s.%08x.txt" % (d, os.path.basename(sys.argv[0]), zlib.crc32(repr(sys.argv).encode())), "w") as f:
        f.write(" ".join(map(str, sorted(_Noted.seen))) + "\n")


def strings(g, bank=BANK):
    r = _strings(g, bank)
    return _Noted(r) if os.environ.get("GBA_STRINGS") else r


def codes(g, p, end=END):
    """Yield the codes of the string at p (terminator excluded)."""
    while True:
        b = g[p]
        if b < 0x80:
            c, p = b, p + 1
        elif b >> 5 == 6:
            c, p = (b & 0x1F) << 6 | (g[p + 1] & 0x3F), p + 2
        else:
            raise ValueError(f"bad lead byte {b:#x} at {p:#x}")
        if c == end:
            return
        yield c


def decode(g, p, dec, end=END):
    out = []
    for c in codes(g, p, end):
        ch = dec.get(c)
        if ch is None or ch < 0x20 or ch in (0x7B, 0x7D):
            out.append("{%03X}" % c)
        else:
            out.append(chr(ch))
    return "".join(out)


def main():
    g = open(sys.argv[1], "rb").read()
    assert g[0xAC:0xB0] == GAME_CODE, "not FF4 Advance (USA)"
    dec = load_table(g)
    ptrs = strings(g)
    first = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0
    last = int(sys.argv[3], 0) if len(sys.argv) > 3 else len(ptrs) - 1
    for i in range(first, last + 1):
        print(f"{i}\t{decode(g, ptrs[i], dec)}")


if __name__ == "__main__":
    main()
