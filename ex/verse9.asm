; +----------------------------------------------------------------------------+
; | file: ex/verse9.asm                                                        |
; |                                                                            |
; | description: the legend's verse in the ending, as on Advance               |
; |              (tools/gba_verse.py); a movie plays instead where there is    |
; |              one (movie.asm)                                               |
; +----------------------------------------------------------------------------+

; Until 2026-12-24 the SNES's scene was here still: its verse is Japanese, and
; its kana are not in the font any more. The text was a mode 7 plane going away
; into the distance; Advance's scrolls flat before the sun and the planets, one
; pixel in eight frames. So the scene runs in mode 1 with the text on BG3.

VERSE_DELAY     = 30                    ; pixels (x 8 frames) before the first line

VERSE_TIME      = (VERSE_DELAY + 224 + VERSE9_HEIGHT) * 8 + 240 ; frames after the fade
                                        ; (240, too): 480 after the last line

.segment "ex_verse"
.a8
.i16

; the screen is off, no NMI; DB = $7e, DP = 0
Verse9Init:
        phb
        lda     #0
        pha
        plb
        lda     #$09                    ; mode 1, BG3 before the sprites
        sta     hBGMODE
        lda     #$22                    ; BG3's map at $2000, 32 x 64 cells
        sta     hBG3SC
        stz     hBG34NBA
        lda     #$80
        sta     hVMAINC
        ldx     #0
        stx     hVMADDL
        ldx     #.loword(Verse9Tiles)
        ldy     #VERSE9_TILES
        jsr     Verse9Dma
        ldx     #$2000
        stx     hVMADDL
        ldx     #.loword(Verse9Map)
        ldy     #$1000
        jsr     Verse9Dma
        plb
        ldx     #$7fdf                  ; Advance's white and its shadow
        stx     $2103 + 2 * 29
        ldx     #$1084
        stx     $2103 + 2 * 30
        rtl

; +X: from (this bank), +Y: bytes
Verse9Dma:
        stx     $4352
        sty     $4355
        lda     #^Verse9Tiles
        sta     $4354
        lda     #$01
        sta     $4350
        lda     #<hVMDATAL
        sta     $4351
        lda     #$20
        sta     hMDMAEN
        rts

; each frame, in the NMI: $66 = pixels scrolled (from -VERSE_DELAY)
Verse9Scroll:
        longa
        lda     $66
        bmi     @wait
        cmp     #VERSE9_HEIGHT + 224
        bcs     @stay
        pha
        lda     $4a
        and     #7
        bne     :+
        inc     $66
:       pla
        bra     @stay
@wait:  lda     $4a
        and     #7
        bne     :+
        inc     $66
:       clr_a
@stay:  sec
        sbc     #225                    ; at 0 the first line is under the screen (row 0 shows VOFS + 1)
        shorta
        sta     f:hBG3VOFS
        xba
        sta     f:hBG3VOFS
        clr_a
        rtl
.export Verse9Init, Verse9Scroll, VERSE_DELAY, VERSE_TIME
