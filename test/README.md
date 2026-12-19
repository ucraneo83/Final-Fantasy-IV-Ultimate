# Test harness

`test/retro.py` runs a ROM headless through a libretro core and can press
buttons, save screenshots and dump work RAM. It needs the Debian/Ubuntu cores:

    apt-get install libretro-snes9x libretro-mgba

Examples:

    # title screen and the opening, screenshots at frames 700 and 3000
    python3 -I test/retro.py rom/ff4u.sfc --frames 3001 --shot 700,3000 \
        --press 900:start,1100:start --out build/test/boot

    # the GBA reference (same script, .gba picks the mGBA core)
    python3 -I test/retro.py vanilla_gba/ff4a.gba --frames 1200 --shot 1199

GBA runs boot through the real BIOS when `vanilla_gba/gba_bios.bin` is
there (the GBA BIOS, 16384 bytes, MD5 `a860e8c0b6d573d191e4ec7db1b1e4f6`;
never committed): `--system` defaults to `vanilla_gba` for `.gba` files.

As a module, `Retro(core, rom)` gives `run(n)`, `press(btn)`, `rgb()`,
`frame_png(path)`, `wram()` and `sram()` for scripted tests.

`test/v3/` holds the scenario scripts used during development (save and
reload, a whole Lunar Ruins run, hub doors, the credits, battle backgrounds,
formations ...). Run them from the repository root after
`mkdir -p build/test/v3/{world,pool,bbg,sweepf,open}`; `test/form_sweep.py`
renders every GBA formation. Set `FF4U_SNES_CORE` / `FF4U_GBA_CORE` when the
libretro cores are not the Debian/Ubuntu ones. Local setup: docs/local_setup.md.

## make test

`make test` (test/run_all.py) builds `rom/ff4u.sfc` and runs 43 tests in
parallel, a verdict line each (`T="trial kain"` runs those whose names
contain a word; `python3 test/run_all.py -j 4` limits the parallelism):
`make check`, a new game played to Baron castle (test/newgame_smoke.py),
the load of all 383 vanilla maps (test/sweep_all.py), the Lunar Ruins
trial tests, the six trial walks (test/walk.py walker, test/battle.py
menu fights, test/mapdump.py live map dump), the portrait screen check
and the switch table test, the field checks (dash, doors opening as
Advance's, the rooms drawn from the SNES layout, the one-frame page turn,
the ships' sky speed, layers A and B apart and BG2 streaming on the large
maps, the per-map NPC palettes, the cave maps' own floor tiles, the world
map's rows, BG2 after the menu, the party beside a portrait, the Baron
gate's open picture), the airship deck's battle background on screen, Advance's 15-cell field view, the dialogue box's borders, NPCs' second walking frames, Advance's Config screen, the bestiary's kill counts and list, and
the ROM space floor (tools/rom_space.py: fails under ROM_FLOOR_KB free).
About 10 minutes on 8 cores (2026-12-18).
The verdicts go to build/test/results.json.

## make progress

`make progress` (tools/progress.py, docs/sequel_readiness.md rule 4)
merges what the generators imported (build/progress/<game>/*.json, written
during the build), the tests that passed and the units they check
(build/test/results.json, test/coverage.json, the map sweep per map) and
what people saw in play-tests (docs/progress/seen_<game>.json), prints a
table per kind of content and rewrites its block in docs/status.md. When a
test checks content, add its units to test/coverage.json.
Tools for finding a trial's route and its flags: tools/dev/
(trial_explorer.py, switch_setters.py, flag_switch.py, state_holds.py,
stage_blocks.py, gba_script_dis.py, audit_switches.py, maprep_coverage.py,
rom_banks.py).

## Checks so far

- `make check`: the 1.1 (J) build matches the original ROM.
- ff4u (4 MB) against ff4-jp1, 4000 frames with Start/A presses into the
  opening: every sampled frame and the final work RAM are identical
  (2026-12-07).
