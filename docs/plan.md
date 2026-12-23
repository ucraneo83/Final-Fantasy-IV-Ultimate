# Final Fantasy IV Ultimate: plan

Goal (user, 2026-12-07): the same scope as FF3 Ultimate and FF5 Ultimate, for
FF4. The SNES game, rebuilt from the disassembly, with Final Fantasy IV
Advance as the source of the visual identity, the main content and the
mechanics (script, data, new dungeons, bestiary, menus in the GBA look,
fixes). One difference from the other two projects: the movies come from the
PSP version (*Final Fantasy IV: The Complete Collection*), not from the PSX.

**Scope since 2026-12-22 (user): the GBA's content only.** The PSP's own
content is not ported: no PSP extras, no *Interlude*, no *The After Years*.

1. **Movies:** the PSP's, on the SNES through MSU-1 (done; they stay).
2. **Everything else follows the GBA**, as in FF3 and FF5 Ultimate, with
   every menu and extra of that game (Bestiary, Music Player, cleared-game
   save).
3. **Achievements** (P8): a list and a screen very similar to FF6
   Ultimate's (FF4 has no jobs, so not FF5's).

As in the other projects, no copyrighted data is committed: the SNES data is
ripped from the user's Japanese ROM (`make rip`), the Advance data, text and
fonts are read from the user's GBA ROM at build time (`vanilla_gba/ff4a.gba`),
and the movies are made from the user's PSP image
(`vanilla_psp/`).

## Sources

| Source | File | Check |
|---|---|---|
| Final Fantasy IV 1.1 (J), SFC | `vanilla/` (any name) | CRC32 `CAA15E97`; `make check` rebuilds it byte for byte |
| Final Fantasy IV Advance (USA) | `vanilla_gba/ff4a.gba` | CRC32 `FEEEBDE4`, game code `BZ4E` |
| Final Fantasy IV: The Complete Collection (PSP) | `vanilla_psp/` | not uploaded yet |

## What is different from FF3 and FF5 Ultimate

- **The base is the Japanese 1.1 ROM**, as in FF5 Ultimate. FF4 had an
  English SNES release (Final Fantasy II, US), but it is a cut-down game
  (abilities, items and difficulty removed), and Advance follows the full
  Japanese game. The English text comes from the GBA script from the start,
  so the script import and the English fonts come first. Upstream's
  `LANG_EN` code paths (the FF2 US text engine and 8x8 font handling) are a
  possible starting point for the English renderer; none of the FF2 US data
  is used.
- **LoROM, 1 MB.** FF3 Ultimate is HiROM. FF4 is expanded within LoROM (up
  to 4 MB, banks `$80-$FF`), which MSU-1 supports.
- **FF4's own engine.** The SNES code is not the FF5/FF6 engine, so engine
  work (VWF, menus, new events) does not carry over from FF3 Ultimate
  directly; the method and the tools do.
- **Same TOSE engine on the GBA.** The FF5/FF6 Advance decoders carry over
  with new offsets: one `TEXT` bank of 6287 strings and three `FONT` blocks
  of the same layout. Strings end with code `0x0C` (not `0x0D`).
- **Movies from the PSP, not the PSX.** PSP movies are PMF files (H.264
  video, ATRAC3plus audio). FF3 Ultimate's MSU-1 player (224x120, 256
  colours, 15 fps) is reused; `tools/movie_convert.py` gets a PMF input
  step (ffmpeg decodes both streams).

## Phases (suggested model · effort)

State of each phase and the working order since 2026-12-15:
docs/audit_2026-12-15.md (work packages W0-W9).

| Phase | Content | Model |
|---|---|---|
| P0 Foundation | Disassembly (everything8215/ff4) building FF4 1.1 (J) byte for byte; GBA script decoder; plan. **Done.** | Opus · high |
| P1 English game | ROM expanded (LoROM, 4 MB); GBA fonts (dialogue, menu, 8x8) read at build; VWF for dialogue, field menus and battle; the whole GBA script imported (names, menu labels, dialogue, battle messages, descriptions, map titles). Result: the SNES game, fully in Advance's English. **Done** (2026-12-08; the "Miss" sprite is left for the graphics work of P5). | Opus · high |
| P2 GBA data and fixes | Advance's changes to characters, spells, items, monsters, shops and formations (table diffs against the GBA ROM); the SNES bugs Advance fixed. | Sonnet · high |
| P3 New items, spells, monsters | Advance's new equipment (the characters' best weapons and armour), new monsters and bosses (stats, AI, graphics). **Done** (2026-12-08: docs/p3_plan.md; 9-bit items everywhere, 59 new monsters with their GBA stats, sprites, AI, drops and 239 formations; Grimoires and Megalixir). | Opus · high |
| P4 New content | Cave of Trials (B1-B8) and the party changes of the late game; Lunar Ruins and its trials and bosses; maps, events, dialogue, formations, chests, as in the GBA. | Opus · high |
| P4G GBA graphics | Every graphic asset taken from the GBA (user, 2026-12-08: the GBA tiles and backgrounds are higher quality): all field maps and tilesets, the world maps, battle backgrounds, character battle and field sprites, NPCs, portraits and the menu graphics; monster sprites are already GBA (P3). Plan: docs/gba_graphics_plan.md. | Opus · high |
| P5 Extras and menus | Bestiary, the Music Room (if the GBA has one: its title is in the script), dash, Advance's Config options, the GBA menu look, cleared-game flag. Quick save not ported (as in FF3 Ultimate). | Opus · high (Music Room: Sonnet · medium) |
| P6 PSP movies | The PSP movies through MSU-1, when the PSP image is uploaded (can start any time after that; it does not depend on P1-P5). | Sonnet · high |
| P7 Regression and play-tests | Vanilla build kept byte-exact (`make check`); data tables against both ROMs; event sweeps; full play-through. | Sonnet · medium |
| P8 Achievements | Done 2026-12-22 (docs/achievements_plan.md). Like FF6 Ultimate's: Master first, checked quietly from the saved data (no pop-up), kept per save, the list in the main menu where Advance has Quicksave: pages of five, icons from the game's art in colour or grey, a description. (Until 2026-12-22 P8-P10 were the PSP extras and the sequels: dropped by the user.) | Opus · high |

Model and effort follow FF3 Ultimate: reverse engineering, engine code and
events on Opus · high; table imports and porting existing tools on Sonnet ·
high; regression sweeps on Sonnet · medium. A phase is split, and its rows
get their own model, when its own plan is written.

Each phase keeps the vanilla Japanese build available (`make check`), so every
engine change can be compared against the original game, as in FF3 and FF5
Ultimate.
