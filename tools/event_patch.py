"""Event scripts of the ff4u build: the ripped SNES scripts with patches.

Reads field/data/event_script_jp.asm (make rip) and tools/movie_hooks.txt,
checks that every hooked command is "FD <special>" at the given place, and
writes <out.asm> (same labels) with those commands turned into
"FD <$60 + hook line>" and <hooks.asm>: the MovieHooks table for
ex/movie.asm (3 bytes a hook: movie id or $FF, original special, mode 0 =
movie, 1 = follow).

<npcs.asm>: field/data/npc_script_jp.asm with PEOPLE.

Usage: python3 -I event_patch.py <out.asm> <hooks.asm> <npcs.asm>
"""
import os
import re
import sys

HOOK0 = 0x60
# lines Advance has and the SNES says with another's id: (event, offset): (bytes, new bytes).
# $47: the monk's second shout on Mt. Hobs (tools/dlg_map.json: string 10 of map 127)
# $84: Cecil as the well shakes, a line Advance has for this scene alone; bank 2's
# numbers from 167 on are free (the SNES has none there): dlg_map.json e2
# The same way, lines the SNES shares between scenes and Advance has once for each:
# Edward's cries (Fabul, his duel, the Antlion's cave), Cecil in Mysidia's square,
# Yang's shout and the dwarves' greeting in the ending
LINES = {(0x47, 86): ("ef03", "ef0a"), (0x84, 13): ("f0a4", "f6a7"),
         (0x48, 671): ("f191", "f6a8"), (0x83, 791): ("f191", "f6a9"), (0x45, 64): ("f191", "f6aa"),
         (0xB6, 4): ("f0a4", "f6ab"), (0xE7, 1255): ("f199", "f6ac"),
         (0xDC, 7): ("f018", "f6af"),           # the way down in the moon's palace
         (0x1F, 0): ("f005", "f6b0"), (0x20, 0): ("f005", "f6b0"),     # Baron's locked shops
         (0xE7, 1520): ("f667", "f6ad"), (0xE7, 1808): ("f667", "f6ad")}

# sounds of the story's scenes for which Advance has another one (test/rules/scene_sounds.py lays both games' scenes
# side by side): event: {offset: (the SNES's, Advance's)}; 0: none (it is silent)
SOUNDS = {0x1B: {339: (0x5E, 0x13), 387: (0x5E, 0x13), 423: (0x5E, 0x13), 505: (0x5E, 0x13)},
          0x94: {35: (0x12, 0x5D)}, 0x0E: {37: (0x0D, 0x0A)},
          0x47: {33: (0x3D, 0x00), 39: (0x30, 0x06), 42: (0x2A, 0x10), 51: (0x30, 0x06), 54: (0x2A, 0x10), 62: (0x30, 0x06)},
          0x48: {420: (0x31, 0x45)},
          0x7A: {58: (0x08, 0x2C)},
          0xA7: {151: (0x45, 0x31), 177: (0x39, 0x00), 236: (0x39, 0x00), 337: (0x39, 0x00), 406: (0x39, 0x00)},
          0xB6: {67: (0x2A, 0x06)},
          0xE7: {203: (0x01, 0x0E), 541: (0x5E, 0x13)}}

# and what Advance alone says, put in: (event, offset): (what is there, what comes before it).
# $E6: on the moon with all five: members may be changed at the Hall of Prayers
# $D3: what Cecil says to the dance
MORE = {(0xE6, 1014): ("fefd13", "f6ae"), (0xD3, 72): ("fff198", "f6b1")}


# who says what when: npc: (what is there, what is put at its start)
# the four Sylphs round Yang: "he is all better" (the last one: "our regards") only once he is
# gone as well ($48), not as soon as Rydia can call them ($54), as on Advance: until then they
# go on nursing him. The SNES has those lines and never says them (all 429 people were compared
# by their conditions, 2026-12-28)
PEOPLE = {n: ("fe54ff01", "fe54fe48ff02" if n == 0x190 else "fe54fe48ff01") for n in (0x18D, 0x18E, 0x18F, 0x190)}


def people(out_path):
    src = open("field/data/npc_script_jp.asm").read()
    for n, (old, new) in PEOPLE.items():
        a = "NPCScript_%04x:\n        .byte   " % n
        i = src.index(a) + len(a)
        old, new = (",".join("$" + t[k:k + 2] for k in range(0, len(t), 2)) for t in (old, new))
        assert src[i:].startswith(old), n
        src = src[:i] + new + src[i + len(old):]
    open(out_path, "w").write(src)


def load_hooks(path):
    hooks = []
    for line in open(path):
        line = line.split("#")[0].strip()
        if not line:
            continue
        f = line.split()
        ev, off = (int(x) for x in f[0].split(":"))
        special = int(f[1], 16)
        if f[2] == "movie":
            movie, mode = int(f[3]), 0
        elif f[2] == "follow":
            movie, mode = 0xFF, 1
        else:
            raise SystemExit("bad action: " + line)
        hooks.append((ev, off, special, movie, mode))
    return hooks


def main():
    out_path, hooks_path, npcs_path = sys.argv[1:4]
    people(npcs_path)
    here = os.path.dirname(os.path.abspath(__file__))
    hooks = load_hooks(os.path.join(here, "movie_hooks.txt"))
    src = open("field/data/event_script_jp.asm").read()
    blocks = {}
    for m in re.finditer(r"EventScript_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)*)", src):
        blocks[int(m.group(1), 16)] = (m.start(2), m.end(2),
            bytearray(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2))))
    for (ev, off), (old, new) in LINES.items():
        b = blocks[ev][2]
        assert b[off:off + len(old) // 2].hex() == old, (ev, off)
        b[off:off + len(old) // 2] = bytes.fromhex(new)
    for ev, some in SOUNDS.items():
        for off, (old, new) in some.items():
            b = blocks[ev][2]
            assert b[off:off + 2] == bytes((0xFB, old)), (ev, off)
            b[off + 1] = new
    for k, (ev, off, special, movie, mode) in enumerate(hooks):
        b = blocks[ev][2]
        assert b[off] == 0xFD and b[off + 1] == special, (ev, off, b[off:off + 2].hex())
        b[off + 1] = HOOK0 + k
    for (ev, off), (old, new) in MORE.items():
        b = blocks[ev][2]
        assert b[off:off + len(old) // 2].hex() == old, (ev, off, b[off - 8:off + 8].hex())
        assert all(e != ev or o < off for e, o, *_ in hooks), ev
        b[off:off] = bytes.fromhex(new)
    out, pos = [], 0
    for ev in sorted(blocks, key=lambda e: blocks[e][0]):
        s, e, b = blocks[ev]
        out.append(src[pos:s])
        out.append("".join("        .byte   " + ",".join("$%02x" % x for x in b[i:i + 16]) + "\n"
                           for i in range(0, len(b), 16)))
        pos = e
    out.append(src[pos:])
    open(out_path, "w").write("".join(out))
    lines = ["; movie hooks (tools/event_patch.py from tools/movie_hooks.txt)", "",
             "MOVIE_HOOK0 = $%02x" % HOOK0, "MOVIE_HOOKS = %d" % len(hooks), "", "MovieHooks:"]
    for ev, off, special, movie, mode in hooks:
        lines.append("        .byte   $%02x, $%02x, %d      ; event %d:%d" % (movie, special, mode, ev, off))
    open(hooks_path, "w").write("\n".join(lines) + "\n")
    print("events: %d movie hooks" % len(hooks))
    sys.path.insert(0, here)
    import progress
    notes = progress.Notes("ff4", "event_patch")
    notes.total("movie", range(15))             # 15: The After Years' (P10)
    notes.set("movie", 0, "imported", "at power-on (ex/movie.asm)")
    for ev, off, special, movie, mode in hooks:
        if movie != 0xFF:
            notes.set("movie", movie, "imported")
    for movie in (13, 14):
        notes.set("movie", movie, "imported", "the flights to and from the moon (Flight9)")
    notes.save()


if __name__ == "__main__":
    main()
