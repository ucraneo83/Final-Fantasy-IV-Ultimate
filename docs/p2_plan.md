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

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| D1 | Survey: every table above located, record layouts decoded (`docs/notes/gba_data.md`) | a decoded dump of each table matching the SNES values where unchanged | Opus · high |
| D2 | Diff tool: SNES vs GBA per table, list of changes (reviewed by reading) | change lists in docs/notes | Sonnet · high |
| D3 | Import: monsters, items, equipment, spells, shops, formations, characters | values read back from ff4u; battles and shops tested | Sonnet · high |
| D4 | Bug fixes Advance made (list from the community docs and the diffs) | each fix shown in a test | Opus · high |
