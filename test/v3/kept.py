"""Characters who come back (event $E7, ex/sram9.asm PartyAdd9) and the records
the Hall of Prayers keeps, with every monster of the bestiary slain: Kain, Rosa,
Rydia, Edge and FuSoYa (ids 15-19) join from the record the game put away (or
its table), are kept (special $C0 + id) and come back as they were, and the
kills stay as they are. Until 2026-12-23 the kept records of ids 16-20 lay on
the kills: Rosa came back in the Tower of Zot as 64 bytes of them.
Run from the repo root: python3 -I test/v3/kept.py [rom]
"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc'
rom = open(SRC, 'rb').read()
i0 = rom.find(bytes.fromhex('fa2ce91cfd00fec08c0b00'))
KILLS = bytes(x for k in range(256) for x in ((k * 37 % 900 + 1) & 255, (k * 37 % 900 + 1) >> 8))
AWAY = {15: 0, 16: 2, 17: 3}                                 # ($1140: where the game puts whom away)
bad = 0
for who in (15, 16, 17, 18, 19):
    s = bytes.fromhex('fe000f1000' + 'e910' * 3 + 'e7%02xe910fd%02xe910e7%02xe910ff' % (who, 0xC0 + who, who))
    r = bytearray(rom)
    r[i0:i0 + len(s)] = s
    P = 'build/test/v3/pool/kept.sfc'
    open(P, 'wb').write(r)
    e = Retro(CORES['.sfc'], P, 'build/test/v3')
    seen, put, at, sram = [], None, None, e.lib.retro_get_memory_data(0)
    for f in range(2700):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
        W = e.wram()
        if at is None and f > 1300 and W[0x1000]:
            at = f
        if put is None and at and f == at + 90:           # (the live extension is clear by now)
            put = bytes([0x86, W[0x1001]]) + bytes([33]) + bytes(W[0x1003:0x1040])
            C.memmove(sram + 0x4400, KILLS, len(KILLS))
            for q in range(5):
                e.poke(0x1140 + 0x40 * q, put)
        if put:
            here = [bytes(W[0x1000 + 0x40 * k:0x1040 + 0x40 * k]) for k in range(1, 5) if W[0x1000 + 0x40 * k]]
            if not seen or seen[-1] != here:
                seen.append(here)
    states = [q for k, q in enumerate(seen) if not k or [x[0] & 31 for x in q] != [x[0] & 31 for x in seen[k - 1]]]
    ids = [[x[0] & 31 for x in q] for q in states]
    kills = bytes(e.sram()[0x4400:0x4600]) == KILLS
    gone = next((k for k, q in enumerate(seen) if k and not q and any(seen[:k])), len(seen))
    first = next((q[0] for q in reversed(seen[:gone]) if q), b'\0' * 64)          # (whole, before leaving)
    end = seen[-1][0] if seen[-1] else b''
    good = bool(ids == [[], [who], [], [who]] and kills and 0 < first[2] <= 99 and first[2:] == end[2:] and (who not in AWAY or first[2] == 33))
    bad += not good
    print('%s id %d: in the party %s, level %d, the same back %s, kills kept %s' % (
        'ok  ' if good else 'BAD ', who, ids, first[2], first[2:] == end[2:], kills), flush=True)
    del e
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
