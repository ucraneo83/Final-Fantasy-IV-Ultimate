; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/ex.asm                                                            |
; |                                                                            |
; | description: code and data added by FF4 Ultimate (banks $A0-$FF)          |
; |                                                                            |
; | The GBA data is made at build time from the user's FF4 Advance ROM        |
; | (tools/gba_font.py -> build/gba); none of it is in the repository.         |
; +----------------------------------------------------------------------------+

.p816

.include "const.inc"
.include "hardware.inc"
.include "macros.inc"
.include "vwf.inc"

.import ExecSound_ext, ItemName, EquipProp, RNGTbl, TfrSprites
.import MonsterXP, MonsterGil, MonsterGfxProp, MonsterName, BattleProp, MonsterGfxSize
.import AIScript, AICondScript, AICond, AIAction1, AIAction2, AICondHP
.import BossGfxProp, BossTilemapPtrs, MonsterItems
.import MapProp, MapTileProp, MapTileset, LoadBGGfx, LoadMapPal
.import LoadBGAnimGfx, TfrBGAnimGfx, MapTriggers1, MapTriggersPtrs

; ------------------------------------------------------------------------------

; GBA fonts: glyph codes are the GBA text codes ($000-$154)
; .wid: advance width of each glyph (pixels)
; .gly: <height> rows of two words (plane 0, plane 1), bit 15 = leftmost pixel

.segment "ex_font"

FontDlgWidth:
        .incbin "../build/gba/font_dlg.wid"
FontThinWidth:
        .incbin "../build/gba/font_thin.wid"
FontBoldWidth:
        .incbin "../build/gba/font_bold.wid"

        .align  $0100
FontDlgGfx:
        .incbin "../build/gba/font_dlg.gly"

; the 8-pixel fonts fill most of the next bank
.segment "ex_font2"

FontThinGfx:
        .incbin "../build/gba/font_thin.gly"
FontBoldGfx:
        .incbin "../build/gba/font_bold.gly"

.export FontDlgWidth, FontThinWidth, FontBoldWidth
.export FontDlgGfx, FontThinGfx, FontBoldGfx

; ------------------------------------------------------------------------------

; ------------------------------------------------------------------------------

; dialogue VWF (docs/dialogue_vwf_plan.md)
;
; The dialogue window shows BG3's right screen ($2C00) with BG3 tiles at
; $6000: tile ids $000-$0FF are a copy of the font, $100-$2BF the VWF tiles.
; The right screen is a ring of 4 page slots (8 tile rows each, as in the
; original); a slot has 4 lines of 2 tile rows, 28 tiles wide (columns 2-29,
; 224 px). Slots 0/2 use the first 224 VWF tiles, slots 1/3 the second
; 224, so the page that scrolls out keeps its tiles while the next is drawn.
; Tile of (half h, line l, row k, column c) = $100 + h*224 + l*56 + k*28 + c.

.segment "ex_vwf"

; bg3 right screen, 32x32 (2 KB): frame sides from the font (tiles $19,
; $1A), everything else a VWF tile, priority set
DlgVwfMap:
.repeat 32, row
        .word   $2000, $2019
    .repeat VWF_COLS, col
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
    .endrepeat
        .word   $201a, $2000
.endrepeat

; the same without the frame sides, for auto-scrolling text (the prologue:
; no window, the text over the picture)
DlgVwfMapPlain:
.repeat 32, row
        .word   $2000, $2000
    .repeat VWF_COLS, col
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
    .endrepeat
        .word   $2000, $2000
.endrepeat

; blank VWF tiles (window colour 1), sent at map load: 448 tiles
VwfBlankGfx:
.repeat 2 * VWF_HALF * 8
        .byte   $ff, $00
.endrepeat

.export DlgVwfMap, VwfBlankGfx, DlgVwfMapPlain

.include "vwf.asm"
.include "face9.asm"                     ; speaker portraits
.include "../build/u/yesno_tiles.inc"
.include "yesno9.asm"                    ; the YES / NO box

; ------------------------------------------------------------------------------

; ------------------------------------------------------------------------------

; MSU-1 movie player (PSP movies, docs/movies.md)

.segment "ex_movie"

.include "movie.asm"
.include "../build/u/flight9.asm"               ; the flight without a movie
.include "flight9.asm"
.include "../build/u/verse9.asm"                ; the legend in the ending
.include "verse9.asm"
.include "../build/u/sky9.asm"                  ; the sun, Earth and the moons there
.include "sky9.asm"
.include "../build/u/prologue9.asm"             ; the picture as Cecil leaves Baron
.export Space9

.export PlayMovie_ext

; ------------------------------------------------------------------------------

; ------------------------------------------------------------------------------

; proportional menu text (docs/menu_vwf_plan.md)

.segment "ex_menu"

.include "menu_vwf.asm"
.include "btl_vwf.asm"
.include "fld_vwf.asm"

.segment "ex_items"

.include "items.asm"

; ------------------------------------------------------------------------------

; P4: the GBA's new field maps (ex/field9.asm, tools/gba_field.py)

.segment "ex_field"

.include "field9.asm"
.include "../build/u/item_desc9.asm"            ; every item's description

; ------------------------------------------------------------------------------

; P4G G3: the world maps drawn from the GBA (ex/world9.asm, tools/gba_world.py)

.segment "ex_field"

.include "world9.asm"

; P4G G4: the battle backgrounds from the GBA (ex/battle_bg9.asm)

.segment "ex_field"

.include "battle_bg9.asm"

; P4G G6: the menu portraits from the GBA (tools/gba_sprites.py)

.include "../build/u/portrait9.asm"

; P4G G5: the field sprites from the GBA (ex/sprite9.asm)

.segment "ex_field"

.include "sprite9.asm"
.include "vehicle9.asm"                 ; the world map's vehicles
.include "../build/u/vehicle9.asm"
.segment "ex_field"                     ; (sprite9.asm's data ends in ex_spr*)

; 32 KB save ram: a 2 KB extension per slot (ex/sram9.asm)

.include "sram9.asm"
.include "dash9.asm"                    ; Advance's dash (after sram9: EXT9)
.include "bestiary9.asm"                ; Advance's bestiary (EXT9)
.include "achieve9.asm"                 ; P8: the achievements (EXT9)
.include "../build/u/dust9.asm"
.include "clear9.asm"                   ; W3 E1: after THE END (EXT9)
.include "../build/u/staff9.asm"
.include "staff9.asm"                   ; the staff roll
.segment "ex_field"

; ------------------------------------------------------------------------------

; ------------------------------------------------------------------------------

; GBA dialogue (tools/gba_dlg.py --import: pointer tables + text, untracked)

.include "../build/gba/dlg.asm"

; ------------------------------------------------------------------------------

.include "title9.asm"                  ; W3 E2: the title menu
.include "grad9.asm"                   ; the windows' gradient
.include "../build/u/intro9.asm"
.segment "ex_intro"
.include "../build/u/filmsnd9.asm"        ; .. two sounds of its own
.include "intro9.asm"                  ; Advance's opening film
.include "../build/u/music9.asm"
.include "music9.asm"                  ; W3 E3: the Music Player
.include "vm9.asm"                     ; the new maps' scripts and people
.include "cid9.asm"                    ; Cid's trial, on the overworld
.include "mist9.asm"                   ; the mist of Mist's cave
.include "land9.asm"                    ; the squares one leaves rooms to
.include "par9.asm"                    ; BG2's scroll: a floor far below
.include "dmg9.asm"                     ; the numbers of damage and healing
.include "shade9.asm"                   ; the shadows and signs of the party
.include "flash9.asm"                   ; a monster about to act, and one that dies
.include "gauge9.asm"                  ; the battle's time gauges
.include "effpal9.asm"                 ; the colours of the SNES-drawn effects
.include "pose9.asm"                    ; the new monsters' pictures and scenes
.include "grim9.asm"                    ; the new monsters' pictures and scenes
.include "rules9.asm"                  ; Advance's rules of battle
.include "cmd9.asm"                    ; the trials' prizes: the commands they change
.include "eff9.asm"                     ; Advance's spells and attacks
.include "cast9.asm"                   ; the last scenes with another party
