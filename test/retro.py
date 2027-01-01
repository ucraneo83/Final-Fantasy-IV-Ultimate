"""Headless libretro runner for tests (SNES via snes9x, GBA via mGBA).

Needs the Debian/Ubuntu cores: apt-get install libretro-snes9x libretro-mgba

Usage:
  python3 -I test/retro.py <rom> [options]
    --frames N          run N frames (default 600)
    --press F:BTN,...   hold BTN for 6 frames from frame F
                        (BTN: a b x y l r start select up down left right)
    --shot F,...        save a PNG of frame F as <out>/f<F>.png
    --wram ADDR:LEN     after the last frame, print work RAM bytes (hex)
    --out DIR           output directory (default build/test)
    --system DIR        libretro system directory (default: vanilla_gba for
                        .gba, so mGBA boots through your gba_bios.bin)
    --core PATH         libretro core (default by extension: .sfc -> snes9x,
                        .gba -> mgba)

FF4_CORE=mesen: every SNES test on Mesen instead of snes9x (test/mesen_core.py says what it needs).

As a module: Retro(core, rom) with run(n), press(btn), frame_png(path),
wram() and sram().
"""
import argparse
import ctypes as C
import os
import struct
import sys

try:
    import numpy as np
except ImportError:
    np = None
import zlib

import os

# FF4U_SNES_CORE / FF4U_GBA_CORE: the cores' paths when they are not the
# Debian/Ubuntu ones (e.g. a libretro build under Windows or macOS)
_SNES = os.environ.get("FF4U_SNES_CORE", "/usr/lib/x86_64-linux-gnu/libretro/snes9x_libretro.so")
_GBA = os.environ.get("FF4U_GBA_CORE", "/usr/lib/x86_64-linux-gnu/libretro/mgba_libretro.so")
MESEN = os.environ.get("FF4_CORE") == "mesen"
CORES = {".sfc": _SNES, ".smc": _SNES, ".gba": _GBA}

BUTTONS = {"b": 0, "y": 1, "select": 2, "start": 3, "up": 4, "down": 5,
           "left": 6, "right": 7, "a": 8, "x": 9, "l": 10, "r": 11}

ENV_GET_CAN_DUPE = 3
ENV_GET_SYSTEM_DIRECTORY = 9
ENV_SET_PIXEL_FORMAT = 10
ENV_GET_SAVE_DIRECTORY = 31
ENV_SET_MEMORY_MAPS = 36
PIX_0RGB1555, PIX_XRGB8888, PIX_RGB565 = 0, 1, 2
MEM_SAVE_RAM, MEM_SYSTEM_RAM, MEM_VIDEO_RAM = 0, 2, 3


class MemDesc(C.Structure):
    _fields_ = [("flags", C.c_uint64), ("ptr", C.c_void_p), ("offset", C.c_size_t),
                ("start", C.c_size_t), ("select", C.c_size_t),
                ("disconnect", C.c_size_t), ("len", C.c_size_t),
                ("addrspace", C.c_char_p)]


class MemMap(C.Structure):
    _fields_ = [("descriptors", C.POINTER(MemDesc)), ("num", C.c_uint)]


class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p),
                ("size", C.c_size_t), ("meta", C.c_char_p)]


ENV_CB = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VIDEO_CB = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUDIO_CB = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
AUDIO_BATCH_CB = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL_CB = C.CFUNCTYPE(None)
STATE_CB = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)


def _limit():
    """FF4_JOBS=n in the environment: no test runs more than n emulators at a time
    (this machine is shared), whatever its own pool asks for."""
    n = int(os.environ.get('FF4_JOBS', 0))
    if n:
        from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
        for c in (ProcessPoolExecutor, ThreadPoolExecutor):
            def init(self, max_workers=None, *a, _old=c.__init__, **k):
                _old(self, min(n, max_workers or n), *a, **k)
            c.__init__ = init


_limit()


def pool(jobs, each=4):
    """a pool whose workers end after a few jobs (an emulator's memory goes only with its process). Not
    ProcessPoolExecutor's max_tasks_per_child: that one stood still when its first worker was to be replaced."""
    import multiprocessing
    return multiprocessing.get_context('forkserver').Pool(min(jobs, int(os.environ.get('FF4_JOBS', 0)) or jobs), maxtasksperchild=each)


class Retro:
    def __init__(self, core, rom, sysdir="build/test", system=None):
        os.makedirs(sysdir, exist_ok=True)
        if system is None:
            system = "vanilla_gba" if rom.lower().endswith(".gba") else sysdir
        self._sysdir = C.c_char_p(os.path.abspath(sysdir).encode())
        self._system = C.c_char_p(os.path.abspath(system).encode())
        self.fmt = PIX_0RGB1555
        if core == _SNES and MESEN:
            self._on_mesen(rom)
            return
        self.lib = C.CDLL(core)
        self.frame = None
        self.held = set()
        self.regions = []                   # (start, len, ptr) from the core's memory map
        self.count = 0
        self.skip_film = core == _SNES      # False: see it
        self.boot = 0                       # the frame of the last reset
        self.flat = core == _SNES           # rgb(): the windows' gradient as one blue (_plain)
        reset = self.lib.retro_reset

        def again():
            reset()
            self.boot, self.skip_film = self.count, core == _SNES
        self.lib.retro_reset = again
        self.audio_peak = 0                 # largest |sample| since reset
        self._cbs = [ENV_CB(self._env), VIDEO_CB(self._video),
                     AUDIO_CB(lambda l, r: None),
                     AUDIO_BATCH_CB(self._audio), POLL_CB(lambda: None),
                     STATE_CB(self._state)]
        lib = self.lib
        lib.retro_set_environment(self._cbs[0])
        lib.retro_init()
        lib.retro_set_video_refresh(self._cbs[1])
        lib.retro_set_audio_sample(self._cbs[2])
        lib.retro_set_audio_sample_batch(self._cbs[3])
        lib.retro_set_input_poll(self._cbs[4])
        lib.retro_set_input_state(self._cbs[5])
        self._data = open(rom, "rb").read()
        self._buf = C.create_string_buffer(self._data, len(self._data))
        info = GameInfo(os.path.abspath(rom).encode(),
                        C.cast(self._buf, C.c_void_p), len(self._data), None)
        if not lib.retro_load_game(C.byref(info)):
            raise RuntimeError("the core refused the ROM")
        lib.retro_get_memory_data.restype = C.c_void_p
        lib.retro_get_memory_size.restype = C.c_size_t
        if core == _SNES:                   # a new player's save memory, as snes9x has it (this core
            self.new_save(int(os.environ.get('FF4_SAVE_FILL', '0x60'), 0))   # clears it: the title's fault of w63-w66 stayed unseen)

    def _on_mesen(self, rom):
        from mesen_core import Lib
        self.held, self.regions, self.count, self.skip_film, self.boot = set(), [], 0, True, 0
        self.flat, self.audio_peak, self.fmt = True, 0, PIX_RGB565
        self.lib = Lib(self, rom)
        self.__class__ = OnMesen
        reset = self.lib.retro_reset

        def again():
            reset()
            self.boot, self.skip_film = self.count, True
        self.lib.retro_reset = again
        self.new_save(int(os.environ.get('FF4_SAVE_FILL', '0x60'), 0))
        self.lib.retro_reset()              # (the first frame has gone by without it)
        self.count = self.boot = 0

    def _env(self, cmd, data):
        cmd &= 0xFFFF
        if cmd == ENV_SET_MEMORY_MAPS and data:
            m = C.cast(data, C.POINTER(MemMap))[0]
            for i in range(m.num):
                d = m.descriptors[i]
                if d.ptr and d.len:
                    self.regions.append((d.start, d.len, d.ptr + d.offset))
            return True
        if cmd == ENV_GET_CAN_DUPE:
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        if cmd == ENV_SET_PIXEL_FORMAT:
            self.fmt = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        if cmd == ENV_GET_SYSTEM_DIRECTORY:
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._system.value
            return True
        if cmd == ENV_GET_SAVE_DIRECTORY:
            C.cast(data, C.POINTER(C.c_char_p))[0] = self._sysdir.value
            return True
        return False

    def _video(self, data, w, h, pitch):
        if data:
            self.frame = (C.string_at(data, pitch * h), w, h, pitch)

    def _audio(self, data, frames):
        if data and frames:
            buf = (C.c_int16 * (frames * 2)).from_address(data)
            peak = max(abs(buf[i]) for i in range(0, frames * 2, 16))
            self.audio_peak = max(self.audio_peak, peak)
        return frames

    def _state(self, port, device, index, id_):
        return 1 if port == 0 and device == 1 and id_ in self.held else 0

    FILM = range(126, 129)              # Advance's opening film (ex/intro9.asm) starts by then: START

    def run(self, n=1):
        for _ in range(n):
            if self.skip_film and self.count - self.boot in self.FILM:
                held, self.held = self.held, self.held | {BUTTONS["start"]}
                self.lib.retro_run()
                self.held = held
            else:
                self.lib.retro_run()
            self.count += 1

    def press(self, btn, frames=6):
        self.held.add(BUTTONS[btn])
        self.run(frames)
        self.held.discard(BUTTONS[btn])

    def _mem(self, kind):
        p = self.lib.retro_get_memory_data(kind)
        n = self.lib.retro_get_memory_size(kind)
        return C.string_at(p, n) if p and n else b""

    def new_save(self, fill):
        """The save memory as before the first save: whatever the emulator or the cartridge has there
        (snes9x: $60 all over). bytes, or one number for all of it."""
        p, n = self.lib.retro_get_memory_data(MEM_SAVE_RAM), self.lib.retro_get_memory_size(MEM_SAVE_RAM)
        if p and n:
            C.memmove(p, bytes([fill]) * n if isinstance(fill, int) else bytes(fill)[:n], n)

    def poke(self, addr, data):
        """Write bytes into work RAM (SNES: offset in $7E0000-$7FFFFF)."""
        p = self.lib.retro_get_memory_data(MEM_SYSTEM_RAM)
        C.memmove(p + addr, bytes(data), len(data))

    def wram(self):
        return self._mem(MEM_SYSTEM_RAM)

    def read(self, addr, n):
        """Bytes at a bus address, from the core's memory map (GBA: EWRAM
        0x02000000, IWRAM 0x03000000; ROM is not mapped)."""
        for start, length, ptr in self.regions:
            if start <= addr and addr + n <= start + length:
                return C.string_at(ptr + addr - start, n)
        raise ValueError(f"address {addr:#x} not mapped")

    def sram(self):
        return self._mem(MEM_SAVE_RAM)

    def save_state(self, path):
        """Write a core savestate (to resume a long test run later)."""
        lib = self.lib
        lib.retro_serialize_size.restype = C.c_size_t
        n = lib.retro_serialize_size()
        buf = C.create_string_buffer(n)
        if not lib.retro_serialize(buf, C.c_size_t(n)):
            raise RuntimeError("savestate failed")
        open(path, "wb").write(buf.raw)

    def load_state(self, path):
        """Load a savestate made by save_state (the ROM may be a newer build)."""
        self.skip_film = False
        data = open(path, "rb").read()
        buf = C.create_string_buffer(data, len(data))
        if not self.lib.retro_unserialize(buf, C.c_size_t(len(data))):
            raise RuntimeError("loading the savestate failed")

    def vram(self):
        return self._mem(MEM_VIDEO_RAM)

    def _plain(self, r, g, b):
        """The windows' 16 shades (ex/grad9.asm; its save ram $7F02) as the one colour they had
        before, which the tests look for; gradient.py sees them as they are (flat = False)."""
        s = self._mem(0)
        if len(s) < 0x8000:
            return r, g, b
        shades = np.frombuffer(bytes(s[0x7F02:0x7F22]), '<u2')
        base = (s[0x7F00] | s[0x7F01] << 8) ^ 0xA55A
        if not shades.any() or base > 0x7FFF:
            return r, g, b
        lut = np.zeros(32768, bool)
        lut[shades & 0x7FFF] = lut[base] = True
        m = lut[(b.astype(int) << 10 | g.astype(int) >> 3 << 5 | r)]
        r, g, b = r.copy(), g.copy(), b.copy()
        r[m], g[m], b[m] = 0, 0, 12
        return r, g, b

    def rgb(self):
        """The last frame as (width, height, RGB bytes)."""
        data, w, h, pitch = self.frame
        if np is not None and self.fmt != PIX_XRGB8888:      # (100 times faster, the same bytes)
            v = np.frombuffer(data, '<u2', count=h * pitch // 2 if len(data) >= h * pitch else len(data) // 2)
            if v.size == h * pitch // 2:
                v = v.reshape(h, pitch // 2)[:, :w]
                if self.fmt == PIX_RGB565:
                    r, g, b = v >> 11, v >> 5 & 0x3F, v & 0x1F
                    g = g << 2 | g >> 4
                else:
                    r, g, b = v >> 10 & 0x1F, v >> 5 & 0x1F, v & 0x1F
                    g = g << 3 | g >> 2
                if self.flat:
                    r, g, b = self._plain(r, g, b)
                return w, h, np.stack((r << 3 | r >> 2, g, b << 3 | b >> 2), -1).astype(np.uint8).tobytes()
        out = bytearray()
        for y in range(h):
            row = data[y * pitch:]
            for x in range(w):
                if self.fmt == PIX_XRGB8888:
                    b, g, r = row[4 * x], row[4 * x + 1], row[4 * x + 2]
                else:
                    v = row[2 * x] | row[2 * x + 1] << 8
                    if self.fmt == PIX_RGB565:
                        r, g, b = v >> 11, (v >> 5) & 0x3F, v & 0x1F
                        r, g, b = r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2
                    else:
                        r, g, b = (v >> 10) & 0x1F, (v >> 5) & 0x1F, v & 0x1F
                        r, g, b = r << 3 | r >> 2, g << 3 | g >> 2, b << 3 | b >> 2
                out += bytes((r, g, b))
        return w, h, bytes(out)

    def frame_png(self, path, flat=False):
        """as it is drawn; flat: as rgb() gives it to the tests"""
        was, self.flat = self.flat, self.flat and flat
        w, h, px = self.rgb()
        self.flat = was
        write_png(path, w, h, px)


class OnMesen(Retro):
    frame = property(lambda self: self.lib.picture(), lambda self, v: None)


def write_png(path, w, h, px):
    raw = b"".join(b"\0" + px[y * w * 3:(y + 1) * w * 3] for y in range(h))

    def chunk(tag, body):
        c = struct.pack(">I", len(body)) + tag + body
        return c + struct.pack(">I", zlib.crc32(tag + body))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw, 6)))
        f.write(chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom")
    ap.add_argument("--frames", type=int, default=600)
    ap.add_argument("--press", default="")
    ap.add_argument("--shot", default="")
    ap.add_argument("--wram", default="")
    ap.add_argument("--out", default="build/test")
    ap.add_argument("--core")
    ap.add_argument("--system")
    a = ap.parse_args()
    core = a.core or CORES[os.path.splitext(a.rom)[1].lower()]
    os.makedirs(a.out, exist_ok=True)
    presses = {}
    for item in filter(None, a.press.split(",")):
        f, b = item.split(":")
        presses.setdefault(int(f), []).append(b)
    shots = {int(f) for f in filter(None, a.shot.split(","))}
    emu = Retro(core, a.rom, a.out, a.system)
    held = {}
    for f in range(a.frames):
        for b in presses.get(f, []):
            held[BUTTONS[b]] = f + 6
        emu.held = {k for k, end in held.items() if f < end}
        emu.run()
        if f in shots:
            emu.frame_png(os.path.join(a.out, f"f{f}.png"))
    if a.wram:
        addr, n = (int(x, 16) for x in a.wram.split(":"))
        print(emu.wram()[addr:addr + n].hex())
    return 0


if __name__ == "__main__":
    sys.exit(main())
