"""The signs over the figures in frames that take too long (w75's first ROM, 961562B6, 2026-12-31:
SignShow9 came after the nmi had said that it was done; the next one changed its counter, and it
wrote sprites on through $0438-$1974: a fight stood still, a party, a vehicle or a bag was another).
Cecil, Palom and Porom, blind and cursed, cure everybody and fight on: $0700-$07ff, which no
battle uses, stays as it was, the sprites after the last sign's are nobody's, the battle goes on.
Run from the repo root: python3 -I test/v3/signs_busy.py [rom [frames]]
"""
import os
import subprocess
import sys

sys.path[:0] = ['test', 'test/v3', 'tools']
from battle import BLACK, CURAJA, THUNDAGA, WHITE, ALL, Battler  # noqa: E402
from retro import CORES, Retro  # noqa: E402
from walk import max_party  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
N = int(sys.argv[2]) if len(sys.argv) > 2 else 24000
rom = 'build/test/v3/pool/busy_%d.sfc' % os.getpid()
STATE = rom[:-4] + '.state'
subprocess.run([sys.executable, '-I', 'test/patch_event.py', ROM, rom, 'e70be801e708e709fe00101c00ec08ff'], check=True)
e = Retro(CORES['.sfc'], rom, 'build/test/v3')
os.remove(rom)
bad = []
n = acts = still = 0
last = None


def watch():
    global n, still, last
    real(1)
    n += 1
    W = e.wram()
    if not W[0x1800] and not W[0x1801] or bad:
        return
    k = bytes(W[0x700:0x800])
    if watch.free is None:
        watch.free = k
    if k != watch.free:
        bad.append('frame %d: written past the sprites, $0700 is %s' % (n, k[:16].hex(' ')))
    now = bytes(W[0x2000:0x2700]) + bytes(W[0x300:0x500])
    still = still + 1 if now == last else 0
    last = now
    if still == 600:
        bad.append('frame %d: the battle stands still' % n)


def over(W):
    """all monsters gone"""
    return not any(W[0x2007 + 128 * m] | W[0x2008 + 128 * m] for m in range(5, 13))


watch.free = None
real = e.run
for f in range(1500):
    if f == 1400:
        max_party(e)
    if f in (900, 1100, 1300):
        e.press('start' if f < 1300 else 'a')
    e.run()
while e.wram()[0x1823] == 0 and n < 2000:
    real(1)
    n += 1
e.save_state(STATE)
n = tries = 0
e.run = lambda k=1: [watch() for _ in range(k)] and None
while n < N and not bad:                                     # (one fight after another, each a little later)
    e.load_state(STATE)
    watch.free, end = None, n + 3000
    real(1 + 7 * tries)
    tries += 1
    b = Battler(e)
    b.choose = lambda W, slot: (WHITE, CURAJA, ALL) if W[0x1000 + 64 * slot] & 31 == 9 else \
        (BLACK, THUNDAGA) if W[0x1000 + 64 * slot] & 31 == 8 else ('fight',)
    while n < end and not bad:
        W = e.wram()
        for s in range(3):                                   # (nobody dies; blind and cursed)
            e.poke(0x2007 + 128 * s, (3000 + 999 * s).to_bytes(2, 'little'))
            e.poke(0x2003 + 128 * s, bytes([W[0x2003 + 128 * s] | 2, W[0x2004 + 128 * s] | 0x80]))
        for m in range(5, 13):
            if W[0x2007 + 128 * m] | W[0x2008 + 128 * m]:
                e.poke(0x2007 + 128 * m, (60000).to_bytes(2, 'little'))
        acts += b.tick()
        e.run(2)
        if W[0x6D5] and not W[0x6B1] and W[0x1823] == 0 and n % 64 < 2 and not b.active(W) and over(W):
            break
os.remove(STATE)
W = e.wram()
print('%d frames, %d fights, %d steps through the menus, party %s, fight %d' % (
    n, tries, acts, [W[0x1000 + 64 * k] & 31 for k in range(5)], W[0x1800] | W[0x1801] << 8))
e.frame_png('build/test/v3/pool/busy.png')
if acts < 100:
    bad.append('hardly a turn was had')
for q in bad:
    print('BAD ', q)
print('-> ok' if not bad else '-> %d BAD' % len(bad))
sys.exit(bool(bad))
