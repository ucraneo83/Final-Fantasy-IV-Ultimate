"""Two sounds Advance made for its opening film, for the SNES's sound chip: the glint of the crystal
(210) and the chime that falls (214). Its sound engine is followed (notes, bends, volumes, its
mixer's rate and the way it reads between two samples), the result made as one sample each: the song leaves
7 KB of the sound memory free, the film sends one after the other there while it runs (ex/intro9.asm).
tools/gba_music.py has the scripts that play them.

  python3 -I tools/gba_film_sounds.py <gba rom> <outdir>  -> filmsnd9.asm, filmsnd9.bin
"""
import os
import struct
import sys

import numpy as np

TABLE = 0x3DC894
MIXER = 18157                           # Advance's mixer (what is above half of it folds down, as there)
ROOM, END = 0x95FD, 0xB300              # the song's samples end, the sound effects begin
# as: its number on the SNES (the table has no sounds from 128 on); key: the driver's note, 57 = 16000 a second;
# start: the film's frame from which its sample is sent
SOUNDS = [
    {"gba": 210, "as": 139, "key": 59, "seconds": .73, "volume": 0xD8, "at": END - 7380},
    {"gba": 214, "as": 140, "key": 47, "seconds": 1.02, "volume": 0x92, "at": END - 5157},
]
LENGTHS = list(range(1, 25)) + [28, 30, 32, 36, 40, 42, 44, 48, 52, 54, 56, 60, 64, 66, 68, 72, 76, 78, 80, 84, 88, 90, 92, 96]
FREQ = (0x879, 0x8FA, 0x983, 0xA14, 0xAAD, 0xB50, 0xBFC, 0xCB2, 0xD74, 0xE41, 0xF1A, 0x1000)


def rate(key):
    """samples a second of the driver's note (its own table, $1877)"""
    o, n = divmod(key - 10, 12)
    v = FREQ[n]
    for _ in range(4 - o):
        v >>= 1
    return v * 32000 / 0x1000


def track(g, p):
    """-> notes (tick, ticks, key, velocity, voice), state per tick, tempo"""
    wait = [0] + LENGTHS
    st, state, notes, tick, last, key, vel, tempo = {"vol": 100, "pan": 64, "bend": 0, "range": 2, "voice": 0}, {}, [], 0, 0, 60, 100, None
    while True:
        c = g[p]
        if c < 0x80:
            c = last
        else:
            p += 1
            if c >= 0xBD:
                last = c
        if c == 0xB1:
            return notes, state, tick, tempo
        if 0x80 <= c <= 0xB0:
            for k in range(wait[c - 0x80]):
                state[tick + k] = dict(st)
            tick += wait[c - 0x80]
        elif c >= 0xD0:
            if g[p] < 0x80:
                key = g[p]
                p += 1
                if g[p] < 0x80:
                    vel = g[p]
                    p += 1
            notes.append((tick, LENGTHS[c - 0xD0], key, vel, st["voice"]))
        else:
            v = g[p]
            p += 1
            if c == 0xBB:
                tempo = 2 * v
            elif c in (0xBD, 0xBE, 0xBF, 0xC0, 0xC1):
                name = ("voice", "vol", "pan", "bend", "range")[c - 0xBD]
                st[name] = v - 64 if name == "bend" else v
            elif c != 0xBC:
                raise SystemExit("gba_film_sounds: command %02X" % c)


def render(g, number):
    """the sound as Advance's mixer makes it, both sides together"""
    def u32(o):
        return struct.unpack_from("<I", g, o)[0]
    h = u32(TABLE + 8 * number) & 0x1FFFFFF
    voices, tempo, out = u32(h + 4) & 0x1FFFFFF, 120, np.zeros(MIXER * 3)
    for t in range(g[h]):
        notes, state, end, bpm = track(g, u32(h + 8 + 4 * t) & 0x1FFFFFF)
        tempo = bpm or tempo
        per = MIXER * 60 / (24 * tempo)
        for tick, length, key, vel, voice in notes:
            w = u32(voices + 12 * voice + 4) & 0x1FFFFFF
            loop, n = u32(w + 8), u32(w + 12)
            data = np.frombuffer(g[w + 16:w + 16 + n], np.int8) / 128.
            hz, looped = u32(w + 4) / 1024, u32(w) & 0x40000000
            tl = np.arange(int(length * per) + MIXER // 30)
            q = np.minimum(tick + (tl / per).astype(int), end - 1)
            vol = np.array([state[k]["vol"] for k in range(end)])[q] / 127.
            bend = np.array([state[k]["bend"] * state[k]["range"] / 64. for k in range(end)])[q]
            at = np.concatenate([[0], np.cumsum(hz * 2 ** ((key - 60 + bend) / 12) / MIXER)[:-1]])
            if looped:
                at = np.where(at >= n - 1, loop + (at - loop) % (n - 1 - loop), at)
            at = np.minimum(at, n - 1)
            i = at.astype(int)
            x = data[i] + (data[np.minimum(i + 1, n - 1)] - data[i]) * (at - i)
            over = np.maximum(tl - length * per, 0) / MIXER * 59.73
            a = int(tick * per)
            out[a:a + len(x)] += x * vol * vel / 127 * (0x95 / 256) ** over
    return out


def smoothed(f):
    """what the SNES's chip leaves of a tone of f (of its sample's rate): it reads between four samples by
    a table, a sine's middle in a window"""
    k = np.arange(512) + .5
    t = np.pi * k / 1023
    h = np.sin(np.pi * k * 1.28 / 1024) * (1 + (np.cos(2 * t) - 1) * .5 + (np.cos(4 * t) - 1) * .08) / k
    return (h * np.cos(2 * np.pi * np.outer(f, k / 256))).sum(1) / h.sum()


def resample(x, a, b):
    """from a samples a second to b, the high tones raised as the chip will lower them"""
    n = len(x)
    m = int(round(n * b / a))
    f = np.fft.rfft(x)
    k = m // 2 + 1
    f = np.concatenate([f, np.zeros(max(0, k - len(f)))])[:k]
    f /= np.maximum(smoothed(np.arange(k) / m), .2)
    return np.fft.irfft(f, m) * m / n


def brr(x):
    """16 bits -> the chip's blocks: every filter and range tried, the least error kept"""
    x = np.concatenate([x, np.zeros(-len(x) % 16)]).round().astype(int).tolist()
    out, p1, p2 = bytearray(), 0, 0
    for b in range(0, len(x), 16):
        best = None
        for flt in range(4 if b else 1):
            for sh in range(1, 13):
                o1, o2, err, nib = p1, p2, 0, []
                for v in x[b:b + 16]:
                    if flt == 0:
                        pred = 0
                    elif flt == 1:
                        pred = o1 + (-o1 >> 4)
                    elif flt == 2:
                        pred = 2 * o1 + (-3 * o1 >> 5) - o2 + (o2 >> 4)
                    else:
                        pred = 2 * o1 + (-13 * o1 >> 6) - o2 + (3 * o2 >> 4)
                    s = max(-8, min(7, ((v >> 1) - pred + (1 << sh >> 2)) >> (sh - 1)))
                    y = max(-32768, min(32767, pred + (s << sh >> 1)))
                    y = (2 * y + 32768) % 65536 - 32768 >> 1       # (15 bits)
                    err += ((v >> 1) - y) ** 2
                    if best and err >= best[0]:
                        break
                    o2, o1 = o1, y
                    nib.append(s & 15)
                else:
                    best = err, flt, sh, nib, o1, o2
        _, flt, sh, nib, p1, p2 = best
        out.append(sh << 4 | flt << 2 | (b + 16 >= len(x)))
        out += bytes(nib[k] << 4 | nib[k + 1] for k in range(0, 16, 2))
    return bytes(out)


def main(rom, out):
    g = open(rom, "rb").read()
    data, L = b"", ["; generated by tools/gba_film_sounds.py from the GBA ROM: do not edit", ""]
    for k, s in enumerate(SOUNDS):
        x = resample(render(g, s["gba"]), MIXER, rate(s["key"]))
        x = x[:int(s["seconds"] * rate(s["key"]))]
        fade = int(.08 * rate(s["key"]))
        x[-fade:] *= np.linspace(1, 0, fade)
        d = brr(x / abs(x).max() * 30000)
        if len(d) != END - s["at"] or s["at"] < ROOM:
            raise SystemExit("gba_film_sounds: sound %d has %d bytes" % (s["gba"], len(d)))
        d += bytes(-len(d) % 3)
        L += ["FILM9_AT%d = $%04X" % (k, s["at"]), "FILM9_N%d = %d" % (k, len(d) // 3), "FILM9_D%d = %d" % (k, len(data))]
        data += d
    open(os.path.join(out, "filmsnd9.bin"), "wb").write(data)
    L += ["", "Film9Snd:", '        .incbin "../build/u/filmsnd9.bin"', ""]
    open(os.path.join(out, "filmsnd9.asm"), "w").write("\n".join(L))
    print("film sounds: %d bytes" % len(data))


if __name__ == "__main__":
    main(*sys.argv[1:3])
