"""Auto-walk a trial: from a state, take the active triggers (the translated
trigger tables, their conditions checked against the live switches; a
trigger is active when its block does more than talk), else an exit, until
the done switch is set and the party is back at the hub. Prints each leg as
(GBA map, cell, note) for a walk test.

  python3 build/r5_auto.py kain [max_legs]
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402
from walk import Walker, max_party  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_events as ev  # noqa: E402

who = sys.argv[1]
MAXL = int(sys.argv[2]) if len(sys.argv) > 2 else 120
g = open('vanilla_gba/ff4a.gba', 'rb').read()
ev.add_translated(g)
r = gf.Rom(g)
SNES = {k: gf.FIRST_ID + i for i, (k, _) in enumerate(gf.NEW_MAPS)}
GBA = {v: k for k, v in SNES.items()}
MAPS = list(ev.TRIALS[who])
DONE = ev.SW_DONE[who]
CROP = {k: gf.bbox(gf.load_map(r, k))[:2] for k in MAPS}
POOL = 'build/test/v3/pool/'
ACT = {'set', 'clear', 'gbawarp', 'gbawarp_any', 'warp', 'battle', 'give', 'add', 'randwarp',
       'useitem', 'special', 'patch', 'yesno'}

START = {   # who: (party script, hub map, switch to open, door cell, below)
    'kain': ('e70be801e714e710e711e712', 351, 97, (12, 34)),
    'cecil': ('e70be801e714e710e711e712', 361, 96, (12, 34)),
}
party, hub, opensw, door = START[who]


def sw(W, s):
    return W[0x1280 + s // 8] >> (s & 7) & 1


def holds(W, conds):
    for c in conds:
        if isinstance(c, tuple):
            if c[0] == 'set' and not sw(W, c[1]):
                return False
            if c[0] == 'party':
                continue
        elif sw(W, c):
            return False
    return True


def active(W, k):
    """[(cells, event name)] of the triggers on GBA map k that would act."""
    out = {}
    for x, y, name in ev.MAP_TILES.get(k, []):
        for conds, e in ev.TRIGGERS[name]:
            if holds(W, conds):
                if e and any(c[0] in ACT for c in ev.EVENTS[e]):
                    x0, y0 = CROP[k]
                    out.setdefault(e, []).append((x - x0, y - y0))
                break
    return sorted(out.items(), key=lambda t: t[0])


def exits(W):
    out = []
    for i in range(0, 0x400, 5):
        rec = W[0x1D400 + i:0x1D400 + i + 5]
        if rec[0] | rec[1] | rec[2] == 0:
            break
        if rec[2] not in (0xFE, 0xFF):
            out.append(((rec[0], rec[1]), GBA.get(0x100 | rec[2])))
    return out


def snap(e, w):
    W = e.wram()
    return (w.pos()[0], bytes(W[0x1280:0x12C0]))


rom = POOL + 'auto_%s.sfc' % who
script = party + 'f2%02x' % opensw + 'fe%02x%02x%02x80ff' % (
    SNES[hub] & 0xFF, 0x80 | door[0], door[1] + 3)
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, script], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
for f in range(2000):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
w = Walker(e, log=lambda s: None)
max_party(e)
w.idle()
e.run(150)
w.idle()
w.go(*door)                                      # the hub's door: the party ops
w.idle()
for t in range(4):
    if GBA.get(w.pos()[0]) != hub:
        break
    w.step('up')
    e.press('a', 4)
    e.run(60)
    w.idle()
CROP.setdefault(hub, (0, 0))
e.run(150)
w.idle()
print('in:', GBA.get(w.pos()[0]), w.pos()[1:], flush=True)
import os                                        # ROUTE=x,y;x,y: walk these first
for c in filter(None, os.environ.get('ROUTE', '').split(';')):
    x, y = map(int, c.split(','))
    w.go(x, y)
    w.idle()
    e.run(150)
    w.idle()
    max_party(e, status=False)
    print('route', (x, y), '->', GBA.get(w.pos()[0]), w.pos()[1:], flush=True)
if os.environ.get('ROUTE'):
    e.save_state(POOL + 'auto_route.st')
seen = {snap(e, w)}
e.save_state(POOL + 'auto_0.st')
states = [POOL + 'auto_0.st']
tried = set()
legs = []
for n in range(MAXL):
    W = e.wram()
    if sw(W, DONE) and w.pos()[0] == SNES[hub]:
        break
    k = GBA.get(w.pos()[0])
    e.save_state(POOL + 'auto_cur.st')
    s0 = snap(e, w)
    moved = False
    cands = [(cells, name) for name, cells in active(W, k)]
    ex = [(c, d) for c, d in exits(W) if d != k]     # (doors first to maps where
    ex.sort(key=lambda t: (not (t[1] in CROP and active(W, t[1])), t[1] or 0))   # some-
    cands += [([c], 'exit to %s' % d) for c, d in ex]     # thing would act)
    for cells, name in cands:
        if (s0, name) in tried:
            continue
        tried.add((s0, name))
        evc = list(ev.flat(ev.EVENTS.get(name, [])))   # a yes / no whose no
        if name.startswith('exit to ') and name[8:].isdigit():   # (a door: the
            d = int(name[8:])                    # map's entry events)
            for _, en in ev.TRIGGERS.get(ev.MAP_ENTRY.get(d, ''), []):
                evc += list(ev.flat(ev.EVENTS[en])) if en else []
        w.answer = 'b' if any(x[0] == 'yesno' and ('set', DONE) in list(ev.flat(x[3]))
                              for x in evc) else 'a'   # passes the trial: no
        for c in cells:
            e.load_state(POOL + 'auto_cur.st')
            e.run(2)
            if w.pos()[1:] == tuple(c):          # (on it already: a trigger
                for d in ('down', 'up', 'left', 'right'):   # fires on a step
                    if w.step(d):                # onto it: off and back)
                        break
            w.go(*c)
            w.idle()
            e.run(150)
            w.idle()
            max_party(e, status=False)
            s1 = snap(e, w)
            if s1 != s0 and s1 not in seen:
                seen.add(s1)
                x0, y0 = CROP[k] if k in CROP else (0, 0)
                legs.append((k, (c[0] + x0, c[1] + y0), name, GBA.get(s1[0])))
                print('leg %2d: map %s cell %s %s -> map %s pos %s' % (
                    len(legs), k, (c[0] + x0, c[1] + y0), name, GBA.get(s1[0]),
                    w.pos()[1:]), flush=True)
                e.save_state(POOL + 'auto_%d.st' % len(legs))
                states.append(POOL + 'auto_%d.st' % len(legs))
                moved = True
                break
        if moved:
            break
    if not moved:                                 # back one leg (its other
        print('stuck at map', k, w.pos()[1:], 'active', [n for n, _ in active(W, k)],
              '- back', flush=True)
        if not legs:
            break
        legs.pop()
        states.pop()
        e.load_state(states[-1])
        e.run(2)
W = e.wram()
print('done' if sw(W, DONE) else 'not done', 'map', GBA.get(w.pos()[0]))
print('LEGS = [')
for k, c, name, to in legs:
    print('    (%s, %s, %r, %s),' % (k, c, name, to))
print(']')
