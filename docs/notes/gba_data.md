# FF4 Advance data tables (P2 D1 survey, 2026-12-08)

Found with `tools/gba_find.py` (a run of SNES values at any record size)
and mapped with `tools/gba_layout.py` (the GBA record offset matching each
SNES byte most often). Offsets are file offsets in the USA ROM.

| Table | GBA | Record | Fields found | Diff against SNES (J 1.1) |
|---|---|---|---|---|
| Monsters (224 + GBA-only) | 0x0F9110 (corrected; earlier notes used 0x0F9114, i.e. +4) | 28 bytes, by monster id | see "Monsters (M1)" below | HP, XP, gil and attack identical for all 223 SNES monsters; records 224 and up are new (P3) |
| Weapons and armour (176) | 0x0E5A0F | 12 bytes, by item id | +1 attack/defense, +3 hit%/evasion (SNES +2 & $7F); the SNES index fields (+0, +3-+7: element/status sets, equip class, stat bonus) are stored differently | attack and hit identical for all 175 real items |
| Items (48) | 0x0E6FF4 | 16 bytes (part of the attack table below, from entry $B0) | +1 power, +3 hit% | identical except the last two (Siren, Golden Apple: GBA effects) |
| Spells and attacks (256) | 0x0E64F4 | 16 bytes | +0 MP (SNES +5 & $7F), +1 power, +3 hit% | identical for every SNES entry except **$5E Meteor power 200 -> 250**; entries $AD and up are GBA-only (P3) |
| Characters (14) | 0x0F2ACF | 32 bytes, GBA party order (Cecil, Kain, Rosa, Rydia, Cid, Tellah, Edward, Yang, Palom, Porom, Edge, FuSoYa, child Rydia, Golbez) | +9 level, +11 HP, +13 MP, +15 stats x5 | identical |
| Item prices (256) | 0x0ECBE8 | 20 bytes per item, u32 price at +0 | | **Holy Lance 74000 -> 37000**; Sword of Legend, Assassin Dagger, Hand Axe, item $46 -> 0 (not sold); $FC-$FF are GBA-only |
| Shops | 0x0F0EEC | lists of u16: type (0 weapons, 1 armour, 2 items), items, $FF | | GBA shops 0-35 follow the SNES 0-32 with changes (Yoichi Arrow added to the shuriken shop; one item shop's stock differs); 36-42 are new and sell GBA-only items (Bestiary, Gysahl Whistle, Megalixir): after P3. SNES 33-47 are unused placeholders |
| Level-up (13 curves) | 0x0E783C (Cecil, dark knight) | 16 bytes per level: 5 absolute stats, HP gain min/max, u32 cumulative EXP at +12 | | identical (same stats and EXP; the GBA stores totals) |
| Shops in use | | | | the SNES shops the events open (0-24, 26-31) are identical; SNES 25 and 32 are never opened |
| Spell learning | 0x0EE7C0 area | per list: (level, spells..., 0) groups, $FF ends; pointer table just before | | identical for every SNES list |
| Formations | not found (tried u8/u16 monster types, per-monster lists, pairs) | | | expected identical like the rest; to confirm when the new formations are imported (P3 M1) |

Notes
- No SNES table was found verbatim (24-byte runs): the GBA stores its own
  record layouts, so imports go field by field.
- Advance kept the SNES (J 1.1) numbers for the base game almost
  everywhere: the changes found so far are Meteor's power, the Holy Lance's
  price, items made unsellable, and shop stock. The rest of Advance's
  gameplay differences are new content (P3, P4) and code fixes (D4).
- tcrf.net (version differences) is not reachable from this environment;
  the ROM diff is the source.

## Imported (D3, 2026-12-08)

`tools/gba_data.py` writes `build/u/attack_prop.asm` and
`build/u/item_price.asm` from the ripped tables with the GBA's values:
Meteor ($5E) power 200 -> 250; Holy Lance 74000 -> 37000; Sword of Legend,
Assassin Dagger, Hand Axe and item $46 priced 0. Checked in the built ROM
(attack table at file 0x797A0, prices at 0x7A450).

## New items (P3, first look)

- GBA item ids $FC-$144 (names at GBA string 3997 + id); `0x0ECBE8`
  20-byte records cover them too: u32 price at +0 (10 for most new
  equipment: not sold), +4 type bits ($10 weapon, $20 claw/hammer..., $40
  bow, $00 armour?), +8 a pointer for usable items (Megalixir: ARM code),
  +16 an icon or class index.
- The 12-byte equipment table (0x0E5A0F) continues past the 176 SNES
  records with 54 new equipment records (176-229, e.g. 177: attack 98, hit
  90; 181: attack 255, hit 99). The link from a new item id to its record is
  still to find (I4).
- New equipment -> record: the 54 new items with a non-zero icon class
  ($FC-$10C, $116-$138, Scrap Metal $139, Requiem Harp $144; not the
  Grimoires, key items, Megalixir or the Blood-Soaked Lance) take records
  176-229 in item order (count matches exactly; attack values plausible:
  Abel's Lance 230, Thor's Hammer 190, Apollo's Harp 98).
- GBA equipment record (12 bytes): +1 attack/defense, +3 hit/evasion, +6-+10
  stat bonuses (str, agi, vit, int, spi; signed). Every new item's bonuses
  fit the SNES encoding (one value on the selected stats, or the second
  value of a +n/-m pair on the rest). The other bytes (flags, element and
  status, race, who can equip) do not map byte-for-byte onto the SNES
  fields: bit-level decoding still to do (I4).
- Who can equip (decoded for I4): a u16 job mask at record +11, whose high
  byte is the next record's +0 (so +0 is not a field of its own record).
  Bits 0-13: dark knight, dragoon, Rosa, child summoner, engineer, sage,
  prince, monk, Palom, Porom, ninja, lunarian, paladin, adult summoner
  (SNES jobs 0, 1, 5, 2, 10, 3, 4, 6, 7, 8, 12, 13, 9, 11). It matches the
  SNES class of every item but three ($A3 loses the adult summoner, $AA adds
  the white mages, $AF is 14 bits instead of all 16).
- Element, status, creature type: a table of 8 bytes per item (GBA id) at
  0x0EC1BC: +0 element, +2 and +3 the two status bytes (SNES ElementStatus
  order), +6 creature type, +7 flags (bits 0-2 = SNES EquipProp +0 bits
  7-5). Identical to the SNES for every item but the Gorgon Blade (status
  $02 -> $03) and two armours. Armour: SNES +0 bits 0-4 = GBA record +5
  (magic evasion), SNES +3 = GBA +4 (magic defense); weapons: SNES +3 = the
  item record's +16 (spell cast, +2 bit 7 set).

## Monsters (M1 survey, 2026-12-08; checked against the SNES tables)

All tables are indexed by monster id (0-282; 223 is the Mystery Egg
alias of record 0). Offsets are GBA file offsets.

| Table | Offset | Layout | Check |
|---|---|---|---|
| Main record | 0x0F9110, 28 x 289 | +0 level; +4 HP u32; +8 XP, +10 gil (u16); +12 attack (multiplier, power, hit%); +15 defense (multiplier, power); +18 magic defense (multiplier, power); +21 agility (min, max); +23 always $10; +24 0/1 (unknown); +25 spell power (SNES optional byte of flag $10); +26 bit 0 boss (bits 1-2 on major bosses / Lunar summons / last Zeromus forms); +27 creature type (SNES flag $08) | 223/224 each; agility 221 (three GBA changes: Lunasaur, Blue and Red Dragon 43-86); the SNES evasion bytes are not stored (the SNES never used them either) |
| Items | 0x0FB0AC, 12 x 289 | +0 u16 drop rate (SNES +7 >> 6); +2 four u16 item ids (9-bit for new monsters) | 223/224 |
| Elements, status | 0x0FBE38, 8 x 289 | +0 resist/absorb (bit 7 absorb), +1 weakness, +2/+3 attack status, +4/+5 status immunity; +6/+7 always 0 (attack element?) | 224/224 (immunity 2: bit $02 cleared in 18 monsters) |
| Formations | pointers 0x0FDEB8 (751 x u32), data to 0x104064 | slot lists: +0 u16 group (type slot 0-2; bit 4 = SNES BattleProp +0 bits 6-7), +2 u16 monster id, +4 x, +5 y (8-px tiles), +6 0; $00FF ends | 465/512 exact, 508/512 same monsters; 512-750 are new (221 use monsters 224-282) |
| Formation properties | 0x0FC740, 8 x 751 | +0 music?, +2/+3/+4 flag bits partly matching SNES +6 | partial |
| Graphics properties | 0x0F8018, 12 x 362 | +0 graphics id (>= $20: record id - $20), +2 kind (0 normal, 1, 2/3 Lunar summons / Zeromus EG with a pointer at +8, $FF battle-character sprite), +3/+4 width and height in tiles | sizes match 156/175 (19 cropped by a tile) |
| Graphics pointers | 0x0F6FC8, 8 per graphics record | palette pointer (u32 3, u32 count 16 or 48, BGR555, colour 0 clear), graphics pointer (BIOS LZ77: u32 1, u32 tiles, 4bpp tiles row-major) | 347/354 decode to width x height tiles |
| AI scripts | count 0x392A5C, offsets 0x392A60 (relative to 0x393DC4), 1241 entries; monster m = entry 747 + m (main and reaction together) | own bytecode with SNES attack ids: $C0 fight, $C2 nn attack, $FF end, $BC u32 immediate (HP thresholds); other opcodes to decode | attack sets match 189/224 |
