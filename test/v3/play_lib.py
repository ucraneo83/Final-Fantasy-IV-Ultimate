"""A play-through with every frame checked (opening_play.py, mist_play.py):
- each character on a map has the shape of a whole GBA frame (or its mirror);
- a portrait changes no character on the screen;
- in battle: no text tiles in BG1's lower map while the monsters slide in, the
  names of the party and their "/" stay as they were first drawn;
- the cells outside a map are its fill tile;
- an open dialogue box holds its colour, text and the speaker's portrait, whole
  and always the same, and nothing else.
A picture of each fault (build/test/v3/pool/<name>_bad_*.png), and contact
sheets of the whole way to look at (<name>_sheet_*.png).

  p = Player('mist', rom=...)          # runs the emulator; p.e, p.w (Walker)
  p.go(map, [(x, y), ...]); p.world(x, y); p.idle(); p.save('mist1')
  p.done()                             # -> "-> ok" or the faults
"""
import os
import sys
import zlib
from collections import deque
sys.path.insert(0, 'test')
sys.path.insert(0, 'test/v3')
sys.path.insert(0, 'tools')
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from retro import Retro, CORES  # noqa: E402
import walk  # noqa: E402
import walk_steps_lib as ws  # noqa: E402
from btn_pics import TILE  # noqa: E402

OUT = 'build/test/v3/pool/'
FACE_SHOWN = 0x1AF55
FACE_FLIP = 0x1AF5A                     # 2: the next page turns with the next nmi


class Player:
    def __init__(self, name, rom='rom/ff4u.sfc', assist=True, battles=False):
        self.name, self.rom = name, rom
        self.crc = '%08x' % zlib.crc32(open(rom, 'rb').read())
        for f in os.listdir(OUT):
            if f.startswith((name + '_bad_', name + '_sheet_')):
                os.remove(OUT + f)
        self.e = Retro(CORES['.sfc'], rom, 'build/test/v3')
        self.real, self.e.run = self.e.run, self.run
        self.known = ws.all_shapes()
        self.found, self.n, self.last, self.plain = {}, 0, None, {}
        self.off, self.tiles, self.worlds, self.hid, self.outside = {}, {}, 0, 0, 0
        self.calm = self.fights = self.looks = self.shifts = 0
        self.fight, self.sheet, self.sheets, self.every = None, [], 0, 90
        self.w = walk.Walker(self.e, log=lambda *a: None, battles=battles, assist=assist)
        self.checks = True
        self.boxed = self.faced = self.unlike = 0
        self.faces = {}
        self.edge = None
        self.maps = {}
        self.names = {}                      # (line, party): the names, one battle after another

    # -- the emulator, watched ------------------------------------------------
    def run(self, n=1):
        for _ in range(n):
            self.real(1)
            self.n += 1
            if self.checks and self.n % 2 == 0:
                self.check()
            if self.n % self.every == 0:
                self.shot()

    def shot(self):
        a = ws.picture(self.e)
        if a.max() < 40:
            return
        self.sheet.append((self.n, a[:224:2, ::2].copy()))
        if len(self.sheet) == 96:
            self.flush()

    def flush(self):
        if not self.sheet:
            return
        o = Image.new('RGB', (12 * 130, 8 * 124))
        d = ImageDraw.Draw(o)
        for k, (n, a) in enumerate(self.sheet):
            o.paste(Image.fromarray(a), ((k % 12) * 130, (k // 12) * 124 + 11))
            d.text(((k % 12) * 130, (k // 12) * 124), str(n), fill='yellow')
        o.save(OUT + '%s_sheet_%02d.png' % (self.name, self.sheets))
        self.sheets += 1
        self.sheet = []

    def where(self):
        W = self.e.wram()
        return '%d:%03x %d,%d' % (W[0x1700], W[0x1701] << 8 | W[0x1702], W[0x1706], W[0x1707])

    def note(self, kind, key, text):
        if (kind, key) not in self.found:
            self.found[(kind, key)] = text
            self.e.frame_png(OUT + '%s_bad_%02d.png' % (self.name, len(self.found)))
            print('BAD ', kind, text, 'at', self.where(), 'frame', self.n, flush=True)

    def check(self):
        W = self.e.wram()
        if self.n % 32 == 0:                                 # (Rosa came back in Zot as 64 other bytes)
            who = [W[0x1000 + 64 * k] & 0x3F for k in range(5)]
            if any(c > 21 for c in who):
                self.note('party', tuple(who), 'the party is %s' % who)
        if self.fighting(W):
            self.calm = 0
            return self.battle(W)
        self.calm += 1                                       # (a flash is not the end of a fight)
        if self.calm > 30:
            self.fight = None
        if self.treasure() or self.plain_blue():             # (the menu's screen)
            self.last = None
            return
        if W[0x1700] < 3 and self.n % 16 == 0 and max(self.e.rgb()[2]) > 200:
            self.world_tiles(W)
        if W[0x1700] != 3 or max(self.e.rgb()[2]) < 100 or W[0x203] == 0x13:   # ($13: the ending's own scenes)
            self.last = None
            self.plain.clear()
            return
        self.field(W)

    def fighting(self, W):
        if W[0x1DE80] | W[0x1DE81] << 8 != 0x5642:
            return False                                     # (it stays after a battle:
        v = self.e.vram()                                    # the party's window is there?)
        if [v[2 * q] for q in (0x7041, 0x704C, 0x704D, 0x705E, 0x7181, 0x719E)] != [11, 12, 11, 12, 13, 15]:
            return False
        a = ws.picture(self.e)                               # (and in the picture, one blue)
        return a.shape[0] >= 216 and a[204, 150, 2] > 40 and a[204, 150, :2].max() < 16 and \
            all(len({bytes(a[y, x]) for x in (150, 175, 200, 225)}) == 1 for y in (210, 212))   # (a gradient)

    def treasure(self):
        """the treasure screen after a battle: a menu's tiles in vram (a map may leave them there) and
        the first window's frame, lines 1 and 29 (until 2026-12-26 by its one blue: it has a gradient
        now, and in a fade no colour is the same)"""
        if bytes(self.e.vram()[0x8E40:0x8E60]) != TILE:
            return False
        a = ws.picture(self.e).astype(int)                   # (grey, the frame's, in any fade)
        return all(np.ptp(a[y, 12]) < 9 and a[y, 12].min() > 0 and (a[y, 12:232] == a[y, 12]).all() for y in (1, 29))

    def plain_blue(self):
        """a screen of one blue: the prophecy's, nobody stands on it"""
        a = ws.picture(self.e)
        c = a[60, 200]
        return c[2] > 60 and c[0] < 30 and c[1] < 30 and (a[::7, ::7] == c).all(-1).mean() > 0.55

    def box(self, W):
        """the open dialogue box (x 4-235, lines 21-88)"""
        if W[0x6DF] != 8 or W[0x6B1] == 0 or W[0x6CA] or W[0x700 - 0x80] not in (0x0F, 0, 15):
            self.boxed = 0
            return
        self.boxed += 1
        if self.boxed < 4:
            return
        pic = ws.picture(self.e)
        edge = pic[[16, 17, 18, 88, 89, 90], 8:232].astype(int)      # its border: always the same lines
        if self.edge is None and edge[1].min() > 230:        # (not a fade's flat colour)
            self.edge = edge
        elif self.edge is not None and (np.abs(edge - self.edge).sum(-1) > 60).sum() > 20:
            self.note('border', self.w.pos()[0] if self.w else 0, 'the box\'s border')
        a = pic[21:89, 4:236].astype(int)
        c = a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]
        if self.boxed == 4:
            v, n = np.unique(c, return_counts=True)
            self.ground = v[n.argmax()]
        odd = c != self.ground
        for t in (0xF8F8F8, 0x707070, 0):                    # the text, its shadow
            odd &= c != t
        if W[0x1700] == 3 and W[0x1701] << 8 | W[0x1702] == 0x24:
            odd &= c != 0x202020                             # (the text over Baron's sky, no
                                                             # window: its shadow; crawl.py)
        face, stage = W[FACE_SHOWN], W[FACE_SHOWN + 1]
        # a page without a portrait: the window's tiles are put back (FACE_MASK
        # 0) soon after it is shown, not only when the box closes
        self.masked = getattr(self, 'masked', 0) + 1 if W[FACE_FLIP + 2] and not face and not stage \
            and not W[FACE_FLIP] else 0
        if self.masked == 8:
            self.note('box', 'mask', 'a page without a portrait keeps the portrait\'s window')
        port = odd[0:32, 4:36].copy()
        odd[0:32, 4:36] = False
        n = int(odd.sum())
        if n > 6:
            ys, xs = np.nonzero(odd)
            self.note('box', (int(xs.min()) // 8, int(ys.min()) // 8), '%d pixels of something else at %d-%d, %d-%d' % (
                n, xs.min() + 4, xs.max() + 4, ys.min() + 21, ys.max() + 21))
        if not face or stage:
            self.faced = 0
            self.wait = getattr(self, 'wait', 0) + 1 if not face and W[FACE_FLIP] == 2 else 0
            if port.sum() > 6 and not face and self.wait != 1:   # (one frame: the old page, whole, until it turns)
                self.note('box', 'port', '%d pixels where a portrait was' % port.sum())
            return
        self.faced += 1
        if self.faced < 4:
            return
        key = (face, bytes(W[0x1001 + 0x40 * k] & 15 for k in range(5)))
        look = c[0:32, 4:36]
        ref = self.faces.setdefault(key, look.copy())
        d = int((ref != look).sum())
        self.unlike = self.unlike + 1 if d > 20 else 0       # (one frame less as the box closes)
        if self.unlike > 2:
            self.note('face', (key, d // 100), 'portrait %d: %d pixels unlike before' % (face, d))

    def globes(self):
        """the two pictures of the whale's flight (tools/gba_flight.py)"""
        import re
        if 'globes' not in self.maps:
            m = re.search(r'FlightPic9:\n((?:\s+\.byte[^\n]*\n)+)', open('build/u/flight9.asm').read())
            b = np.array([int(v, 16) for v in re.findall(r'\$([0-9a-fA-F]{2})', m[1])], np.uint8)
            self.maps['globes'] = b.reshape(2, 0x4000)
        return self.maps['globes']

    def world_tiles(self, W):
        """the world's tiles in vram stay those first seen (water moves: a few)"""
        t = np.frombuffer(bytes(self.e.vram()), np.uint8)[1:0x8000:2].copy()
        if any((t != g).sum() < 4000 for g in self.globes()):    # (the flight between the worlds)
            return
        old = self.tiles.setdefault(W[0x1700], t)
        d = int((old != t).sum())
        if d <= 1200:
            self.worlds = 0
        else:
            self.worlds += 1
            if self.worlds == 4:                             # (not a battle's or a map's first frames)
                self.note('world', W[0x1700], "%d bytes of the world's tiles changed" % d)

    def field(self, W):
        self.box(W)
        oam, v = bytes(W[0x300:0x500]), bytes(self.e.vram())
        prev, self.last = self.last, oam
        if self.n % 8 == 0:
            self.layers(W, v)
            self.seen(W)
        if self.n % 64 == 0 and W[0x1CBA4] and W[0x6B1] == 0:
            self.edges(W)
        if prev is None:
            return
        face, pic = W[FACE_SHOWN], None
        for n in list(range(12)) + ['lead']:
            ents = ws.LEAD if n == 'lead' else (64 + 2 * n, 65 + 2 * n, 96 + 2 * n, 97 + 2 * n)
            ma, mb = ws.drawn(prev, v, ents), ws.drawn(oam, v, ents)
            if ma is None or mb is None:
                continue
            ka, kb = ma.tobytes(), mb.tobytes()
            if ma.any() and ka not in self.known and kb not in self.known:
                self.note('shape', kb, 'sprite %s: not a GBA frame' % n)
            s = [oam[4 * k:4 * k + 4] for k in ents]
            if ka != kb or s != [prev[4 * k:4 * k + 4] for k in ents]:
                continue
            x0, y0 = min(q[0] for q in s), min(q[1] for q in s) + 1
            if y0 < 80 or y0 > 206 or x0 > 238:
                continue
            mb = mb.copy()
            mb[:max(0, 94 - y0)] = False
            if mb.sum() < 30:
                continue
            if pic is None:
                pic = ws.picture(self.e)
            cut = pic[y0:y0 + 16, x0:x0 + 16][mb]
            key = (n, bytes(b''.join(s)))
            if not face:
                self.plain[key] = cut
            elif key in self.plain and len(self.plain[key]) == len(cut):
                d = (np.abs(self.plain[key].astype(int) - cut.astype(int)).sum(-1) > 24).mean()
                if d > 0.3:
                    self.note('portrait', (self.w.pos()[0], n), 'sprite %s changes (%d%%)' % (n, 100 * d))

    def seen(self, W):
        """the party, on the screen's middle, is to be seen (400 frames without:
        nobody was, on the maps with a far floor, until 2026-12-22)"""
        objs = [k for k in range(128) if 108 <= W[0x300 + 4 * k] <= 124 and 100 <= W[0x301 + 4 * k] <= 118]
        if not objs or W[0x6DF] or max(self.e.rgb()[2]) < 200:
            return
        if self.w.pos() == (0x24, 15, 26):                   # (Baron's gate: under its arch, as on Advance)
            return
        cols = set()
        for k in objs:
            p = W[0x303 + 4 * k] >> 1 & 7
            for i in range(1, 16):
                c = W[0xDDB + 32 * p + 2 * i] | W[0xDDC + 32 * p + 2 * i] << 8
                cols.add((c & 31, c >> 5 & 31, c >> 10 & 31))
        x0 = min(W[0x300 + 4 * k] for k in objs)             # (where it stands: an event's camera may be
        y0 = min(W[0x301 + 4 * k] for k in objs) + 1         # between two cells)
        a = ws.picture(self.e)[y0:y0 + 16, x0:x0 + 16].reshape(-1, 3) >> 3
        n = sum(tuple(int(v) for v in q) in cols for q in a)
        self.hid = self.hid + 1 if n < 30 else 0
        if self.hid == 50:
            self.note('seen', self.w.pos()[0], 'the party is not to be seen')

    def layers(self, W, v):
        """a map drawn from the GBA: the tiles of both layers in vram around the
        party are those of its layouts (BG1 $7f5c71, layer A beside it at +$80)"""
        if not W[0x1CBA4]:
            return
        w = np.frombuffer(bytes(W[0x14400:0x14C00]), '<u2').reshape(4, 256)      # FORM9: TL TR BL BR
        lay = np.frombuffer(bytes(W[0x15C71:0x19C71]), np.uint8).reshape(64, 256)
        vm = np.frombuffer(v, '<u2')
        for name, off, base, mask, on in (('front', 0, 0x1800, 31, True),
                                          ('back', 0x80, 0x3000, 63, (W[0x1CBD0] | W[0x1CBD1] | W[0x1CBD2]) and
                                           not W[0x19FF2])):         # (a far floor: far_floor.py)
            if not on:
                continue
            bad = []
            for y in range(W[0x1707] - 6, W[0x1707] + 6):
                for x in range(W[0x1706] - 6, W[0x1706] + 7):
                    c = lay[y & 63, (x & 63) + off if off else x & 255]
                    for q in range(4):
                        tx, ty = 2 * x + (q & 1), 2 * y + (q >> 1)
                        at = base + (ty & 31) * 32 + (tx & 31) + (0x400 if tx & 32 else 0) + \
                            (0x800 if ty & 32 & mask else 0)
                        if vm[at] != w[q, c]:
                            bad.append((x, y))
                            break
            if len(bad) > 3:
                self.off[name] = self.off.get(name, 0) + 1
                if self.off[name] == 8:                      # (64 frames: not a wipe's or a step's)
                    self.note('layer', (self.w.pos()[0], name), 'the %s layer: %d cells are not the map\'s, as %s'
                              % (name, len(bad), bad[0]))
            else:
                self.off[name] = 0

    def edges(self, W):
        fill, w, h = W[0xFDF] & 0x7F, W[0x1CBA2], W[0x1CBA3]
        B = np.frombuffer(bytes(W[0x15C71:0x19C71]), np.uint8).reshape(64, 256)
        bad = int((B[:, 240:] != fill).sum()) + (int((B[h:, :w] != fill).sum()) if h < 64 else 0)
        self.outside = self.outside + 1 if bad else 0              # (the treasure list borrows this memory)
        if self.outside == 8:
            self.note('edge', self.w.pos()[0], '%d cells outside the map' % bad)

    def battle(self, W):
        if self.fight is None:                               # (its window has come up; until 2026-12-23 this
            self.fight = {'up': self.n - 6, 'ref': {}}       # waited for black pictures that fighting() never
            self.fights += 1                                 # let through: nothing below was looked at)
        F = self.fight
        self.looks += 1
        t, v = self.n - F['up'], bytes(self.e.vram())
        if t < 36:
            m = [v[k:k + 2] for k in range(0x6800 * 2, 0x6A40 * 2, 2)]   # (what flying monsters scroll in from;
                                                                         # a long list of names takes $6C00 on)
            blank = max(set(m), key=m.count)
            if any(x != blank for x in m):
                self.note('fade', 0, 'text tiles in the monsters\' map')
        elif t > 44:
            self.shifted(W, F)
            party = bytes(W[0x2000 + 0x80 * k] & 0x3F for k in range(5))
            for k in range(5):

                def cell(x):
                    q = v[2 * (0x7040 + 0x40 * k + x)] | v[2 * (0x7040 + 0x40 * k + x) + 1] << 8
                    q = 2 * (0x5000 + 8 * (q & 0x3FF))
                    return v[q:q + 16]
                look = b''.join(cell(x) for x in range(14, 20))
                ref = F['ref'].setdefault((k, party), {'looks': [], 'last': None, 'run': 0})
                if look == ref['last']:              # (a change that stays a while)
                    ref['run'] += 1
                else:
                    ref['last'], ref['run'] = look, 0
                if ref['run'] == 6 and look not in ref['looks']:
                    first = self.names.setdefault((k, party), look)
                    if look != first and any(look) and any(first):
                        self.note('names', (k, party), 'the name in line %d is not the last battles\'' % k)
                    ref['looks'].append(look)
                    if len(ref['looks']) > 1 and any(look) and len(set(look)) > 3:
                        self.note('name', (k, look), 'the name in line %d changed' % k)

    def shifted(self, W, F):
        """a boss that changes is hidden by its layer's scroll ($7e7614: 0 to
        $90): only the background is to be seen under it, as before (the
        text's tiles were, as a map, under Dr. Lugae, until 2026-12-23)"""
        v = W[0x7614] | W[0x7615] << 8
        a = ws.picture(self.e)[128:138, 8:176].astype(int)
        if v < 4:
            F['ground'] = a
        elif 0x78 <= v < 0xA0 and F.get('ground') is not None:
            self.shifts += 1
            d = (np.abs(a - F['ground']).sum(-1) > 60).mean()
            if d > 0.1:
                self.note('shift', int(10 * d), 'something under the battlefield as a boss changes (%d%%)' % (100 * d))

    # -- the way --------------------------------------------------------------
    def revive(self):
        """nobody left standing (the last one went by the story; help_battle
        gives the others HP but not their life): as a player does with a tent"""
        W = self.e.wram()
        if self.fighting(W) or not self.w.assist or max(self.e.rgb()[2]) < 9:
            return
        here = [0x1000 + 64 * k for k in range(5) if W[0x1000 + 64 * k] & 0x3F]
        if here and all(W[r + 3] & 0x80 for r in here):
            print('nobody stands: revived at', self.where(), flush=True)
            for r in here:
                self.e.poke(r + 3, bytes([W[r + 3] & 0x7F]))

    def idle(self, limit=600):
        """battles fought (random ones leave the field's control flag set), then
        events until the player has control"""
        self.revive()
        listed = 0
        for _ in range(12):
            for k in range(20000):
                W = self.e.wram()
                if self.fighting(W):
                    if self.w.assist:
                        self.w.help_battle(W)
                    if not self.w.battler.tick():
                        if k % 6 == 5:
                            self.e.press('a', 3)
                        self.e.run(4)
                elif self.treasure():                        # Take all, End
                    listed += 1                              # (b, b: out of Trade, where a
                    self.e.press('b' if listed > 8 and listed % 8 < 2 else 'a', 3)   # step's button led)
                    self.e.run(30)
                    if listed == 80:
                        self.note('route', 'treasure', 'the treasure list does not close')
                        raise SystemExit(1)
                elif max(self.e.rgb()[2]) < 9:               # (a fade)
                    self.e.run(4)
                    if k > 400:
                        break
                else:
                    break
            r = self.w.idle(limit=limit)
            self.e.run(10)
            if not self.fighting(self.e.wram()) and not self.treasure() and max(self.e.rgb()[2]) > 8:
                break
        return r

    def go(self, m, exits, wait=60, tries=30):
        """to each of the cells in turn, until one leads out of map m; fights
        and events on the way"""
        for x in exits:
            last, asides = None, 0
            for _ in range(tries):
                self.idle()
                if self.w.pos()[0] != m or self.e.wram()[0x1700] != 3 or self.w.pos()[1:] == tuple(x):
                    break
                if not self.w.go(*x) and not self.fighting(self.e.wram()) and max(self.e.rgb()[2]) > 8 \
                        and self.w.path(*x) is None:
                    print('no way to', x, 'from', self.where())
                    break
                if self.w.pos() == last and asides < 8:      # (then it is a door, or a wall)
                    self.aside(*x, 150 + 150 * asides)
                    asides += 1
                last = self.w.pos()
        self.idle()
        self.e.run(wait)
        print('from %03x ->' % m, self.where(), flush=True)
        return self.w.pos()

    def aside(self, gx, gy, wait=150):
        """someone in a dead end ahead comes out only when the party makes room
        (a dwarf in a stairwell, 2026-12-23): some cells back, and a wait"""
        m, x, y = self.w.pos()
        far = [(len(w), c) for c in ((x + dx, y + dy) for dx in range(-4, 5) for dy in range(-4, 5))
               for w in [self.w.path(*c)] if w and 3 <= len(w) <= 6 and
               len(self.w.path(gx, gy) or ()) < len(w) + abs(c[0] - gx) + abs(c[1] - gy)]
        if far:
            self.w.go(*min(far)[1], tries=1)
            self.idle()
            self.e.run(wait)

    def leave(self, m):
        """out of a room by the door to the map before (property byte 1, bit
        4), stepping off it first if the party stands there"""
        def cells(on):
            W, out = self.e.wram(), []
            for y in range(64):
                for x in range(W[0x1CBA2] or 32):
                    t = W[walk.LAYOUT + y * 256 + x]
                    if t and bool(W[walk.PROP + 2 * t + 1] & 0x10) == on and (on or W[walk.PROP + 2 * t] & 3):
                        w = self.w.path(x, y)
                        if w:
                            out.append((len(w), x, y))
            return [c[1:] for c in sorted(out)]
        W = self.e.wram()
        t = W[walk.LAYOUT + W[0x1707] * 256 + W[0x1706]]
        if W[walk.PROP + 2 * t + 1] & 0x10:
            off = cells(False)
            if off:
                self.w.go(*off[0])
        out = cells(True)
        if not out:
            print('no door to leave by from', self.where())
            return None
        return self.go(m, out[:1])

    def world_path(self, gx, gy):
        """on foot over the world map (field/move.asm: the cells share a bit
        of $41), off its entrances; in the 64 rows around the party"""
        import re
        W = self.e.wram()
        b = bytes(int(x, 16) for x in re.findall(r'\$([0-9a-fA-F]{2})\b', open(
            'field/data/world_triggers%d.asm' % (W[0x1700] + 1)).read()))
        gates = {(b[i], b[i + 1]) for i in range(0, len(b) - 4, 5)} - {(gx, gy)}
        x0, y0, mask = W[0x1706], W[0x1707], self.mask()

        def prop(x, y):
            return W[walk.PROP + 2 * W[walk.LAYOUT + (y & 63) * 256 + x]] & 0x41
        prev, q = {(x0, y0): None}, deque([(x0, y0)])
        best = (abs(x0 - gx) + abs(y0 - gy), (x0, y0))
        while q:
            c = q.popleft()
            best = min(best, (abs(c[0] - gx) + abs(c[1] - gy), c))
            if c == (gx, gy):
                break
            for dx, dy in walk.DIRS:
                n = ((c[0] + dx) & mask, (c[1] + dy) & mask)
                if n in prev or n in gates or abs(n[1] - y0) > 29 or not prop(*n) & prop(*c):
                    continue
                prev[n] = c
                q.append(n)
        c, out = best[1], []                                 # (as near as it gets)
        while prev[c]:
            out.append(c)
            c = prev[c]
        return out[::-1]

    def world(self, gx, gy, tries=60):
        """walk there on the world map, fighting on the way"""
        w0 = self.e.wram()[0x1700]
        for _ in range(tries):
            self.idle(900)
            W = self.e.wram()
            if W[0x1700] != w0 or (W[0x1706], W[0x1707]) == (gx, gy):
                break
            way = self.world_path(gx, gy)
            if not way:
                print('no way to %d,%d from %s' % (gx, gy, self.where()))
                break
            for nx, ny in way[:24]:
                W = self.e.wram()
                d = walk.DIRS.get((nx - W[0x1706], ny - W[0x1707]))
                if d is None or W[0x1700] != w0 or self.fighting(W) or not self.w.step(d):
                    break
        self.idle(900)
        self.e.run(60)
        print('world ->', self.where(), flush=True)
        return self.w.pos()

    def mask(self):
        """the moon is 64 cells round, the others 256 (field/move.asm)"""
        return 63 if self.e.wram()[0x1700] == 2 else 255

    def props(self, w):
        """the movement bits of every cell of world w (tools/gba_world.py's)"""
        import re
        if w not in self.maps:
            t = open('build/u/world9.asm').read()

            def data(name):
                m = re.search(r'^%s:\n((?:\s+\.byte[^\n]*\n)+)' % name, t, re.M)
                return bytes(int(v, 16) for v in re.findall(r'\$([0-9a-fA-F]{2})', m[1]))
            pr, out, two = data('WorldProp9_%d' % w), [], []
            for y in range(64 if w == 2 else 256):
                r, i, row, sec = data('WorldRow9_%d_%d' % (w, y)), 0, [], []
                while i < len(r):
                    n, v = (r[i + 1] + 1, r[i + 2]) if r[i] == 0xFF else (1, r[i])
                    row += [pr[2 * v]] * n
                    sec += [pr[2 * v + 1]] * n
                    i += 3 if r[i] == 0xFF else 1
                out.append(row)
                two.append(sec)
            self.maps[w], self.maps[w, 1] = out, two
        return self.maps[w]

    def hover(self, gx, gy, tries=40):
        """aboard the hovercraft to the landing nearest (gx, gy) on foot, and
        off it (field/move.asm VehiclePassBit: $10; LandHover: 1)"""
        W = self.e.wram()
        P, mask = self.props(W[0x1700]), self.mask()

        def spread(starts, ok):
            prev, q = {c: None for c in starts}, deque(starts)
            while q:
                c = q.popleft()
                for dx, dy in walk.DIRS:
                    n = ((c[0] + dx) & mask, (c[1] + dy) & mask)
                    if n not in prev and ok(c, n):
                        prev[n] = c
                        q.append(n)
            return prev
        foot = list(spread([(gx, gy)], lambda c, n: P[n[1]][n[0]] & P[c[1]][c[0]] & 0x41))
        for _ in range(tries):
            self.idle(900)
            W = self.e.wram()
            here = (W[0x1706], W[0x1707])
            way = spread([here], lambda c, n: P[n[1]][n[0]] & 0x10)
            goal = next((c for c in foot if c in way and P[c[1]][c[0]] & 1 and c != (gx, gy)), None)
            if goal is None:
                print('no landing for %d,%d from %s' % (gx, gy, self.where()))
                return False
            if goal == here:
                break
            path = [goal]
            while way[path[-1]] is not None:
                path.append(way[path[-1]])
            for nx, ny in path[::-1][1:25]:
                W = self.e.wram()
                d = walk.DIRS.get((nx - W[0x1706], ny - W[0x1707]))
                if d is None or W[0x1704] != 3 or self.fighting(W) or not self.w.step(d):
                    break
        self.e.press('a', 4)
        self.e.run(60)
        print('landed', self.where(), 'vehicle', self.e.wram()[0x1704], flush=True)
        return self.e.wram()[0x1704] == 0

    def board(self):
        """on foot to the hovercraft and aboard"""
        W = self.e.wram()
        self.world(W[0x1719], W[0x171A])
        self.e.press('a', 4)
        self.e.run(90)
        print('aboard' if self.e.wram()[0x1704] == 3 else 'not aboard', self.where(), flush=True)
        return self.e.wram()[0x1704] == 3

    def meet(self, m, who, tries=40):
        """up to one of the people `who` (their places in the map's list), who
        wander, and talk"""
        for _ in range(tries):
            self.idle(300)
            W = self.e.wram()
            if W[0x1700] != 3 or self.w.pos()[0] != m:
                return True
            w = W[0x1CBA2] or 32
            at = [(i % w, i // w) for i in range(64 * w) if W[0x14C00 + i] & 0x7F in who and 0x80 <= W[0x14C00 + i] < 0xFF]
            ways = []
            for x, y in at:
                for d, (dx, dy) in (('up', (0, 1)), ('down', (0, -1)), ('left', (1, 0)), ('right', (-1, 0))):
                    c = (x + dx, y + dy)
                    q = [] if c == (W[0x1706], W[0x1707]) else self.w.path(*c)
                    if q is not None:
                        ways.append((len(q), d, q))
            if not ways:
                self.e.run(60)
                continue
            n, d, q = min(ways)
            for nx, ny in q[:max(1, n - 3)]:                 # (near him, look again)
                W = self.e.wram()
                s = walk.DIRS.get((nx - W[0x1706], ny - W[0x1707]))
                if s is None or not self.w.step(s):
                    break
            if n <= 1:
                self.talk(d, 1500)
        return False

    # vehicles in the air: 2 the black chocobo (lands in woods), 4 the
    # Enterprise, 5 the Falcon (field/vehicle.asm); where each stands
    AT = {2: 0x1713, 3: 0x1719, 4: 0x171D, 5: 0x1721, 6: 0x1725}

    def fly(self, gx, gy, tries=60):
        """aboard, to the landing nearest (gx, gy) on foot, and down"""
        W = self.e.wram()
        v, P = W[0x1704], self.props(W[0x1700])
        Q, mask = self.maps[W[0x1700], 1], self.mask()
        bit = {2: 0x04, 4: 0x20, 5: 0x20, 6: 0x80}[v]
        if v == 5 and W[0x1700] == 1 and W[0x1287] & 2 or v == 4 and W[0x1700] == 1 and W[0x1281] & 4:
            bit = 0x02                                      # over the lava too, once Cid has seen to it
        lands = (lambda c: P[c[1]][c[0]] & 0x08) if v == 2 else (lambda c: Q[c[1]][c[0]] & 0x10)

        def spread(starts, ok):
            prev, q = {c: None for c in starts}, deque(starts)
            while q:
                c = q.popleft()
                for dx, dy in walk.DIRS:
                    n = ((c[0] + dx) & mask, (c[1] + dy) & mask)
                    if n not in prev and ok(c, n):
                        prev[n] = c
                        q.append(n)
            return prev
        foot = list(spread([(gx, gy)], lambda c, n: P[n[1]][n[0]] & P[c[1]][c[0]] & 0x41))
        for _ in range(tries):
            self.idle(600)
            W = self.e.wram()
            here = (W[0x1706], W[0x1707])
            way = spread([here], lambda c, n: P[n[1]][n[0]] & bit)
            goal = next((c for c in foot if c in way and P[c[1]][c[0]] & 1 and lands(c) and c != (gx, gy)), None)
            if goal is None:
                print('no landing for %d,%d from %s' % (gx, gy, self.where()))
                return False
            if goal == here:
                break
            path = [goal]
            while way[path[-1]] is not None:
                path.append(way[path[-1]])
            for nx, ny in path[::-1][1:40]:
                W = self.e.wram()
                d = walk.DIRS.get((nx - W[0x1706], ny - W[0x1707]))
                if d is None or W[0x1704] != v or not self.w.step(d):
                    break
        self.e.press('a', 4)
        self.e.run(260)
        W = self.e.wram()
        print('down' if W[0x1704] == 0 else 'NOT down', self.where(), flush=True)
        if W[0x1704]:
            self.note('route', 'fly%d%d' % (gx, gy), 'vehicle %d did not land' % v)
        return W[0x1704] == 0

    def over(self, gx, gy, tries=40):
        """in the air, to that very cell"""
        for _ in range(tries):
            self.idle(600)
            W = self.e.wram()
            dx, dy = gx - W[0x1706], gy - W[0x1707]
            if not dx and not dy:
                break
            h = (self.mask() + 1) // 2
            dx, dy = (dx + h) % (2 * h) - h, (dy + h) % (2 * h) - h       # (the world is round)
            for d in ['right' if dx > 0 else 'left'] * abs(dx) + ['down' if dy > 0 else 'up'] * abs(dy):
                if not self.w.step(d):
                    break
        print('over', self.where(), flush=True)

    def aboard(self, v):
        """on foot to vehicle v, and up"""
        W = self.e.wram()
        self.world(W[self.AT[v]], W[self.AT[v] + 1])
        self.e.press('a', 4)
        self.e.run(200)
        ok = self.e.wram()[0x1704] == v
        print('up' if ok else 'NOT up', self.where(), flush=True)
        if not ok:
            self.note('route', 'aboard%d' % v, 'not aboard vehicle %d' % v)
        return ok

    def talk(self, d, limit=900):
        self.e.press(d, 2)
        self.e.run(12)
        self.e.press('a', 4)
        self.e.run(40)
        self.idle(limit)
        self.e.run(30)

    def save(self, tag):
        self.e.save_state(OUT + 'play_%s_%s.state' % (self.crc, tag))

    def load(self, tag):
        f = OUT + 'play_%s_%s.state' % (self.crc, tag)
        if not os.path.exists(f):
            return False
        self.real(2)
        self.e.load_state(f)
        self.real(2)
        self.last = self.fight = None
        self.plain.clear()
        return True

    def done(self):
        self.flush()
        print('%d frames, %d fights (%d looks, %d with a boss hidden)' % (self.n, self.fights, self.looks, self.shifts))
        print('-> ok' if not self.found else '-> %d BAD' % len(self.found))
