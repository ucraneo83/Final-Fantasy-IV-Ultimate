# FF4 Advance port: status (2026-12-08)

Plan: docs/plan.md. **Current state and the working order: docs/audit_2026-12-15.md**
(this file stops at 2026-12-08; P4 progress up to 2026-12-09 is in docs/p4_plan.md).

## Done
| Area | What works |
|---|---|
| Base (P0) | everything8215/ff4 disassembly with its history; `make rip` from the Japanese 1.1 ROM (needs `npm ci` once), `make check` builds `ff4-jp1` and matches it byte for byte (CRC32 `CAA15E97`). Ripped data, ROMs and build output are ignored by git. |
| GBA script (P0) | `make gba-text` decodes the whole FF4 Advance script (6287 strings, no errors) from `vanilla_gba/ff4a.gba` to `build/gba/text.en.txt` (untracked). Same format as FF5/FF6 Advance: `TEXT` bank at `0x2E3670`, dialogue font at `0x3D37C4` (two more at `0x3D69D4`, `0x3D8660`); strings end with code `0x0C`. |

## P1 English game
| Step | State |
|---|---|
| ROM expansion | **Done.** `make ff4u` builds `rom/ff4u.sfc`: the 1.1 (J) game in a 4 MB LoROM (header size `$0C`, banks `$A0-$FF` added, `ff4u.lnk`), plus the `ex` module for new code and data. The first 1 MB equals the original except the header's size and checksum; 4000 frames into the opening are identical to the original (frames and work RAM). |
| GBA fonts | **Read.** `make gba-fonts` (`tools/gba_font.py`) writes the dialogue font (12 px) and two 8 px fonts (thin, bold) to `build/gba/`: a width per glyph and the glyphs as SNES-ready bitplane rows. They are in the ROM at `$A08000` (widths), `$A08400` (dialogue), `$A18000` (8 px). Glyph codes are the GBA text codes. Not drawn yet. |
| Test harness | `test/retro.py`: headless SNES (snes9x) and GBA (mGBA) runs with button presses, screenshots and RAM dumps. |
| Dialogue VWF | Designed: `docs/dialogue_vwf_plan.md` (engine notes, measured GBA line widths and page lengths, steps D1-D5). D1 done: VRAM words `$6000-$7FFF` are free outside battle (field opening sampled). D2 done: wider window, BG3 tiles at `$6000` inside the window, fixed tilemap of 448 VWF tiles, tested with a pattern (no text in ff4u until D3). D3 done: the VWF draws GBA-coded text in the GBA dialogue font (test text in every dialogue for now). D4 done: all field dialogue is the GBA script (docs/dialogue_import.md: 1439 SNES strings matched and reviewed, 24 in our own English); item names and gil amounts in messages. D5 done: songs, waits, closing without a key, item names, gil, the prologue (auto-scroll) and the prophecy with the GBA text. |
| Menus, battle, field labels | **Field menus done (V1-V4)**: docs/menu_vwf_plan.md. `ex/menu_vwf.asm` draws every menu label and name in the GBA thin font with the full GBA names (items, spells, classes, characters); main menu, items, magic, equip, status, order, config, save, load, shops, Namingway and naming (English alphabet), Fat Chocobo tested by screenshots. Battle (V5) done: every battle window and list in the GBA font with full GBA names, GBA battle messages and dialogue. Field windows (V6) done: map titles, Yes/No, Gil, item select, item descriptions. **P1 complete** (the "Miss" sprite waits for the graphics work). |


FONT format: the block starts 4 bytes before its tag (like `TEXT`); glyph
offsets count from the block start; a glyph is width, bytes per row, then
2bpp rows (leftmost pixel in the low bits; 1 ink, 2 shadow, 3 icon colour).

## P6 PSP movies (started 2026-12-08)
| Step | State |
|---|---|
| PSP image | `vanilla_psp/ff4cc.iso` (USA, En/Ja/Fr, CRC32 `44D6551B`); `tools/psp_iso.py` lists and extracts it. 16 movies in `PSP_GAME/USRDIR/movie`; the sequels' data (*Interlude*, *The After Years*) is in `PAC1.BIN`: P9/P10, only after the base game is finished. |
| Converter | **Done.** `tools/psp_movie.py` (PSMF demux: raw H.264 + ATRAC3plus in OMA) and `tools/movie_convert.py` (FF3 Ultimate's format): all 16 movies, 251 MB `.msu` + PCM tracks. |
| Player | **Ported** from FF3 Ultimate (`ex/movie.asm`, bank `$A3`). |
| Opening | **Hooked**: the PSP opening plays at power-on before the title (MSU-1 audio, Start skips). |
| Ending and 13 scene movies | **Hooked** in place of their cutscene specials (tools/movie_hooks.txt, tools/event_patch.py, MovieSpecial); without MSU-1 the original specials run. Tested: a Babil movie from a patched event. Placement of the Babil and Crash movies to confirm in play-tests (P7). |

## GBA ROM survey (first pass)
- Control codes (from context, to be confirmed by tracing): `156` newline,
  `16C` wait for a key, `158`-`163` character names in party order (Cecil,
  Kain, Rosa, Rydia, Cid, Tellah, Edward, Yang, Palom, Porom, Edge, FuSoYa),
  `16D`-`178` speaker portraits of the same characters, `17A` NPC speaker,
  `182` narration, `180` item name.
- Advance content named in the script: Cave of Trials B1-B8 (2679-2686),
  Lunar Ruins (2677; messages 4323-4324: "A new dungeon, the Lunar Ruins,
  has emerged on the moon's surface", the paladin's door), Bestiary, a
  "Music Room" title (2564), Quick save.
- A few strings (around 3500-3600) use codes `033`-`05B` that the ASCII map
  does not cover: another glyph set, to be identified.

## Next
- P1: dialogue VWF steps D1-D5 (docs/dialogue_vwf_plan.md), then menus and
  battle, then the rest of the script import.
- D4 (paused for P6): the GBA event scripts show text with opcode `0E` +
  u16 string index, in the same order as the SNES event's dialogue
  commands; next is the GBA event table, then the id mapping.

## P3 New items, spells, monsters (done 2026-12-08)
docs/p3_plan.md. Item ids are 9 bits (the GBA's new items $10C-$154) in
the menus, battle, field, events ($FC), chests, shops (the GBA's new shops
33-42, 24-bit prices), Fat Chocobo, treasure screen and drops; new
equipment has its GBA stats, elements, statuses, spells and job masks;
Megalixir and the Grimoires work. Monster ids are 9 bits (new $100-$13A)
and monster HP 24 bits; the 59 new monsters have their GBA stats, drops,
sprites (4bpp, multi-palette ones flattened, Zeromus EG on the boss path)
and converted GBA AI; the GBA's formations 512-750 with their placements;
events start them with `FD F0, EC n`.
