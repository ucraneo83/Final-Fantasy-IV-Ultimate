# Ready for the PSP content: rules for tools, checks and the ROM (2026-12-15)

The base game is finished from the GBA first (user, 2026-12-15); then, in
this order, the base game's PSP-only extras (P8), *Interlude* (P9) and *The
After Years* (P10), all from the PSP image (docs/notes/psp_survey.md).
Nothing PSP-only is imported before the GBA port is complete. This file
says what the work done until then must respect, so the later phases reuse
it instead of rewriting it.

## 1. What changes with the PSP as a source

| | GBA (now) | PSP (later) |
|---|---|---|
| Data access | offsets in one ROM | a packed archive of named files (tools/psp_pac.py) |
| Pictures | 4bpp tiles, 16-colour palettes, SNES scale | TIM2, 256 colours or direct colour, twice the scale |
| Maps | tile set + metatiles + attribute planes | cell file + collision file per room |
| Events | the GBA script VM (tools/gba_script.py) | `script.bin` / `exscript.bin` (another VM, to decode) |
| Tables | records at ROM offsets | `monster.dat`, `item.dat`, `magic.dat` ... |
| Program | readable | encrypted (formulas need a decrypted copy) |
| Mechanics | the SNES game's | plus Bands, moon phases, tales |

The SNES side is the same in every case: the new-map engine
(ex/field9.asm), extended events and trigger scripts, 9-bit items and
monsters, the VWF text, the walker and battle driver of the tests.

## 2. Rules from now on

1. **Front end / back end.** A tool that reads a source (GBA or PSP) hands
   over plain data; what builds SNES data takes plain data and knows no
   source. Today's state and what to do when a file is next touched:
   - events: `tools/gba_script.py` (front end, GBA VM) -> the command lists
     of `tools/gba_events.py` -> SNES bytes. The command list (`("text",
     n)`, `("battle", n)`, `("yesno", ...)`, conditions) is the neutral
     form: keep it free of GBA ids (strings and maps by a source-tagged id,
     not a bare GBA number) when extending it.
   - maps: `tools/gba_field.py` mixes reading GBA maps with building SNES
     tile sets. New work on it (W4, W5) separates "a map as layers of
     pictures + collision + exits + chests" from "pack it for field9".
   - pictures: encoders take RGB arrays (`tools/gba_battle_bg.py convert`
     already does); loaders are per source. A shared reducer (scale 2:1,
     quantise to n palettes of 15) is the one new piece the PSP needs.
   - text: the VWF renders GBA glyph codes. PSP text will be converted to
     the same codes (same font), not rendered by a second engine.
0. **The ROM alone is the whole game; MSU-1 is for the movies only**
   (user, 2026-12-15). Without MSU-1 everything works and only the movies
   are missing (the original cutscenes play instead). No game data, music,
   text or code may live in the MSU file or depend on the chip, in the base
   game or in the sequels. So content that does not fit one ROM means
   another ROM (rule 2), never the MSU file.
2. **One ROM per game.** The base game's ROM has 409 KB free and the
   sequels need megabytes. Each game is its own ROM image built from the
   same engine source with its own content: `ff4u` (base game), then
   `ff4i` (*Interlude*), `ff4ta` (*The After Years*, by tale if one ROM is
   not enough). The Makefile target and the link file are per game; engine
   code must not assume the base game's tables (sizes and id ranges come
   from the game's config, not from literals).
3. **Stable ids in committed tables.** As tools/gba_switches.json does for
   switches: any id the build hands out (switches, new map ids, new item
   and monster ids, event indexes that saves or tests refer to) comes from
   a committed table per game, added to and never renumbered.
4. **Progress is generated, not written.** A manifest per game lists every
   content unit of the source (map, event script, shop, chest, monster,
   item, dialogue string, picture) with its state: imported, reachable,
   covered by a test with a verdict, seen by a person. `make progress`
   prints it and the docs quote it. The base game's manifest is built
   from the GBA ROM now (W1b below); the sequels' from the PSP archive
   with the same report code.
5. **Tests by game.** `test/run_all.py` takes the game as a parameter (its
   ROM, its test list). The walker, the battle driver, the explorer
   (tools/dev/trial_explorer.py) and the smoke tests read ids and tables
   from the game's config: no `rom/ff4u.sfc` or GBA map numbers inside
   shared modules.
6. **ROM space is a tracked number.** `make test` prints the free space
   per segment kind (tools/dev/rom_banks.py) and fails under a floor, so a
   phase cannot quietly use what the next one needs.

## 3. Work this adds to the plan (docs/audit_2026-12-15.md)

| # | Work | Done when | Model · effort |
|---|---|---|---|
| W1b | The progress manifest for the base game (rule 4) and the ROM space line in `make test` (rule 6) | `make progress` lists every GBA content unit with its state; status.md is generated from it | Opus · high (design), Sonnet · medium (fill in) |
| W4 (extended) | ROM budget, and with it the map tool split of rule 1 and the per-game build of rule 2 (a second, empty game target that builds and boots) | `make ff4i` builds a ROM with the engine and no base-game content tables it does not own | Opus · high |
| P8a (after the GBA port) | PSP survey, second pass: the index's remaining record kinds, `script.bin`'s VM, the text, the map cell format, the `.dat` records; what the PSP base game has that the GBA lacks (scope with the user) | docs/notes/psp_survey.md answers each; a list of extras to choose from | Fable · high (formats), Opus · high |
| P9 | *Interlude* as the pilot of the PSP pipeline: it reuses the base game's places with new events, few new assets | `ff4i` played to its end by a walk test | Opus · high |
| P10 | *The After Years*: engine (Bands, moon phases, tales), then content tale by tale | planned when P9 is done | Opus · high; engine design Fable · high |

Open question for the user, to settle before P8a: a decrypted copy of the
PSP program (needed for the Band and moon formulas).

Settled (user, 2026-12-15): the scope of the base game is the GBA game on
the SNES with all its content and mechanics; MSU-1 carries the movies and
nothing else (rule 0). If *The After Years* does not fit one 4 MB ROM it is
split into several ROMs (by tale), each complete without MSU-1.
