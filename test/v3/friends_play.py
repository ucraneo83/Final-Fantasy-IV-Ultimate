"""Zeromus beaten by the friends, as Advance allows, and the trials that come of it, by their own
doors: from the played story (grotto_play.py's last state) to the Hall of Prayers, they change
places with the party, the Lunar Whale to the moon, the Lunar Subterrane, Zeromus and the
ending (zemus_play.py), the cleared game loaded, the Lunar Ruins (ruins_play.py) down to
their hubs and through the doors (doors_play.py). In two games, five of a party each:
a: Cecil, Cid, Yang, Palom, Porom: the doors of Cid, Yang and the twins
b: Cecil, Cid, Yang, Porom, Edward: Edward's door
(Until 2026-12-31 these four trials were played only from a new game set down before them.)
Run from the repo root: python3 -I test/v3/friends_play.py a|b [from: party zemus ruins doors]
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')

ROM = 'rom/ff4u.sfc'
GAME = sys.argv[1]
PARTY = {'a': ((14, 0), (8, 1), (7, 3), (9, 4)), 'b': ((14, 0), (5, 1), (7, 3), (9, 4))}[GAME]
DOORS = {'a': 'cid,yang,palom', 'b': 'edward'}[GAME]
STEPS = [
    ('party', ['test/v3/friends_play.py', GAME, '--party']),
    ('zemus', ['test/v3/zemus_play.py', ROM]),
    ('ruins', ['test/v3/ruins_play.py', ROM, 'cleared', 'ruins1']),
    ('doors', ['test/v3/doors_play.py', ROM, 'ruins2']),
]


def to_the_moon():
    sys.argv[1:] = [ROM, 'grotto5']
    import trials_play as tp
    from walk import max_party
    p, e = tp.p, tp.e
    p.idle()
    tp.mysidia()
    for who, slot in PARTY:
        tp.swap(who, slot)
    max_party(e)
    want = {11, *(w for w, _ in PARTY)}
    p.need('the party: %s' % tp.party(), {w for w in tp.party()} == want)
    p.go(tp.HALL, [(6, 13)])                                 # out of the Hall and the town
    p.idle(20000)
    if p.w.pos()[0] == tp.HALL:                              # (the elder's word came first)
        p.go(tp.HALL, [(6, 13)])
        p.idle(9000)
    p.way((0x088, 11, 19), (0x016, 14, 12), (0x003, 16, 31))
    W = e.wram()
    if W[0x1704] == 0:
        p.aboard(5)
    p.fly(W[0x1725], W[0x1726])                              # (as bahamut_play.py)
    p.whale(2)
    p.fly(18, 20)
    p.leave(0x12F)
    p.idle(3000)
    p.need('on the moon: ' + p.where(), e.wram()[0x1700] == 2)
    p.save('zemus')
    p.done()


if '--party' in sys.argv:
    to_the_moon()
    sys.exit()
names = [s[0] for s in STEPS]
for name, cmd in STEPS[names.index(sys.argv[2]) if len(sys.argv) > 2 else 0:]:
    env = dict(os.environ, FF4_SAVES=GAME + '_', FF4_DOORS=DOORS)
    r = subprocess.run([sys.executable, '-I', '-u'] + cmd, env=env, capture_output=True, text=True)
    out = [q for q in r.stdout.splitlines() if 'Map_' not in q]
    print('== %s ==' % name, *out, *r.stderr.splitlines()[-12:], sep='\n', flush=True)
    if not any(q.startswith('-> ok') for q in out[-3:]) or r.returncode:
        sys.exit('-> BAD at %s' % name)
print('-> ok')
