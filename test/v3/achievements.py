"""The achievements (ex/achieve9.asm, tools/achievements.txt): for each, a game
one step short of it (the list opened: still locked), then with it (that one
and no other unlocked); all of them: the first too, 27/27 on the list; what
passes (a place, gil) is caught on the way, without opening a menu, and stays;
a save of an older ROM starts with what it has already earned.
  python3 -I test/v3/achievements.py [rom]"""
import ctypes as C
import re
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
from retro import Retro, CORES  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/achieve'
subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, OUT + '.sfc', 'fe2a080a00ff'], check=True, stdout=subprocess.DEVNULL)
e = Retro(CORES['.sfc'], OUT + '.sfc', 'build/test/v3')
for f in range(1760):
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
e.save_state(OUT + '.state')
src = open('build/u/achieve9.asm').read()
CHECK = re.findall(r'\.word ACH_K_(\w+),(\S+) +; (.+)', src)
ARG = {m[1]: [int(x, 16) for x in re.findall(r'\$([0-9a-f]+)', m[2])] for m in
       re.finditer(r'(AchArg9_\d+):((?: \.word [^\n]+)?(?:\s+\.byte [^\n]+)?)', src)}
LAST = int(re.search(r'ACH_TREASURE_LAST = \$(\w+)', src)[1], 16)
EXT, bad = 0x4000, 0


def sram(at, data):
    C.memmove(e.lib.retro_get_memory_data(0) + at, bytes(data), len(data))


def got():
    b = e.sram()[EXT + 0x746:EXT + 0x74A]
    v = int.from_bytes(b, 'little')
    return {i for i in range(32) if v >> i & 1}


def fresh():
    e.load_state(OUT + '.state')
    sram(EXT + 0x746, bytes(7))                     # (as an older ROM's save)
    e.run(2)


def tap(k, n=1, w=14):
    for _ in range(n):
        e.press(k, 4)
        e.run(w)


def look():
    """open the list"""
    e.press('x')
    e.run(80)
    tap('down', 7)
    tap('a', 1, 50)
    return got()


def switches(v, on):
    W = e.wram()
    for s in v:
        a = 0x1280 + s // 8
        b = e.wram()[a]
        e.poke(a, bytes([b | 1 << (s & 7) if on else b & ~(1 << (s & 7))]))


def give(i, full):
    """the state of achievement i, or one step short of it"""
    k, a, _ = CHECK[i]
    v = ARG.get(a[8:-1]) if a.startswith('.loword') else None
    if k == 'CLASS':
        e.poke(0x1001, bytes([int(a) if full else int(a) - 1 if int(a) != 13 else 8]))
        if not full and int(a) - 1 in (9, 11, 12):          # (another achievement's class)
            e.poke(0x1001, bytes([3]))
    elif k == 'WORLD':
        e.poke(0x1700, bytes([2 if full else 1]))
    elif k == 'MAP':
        e.poke(0x1701, bytes([1 if full else 0, 0x29]))
    elif k == 'KILLS':
        off = [x for x in v if x != 0xFFFF]
        for o in off if full else off[:-1]:
            sram(EXT + o, b'\1\0')
    elif k in ('SWITCHES', 'ANYSWITCH'):
        s = v[:-1]
        switches(s, False)
        if k == 'SWITCHES':
            switches(s if full else s[:-1], True)
        elif full:
            switches(s[-1:], True)
    elif k == 'SPELLS':
        n = [x for x in v[1:-1]]
        e.poke(v[0], bytes((n if full else n[1:] + [0])[:24]))
    elif k == 'ITEM':
        e.poke(0x1440, bytes([int(a.strip('$'), 16), 1 if full else 0x81]))      # (short of it: id $11b)
    elif k == 'TREASURES':
        n = int(a) - (not full)
        bits = list(range(256)) + [256 + x for x in range(LAST + 1)]
        z = bytearray(64)
        for x in bits[:n]:
            z[x // 8] |= 1 << (x & 7)
        z[(256 + LAST) // 8 + 1:] = b'\xff' * (63 - (256 + LAST) // 8)            # (the new places' do not count)
        e.poke(0x12A0, bytes(z))
    elif k == 'GIL':
        e.poke(0x16A0, (1000000 - (not full)).to_bytes(3, 'little'))
    elif k == 'BESTIARY':
        lst = open('build/u/bestiary9.asm').read()
        ids = [int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{4})', re.search(r'Best9Mon:\n((?:\s+\.word[^\n]*\n)+)', lst)[1])]
        for m in ids[:int(a) - (not full)]:
            q = m if m < 256 else m - 256 + 224
            sram(EXT + (0x400 + 2 * q if q < 256 else 0x710 + 2 * (q - 256)), b'\1\0')
    elif k == 'LEVEL':
        e.poke(0x1002, bytes([int(a) - (not full)]))
    elif k == 'EVENT':
        if full:
            sram(EXT + 0x74A, b'\xa1\1')


def verdict(good, text):
    global bad
    bad += not good
    print('%s %s' % ('ok  ' if good else 'BAD ', text), flush=True)


for i, (k, a, name) in enumerate(CHECK):
    if k == 'NONE':
        continue
    r = []
    for full in (False, True):
        fresh()
        give(i, full)
        if k == 'WORLD':                            # (looked for one frame in 16: the next one)
            e.poke(0x67A, b'\x0f')
        if k in ('WORLD', 'MAP'):                   # (a place: looked at on the way; the state is only
            e.run(3)                                # poked, not a real place: no menu there)
            r.append(got())
        else:
            r.append(look())
    want = {i}
    extra = {j for j, c in enumerate(CHECK) if c[0] == 'KILLS'} if k == 'BESTIARY' else set()
    verdict(i not in r[0] and not r[0] - extra and i in r[1] and not r[1] - want - extra,
            '%2d %s: short of it %s, with it %s' % (i, name, sorted(r[0]) or 'none', sorted(r[1])))
# all but one, then all
for left in (True, False):
    fresh()
    n = len(CHECK)
    sram(EXT + 0x746, (((1 << n) - 2) & ~(1 << 9 if left else 0)).to_bytes(4, 'little') + b'\xa1\0\0')
    g = look()
    verdict((0 in g) != left and len(g) == (n - 2 if left else n), '%s: the first %s' % (
        'all but one' if left else 'all the others', 'locked' if left else 'unlocked'))
e.frame_png(OUT + '_all.png')
W = e.wram()
digits = [W[0xB600 + 64 + 2 * c] for c in range(24, 29)]
verdict(digits[:2] == [0x82, 0x87] == digits[3:], 'the list says 27/27 (%s)' % [hex(d) for d in digits])
# on the way: gil held, then spent, no menu
fresh()
g = [i for i, c in enumerate(CHECK) if c[0] == 'GIL'][0]
e.poke(0x16A0, (1000000).to_bytes(3, 'little'))
e.run(60)
e.poke(0x16A0, bytes(3))
e.run(20)
verdict(got() == {g}, 'a million gil, spent later: %s' % sorted(got()))
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
