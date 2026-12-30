"""The field's characters as shapes: from the sprite entries and vram, and
the GBA's frames (walk_steps.py, opening_play.py)."""
import sys
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
import gba_field as gf  # noqa: E402
import gba_sprites as gs  # noqa: E402

g = open('vanilla_gba/ff4a.gba', 'rb').read()
rom = gf.Rom(g)
match, snes = gs.sprite_match(g, '.')
status = gs.status_sprites(g, match)


def gmask(pr, f):
    p, m = rom.res(pr + 1 + f), np.zeros((16, 16), bool)
    if p is None or not 0 <= p <= len(g) - 128:
        return m
    for t in range(4):
        for y in range(8):
            for x in range(8):
                if g[p + 32 * t + y * 4 + x // 2] >> (4 * (x & 1)) & 15:
                    m[(t // 2) * 8 + y, (t % 2) * 8 + x] = True
    return m


def drawn(oam, v, ents):
    """the 16 x 16 shape of four sprites, or None (off the screen)"""
    s = [oam[4 * k:4 * k + 4] for k in ents]
    if any(q[1] >= 0xE0 for q in s):
        return None
    x0, y0 = min(q[0] for q in s), min(q[1] for q in s)
    m = np.zeros((16, 16), bool)
    for x, y, t, a in s:
        if x - x0 > 8 or y - y0 > 8:
            return None
        w = 0x4000 + (t | (a & 1) << 8) * 16
        b = np.frombuffer(v[2 * w:2 * w + 32], np.uint8)
        px = np.unpackbits((b[0:16:2] | b[1:16:2] | b[16::2] | b[17::2]).reshape(8, 1), axis=1).astype(bool)
        if a & 0x40:
            px = px[:, ::-1]
        if a & 0x80:
            px = px[::-1]
        m[y - y0:y - y0 + 8, x - x0:x - x0 + 8] |= px
    return m


def frames(pr, n=10):
    out = {}
    for f in range(n):
        m = gmask(pr, f)
        if m.any():
            out.setdefault(m.tobytes(), set()).add(str(f))
            out.setdefault(m[:, ::-1].tobytes(), set()).add(str(f) + 'm')
    return {k: ' '.join(sorted(v)) for k, v in out.items()}


LEAD = (0x170 // 4 + 0, 0x174 // 4, 0x1F0 // 4, 0x1F4 // 4)


DUST = 0x2DC700                         # what gathers round Rydia in the fog of her trial


def all_shapes():
    """every frame of every GBA field sprite and its mirror image; the SNES's
    own graphics (no GBA match): their frames"""
    out = set()
    for pr in {rom.u16(gs.SPRITES + 4 * i) for i in range(271)}:
        for f in range(12):
            m = gmask(pr, f)
            out.add(m.tobytes())
            out.add(m[:, ::-1].tobytes())
    a = np.frombuffer(g[DUST:DUST + 128], np.uint8).reshape(4, 8, 4)     # (not in the sprites' table)
    t = np.stack((a & 15, a >> 4), -1).reshape(4, 8, 8) != 0
    m = np.vstack((np.hstack(t[:2]), np.hstack(t[2:])))
    out |= {m.tobytes(), m[:, ::-1].tobytes()}
    for gr in gs.PIECES:                                     # (made of parts)
        t = gs.pieces(g, rom, gr)
        for f in range(len(t) // 4):
            m = np.array([[t[4 * f + y // 8 * 2 + x // 8][y % 8 * 8 + x % 8] is not None for x in range(16)] for y in range(16)])
            out.add(m.tobytes())
            out.add(m[:, ::-1].tobytes())
    for gr, (fit, pr, fr, alts) in match.items():
        if fit < gs.MIN_FIT:
            b = snes[gr]
            for f in range(len(b) // 96):
                m = np.zeros((16, 16), bool)
                for q in range(4):
                    t = np.frombuffer(b[96 * f + 24 * q:96 * f + 24 * q + 24], np.uint8)
                    px = np.unpackbits((t[0:16:2] | t[1:16:2] | t[16:24]).reshape(8, 1), axis=1).astype(bool)
                    m[(q // 2) * 8:(q // 2) * 8 + 8, (q % 2) * 8:(q % 2) * 8 + 8] = px
                out.add(m.tobytes())
                out.add(m[:, ::-1].tobytes())
    return out


def picture(e):
    """the frame as h x 256 x 3"""
    d, w, h, pitch = e.frame
    a = np.frombuffer(d, '<u2').reshape(h, pitch // 2)[:, :w]
    if e.fmt == 2:
        c = a >> 11, a >> 6 & 31, a & 31
    else:
        c = a >> 10 & 31, a >> 5 & 31, a & 31
    if e.flat:                                               # (the windows' gradient as one blue)
        r, g, b = e._plain(c[0], c[1] << 3, c[2])
        c = r, g >> 3, b
    o = np.stack(c, -1).astype(np.uint8) * 8
    return o[:, ::2] if w == 512 else o
