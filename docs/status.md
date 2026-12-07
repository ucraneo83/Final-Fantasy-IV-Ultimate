# FF4 Advance port: status (2026-12-07)

Plan: docs/plan.md.

## Done
| Area | What works |
|---|---|
| Base (P0) | everything8215/ff4 disassembly with its history; `make rip` from the Japanese 1.1 ROM (needs `npm ci` once), `make check` builds `ff4-jp1` and matches it byte for byte (CRC32 `CAA15E97`). Ripped data, ROMs and build output are ignored by git. |
| GBA script (P0) | `make gba-text` decodes the whole FF4 Advance script (6287 strings, no errors) from `vanilla_gba/ff4a.gba` to `build/gba/text.en.txt` (untracked). Same format as FF5/FF6 Advance: `TEXT` bank at `0x2E3670`, dialogue font at `0x3D37C4` (two more at `0x3D69D4`, `0x3D8660`); strings end with code `0x0C`. |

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
- P1: ROM expansion to 4 MB (LoROM), then fonts and VWF, then the script
  import.
- P6 can start as soon as the PSP image is uploaded (`vanilla_psp/`).
