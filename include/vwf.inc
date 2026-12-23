; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: vwf.inc                                                              |
; |                                                                            |
; | description: dialogue VWF layout and work RAM (docs/dialogue_vwf_plan.md) |
; +----------------------------------------------------------------------------+

.ifndef VWF_INC
VWF_INC = 1

; window layout: 4 lines of 2 tile rows, 28 tiles a row, two halves
VWF_COLS = 28
VWF_LINES = 4
VWF_LINE_TILES = 2 * VWF_COLS
VWF_HALF = VWF_LINES * VWF_LINE_TILES   ; 224 tiles
VWF_TILE0 = $0100                       ; first vwf tile id (bg3 at $6000)
VWF_VRAM = $6000 + VWF_TILE0 * 8        ; $6800 (words)
VWF_LINE_BYTES = VWF_LINE_TILES * 16    ; 896
VWF_TOP = 2                             ; glyph top within the 16 px line
VWF_LEFT = 4                            ; left margin (px)

; work RAM in bank $7F ($7FA000-$7FAFFF: not used by the field, which is
; the only module that shows a dialogue window)
VWF_BUF = $7fa000                       ; page buffer, 3584 bytes, tile order
VWF_BUF_SIZE = VWF_HALF * 16            ; $7FAE00-$7FAEFF: overrun padding
VWF_RAM = $7faf00

; absolute addresses (bank $7F, used with DB = $7F) and long ones
vwf_ptr         = $af00                 ; 3: text pointer
vwf_save        = $af03                 ; 3: text pointer while in a name
vwf_x           = $af06                 ; 2: pen x (px)
vwf_line        = $af08                 ; 2: pen line (0-3)
vwf_vram_lines  = $af0a                 ; 2: lines with text in vram, per half
vwf_up_line     = $af0c                 ; 2: next line to upload
vwf_up_end      = $af0e                 ; 2: lines to upload
vwf_up_half     = $af10                 ; 2: half being drawn/uploaded
vwf_code        = $af12                 ; 2
vwf_col         = $af14                 ; 2
vwf_shift       = $af16                 ; 2
vwf_gly         = $af18                 ; 2
vwf_row         = $af1a                 ; 2
vwf_set         = $af1c                 ; 2: ink + shadow (plane 1 set)
vwf_setx        = $af1e                 ; 2: shifted-out bits
vwf_clr         = $af20                 ; 2: shadow (plane 0 cleared)
vwf_clrx        = $af22                 ; 2
vwf_width       = $af24                 ; 2
vwf_in_name     = $af26                 ; 1
vwf_tmp0        = $af28                 ; 2
vwf_tmp1        = $af2a                 ; 2
vwf_lines_used  = $af2c                 ; 2

VWF_NMI_BUSY    = $7faf30               ; 1: window tilemap sent this nmi
VWF_WAIT        = $7faf31               ; 1: frames left to wait for upload
VWF_NMI_TMP     = $7faf32               ; 2: nmi scratch
MOVIE_PLAYED    = $7faf35               ; 1: the last PlayMovie_ext played
VWF_MAP_PENDING = $7faf34               ; 1: send DlgVwfMapPlain (auto-scroll)
VWF_NUMBER      = $7faf40               ; 16: a number as GBA codes ({17E})

; speaker portraits (GBA codes $16D-$178, ex/face9.asm): the page's text
; starts right of the portrait; the portrait stays over the speaker's pages
; until another speaker, an NPC ($17A) or narration ($182)
vwf_face        = $af50                 ; 2: portrait (0 none, else character + 1)
vwf_left        = $af52                 ; 2: left margin of the lines (px)
FACE_WANT       = $7faf54               ; 1: the portrait of the page drawn last
FACE_SHOWN      = $7faf55               ; 1: the portrait on screen (0 none)
FACE_STAGE      = $7faf56               ; 1: 1 = saved, shown next nmi
FACE_FLIP       = $7faf5a               ; 1: the next page waits to be shown (1: asked by the
                                        ; main loop, 2: its portrait is ready)
FACE_HOLD       = $7faf5b               ; 1: nmis more to wait before it (a box just open)
FACE_MASK       = $7faf5c               ; 1: the window's tiles are ready for a portrait
FACE_BLANK      = $7faf5d               ; 1: blank the text half a box opens on
FACE_BUSY       = $7faf5e               ; this nmi sends a row / column of the map
FACE_W          = 30                    ; text shift on a portrait page (px; tools/gba_dlg.py FACE_LEFT = 4 + 30)
FACE_SAVE       = $7fb000               ; 512: sprite tiles $1F0-$1FF under it
FACE_PALSAVE    = $7fb200               ; 32: sprite palette 7 under it
                                        ; (bank $7f $b000+: the menu's, unused
                                        ; while the field runs)

.endif
