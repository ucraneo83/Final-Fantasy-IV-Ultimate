# Advance's battle effects (spells, enemy attacks, weapons): what the ROM holds

Found and ported 2026-12-26 (ex/eff9.asm). File offsets of the US ROM.

## Drawings

- List at 0x106238 (copies at 0x0C6690 and 0x0C7A40: one per module): about 260
  entries of drawing, palette (two pointers), some with a second palette.
- Drawing: LZ77 (BIOS). 8 bytes (u32 1, u32 tiles + 1), then 4bpp tiles, the last
  tile a marker (10 32 54 76 .. 98 ba dc fe). 1D order.
- Palette: 40 bytes, 8 (u32 3, u32 16) + 16 colours.
- 0x109F7C-0x1236DC spells and attacks, 0x1E8894-0x1EA558 weapons (8 tiles each,
  one drawing with many palettes).

## Movements

About 119 files, 0x107AF8-0x109F1C, 0x123704-0x130120, 0x1DB728-0x1EA738:

    u32 4; u16 cells, u16 sequences, u16 6 (the cells' table), u16 the sequences' table
    (both and all inside in u16 units from the second word on)
    cell: u16 n, n x (attr0, attr1, attr2) as in OAM: y, x signed around the target
    sequence: u16 frames, then (cell, duration) ..

## Who uses what

- Records of 28 bytes from about 0x0EFxxx to 0x0F0470: flags, offset, movement file,
  sound?, times, pointer to a u32 list of cells (0x0F0480-0x0F0B50).
- The others are code (literal pools at 0x080096DC, 0x08009B0C ..) with tables at
  0x0C6FB8-0x0C7A38 (each movement file as "pointer, 0, 2").

## Plan

1. Advance made to use each attack (a monster's script patched), OAM, object tiles and
   palettes taken from the emulator's state every frame, for a target of the party's
   and one of the monsters', and with the sounds' times.
2. A list of frames for each attack: pieces relative to the target, tiles of its
   drawing, palette; brightness of the scenery.
3. ex/eff9.asm plays them: called at the top of `DoItemMagicAnim` (btlgfx/magic.asm),
   the only way in; an attack without a list goes on to the SNES's own.
4. Side by side for every attack, sounds included.

## Recorded (2026-12-26)

A battle with one monster (formation 717) whose script is `be T, c2 N, a6` (T 0: one of
the party, 2: himself; N: the attack's number, the same as the SNES's): the first cast
begins 105 frames after the battle opens. In the emulator's saved state: IO at 0x400,
palettes 0x800, OAM 0xC00, object tiles 0x11000.

- An effect is all objects of tiles 0xC0-0x2BF with palette 6: always one palette.
- Of the first 93: 78 have one. Mostly 5-15 pictures, 10-60 blocks of 16 x 16, up to 16
  sprites; the large ones (0B, 2F, 30, 44, 52, 54, 56, 5D: up to 58 sprites, 800 blocks)
  need their tiles sent as they play.
- Attack N is `AnimProp` entry N - 1 on the SNES (`DoItemMagicAnim`); effects have 128
  object tiles and palette 7 there.

How it goes into the port: tools/dev/effects_record.py (needs the emulator; run by hand)
writes tools/gba_effects.json, numbers only: for each attack its drawing and palette (index
in the list at 0x106238) and its pictures over time as (movement file, cell, dx, dy) or,
where no cell fits, objects (x, y, size, flip, tile). tools/gba_effects.py (each build)
takes drawings, palettes and cells from the ROM and makes the SNES's blocks, tiles and
frame lists for ex/eff9.asm. No art and no recording is committed.

## The SNES's side (btlgfx/magic.asm)

- `DoItemMagicAnim`: A = attack number N; `AnimProp` 4 (N - 1): palette, tiles, script,
  routine (`MagicAnimTbl`). Most go to `ExecAnimScript` with $00 = $80 if the targets are
  monsters, $01 the targets (a bit each), $02 those who reflect; `ReflectMagicAnim` then
  plays it on $3523.
- Effect tiles: OBJ $180-$1FF (VRAM word $1800, 4096 bytes), palette 7; `ExecTfr` sends 128
  bytes a frame (32 frames for all). Two transfers a frame are possible ($EFA8 and $EFB1:
  source, target, size, bank), any size.
- A frame of the animation: $EBE6 + 4 k = x, y, tile, attributes of each piece, $F2B2 its
  bytes; $F247 = 1 asks for it; `UpdateAnimSprites` (in `WaitFrame`) draws it for every
  target ($F251 + 2 t: where, $F268: shift), mirrored if $6CC0. Sprites 16-87 (72), 16 x 16.
- `PlayMagicSfx`: the sound of $F47F (`AttackSfx`). `EnableTargetPalEffect`,
  `UpdateShake..`: the target's colours, the shaking.
- The end: `_02f8f3`, `MagicHitCharAnim_near`, `DisableShakeBG`.

## Design of ex/eff9.asm

1. In `DoItemMagicAnim`, after the summons' test: is N in the table? Its blocks go to VRAM
   $1800 in strips (8 blocks of 16 x 16: 1024 bytes, 4 strips), its 16 colours to palette 7.
2. Its own loop in place of `ExecAnimScript`'s, with the same variables for targets and
   reflection: each step of the list says: picture, frames it stays, strips to send, sound,
   scenery's brightness. The picture's pieces are copied to $EBE6.
3. Effects of more than 32 blocks send strips while they play, always to one nobody shows.
4. An effect that does not follow its target (the same place in two casts on different
   targets) is drawn once, not for every target.
5. The recording is of the party's side; for monsters it is mirrored (seen: Advance does
   exactly that, same lengths, all 140 attacks compared).

## What the recordings say (effpal.py, effrel.py)

- Every tile and every palette of the 140 effects is found in the list at 0x106238 (drawing
  and palette numbers count each kind alone: 288 drawings, 300 palettes). One drawing and
  one palette an effect (0C, 7A, 94, 9F, A3: two palettes, one after the other); 4-138
  tiles of 8 x 8, nearly all under 128. Cut along Advance's own objects (16 x 16 = four
  tiles in a row), not along a grid: that is what fits the SNES's 128.
- The scenery (background palettes) goes 16 15 15 14 14 14 14 13 13 12 (sixteenths of its
  light), stays, and comes back 13 x4, 14 x2, 15 x4, 16. Attacks of the SNES's "reddish"
  group stop at 13. Monsters' own attacks (4E, 53, 7C ..) do not darken.
- Quake, Flare, Holy, meteors have flashes over 16 (up to 32: white).
- The party's palettes move in 15 steps in most blows: the target's tint.
- "follows the target" or "always there": build/x/effrel.py; Fire 1D, Firaga 1F, Blizzaga
  22, Thundaga 25, Quake 28, 42-44, 53-59, 96-9D and B0 .. are to be looked at one by one.

## Weapons and hits (2026-12-26)

- The weapons' tiles are the SNES's (3 bits a pixel, the same numbers); each has a
  palette of the list, one for each of the SNES's 17 (tools/gba_effects.py Weap9Of).
- Eleven hits are drawn anew (0x115974 .. 0x117B48); none uses more than 8 colours but
  one of 9 (its two nearest are one): they are colours 8-15 of object palette 7, the
  weapon has 0-7. Tiles from $A0 on, 96 at most.
- A swing is 24 frames on Advance, 16 steps here: step s shows frame 3s/2; what is left
  of a long hit (fire, ice, lightning) comes after it (Hit9Tail).
- Recordings: build/eff/wIII_JJJ.pkl (items III and JJJ in Kain's hands); the numbers
  from them: tools/dev/hits_record.py.

## Summons, Reflect (2026-12-26)

- The figure is the SNES's (sprites 88 on, drawn in the nmi); each routine of
  btlgfx/summon.asm calls SumFx9 where its own show was. Advance's own order seen with
  its Grimoires: the field goes black (Ramuh, Ifrit, the dragon, Leviathan, Bahamut:
  DarkN9) or half dark, the figure flashes in, steps forward, the show, all back.
- Shiva's and the Sylphs' field gets a colour ADDED to it, each channel by itself
  (entries of 64 and more in a light list: Eff9Add, EffWash9).
- 44 (Edge's Blitz) is 111 pieces of 8 x 8 and 138 tiles on Advance: its neighbours are
  joined to 16 x 16 (SQUARES), six of its 15 pictures are another one's (BLITZ): 57
  sprites, 115 tiles. $C0 is the monsters' plain blow, no attack of its own.
- What fills the field is another recording when it is cast on monsters ("mon"), not the
  mirror of the one on the party.
- Sounds: Advance's song numbers are the SNES's (three have a new recording: 133 = 68,
  144 = 29, 146 = 36). Its sound engine's players ("Smsh") were read every frame
  (tools/dev/effect_sounds.py): tools/gba_effect_sounds.json has, per attack, when each
  sound starts after the first picture. EffSound9 plays them; a summon's stay the SNES's,
  which are Advance's too, at the same moment.
- The weapons' blows: the same log while each of the 118 strikes (tools/dev/hit_sounds.py ->
  tools/gba_hit_sounds.json). Advance goes by the SNES's rule (the kind of the hit) but for
  two; bows and harps have two sounds, their animation's.
- The main thread makes a picture's sprites in E9_OAM; only the nmi copies them
  (EffPutN9), or one frame shows half of two.
- The wall of Reflect is no effect of the list but tiles 57-60 of the battle's common
  drawing (0x1E81D0, colours 0x1E8580).
