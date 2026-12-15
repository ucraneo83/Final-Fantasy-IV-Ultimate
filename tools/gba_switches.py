"""Permanent SNES switches of the translated GBA flags (tools/gba_switches.json).

The trials' GBA flags that are not per-run (gba_script.RUN_FLAGS) need a
switch that keeps its meaning across trials, runs and saves: one table for
all of them, committed, so a flag never shares a switch with another one
and a change in the translator never renumbers a save's switches. Numbers
are only ever added (at the end), never moved.

  python3 tools/gba_switches.py          # check: every flag the translation
                                         # uses is in the table
  python3 tools/gba_switches.py --add    # add the missing ones (next free)
"""
import json
import os
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gba_switches.json")


def load():
    """GBA flag -> SNES switch, and the notes."""
    d = json.load(open(PATH))
    return {int(k, 16): v for k, v in d["permanent"].items()}, d


def check(table, pool):
    vals = list(table.values())
    assert len(vals) == len(set(vals)), "a switch given to two flags"
    assert all(v in pool for v in vals), "a switch outside PERMANENT"


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gba_script as gs
    import gba_events as ev
    gs.DISCOVER = set()                     # unknown flags: noted, not fatal
    g = open(os.path.join(os.path.dirname(PATH), "..", "vanilla_gba", "ff4a.gba"), "rb").read()
    ev.add_translated(g)
    missing = sorted(gs.DISCOVER)
    table, d = load()
    check(table, gs.PERMANENT)
    if not missing:
        print("all %d permanent flags have their switch" % len(table))
        return 0
    print("missing:", " ".join("0x%03X" % f for f in missing))
    if "--add" not in sys.argv:
        return 1
    free = [s for s in gs.PERMANENT if s not in table.values()]
    if len(free) < len(missing):
        raise SystemExit("only %d permanent switches left" % len(free))
    for f in missing:
        d["permanent"]["0x%03X" % f] = free.pop(0)
    json.dump(d, open(PATH, "w"), indent=1)
    open(PATH, "a").write("\n")
    print("added %d; now %d" % (len(missing), len(d["permanent"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
