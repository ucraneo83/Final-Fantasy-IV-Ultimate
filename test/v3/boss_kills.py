"""The kills the achievements ask for are counted when the monster falls in a
real battle (ex/bestiary9.asm KillCount9): each boss's own formation, fought
by a strong party.
  python3 -I test/v3/boss_kills.py [rom]"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')

A = [a for a in sys.argv[1:] if a != '-one']
OUT = 'build/test/v3/pool/bosskill_'


def one(rom, mon, form):
    from play_lib import Player
    r = OUT + '%d.sfc' % mon
    # (the battle's high bit is the map's: $1701; 512 up: special $f0 before)
    cmd = ('fe00101c00' if form < 256 else 'fe290e1080' if form < 512 else 'fe00101c00fdf0') + 'ec%02xff' % (form & 255)
    subprocess.run(['python3', '-I', 'test/patch_event.py', rom, r, cmd], check=True, stdout=subprocess.DEVNULL)
    p = Player('bosskill', r)
    p.checks = False
    e, off = p.e, 0x4400 + 2 * mon if mon < 256 else 0x4710 + 2 * (mon - 256)
    for f in range(1500):
        if f in (900, 1100):
            e.press('start')
        if f == 1300:
            e.press('a')
        e.run()
    types = set()
    for n in range(2600):
        W = e.wram()
        if e.sram()[off]:
            print('GOT ok', n, sorted(types))
            return
        if p.fighting(W):
            types |= {W[0x358B + k] for k in range(3)}
            p.w.help_battle(W)
            for m in range(5, 13):                           # (over 65535 HP: bits 16-23)
                if W[0x2071 + 128 * m]:
                    e.poke(0x2071 + 128 * m, b'\0')
            if not p.w.battler.tick():
                e.press('a', 3)
        elif n % 8 == 0:
            e.press('a', 3)
        e.run(3)
    e.frame_png(OUT + '%d.png' % mon)
    print('GOT no kill counted', n, sorted(types))


if '-one' in sys.argv:
    one(A[0], int(A[1]), int(A[2]))
    sys.exit()
ROM = A[0] if A else 'rom/ff4u.sfc'
src = open('build/u/achieve9.asm').read()
want = []
for m in re.finditer(r'ACH_K_KILLS,\.loword\((\w+)\) +; (.+)', src):
    for o in [int(x, 16) for x in re.findall(r'\$([0-9a-f]{4})', re.search(m[1] + r': \.word ([^\n]+)', src)[1])]:
        if o != 0xFFFF:
            want.append((m[2], (o - 0x400) // 2 if o < 0x710 else (o - 0x710) // 2 + 256))
b = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})\b', open('battle/data/battle_prop_jp.asm').read()))
b9 = open('build/u/battle9.asm').read()
hi9, b9 = (bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})\b', re.search(n + r':[^\n]*\n((?:\s+\.byte[^\n]*\n)+)', b9)[1]))
           for n in ('BattleHi9', 'BattleProp9'))


def has(f, mon, hi):
    """formation record f holds monster mon (hi: bit 8 of the types)"""
    return any((f[1 + t] | (hi >> t & 1) << 8) == mon and f[4] >> (6 - 2 * t) & 3 for t in range(3))


jobs = []
for name, mon in want:
    snes = mon if mon < 224 else mon - 224 + 256
    c = [k for k in range(len(b) // 8) if has(b[8 * k:8 * k + 8], snes, 0)]
    c += [512 + k for k in range(len(b9) // 8) if has(b9[8 * k:8 * k + 8], snes, hi9[512 + k])]
    jobs += [(name, mon, f) for f in (c[-1:] if mon != 187 else c[1:])]        # (187's first: the duel Edge loses)
bad = 0
with ThreadPoolExecutor(int(os.environ.get('FF4_JOBS', 4))) as ex:
    R = ex.map(lambda j: subprocess.run(['python3', '-I', __file__, ROM, str(j[1]), str(j[2]), '-one'],
                                             capture_output=True, text=True), jobs)
    for (name, mon, form), r in zip(jobs, R):
        L = [q[4:] for q in r.stdout.splitlines() if q.startswith('GOT ')]
        good = bool(L) and L[0].startswith('ok')
        bad += not good
        print('%s %s: monster %d, battle $%03x: %s' % ('ok  ' if good else 'BAD ', name, mon, form, L[0] if L else r.stderr[-200:]), flush=True)
bad += len({m for _, m, _ in jobs}) != len({m for _, m in want})
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
