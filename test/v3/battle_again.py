"""A second battle's text is whole: the same fight three times in a row; the
names, commands and monsters' names of the 2nd and 3rd are, pixel by pixel,
those of the 1st (2026-12-22, never shipped: the tiles of the first battle
were taken for still there, and the font loaded over them showed: kana).
  python3 -I test/v3/battle_again.py [rom]"""
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from play_lib import Player, OUT  # noqa: E402
import walk_steps_lib as ws  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
r = OUT + 'battle_again.sfc'
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, r, 'ec00ec00ec00ff'], check=True, stdout=subprocess.DEVNULL)
p = Player('again', r)
p.checks = False
e = p.e
for f in range(1400):
    if f in (900, 1100):
        e.press('start')
    if f == 1300:
        e.press('a')
    e.run()
shots, bad = [], 0
for n in range(3):
    for _ in range(4000):                                    # the fight is up, its menu open
        if p.fighting(e.wram()) and not p.treasure() and max(e.rgb()[2]) > 200:
            break
        e.run()
    e.run(420)
    a = ws.picture(e)
    e.frame_png(OUT + 'battle_again_%d.png' % n)
    shots.append((a[146:216, 10:150].copy(), a[146:216, 10:150].max() > 200))
    dark = 0
    for _ in range(3000):                                    # won, its treasure taken: the
        W = e.wram()                                         # screen goes dark for the next
        if max(e.rgb()[2]) < 9:
            dark += 1
            if dark == 8:
                break
        elif p.treasure():
            dark = 0
            e.press('a', 3)
            e.run(26)
        elif p.fighting(W):
            dark = 0
            p.w.help_battle(W)
            if not p.w.battler.tick():
                e.press('a', 3)
        e.run(4)
for n in (1, 2):
    d = int((shots[n][0] != shots[0][0]).any(-1).sum())
    good = d == 0 and shots[n][1]
    bad += not good
    print('%s battle %d: %d pixels of its names and commands unlike the first\'s' % ('ok  ' if good else 'BAD ', n + 1, d))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
