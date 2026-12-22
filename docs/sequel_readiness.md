# Ready for the PSP content: rules for tools, checks and the ROM (2026-12-15)

**Dropped by the user on 2026-12-22: no PSP content is ported (P8 extras, P9,
P10); only its movies stay. The rules for tools, checks and ROM room below
still hold for the GBA port.**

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
   game or in the sequels. Content that does not fit means a bigger ROM
   (rule 2), never the MSU file.
2. **One ROM, three games** (user, 2026-12-15: one complete game like the
   PSP collection, not three separate ones). A title menu in the PSP's
   manner chooses *Final Fantasy IV*, *Interlude* or *The After Years*;
   each has its own saves. Consequences:
   - **The ROM grows to 8 MB, extended LoROM.** Probed 2026-12-15
     (a probe tool, removed once the layout was built): the current game as an 8 MB image plays
     its opening unchanged (snes9x maps it as "jumbo LoROM"). The file's
     first 4 MB are banks `$80-$FF`, the second 4 MB banks `$00-$7D`; the
     original game's megabyte must sit at `$00-$1F` (file `$400000`), the
     header at `$00:FFC0` (file `$407FC0`). That leaves 7 MB for everything
     new, against 3 MB now: about 4.4 MB for the two sequels and the menu
     with today's base game (2.6 MB of new data), more after W4. To verify
     before relying on it: another emulator core (bsnes or Mesen) and the
     user's MSU-1 hardware. 8 MB is the ceiling of this mapping: the three
     games must fit in it, so ROM space is budgeted per game from now on.
     **Done 2026-12-16 (W4 layout):** ff4u.lnk builds the 8 MB image (file
     order banks `$80-$9F`, `$A0-$FF`, `$00-$1F`, `$20-$7D`, the `$7E-$7F`
     hole filled); header size byte `$0D`, checksum at file `$407FDC`
     (tools/calc-checksum.js). Banks `$80-$9F` no longer mirror the
     original megabyte (no code uses FastROM or long addresses there).
     snes9x: `Map_JumboLoROMMap` ($00-$3F:8000 -> file `$400000+`, $40-$7F
     -> `$600000+`, $80-$FF -> `$000000+`, 32 KB per bank; save RAM at
     `$70-$7D:0000-7FFF` as before). The map segments ex_map50-90 have banks
     `$20-$48` of their own. 4.2 MB free after the move.
   - **Shared assets are stored once.** *The After Years* reuses the base
     game's world, towns, dungeons, monsters and music: in one ROM they cost
     nothing extra. Importers must find an asset already in the ROM before
     adding it (compare content, not names).
   - **A game id at run time.** The engine's tables that differ per game
     (events, trigger scripts, dialogue, map lists, switch meanings, starting
     party, shops) are reached through a per-game base chosen by the title
     menu, not by fixed labels. New engine code takes its tables this way
     from now on; existing code is converted when the menu is built.
   - **Saves per game.** The save RAM (32 KB now, a 2 KB extension per slot)
     is laid out as three regions, one per game, each with its slots; a
     save of one game is never read by another. *The After Years* also keeps
     per-tale clear data inside its own region.
   - **The title menu** (after the base game is complete, with P9): the
     PSP's game selection, then each game's own title and load screen.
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
   entry in the title menu, its test list). The walker, the battle driver, the explorer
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
| W4 (extended) | ROM budget per game, the map tool split of rule 1, and the 8 MB layout of rule 2: the link file with the original megabyte at `$00-$1F` and new banks `$20-$7D` and `$80-$9F`, the header moved, `make check` untouched, `make test` on the 8 MB ROM | `make ff4u` builds the 8 MB ROM; all tests pass on it; the free space per game budget is printed | Opus · high |
| with P9 | The game selection menu (PSP manner), the game id and per-game table bases, the three save regions | each game starts from the menu with its own saves; a walk test per game | Opus · high; menu design Fable · high |
| P8a (after the GBA port) | PSP survey, second pass: the index's remaining record kinds, `script.bin`'s VM, the text, the map cell format, the `.dat` records; what the PSP base game has that the GBA lacks (scope with the user) | docs/notes/psp_survey.md answers each; a list of extras to choose from | Fable · high (formats), Opus · high |
| P9 | *Interlude* as the pilot of the PSP pipeline: it reuses the base game's places with new events, few new assets | *Interlude* started from the menu and played to its end by a walk test | Opus · high |
| P10 | *The After Years*: engine (Bands, moon phases, tales), then content tale by tale | planned when P9 is done | Opus · high; engine design Fable · high |

Open question for the user, to settle before P8a: a decrypted copy of the
PSP program (needed for the Band and moon formulas).

Settled (user, 2026-12-15): the scope of the base game is the GBA game on
the SNES with all its content and mechanics; MSU-1 carries the movies and
nothing else (rule 0); the three games are one ROM with a selection menu
and separate saves (rule 2).
