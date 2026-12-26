# P2: GBA data and fixes (plan)

Goal: the SNES game's data as FF4 Advance has it: characters (base stats,
level-up, spell learning), equipment and items (stats, prices, element and
status properties), spells and monster attacks, monsters (stats, drops,
gil, XP, AI where it changed), shops, encounter formations; plus the SNES
bugs Advance fixed. New GBA-only content (new monsters, items, dungeons)
is P3/P4.

Method (as FF3 Ultimate's data imports): locate each table in the GBA ROM
(`tools/gba_find.py`: a run of known SNES values at any record size),
decode its record layout, diff it against the SNES table, and import the
differences at build time (generated `build/u/*.asm` replacing the ripped
tables under `ULTIMATE`; the ROMs and their data never enter the
repository). Each import is checked by reading the values back from the
built ROM and by a battle or menu test.

## Survey (2026-12-08)

| SNES table | GBA | Notes |
|---|---|---|
| monsters | 0x0F9114, 28-byte records by monster id | HP u32 +0, XP u16 +4, gil u16 +6 (others to decode); records 224+ are GBA-only monsters (P3) |

## D1-D3 result (2026-12-08)

Advance keeps the J 1.1 numbers for the base game: monsters, equipment,
items, characters, level-ups, spell learning and the shops in use are
identical (docs/notes/gba_data.md). Imported: Meteor's power (200 -> 250),
the Holy Lance's price (74000 -> 37000), four items made unsellable.
Formations are still to be located (expected identical).

## D4: fixes Advance made (from the search summary of the Final Fantasy
## Wiki's version differences; the wiki itself and TCRF are not reachable
## from this environment)

1. Aim can no longer hit KO'd and petrified allies.
2. The Avenger bug: a berserked character does not start attacking
   automatically.
3. The "second form" glitch: reflecting a spell onto a boss stops it from
   changing to its next form.
4. The Sealed Cave glitch.
5. A visual bug that made some spells look different when reflected.

Status: 1 (Aim) done; 5 done 2026-12-26 (a bounced spell is shown whole on the other
side, ex/eff9.asm Eff9Back); 2 is not in this ROM (J 1.1: he strikes by himself, measured);
3 done 2026-12-26 (battle/retal.asm); 4 done 2026-12-26: Teleport after Golbez's scene and
the list of 64 floors (ex/dash9.asm).

Bugs said to remain in Advance (not fixed here either): Yang's HP stops
growing at level 60 (fixed only in the EU release, unconfirmed), the back
row penalty for ranged weapons.

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| D1 | Survey: every table above located, record layouts decoded (`docs/notes/gba_data.md`) | a decoded dump of each table matching the SNES values where unchanged | Opus · high |
| D2 | Diff tool: SNES vs GBA per table, list of changes (reviewed by reading) | change lists in docs/notes | Sonnet · high |
| D3 | Import: monsters, items, equipment, spells, shops, formations, characters | values read back from ff4u; battles and shops tested | Sonnet · high |
| D4 | Bug fixes Advance made (the five above) | each fix shown in a test | Opus · high |
