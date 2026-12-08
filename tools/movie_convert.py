"""Convert the PSP FF4 movies (PSMF) into MSU-1 data + audio for the SNES player.

Based on FF3 Ultimate's tools/movie_convert.py (same frame format, player
ported from its src/ex/movie.asm); the input is the PSP's .pmf files,
demuxed by tools/psp_movie.py.

Usage: python3 -I movie_convert.py <movie_dir> <out_dir> <base_name> [work_dir]

  movie_dir  PSP_GAME/USRDIR/movie extracted from the user's UMD image
  writes     <out_dir>/<base_name>.msu and <out_dir>/<base_name>-<track>.pcm

.msu layout:
  0x00  "FF4MOVIE"  magic
  0x08  u16 version (1), u16 movie count, 4 bytes pad
  0x10  movie table, 16 bytes per entry: u32 data offset, u16 frames,
        u16 audio track, 8 pad
  data  per frame: 26880 bytes of 8bpp tiles (28x15 tiles, row-major) + 512
        bytes palette (BGR555)
"""
import os
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import psp_movie  # noqa: E402

# movie id order must match the SNES player (ex/movie.asm) and docs/movies.md
MOVIES = [  # (file, audio track)
    ("FF4_DEMO", 101),     # 0: opening CG, at power-on before the title
    ("END", 102),          # 1: ending
    ("Misidia", 103),      # 2: scene movies, placed by event (P6 hooks)
    ("LunarWhale", 104),   # 3
    ("Leviathan", 105),    # 4
    ("Bubil_1", 106),      # 5
    ("Bubil_2", 107),      # 6
    ("Bubil_3", 108),      # 7
    ("Cid", 109),          # 8
    ("Crash", 110),        # 9
    ("Drill", 111),        # 10
    ("Volcano", 112),      # 11
    ("ZOT", 113),          # 12
    ("Earth", 114),        # 13
    ("moon", 115),         # 14
    ("FF4TA_DEMO", 116),   # 15: The After Years opening (P8)
]
W, H = 224, 120
TILES_W, TILES_H = W // 8, H // 8
CROP = "crop=480:257:0:7"   # 480x272 -> the 224:120 aspect (7 lines off top and bottom)
SRC_FPS = "30000/1001"
NTSC_SPEEDUP = 60.0988 / 60  # video runs at NTSC 60.0988/4 fps, so speed audio up to match
TABLE_OFS = 0x10
DATA_OFS = 0x100


def frames_rgb(h264_path):
    cmd = ["ffmpeg", "-v", "error", "-f", "h264", "-framerate", SRC_FPS, "-i", h264_path,
           "-vf", f"fps=15,{CROP},scale={W}:{H}:flags=lanczos",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = W * H * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    p.wait()


def encode_frame(rgb):
    rgb5 = (rgb >> 3).astype(np.uint8)  # SNES has 5 bits per channel
    img = Image.fromarray((rgb5 << 3) | (rgb5 >> 2))
    q = img.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    idx = np.asarray(q, dtype=np.uint8).astype(np.uint16) + 1  # index 0 = transparent/backdrop
    pal = np.zeros((256, 3), np.uint16)
    qp = np.array(q.getpalette()[:255 * 3], np.uint16).reshape(-1, 3)
    pal[1:1 + len(qp)] = qp >> 3
    pal_bytes = (pal[:, 0] | (pal[:, 1] << 5) | (pal[:, 2] << 10)).astype("<u2").tobytes()

    # 8bpp tiles: (tile_row, y, tile_col, x) -> (tile_row, tile_col, y, x)
    t = idx.reshape(TILES_H, 8, TILES_W, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
    weights = (1 << np.arange(7, -1, -1)).astype(np.uint16)
    planes = np.stack([(((t >> p) & 1) * weights).sum(axis=2) for p in range(8)], axis=1)
    out = np.empty((t.shape[0], 4, 8, 2), np.uint8)
    for pair in range(4):
        out[:, pair, :, 0] = planes[:, 2 * pair, :]
        out[:, pair, :, 1] = planes[:, 2 * pair + 1, :]
    return out.tobytes() + pal_bytes


def convert_audio(oma_path, out_path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "oma", "-i", oma_path,
         "-af", f"atempo={NTSC_SPEEDUP:.7f},aresample=44100", "-ac", "2",
         "-f", "s16le", "-acodec", "pcm_s16le", "-"],
        check=True, stdout=subprocess.PIPE).stdout
    with open(out_path, "wb") as f:
        f.write(b"MSU1" + struct.pack("<I", 0) + raw)
    return len(raw) / 4 / 44100


def main():
    movie_dir, out_dir, base = sys.argv[1:4]
    work = sys.argv[4] if len(sys.argv) > 4 else os.path.join(out_dir, "work")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    msu_path = os.path.join(out_dir, base + ".msu")
    table = []
    with open(msu_path, "wb") as f:
        f.write(b"\0" * DATA_OFS)
        for name, track in MOVIES:
            d = open(os.path.join(movie_dir, name + ".pmf"), "rb").read()
            video, oma = psp_movie.demux(d)
            stem = os.path.join(work, name)
            open(stem + ".h264", "wb").write(video)
            if oma:
                open(stem + ".oma", "wb").write(oma)
            start = f.tell()
            n = 0
            for rgb in frames_rgb(stem + ".h264"):
                f.write(encode_frame(rgb))
                n += 1
            if oma:
                secs = convert_audio(stem + ".oma", os.path.join(out_dir, f"{base}-{track}.pcm"))
                audio = f"audio {secs:.1f} s, track {track}"
            else:
                track = 0                       # no audio stream: video only
                audio = "no audio"
            table.append((start, n, track))
            print(f"{name}: {n} frames ({n / 15:.1f} s video), {audio}", flush=True)
        f.seek(0)
        f.write(b"FF4MOVIE" + struct.pack("<HH", 1, len(table)) + b"\0" * 4)
        for start, n, track in table:
            f.write(struct.pack("<IHH", start, n, track) + b"\0" * 8)
    print(f"wrote {msu_path} ({os.path.getsize(msu_path) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
