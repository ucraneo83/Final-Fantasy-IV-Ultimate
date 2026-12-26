"""What of Advance the build has, for `make progress`: every string, every event script a player can
start, the bestiary's entries, the Music Player's titles.

  python3 tools/gba_count.py <gba rom>

A string is in the build if a tool took it (build/strings/, noted by tools/gba_text.py while it builds)
or one with the same words. For the others: can Advance show it? Its scripts are followed from every
object and every map's own script (tools/gba_actors.py), both ways at each question; a line nothing
reaches, the names the developers' menus use, the Japanese keyboard, are Advance's own leftovers:
"unused". OURS says what this port leaves out on purpose or shows in its own words.
"""
import glob
import re
import signal
import struct
import sys
from collections import defaultdict

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import gba_actors  # noqa: E402
import gba_script  # noqa: E402
import gba_text  # noqa: E402
import progress  # noqa: E402

DEV_MAPS = {349}                        # the developers' room: no way leads there
# strings -> why they are not taken: shown by Advance's code, not (or otherwise) by ours
OURS = {(257, 261): "the save slots: the Save screen's own lines", (2286, 2287): "\"learned\", in the SNES's window",
        (2691, 2691): "Quicksave: left out (user, 2026-12-26)", (2760, 2760): "Quicksave: left out (user, 2026-12-26)",
        (3264, 3281): "Quicksave: left out (user, 2026-12-26)", (2745, 2746): "Auto-Dash (user, 2026-12-21)",
        (2782, 2782): "Auto-Dash (user, 2026-12-21)", (4386, 4386): "PAUSE: drawn as tiles", (2811, 2811): "Lv: the SNES's",
        (2748, 2750): "R, G, B: single letters", (2706, 2706): "LEVEL, HP, MP: drawn one by one",
        (3301, 3301): "Buy, Sell, Exit: taken one by one"}


def reached(g):
    """script -> the places in it that can run, from everything a map has"""
    cls = next(v for v in vars(gba_actors).values() if isinstance(v, type) and hasattr(v, "reach"))
    gba_actors.REFS = {**gba_actors.REFS, 0x65: (8, 12), 0x66: (8, 12)}

    class Walk:
        target = cls.target
    w = Walk()
    w.g, w.scripts, w.live = g, {}, {}
    u16 = lambda a: struct.unpack_from("<H", g, a)[0]       # noqa: E731
    u32 = lambda a: struct.unpack_from("<I", g, a)[0]       # noqa: E731

    def late(*_):
        raise ValueError
    signal.signal(signal.SIGALRM, late)
    for k in range(433):
        if k in DEV_MAPS:
            continue
        starts = []
        signal.alarm(3)
        try:
            e = u16(gba_script.MAPT + 28 * k + 16)
            if e:
                p, n = u32(gba_script.OBJECTS + 8 * e) - 0x08000000, u16(gba_script.OBJECTS + 8 * e + 4)
                for i in range(n):
                    r = g[p + 12 * i:p + 12 * i + 12]
                    if r[0] == 0xFF:
                        break
                    ref = u32(p + 12 * i + 8)
                    if ref >> 16:
                        starts.append((ref >> 16, ref & 0xFFFF))
                    elif ref:
                        starts.append((ref, 0))
            own = gba_script.map_script_id(g, k)
            if own:
                starts.append((own, 0))
        except Exception:                                   # (0-2, 350: no map records)
            starts = []
        finally:
            signal.alarm(0)
        for s in starts:
            try:
                cls.reach(w, *s)
            except Exception:
                pass
    return w


def main():
    g = open(sys.argv[1], "rb").read()
    ptrs, dec = gba_text.strings(g), gba_text.load_table(g)
    text = [gba_text.decode(g, p, dec) for p in list(ptrs)]
    bare = lambda t: re.sub(r"\{[0-9A-F]+\}", "", t).replace(" ", "").lower()       # noqa: E731
    used = set()
    for f in glob.glob("build/strings/*.txt"):
        if "gba_lunar" not in f and "gba_count" not in f:   # (that one looks through all of them)
            used |= {int(v) for v in open(f).read().split()}
    used |= {int(v) for v in re.findall(r'"from_gba": (\d+)', open("tools/text_map.json").read())}
    words = {bare(text[i]) for i in used if i < len(text)}
    walk = reached(g)
    says, lines = defaultdict(set), defaultdict(set)
    for i, live in walk.live.items():
        for p in live:
            o = walk.scripts[i].ops.get(p)
            if o and o[0] in gba_script.MSG_OPS:
                n = o[1][0] | o[1][1] << 8
                says[n].add(i)
                lines[i].add(n)
    notes = progress.Notes("ff4", "gba_count")
    notes.total("gba_string", range(len(text)))
    here = lambda i: i in used or bare(text[i]) in words        # noqa: E731
    for i, t in enumerate(text):
        why = next((w for (a, b), w in OURS.items() if a <= i <= b), None)
        if here(i):
            notes.set("gba_string", i, "imported")
        elif why:
            notes.set("gba_string", i, "kept_snes", why)
        elif i in says:
            notes.set("gba_string", i, "missing", "a script says it")
        elif not re.sub(r"[\W_]", "", bare(t)):
            notes.set("gba_string", i, "unused", "empty or signs")
        else:
            notes.set("gba_string", i, "unused", "nothing on Advance shows it")
    notes.total("event_script", walk.live)
    for i in walk.live:
        miss = [n for n in lines[i] if not here(n)]
        notes.set("event_script", i, "missing" if miss else "imported", "lines %s" % miss if miss else "")
    have = len(set(re.findall(r"\$([0-9a-f]{4})", re.search(r"Best9Mon:\n((?:\s+\.word[^\n]*\n)+)", open("build/u/bestiary9.asm").read())[1])))
    notes.total("bestiary", range(253))
    for i in range(have):
        notes.set("bestiary", i, "imported")
    notes.total("music_room", range(46))
    for i in range(46):
        if 6166 + i in used:
            notes.set("music_room", i, "imported")
    notes.save()
    print("strings: %d, in the build %d; scripts a player can start: %d, %d lines" % (
        len(text), sum(map(here, range(len(text)))), len(walk.live), len(says)))


if __name__ == "__main__":
    main()
