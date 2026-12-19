; +----------------------------------------------------------------------------+
; | file: menu/bestiary9.asm                                                   |
; |                                                                            |
; | description: FF4 Ultimate W3: Advance's bestiary, the list                 |
; |                                                                            |
; | Config -> Bestiary (config9.asm). As Advance: "Bestiary", "Monsters       |
; | slain  N %", nine entries a page (number, name or "????????" while never  |
; | slain, kills), up / down move, L / R a page, B back. Data: ex/bestiary9   |
; | (tools/gba_bestiary.py). docs/bestiary_plan.md.                           |
; +----------------------------------------------------------------------------+

B9_CUR          = $1b80                 ; 2: the cursor's entry (0-252)
B9_TOP          = $1b82                 ; 2: the page's first entry
B9_ROW          = $1b84                 ; 2: the row being drawn
B9_E            = $1b86                 ; 2: its entry
B9_STR          = $1b88                 ; 4: a number's text (bank $7e)
B9_T            = $1b8c                 ; 2: scratch
B9_N            = $1b8e                 ; 2: scratch (counts)
B9_BLANK        = $1b90                 ; 2: the list window's blank cell
B9_PTR          = $1b9b                 ; 3: Best9Name's result (ex/bestiary9.asm)
B9_ROWS         = 9
B9_Y0           = 11                    ; the list's first line (one-row text)

.pushseg
.segment "ex_menu2"

; (bank $88: the menu's helpers through the B9W_ far calls in bank $01, whose
;  window and text definitions stay there: DrawWindow / DrawPosText read
;  them from their own bank)

Bestiary9:
        phb
        lda     #$7e
        pha
        plb
        jsr     Bestiary9Run
        plb
        rtl

Bestiary9Run:
        jsl     B9W_FadeOut             ; drawn with the screen off: its text
        jsr     B9DrawFrame             ; tiles all go at once (with the
        longa                           ; screen on a first batch sent out of
        stz     B9_CUR                  ; vblank was lost)
        stz     B9_TOP
        shorta
        jsr     B9DrawPage
        jsl     B9W_TfrBG1
        jsl     B9W_FadeIn
        jsl     B9W_Release
@loop:  longa                           ; cursor: x 24, on the row's line
        lda     B9_CUR
        sec
        sbc     B9_TOP
        clc
        adc     #B9_Y0
        asl3
        sec
        sbc     #2
        shorta
        xba
        lda     #24
        tax
        tdc
        ldy     #$0300
        jsl     B9W_Cursor
        jsl     B9W_TfrSpr
        jsl     B9W_TfrBG1
        jsl     B9W_Ctrl
        lda     $01
        and     #JOY_B
        beq     :+
        jsl     B9W_FadeOut             ; (Config draws itself again)
        rts
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     #1
        jsr     B9Move
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     #$ff
        jsr     B9Move
:       lda     $00
        and     #JOY_R
        beq     :+
        lda     #B9_ROWS
        jsr     B9Move
:       lda     $00
        and     #JOY_L
        beq     :+
        lda     #$100 - B9_ROWS
        jsr     B9Move
:       jmp     @loop

; [ move the cursor by a (signed byte), kept in 0-252; the page (a
;   multiple of 9) follows it and is drawn again when it changes ]

B9Move:
        longa
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       clc
        adc     B9_CUR
        bpl     :+
        lda     #0
:       cmp     #BEST9_COUNT
        bcc     :+
        lda     #BEST9_COUNT - 1
:       sta     B9_CUR
        stz     B9_T                    ; the page: floor(cur / 9) * 9
@p:     cmp     #B9_ROWS
        bcc     :+
        sbc     #B9_ROWS
        pha
        lda     B9_T
        clc
        adc     #B9_ROWS
        sta     B9_T
        pla
        bra     @p
:       lda     B9_T
        cmp     B9_TOP
        beq     :+
        sta     B9_TOP
        shorta
        jmp     B9DrawPage
:       shorta
        rts

; [ the windows and fixed labels, the percent ]

B9DrawFrame:
        jsl     B9W_ClearBG1
        ldy     #.loword(B9TitleWindow)
        jsl     B9W_Window
        ldy     #.loword(B9TitleText)
        jsl     B9W_PosText
        ldy     #.loword(B9SlainWindow)
        jsl     B9W_Window
        ldy     #.loword(B9SlainText)
        jsl     B9W_PosText
        ldy     #.loword(B9PctText)
        jsl     B9W_PosText
        ldy     #.loword(B9ListWindow)
        jsl     B9W_Window
        ldy     #.loword(B9KeyWindow)
        jsl     B9W_Window
        ldx     #0
@k:     phx
        longa
        txa
        asl
        tax
        lda     f:B9KeyTbl,x
        tay
        shorta
        jsl     B9W_PosText
        plx
        inx
        cpx     #6
        bne     @k
        longa                           ; the list's blank cell: (3, 20)
        lda     $29
        clc
        adc     #bg_pos 3,20
        tax
        lda     $7e0000,x
        sta     B9_BLANK
        shorta
        jsl     Best9Percent            ; N: three digits before the %
        jsr     B9Digits3
        longa
        lda     #bg_pos 25,7
        tax
        shorta
        jmp     B9RowStr

; [ the page: nine rows from B9_TOP ]

B9DrawPage:
        longa
        stz     B9_ROW
@r:     lda     B9_TOP
        clc
        adc     B9_ROW
        sta     B9_E
        shorta
        jsr     B9ClearRow
        longa
        lda     B9_E
        cmp     #BEST9_COUNT
        bcs     @next
        inc                             ; the number (1-253)
        jsr     B9Digits3
        shorta                          ; (B9Digits3: a8 out)
        lda     #5
        jsr     B9RowX
        jsr     B9RowStr
        longa
        lda     B9_E
        jsl     Best9Kills
        sta     B9_N
        cmp     #0
        beq     @unk
        lda     B9_E                    ; slain: the name
        jsl     Best9Name
        shorta
        lda     #10
        jsr     B9RowX
        lda     f:B9_PTR+2
        ldy     B9_PTR
        jsr     B9RowFar
        bra     @kills
@unk:   shorta                          ; never: ????????
        lda     #10
        jsr     B9RowX
        ldy     #.loword(B9Unknown)
        lda     #^B9Unknown
        jsr     B9RowFar
@kills: longa                           ; the kills (3 digits, as Advance)
        lda     B9_N
        cmp     #1000
        bcc     :+
        lda     #999
:       jsr     B9Digits3
        shorta                          ; (B9Digits3: a8 out)
        lda     #25
        jsr     B9RowX
        jsr     B9RowStr
        longa
@next:  inc     B9_ROW
        lda     B9_ROW
        cmp     #B9_ROWS
        bcs     :+
        jmp     @r
:       shorta
        rts

; [ a16 = a number (0-999) -> B9_STR: three digits, leading blanks; a8 out ]

B9Digits3:
        longa
        jsl     B9W_Dec4
        shorta
        lda     $5b
        sta     B9_STR
        lda     $5d
        sta     B9_STR+1
        lda     $5e
        sta     B9_STR+2
        stz     B9_STR+3
        rts

; [ x = bg_pos (column a, the row's line) ]

B9RowX:
        pha
        longa
        lda     B9_ROW
        clc
        adc     #B9_Y0
        asl6                            ; * 64
        sta     B9_T
        shorta
        pla
        longa
        and     #$00ff
        asl
        clc
        adc     B9_T
        tax
        shorta
        rts

; [ the string in B9_STR (bank $7e) at x, one row ]

B9RowStr:
        ldy     #.loword(B9_STR)
        lda     #$7e
; [ the string at a:y at x (bg_pos), one row ]
B9RowFar:
        phb
        pha
        plb
        longa
        txa
        clc
        adc     $29
        tax
        shorta
        jsl     MenuVwfStrRow
        plb
        rts

; [ blank the row's cells 2-29 (the list window's inside) ]

B9ClearRow:
        lda     #2
        jsr     B9RowX
        longa
        txa
        clc
        adc     $29
        tax
        lda     #28
        sta     B9_T
        lda     B9_BLANK
@c:     sta     $7e0000,x
        inx2
        dec     B9_T
        bne     @c
        shorta
        rts

B9KeyTbl:
        .addr   BK0, BK1, BK2, BK3, BK4, BK5
B9Unknown:
        .byte   BEST9_UNK_STR,0

.popseg

; ------------------------------------------------------------------------------

; bank $01: far calls to the menu's helpers, and the definitions they read

B9W_ClearBG1:   jsr     ClearBG1Tiles
                rtl
B9W_Window:     jsr     DrawWindow
                rtl
B9W_PosText:    jsr     DrawPosText
                rtl
B9W_TfrBG1:     jsr     TfrBG1Tiles
                rtl
B9W_Cursor:     jsr     DrawCursor
                rtl
B9W_TfrSpr:     jsr     TfrSpritesVblank
                rtl
B9W_Ctrl:       jsr     UpdateCtrlMenu
                rtl
B9W_Dec4:       jsr     HexToDec4
                rtl
B9W_Release:    jsr     Cfg9Release
                rtl
B9W_FadeOut:    jsr     FadeOut
                rtl
B9W_FadeIn:     jsr     FadeIn
                rtl

B9TitleWindow:
        def_window 1,1,28,2
B9TitleText:
        def_ptxt 3,2,{BEST9_TITLE_STR,0}
B9SlainWindow:
        def_window 1,5,28,2
B9SlainText:
        def_ptxt 3,6,{BEST9_SLAIN_STR,0}
B9PctText:
        def_ptxt 28,6,{BEST9_PCT_STR,0}
B9ListWindow:
        def_window 1,9,28,11
B9KeyWindow:
        def_window 1,23,28,2
BK0:    def_ptxt 2,9,{BEST9_L_STR,0}
BK1:    def_ptxt 29,9,{BEST9_R_STR,0}
BK2:    def_ptxt 3,24,{CFG9_KEY_A_STR,0}
BK3:    def_ptxt 5,24,{CFG9_CONFIRM_STR,0}
BK4:    def_ptxt 20,24,{CFG9_KEY_B_STR,0}
BK5:    def_ptxt 22,24,{CFG9_CANCEL_STR,0}
