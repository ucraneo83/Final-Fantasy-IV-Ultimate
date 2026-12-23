"""No conversation says a line of Advance twice (2026-12-22: Yang's on Mt. Hobs
did, the twins' after Baigan, the Mist's voice): an Advance string that
tools/dlg_map.json gives to several SNES strings with different texts is one
that was read and found right (SAME).
  python3 -I test/v3/dlg_repeats.py"""
import json
import sys
from collections import defaultdict
sys.path.insert(0, 'tools')
import dlg_align as da  # noqa: E402

# each read against the SNES's texts and Advance's scripts (2026-12-22 audit):
SAME = {727, 3897,                  # two guards with one line on Advance
        757,                        # two sleepers' snores
        1093,                       # "learned Sylph" after two different scenes
        2833, 2834, 2835,           # the shopkeeper's ($E6); map $13 has the same texts in strings no one says
        3765,                       # Baron's town; a castle soldier's line Advance does not have got the nearest
        3962}                       # "Kain? Kain!?": twice on Advance too
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'tools/dlg_map.json'))
text = {}
for bank, f, name in (('e1', 'event_dlg1_jp', 'EventDlg1'), ('e2', 'event_dlg2_jp', 'EventDlg2')):
    for k, b in da.load_asm('field/text/%s.asm' % f, name).items():
        text[bank, k] = da.decode(b)
for m, b in da.load_asm('field/text/map_dlg_jp.asm', 'MapDlg').items():
    for k, x in enumerate(da.split_map(b)):
        text[m, k] = da.decode(x)
use = defaultdict(dict)
for sec, keys in [(b, d[b]) for b in ('e1', 'e2')] + [(int(m), e) for m, e in d['map'].items()]:
    for k, v in keys.items():
        for g in v:
            t = text.get((sec, int(k)), '').replace('\\0', '').replace('\u3000', '')
            use[g].setdefault(t, []).append('%s:%s' % (sec, k))
bad = {g: t for g, t in use.items() if len(t) > 1 and g not in SAME}
for g, t in sorted(bad.items()):
    print('BAD  Advance line %d in %s' % (g, ', '.join(k[0] for k in t.values())))
print('%d Advance lines used' % len(use))
print('->', '%d BAD' % len(bad) if bad else 'ok')
sys.exit(bool(bad))
