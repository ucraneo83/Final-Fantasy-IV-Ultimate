"""Render a GBA field map from the ROM data (layer A and layer B, real
transparency per pixel) to a PNG, and each layer alone, to compare with the
G2 picture (tools/gba_field.py merges per 8x8 quadrant).

  python3 -I tools/dev/gba_map_png.py <ff4a.gba> <map> <out_prefix>
writes <out_prefix>_ab.png (A over B), _ba.png (B over A), _a.png, _b.png (16 px per cell)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from PIL import Image  # noqa: E402
import gba_field as gf  # noqa: E402


def rgb(c):
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


def main():
    rom = gf.Rom(open(sys.argv[1], 'rb').read())
    k, out = int(sys.argv[2]), sys.argv[3]
    m = gf.load_map(rom, k)
    pal, gfx, meta = gf.load_tileset(rom, m['ts'])
    w, h = m['w'], m['h']
    A, B = m['layers']
    print('map %d: %dx%d tile set %d' % (k, w, h, m['ts']))

    def draw(img, cell_meta, gx, gy):
        for i, e in enumerate(meta[cell_meta]):
            t = (e & 0x3FF) - 0x200
            if not e & 0x3FF or t < 0 or t * 32 >= len(gfx):
                continue
            px = gf.flip(gf.tile_px(gfx, t), e >> 10 & 1, e >> 11 & 1)
            p = e >> 12
            row = pal[p] if 0 <= p < 8 else pal[1]
            ox, oy = gx * 16 + (i & 1) * 8, gy * 16 + (i >> 1) * 8
            for y in range(8):
                for x in range(8):
                    c = px[y][x]
                    if c:
                        img.putpixel((ox + x, oy + y), rgb(row[c]))

    for name, layers in (('ab', (B, A)), ('ba', (A, B)), ('a', (A,)), ('b', (B,))):
        img = Image.new('RGB', (w * 16, h * 16), (255, 0, 255))
        for L in layers:
            for gy in range(h):
                for gx in range(w):
                    draw(img, L[gy][gx], gx, gy)
        img.save('%s_%s.png' % (out, name))


if __name__ == '__main__':
    main()
