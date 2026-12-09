"""Arrival point (the floor's own exit 0, SNES coordinates) of each pool floor."""
import sys, json; sys.path.insert(0, 'tools')
import gba_field as F, gba_events as ev
rom = F.Rom(open('vanilla_gba/ff4a.gba', 'rb').read())
conv = F.Converter(rom)
out = {}
for j, k in enumerate(F.POOL_MAPS):
    over = dict(ev.MAP_PROPS.get(k, {}))
    c = conv.convert(k, over)
    if not c["exits"]:
        out[j] = (k, None); continue
    d, ex, ey, face = c["exits"][0]
    x0, y0 = c["crop"]
    out[j] = (k, ex - x0, ey - y0, d)
json.dump(out, open('build/test/v3/pool_arrivals.json', 'w'))
print(out)
