"""After a movie the game goes on as after the scene it replaces (2026-12-23).
Until then the field's screen registers were not set again (the next map came
up scrambled), and what the scene does besides its picture was lost: a flight
to the moon stayed on Earth. Each scene runs twice in a short event: without
the .msu file (the SNES's scene) and with it (Start skips the movie); the map,
the place, the vehicle, the map stack, the switches and the fade must be the
same at the end, and the picture alike.
Needs build/msu/ff4u.msu (docs/movies.md); without it: skipped.
  python3 -I test/v3/movie_back.py [rom] [-sheet out.png]"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, 'test')
from retro import Retro, CORES  # noqa: E402

A = sys.argv[1:]
ROM = A[0] if A and not A[0].startswith('-') else 'rom/ff4u.sfc'
OUT = 'build/test/v3/pool/'
MSU = next((p for p in ('build/msu/ff4u.msu', os.path.expanduser('~/ff4/build/msu/ff4u.msu')) if os.path.exists(p)), None)
FLAG = 0xFE                                                  # an event switch no event uses: the script's end
# the scene: before, the event's hook or special, after. H<event>:<offset> = its number in this ROM
SCENES = {
    'Leviathan': ('fec28c1a00', 'H131:442', 'fec28c1a00'),
    'whale rises': ('fefb96ca20', 'H158:100', 'fe17050420'),
    'prophecy (ending)': ('fefb96ca20da', 'H231:852', 'fefb96ca00'),
    'moon departs': ('fe17050400da', 'H231:1899', 'fef507040020da'),
    'Cid': ('fefc643e00', 'H150:567', 'dac9fd0ef330fed70c0d00da'),
    'Magma Rock': ('fe06101500', 'H132:28', 'fe8b090a00da'),
    'to Zot': ('fefb245364', 'H102:70', 'fe98481a00da'),
    'Giant 1': ('fefb22dd20', 'H157:106', 'fe2c070780'),
    'Giant 2': ('fefb22e320', 'H157:298', 'fe2c070780'),
    'Giant falls': ('fefb22e320', 'H230:529', 'fe2c460880da'),
    'crash': ('fefc643e20', 'H139:54', 'fec68c0c20'),
    'drill': ('fefc643e00', 'H198:1', 'fefb6ad400da'),
    'to the moon': ('fefb28e800', 'fd30', 'fe2c070780'),
    'to the moon (2)': ('fefb28e800', 'fd2f', ''),
    'to Earth': ('fefb28e800fd30', 'fd20', ''),
}
STATE = [(0x1700, 0x1800), (0x1200, 0x1300), (0x680, 0x682)]

if '-one' in A:                                              # one script, one emulator
    e = Retro(CORES['.sfc'], A[A.index('-one') + 1], 'build/test/v3')
    end, lit, seen = 0, 0, 0
    for f in range(9000):
        if f in (900, 1100, 1300):
            e.press('start' if f < 1300 else 'a')
        elif f > 1500 and f % 50 == 0 and not end:
            e.press('start', 4)
        e.run()
        if f > 1500 and f % 10 == 0 and not end:             # (without the file: is the scene to be seen?)
            seen += 1
            lit += max(e.rgb()[2][::97]) > 40
        W = e.wram()
        if not end and f > 1500 and W[0x1280 + FLAG // 8] >> FLAG % 8 & 1:
            end = f
        if end and f == end + 150:
            break
    w, h, d = e.rgb()
    open(A[A.index('-one') + 1] + '.rgb', 'wb').write(d[:w * 224 * 3])
    print('RESULT', f if end else 'never', W[0x1AF35], 100 * lit // max(1, seen), ' '.join(W[a:b].hex() for a, b in STATE))
    sys.exit()


def hooks(rom):
    """{(event, offset): number} of this ROM (its table, by the special's id)"""
    out, k = {}, 0
    for line in open('tools/movie_hooks.txt'):
        q = line.split('#')[0].split()
        if q:
            out[q[0]] = 0x60 + k
            k += 1
    return out


def one(name):
    pre, sp, post = SCENES[name]
    if sp[0] == 'H':
        sp = 'fd%02x' % hooks(ROM)[sp[1:]]
    r = {}
    for kind in ('scene', 'movie'):
        p = OUT + 'mb_%s_%s' % (re.sub(r'\W', '', name) + str(len(name)), kind)
        subprocess.run(['python3', '-I', 'test/patch_event.py', ROM, p + '.sfc', pre + 'e902' + sp + post + 'e902f2%02xe920ff' % FLAG], check=True, stdout=subprocess.DEVNULL)
        if kind == 'movie' and not os.path.lexists(p + '.msu'):
            os.symlink(os.path.abspath(MSU), p + '.msu')
        q = subprocess.run(['python3', '-I', __file__, '-one', p + '.sfc'], capture_output=True, text=True)
        v = next((x.split() for x in q.stdout.split('\n') if x.startswith('RESULT')), None) or ['RESULT', 'never', '0', '0', '00']; assert v[1] != "never" or not q.stderr.count("Error"), q.stderr[-300:]
        px = open(p + '.sfc.rgb', 'rb').read() if os.path.exists(p + '.sfc.rgb') else b''
        r[kind] = (v[1], v[2], v[4:], px, int(v[3]))
        for x in ('.sfc', '.msu', '.sfc.rgb', '.srm'):
            if os.path.lexists(p + x):
                os.remove(p + x)
    return name, r


if __name__ == '__main__':
    if not MSU:
        print('movie_back: skipped (no .msu file: docs/movies.md)')
        sys.exit()
    os.makedirs(OUT, exist_ok=True)
    bad, pics = 0, []
    with ThreadPoolExecutor(5) as ex:
        for name, r in ex.map(one, SCENES):
            s, m = r['scene'], r['movie']
            f = []
            if s[1] != '0' or m[1] != '1':
                f.append('movie played: %s / %s' % (s[1], m[1]))
            if 'never' in (s[0], m[0]):
                f.append('the event did not end: %s / %s' % (s[0], m[0]))
            else:
                for (a, b), x, y in zip(STATE, s[2], m[2]):
                    x, y = bytes.fromhex(x), bytes.fromhex(y)
                    # (the map stack: only its entries in use count)
                    top = 0x2E + (x[0x2C] | x[0x2D] << 8) if a == 0x1700 else 999
                    f += ['$%04x %02x / %02x' % (a + i, x[i], y[i]) for i in range(len(x)) if x[i] != y[i] and (a != 0x1700 or i < top)]
                n = sum(abs(a - b) > 24 for a, b in zip(s[3][::3], m[3][::3])) / max(1, len(s[3]) // 3)
                if n > .08:
                    f.append('the picture differs in %d%%' % (100 * n))
                if s[4] < 35:
                    f.append('the scene is dark: seen in %d%%' % s[4])
                if max(m[3][::7]) < 60:
                    f.append('a dark screen')
            bad += bool(f)
            pics.append((name, s[3], m[3]))
            print('%-4s %-18s %s' % ('BAD' if f else 'ok', name, '; '.join(f[:7]) or 'seen %d%%' % s[4]), flush=True)
    if '-sheet' in A:
        from PIL import Image, ImageDraw
        o = Image.new('RGB', (4 * 400, 4 * 190))
        for i, (n, x, y) in enumerate(pics):
            for k, z in enumerate((x, y)):
                if len(z) == 256 * 224 * 3:
                    o.paste(Image.frombytes('RGB', (256, 224), z).resize((194, 170)), (i % 4 * 400 + k * 197, i // 4 * 190 + 14))
            ImageDraw.Draw(o).text((i % 4 * 400 + 2, i // 4 * 190), n + ': scene / movie', fill='yellow')
        o.save(A[A.index('-sheet') + 1])
    print('movie_back: %s' % ('all ok' if not bad else '%d BAD' % bad))
    sys.exit(bad > 0)
