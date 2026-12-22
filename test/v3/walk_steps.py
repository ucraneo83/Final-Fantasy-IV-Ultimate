"""The party's characters walk with Advance's own frames (ex/sprite9.asm
StepPose, StepNmi9): walking down GBA 0 and 1, up 2 and 3, to the sides 4 and
5 (right: mirrored), never a frame with its lower half mirrored (the SNES's
second step: Rosa's hair jumped from side to side, play-test 2026-12-21).
Every class as the leader, as a toad and as a mini, before and after the menu
was open (npcs: opening_play.py). Each picture is put together from the
sprite entries and the tiles in vram, and its shape compared with the GBA's.
Run from the repo root: python3 -I test/v3/walk_steps.py
"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from retro import Retro, CORES  # noqa: E402
from walk_steps_lib import LEAD, drawn, frames, match, status  # noqa: E402

bad = 0


def ok(c, t):
    global bad
    print('ok  ' if c else 'BAD ', t)
    bad += not c


def seen(e, ents, table, prev):
    """the frame shown now: vram against this frame's entries or the last's"""
    v, oam = bytes(e.vram()), bytes(e.wram()[0x300:0x500])
    r = []
    for o in (prev, oam):
        m = drawn(o, v, ents) if o else None
        if m is not None:
            r.append(table.get(m.tobytes(), '?'))
    good = [x for x in r if x != '?']
    return (good[0] if good else '?' if r else None), oam


def walk(e, table, press):
    out, oam = [], None
    for b in press:
        for _ in range(3):                                   # (a press between two steps is lost)
            W = e.wram()
            at = bytes(W[0x1706:0x1708])
            e.press(b, 14)
            for _ in range(18):
                e.run()
                f, oam = seen(e, LEAD, table, oam)
                if f and (not out or out[-1] != f):
                    out.append(f)
            if bytes(e.wram()[0x1706:0x1708]) != at:
                break
    return out


WANT = {'up': {'2', '3'}, 'down': {'0', '1'}, 'left': {'4', '5'}, 'right': {'4m', '5m'}}
rname = 'build/test/v3/pool/walk_steps.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rname, 'fe898c2580ff'], check=True)
if True:
    for cls in range(14):
        for st, name in ((0, ''), (0x20, ' toad'), (0x10, ' mini')):
            e = Retro(CORES['.sfc'], rname, 'build/test/v3')
            for f in range(1700):
                if f in (900, 1100, 1300):
                    e.press('start' if f < 1300 else 'a')
                if 1330 < f < 1500:
                    e.poke(0x1000, bytes([0x40 | 1, cls]))
                    e.poke(0x1003, bytes([st]))
                e.run()
            pr = status[(0x79 if st == 0x20 else 0x6B) + cls][0] if st else match[cls][1]
            table = frames(pr)
            res = {}
            for lap in range(2):
                for d in ('up', 'down', 'left', 'right'):
                    walk(e, table, [d])                          # (turning)
                    got = walk(e, table, [d] * 2)
                    res[d] = res.get(d, set()) | set(got)
                    if lap and name == '' and cls == 5:
                        e.frame_png('build/test/v3/pool/walk_%s.png' % d)
                e.press('x')                                     # the menu and back
                e.run(120)
                e.press('b')
                e.run(150)
            wrong = {d: sorted(res[d]) for d in res if not all(set(x.split()) & WANT[d] for x in res[d])
                     or not WANT[d] <= {y for x in res[d] for y in x.split()}}
            ok(not wrong, 'class %2d%s %s' % (cls, name, wrong or 'as Advance'))
            del e
print('-> ok' if not bad else '-> %d BAD' % bad)
