# Bestiary (W3): Advance's, on the SNES

Opened from Config (row "Bestiary", menu/config9.asm). Findings from the
GBA ROM and play (2026-12-18); screens captured with mGBA by editing a save
state's kill counts (state offset 0x283EC, see below).

## What Advance shows

List screen (Config -> Bestiary):
- Title window "Bestiary"; a window "Monsters slain   N %" (N = monster
  types with at least one kill / all entries, rounded down: 3 types of
  ~280 -> 1 %).
- 9 rows a page: bestiary number, name (or "?????????" while never
  slain), kills (right-aligned, 3 digits shown); L / R (icons at the
  window's corners) turn pages, up / down move (arrows above / below the
  list when there is more); bottom: "A Confirm", "B Cancel".
- A on a slain monster opens its entry; never-slain: nothing.

Entry screen:
- Left: a title window with the name, L / R icons (previous / next slain
  entry), the monster's battle picture over a battle background (Goblin:
  grassland, GBA background 0); bottom "A Switch", "B Cancel".
- Right, page 1: Slain n, HP, Strength, Defense, Magic, Magic Def. (blank
  line) Gil, EXP (blank line) Treasure: four items, the rare one marked
  with a dot (Goblin: Potion, Tent, Hourglass, dot Goblin) (blank line)
  Type: None / Undead / ...
- Right, page 2 (A): Weakness, Resistance, Absorb, each a list (None).
- Values in yellow-ish? (to check), labels white.

## GBA data

- Kill counts: 16-bit per GBA monster id, in RAM (state offset 0x283EC +
  2 * id in mGBA's serialized state; saved with the game).
- Bestiary records: 0x0CBACA, 16 bytes each, in bestiary order:
  +0 u16 monster id, +2 u16 (the same: graphic?), +4 u8 (1 for flyers:
  Helldiver, Floating Eyeball: picture height?), +5 u8 (area / chapter
  1, 2, 3, 4 ...), +6 u16 $009E (?), +10 u16 name text id (4395 + ...),
  +14 u16 the next number (2, 3, ...). Count: to check (~280; the records
  end where +14 stops counting).
- Order starts 0 Goblin, 2 Helldiver, 3 (Floating Eyeball?), 7 (Sword Rat),
  4 Insectus, 9, 10, 11, 12, 19, 13, 15, ...
- Strength / Defense / Magic / Magic Def., treasure, type, elements: from
  the GBA monster records (tools/gba_monsters.py; fields to map against
  Goblin: HP 6, Strength 19, Defense 0, Magic 0, Magic Def. 0, Gil 5,
  EXP 28, Potion / Tent / Hourglass / Goblin, None).

## Done (2026-12-18)

- B1 data: tools/gba_bestiary.py -> build/u/bestiary9.asm (order, SNES ids,
  HP, Strength, Defense, Magic, Magic Def., Gil, EXP, treasure, type,
  weakness, resistance / absorb, status immunities).
- B2 kills: ex/bestiary9.asm KillCount9 from WinUpdate (battle/win.asm),
  once per monster slain; EXT9+$400 / +$710 (docs/notes/sram9.md); test
  test/v3/bestiary_kills.py.
- B3 list: menu/bestiary9.asm (code in bank $88, ex_menu2; its window and
  text definitions and far calls to the menu helpers in bank $01, which is
  full), from Config row 6; drawn with the screen faded out (a first
  batch of new text tiles sent out of vblank was lost); test
  test/v3/bestiary_list.py. "Monsters slain": entries with a kill * 100 /
  253, rounded down (10 types -> 3 %, as Advance).
- B4 entry: menu/bestiary9.asm B9Entry (A on a slain monster in the
  list): left, the name (centred) with L / R and "A Switch  B Cancel";
  right, page 1 (Slain, HP, Strength, Defense, Magic, Magic Def., Gil,
  EXP, Treasure: the four slots' items each once, the last slot's marked
  with the menu font's white disc $40, Type) and page 2 (Weakness,
  Resistance: elements then statuses in two columns, Absorb), "None" for
  an empty list; A switches page, L / R go to the previous / next slain
  monster, B back to the list. Numbers: HexToDec7 (bank $01 wrapper
  B9W_Dec7), right-aligned to cell 30. Checked against Advance on Goblin
  (6 / 19 / 0 / 0 / 0, 5 Gil, 28 EXP, Potion, Tent, Hourglass, *Goblin)
  and Helldiver (weak: Throw; resists Pig, Mini, Toad); in
  test/v3/bestiary_list.py.
- Borders: L, R, A, B are Advance's buttons (B9Button: the letter's VWF
  tile shifted 1 pixel right, filled, corners rounded, in BG1 palette 4 =
  white / grey / black, set by B9BtnPal), drawn as one-row text: the
  list's two-row def_ptxt L / R had blanked the window's top edge above
  them (the SNES mark row), and the entry's "Cancel" (5 cells) wrote over
  its window's right side. Numbers in the entry: menu palette 2 (yellow,
  as Advance). test/v3/menu_frames.py checks every window frame; used by
  bestiary_list, config_menu and menu_borders (main, Item, Magic, Equip,
  Status, Config, Save).
- B5 picture (tools/gba_bestiary_pic.py -> build/u/bestiary_pic9.asm, 23
  segments ex_bpic0-22 in banks $89-$9f, ~600 KB, 19 used): measured on
  Advance's screens (captures of 16 entries matched pixel for pixel):
  the background is record byte +5 minus 1 (gba_battle_bg tables), its
  column 0, the 120 x 120 window's top line its row 4; the monster's top
  left x = 56 - 8 * (tile columns // 2), y = 80 - 8 * (tile rows // 2),
  byte +4 bit 0 raises it 18 lines (fliers), bit 1 puts its top at y 20;
  entries 196-198 (records with +2 = 0) and 218 (Demon Wall) measured
  apart. No shadows. The SNES shows 128 x 128 (Advance 120 x 120): the
  background's 16 x 16 tiles exactly (own tiles, flips, 6 palettes) and the
  monster 1:1 at the same place on it, re-tiled with flips (multi-palette
  ones quantized to 15 colours as in battle).
  Entry screen in mode 1 (menu/bestiary9.asm B9PicLoad / B9PicLeave): text
  on BG3 (same map $6000, tiles $2000, colours 0-15; buttons palette 3),
  monster BG1 (map $7400), background BG2 (map $7000), 4bpp tiles from
  $4000 (background $4800, empty $5800, monster $5810 and $6800), palettes
  1-7. Checked: the field restores all of that VRAM itself after the menu
  (garbage there changes nothing on return); not $6400 (the text's transfer
  each frame covers $6000-$67ff). Leaving restores the BG2 / BG3 maps
  from the menu's buffers, the Window Color bars ($5700), the palettes
  (saved at $7f:af00) and the scroll shadows ($7f:ae40). Test
  test/v3/bestiary_pic.py: Goblin, Helldiver, Octomammoth, Lunar Dragon
  exact against the GBA data. L / R in an entry: the list comes back on
  the page holding the last one shown.
  Known: Demon Wall's Advance picture also has a stone strip on the left
  and a wider wall (more than its sprite record: drawn apart there); the
  L / R / A / B buttons are one cell (Advance's: two).
- Element bits (Fire, Ice, Lightning, Darkness, Holy, Throw = bits 0-5),
  status order (Poison, Blind, Silence, Pig, Mini, Toad, Petrify, Death,
  then Berserk ...: GBA text 4694-4707) and Advance's labels (4679-4728)
  checked on Helldiver (weak: Throw; resistance: Pig, Mini, Toad).

## Plan

- B1 data: tools/gba_bestiary.py (build time, not committed data): the
  order, names (SNES ids: GBA 0-223 as is, 224+ = $100+), stats, treasure,
  type, elements -> build/u/bestiary9.asm.
- B2 kills: the battle counts each monster slain (16-bit per SNES monster
  id, SRAM extension), as Advance.
- B3 list screen (menu module or ex), Config row 6 opens it.
- B4 entry pages 1-2 (text).
- B5 picture: the monster's battle graphics and a battle background in
  the menu (mode / VRAM change: the menu is mode 0, 2bpp).
- Tests: kills counted after a battle; list and entry screens.
