"""Who leaves the party for good (event $E8: Edward, Yang twice, the twins, Cid) is put away
as he is, for the Hall of Prayers (ex/sram9.asm LeftKeep9), and nobody else is; one who
comes back in the story does so as before. Until 2026-12-29 they were forgotten.
Run from the repo root: python3 -I test/v3/left.py [rom]
"""
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

rom = open(sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'rb').read()
i0 = rom.find(bytes.fromhex('fa2ce91cfd00fec08c0b00'))
P, EXT, bad = 'build/test/v3/pool/left.sfc', 0x4000, 0
for who, slot in ((5, 5), (7, 7), (13, 7), (8, 8), (9, 9), (14, 14), (4, None), (6, None)):
    s = bytes.fromhex('fe000f1000e910e7%02xe910e910e910e8%02xe910ff' % (who, who))
    r = bytearray(rom)
    r[i0:i0 + len(s)] = s
    open(P, 'wb').write(r)
    e = Retro(CORES['.sfc'], P, 'build/test/v3')
    was = None
    for f in range(2600):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
        W = e.wram()
        at = next((k for k in range(5) if W[0x1000 + 64 * k] & 0x1F == who), None)
        if at is not None and f > 1300:
            if was is None:                                  # (a level of his own, hurt, poisoned)
                e.poke(0x1002 + 64 * at, bytes([41, 1]))
                e.poke(0x1007 + 64 * at, (123).to_bytes(2, 'little') + (2345).to_bytes(2, 'little'))
            W = e.wram()
            was = bytes(W[0x1000 + 64 * at:0x1040 + 64 * at])
        elif was:
            break
    e.run(60)
    S = e.sram()
    kept = {k: bytes(S[EXT + 64 * k:EXT + 64 * k + 64]) for k in range(16) if S[EXT + 64 * k]}
    want = {slot: bytes([was[0] & 0xE0 | 0x1F]) + was[1:]} if was and slot is not None else {}
    good = bool(was) and at is None and kept == want
    bad += not good
    print('%s id %d leaves: put away in %s%s' % ('ok  ' if good else 'BAD ', who, sorted(kept), '' if good else ', was %s' % (was or b'').hex()), flush=True)
    del e
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
