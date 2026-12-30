"""The scripts of the 224 original monsters, Advance's beside ours, by what they do.

Reads Advance's scripts (tools/gba_ai.py) and those this build gives the monsters: the
SNES's own, or the ones in build/u/monster9.asm + ai9.asm (gba_ai.originals). Every
target is spelled out, pictures and the way a message is shown are left out. What still
differs has to be in KNOWN, with the reason.
Run from the repo root: python3 -I test/rules/ai_scripts.py [-v] [monster ...]
"""
import re
import sys
sys.path[:0] = ['tools']
import gba_ai as G  # noqa: E402
from gba_data import rip_records  # noqa: E402

rom = open('vanilla_gba/ff4a.gba', 'rb').read()
G.load(rom)


def rec(f, label):
    return [bytes(x) for x in rip_records('battle/data/' + f, label)]


PROP, SCR = rec('monster_prop_jp.asm', 'MonsterProp'), rec('ai_script_jp.asm', 'AIScript')
ACTS = (rec('ai_action1_jp.asm', 'AIAction1'), rec('ai_action2_jp.asm', 'AIAction2'))
AP = rec('attack_prop_jp.asm', 'AttackProp')
SLEEPS = '00170220'             # asleep: does nothing (Advance has it for everybody)

# commands on oneself, or the battle's own: the target says nothing
INNER = {0x82, 0x83, 0x8C, 0x8D, 0x8F, 0xA9, 0xAA, 0xAB, 0xAC, 0xAD, 0xAE, 0xB0, 0xB1, 0xB3, 0xB8, 0xBB, 0xBC}
KNOWN = {
    29: 'battle $F7 has none of them',
    71: 'white magic without a target: Advance casts it on a hero, a slip',
    144: 'the same (Haste)', 148: 'the same', 173: 'the same',
    83: 'in no battle', 214: 'in no battle', 223: 'in no battle',
    84: 'answers ice with nothing: no answer',
    114: 'asleep: written twice',
    152: "Advance: Restore for ever once his Reflect is gone, a slip; his power stays up",
    160: 'the order of two equal answers',
    176: 'the order of answers that cannot meet',
    # story battles: the same course, with Advance's own commands for scenes, thresholds and counts
    123: 'scene', 162: 'scene', 164: 'scene', 170: 'scene', 171: 'scene',
    177: 'scene', 180: 'scene', 181: 'scene', 182: 'scene', 184: 'scene', 185: 'scene', 186: 'scene',
    189: 'an entry nothing leads to', 190: 'an answer nothing leads to',
    191: '16 steps, 16 blows, then it crushes: counted here, written out there',
    193: 'scene', 194: 'scene', 196: 'scene', 199: 'scene', 200: 'scene', 201: 'scene', 202: 'scene',
    204: 'scene', 205: 'scene', 206: 'scene', 216: 'scene', 217: 'scene',
    220: 'scene',
    183: 'type 1 (Dr. Lugae) is the only other one',
    187: 'the five of the party named one by one; 1000 HP is in the table twice; the story battle: any magic',
}


def tables():
    """this build's own scripts for original monsters: {id: (main, reaction)}"""
    def rows(text, label):
        out = []
        for ln in text[text.index(label + ':') + len(label) + 1:].split('\n')[1:]:
            m = re.match(r'\s+\.byte\s+([^;]*)', ln)
            if not m:
                if ln.strip():
                    break
                continue
            out.append(bytes(int(v.strip().lstrip('$'), 16 if '$' in v else 10) for v in m[1].split(',')))
        return out
    try:
        mon = open('build/u/monster9.asm').read()
        index = b''.join(rows(mon, 'MonsterAiO9'))
    except (OSError, ValueError):
        return {}
    props = rows(mon, 'MonsterPropA9')
    ai = open('build/u/ai9.asm').read()
    scr, cset, cond, act = (rows(ai, k) for k in ('AIScript9', 'AICondScript9', 'AICond9', 'AIAction9'))
    out = {}
    for m, k in enumerate(index):
        if k:
            p = props[k - 1]
            assert p[:8] == PROP[m][:8], m
            out[m] = entries(p, scr, lambda s: [cond[c] for c in cset[s][:-1]] if s else [], act)
    return out


def entries(p, scr, conds, act):
    ks, q = [p[8]], 10
    for bit, n in ((0x80, 3), (0x40, 3), (0x20, 1), (0x10, 1), (0x08, 1), (0x04, 1)):
        if p[9] & bit:
            if bit == 4:
                ks.append(p[q])
            q += n
    out = []
    for k in ks:
        s = scr[k]
        out.append([(conds(s[i]), act[s[i + 1]]) for i in range(0, len(s) - 1, 2)])
    return (out + [[]])[:2]


def target(a, ours):
    """who attack a goes to when the script names nobody"""
    if a == 0xC0:
        return 'hero'
    if ours:
        f = AP[a if a < 0x31 or a >= 0x5F else a - 0x30][0]
        foe = f & 0x80
        if a < 0x31:
            return 'hero' if foe else 'monster'
        if a < 0x5F or f & 0x40:
            return 'heroes' if foe else 'monsters'
        return 'self' if not f & 0xE0 else 'hero' if foe else 'monster'
    return {16: 'others', 8: 'heroes', 2: 'monsters', 32: 'self'}.get(rom[0xE64F4 + 16 * a + 12], 'hero')


NAMES = {0x16: 'self', 0x24: 'monster', 0x18: 'others', 0x28: 'heroes', 0x17: 'monsters', 0x29: 'dead',
         0x19: 'type1', 0x1A: 'type2', 0x1B: 'type3', 0x22: 'anybody', 0x23: 'anybody else', 0x25: 'another'}


def turns(b, ours):
    out, cur, t, i = [], [], None, 0
    b = b.rstrip(b'\xff')
    while i < len(b):
        c = b[i]
        i += 1
        if c == 0xFE:
            out.append(cur)
            cur, t = [], None
        elif c == 0xFB:
            t = None
        elif c in (0xFD, 0xFC, 0xE1):
            pass
        elif 0xE8 <= c <= 0xF9:
            v = b[i]
            i += 1
            if c == 0xF9:
                t = NAMES.get(v, '%02x' % v)
            elif c in (0xF1, 0xF2):
                cur.append('says %02x' % v)
            elif c == 0xEE or 0xF4 <= c <= 0xF8:
                cur.append('%02x %02x' % (c, v))
        elif c <= 0xC0:
            a = c - 0x30 if ours and 0x31 <= c < 0x5F else c        # ($31-$5E: magic $01-$2E on all)
            cur.append('%02x' % a + ('' if a in INNER else '>' + (t or target(c, ours))))
        else:
            cur.append('%02x' % c)
    out = [sorted(x) for x in out + [cur]]
    for n in range(1, len(out)):
        if len(out) % n == 0 and out == out[:n] * (len(out) // n):
            return out[:n]
    return out


def plain(ent, ours):
    out = []
    for cs, a in ent:
        k = sorted(c.hex() if isinstance(c, bytes) else c for c in cs if c != b'\xff' * 4)
        t = turns(a, ours)
        if k == [SLEEPS] and t == [[]]:
            continue
        out.append((k, t))
        if not k:
            break
    return out


def text(e):
    return '%-34s %s' % (' & '.join(e[0]) or 'always', ' | '.join(', '.join(t) or '-' for t in e[1]))


def main():
    only = [int(a) for a in sys.argv[1:] if a.isdigit()]
    own, bad, equal = tables(), 0, 0
    used = set()
    for m in only or range(224):
        gm, gr, notes = G.convert(m)
        gba = [plain(gm, False), plain(gr, False)]
        best = None
        for acts in ACTS if m not in own else (None,):
            try:
                e = own[m] if acts is None else entries(
                    PROP[m], SCR, lambda s: [G.COND[c] for c in G.CONDSCR[s]] if s else [], acts)
            except IndexError:
                continue
            e = [plain(x, True) for x in e]
            n = sum(len([y for y in a if y not in b]) + len([y for y in b if y not in a]) + (a != b)
                    for a, b in zip(e, gba))
            if best is None or n < best[0]:
                best = (n, e)
        # (a test Advance makes that the SNES has no words for: the Evil Doll's, for one monster of two)
        if best[0] == 0 or m == 100 and m in own:
            equal += 1
            continue
        if m in KNOWN and not only:
            used.add(m)
            if '-v' in sys.argv:
                print('known %3d: %s' % (m, KNOWN[m]))
            continue
        bad += m not in KNOWN
        print('%s %d%s' % ('known' if m in KNOWN else 'BAD', m, ' (own script)' if m in own else ''))
        for what, a, b in zip(('turn', 'answer'), best[1], gba):
            for who, x, y in (('ours', a, b), ('Advance', b, a)):
                for e in x:
                    if e not in y:
                        print('   %-6s %-7s %s' % (what, who, text(e)))
    if not only:
        for m in sorted(set(KNOWN) - used):
            print('note: %d is equal by now' % m)
        print('ai_scripts: %d equal (%d with a script of their own), %d known, %d bad' % (equal, len(own), len(used), bad))
    print('->', '%d BAD' % bad if bad else 'ok')
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
