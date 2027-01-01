"""Fights nobody helps: a party at level 99 with its gear (set before the fight) goes through the battle's own menus
(test/battle.py), and nothing is written while it lasts: the monsters have all their HP, act by their whole scripts,
can hurt, kill and be fled from. Every other played test keeps the party up and the monsters at 1 HP (found open by
the final audit of 2026-12-31). A fight passes when it is WON, by the game's own word ($1803) and with monsters
slain: one not won with weak arms is fought again with the best, and one not won then is a fault, unless its reason
stands in ENDS (until 2027-01-01 lost, fled and endless ones passed: found by the audit of w78).

  python3 -I test/v3/fair_fights.py bosses [i/n]     each boss with a party just strong enough for a long fight,
                                                     so that its later phases come: won, and a number of turns
  python3 -I test/v3/fair_fights.py all [i/n]        every formation once, the SNES's with weak arms
  python3 -I test/v3/fair_fights.py 1b7:3 2d8 ..     these (hexadecimal; :n: n times weaker)
Run from the repo root; -j N: N at once.
"""
import os
import subprocess
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
import gba_data as gd  # noqa: E402
import gba_monsters as gm  # noqa: E402
import walk  # noqa: E402
from battle import Battler, BLACK, FLARE  # noqa: E402
from retro import Retro, CORES, pool  # noqa: E402

G = open('vanilla_gba/ff4a.gba', 'rb').read()
REC = gd.rip_records('battle/data/battle_prop_jp.asm', 'BattleProp')
BOSSES = {*gm.BOSSES, *gm.REDRAWN, *gm.ALONE, *range(260, 270)}


def solo():
    """the battles of one alone: without him (or her) in the party nothing begins (field/event.asm)"""
    import re
    t = open('field/event.asm').read()
    t = t[t.index('\nSoloBattleTbl:'):]
    n = []
    for line in t.splitlines()[2:]:
        if '.word' not in line and '.byte' not in line:
            if n:
                break
            continue
        n += [int(v, 16) for v in re.findall(r'\$([0-9a-f]{4})\b', line)] if '.word' in line else []
    return n


# only the story can begin or end these, and its tests play them: one alone; Zeromus's shade (the Crystal has to be
# used on it); Edward's ghosts (his song)
STORY = {*solo(), 0x1B4, 725, 726}
# not won and right so: battle -> (how it ends, why)
PHOENIX, ELIXIR = 0xD4, 0xD3                                # (item numbers)
ENDS = {0x2D8: ('lost', 'Zeromus EG, 200000 HP, the hardest of all: this player brings her to 44000 at best, without the '
                        "Ruins' own weapons; ruins_play beats her, with help, and sees her end"),
        0x2CC: ('all-gone', 'the Golden Toad: a blow takes 1 of his 7777, and after some turns he hops away by himself'),
        0x17A: ('over', 'his own script ends it, on Advance too: three lines, then command $ae'),
        0x0E6: ('over', 'the Dark Elf without the harp: his script lays the party low and ends it'),
        0x0EC: ('over', "Edge's parents take their leave: their script ends it")}


def crystal(e):
    """Cecil's turn: Items, the Crystal (the bag's first), on Zeromus"""
    for _ in range(5):                                       # (the cursor may be anywhere)
        if e.wram()[0x60] == 3:
            break
        e.press('down', 3)
        e.run(30)
    e.press('a', 3)
    e.run(30)
    for _ in range(60):                                      # ($63: the list's cursor)
        W = e.wram()
        if W[0x1823] != 5 or not W[0x63]:
            break
        e.press('up' if W[0x63] > 1 else 'left', 3)
        e.run(30)
    for _ in range(3):
        e.press('a', 3)
        e.run(30)


LOOK = True                                                 # (the old monsters' pictures, as they stand there)


def monsters(n):
    if n < 512:                                              # (the SNES's own: some of Advance's numbers are others)
        return [m for m in REC[n][1:4] if m != 0xFF]
    try:
        return [q[1] for q in gd.gba_formation(G, n)]
    except Exception:
        return []


def word(W, a):
    return W[a] | W[a + 1] << 8


def strength(e, weak):
    """the party before the fight: everything at its best, but the arm: 1/weak of it"""
    walk.max_party(e)
    if weak > 1:
        W = e.wram()
        for k in range(5):
            b = 0x1000 + 64 * k
            if W[b] & 0x1F:
                e.poke(b + 15, bytes((max(1, 99 // weak),)))
                e.poke(b + 20, bytes((max(1, 99 // weak),)))
                if weak >= 4:
                    e.poke(b + 0x33, bytes(4))               # (bare hands)


def pictures(n):
    """Advance's pictures of all this battle's old monsters, in every form"""
    import monster_art as ma
    out = []
    for m in set(monsters(n)):
        if m >= 0xE0 or ma.kept(m):
            return []
        out += [(hex(m), i, ma.picture(i)) for i in (ma.forms(m).values() if m in BOSSES else [m])]
    if 0xA4 in monsters(n):                                  # (Mombomb begins as the bomb, its set's own picture)
        out.append(('0xa4', 164, ma.picture(164)))
    return out


def fight(job):
    # (the last fight on the moon: he goes by the place, and elsewhere his scene never lets the party act)
    n, weak, tries = (*job, 0)[:3]                           # (tries: the fight begins a little later, and goes another way)
    rom = 'build/test/v3/pool/fair_%d.sfc' % os.getpid()
    ev = 'e70be801fdbde714e710e711e712' + ('fec08c0b00' if n < 256 or n > 511 else 'fe720f1080' if n == 0x1B7 else 'fe290e1080') + \
        ('fdf0' if n > 511 else '') + 'ec%02xff' % (n & 255)
    subprocess.run([sys.executable, '-I', 'test/patch_event.py', 'rom/ff4u.sfc', rom, ev], check=True, stdout=subprocess.DEVNULL)
    e = Retro(CORES['.sfc'], rom, 'build/test/v3')
    os.remove(rom)
    for f in range(2400):
        if f in (700, 800, 900 + 7 * tries):
            e.press('start' if f < 900 else 'a', 3)
        e.run()
        W = e.wram()
        if f > 880 and f % 4 == 0:
            strength(e, weak)
            e.poke(0x1037, bytes(3))
            if n == 0x2D8:
                e.poke(0x1440, bytes((PHOENIX, 99, ELIXIR, 99)))
            if n == 0x1B7:
                e.poke(0x1440, bytes((0xC8, 1)))             # (the Crystal: without it nobody can hurt him)
        if f > 950 and word(W, 0x1800) == n and word(W, 0x2007):
            break
    else:
        return n, weak, 'never', 0, 0, ''
    e.poke(0x1803, bytes(1))                                 # (battle.asm EndBattle: how it ended)
    slain = 0
    floor = bytes(e.wram()[0x210:0x2C0])                     # (below the stack's usual depth; $0200: the nmi's jump)
    pics, wrong, seen = pictures(n) if LOOK else [], 0, set()
    b = Battler(e)
    b.heal_all = b.revive = True
    if n == 0x2CC:
        b.plan['mage'] = (BLACK, FLARE)
    if n == 0x2D8:                                           # (Zeromus EG, 200000 and more: a mage's best)
        b.plan['mage'] = (BLACK, FLARE)
        b.low, b.phoenix = 0.7, (11, 17, 18, 20)             # (Rosa heals early; the others have the bag)
    acts, last, still, was, t, turns, low = set(), None, 0, None, 0, 0, 0
    end = 'endless'
    while t < (200000 if n == 0x2D8 else 90000):
        W = e.wram()
        if n == 0x1B7 and not W[0x2307] | W[0x2308] and b.active(W) and W[0x1823] in (1, 5) and \
                (W[0x1823] == 5 or W[0x1000 + 64 * W[0x1822]] & 0x3F in (1, 9, 11)):
            if W[0x1823] == 5:
                e.press('b', 3)
                e.run(30)
            else:
                crystal(e)
        elif not b.tick():
            if t % 48 == 0 and not any(word(W, 0x2007 + 128 * s) for s in range(5, 13)) or W[0x1823] > 0x10 and t % 40 == 0:
                e.press('a', 2)                              # (what was won, or a speech: page after page)
            e.run(4)
        t += 4                                               # (a press: 8; a limit, no clock)
        W = e.wram()
        slain = max(slain, sum(W[0x3585 + j] for j in range(3)) if W[0x29CD] < 9 else 0)
        if W[0x6D5] and not W[0x6B1] and t > 300:
            end = 'back'
            break
        up = [word(W, 0x2007 + 128 * s) for s in range(5) if word(W, 0x2009 + 128 * s)]
        low += not any(up)
        if low > 700:                                        # (all down, and long enough for the title)
            end = 'lost'
            break
        now = bytes(W[0x2000:0x2700]) + bytes(W[0x300:0x500])
        still = still + 1 if now == was else 0
        was = now
        if still > (2600 if W[0xF409] == 0xFF else 900):
            end = 'STANDS STILL'
            break
        if pics and t % 240 == 0 and t > 600 and not W[0x7613 + 160] and not W[0x34C2] and not W[0xF487] and W[0xF409] != 0xFF and not W[0xF411] and \
                any(word(W, 0x2007 + 128 * s) for s in range(5, 13)):
            import monster_art as ma
            f = ma.field(e)[:, ::-1 if W[0x6CC0] else 1]                                  # (one of the forms, whole, at rest; $f411: the
                                                             # Demon Wall, still partly outside the picture)
            part, who, i = max((ma.best(f, p)[0], m, i) for m, i, p in pics)
            seen.add((who, i))
            wrong = wrong + 1 if part < 0.9 else 0
            if wrong >= 6:
                end = 'NOT HIS PICTURE (%.2f of %s)' % (part, (who, i))
                break
        if W[0x34C2] & 0x80:
            a = (W[0x34C3] & 7, bytes(W[0x33C2:0x33C6]))
            if a != last:
                turns += 1
                acts.add(a[1])
                last = a
        else:
            last = None
    W = e.wram()
    note = ''
    deep = next((0x210 + i for i, (a, c) in enumerate(zip(floor, bytes(W[0x210:0x2C0]))) if a != c), 0x2C0)
    if end == 'back':
        e.run(120)
        W = e.wram()
        w, h, d = e.rgb()
        if max(d) < 60:
            note = 'BLACK'
        how = W[0x1803]
        end = 'won' if how & 0x20 else 'fled' if how & 0x40 else 'over' if how & 4 else 'lost' if how else 'over ($1803 = 0)'
        if end == 'won' and not slain:
            end = 'all-gone'                                 # (none was slain: they left, or blew up)
    elif end == 'lost':
        for f in range(1500):
            e.run()
        w, h, d = e.rgb()
        if max(d) < 60:
            note = 'BLACK'
    if pics and end in ('won', 'over', 'lost'):
        note2 = ' pictures ' + ' '.join(str(i) for _, i in sorted(seen))
    else:
        note2 = ''
    # (usual: $275-$280. One nmi more, in a picture that takes too long, is the SNES game's own way: it finds the
    # marks and goes, 26 bytes. w50 to w78: a dozen, each within the last; then a crash)
    if deep < 0x24C:
        note += ' THE STACK DOWN TO $%03x' % deep
    if os.environ.get('FF4_DEEP'):
        note2 += ' [stack $%03x]' % deep
    return n, weak, end + note2, turns, len(acts), note


def main():
    A = sys.argv[1:]
    jobs = 1
    if '-j' in A:
        i = A.index('-j')
        jobs = int(A[i + 1])
        del A[i:i + 2]
    part = next((a for a in A if '/' in a), '1/1')
    i, of = (int(v) for v in part.split('/'))
    A = [a for a in A if '/' not in a]
    real = [n for n in range(751) if monsters(n) and n not in STORY]
    boss = [n for n in real if any(m in BOSSES for m in monsters(n))]
    if A == ['bosses']:
        todo = [(n, 1) for n in boss]
    elif A == ['all']:
        todo = [(n, 4 if n < 512 else 1) for n in real]      # (weak arms, or the old monsters never get a turn)
    elif A == ['list']:
        print(len(real), 'formations; bosses:', ' '.join('%x' % n for n in boss))
        return 0
    else:
        todo = [(int(a.split(':')[0], 16), int((a + ':1').split(':')[1])) for a in A]
    todo, bad, count, beaten, tried = todo[i - 1::of], [], {}, set(), {}
    with pool(jobs) as ex:
        while todo:
            again = []
            for n, weak, end, turns, acts, note in ex.imap(fight, todo):
                if A == ['bosses'] and end.split()[0] == 'won' and not note and turns < 12 and weak < 64:
                    beaten |= {n} if weak == 1 else set()
                    again.append((n, weak * (2 if weak < 4 else 4)))              # (over too soon: a weaker party)
                    continue
                word1 = end.split()[0]
                if word1 == 'won' and weak == 1:
                    beaten.add(n)
                if word1 in ('lost', 'endless', 'fled', 'over', 'all-gone') and weak > 1 and n not in beaten and not note:
                    print('     $%03x %s with arms 1/%d after %d turns: again with the best' % (n, word1, weak, turns), flush=True)
                    again.append((n, 1))
                    continue
                if word1 == 'lost' and not note and n not in beaten and n not in ENDS and tried.get(n, 0) < 3:
                    tried[n] = tried.get(n, 0) + 1           # (as one does who loads his game again)
                    print('     $%03x lost after %d turns: once more' % (n, turns), flush=True)
                    again.append((n, weak, tried[n]))
                    continue
                why = ENDS.get(n, ('', ''))
                ok = (word1 == 'won' or word1 == why[0] or n in beaten and word1 in ('lost', 'endless')) and not note
                if ok and word1 != 'won':
                    note2 = why[1] if word1 == why[0] else 'won before with the best arms'
                    end += ' (%s)' % note2
                count[word1] = count.get(word1, 0) + 1
                print('%s $%03x %s: %s%s, %d turns of theirs, %d different%s' % ('ok  ' if ok else 'BAD ', n, '%s' % [hex(m)[2:] for m in sorted(set(monsters(n)))],
                      end, ' ' + note if note else '', turns, acts, ', arm 1/%d' % weak if weak > 1 else ''), flush=True)
                if not ok:
                    bad.append(hex(n))
            todo = again
    print('%d fights nobody helped: %s, wrong: %s -> %s' % (sum(count.values()), count, bad, 'FAIL' if bad else 'ok'))
    return bool(bad)


if __name__ == '__main__':
    sys.exit(main())
