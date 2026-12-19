; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/face9.asm                                                         |
; |                                                                            |
; | description: speaker portraits in dialogue windows, as in the GBA         |
; |                                                                            |
; | The GBA text puts {16D + character} before a speaker's name; ex/vwf.asm   |
; | keeps it over that speaker's pages (vwf_face), starts their text          |
; | FACE_W px further right and leaves the page's portrait in FACE_WANT.      |
; | Here, in the field's nmi (every frame, TfrDlgText) and its dialogue irqs: |
; | - the portrait (the G6 menu portrait of the character's class, 32x32,     |
; |   4bpp: Portrait9 / PortraitPal9) is 16 8x8 sprites (OAM 80-87, 116-123,  |
; |   priority 3, palette 7, tiles $1F0-$1FF at vram $5F00: the last NPC      |
; |   graphic slot, never used, as no map has more than 12 NPCs);             |
; | - the vram tiles and palette 7 under it are saved and put back when it    |
; |   goes, so no sprite there is spoiled;                                    |
; | - the window tiles under it lose their priority (bg3 low priority is     |
; |   below the sprites) and window 2 hides bg1/bg2 in its columns between    |
; |   the dialogue irqs (the window's lines), so the window colour shows      |
; |   through the portrait's transparent pixels.                              |
; | It is shown only with the window fully open ($df = 8), and changes only   |
; | in a frame without a text upload ($ed = 0).                               |
; +----------------------------------------------------------------------------+

FACE_X = 8                              ; screen position of the portrait
                                        ; (the box moved 8 left: DlgIrqTop9)
FACE_Y = 20
FACE_TILE = $1f0                        ; its sprite tiles (vram $5F00)
; its OAM entries: 80-87 and 116-123, which the field leaves empty (NPCs
; 64-79 and 96-111, the party 92-93 and 124-125, others 91, 95, 112-113,
; events 0-63). Until 2026-12-18 it took 112-127 and the party's lower
; half (124-125) vanished while a portrait was shown.
FACE_VRAM = $4000 + FACE_TILE * 16
FACE_COL = 2                            ; bg3 columns 2-5 under it
OBJ_PAL7 = $0ebb                        ; sprite palette 7 (field cgram copy)

; portrait class of each GBA character (0-11: Cecil, Kain, Rosa, Rydia, Cid,
; Tellah, Edward, Yang, Palom, Porom, Edge, FuSoYa): the first, or the
; second if a party member has it ($ff: none): Cecil paladin / dark knight,
; Rydia adult / child
FaceClass:
        .byte   9, 0,  1, $ff,  5, $ff,  11, 2,  10, $ff,  3, $ff
        .byte   4, $ff,  6, $ff,  7, $ff,  8, $ff,  12, $ff,  13, $ff

; ------------------------------------------------------------------------------

; [ field nmi: the page text upload, then the portrait ]

; field nmi context: d = field_dp, db = 0, a8 i16 (TfrDlgText)

.a8
.i16
.proc VwfNmi9
        lda     $ed
        beq     :+
        jsl     VwfTfrText
:       lda     $df                     ; the window fully open?
        cmp     #8
        bne     Hide
        lda     $cb                     ; (auto-scrolling text: none)
        bne     Hide
        lda     $ed                     ; a page being sent: wait
        bne     Keep
        lda     f:FACE_WANT
        bra     Set
Hide:   lda     #0
Set:    cmp     f:FACE_SHOWN
        beq     Keep
        jsr     Change
        rtl
Keep:   rtl                             ; (sprites: TfrSprites9)
.endproc

; ------------------------------------------------------------------------------

; [ field nmi's sprite upload, then the portrait's entries (every frame:
;   VwfNmi9 runs every other frame) ]

.a8
.i16
; BG3's base h-scroll while a dialogue window is open: 8, so the box's top
; and bottom borders (drawn at the base scroll, above the 1st and below the
; 2nd dialogue irq) move 8 left with its rows (DlgIrqTop9: $108); back to
; 0 once it is closed (BG3_SHIFT: it was set)
BG3_SHIFT       = $7f9ff0

.proc TfrSprites9
        jsl     TfrSprites
        lda     f:FACE_SHOWN
        beq     :+
        jsr     WriteOam
:       lda     $df                     ; a dialogue window (opening too)
        beq     Off
        lda     #8
        sta     f:hBG3HOFS
        lda     #0
        sta     f:hBG3HOFS
        lda     #1
        sta     f:BG3_SHIFT
        rtl
Off:    lda     f:BG3_SHIFT
        beq     :+
        lda     #0
        sta     f:BG3_SHIFT
        sta     f:hBG3HOFS
        sta     f:hBG3HOFS
:       rtl
.endproc

; ------------------------------------------------------------------------------

; [ a = the portrait to show now (0: none) ]

; a first portrait takes two nmis (vblank time): the tiles and palette under
; it are saved, then (FACE_STAGE set) it is loaded and the window opened

.a8
.i16
.proc Change
        pha
        lda     f:FACE_SHOWN
        bne     Other
        pla
        beq     Done                    ; (none wanted, none shown)
        pha
        lda     f:FACE_STAGE
        bne     :+
        jsr     SaveUnder               ; 1st nmi: keep what is there
        lda     #1
        sta     f:FACE_STAGE
        pla
        rts
:       lda     #0                      ; 2nd nmi: show it
        sta     f:FACE_STAGE
        lda     #$df                    ; (window tiles below the sprites)
        jsr     PrioSet
        lda     #FACE_X                 ; window 2: its columns
        sta     hWH2
        lda     #FACE_X + 31
        sta     hWH3
        pla
        sta     f:FACE_SHOWN
        jmp     LoadFace
Other:  pla                             ; one on screen already
        sta     f:FACE_SHOWN
        beq     Gone
        jmp     LoadFace                ; another speaker
Gone:   jsr     RestoreUnder            ; none now: put things back
        lda     #$ff
        jsr     PrioSet
        stz     hWH2                    ; (as InitHWRegs)
        lda     #$ff
        sta     hWH3
Done:   lda     #0
        sta     f:FACE_STAGE
        rts
.endproc

; ------------------------------------------------------------------------------

; [ the 16 sprites ]

.a8
.i16
.proc WriteOam
        lda     #80 * 2                 ; entries 80-87: sprites 0-7
        sta     hOAMADDL
        stz     hOAMADDH
        ldx     #0
        jsr     Eight
        lda     #116 * 2                ; entries 116-123: sprites 8-15
        sta     hOAMADDL
        stz     hOAMADDH
        jsr     Eight
        lda     #$0a                    ; high table (word $100 + n / 8):
        sta     hOAMADDL                ; entries 80-87 (bytes 20, 21)
        lda     #1                      ; 8x8, x < 256
        sta     hOAMADDH
        stz     hOAMDATA
        stz     hOAMDATA
        lda     #$0e                    ; bytes 28-31: entries 112-127, ours
        sta     hOAMADDL                ; 116-123; 112-115 and 124-127 as
        lda     #1                      ; the field's buffer has them
        sta     hOAMADDH
        lda     $051c
        sta     hOAMDATA
        stz     hOAMDATA
        stz     hOAMDATA
        lda     $051f
        sta     hOAMDATA
        stz     hOAMADDL                ; back to the table's start: the
        stz     hOAMADDH                ; field's upload only sets the low
        rts                             ; byte (the high one stayed 1, and
                                        ; every later upload was shifted)
; 8 sprites from x (i = 0-15)
Eight:  txa                             ; x = FACE_X + (i & 3) * 8
        and     #3
        asl3
        clc
        adc     #FACE_X
        sta     hOAMDATA
        txa                             ; y = FACE_Y + (i >> 2) * 8
        and     #$0c
        asl
        clc
        adc     #FACE_Y
        sta     hOAMDATA
        txa                             ; tile $1F0 + i
        ora     #<FACE_TILE
        sta     hOAMDATA
        lda     #$3f                    ; priority 3, palette 7, tile bit 8
        sta     hOAMDATA
        inx
        txa
        and     #7
        bne     Eight
        rts
.endproc

; ------------------------------------------------------------------------------

; [ load portrait a (character + 1): tiles to vram, colours to palette 7 ]

.a8
.i16
.proc LoadFace
        longa                           ; (16-bit: tax takes b too)
        and     #$00ff
        dec
        asl
        tax
        shorta
        lda     f:FaceClass+1,x         ; a second class in the party?
        cmp     #$ff
        beq     First
        sta     f:VWF_NMI_TMP
        ldy     #0                      ; party records $1000 + $40 * slot
Scan:   lda     $1000,y
        and     #$1f
        beq     Next
        lda     $1001,y
        and     #$0f
        cmp     f:VWF_NMI_TMP
        beq     Found
Next:   longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Scan
First:  lda     f:FaceClass,x
Found:  longa
        and     #$00ff
        pha
        xba                             ; class * 512: its tiles
        asl
        clc
        adc     #.loword(Portrait9)
        sta     hDMAAL0
        shorta
        lda     #^Portrait9
        sta     hDMAAB0
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     #1                      ; a to b, 2 registers ($2118/9)
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        longa
        pla                             ; class * 32: its colours (1-15;
        asl5                            ; 0 is transparent)
        tax
        ldy     #0
Pal:    lda     f:PortraitPal9,x
        sta     OBJ_PAL7,y
        inx2
        iny2
        cpy     #32
        bne     Pal
        shorta
        rts
.endproc

; ------------------------------------------------------------------------------

; [ save / restore the sprite tiles and palette 7 under the portrait ]

.a8
.i16
.proc SaveUnder
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     hRVMDATAL               ; (the read latch)
        lda     #$81                    ; b to a, 2 registers ($2139/a)
        sta     hDMAP0
        lda     #<hRVMDATAL
        sta     hDMAB0
        ldx     #.loword(FACE_SAVE)
        stx     hDMAAL0
        lda     #^FACE_SAVE
        sta     hDMAAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        ldx     #0
:       lda     OBJ_PAL7,x
        sta     f:FACE_PALSAVE,x
        inx
        cpx     #32
        bne     :-
        rts
.endproc

.a8
.i16
.proc RestoreUnder
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     #1
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #.loword(FACE_SAVE)
        stx     hDMAAL0
        lda     #^FACE_SAVE
        sta     hDMAAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        ldx     #0
:       lda     f:FACE_PALSAVE,x
        sta     OBJ_PAL7,x
        inx
        cpx     #32
        bne     :-
        rts
.endproc

; ------------------------------------------------------------------------------

; [ window tiles under the portrait: priority off ($df) / on ($ff) ]

; bg3 right screen ($2C00, DlgVwfMap): in each of the 4 page slots its first
; 4 tile rows (2 text lines), columns 2-5: 4 column DMAs (vram increment 32)
; from FacePrio (off) or FaceNoPrio (on): 32 rows each

; (DlgVwfMap's entry of row, col: $2000 | its vwf tile, as in ex/ex.asm)
FacePrio:
.repeat 4, col
    .repeat 32, row
        .if (row .mod 8) < 4
        .word   VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col
        .else
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
        .endif
    .endrepeat
.endrepeat
FaceNoPrio:
.repeat 4, col
    .repeat 32, row
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
    .endrepeat
.endrepeat

.a8
.i16
.proc PrioSet
        ldx     #.loword(FacePrio)      ; a = $df: off, else on
        cmp     #$df
        beq     :+
        ldx     #.loword(FaceNoPrio)
:       stx     hDMAAL0
        lda     #^FacePrio
        sta     hDMAAB0
        lda     #$81                    ; vram increment 32 words
        sta     hVMAINC
        lda     #1                      ; a to b, $2118/9
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #$2c00 + FACE_COL
:       stx     hVMADDL
        ldy     #64
        sty     hDMADL0
        lda     #1                      ; (the source goes on: next column)
        sta     hMDMAEN
        inx
        cpx     #$2c00 + FACE_COL + 4
        bne     :-
        lda     #$80
        sta     hVMAINC
        rts
.endproc

; ------------------------------------------------------------------------------

; [ dialogue irqs: bg3 tiles (as before), and with a portrait window 2 hides
;   bg1/bg2 in its columns over the window's lines; the box 8 pixels left
;   (bg3 h-scroll $108, was $100): centred in Advance's 15 cells, x 0-239,
;   the field masking x 240-255 (InitHWRegs) ]

.a8
.proc DlgIrqTop9
        lda     #$08                    ; right screen, the box at x 0-239
        sta     hBG3HOFS                ; ($108: one write, in place of the
        lda     #$01                    ; irq's $100; a line between the two
        sta     hBG3HOFS                ; showed the top border unshifted)
        lda     $bb                     ; dialogue window scroll position
        sta     hBG3VOFS                ; (as the irq did)
        stz     hBG3VOFS
        lda     #$06                    ; bg3 tiles at $6000 (vwf)
        sta     hBG34NBA
        lda     f:FACE_SHOWN
        beq     :+
        lda     #$bb                    ; bg1/bg2: window 1 inverted (as
        sta     hW12SEL                 ; before) or window 2
:       rtl
.endproc

.a8
.proc DlgIrqBtm9
        lda     #$08                    ; left screen, 8 left as the box
        sta     hBG3HOFS                ; (TfrSprites9; in place of the
        stz     hBG3HOFS                ; irq's 0)
        lda     $df                     ; dialogue window height
        asl3
        eor     #$ff
        clc
        adc     #5
        sta     hBG3VOFS                ; bg3 v-scroll (as the irq did)
        stz     hBG3VOFS
        lda     #$02                    ; bg3 tiles back at $2000
        sta     hBG34NBA
        lda     f:FACE_SHOWN
        beq     :+
        lda     #$33                    ; as InitHWRegs
        sta     hW12SEL
:       rtl
.endproc

.a8
.proc DlgHofs9                          ; (InitDlgIRQ, every frame of a box:
        lda     #$08                    ; it set 0, which left the top
        sta     hBG3HOFS                ; border, above the 1st irq, where
        stz     hBG3HOFS                ; it was)
        rtl
.endproc

.export VwfNmi9, DlgIrqTop9, DlgIrqBtm9, TfrSprites9, DlgHofs9
