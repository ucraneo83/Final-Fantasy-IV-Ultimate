# P3: new items, spells and monsters (plan)

Goal: FF4 Advance's new items (about 70: the Lunar Ruins ultimate weapons
and armour, the Grimoires, Megalixir, the Cave of Trials items, the
characters' best equipment), the GBA-only spells and monster attacks
(attack table entries $AD and up), and the new monsters and bosses
(monster records 224 and up), ready for the new content of P4.

## Item ids: 9 bits (user's choice, 2026-12-08)

The SNES keeps an item id in one byte and only $46 and $60 are free; the
GBA numbers its new items $FC-$144. Item ids become 9 bits (512) with the
RAM and save layout kept:

- inventory ($1440, 48 x id + quantity): quantity is at most 99, so its
  bit 7 holds id bit 8;
- character equipment and its battle copies: the 9th bit goes in a spare
  bit next to each slot (to choose from the survey);
- every item-keyed table grows to 512 entries in the ex banks (names, long
  names, properties, prices, classes and equipability, descriptions, weapon
  animations), and every routine that reads an id reads the 9th bit too.

New ids: GBA id + $10 ($10C-$154), so no new id has a low byte of $00,
$60, $FE or $FF (the empty, battle-placeholder, sort and trash sentinels),
and the GBA tables import with a fixed offset. Survey: docs/notes/item_ids.md
(about 150 sites).

## Monsters: 59 new, HP over 65535

The GBA adds monsters 224-282 (the Cave of Trials and Lunar Ruins bosses
and monsters, the Lunar summons, Zeromus EG, Dark Kain...), more than the
32 free SNES monster ids, and some have HP above 65535 (Brachioraidos
180000, Zeromus EG 200000, Lunar Leviathan 135000). So, as for items:

- monster ids become 9 bits where formations and battle store them;
- monster HP becomes 24 bits in battle (storage, damage, drain, HP-based
  effects, the HP display in the target window); character HP stays 16.

The only new attack name is Double Meteor ($AD); the other new attack
table entries are the new items' effects.

## Progress

- 2026-12-08: names and icons for ids $100-$1FF (`build/u/item_name9.asm`,
  LongItemName 512; icon from the GBA item record, 4 bytes before the
  price); `ex/items.asm` (bank $B7): MenuIdHi / MenuItemIcon and the
  `mv_idhi` convention; the field item list shows 9-bit items (tested:
  Lightbringer, Hand of the Gods, Perseus's Bow, Tabby Suit poked in).
- Item kinds: `ItemProxy9` (tools/gba_data.py: an SNES item of the same
  icon class, or a battle item / potion / key item; never an id with
  special checks) and `ItemProxy`; menu item list, use, discard, swap and
  merge, and sorting are 9-bit (tested: Lightbringer x1 merged onto x2 gives
  x3 with bit 8 kept; Mythril Staff ($11) and Lightbringer ($111) swap, not
  merge). Ids $100+ cannot be used from the menu yet (their effects: I4).
- Equipment: `EquipProp9` (interim: the proxy's record with the GBA
  attack/defense, hit/evasion and stat bonuses); battle LoadEquipProp reads
  bit 8 of each slot (hands: quantity bit 7; head/body/arms: $103A bits
  0-2) through BtlEquipGather / BtlEquipProp. Tested: Lightbringer poked in
  Cecil's hand gives record c0 ff 63.., strength/agility/vitality +15 in
  battle, a 60-damage hit.
- Equip menu: slots drawn with bit 8 (EquipIdHi); armour slots move items
  with bit 8 (EquipArmor9: equip, unequip, swap, stash; $103A bits).
  Tested: Tabby Suit ($142) unequipped from the body into the inventory as
  42 81 with $103A cleared. Hands: EquipHand9 (equip one or all arrows,
  unequip, arrow merge to 99, swap, stash with quantity). Tested:
  Lightbringer unequipped into the inventory as 11 81; Dark Sword equipped
  into an empty hand.
- Who can equip: the GBA equipment record's u16 job mask (+11, its high
  byte at the next record's +0; 14 bits, fitted on the SNES items) gives
  `ItemMask9` (16-bit SNES job masks for $100-$1FF). The menu class check
  (CheckClassEquip: equip list, shop and Fat Chocobo marks) uses it through
  ClassMask9 when the item checked is the last proxied 9-bit id. The equip
  list's A button checks the proxy (it read the low byte). Tested: as a
  paladin Lightbringer, Flandango and Caliburn are white and the rest grey;
  as a ninja the Hanzo Gloves; Lightbringer equipped from the list.
- Equipment records: `EquipProp9` is now built from the GBA data: the
  equipment table (attack/defense, hit/evasion, magic defense and evasion,
  stat bonuses), a second 8-byte table by GBA item id at 0x0EC1BC (element,
  status, creature type, the flag bits), and the item record's +16 (the
  spell a weapon casts). New element/status sets go in ElementStatus slots
  no equipment or attack uses (`build/u/element_status.asm`, 8 added). The
  proxy still gives the weapon-kind bits the GBA keeps elsewhere (+0 bits
  0-4, +4 bit 7, +6 bow/arrow and class index). Tested: Lightbringer
  (holy, 255) kills an Insectus in one hit.
- Battle inventory and hands (I3): quantity bit 7 carries id bit 8 in
  battle too. Range checks read the item's kind (BtlInvKindX/Y,
  BtlHandKindX, BtlPtrKind: init flags and spell, usability, arrows, item
  and throw use, equip-change checks, the weapon sprite); usability of
  9-bit equipment comes from ItemMask9 (BtlCanUse9); records from
  EquipProp9 (BtlInvProp/BtlHandProp); quantity arithmetic keeps bit 8
  (use/throw BtlDecQty, arrows, equip changes BtlHandQty /
  BtlArrowsOntoHand / BtlHandOntoInv, steal merges only bit-8-clear
  slots); the list draws GBA names and icons with bit 8 (DrawRow,
  BtlListEquip, BtlItemByte) and counts without it. Exact-id checks ($C8
  Crystal, $CE Potion...) need nothing: new ids have low bytes $0C-$54.
  Tested: Lightbringer x1, Perseus Arrow x20, Hero's Shield listed with
  their names, icons and counts, greyed for a dark knight and white for a
  paladin; Lightbringer equipped mid-battle (hand 11 81, Dark Sword back
  to the list) and an Insectus killed with it. Still 8-bit in battle: the
  message variable (the used/stolen item's name shows the proxy's), steal
  and drop ids (SNES monsters only until M1).
- Field and events (I3): bit 8 of the given/selected item ($08FB) is
  FLD_ID8 ($7F:CA88); chests: trigger +3 bit 5 (item and monster chests);
  GiveItem9 (merge with bit 8, arrows by kind, 99 cap, full inventory ->
  the treasure menu with the spoils mask $1815, bit n = spoil n; a monster
  chest keeps its bit in $1815 bit 7 over the battle); $E1 takes only
  bit-8-clear items; new event command `$FC n`: give item $100+n (n < $80)
  or take item $100+(n & $7F) ($EB is the loader's repeat prefix, not
  free); the dialogue item name ({180}, 512 entries) reads bit 8; the
  treasure menu merges with bit 8 (TreasMerge, TreasMergeYX). Tested:
  `e0 11, fc 11, fc 11, fc 42, fc 91` gives Mythril Staff x1, Lightbringer
  x2 (then taken) and the Tabby Suit (42 81). Not yet tested in a game: a
  9-bit chest and the full-inventory treasure menu.
- Shops (I3): `ShopTbl9` (tools/gba_data.py: 48 shops x 8 u16 ids; the
  SNES lists for 0-32 and 43-47, the GBA's new shops 33-42, key items
  dropped first past 8 entries) and `ItemPriceU24` (24-bit prices of all
  512 ids; Megalixir's 650000 does not fit the SNES price byte);
  ShopTypeTbl9 (48 kinds) for event $ED; the list, prices, class marks,
  buying (bit 8 into the quantity) and selling (24-bit unit and total,
  bit 8 kept) read them (ShopItem9, ShopPrice9, ShopClassId, ShopBuyHi,
  SellUnit9, SellTotal9, SellQty9). Tested: shop 41 lists Megalixir at
  650000; bought one (52 81, gil -650000); sold one of two (52 81, +325000).
- Fat Chocobo (I3): giving merges only the same 9-bit item, quantities
  summed with bit 8 kept (FatSame, FatPut); taking moves whole pairs.
  Tested: Lightbringer given onto Mythril Staff x1 + Lightbringer x1 gives
  11 01 / 11 82.
- Megalixir (I4): "restores full HP and MP of all allies" (GBA text 2271;
  its GBA effect is ARM code, the attack table has no entries past $133).
  Battle: its battle kind is the Alarm Clock's ($CC: all allies targeted);
  the slot's 9-bit id is kept when the command is chosen (BQ_USE, by
  slot) and BtlItemProp9 gives Elixir's effect on all allies and the name
  (BV_ITEM9, read by BtlNamePrep). Menu: MenuUse9 (full HP/MP of every
  member not dead or stone, one used). Tested: battle 20 -> 200 HP with
  "Megalixir" in the name window; menu 10 -> 200 HP, 52 82 -> 52 81.
  The Grimoires (Lunar Odin ... Lunar Dragon summons) need new attacks
  and animations: S1.
- Attack power: the battle/menu stat calculation capped only the last
  addition, so Lightbringer (attack 255) + strength/4 wrapped to 9; every
  addition is now capped at 255 (`battle/equip.asm`, ULTIMATE). The earlier
  "60-damage hit" test was made with the wrapped value.

- Monster HP over 65535 (M0, 2026-12-08): bits 16-23 in battle object
  +$71 (current) and +$72 (max); every HP site updated
  (docs/notes/monster_hp_ids.md). Tested with monsters poked to 65552,
  131172 and 100 of 180000 HP: Lightbringer hits give 63727 and 129347
  (the borrow crosses bytes) and the last one kills (dead status).

- 9-bit monster ids (M0): the GBA's new monsters 224-282 are $100-$13A.
  Formation types get bit 8 from BattleHi9 (bit n = type n; filled when
  M1 adds formations), kept per type slot in TYPE_HI; the duplicate merge,
  InitMonster (MonsterProp9 by $BB/$BC, HP bits 16-23 from MonsterHpHi9,
  MP = HP / 16 capped), XP and gil (MonsterXP9 / MonsterGil9), the
  graphics properties (GfxPropBuf: all six readers take a 4-byte copy) and
  the monster names (MonsterName9, LongMonsterName 512) read them.
  `tools/gba_data.py` monsters9 writes interim records: GBA HP, XP, gil,
  attack, magic defense and agility; defense the nearest SNES entry; the
  rest (level, AI, elements, items, graphics) from a proxy SNES monster of
  similar HP and attack, until M1 decodes the GBA's own tables. Tested
  (test ROM: formation 8's first type = Brachioraidos $112): two
  Brachioraidos with 180000 HP and 11250 MP, named, fought to the end;
  victory gives 2 x 65000 XP and gil (the GBA's numbers).

- Grimoires (S1, interim): the GBA has no new attack table entries
  (Double Meteor $AD was only a new name); its Grimoires call Lunar
  summons through ARM code. Here a Grimoire runs the matching SNES summon
  attack through the Summon Book's path (Grimoire9 + FixedSummon: LO
  Zantetsuken, LL Tsunami, LA Asura on the party, LS Diamond Dust, LI
  Hellfire, LR Bolt of Judgment, LT Gaia's Wrath, LB Mega Flare, LD Mist
  Breath). Tested: Grimoire LO switches the action to Zantetsuken and a
  Flying Eye dies. Then: their battle kind is the Summon Book's ($CA:
  its path loads the summon graphics) and Grimoire9 sets the name window's
  9-bit id (BV_ITEM9). Tested: Grimoire LO summons Odin, Grimoire LB
  Bahamut (Mega Flare clears the formation), each named in the window.
  They use the SNES summons' animations and power (the GBA's Lunar
  versions have their own; not ported).

- New monster records (M1): rebuilt from the GBA's tables (corrected
  base 0x0F9110): level and boss flag, HP, stats, elements and statuses
  (resist/absorb, weakness, attack status, immunities), spell power and
  creature type as SNES optional groups. The same rules rebuild 200 of the
  222 SNES monsters byte for byte. Still the proxy's: AI scripts, the
  reaction script, the drop set and the graphics.

- Formations 512-767 (M1): the battle id gets a 10th bit ($1801 bit 1;
  BattlePropByte reads BattleProp9 past $1000, also for btlgfx's music
  byte; BattleHi9 768). `tools/gba_data.py` formations9 converts the GBA's
  512-750: types and counts (more than 3 of a monster take further type
  slots), bit 8, the per-type flags; mold, positions, flags/music and
  cursor from the closest SNES formation (interim until the placements
  are converted: docs/notes/monster_gfx.md). Tested: formation 727 ($2D7)
  loads Brachioraidos alone (180000 HP). Events start them with special
  $F0 before the battle command: `FD F0, EC n` = battle 512 + n (FLD_B10,
  applied in UpdateBattleParams, which recomputes $1801). Tested: an event
  `fd f0 ec d7` starts battle 727.

- New monsters' sprites (M1): `tools/gba_monsters.py` converts the GBA
  sprites (LZ77, 4bpp, 16 colours) of the 48 normal new monsters to SNES
  4bpp tiles in banks $B8-$B9 (segments ex_mgfx0-7), with their sizes
  (MonsterGfxSize9) and palettes (MonsterPal9). The loader takes them
  through GfxPropBuf's GFX9_OWN flag: size (GfxSize9), bank (GfxBank9),
  palette (GfxPal9); the 4bpp transfer now sets word increments first.
  Dark Kain uses the enemy-Kain character sprite. Still proxies: the Lunar
  summons and Zeromus EG (48-colour or 320-tile sprites: boss path).
  Proxies are now ordinary monsters only (boss scripts change forms and
  call monsters). Tested: formations 719 (Storm Dragon, 12x6), 721 (Master
  Flan with Black Flans and White Mousses), 727 (Brachioraidos), 742
  (Grudge Puppet x3) drawn with the GBA sprites; Storm Dragon defeats a
  level-10 Cecil with 9999 HP (that "crash" was the game over).

- New monsters' AI (M1): `tools/gba_ai.py` converts the GBA AI bytecode
  (opcode set read from the GBA interpreter: conditions, turn sequences,
  targets, messages, variables; 152 of 223 SNES monsters convert to an
  equivalent script) into separate tables AIScript9 / AICondScript9 /
  AICond9 / AIAction9 (the SNES ones are full), loaded at battle setup for
  ids $100+ (AI9); new HP thresholds in AICondHP9 with bits 16-23
  (AiHpThr / AiHpGe). A battle sweep of the 33 clean conversions (3 turns
  each, build/test/v3/form9.py) first crashed 21: the SNES AI treats
  condition set 0 as "always" without evaluating it, and the converted
  "always" sets had other indices, so their condition $FF dispatched
  through entry $FF of the condition table. With set 0 reserved for
  "always", all 59 new monsters (including the 26 whose unmappable
  constructs are left out) run a 3-turn battle with their GBA AI: Zeromus
  EG (200000 HP), the Lunar summons, Soldier Monk x8 and the others.

- Multi-palette sprites (M1): the Lunar summons' GBA sprites are tilemaps
  (graphics record +8: u32 2, u32 cells, w, h, then u16 per cell: tile |
  palette << 12) over 3 palettes (48 colours); `flatten` composes them and
  quantizes to 15 colours + clear, as normal 4bpp sprites (up to 256 tiles;
  formations get the VRAM mold by type count, so one type has 256 tiles).
  A blank placeholder graphics record (Lunar Ramuh -> 348) falls back to
  the monster's own. Zeromus EG (20x16, 320 tiles) takes the boss path:
  its flattened sprite is deduplicated (201 tiles) with an SNES boss
  tilemap (BossGfxProp9, BossTilemap9; the boss loader's property, size,
  palette and tilemap reads go through BossByte0-2, GfxSize06/00, GfxPal9,
  BossTmPtr). All 58 drawn new monsters use the GBA's sprites (Dark Kain:
  Kain's character sprite). Tested: Zeromus EG (formation 728) drawn and
  fighting; SNES bosses (Mist Dragon, Scarmiglione, Dark Elf) unchanged. Tested:
  formations 513, 514, 729-735, 738-741 (Lunar Bahamut ... Titan).

- Placements (M1): the new formations' monsters stand where the GBA puts
  them: its (x, y) in 8-px tiles (field 20 x 12) -> SNES MonsterPos $XY
  with X = 0.8 x, Y = y + 4, kept inside the 16 x 17-tile field by the
  sprite's size; new position sets take unused MonsterPos indices (equal
  sets shared; build/u/monster_pos9.asm replaces the table under
  ULTIMATE); cursor set 0 (navigation by screen order); no inherited back
  attack. Tested: 512 (8 Soldier Monks in two rows), 703, 721, 724, 742.

- Drops (M1): the new monsters drop the GBA's four items (MonsterItems9 /
  MonsterItemsHi9, 9-bit) at the GBA's rate (MonsterProp9 +7 bits 6-7;
  the set index is still the proxy's, for Steal); DropSet9 / DropPut put
  a drop's bit 8 in the spoils mask $1815 (bits 0-6; bit 7 stays a monster
  chest's) for the treasure screen. Fixed on the way: MonsterHpHi and the
  XP/gil helpers left B non-zero, which InitMonster's `tax` turned into a
  wrong per-type index. Tested: Lunar Odin (formation 731) drops Grimoire
  LO; the inventory gets 1d 81.

## Left over (small, for P5/P7)

- New items: ~~menu descriptions for ids $100+~~ done 2026-12-08: every
  item shows its GBA description (ItemDescAll, GBA string 1949 + GBA id);
  long ones are cut at the window's 17 cells (P5: the GBA menu layout);
  the battle weapon sprites of new weapons are their proxies'; Steal from
  new monsters gives the proxy's set (fix: take MonsterItems9 of the
  target's type, $29b5 + target - 5; the stolen 9-bit item through the
  battle inventory and the "Stole" message, P7); the "used/stole X" battle message
  variable is 8-bit.
- New monsters: formation music and flags come from the closest SNES
  formation; the Lunar summons called by Grimoires use the SNES summons'
  animations.

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| I1 ✓ | Survey: every RAM location and routine that holds or uses an item id (inventory, equipment, battle copies, shops, events, chests, drops, Fat Chocobo, item-select) | a list with file:line, in docs/notes/item_ids.md | Opus · high |
| I2 ✓ | 9-bit id core: accessors (get/set id of an inventory slot or equipment slot), 512-entry tables in ex, inventory add/remove/sort | the existing game unchanged (make check; ff4u opening and menus) | Opus · high |
| I3 ✓ | Menus, shops, battle, events, chests and drops on the accessors | an item $100+ (poked) shown, used, equipped, bought, sold, stored | Opus · high |
| I4 ✓ | Import the GBA items: names, properties, equipment stats, prices, descriptions, classes, graphics (icons, weapon sprites) | each new item checked in menus and battle | Sonnet · high |
| S1 ✓ | GBA-only spells and monster attacks (attack table, animations) | each in a test battle | Opus · high |
| M0 ✓ | 9-bit monster ids and 24-bit monster HP in battle | a poked monster with 180000 HP fought to the end | Opus · high |
| M1 ✓ | New monsters and bosses (stats, AI scripts, graphics, formations) | each in a test battle | Opus · high |
