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
STAFF_WAIT      = 247                   ; frames after the last one (Advance's words come 330 after it, with the way
                                        ; back to mode 7)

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
        ldx     #12                     ; its stars' colours
        longa
:       lda     f:Stars9Pal,x
        sta     $2103 + 2 * 241,x
        dex2
        bpl     :-
        shorta0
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
        sbc     #225                    ; at 0 the first line is under the screen (row 0 shows VOFS + 1)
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

; ------------------------------------------------------------------------------

; The stars behind the names, Advance's (tools/gba_staff.py): 37 that start
; together as a ring; until 2026-12-31 the SNES's were here, 80 of chance.

.segment "ex_sky2"
.a8
.i16

.struct S9                              ; a star: 12 bytes at $2303 (the SNES's stars were there)
        xf      .word
        xx      .word
        yf      .word
        yy      .word
        grown   .word                   ; high byte: 0-7, how near it looks
        left    .byte                   ; frames until it starts again
        row     .byte                   ; which of 8 rows of drawings
.endstruct

S9_STARS        = $2303
S9_COUNT        = S9_STARS + STARS9 * .sizeof(S9)       ; Advance's count of looks at a star: a new way's row
S9_FIRST        = S9_COUNT + 2          ; 1: they stand at their first dots

; +X: star, +Y: its record in Stars9Tab
.macro star9start
        longa
        lda     f:Stars9Tab,x
        sta     a:S9_STARS + S9::xf,y
        lda     f:Stars9Tab+2,x
        sta     a:S9_STARS + S9::xx,y
        lda     f:Stars9Tab+4,x
        sta     a:S9_STARS + S9::yf,y
        lda     f:Stars9Tab+6,x
        sta     a:S9_STARS + S9::yy,y
        lda     f:Stars9Tab+16,x
        asl
        sta     a:S9_STARS + S9::grown,y
        shorta
        lda     f:Stars9Tab+18,x
        sta     a:S9_STARS + S9::left,y
.endmac

; +Y: a star -> the next, +X: its record -> the next; carry: that was the last
.macro star9next
        longa
        clc
        txa
        adc     #20
        tax
        tya
        adc     #.sizeof(S9)
        tay
        cpy     #STARS9 * .sizeof(S9)
        shorta0
.endmac

; [ db = $7e, dp = 0 ]

Stars9Init:
        ldx     #0
        txy
:       star9start
        clr_a
        sta     a:S9_STARS + S9::row,y
        star9next
        bcc     :-
        ldx     #0
        stx     a:S9_COUNT
        lda     #1
        sta     a:S9_FIRST
        rtl

; [ every frame: each a step on; db = $7e, dp = 0 ]

Stars9Move:
        lda     a:S9_FIRST
        beq     :+
        stz     a:S9_FIRST
        inc     $95
        rtl
:       ldx     #0
        txy
@star:  inc     a:S9_COUNT              ; (only its low three bits matter)
        lda     a:S9_STARS + S9::left,y
        dec
        sta     a:S9_STARS + S9::left,y
        beq     @again
        longa
        clc
        lda     a:S9_STARS + S9::xf,y
        adc     f:Stars9Tab+8,x
        sta     a:S9_STARS + S9::xf,y
        lda     a:S9_STARS + S9::xx,y
        adc     f:Stars9Tab+10,x
        sta     a:S9_STARS + S9::xx,y
        clc
        lda     a:S9_STARS + S9::yf,y
        adc     f:Stars9Tab+12,x
        sta     a:S9_STARS + S9::yf,y
        lda     a:S9_STARS + S9::yy,y
        adc     f:Stars9Tab+14,x
        sta     a:S9_STARS + S9::yy,y
        clc
        lda     a:S9_STARS + S9::grown,y
        adc     f:Stars9Tab+16,x
        cmp     #$0800
        bcc     :+
        lda     #$0700
:       sta     a:S9_STARS + S9::grown,y
        shorta0
        bra     @next
@again: star9start
        lda     a:S9_COUNT
        and     #7
        sta     a:S9_STARS + S9::row,y
        inc     a:S9_COUNT
@next:  star9next
        bcs     :+
        jmp     @star
:       inc     $95
        rtl

; [ in the NMI: their sprites; db = $7e, dp = 0 ]

Stars9Draw:
        lda     $95
        bne     :+
        rtl
:       stz     $95
        ldy     #0                      ; (4 bytes a sprite, 12 a star)
        ldx     #0
@star:  lda     a:S9_STARS + S9::xx,x
        sta     $0300,y
        lda     a:S9_STARS + S9::yy,x
        sta     $0301,y
        lda     #$0e                    ; palette 7
        sta     $0303,y
        lda     a:S9_STARS + S9::row,x
        asl3
        ora     a:S9_STARS + S9::grown + 1,x
        phx
        longa
        and     #$003f
        tax
        shorta
        lda     f:Stars9Look,x
        sta     $0302,y
        longa
        clc
        pla
        adc     #.sizeof(S9)
        tax
        shorta0
        iny4
        cpy     #STARS9 * 4
        bne     @star
        lda     #$f0                    ; the others: none
:       sta     $0301,y
        iny4
        cpy     #$0200
        bne     :-
        ldx     #$001f
:       stz     $0500,x
        dex
        bpl     :-
        rtl

.export Staff9Init, Staff9Scroll, ST_ON, ST_CNT, STAFF_DELAY, Stars9Init, Stars9Move, Stars9Draw
