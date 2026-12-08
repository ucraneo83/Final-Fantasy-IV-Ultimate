# FF4 Advance data tables (P2 D1 survey, 2026-12-08)

Found with `tools/gba_find.py` (a run of SNES values at any record size)
and mapped with `tools/gba_layout.py` (the GBA record offset matching each
SNES byte most often). Offsets are file offsets in the USA ROM.

| Table | GBA | Record | Fields found | Diff against SNES (J 1.1) |
|---|---|---|---|---|
| Monsters (224 + GBA-only) | 0x0F9114 | 28 bytes, by monster id | +0 HP u32, +4 XP u16, +6 gil u16, +8 attack (multiplier, power, hit%), +11 defense (multiplier, power), +14 magic defense (multiplier, power), +17 agility (min, max) | HP, XP, gil and attack identical for all 223 SNES monsters; records 224 and up are new (P3) |
| Weapons and armour (176) | 0x0E5A0F | 12 bytes, by item id | +1 attack/defense, +3 hit%/evasion (SNES +2 & $7F); the SNES index fields (+0, +3-+7: element/status sets, equip class, stat bonus) are stored differently | attack and hit identical for all 175 real items |
| Items (48) | about 0x0E6FF5 | 16 bytes | SNES +1 at +1 | to diff |
| Spells and attacks | to locate | | | |
| Formations, shops, characters, level-up | to locate | | | |

Notes
- No SNES table was found verbatim (24-byte runs): the GBA stores its own
  record layouts, so imports go field by field.
- The first diffs show Advance kept the SNES numbers for the base game; its
  changes are expected in bug fixes, a few items and spells, and the new
  content (P3, P4).
