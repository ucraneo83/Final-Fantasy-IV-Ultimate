# W3 extras and the Advance menu layout: survey and plan (2026-12-19)

## Advance's extras (title screen)

Advance's title menu (GBA text 4345-4351): "PRESS ANY BUTTON", New Game,
Load Game, Continue, Extras; Extras: Bestiary, Music Player. With no save
data only New Game shows (captured); with any save also Load Game and
"Extra", with Bestiary alone in it (captured 2026-12-21). So it is the Music
Player that needs cleared-game data (GBA 4333 "Save cleared game data?",
4334 "Cleared game data has not been saved. Return to the title screen..."):
the ending offers to save it.

- Music Player: 46 titles in game order, GBA text 6166-6211 ("Prologue",
  "The Kingdom of Baron", "Theme of Love", ... "The Final Battle",
  "Epilogue 1-3"), then "Dummy 1-10" (6212-6221, unused). Each maps to an
  SNES song id (the SNES has the same score). Its screen is not captured
  yet: it needs cleared-game data in the GBA save.
- The developers' rooms in the Dwarf Castle (SNES maps $129 Dev Team
  Office, $12A "Music Room", $12B Break Room; GBA titles 2563-2565) are
  only map names: present in the port with Advance's art and titles
  (checked by warping there, 2026-12-19). Not the Music Player.

Plan (E1-E4):
- E1 cleared-game data: at the ending, Advance's "Save cleared game
  data?" and a save slot holding it (SRAM extension, docs/notes/sram9.md).
- E2 the title menu: done 2026-12-21, see below (E2).
- E3 Music Player: the 46 titles (labels by GBA index), up / down, A plays
  the song (SNES song id table, checked by ear against Advance), B back.
- E4 Bestiary from Extras: done with E2.
- Capture Advance's Extras and Music Player screens first (a GBA save
  with cleared data: find its flag in the GBA save format).

## Advance's menu layout (captured from gb_15500.state)

- Main menu: party window cols 0-18 full height (portrait; name and class
  on the first line; "Lv" and HP / MP on the second and third); commands
  (Items, Magic, Equipment, Status, Order, Row, Config, Quicksave, Save:
  GBA 2754-2761, one 8-pixel line each); a location window (the map's
  title, two lines: "Castle Baron - / Second Floor"); "Play time 0:04" /
  "Gil" / the amount (GBA 2694).
- Items: "Use / Sort / Trash" bar and an "Items" title window on top, the
  list, a one-line description window at the bottom.
- Magic: the character window (L / R), the message window.
- Equipment: "Equipment / Best Equip." bar and title (Best Equip.: an
  Advance command, to port), the character (portrait, name, handedness),
  R. Hand / L. Hand / Head / Body / Arms with icons, attack / defense /
  magic defense values.
- Status: two pages (A Switch), title window (L / R), Lv / HP / MP / EXP /
  For next level, then Ability (Strength, Agility, Stamina, Intellect,
  Spirit) and Attack / Precision / Defense / Evasion / Magic Defense /
  Magic Evasion with multipliers.
- Quicksave: not ported (docs/plan.md P5).

Plan (L1-L6): L1 main menu (right column: commands with Advance's names,
location window, play time / gil), L2 party blocks, L3 Items (bar,
description window), L4 Equipment (+ Best Equip.), L5 Status (two pages),
L6 the rest (Order, Row, Save, shops, Namingway, Fat Chocobo) after
capturing each.

## Done

- L1 (2026-12-19, part): the main menu's right column: the commands with
  Advance's names ("Equipment": GBA 2756) one column wider (21-30), the
  location window (menu/main9.asm MainLoc9: Advance's name of the map,
  GBA text 2327 + GBA map id through docs/notes/map_gba_snes.csv (high
  confidence; 274 SNES maps, 162 names, tools/gba_names.py
  location_names), broken in two lines where the GBA breaks it; the new
  maps keep their MapExt9 title, other maps their SNES title; no name on
  the world maps), "Play time" (GBA 2694 line 0) and "Gil" in one window.
  Interim: the time is on its own line under "Play time" (Advance: the
  same line), as the column is 8 cells; the column gets wider with L2
  (party window cols 0-18, right column 19-31, as Advance's 19 / 11).
  Lessons: the VWF clears one cell per code after a proportional string
  (a $04 code is one letter): one-row text in a narrow window needs the
  fit code "$02 n"; .a8 at every routine head after code ending in a16.
- Music Room: Advance's real one is the Music Player (title Extras),
  E1-E4 above; the Dwarf Castle's "Music Room" map is only a name.
- L2 (2026-12-21): the party blocks as Advance (captured with a full
  party: Advance's party slots are 5 bytes at state offset 0x279E6 of
  gb_15500.state, $FF empty, the character records 0x48 bytes each from
  0x279E8; build/test/v3/pool/gba_menu5.png): three lines (name and class;
  "Lv nn HP cur/ max"; "MP cur/ max") from column 6, portraits 8 pixels
  left (x 8 / 16; Advance 6 / 14 of 240). The spell-target window shares
  the block (its portraits 8 left too); the Equipment and Magic screens
  start their portrait slide from x 16 for both rows (a front row's would
  sit on their window's border). "HP" / "MP" are drawn 4 pixels in
  (ex/menu_vwf.asm mv_ind: the pen's start, set around those labels), so
  the level's digits do not touch them. The windows keep their widths (the
  digits are 8-pixel cells: 15 cells from column 6 end at the border), so
  the time stays on its own line. Test test/v3/main_blocks.py.
  Space: bank $01 has 1 byte left (menu_data ends $01E2FE); bank $B6 was
  full with the menu labels: the Config bars' data moved to bank $88.
- L3 (2026-12-21): the Items screen as Advance (menu/items9.asm, bank $88;
  jsr01 = a call into bank $01 that needs no stub there): the bar (Use /
  Sort / Trash), nine rows, the description window (two lines at most), the
  target screen on the party's blocks (stays while any is left). Measured on
  the GBA: B goes up to the bar and out; the bar wraps; its cursor blinks 2
  frames on / 2 off while in the list; the arrows 16 of 24 frames; picking
  two items swaps them in Trash too; a potion at full HP is used up; unusable
  items only sound; Trash refuses ids $19, $C8, $EE-$FB, $106-$115,
  $13A-$140, $143, $144 (GBA ids; not the pass $EC); 48 slots, no Sort /
  Trash entries in the bag (dropped on opening; new games have none); Sort's
  order (tools/gba_names.py ITEM_ORDER: every item sorted on the GBA).
  Bank $01 has about 1,500 bytes free again. Tests items_screen, menu_ram.
- FIXED with it, older (G2 maps on): the menu's text tiles ($7F:C000-DFFF)
  lay over the sub-map's flags, record and trigger list ($7F:CBA0, $D400),
  set again only by a map reload: after a long item list the field came back
  at (0, 0) with broken exits, and the main menu's location window was empty
  after Items. MenuVwfExit now calls F9Menu (ex/field9.asm).
- L4 (2026-12-21): the Equipment screen as Advance (menu/equip9.asm): the bar,
  the character with slots and the three values, the items that fit the slot
  only, the values each would give (green / red / white arrow: sprites, OBJ
  palette 7), the description, L / R. Measured on the GBA: the list is
  sorted weapons first, then attack or defense, then hit rate or magic
  defense (all equipment, 14 classes); Best Equip. takes everything off (no
  room: nothing changes), then the best weapon, or the best arrows (good
  hand) and bow (other) when arrows + bow / 2 beats its attack, then the
  other hand, head, body, arms: 126 of 126 random bags give the GBA's picks.
- FIXED with it, older: ex/items.asm DecInv was assembled a16 after a
  branch: armor from a pile of two or more, put on over other armor, was a
  BRK (every ROM since the 9-bit ids); its scratch bytes lay in the menu's
  text tiles; the bag's last two places were not used for taken off items;
  the Gigant Axe counted as one-handed (kinds now also by the GBA's
  two-handed flag, record +8 bit 5); the L button was not mapped in menus
  (the bestiary's L did nothing); one-row text on a BG's first line took its
  tiles from the BG before (ex/menu_vwf.asm BgOf).
- tools/dev/width_lint.py (test width_lint): labels reached with another
  accumulator width than assembled, the cause of most menu crashes here.
  Tests equip_screen, width_lint.
- L5 (2026-12-21): the Status screen as Advance (menu/status9.asm): the
  character on top (0 to the next level at 99), below two pages that A
  switches: abilities and battle values, equipment (with the number of
  arrows). L / R keep the page. No ailment icons there, as on Advance: only
  the portrait changes. status.asm's old screen, and the data of the old
  Item, Equipment, Status and Config screens, are out of the Ultimate build;
  the 70 menu labels only they used are out of tools/text_map.json (202 of
  256 left). Test status_screen: all 14 starting records of the game, name,
  class and every number.
- With L5: the portraits with ailments are the GBA's (tools/gba_sprites.py
  portrait_forms, bank $49, PortForm9 in menu/menu.asm): since G6 the SNES's
  toad, pig and mini were drawn with the GBA character's palette, and stone
  and KO had none. Order as on the GBA: toad, mini, pig, KO, stone. The
  button boxes (B9Button) lose the font's shadow; L and R on a top border
  reach one line further down, as the screen hides the first.
- L6, first part (2026-12-21): Order, Row and Save, compared with Advance
  by frames (scratch GBA ROM whose exits lead to a save point).
  - Row: the same already.
  - Order (menu/order9.asm): the waiting hands (the command's, also for
    Magic, Equipment and Status; the first pick's) blink 2 frames on, 2 off;
    B takes back the pick only; left / right no longer flip the rows (a
    SNES leftover); during the swap the hands stay, behind the walking
    characters (moved to sprites 100-101), and stand still while they step
    back in.
  - Save and Load (menu/save9.asm): one save per page, drawn as the main
    menu; "Data n/4", (A) Confirm, (B) Cancel; an empty save is written at
    once, a used one asks ("Game data will overwrite existing file.", NO by
    default); only A leaves "Data saved."; Load opens at the last save
    written (LAST9, $70:4800), loads at once, refuses empty ones. The place
    of each save: SlotTitle9 (ex/field9.asm), pool floors through the save's
    own RUIN_SEL. Kept from the SNES: four saves, each save's window colour.
    B on the Load screen: the title (E2). One black frame a page: portraits are
    loaded only for another party, with the screen on.
  - The SNES's slot list, confirmation pages and their texts are out of the
    Ultimate build (212 of 256 menu labels).
  - With it: Advance's yellow without the green shadow (messages, the
    bestiary entry's numbers); the Cave of Trials' names have their second
    line (FldMapTitleBrk for the new areas).
  - Tests order_screen, save_screen; saveload with the new buttons.
- L6, second part (2026-12-21): shops, Fat Chocobo, Namingway. L6 done.
  - Shop (menu/shop9.asm), from the GBA's code (0x8060000-0x8063000) and
    scratch GBA ROMs whose exits lead into shops: four rows of the stock, how
    many the bag holds and the party wears, the party with a mark for each who
    can wear the item (= / up / down), the description; a panel for the number
    (1-99, what the gil allows); Sell in two columns, grey what is refused
    (the same ids as Trash). An empty place is needed even for a pile with
    room, as on both games. No wrapping.
  - The marks (ShMark, GBA 0x806A50C): the item put on a copy of the
    character by its kind and flags (ShopCase9, tools/gba_data.py): two-handed,
    good hand only, any hand (the better), shield in the other hand, bow and
    arrows; then attack (weapons) or defense against now. Compared with the
    GBA: 1120 of 1120 cases with legal gear. One character a frame, as
    UpdateEquip takes about two frames.
  - Fat Chocobo (menu/fat9.asm): face, party in its own order with the shop's
    marks, bag or store (126 places) in two columns, whole piles. His store is
    put in order on entering, as on the SNES. Namingway (same file): the letters
    (L upper, R lower), SELECT the default name, START ends; the SNES's second
    question is gone. Faces: GBA 0x263B08 and 0x263DA4 (Faces9).
    Not as Advance: "+", ".." and the small square are not offered (no such
    letters in the SNES names); "'" is.
  - The scrolled list moves its text runs with their lines (ShRuns): a run of
    ex/menu_vwf.asm belongs to a buffer address.
  - Tests shop_screen, fat_name. save_screen: one address was wrong (it
    compared nothing), corrected.
- L7 (2026-12-21): Magic (menu/mag9.asm), not in the first plan's list: the
  kinds, the character (L / R), the spells in three columns (six of the
  eight rows shown), description (GBA text 4781 + spell id, MagDesc9) and
  MP; grey also Teleport, Sight and Warp where the field does not allow
  them. Pick, pick again: use; pick another: change places, as before. On
  whom: the party's page, left everyone, right one, cast again and again;
  a spell that changes nothing (status and HP of the party) or cannot be
  paid costs nothing, as on Advance. The effects are magic.asm's.
  Character without magic, or KO, stone, silenced: "Cannot use magic.".
  Test magic_screen. The main menu's screens are all compared now; left:
  E1-E4 (title menu, Extras, Music Player).
- E2 and E4 (2026-12-21): the title menu (ex/title9.asm), as captured on
  Advance: any button on the title, then New Game / Load Game / Extra (hand
  first at Load Game; without a save Load Game and Extra are grey, as in FF6
  Ultimate, where Advance hides them), up / down wrapping, B
  nothing. Extra: Bestiary, B back. Bestiary: the Load screen, A that save's
  kills, B the title. B on the Load screen: the title. The entries are
  sprites (Title9Gfx, Advance's thin font, made by tools/gba_names.py) in
  place of the copyright line; the picture is the SNES's.
  - A game over goes to the title (it went to the Load screen).
  - The song goes on when a menu returns to the title.
  - _019982 fills empty saves from $1000-$17FF; a save looked at before is
    still there now, so its mark ($17fe) is cleared first (an empty save got
    a marked copy of it).
  - Not as Advance: no blinking "PUSH ANY BUTTON", no Continue (it belongs to
    Advance's quicksave).
  - Test title_menu. Left: E3 (Music Player).
- E1, built 2026-12-24 (w59; ex/clear9.asm, test clear_save), as captured on
  Advance: after "The End", the first
  time, the moon changes colours, dust rises where the ruins appear, "A new
  dungeon, the Lunar Ruins, has emerged on the moon's surface." Then one
  message for each member whose door opens (GBA text 4324-4332), "Save cleared
  game data?" YES / NO (B: no); no, or B on the save page: "Cleared game data
  has not been saved. Return to the title screen anyway?" (at NO; no: the
  question again). YES: the save page, "Data saved.", the title. A cleared
  save has a star before its number ("Data *1/3") and starts on foot at the
  Crystal Palace's entrance. Extra then also has the Music Player: the save
  header's +$26, set by the first cleared save and never cleared (+$27: the
  star, a bit per slot; +$20: size + sum of the bytes from +$24).
