"""A night's rest (field/event.asm EventCmd_e3, ex/sram9.asm RestKept9): an inn and a
cottage make everybody well, a tent gives 1000 HP and 100 MP, and the friends whom the
Hall of Prayers keeps rest too, as on Advance (0x8035934, 0x80359a4). A healing spring
is no night: they stay as they are.
Run from the repo root: python3 -I test/v3/rest.py [rom]
"""
import ctypes as C
import sys
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

rom = open(sys.argv[1] if len(sys.argv) > 1 else 'rom/ff4u.sfc', 'rb').read()
i0 = rom.find(bytes.fromhex('fa2ce91cfd00fec08c0b00'))
P, EXT, bad = 'build/test/v3/pool/rest.sfc', 0x4000, 0
KEPT = {5: (0x01, 7), 7: (0x80, 0), 9: (0x01, 1900)}         # id: status, HP (of 2000)


def sheet(b):
    q = lambda o: int.from_bytes(b[o:o + 2], 'little')  # noqa: E731
    return b[3], q(7), q(11)


# (their ids' places in the store: ex/sram9.asm KeptOfs9)
for name, script, want in (
        ('an inn', 'fa10dae90fe300defedffe', {5: (0, 2000, 300), 7: (0, 2000, 300), 9: (0, 2000, 300)}),
        ('a tent', 'fa10dae90fe380de64df0a', {5: (0, 1007, 105), 7: (0x80, 0, 5), 9: (0, 2000, 105)}),
        ('a spring', 'f900e300defedffe', {5: (1, 7, 5), 7: (0x80, 0, 5), 9: (1, 1900, 5)})):
    s = bytes.fromhex('fe000f1000' + 'e910' * 8 + script + 'e910ff')
    r = bytearray(rom)
    r[i0:i0 + len(s)] = s
    open(P, 'wb').write(r)
    e = Retro(CORES['.sfc'], P, 'build/test/v3')
    at = None
    for f in range(3600):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        e.run()
        W = e.wram()
        if at is None and f > 1300 and W[0x1000]:
            at = f
        if at and f == at + 90:
            sram = e.lib.retro_get_memory_data(0)
            for who, (st, hp) in KEPT.items():
                b = bytearray(64)
                b[0], b[2], b[3] = who, 30, st
                for o, v in ((7, hp), (9, 2000), (11, 5), (13, 300)):
                    b[o:o + 2] = v.to_bytes(2, 'little')
                C.memmove(sram + EXT + 0x40 * who, bytes(b), 64)
            e.poke(0x1003, bytes([1]))
            e.poke(0x1007, (1).to_bytes(2, 'little'))
    S, W = e.sram(), e.wram()
    got = {who: sheet(bytes(S[EXT + 0x40 * who:EXT + 0x40 * who + 64])) for who in KEPT}
    party = sheet(bytes(W[0x1000:0x1040]))
    top = int.from_bytes(bytes(W[0x1009:0x100B]), 'little')
    good = got == want and party[0] == 0 and party[1] == min(top, 1001 if name == 'a tent' else top)
    bad += not good
    print('%s %s: the kept %s; the party %s of %d' % ('ok  ' if good else 'BAD ', name, got, party, top), flush=True)
    del e
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
