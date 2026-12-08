# Dialogue import (P1 D4): SNES dialogue -> FF4 Advance script

The ff4u build shows, for every SNES dialogue string, the FF4 Advance string
that says the same thing, drawn by the VWF (docs/dialogue_vwf_plan.md).

## The table

`tools/dlg_map.json` (committed; indices only, no text):

    {"e1": {"31": [3242], ...},         event dialogue bank 1, ids 0-511
     "e2": {...},                       event dialogue bank 2, ids 0-255
     "map": {"0": {"2": [3762], ...}},  NPC dialogue: map -> string -> GBA
     "map_count": {"0": 17, ...}}       strings in each map's SNES block

A value is one or more GBA text indices (several are shown one after the
other, with a page break: the GBA sometimes splits one SNES string).
`tools/dlg_extra.txt` (committed, our own wording) gives English for the 24
SNES lines the GBA has no counterpart for. Anything else (the "Ｔ"/"Ｄ"
debug strings) shows "(no GBA text)".

At build time `tools/gba_dlg.py --import` reads the table, takes the strings
from the user's GBA ROM and writes `build/gba/dlg.asm` (untracked): the text
in GBA codes in banks `$A5-$B4`, pointer tables in `$A4`, the GBA item names in
SNES item order (string 3997 + item id) and the digit codes.

## How the table was made (2026-12-08)

1. The GBA re-authored the event scripts (1241 scripts at `0x392A5C`: count,
   offsets, data; text command `0E` + u16), so there is no exact table to
   read. What holds: the GBA text bank lists a scene's strings in the order
   the SNES event shows them.
2. `tools/dlg_align.py` aligned every SNES event and every map's NPC lines
   against the text bank (Smith-Waterman on speaker sequences, names, proper
   nouns, length): 1252 of 1858 strings proposed.
3. Every one of the 1858 strings was then checked by reading the Japanese
   against the English (10 review packets): NPC lines in particular are in a
   different order in the GBA. Result: 1439 strings with GBA text, 24 with
   our own English, the rest debug filler.
4. `tools/dlg_merge.py` writes the table from the proposals and the reviewed
   answers.

To redo: `make rip gba-text`, then `python3 -I tools/dlg_align.py
build/dlg/proposal.json build/dlg/review.txt`, review, and
`python3 -I tools/dlg_merge.py build/dlg/proposal.json build/dlg/answers
tools/dlg_map.json`.

## Runtime (ex/vwf.asm)

- `GetDlgPtr0/1L/1H/2` end with `VwfStartMap/E1L/E1H/E2`, which look up the
  pointer of the SNES dialogue (map dialogue: map `$1702` + 256 if `$1701`,
  string `$B2`).
- Codes: glyphs, `156` newline, `16C` page end, `158-163` names, `180` item
  name (`$08FB`), `17E` number (`$08F8-$08FA`, for gil), `00C` end;
  portraits and speaker marks draw nothing (the name and colon are in the
  text).

## Tested

The opening (airship, Baron) plays in the GBA's English in order; "Found
{item}." and "Found {n} gil." with a poked item and amount.
