# P1: dialogue VWF with the GBA font (plan)

Goal: field dialogue drawn proportionally in the FF4 Advance dialogue font
(12 px, `build/gba/font_dlg.*`), with the GBA's own line breaks and pages, in
the ff4u build only (`ULTIMATE`). The vanilla build stays byte-exact.

## How the Japanese game draws dialogue (field/window.asm)

- `DecodeDlgText` decodes one page: up to 4 lines of 24 fixed cells into two
  buffers, `$0774` (characters) and `$0834` (dakuten row above them), 96
  entries each; codes 0-8 and `$C3` are commands (end, newline, tab, song,
  name, wait, end without key, item name, gil, ellipsis).
- `TfrDlgText` writes the two buffers to BG3's right tilemap (`$2C00`,
  column 4, 2 tile rows a line, low bytes only). Each page goes to one of 4
  slots of 8 tile rows (`$BA & 3`), so the tilemap is a ring of 4 pages.
- `OpenDlgWindow` then scrolls BG3 up by 64 px (`$BB`, 4 px a frame, or
  slowly for auto-scrolling text) so the new page slides in under the old one.
  FF4 Ultimate (2026-12-17): Advance replaces the page in one frame (text
  and portrait; captured in the GBA opening, Cecil's pages), so the 64 px
  are one step, after a first portrait's second nmi (`FACE_STAGE`) so both
  show in the same frame; auto-scrolling text still scrolls.
  test/v3/page_turn.py.
  The window frame comes from `DlgTilesTop/Mid/Btm`, the split between the
  dialogue (right screen) and the map (left screen) from two IRQs.
- VRAM (words): BG3 tiles at `$2000` (256 2bpp tiles of font), BG3 map
  `$2800` (left) and `$2C00` (right), BG1 map `$1800`, BG2 map `$3000`, sprites
  from `$4000`. `$3800-$3FFF` is NOT free (D1: used from the title on).

## D1 result (2026-12-07, ff4u in snes9x, `Retro.vram()`)

Sampled every 100 frames over the title, the opening cutscene, the airship
dialogue and the first battle (9000 frames): VRAM words `$0000-$5FFF` are in
use throughout; words `$6000-$7FFF` (16 KB, 512 2bpp or 256 4bpp tiles) stay
empty until the first battle (frame ~8600), where the monsters use them.
So the dialogue tile area goes at `$6000-$7FFF` (BG3 char base moved there
only while a dialogue window is open, or just the VWF tiles by tile id: BG3
chars are 2bpp, 8 words a tile, so `$6000-$7FFF` holds 1024 tiles, enough for
two 216-tile pages). Not yet sampled: the world map, field menus and the
Lunar/underground maps; D2 re-checks them (battle never draws field dialogue).

## D2 result (2026-12-07)

- `ReloadSubMap` (every sub-map load and every return from battle or menu)
  uploads a copy of the font to `$6000` and the VWF tiles to `$6800`; the
  dialogue IRQ sets BG3 tiles to `$6000` at the top of the window and back
  to `$2000` at the bottom; `TfrDlgWindow` writes `DlgVwfMap` (ex) to the
  right screen; the frame is the English (wider) one: text area columns 2-29.
- Window colours (BG3 palette 0): 0 transparent, 1 window blue (the blank
  tile is all colour 1), 2 grey, 3 white; the font draws white on blue. So a
  VWF tile starts as colour 1 (plane 0 = `$FF`, plane 1 = 0); a GBA ink
  pixel becomes 3 (set plane 1), a GBA shadow pixel 2 (set plane 1, clear
  plane 0).
- Tested on the opening (test pattern): window, both page halves, the slide
  between pages, after two battles and after the world map (screenshots).
- Left for D3: `TfrDlgText` is a stub, so ff4u shows no dialogue text yet;
  the prophecy scene (`Special_32`) draws dialogue without the IRQ, so it
  needs BG3 tiles at `$6000` for the whole screen.

## D3 result (2026-12-07)

- `ex/vwf.asm`: `VwfDecodePage` (in place of `DecodeDlgText`) reads GBA codes
  and draws a page into the buffer at `$7FA000` (tile order, 3584 bytes);
  `VwfTfrText` (from `TfrDlgText` in the nmi) sends 2 lines a frame and
  skips the frame the window tilemap is sent; `OpenDlgWindow` waits for the
  upload (12 frames at most) before showing or scrolling a page;
  `VwfStartText` (end of each `GetDlgPtr`) points at the text.
- Codes: glyphs, `156` newline (a 5th line starts a new page), `16C` page
  end (a newline right after it is skipped), `158-163` the default GBA
  names (`build/gba/names.bin`, `tools/gba_dlg.py`), `00C` end; portraits
  and other codes draw nothing. Glyphs that would pass 224 px are dropped.
- Test (`test/vwf_test.txt`, shown for every dialogue): four pages in the
  opening, names, four lines, clipping, page turns without stale lines, the
  game going on to the next event. Screenshots in build/test/d3*.
- Notes: the field's direct page is `$0600` (`field_dp`), so the ex code
  keeps the caller's D. Bank `$00` has 34 bytes left: new field hooks must be
  `jsl`s into ex. Drawing is slow on full pages (up to ~4 frames before the
  page appears): the per-row bit shifts can be replaced by a table later.

## What the GBA text needs (measured, tools/gba_text.py + font widths)

- Line width: median 108 px, 99.9% at most 212 px, 3 lines over 216 px
  (and the widest are item/ability descriptions, which are menu text).
  The SNES window has 192 px of text room: it must be widened to 27 tiles
  (216 px, columns 2-28 of the 32), frame included.
- Lines per page: 1 (757 pages), 2 (1908), 3 (946), 4 (37); pages of 5 and
  more are lists and staff text, not field dialogue. 4 lines of 16 px fit the
  SNES window as it is.
- Codes: glyphs `$000-$154`; `156` newline, `16C` key wait/new page,
  `158-163` names, `16D-178` portraits (no portraits on the SNES: drawn as
  "Name: " from the name tables), `17A`/`182` speaker kinds, `180` item.

## Design

- Text encoding in ff4u: the GBA codes as they are (1 or 2 bytes, UTF-8
  style), so the import is a copy and the renderer is the only decoder.
- Tiles: a page is 4 lines x 2 tile rows x 27 tiles = 216 BG3 tiles. The
  tilemap of each page slot points at fixed tile ids; the VWF draws pixels
  into a WRAM tile buffer (3456 bytes a page) and DMAs it during vblank, a
  line at a time (864 bytes). Two pages are on screen while one scrolls in,
  so the tile area alternates between two halves; if only the 256 free tiles
  at `$3800` exist, the slide is replaced by clearing the old page first
  (step 3 decides).
- Drawing: per glyph row, shift the plane words right by (x & 7) and OR them
  into the two tiles under it (high byte left, low byte right; three tiles
  for glyphs up to 12 px wide). Ink colour 1, shadow colour 2, as on the
  GBA; the BG3 palette gets the GBA dialogue colours.
- Names: `158-163` copy the current name of that character (RAM `$1500`) and
  draw it with the same font.

## Steps (suggested model · effort)

| Step | Work | Test | Model |
|---|---|---|---|
| D1 ✓ | VRAM survey (libretro video RAM) in town, world, battle, menus: confirm the free BG3 tile area | dumps at 10 places show `$3800-$3FFF` unused, or name the free area | Sonnet · medium |
| D2 ✓ | Wider window frame (27 text tiles), tilemap slots pointing at fixed VWF tile ids, test pattern drawn from ex code | screenshot: frame and a pattern in all 4 lines, map split still right | Opus · high |
| D3 ✓ | VWF renderer in ex (glyph to tile buffer, DMA per line), GBA codes, newline, page end, names | the opening dialogue in English from a hand-made test string | Opus · high |
| D4 ✓ | Import the GBA field dialogue (map and event banks) into the ff4u build; map each SNES dialogue id to its GBA string | every SNES dialogue id points at a GBA string; first hour plays in English | Opus · high |
| D5 ✓ | Commands kept from the SNES side (song, wait, item name, gil, yes/no, auto-scroll) | event sweep of the commands, screenshots | Sonnet · high |

## D5 result (2026-12-08)

- SNES text commands the GBA strings lack are carried over by
  `tools/gba_dlg.py --import`, at the same relative place in the GBA text,
  as private codes the VWF runs: `7F0 nn` song (at the start of its page),
  `7F1 nn` wait then go on without a key (at the end of its page), `7F2`
  close without a key (at the end). Item names `{180}` and numbers `{17E}`
  come from the GBA codes themselves.
- Narrations stored as one GBA string a line (prologue, prophecy) are joined
  with newlines, not pages.
- Auto-scrolling text (`$CB`, the prologue): no window, so the VWF sends a
  tilemap without frame sides (`DlgVwfMapPlain`) before the first page.
- Prophecy (`Special_32`): `VwfProphecy` draws both pages, sends them with
  the font copy and a tilemap whose palette is the line (the special's
  fade-in animates palettes 0-7), and sets BG3 tiles to `$6000`.
- Tested with `test/patch_event.py` (a test ROM whose new game runs a short
  event script: map load + special): the prologue scrolls in English over
  Baron; the prophecy fades in line by line.
- Left for the menus: the yes/no window labels.

## Advance's 15-cell view (2026-12-18, user's choice)

The field masks x 240-255 (field/hardware.asm InitHWRegs: window 1 =
x 1-239 on BG1, BG2 and sprites; the screen wipe is centred on x 120), so
the party (x 112-127) is centred as on Advance's 240-pixel screen. The
dialogue box moves 8 pixels left with it (ex/face9.asm DlgIrqTop9: BG3
h-scroll $108, was $100; the portrait at FACE_X = 8, was 16) and the place
name box one tile left (ex/fld_vwf.asm, x 16-223). The item selection
window (update_item_window_irq, bank $00) is not moved. Test:
test/v3/screen_bar.py.
