"""Merge the reviewed dialogue matches into tools/dlg_map.json (D4).

tools/dlg_align.py proposes a GBA string for each SNES dialogue string; the
proposals were then checked by reading (docs/dialogue_import.md), giving one
answers file per review packet. This writes the table the build uses:

  {"e1": {"31": [3242], ...},        event dialogue bank 1 (ids 0-511)
   "e2": {...},                      event dialogue bank 2 (ids 0-255)
   "map": {"0": {"2": [3762], ...}}, NPC dialogue: map -> string -> GBA
   "map_count": {"0": 17, ...}}      strings in each map's SNES block

Values are GBA text indices (several = shown one after the other). Missing
or [] = no GBA string (the build shows a placeholder). Only indices: no text.

Usage: python3 -I dlg_merge.py <proposal.json> <answers_dir> <out.json>
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dlg_align  # noqa: E402


def main():
    prop_path, answers_dir, out_path = sys.argv[1:4]
    prop = json.load(open(prop_path))
    out = {"e1": {}, "e2": {}, "map": {}, "map_count": {}}
    for bank in ("e1", "e2"):
        for k, v in prop[bank].items():
            out[bank][k] = v["gba"]
    for m, ent in prop["map"].items():
        out["map"][m] = {k: v["gba"] for k, v in ent.items()}
    reviewed = 0
    for path in sorted(glob.glob(os.path.join(answers_dir, "*.json"))):
        for a in json.load(open(path)):
            key, gba = a["key"], [int(x) for x in a["gba"]]
            reviewed += 1
            if key[0] in ("e1", "e2"):
                out[key[0]][str(key[1])] = gba
            else:
                out["map"].setdefault(str(key[1]), {})[str(key[2])] = gba
    mp = dlg_align.load_asm("field/text/map_dlg_jp.asm", "MapDlg")
    for m, blk in mp.items():
        n = len(dlg_align.split_map(blk))
        if n:
            out["map_count"][str(m)] = n
    for bank in ("e1", "e2"):
        out[bank] = {k: v for k, v in out[bank].items() if v}
    out["map"] = {m: {k: v for k, v in ent.items() if v} for m, ent in out["map"].items()}
    json.dump(out, open(out_path, "w"), indent=0, sort_keys=True)
    n = sum(len(out[b]) for b in ("e1", "e2")) + sum(len(e) for e in out["map"].values())
    print(f"{out_path}: {n} SNES strings with GBA text ({reviewed} reviewed)")


if __name__ == "__main__":
    main()
