"""The achievements as the story and the optional places are played: the list opened
in saved states of the play scripts (nothing poked), what must be unlocked by then
and what must not. (achievements.py has each of them alone, by poked data.)
Run from the repo root, after bahamut_play.py: python3 -I test/v3/achieve_play.py [rom]
"""
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player  # noqa: E402

NAMES = [l.split('|')[0].strip() for l in open('tools/achievements.txt') if l.strip() and l[0] != '#']
N = {n: i for i, n in enumerate(NAMES)}
STORY = ('The Light Within', 'Welcome Back, Rydia', 'Prince of Eblan')
MOON = ('Fly Me to the Moon', 'The Last Lunarian')
QUESTS = ('Ghost of Baron', 'The King and Queen', 'Reforged')
NEVER = ('FINAL FANTASY IV Master', 'Light Over Darkness', 'Trial by Cave', 'Giant Slayer', 'Lunar Trials',
         'True Darkness')
# state, a landing (or None: on foot already), unlocked by then, not yet
AT = [('surface', (105, 216), STORY, MOON + QUESTS + NEVER + ('Mega Flare Survivor',)),
      ('grotto5', (105, 216), STORY + MOON + ('Four Fiends Fallen',) + QUESTS, NEVER + ('Mega Flare Survivor',)),
      ('baha3', None, STORY + MOON + ('Four Fiends Fallen', 'Mega Flare Survivor') + QUESTS, NEVER)]

p = Player('achieve', sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc')
e = p.e


def got():
    v = int.from_bytes(e.sram()[0x4746:0x474A], 'little')
    return {i for i in range(32) if v >> i & 1}


for tag, land, must, never in AT:
    if not p.load(tag):
        sys.exit('run test/v3/bahamut_play.py first')
    p.idle()
    if land:
        p.fly(*land)
    before = got()
    e.press('x', 4)
    e.run(90)
    for _ in range(7):
        e.press('down', 4)
        e.run(14)
    e.press('a', 4)
    e.run(60)
    e.frame_png('build/test/v3/pool/achieve_play_%s.png' % tag)
    now = got()
    print('%s: on the way %s; by the list too: %s' % (
        tag, ', '.join(NAMES[i] for i in sorted(before)), ', '.join(NAMES[i] for i in sorted(now - before))), flush=True)
    for n in must:
        if N[n] not in now:
            p.note('achievement', (tag, n), '%s: "%s" is still locked' % (tag, n))
    for n in never:
        if N[n] in now:
            p.note('achievement', (tag, n), '%s: "%s" is unlocked already' % (tag, n))
    for i in before - now:
        p.note('achievement', (tag, i), '%s: "%s" was lost' % (tag, NAMES[i]))
p.done()
sys.exit(bool(p.found))
