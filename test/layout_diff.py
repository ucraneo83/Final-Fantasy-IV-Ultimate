"""Layout check for the G2 maps: each vanilla sub-map loaded in rom/ff4u.sfc
(as test/g2_sweep.py: warped onto a walkable cell), its live walkable grid
(layout $7F:5C71, properties PROP9 $7F:9C80) compared with the SNES map's own
(tools/gba_field.py SnesMaps.cells, from the vanilla data). A GBA picture
whose walls are not the SNES walls means Advance changed the layout: SNES
events, NPCs and walls then do not fit the picture.

Usage: python3 -I test/layout_diff.py [--jobs N] [ids hex...]
Writes build/test/v3/layout/<id>.txt (both grids, the differences) and
build/test/v3/layout/all.txt (one line per map: cells walkable in only one).
"""
import os
import subprocess
import sys
sys.path.insert(0, 'test')
sys.path.insert(0, 'tools')

OUT = 'build/test/v3/layout'


def worker(ids):
    from retro import Retro, CORES
    import gba_field as g
    S = g.SnesMaps('.')
    O = bytes.fromhex("fa2ce91cfd00fec08c0b00")
    rom = open('rom/ff4u.sfc', 'rb').read()
    i0 = rom.find(O)
    for a in ids:
        mid = int(a, 16)
        c = S.cells(mid)
        best = None
        for (x, y), (b0, b1, kind) in c.items():
            if b0 & 3 and not kind and not b1 & 0x90 and 2 < x < 29 and 2 < y < 29:
                d = abs(x - 16) + abs(y - 16)
                if best is None or d < best[0]:
                    best = (d, x, y)
        if not best:
            print('%03x no start cell' % mid, flush=True)
            continue
        _, x, y = best
        scr = bytes([0xFE, mid & 0xFF, x, y, 0x80 if mid >= 256 else 0, 0xFF])
        r = bytearray(rom)
        r[i0:i0 + len(scr)] = scr
        path = '%s/t_%s.sfc' % (OUT, ids[0])
        open(path, 'wb').write(r)
        e = Retro(CORES['.sfc'], path, 'build/test/v3')
        seq = {900: 'start', 1100: 'start', 1300: 'a'}
        for f in range(1700):
            if f in seq:
                e.press(seq[f])
            e.run()
        W = e.wram()
        live = (W[0x1701] << 8 | W[0x1702])
        gfx = W[0x1cba4]
        e.frame_png('%s/%03x.png' % (OUT, mid))
        del e
        if live != mid:
            print('%03x not loaded (map %03x)' % (mid, live), flush=True)
            continue
        # level bits (property byte 0 bits 0-1: 1 lower, 2 upper, 3 both)
        snes = [[c.get((xx, yy), (0, 0, 0))[0] & 3 for xx in range(32)] for yy in range(32)]
        gba = []
        for yy in range(32):
            row = []
            for xx in range(32):
                meta = W[0x15C71 + yy * 0x100 + xx]
                row.append(W[0x19C80 + meta * 2] & 3)
            gba.append(row)
        cells = [(xx, yy) for yy in range(32) for xx in range(32)]
        only_s = [(x2, y2) for x2, y2 in cells if snes[y2][x2] and not gba[y2][x2]]
        only_g = [(x2, y2) for x2, y2 in cells if gba[y2][x2] and not snes[y2][x2]]
        level = [(x2, y2) for x2, y2 in cells
                 if snes[y2][x2] and gba[y2][x2] and snes[y2][x2] != gba[y2][x2]]
        n_s = sum(1 for x2, y2 in cells if snes[y2][x2])
        with open('%s/%03x.txt' % (OUT, mid), 'w') as f:
            f.write('map %03x gfx %d: SNES walkable %d, only SNES %d, only GBA %d, other level %d\n' % (
                mid, gfx, n_s, len(only_s), len(only_g), len(level)))
            f.write('   SNES (level bits)' + ' ' * 16 + 'live (GBA picture)' + ' ' * 15 +
                    'diff (S only SNES, G only GBA, L other level)\n')
            for yy in range(32):
                a1 = ''.join('#123'[snes[yy][xx]] for xx in range(32))
                a2 = ''.join('#123'[gba[yy][xx]] for xx in range(32))
                a3 = ''.join('S' if (xx, yy) in only_s else 'G' if (xx, yy) in only_g else
                             'L' if (xx, yy) in level else
                             ('.' if snes[yy][xx] else ' ') for xx in range(32))
                f.write('%2d %s  %s  %s\n' % (yy, a1, a2, a3))
        print('%03x gfx %d walkable %d only_snes %d only_gba %d level %d' % (
            mid, gfx, n_s, len(only_s), len(only_g), len(level)), flush=True)
    os.remove('%s/t_%s.sfc' % (OUT, ids[0])) if os.path.exists('%s/t_%s.sfc' % (OUT, ids[0])) else None


def main():
    args = sys.argv[1:]
    jobs = 6
    if '--jobs' in args:
        i = args.index('--jobs')
        jobs = int(args[i + 1])
        del args[i:i + 2]
    if args and args[0] == '--worker':
        worker(args[1:])
        return
    ids = args or ['%x' % i for i in range(0x17F)]
    os.makedirs(OUT, exist_ok=True)
    procs = []
    for k in range(jobs):
        part = ids[k::jobs]
        if not part:
            continue
        log = open('%s/log%d.txt' % (OUT, k), 'w')
        procs.append(subprocess.Popen(['python3', '-I', 'test/layout_diff.py', '--worker'] + part,
                                      stdout=log, stderr=subprocess.STDOUT))
    for p in procs:
        p.wait()
    lines = []
    for k in range(jobs):
        p = '%s/log%d.txt' % (OUT, k)
        if os.path.exists(p):
            lines += [l for l in open(p) if 'Map_LoROM' not in l]
    lines.sort()
    open(OUT + '/all.txt', 'w').writelines(lines)
    print(''.join(lines[:5]), '...', len(lines), 'maps')


if __name__ == '__main__':
    main()
