; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: menu/btn9.asm                                                        |
; |                                                                            |
; | description: the buttons in the menus' windows (A, B, L, R): Advance's     |
; |   pictures, 16x16, as sprites                                              |
; |                                                                            |
; | (Until w50 a letter in a white 8x8 cell of BG1: "kinda cheap", the user,   |
; | 2026-12-22.) Each letter is there at most once on a screen, so each has    |
; | its four sprites, entries 112-127 of the buffer: behind the hand, as on    |
; | Advance. Their tiles, OBJ $70-$7f (vram $4700), are battle numbers that    |
; | InitMenu sends with the hand's and no menu shows; the field sends its own  |
; | there after a menu. Colours 9-15 of the hand's palette (none has them).    |
; |                                                                            |
; | A screen draws its page first and clears the sprites next (ResetSprites):  |
; | where the page's buttons are is kept in BTN_XY until then (Btn9Reset).     |
; +----------------------------------------------------------------------------+

BTN_XY          = $7fae60               ; 4 words: x, y of A, B, L, R (y $f0: not
                                        ; on the page) for the next ResetSprites
BTN_OAM         = $0004c0               ; entries 112-127
BTN_TILE        = $70

.pushseg
.segment "ex_menu2"

.a8
.i16

; [ with InitMenu (screen off): tiles, colours, none shown ]

Btn9Init:
        ldx     #$4000 + BTN_TILE * 16
        stx     $1d
        ldx     #.loword(BtnGfx9)
        stx     $1f
        lda     #^BtnGfx9
        sta     $21
        ldx     #512
        stx     $22
        jsr01   TfrVRAM
        longa
        ldx     #12
:       lda     f:BtnPal9,x
        sta     $a112,x
        dex2
        bpl     :-
        shorta
        jsr     B9BtnForget
        rtl

; [ ResetSprites has cleared the sprites: those of the page drawn before it ]

Btn9Reset:
        jsr     B9BtnShow
        jsr     B9BtnForget
        rtl

; [ a page with buttons (or none after one with): none yet ]

B9BtnOff:
        jsr     B9BtnForget
        ; fall through

B9BtnShow:
        ldx     #6
:       jsr     B9BtnOne
        dex2
        bpl     :-
        rts

; [ the next ResetSprites puts none back ]

B9BtnForget:
        longa
        lda     #$f000
        sta     f:BTN_XY
        sta     f:BTN_XY+2
        sta     f:BTN_XY+4
        sta     f:BTN_XY+6
        shorta
        rts

; [ Config's (bank $01): (A) Confirm, (B) Cancel ]

Btn9Config:
        jsr     B9BtnOff
        lda     #24                     ; (the texts there: two rows)
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #26
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_B)
        jsr     B9Button
        jsr     B9BtnForget             ; (no ResetSprites follows)
        rtl

; [ "Replace who?" (menu/roster9.asm): (A) Confirm, (B) Cancel; the page's
;   ResetSprites was before ]

Btn9Roster:
        jsr     B9BtnOff
        lda     #23
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #26
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_B)
        jsr     B9Button
        jsr     B9BtnForget
        rtl

; [ a button (y: its letter, B9L_A...) before the text in column a + 1 of line
;   B9_LINE: 12 pixels wide, its middle on the letters' ]

B9Button:
        longa
        and     #$00ff
        asl3
        sec
        sbc     #4
        sta     B9_T
        lda     B9_LINE
        and     #$00ff
        asl3
        sec
        sbc     #3
        xba
        ora     B9_T
        tax
        shorta
        ; fall through

; [ a button (y: its letter) at x (x | y << 8) ]

B9BtnXY:
        phx
        ldx     #0
        cpy     #.loword(B9L_A)
        beq     :+
        inx2
        cpy     #.loword(B9L_B)
        beq     :+
        inx2
        cpy     #.loword(B9L_L)
        beq     :+
        inx2
:       longa
        pla
        sta     f:BTN_XY,x
        shorta
        ; fall through

; [ the sprites of button x / 2 from BTN_XY; x kept ]

B9BtnOne:
        phx
        longa
        lda     f:BTN_XY,x
        pha
        txa
        asl
        ora     #$3000 | BTN_TILE       ; priority 3, palette 0
        pha
        txa
        asl3
        tax
        lda     3,s                     ; upper left, upper right, lower left,
        sta     f:BTN_OAM,x             ; lower right
        clc
        adc     #$0008
        sta     f:BTN_OAM+4,x
        adc     #$0800
        sta     f:BTN_OAM+12,x
        sec
        sbc     #$0008
        sta     f:BTN_OAM+8,x
        pla
        sta     f:BTN_OAM+2,x
        inc
        sta     f:BTN_OAM+6,x
        inc
        sta     f:BTN_OAM+10,x
        inc
        sta     f:BTN_OAM+14,x
        pla
        shorta
        plx
        rts

.popseg
