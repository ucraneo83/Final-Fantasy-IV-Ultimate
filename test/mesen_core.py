"""Mesen in the place of the snes9x core, for every test that drives test/retro.py:

  FF4_CORE=mesen python3 -I test/<test>.py ...

(python3 -I keeps this variable; it does not read PYTHON*.) Lib has the calls of a libretro core that the
tests use; behind them is a Mesen without a window, driven over two named pipes by test/mesen_bridge.lua.
Mesen 2 as it is has no mapping for an 8 MB LoROM: this needs the build that has one (test/v3/mesen_play.py) and a
small host for it (mesenh HOME ROM SCRIPT SECONDS), its path in FF4U_MESEN_PY. Mesen is Sour's (GPL) and no part of
this project. The bridge follows Chrono Trigger Ultimate's (tests/emu_mesen.py). States of the two cannot be
exchanged. FF4_MESEN_LUA=file: more Lua, run beside the bridge (to watch writes and the like).
"""
import atexit
import ctypes as C
import gc
import io
import os
import select
import shutil
import struct
import subprocess
import tempfile
import time
import weakref

HOST = os.environ.get('FF4U_MESEN_PY', os.path.expanduser('~/emu/harness/mesenh-exlo-py'))
BRIDGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mesen_bridge.lua')
KINDS = {0: 'S', 2: 'W', 3: 'V'}                             # save ram, work ram, video ram


class Call:
    """one function; restype and argtypes can be set as with ctypes"""
    def __init__(self, f):
        self.f = f

    def __call__(self, *a):
        return self.f(*a)


LIVE = weakref.WeakSet()
atexit.register(lambda: [x.stop() for x in list(LIVE)])


class Lib:
    def __init__(self, owner, rom):
        self.owner, self.p, self.mem, self.old, self.fresh = owner, None, {}, {}, set()
        self.state, self.pic = None, None
        for name, f in dict(run=self._run, reset=self._reset, get_memory_data=self._data, get_memory_size=self._size,
                            serialize_size=self._ssize, serialize=self._save, unserialize=self._load,
                            unload_game=self.stop, deinit=self.stop).items():
            setattr(self, 'retro_' + name, Call(f))
        self.start(rom)

    # ---- the pipes
    def start(self, rom):
        gc.collect()                                         # (a Mesen no test has any more ends: 0.5 GB each)
        self.box = b = tempfile.mkdtemp(prefix='mesen_')
        LIVE.add(self)
        for d in ('/home/Saves', '/home/Firmware'):
            os.makedirs(b + d)
        d = bytearray(open(rom, 'rb').read())
        if len(d) == 0x800000:                               # the header where Mesen looks for it
            d[0x7FB0:0x8000] = d[0x407FB0:0x408000]
            d[0x7FD5] = 0x32
        open(b + '/t.sfc', 'wb').write(d)
        for n in ('cmd', 'out'):
            os.mkfifo(b + '/' + n)
        self.log = open(b + '/log', 'wb')
        lua = [open(f).read() for f in (BRIDGE, os.environ.get('FF4_MESEN_LUA')) if f]
        open(b + '/bridge.lua', 'w').write('\n'.join(lua))
        self.p = subprocess.Popen([HOST, b + '/home', b + '/t.sfc', b + '/bridge.lua', '86400'], stdout=self.log, stderr=self.log,
                                  env=dict(os.environ, BRIDGE=b, MESENH_RAM=os.environ.get('MESENH_RAM', 'zeros')))
        self.cmd, self.out = self._open('cmd', os.O_WRONLY), self._open('out', os.O_RDONLY)

    def _why(self, what):
        return RuntimeError(what + ': ' + open(self.box + '/log', errors='replace').read()[-600:])

    def _open(self, name, how):
        for _ in range(1200):
            if self.p.poll() is not None:
                break
            try:
                f = os.open(self.box + '/' + name, how | os.O_NONBLOCK)
                os.set_blocking(f, True)
                return f
            except OSError:
                time.sleep(.05)
        raise self._why('Mesen did not start')

    def __del__(self):
        self.stop()

    def stop(self):
        if not self.p:
            return
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()
        for f in (self.cmd, self.out):
            try:
                os.close(f)
            except OSError:
                pass
        shutil.rmtree(self.box, ignore_errors=True)
        self.p = None

    def send(self, line, data=b''):
        b = memoryview(line.encode() + b'\n' + data)
        while b:
            b = b[os.write(self.cmd, b):]

    def get(self, n):
        o = bytearray()
        while len(o) < n:
            if not select.select([self.out], [], [], 5)[0]:
                if self.p.poll() is not None:
                    raise self._why('Mesen has ended')
                continue
            b = os.read(self.out, min(1 << 20, n - len(o)))
            if not b:
                raise self._why('Mesen has ended')
            o += b
        return bytes(o)

    def blob(self):
        return self.get(struct.unpack('<I', self.get(4))[0])

    # ---- memory: copies here, read when asked for; what a test changed goes over before the next frame
    def _data(self, kind):
        if kind not in KINDS:
            return None
        if kind not in self.fresh:
            self.push()
            self.send(KINDS[kind])
            new = self.blob()
            if kind not in self.mem:
                self.mem[kind] = (C.c_ubyte * len(new))()
            C.memmove(self.mem[kind], new, len(new))
            self.old[kind] = new
            self.fresh.add(kind)
        return C.addressof(self.mem[kind])

    def _size(self, kind):
        return len(self.mem[kind]) if self._data(kind) else 0

    def push(self):
        for kind, c in ((2, 'w'), (0, 's'), (3, 'v')):
            if kind not in self.mem:
                continue
            new, old = bytes(self.mem[kind]), self.old[kind]
            if new == old:
                continue
            for a in range(0, len(new), 256):
                if new[a:a + 256] == old[a:a + 256]:
                    continue
                i, end = a, min(a + 256, len(new))
                while i < end:                               # (only the bytes that changed)
                    if new[i] == old[i]:
                        i += 1
                        continue
                    j = i
                    while j < end and new[j] != old[j]:
                        j += 1
                    self.send('%s %d %d' % (c, i, j - i), new[i:j])
                    i = j
            self.old[kind] = new

    def went(self):
        self.fresh.clear()
        self.pic = self.state = None

    # ---- the calls
    def _run(self):
        self.push()
        self.send('run 1 %d' % sum(1 << k for k in self.owner.held))
        self.went()

    def _reset(self):
        self.push()
        self.send('reset')
        self.went()

    def _ssize(self):
        self.push()
        self.send('save')
        self.state = self.blob()
        return len(self.state) + 4

    def _save(self, buf, n):
        d = self.state or (self._ssize() and self.state)
        C.memmove(buf, struct.pack('<I', len(d)) + d, len(d) + 4)
        return True

    def _load(self, buf, n):
        d = C.string_at(buf, getattr(n, 'value', n))
        d = d[4:4 + struct.unpack('<I', d[:4])[0]]
        self.push()
        self.send('load %d' % len(d), d)
        good = self.get(1) == b'1'
        self.went()
        return good

    def picture(self):
        """as snes9x's core gives it: 256 x 224, 16 bits a dot"""
        if self.pic is None:
            import numpy as np
            from PIL import Image
            self.push()
            self.send('p')
            a = np.asarray(Image.open(io.BytesIO(self.blob())).convert('RGB'))
            k = a.shape[1] // 256
            a = a[::k, ::k]
            if len(a) > 224:                                 # Mesen shows the 239 lines a television could
                a = a[(len(a) - 224) // 2:][:224]
            v = (a >> 3).astype(np.uint16)
            v = v[..., 0] << 11 | v[..., 1] << 6 | v[..., 1] >> 4 << 5 | v[..., 2]
            self.pic = (v.astype('<u2').tobytes(), 256, len(a), 512)
        return self.pic
