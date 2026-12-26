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
# private codes for the SNES text commands the GBA strings do not carry
# (ex/vwf.asm): song (param: song id), wait (param: SNES wait units, then
# the page goes on without a key), end without waiting for a key
CMD_SONG, CMD_WAIT, CMD_NOKEY = 0x7F0, 0x7F1, 0x7F2
NAME_WIDTH = {0x158 + i: 6 for i in range(12)}


def snes_text_cmds(b):
    """(kind, param, fraction of the visible text before it) for the SNES
    text commands $03 song, $05 wait, $06 end without a key."""
    vis, cmds, i = 0, [], 0
    while i < len(b) and b[i] != 0:
        x = b[i]
        if x in (2, 3, 4, 5):
            if x == 3:
                cmds.append(("song", b[i + 1], vis))
            elif x == 5:
                cmds.append(("wait", b[i + 1], vis))
            elif x == 4:
                vis += 4
            i += 2
            continue
        if x == 6:
            cmds.append(("nokey", 0, vis))
        elif x == 7:
            vis += 6
        elif x == 8:
            vis += 4
        elif x != 1:
            vis += 1
        i += 1
    return tuple((k, p, v / max(1, vis)) for k, p, v in cmds)


def load_snes_cmds():
    """SNES key ("e1:31", "map:0:2") -> its text commands (needs make rip)."""
    import dlg_align
    out = {}
    e1 = dlg_align.load_asm("field/text/event_dlg1_jp.asm", "EventDlg1")
    e2 = dlg_align.load_asm("field/text/event_dlg2_jp.asm", "EventDlg2")
    mp = dlg_align.load_asm("field/text/map_dlg_jp.asm", "MapDlg")
    for i, b in e1.items():
        out["e1:%d" % i] = snes_text_cmds(b)
    for i, b in e2.items():
        out["e2:%d" % i] = snes_text_cmds(b)
    for m, blk in mp.items():
        for j, b in enumerate(dlg_align.split_map(blk)):
            out["map:%d:%d" % (m, j)] = snes_text_cmds(b)
    # lines of our own numbers (tools/event_patch.py LINES): the waits of the
    # line they stand for
    for own, snes in (("e2:172", "e1:409"), ("e2:173", "e2:103")):
        out[own] = out[snes]
    return {k: v for k, v in out.items() if v}


def place_cmds(codes, cmds):
    """Insert the SNES commands into a GBA code list at the same relative
    place: a song at the start of the page it falls in, a wait at the end of
    its page, an end without a key at the end."""
    if not cmds:
        return codes
    pos, vis = [], 0                      # visible position of each code
    for c in codes:
        pos.append(vis)
        vis += 1 if c < 0x155 else NAME_WIDTH.get(c, 0)
    starts = [0] + [i + 1 for i, c in enumerate(codes) if c == 0x16C]
    ins = []
    for kind, param, frac in cmds:
        target = frac * vis
        page = max(k for k, s in enumerate(starts) if s == 0 or pos[s - 1] <= target)
        if kind == "song":
            at = starts[page]
            while at < len(codes) and codes[at] == 0x156 and page:
                at += 1                   # after the page's leading newline
            ins.append((at, [CMD_SONG, param]))
        elif kind == "wait":
            nxt = starts[page + 1] - 1 if page + 1 < len(starts) else len(codes)
            ins.append((nxt, [CMD_WAIT, param]))
        else:
            ins.append((len(codes), [CMD_NOKEY]))
    # from the back; commands at the same place keep their order
    for n, (at, c) in sorted(enumerate(ins), key=lambda x: (-x[1][0], -x[0])):
        codes[at:at] = c
    return codes
ITEM_NAME0 = 3997          # GBA string of item 0 ("None"); SNES ids 0-255 follow
BANK_BYTES = 0x8000
DLG_BANKS = 16


FACE_LEFT, PLAIN_LEFT, WINDOW = 34, 4, 224     # ex/vwf.asm (VWF_LEFT, FACE_W)


def code_width(c, wid, names):
    if c < 0x155:
        return wid[c] if c < len(wid) else 0
    if 0x158 <= c <= 0x163:
        k = c - 0x158
        return sum(wid[x] for x in names[8 * k:8 * k + 8].split(b"\x0c")[0] if x < len(wid))
    return 0


# the prologue's crawl (its lines: strings 1807-1813, 1815-1825, 1826-1827)
# as Advance rolls it (table 0x080CCD18, code 0x080153E0; measured on
# Advance 2026-12-22): 1 pixel per 8 frames, the lines entering at the lower
# edge of a window of four, the first one 96 pixels after the scenery, each
# centred; 61 pixels after the first part, 76 after the second; the end 20
# after the last line has left. Ours by whole lines and pages of four: the
# first line stood at the top at once and was gone in two seconds.
CRAWL = 1807
CRAWL_LINES = [None] * 10 + list(range(1807, 1814)) + [None] * 4 + list(range(1815, 1826)) + \
    [None] * 5 + [1826, 1827] + [None] * 5
CRAWL_MID = 128 - 12                    # the screen's middle, from the text's left


def crawl(ts, parts, space):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "gba")
    wid = open(os.path.join(path, "font_dlg.wid"), "rb").read()
    names = open(os.path.join(path, "names.bin"), "rb").read()
    assert len(CRAWL_LINES) % 4 == 0 and set(filter(None, CRAWL_LINES)) <= set(ts)
    codes = []
    for n, t in enumerate(CRAWL_LINES):
        if n:
            codes.append(0x156)
        if t:
            c = list(parts[ts.index(t)])
            pad = CRAWL_MID - sum(code_width(k, wid, names) for k in c) / 2
            codes += [space] * round(pad / wid[space]) + c
    return codes


FACES = set(range(0x16D, 0x17B)) | {0x182}      # a speaker's portrait; $17A, $182: none


def fit_lines(codes, space):
    """A line past the window (the VWF drops the glyphs beyond 224 px; a
    speaker portrait starts the text at 34 px instead of 4) is broken at its
    last space that fits (a 5th line starts a new page in the VWF). Widths
    from build/gba/font_dlg.wid and names.bin (the main mode makes them)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "gba")
    try:
        wid = open(os.path.join(path, "font_dlg.wid"), "rb").read()
        names = open(os.path.join(path, "names.bin"), "rb").read()
    except OSError:
        return codes
    if space is None:
        return codes

    def w(c):
        return code_width(c, wid, names)
    out, left, x, last_space = [], PLAIN_LEFT, PLAIN_LEFT, None
    for c in codes:
        if 0x16D <= c <= 0x179 or c in (0x17A, 0x182):       # (0x179: Golbez)
            new = FACE_LEFT if c <= 0x179 else PLAIN_LEFT
            if x == left:
                x = new
            left = new
        if c in (0x156, 0x16C, 0x00C):
            x, last_space = left, None
        elif c == space and x <= WINDOW:
            last_space = len(out)
        x += w(c)
        if x > WINDOW and last_space is not None:
            out[last_space] = 0x156               # the line breaks there
            x = left + sum(w(d) for d in out[last_space + 1:]) + w(c)
            last_space = None
        out.append(c)
    return out


def page_lines(codes, most=3):
    """Advance's box holds 3 lines: a 4th one starts a new page after a key
    (seen on Advance, 2026-12-22). The SNES's holds 4, where a new speaker's
    portrait went over the 3 lines before (Kaipo's innkeeper)."""
    param = [False] + [c in (CMD_SONG, CMD_WAIT) for c in codes[:-1]]
    text = [not q and (c < 0x155 or 0x158 <= c <= 0x163 or c in (0x17E, 0x180, 0x181))
            for c, q in zip(codes, param)]
    out, n, drawn = [], 0, False
    for k, c in enumerate(codes):
        if param[k]:
            pass
        elif c == 0x16C:
            n, drawn = 0, False
        elif c == 0x156 and drawn:                       # (not the newline a page starts with)
            n += 1
            if n == most:
                if any(text[k + 1:]):
                    out.append(0x16C)
                n, drawn = 0, False
        elif text[k]:
            drawn = True
        out.append(c)
    return out


def import_dlg(gba_path, map_path, out_path):
    import json
    g = open(gba_path, "rb").read()
    assert g[0xAC:0xB0] == gba_text.GAME_CODE, "not FF4 Advance (USA)"
    ptrs = gba_text.strings(g)
    m = json.load(open(map_path))
    snes_cmds = load_snes_cmds()
    dec_tbl = gba_text.load_table(g)
    enc = {ch: code for code, ch in gba_text.load_table(g).items()}
    extra = {}
    extra_path = os.path.join(os.path.dirname(os.path.abspath(map_path)), "dlg_extra.txt")
    if os.path.exists(extra_path):
        for line in open(extra_path, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                key, text = line.rstrip("\n").split("\t", 1)
                extra[key] = encode(text, enc)
    cache, split = {}, [0, 0]

    def text(ts, cmds=()):
        key = (tuple(ts), tuple(cmds))
        if key not in cache:
            parts = [list(gba_text.codes(g, ptrs[t], END)) for t in ts]
            # lines of one narration (the prologue, the prophecy): one GBA
            # string a line, no speaker -> join with newlines, not pages
            lines = all(0x156 not in c and 0x16C not in c and not any(
                0x16D <= x <= 0x17A or x == 0x182 for x in c) and
                ":" not in gba_text.decode(g, ptrs[t], dec_tbl) for c, t in zip(parts, ts))
            codes, face = [], False
            for n, c in enumerate(parts):
                if n:
                    codes += [0x156] if lines else PAGE
                    # a message of its own starts without a portrait (Rubicante
                    # spoke with Edge's until 2026-12-23)
                    if face and next((x for x in c if x not in (0x156, 0x16C)), 0) not in FACES:
                        codes.append(0x17A)
                codes += c
                for x in c:
                    face = x < 0x17A if x in FACES else face and x != 0x17A
            if ts[0] == CRAWL:
                codes = crawl(list(ts), parts, enc[32])
            codes = place_cmds(codes, cmds)
            codes = fit_lines(codes, enc.get(32))        # (the space: ASCII 32)
            if not lines:
                before = codes.count(0x16C)
                codes = page_lines(codes)
                split[0] += codes.count(0x16C) > before
                split[1] += codes.count(0x16C) - before
            out = bytearray()
            for c in codes:
                put(out, c)
            out.append(END)
            cache[key] = bytes(out)
        return cache[key]

    # every distinct string once, packed into banks
    labels, banks, used = {}, [[] for _ in range(DLG_BANKS)], [0] * DLG_BANKS

    def label(ts, cmds=()):
        key = (tuple(ts), tuple(cmds))
        if key not in labels:
            b = text(ts, cmds)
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

    import gba_cast                             # the last scenes: by who is there
    cast = {}
    names = {"%s:%s" % (b, k): v for b in ("e1", "e2") for k, v in m[b].items()}
    names.update(("map:%s:%s" % (i, k), v) for i, e in m["map"].items() for k, v in e.items())
    party = gba_cast.party_lines(g, names)
    print("dialogues by who is in the party: %d" % len(party))

    def ref(entry, key=None):
        cmds = snes_cmds.get(key, ())
        if key in gba_cast.LINES:
            assert not cmds, key
            if key not in cast:
                cast[key] = ("DlgCast_%d" % len(cast), gba_cast.compose(g, key, lambda t: text([t])))
            return cast[key][0]
        if key in party:
            if key not in cast:
                cast[key] = ("DlgCast_%d" % len(cast), gba_cast.whole(party[key], lambda ts: text(ts, cmds)))
            return cast[key][0]
        if entry:
            return label(entry, cmds)
        if key in extra:
            return label_bytes(key, extra_with(key, cmds))
        return "DlgMissing"

    def extra_with(key, cmds):
        codes = list(gba_text.codes(extra[key], 0, END))
        out = bytearray()
        for c in place_cmds(codes, cmds):
            put(out, c)
        out.append(END)
        return bytes(out)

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
        n = max([int(k) + 1 for k in ent] + [counts.get(str(i), 0)] +
                [int(k.split(":")[2]) + 1 for k in extra if k.startswith("map:%d:" % i)])
        tables.append("DlgMap_%d:" % i)
        for j in range(n):
            tables.append("        .faraddr %s" % ref(ent.get(str(j)), "map:%d:%d" % (i, j)))
    print('pages of over 3 lines: %d in %d dialogues' % (split[1], split[0]))
    # the placeholder, so a gap is visible in testing
    missing = encode("(no GBA text)", enc)
    lines += tables + ["", "DlgMissing:", "        .byte   " + ",".join("$%02x" % x for x in missing), ""]
    # {180}: GBA item names in SNES item order (GBA string 3997 + item id)
    lines.append("ItemNamePtr:")
    for i in range(512):
        # ids $100-$1FF: 9-bit ids, GBA item = id - $10 (docs/p3_plan.md)
        gi = i if i < 256 else (i - 0x10 if 0x10C <= i <= 0x154 else 0)
        lines.append("        .faraddr %s" % label([ITEM_NAME0 + gi]))
    # {17E}: the ten digits, each as a two-byte code (the decoder accepts
    # two-byte forms of any code)
    digits = []
    for ch in "0123456789":
        c = enc[ord(ch)]
        digits += [0xC0 | c >> 6, 0x80 | (c & 0x3F)]
    lines.append("VwfDigits:")
    lines.append("        .byte   " + ",".join("$%02x" % x for x in digits))
    lines.append(".export ItemNamePtr, VwfDigits")
    lines.append('.segment "ex_cast"')
    for name, b in cast.values():
        lines.append(name + ":")
        lines += ["        .byte   " + ",".join("$%02x" % x for x in b[i:i + 32]) for i in range(0, len(b), 32)]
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
