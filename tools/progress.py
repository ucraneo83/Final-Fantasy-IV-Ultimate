"""Content progress per game (docs/sequel_readiness.md rule 4): generated,
not written.

Generators (the front ends that read the GBA ROM now, the PSP archive
later) note their content units while they build:

    import progress
    p = progress.Notes("ff4", "gba_data")
    p.total("shop", range(43))                    # every unit of the source
    p.set("shop", 33, "imported")                 # or partial / kept_snes /
    p.set("shop", 0, "kept_snes", "the SNES stock")  # missing, with a note
    p.save()                                      # build/progress/ff4/gba_data.json

`make progress` (python3 tools/progress.py ff4) merges every note of the
game with what the tests and people saw:
  tested: build/test/results.json (make test) and test/coverage.json
          (test -> the units it checks), the map sweep's per-map results;
  seen:   docs/progress/seen_<game>.json (play-test notes: "kind:id": text).
Generators can also note things to check (Notes.check), listed under the table.
It prints a table per kind and rewrites the block between the progress
markers in docs/status.md. A kind in KINDS that no generator reported is
printed as such: nothing missing goes unseen.
"""
import json
import os
import re
import sys

STATES = ["missing", "unused", "kept_snes", "partial", "imported"]    # worst first; unused: Advance
                                                        # itself never shows it
OUT = "build/progress"

# Per game: every kind of content unit of the source, with who reports it
# (a kind no generator reports yet says so in the report).
KINDS = {
    "ff4": [
        ("new_map", "GBA-only maps (Cave of Trials, Lunar Ruins, ...)", "tools/gba_field.py"),
        ("map_art", "vanilla maps drawn with their GBA art", "tools/gba_field.py"),
        ("map_string", "GBA strings shown by the new maps' events", "tools/gba_field.py"),
        ("new_item", "the GBA's new items", "tools/gba_data.py"),
        ("new_monster", "the GBA's new monsters", "tools/gba_data.py"),
        ("formation", "the GBA's formations 512-750", "tools/gba_data.py"),
        ("shop", "GBA shops", "tools/gba_data.py"),
        ("battle_bg", "GBA battle backgrounds", "tools/gba_battle_bg.py"),
        ("movie", "PSP movies (MSU-1)", "tools/event_patch.py"),
        ("gba_string", "every GBA string (dialogue, names, battle, menus)", "tools/gba_count.py"),
        ("event_script", "GBA event scripts a player can start: their lines", "tools/gba_count.py"),
        ("bestiary", "bestiary entries", "tools/gba_count.py"),
        ("music_room", "Music Player titles", "tools/gba_count.py"),
    ],
}


class Notes:
    def __init__(self, game, source):
        self.game, self.source = game, source
        self.kinds = {}

    def _kind(self, kind):
        return self.kinds.setdefault(kind, {"total": None, "units": {}, "check": []})

    def check(self, kind, text):
        """Something to look into that is not one unit's state."""
        self._kind(kind)["check"].append(text)

    def total(self, kind, ids):
        """Every unit of this kind in the source (the ones not set count as
        missing)."""
        self._kind(kind)["total"] = sorted(int(i) for i in ids)

    def set(self, kind, uid, state, note=""):
        assert state in STATES, state
        self._kind(kind)["units"][str(int(uid))] = [state, note]

    def save(self):
        os.makedirs("%s/%s" % (OUT, self.game), exist_ok=True)
        with open("%s/%s/%s.json" % (OUT, self.game, self.source), "w") as f:
            json.dump({"source": self.source, "kinds": self.kinds}, f, indent=0, sort_keys=True)


def merged(game):
    """kind -> {"total": set or None, "units": {id: (state, note)}, "by": [sources]}"""
    out = {}
    d = "%s/%s" % (OUT, game)
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".json"):
            continue
        n = json.load(open(os.path.join(d, fn)))
        for kind, k in n["kinds"].items():
            m = out.setdefault(kind, {"total": None, "units": {}, "by": [], "check": []})
            m["by"].append(n["source"])
            m["check"] += k.get("check", [])
            if k["total"] is not None:
                m["total"] = (m["total"] or set()) | set(k["total"])
            for uid, (state, note) in k["units"].items():
                old = m["units"].get(int(uid))
                if old is None or STATES.index(state) > STATES.index(old[0]):
                    m["units"][int(uid)] = (state, note)
    return out


def tested(game):
    """kind -> {id: test name} for units a passing test checks."""
    out = {}
    try:
        res = json.load(open("build/test/results.json"))
    except (OSError, ValueError):
        res = {}
    cov = json.load(open("test/coverage.json")).get(game, {}) if os.path.exists("test/coverage.json") else {}
    for test, units in cov.items():
        if res.get(test, {}).get("ok"):
            for u in units:
                kind, ids = u.split(":")
                for part in ids.split(","):
                    a, _, b = part.partition("-")
                    for i in range(int(a, 0), int(b or a, 0) + 1):
                        out.setdefault(kind, {})[i] = test
    # the map sweep: each vanilla map loads at its start cell
    sweep = "build/test/v3/audit/sweep/all.txt"
    if game == "ff4" and res.get("map-sweep", {}).get("ok") and os.path.exists(sweep):
        for line in open(sweep):
            m = re.search(r"([0-9a-f]{3}) start (\d+),(\d+) at \((\d+), (\d+)\) after \d+,\d+ map (\w+)", line)
            if m:
                mid = int(m.group(1), 16)
                mp = bytes.fromhex(m.group(6))
                if mp[0] == 3 and (mp[1] << 8 | mp[2]) == mid and m.group(2, 3) == m.group(4, 5):
                    out.setdefault("map_art", {})[mid] = "map-sweep"
    return out


def seen(game):
    p = "docs/progress/seen_%s.json" % game
    out = {}
    if os.path.exists(p):
        for key, note in json.load(open(p)).items():
            kind, uid = key.split(":")
            out.setdefault(kind, {})[int(uid, 0)] = note
    return out


def ranges(ids, limit=12):
    ids = sorted(ids)
    out, i = [], 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        out.append(str(ids[i]) if i == j else "%d-%d" % (ids[i], ids[j]))
        i = j + 1
    return ", ".join(out[:limit]) + (", ..." if len(out) > limit else "")


def report(game):
    m, t, s = merged(game), tested(game), seen(game)
    rows, notes, checks = [], [], []
    for kind, desc, who in KINDS[game]:
        k = m.get(kind)
        if k is None:
            rows.append("| %s | %s | not reported yet%s | | | | | | |" % (
                kind, desc, " (%s)" % who if who else " (no generator yet)"))
            continue
        units = dict(k["units"])
        for uid in k["total"] or ():
            units.setdefault(uid, ("missing", ""))
        count = {st: [u for u, (x, _) in units.items() if x == st] for st in STATES}
        tt = [u for u in units if u in t.get(kind, {})]
        ss = [u for u in units if u in s.get(kind, {})]
        rows.append("| %s | %s | %d | %d | %d | %d | %d | %d | %d / %d |" % (
            kind, desc, len(units), len(count["imported"]), len(count["partial"]),
            len(count["kept_snes"]), len(count["unused"]), len(count["missing"]), len(tt), len(ss)))
        checks += ["- %s: %s" % (kind, c) for c in k["check"]]
        for st in ("missing", "partial", "kept_snes", "unused"):
            if count[st]:
                why = sorted({units[u][1] for u in count[st] if units[u][1]})
                notes.append("- %s %s: %s%s" % (kind, st.replace("_", " "), ranges(count[st]),
                                                 " (%s)" % "; ".join(why[:3]) if why else ""))
    head = ["| kind | what | units | imported | partial | kept SNES | unused | missing | tested / seen |",
            "|---|---|---|---|---|---|---|---|---|"]
    if checks:
        notes += ["", "To check:"] + checks
    return head + rows, notes


BEGIN, END = "<!-- progress:begin (make progress) -->", "<!-- progress:end -->"


def main():
    game = sys.argv[1] if len(sys.argv) > 1 else "ff4"
    rows, notes = report(game)
    text = "\n".join(rows + [""] + notes)
    print(text)
    path = "docs/status.md"
    s = open(path).read()
    block = "%s\n## Content progress (%s, generated)\n\n%s\n%s" % (BEGIN, game, text, END)
    if BEGIN in s:
        s = s[:s.index(BEGIN)] + block + s[s.index(END) + len(END):]
    else:
        s = s.rstrip("\n") + "\n\n" + block + "\n"
    open(path, "w").write(s)


if __name__ == "__main__":
    main()
