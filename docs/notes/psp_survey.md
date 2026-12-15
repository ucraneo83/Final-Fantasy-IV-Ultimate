# PSP Complete Collection: first survey (2026-12-15)

For P8 (the base game's PSP extras), P9 (*Interlude*) and P10 (*The After
Years*). Survey only: by the user's order (2026-12-15) nothing PSP-only is
imported before the GBA port of the base game is complete. Tools:
tools/psp_iso.py, tools/psp_pac.py, tools/dev/psp_*.py. Extracted files go
to build/psp (untracked).

## The image

`vanilla_psp/Final Fantasy IV - The Complete Collection (USA) (En,Ja,Fr).iso`,
880,771,072 bytes, CRC32 `44D6551B`.

| Path | Size | What |
|---|---|---|
| USRDIR/PAC1.BIN | 326 MB | the game data of all three games (packed) |
| USRDIR/PAC0.BIN | 122 KB | its index |
| USRDIR/movie/*.pmf | 16 files, 106 MB | the movies (P6, converted already) |
| SYSDIR/EBOOT.BIN | 3.7 MB | the program, **encrypted** (`~PSP` header) |
| SYSDIR/BOOT.BIN | 3.7 MB | all zeros (a dummy) |
| INSDIR/PAC1.BIN | 331 MB | the data-install copy of the archive |

The program is encrypted: anything that lives only in code (battle formulas
of the Band system, moon phase effects, tables compiled into the program)
needs a decrypted EBOOT (a PSP decryption tool or an emulator's dump: to be
agreed with the user when P8 starts). The data tables and scripts below are
in the archive, not in the program.

## The archive

- PAC0: u32 `$10`, u32 1529 (records), u32 `$5AA8`, u32 `$1E000`; from
  `$20`, 64-byte records. The first 745 are tree nodes (index, parent,
  first, count, count, ...): names are not stored, only 16-byte hashes. The
  rest are file records: two 16-byte hashes, then u16 1, u16 1, u32 id,
  u32, u32 offset in PAC1, u32 packed size, u32 0, u32, u32 unpacked size
  (634 found by shape; other record shapes exist: not all decoded).
- A packed file in PAC1 starts at a 2048-byte boundary: u32 unpacked size,
  then LZSS (Okumura: flag byte, bit set = literal, else 12-bit window
  position + 4-bit length - 3; window 4096 from `$FEE`, zero filled).
  `tools/psp_pac.py unlzss`.
- Most files are containers that list their members by name. A scan of every
  2048-aligned blob (tools/dev/psp_names.py) finds 1427 containers, 659 MB
  unpacked, **6453 named files**.

## What is in it (names only)

| Kind | Files | Notes |
|---|---|---|
| `.tm2` (TIM2 pictures) | 3722 | `ms_###` 611 + variants (monsters), `sms_###` 611 (small versions), `msd_`, `msa_`; `fChara_###` 255 and `TA_fChara_###_#` 192 (field characters); `bchara_#_##`, `bchara_ta_##` (battle characters); `face_#_##`, `face_ta_##` (portraits, 64x56); `bb_##` 61 (battle backgrounds, 512x304, 256 colours); `bfx_`, `ta_effect_` (effects); `image_panel###` (gallery); fonts `font_iwa12/14/16` |
| `.cn2` | 905 | map cells, one per room: `castleroom1_baron_castle_01`, `cave2_sealed_cave_01`, `moonway_true_moon1_01`, `ship_ta_ship_01`, `cave2_RydiaD_01`, `town_lunar_ruins_01`, `*_ta_event_##` ... |
| `.cns` | 482 | `<room>_hit`: the room's collision |
| `.lzs` | 878 | `ms_###`, `msd_###` (per monster; packed data) |
| `.bin` | 374 | `script.bin`, `exscript.bin` (events); `##_##_##.bin` 72 and `s_##.bin` 18 (per chapter or area: to decode); `##eth.bin` / `##form.bin` 14 each (per tale: encounters and formations, by the names); `band_<name>.bin` about 80 and `BtlBandTbl`, `BtlEnemyBandTbl` (The After Years' Bands); `BtlMagicTbl`; `W_ChangeMapData`, `WorldData_List`, `wm_earth##_flag##`, `wm_under##_flag##`; `<area>_a/b/c_flag` |
| `.dat` | 18 | `monster`, `monster_gil`, `item`, `item_gil`, `magic`, `maginit`, `abirity`, `level`, `start`, `chrlist`, `chrlist_evt`, `anim`, `call`, `epk`, `mpk`, `mpidx`, `objpack`, `w_object_list` |
| `.ptb`, `.fab`, `.gmo` | about 30 | battle effect scripts and models |

Not found yet: where the dialogue text is (no file named for it; inside
`script.bin` or an unnamed blob), the sound format.

## What it means for the port

- **Scale.** PSP pictures are twice the GBA's: the screen 480x272 against
  240x160, field characters 32x32 against 16x16, battle backgrounds 512x304.
  A 2:1 reduction gives GBA-size art, so sequel art can enter the same
  pipeline as the GBA's (16-colour sprites, metatile maps) after a reduction
  and colour quantisation step. PSP pictures are 8-bit (256 colours) or
  direct colour: every importer needs a palette reducer (the GBA's are
  16 colours already).
- **Different source formats, same targets.** Maps are cell files plus
  collision files (not the GBA's tile set / metatile / attribute planes);
  events are `script.bin` (not the GBA script VM); data tables are `.dat`
  files (not GBA ROM offsets). Only the *front ends* of our tools are
  GBA-specific; what they produce for the SNES engine is the same.
- **New mechanics in The After Years**: Bands (about 80, with their own
  tables), moon phases, per-tale saves joined in the last tale, new
  characters and monsters (the monster picture set has 611 ids against the
  base game's 283). These are engine work on the battle and menu code, with
  their formulas in the encrypted program.
- **Size.** 659 MB of hi-res data is mostly pictures; reduced 2:1 and to
  16 colours the unique sequel content is a few megabytes, but not a few
  hundred KB: it does not fit the 4 MB ROM (409 KB free): the ROM grows to 8 MB for the
  three games (docs/sequel_readiness.md rule 2), and what the sequels share
  with the base game is stored once.
