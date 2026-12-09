"""R5 audit: per trial, the translated triggers and the events that hold a
battle, set a done/beaten switch or warp out of the trial's maps."""
import sys
sys.path.insert(0, "tools")
import gba_events as ev  # noqa: E402

g = open("vanilla_gba/ff4a.gba", "rb").read()
ev.add_translated(g)
done = {v: k for k, v in ev.SW_DONE.items()}
verbose = "-v" in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith("-")]
for who, maps in ev.TRIALS.items():
    if only and who not in only:
        continue
    print("=" * 10, who, list(maps))
    for k in maps:
        names = sorted({n for x, y, n in ev.MAP_TILES.get(k, []) if n.startswith("gs")})
        if k in ev.MAP_ENTRY:
            names.append(ev.MAP_ENTRY[k])
        for n in names:
            tiles = [(x, y) for x, y, m in ev.MAP_TILES.get(k, []) if m == n]
            for conds, e in ev.TRIGGERS[n]:
                if e is None:
                    continue
                cmds = ev.EVENTS[e]
                key = [c for c in cmds if c[0] in ("battle", "gbawarp_any")
                       or (c[0] == "set" and c[1] in done)]
                warp_out = [c for c in cmds if c[0] == "gbawarp_any" and c[1] not in maps]
                if verbose or key:
                    t = tiles[0] if tiles else "entry"
                    print("  %d %s %s n=%d conds=%s" % (k, n, t, len(tiles), conds))
                    for c in (cmds if verbose else key):
                        mark = ""
                        if c[0] == "set" and c[1] in done:
                            mark = "  <== DONE " + done[c[1]]
                        if c in warp_out:
                            mark = "  <== OUT"
                        print("       ", c, mark)
