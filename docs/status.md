# FF4 Advance port: status (2026-12-31)

What each build changed, and what to look at when playing: docs/testing.md. Every finding with its
cause and its addresses, by date: docs/audit_2026-12-21.md. How the parts were built:
docs/p2_plan.md to p4_plan.md, docs/gba_graphics_plan.md, docs/menu_vwf_plan.md, docs/movies.md.
Formats of both games: docs/notes/.

Scope: the content of FF4 Advance with all its menus and extras, on the SNES game. Of the PSP version
only the films (MSU-1). The SNES's own battle transition stays, there is no Quicksave, and the monsters'
turns keep the SNES's pace (the maintainer's decisions).

## The four goals

| Goal | State | Shown by |
|---|---|---|
| Feature complete | Maps, items, spells, monsters, battles, shops, script, menus, bestiary, Music Player, achievements, the change of party, all trials, the Lunar Ruins, Advance's opening film | the tests of each part (test/run_all.py) |
| Sprites and sound | Maps, people, faces, battle backgrounds, monsters (Advance's pictures for all since w74), effects, weapons and songs were compared with Advance | sprite_frames, effects, summons, bg_ground, music_songs and others; the evidence for each kind: docs/evidence.md |
| Mechanics | Rules of the field and of battle: both games' code read or run on the same numbers; the monsters' scripts compared | test/rules/ (rules.py, ai_scripts.py), rest, levels, turn_time |
| Everything played | The whole story from a new game to THE END; the optional places; the Hall of Prayers, the Cave of Trials; the Lunar Ruins to Zeromus EG | the *_play tests, trials_play, ruins_play; five trials by their doors in the Ruins (doors_play), the other four too, in two more games (friends_play) |

## The builds

`make check` builds the untouched original (CRC32 `CAA15E97`), `make ff4u` this game. It is an 8 MB
extended LoROM with 32 KB of save memory: it runs on Snes9x; Mesen 2 has no place for that size (black
screen; tested on a private build with the mapping added, test/v3/mesen_play.py).

The last column counts only units a test names one by one (test/coverage.json), as of the whole run on w77. 0 there does
not mean untested: maps, shops, lines, monsters and the bestiary are gone through by tests that do not note each unit
(docs/evidence.md); "seen" is for notes from playing and is not kept.

<!-- progress:begin (make progress) -->
## Content progress (ff4, generated)

| kind | what | units | imported | partial | kept SNES | unused | missing | tested / seen |
|---|---|---|---|---|---|---|---|---|
| new_map | GBA-only maps (Cave of Trials, Lunar Ruins, ...) | 142 | 142 | 0 | 0 | 0 | 0 | 114 / 0 |
| map_art | vanilla maps drawn with their GBA art | 383 | 334 | 0 | 0 | 49 | 0 | 0 / 0 |
| map_string | GBA strings shown by the new maps' events | 813 | 813 | 0 | 0 | 0 | 0 | 0 / 0 |
| new_item | the GBA's new items | 73 | 73 | 0 | 0 | 0 | 0 | 73 / 0 |
| new_monster | the GBA's new monsters | 59 | 59 | 0 | 0 | 0 | 0 | 0 / 0 |
| formation | the GBA's formations 512-750 | 242 | 242 | 0 | 0 | 0 | 0 | 48 / 0 |
| shop | GBA shops | 46 | 46 | 0 | 0 | 0 | 0 | 0 / 0 |
| battle_bg | GBA battle backgrounds | 22 | 21 | 0 | 0 | 1 | 0 | 0 / 0 |
| movie | PSP movies (MSU-1) | 15 | 15 | 0 | 0 | 0 | 0 | 14 / 0 |
| gba_string | every GBA string (dialogue, names, battle, menus) | 6287 | 5426 | 0 | 30 | 831 | 0 | 0 / 0 |
| event_script | GBA event scripts a player can start: their lines | 549 | 549 | 0 | 0 | 0 | 0 | 0 / 0 |
| bestiary | bestiary entries | 253 | 253 | 0 | 0 | 0 | 0 | 0 / 0 |
| music_room | Music Player titles | 46 | 46 | 0 | 0 | 0 | 0 | 46 / 0 |

- map_art unused: 27, 34-35, 41, 107, 109-110, 124-125, 130, 149, 155, 174-175, 177-180, 184, ... (no door, event or code leads there; $07C, $09B: a black screen)
- battle_bg unused: 21 (a house: no map, tile or battle of Advance has it (0x0F6780, 0x0FC740))
- gba_string kept snes: 257-261, 2691, 2706, 2745-2746, 2748-2750, 2760, 2782, 2811, 3265, 3267-3277, 3279, 3281, ... (Auto-Dash (user, 2026-12-21); LEVEL, HP, MP: drawn one by one; Lv: the SNES's)
- gba_string unused: 189-214, 239, 262, 265, 1009-1011, 1071-1073, 1215, 1219-1220, 1222-1259, 1261-1297, 1299, 1301-1305, ... (empty or signs; nothing on Advance shows it)
<!-- progress:end -->
