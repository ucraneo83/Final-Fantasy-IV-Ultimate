; +----------------------------------------------------------------------------+
; | file: ex/staff9.asm                                                        |
; |                                                                            |
; | description: the staff roll in the ending, as on Advance                   |
; |              (tools/gba_staff.py)                                          |
; +----------------------------------------------------------------------------+

; Until 2026-12-24 the SNES's was here: its names, on a mode 7 plane that turned
; away at the end. Advance's scrolls flat before the same stars, a pixel in three
; frames, and "THE END" comes when the last name has gone. So the roll runs in
; mode 1 with the text on BG3 (tiles at $5000, map at $7000: mode 7's "THE END"
; is below $4000, the stars at $4000) and the scene goes back to mode 7 after it.
; The song is the SNES's, longer than Advance's: the time that is left over waits
; before the first name and after the last one.

STAFF_DELAY     = 180                   ; pixels (x 3 frames) before the first line
STAFF_WAIT      = 45                    ; frames after the last one

; bank $7e (the scene's; free there)
ST_ON           = $7d2a                 ; 1: the roll, 2: over (0: mode 7)
ST_CNT          = $7d2b                 ; frames of a pixel
ST_WAIT         = $7d2c                 ; 2

.segment "ex_staff"
.a8
.i16

; [ the screen is off, no NMI; db = $7e, dp = 0 ]

Staff9Init:
        lda     #1
        sta     ST_ON
        stz     ST_CNT
        ldx     #0
        stx     ST_WAIT
        ldx     #$7fff                  ; Advance's white and its shadow
        stx     $2103 + 2 * 29
        ldx     #$1084
        stx     $2103 + 2 * 30
        phb
        lda     #0
        pha
        plb
        lda     #$09                    ; mode 1, BG3 before the sprites
        sta     hBGMODE
        lda     #$70
        sta     hBG3SC
        lda     #$05
        sta     hBG34NBA
        lda     #$80
        sta     hVMAINC
        ldx     #$5000
        stx     hVMADDL
        ldx     #.loword(Staff9Tiles)
        ldy     #STAFF9_TILES
        jsr     Staff9Dma
        ldx     #$7000                  ; 32 empty rows
        stx     hVMADDL
        ldy     #32
:       phy
        ldx     #.loword(Staff9Rows)
        ldy     #64
        jsr     Staff9Dma
        ply
        dey
        bne     :-
        longa
        clr_a
        jsr     Staff9Line
        shorta0
        plb
        rtl

; [ +A: line, into its row of the map; db = 0 ]

.a16
Staff9Line:
        ldx     #.loword(Staff9Rows)    ; after the last one: empty
        cmp     #STAFF9_LINES
        bcs     :+
        pha
        asl
        tax
        lda     f:Staff9Lines,x
        tax
        pla
:
        and     #$000f                  ; (a map's height: 16 lines)
        asl6
        ora     #$7000
        sta     hVMADDL
        shorta
        lda     #$80
        sta     hVMAINC
        ldy     #64
        jsr     Staff9Dma
        longa
        rts
.a8

; +X: from (this bank), +Y: bytes
Staff9Dma:
        stx     $4362
        sty     $4365
        lda     #^Staff9Tiles
        sta     $4364
        lda     #$01
        sta     $4360
        lda     #<hVMDATAL
        sta     $4361
        lda     #$40                    ; (channel 6: the NMI's own work, with 5,
        sta     hMDMAEN                 ; may be going on)
        rts

; [ every frame, first thing in the NMI (its own work takes four): $66 = pixels scrolled (from -STAFF_DELAY); db = $7e ]

STAFF_END       = STAFF9_LINES * 16 + 224

Staff9Scroll:
        ldx     $66
        cpx     #STAFF_END
        beq     @over
        inc     ST_CNT
        lda     ST_CNT
        cmp     #3
        bne     @set
        stz     ST_CNT
        inx
        stx     $66
        longa
        txa
        bmi     @set                    ; before the first line
        bit     #$000f
        bne     @set
        lsr4                            ; the next line, while its row is above
        inc                             ; or below the screen
        phb
        pea     0
        plb
        plb
        jsr     Staff9Line
        plb
@set:   longa
        lda     $66
        bpl     :+
        clr_a
:       sec
        sbc     #224                    ; at 0 the first line is under the screen
        shorta
        sta     f:hBG3VOFS
        xba
        sta     f:hBG3VOFS
        clr_a
        rtl
@over:  ldx     ST_WAIT
        cpx     #STAFF_WAIT
        beq     :+
        inx
        stx     ST_WAIT
        bra     @set
:       lda     #2
        sta     ST_ON
        bra     @set

.export Staff9Init, Staff9Scroll, ST_ON, STAFF_DELAY
