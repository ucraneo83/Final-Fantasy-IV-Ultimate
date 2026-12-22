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

; [ from the title's Extra (menu/load.asm): save $1a3c's kills ]

TitleBest9:
        lda     $1a3c
        jsl     TitleExt9               ; (ex/sram9.asm)
        lda     #$13                    ; BG1, BG2, sprites, as in Config
        sta     f:hTM
        jsl     Bestiary9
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
:       lda     $00                     ; A: a slain monster's entry
        and     #JOY_A
        beq     :+
        longa
        lda     B9_CUR
        jsl     Best9Kills
        cmp     #0
        shorta
        beq     :+
        jsr     B9Entry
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
        ldy     #.loword(BK3)           ; Confirm, Cancel
        jsl     B9W_PosText
        ldy     #.loword(BK5)
        jsl     B9W_PosText
        jsr     B9BtnPal                ; L, R on the list window's top
        lda     #B9_PAL_BUTTON
        sta     f:B9P_BTN
        lda     #10                     ; corners, A, B: Advance's buttons
        sta     B9_LINE                 ; (one-row text: the two-row kind
        lda     #2                      ; blanked the border above them)
        ldy     #.loword(B9L_L)
        jsr     B9Button
        lda     #29
        ldy     #.loword(B9L_R)
        jsr     B9Button
        lda     #25
        sta     B9_LINE
        lda     #3
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #21
        ldy     #.loword(B9L_B)
        jsr     B9Button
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

B9Unknown:
        .byte   BEST9_UNK_STR,0


; ------------------------------------------------------------------------------

; [ a monster's entry (A on a slain one): left, its name (its picture over
;   a battle background: to come) and "A Switch  B Cancel"; right, page 1:
;   Slain, HP, Strength, Defense, Magic, Magic Def., Gil, EXP, Treasure
;   (the rare one marked), Type; page 2 (A): Weakness, Resistance (elements
;   and statuses, two columns), Absorb. L / R: the previous / next slain
;   entry; B: back to the list ] (B9_CUR: the entry; a8 i16, db $7e)

B9_PAGE         = $1b92                 ; 0 / 1
B9_LINE         = $1b93                 ; the line being drawn
B9_COL          = $1b94                 ; scratch: things drawn
B9_BITS         = $1b95                 ; 3: scratch (bits)
B9_ITEM         = $1b98                 ; 2: scratch (an item id)
B9_NUM          = $1ba0                 ; 8: a number's text (bank $7e)
B9_TPAL         = $1ba8                 ; B9Tint: the palette bits
B9_TCNT         = $1ba9                 ; B9Tint: cells
B9_PAL_YELLOW   = $08                   ; menu palette 2: Advance's yellow numbers
B9_YELLOW       = $2fbf                 ; its colour (255, 235, 90)
B9_PAL_BUTTON   = $10                   ; menu palette 4 (set here): buttons
B9_PAL_YELLOW5  = $14                   ; menu palette 5: yellow (save9.asm)
B9_PAL_BTN_E    = $2c                   ; the entry's: palette 3, in front (mode 1)
B9_PIC_ROW      = 6                     ; the picture: screen rows 6-21, cells 0-15

; bank $7f, the menu's part (ex/menu_vwf.asm: the field's data is below $a000)
B9P_SAVE        = $7ff600               ; 256: palettes $7e:a000-$a0ff (the
                                        ; battle's bv_cell; was $7faf00, over the
                                        ; portrait's state and the tile timers)
B9P_SCR         = $7fae40               ; 24: scroll shadows $8a-$a1
B9P_DST         = $7fae20               ; 2: a map row's VRAM address
B9P_SRC         = $7fae10               ; 3 (+1): a DMA's source
B9P_BG          = $7fae14               ; 3 (+1): the background's record
B9P_MON         = $7fae18               ; 3 (+1): the monster's record
B9P_N           = $7fae1c               ; 2: tiles
B9P_BTN         = $7fae1e               ; 1: the buttons' palette bits

B9Entry:
        stz     B9_PAGE
        jsl     B9W_FadeOut
        jsr     B9PicSave
        jsr     B9EntryDraw
        jsl     B9W_TfrBG1
        jsl     B9W_FadeIn
        jsl     B9W_Release
@loop:  lda     #$f0                    ; (no cursor here)
        sta     $0301
        jsl     B9W_TfrSpr
        jsl     B9W_TfrBG1
        jsl     B9W_Ctrl
        lda     $01
        and     #JOY_B
        beq     :+
        jsl     B9W_FadeOut             ; back to the list
        jsr     B9PicLeave
        jsr     B9KeepTop
        jsr     B9DrawFrame
        jsr     B9DrawPage
        jsl     B9W_TfrBG1
        jsl     B9W_FadeIn
        jsl     B9W_Release
        rts
:       lda     $00
        and     #JOY_A
        beq     :+
        lda     B9_PAGE                 ; A: the other page
        eor     #1
        sta     B9_PAGE
        jsr     B9Panel
        jsl     B9W_Release
        bra     @loop
:       lda     $00
        and     #JOY_R
        beq     :+
        lda     #1
        jsr     B9NextSlain
        bra     @loop
:       lda     $00
        and     #JOY_L
        beq     @loop
        lda     #$ff
        jsr     B9NextSlain
        bra     @loop

; [ the list's page: the one of nine holding B9_CUR, if B9_CUR is not on
;   the page shown (L / R in an entry can go to another page) ]

.a8
B9KeepTop:
        longa
        lda     B9_CUR
        sec
        sbc     B9_TOP
        bcc     @set
        cmp     #9
        bcc     @ok
@set:   lda     B9_CUR
@m:     cmp     #9
        bcc     @r
        sbc     #9
        bra     @m
@r:     sta     B9_T
        lda     B9_CUR
        sec
        sbc     B9_T
        sta     B9_TOP
@ok:    shorta
        rts

; [ the previous (a = $ff) / next (a = 1) slain entry, if any: drawn ]

B9NextSlain:
        longa
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       sta     B9_T                    ; the step
        lda     B9_CUR
        sta     B9_N
@try:   lda     B9_N
        clc
        adc     B9_T
        bmi     @none
        cmp     #BEST9_COUNT
        bcs     @none
        sta     B9_N
        jsl     Best9Kills
        cmp     #0
        beq     @try
        lda     B9_N
        sta     B9_CUR
        shorta
        stz     B9_PAGE
        jsl     B9W_FadeOut
        jsr     B9EntryDraw
        jsl     B9W_TfrBG1
        jsl     B9W_FadeIn
        jsl     B9W_Release
        rts
@none:  shorta
        rts

; [ a word from this bank's address x (a16 out) ]

B9Word:
        phb
        phk
        plb
        longa
        lda     a:$0000,x
        plb
        rts

; [ the whole entry screen ]

.a8
B9EntryDraw:
        lda     #B9_PAL_BTN_E
        sta     f:B9P_BTN
        jsl     B9W_ClearBG1
        ldx     #.loword(B9EwName)
        jsr     B9Win
        ldx     #.loword(B9EwKeys)
        jsr     B9Win
        longa                           ; the name
        lda     B9_CUR
        jsl     Best9Name
        shorta
        jsr     B9NameCol               ; centred in cells 1-14
        pha
        lda     #3
        sta     B9_LINE
        pla
        jsr     B9At
        lda     f:B9_PTR+2
        ldy     B9_PTR
        jsr     B9RowFar
        lda     #B9_PIC_ROW             ; L, R: on the picture's top corners
        sta     B9_LINE
        lda     #1
        ldy     #.loword(B9L_L)
        jsr     B9Button
        lda     #14
        ldy     #.loword(B9L_R)
        jsr     B9Button
        lda     #24                     ; A Switch  B Cancel (Advance's places:
        sta     B9_LINE                 ; inside the window's cells 1-14)
        lda     #1
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #2
        ldy     #.loword(B9L_SWITCH)
        jsr     B9PutAt
        lda     #8
        ldy     #.loword(B9L_B)
        jsr     B9Button
        lda     #9
        ldy     #.loword(B9L_CANCEL)
        jsr     B9PutAt
        jsr     B9Panel                 ; the right-hand panel
        jmp     B9PicLoad               ; the picture (the screen is off)

; [ the column that centres the name at B9_PTR in cells 1-14 (its width
;   taken as 6 pixels a character; "$04 lo hi" is one) ] -> a

B9NameCol:
        phb
        lda     f:B9_PTR+2
        pha
        plb
        ldy     B9_PTR
        stz     B9_T
@c:     lda     a:$0000,y
        beq     @w
        iny
        cmp     #$04
        bne     :+
        iny
        iny
:       inc     B9_T
        bra     @c
@w:     plb
        lda     B9_T                    ; (112 - n * 6) / 16 + 1
        asl
        clc
        adc     B9_T
        asl
        sta     B9_T
        lda     #112
        sec
        sbc     B9_T
        bcs     :+
        lda     #0
:       lsr
        lsr
        lsr
        lsr
        inc
        rts

; [ the right-hand panel: page B9_PAGE ]

B9Panel:
        ldx     #.loword(B9EwPanel)
        jsr     B9Win
        lda     B9_PAGE
        beq     :+
        jmp     B9Page2
:       lda     #2                      ; Slain  n
        sta     B9_LINE
        ldy     #.loword(B9L_SLAIN)
        jsr     B9Label
        longa
        lda     B9_CUR
        jsl     Best9Kills
        jsr     B9Num16
        shorta                          ; (a8 out)
        lda     #4                      ; HP (3 bytes)
        sta     B9_LINE
        ldy     #.loword(B9L_HP)
        jsr     B9Label
        longa
        lda     B9_CUR
        sta     B9_T
        asl
        clc
        adc     B9_T
        tax
        lda     f:Best9Hp,x
        sta     B9_N
        lda     f:Best9Hp+2,x
        shorta
        ldx     B9_N
        jsr     B9Num24
        stz     B9_COL                  ; Strength, Defense, Magic, Magic Def.
@st:    lda     B9_COL
        clc
        adc     #5
        sta     B9_LINE
        longa
        lda     B9_COL
        and     #$00ff
        asl
        clc
        adc     #.loword(B9StatLabels)
        tax
        jsr     B9Word
        tay
        shorta
        jsr     B9Label
        longa
        lda     B9_CUR
        asl
        asl
        sta     B9_T
        lda     B9_COL
        and     #$00ff
        clc
        adc     B9_T
        tax
        lda     f:Best9Stat,x
        and     #$00ff
        jsr     B9Num16
        shorta                          ; (a8 out)
        inc     B9_COL
        lda     B9_COL
        cmp     #4
        bne     @st
        lda     #10                     ; Gil, EXP
        sta     B9_LINE
        ldy     #.loword(B9L_GIL)
        jsr     B9Label
        longa
        lda     B9_CUR
        asl
        asl
        tax
        lda     f:Best9GilExp,x
        jsr     B9Num16
        shorta                          ; (a8 out)
        lda     #11
        sta     B9_LINE
        ldy     #.loword(B9L_EXP)
        jsr     B9Label
        longa
        lda     B9_CUR
        asl
        asl
        tax
        lda     f:Best9GilExp+2,x
        jsr     B9Num16
        shorta                          ; (a8 out)
        lda     #13                     ; Treasure
        sta     B9_LINE
        ldy     #.loword(B9L_TREAS)
        jsr     B9Label
        jsr     B9Treasure
        lda     #20                     ; Type
        sta     B9_LINE
        ldy     #.loword(B9L_TYPE)
        jsr     B9Label
        inc     B9_LINE
        jsr     B9KindOf
        lda     f:Best9Kind,x
        ldy     #.loword(B9TypeTbl)
        jmp     B9BitList

B9Page2:
        lda     #2                      ; Weakness
        sta     B9_LINE
        ldy     #.loword(B9L_WEAK)
        jsr     B9Label
        inc     B9_LINE
        jsr     B9KindOf
        lda     f:Best9Kind+1,x
        ldy     #.loword(B9ElemTbl)
        jsr     B9BitList
        lda     #9                      ; Resistance
        sta     B9_LINE
        ldy     #.loword(B9L_RESIST)
        jsr     B9Label
        inc     B9_LINE
        jsr     B9Resist
        lda     #20                     ; Absorb
        sta     B9_LINE
        ldy     #.loword(B9L_ABSORB)
        jsr     B9Label
        inc     B9_LINE
        jsr     B9KindOf
        lda     f:Best9Kind+3,x
        ldy     #.loword(B9ElemTbl)
        jmp     B9BitList

; [ x = the entry's Best9Kind offset (entry * 6) ]

B9KindOf:
        longa
        lda     B9_CUR
        asl
        sta     B9_T
        asl
        clc
        adc     B9_T
        tax
        shorta
        rts

; [ the set bits of a (y: a table of 8 strings here) a line each from
;   B9_LINE, column 17; none: "None" ]

B9BitList:
        sta     B9_BITS
        sty     B9_ITEM                 ; (the table)
        stz     B9_COL
        ldx     #0
@b:     lsr     B9_BITS
        bcc     @n
        phx
        longa
        txa
        asl
        clc
        adc     B9_ITEM
        tax
        jsr     B9Word
        tay
        shorta
        jsr     B9Label
        inc     B9_LINE
        inc     B9_COL
        plx
@n:     inx
        cpx     #8
        bne     @b
        lda     B9_COL
        bne     :+
        ldy     #.loword(B9L_NONE)
        jsr     B9Label
:       rts

; [ Resistance: the elements resisted, then the statuses, two columns
;   (17, 24) as Advance; none: "None" ]

B9Resist:
        jsr     B9KindOf
        lda     f:Best9Kind+2,x         ; elements
        sta     B9_BITS
        lda     f:Best9Kind+4,x         ; statuses: 14 bits
        sta     B9_BITS+1
        lda     f:Best9Kind+5,x
        sta     B9_BITS+2
        stz     B9_COL
        ldx     #0
@e:     lsr     B9_BITS
        bcc     :+
        phx
        longa
        txa
        asl
        clc
        adc     #.loword(B9ElemTbl)
        tax
        jsr     B9Word
        tay
        shorta
        jsr     B9PutCol
        plx
:       inx
        cpx     #6
        bne     @e
        ldx     #0
@s:     longa
        lsr     B9_BITS+1
        shorta
        bcc     :+
        phx
        longa
        txa
        asl
        clc
        adc     #.loword(B9StatTbl)
        tax
        jsr     B9Word
        tay
        shorta
        jsr     B9PutCol
        plx
:       inx
        cpx     #14
        bne     @s
        lda     B9_COL
        bne     :+
        ldy     #.loword(B9L_NONE)
        jsr     B9Label
        rts
:       lda     B9_COL                  ; (an odd count: the next line)
        and     #1
        beq     :+
        inc     B9_LINE
:       rts

; [ y (a string here) in the next of two columns (17, 24) ]

B9PutCol:
        lda     B9_COL
        and     #1
        beq     :+
        lda     #24 - 17
:       clc
        adc     #17
        jsr     B9PutAt
        lda     B9_COL
        and     #1
        beq     :+
        inc     B9_LINE
:       inc     B9_COL
        rts

; [ the treasure: the four slots' items, each once, in order; the last
;   slot's item marked (Advance's dot) ]

B9Treasure:
        stz     B9_COL                  ; the slot
@i:     longa
        lda     B9_CUR
        asl
        asl
        sta     B9_T
        lda     B9_COL
        and     #$00ff
        clc
        adc     B9_T
        asl
        tax                             ; (entry * 4 + slot) * 2
        lda     f:Best9Item,x
        sta     B9_ITEM
        beq     @skip                   ; (no item)
        lda     B9_T                    ; in an earlier slot?
        asl
        sta     B9_T
@dup:   cpx     B9_T
        beq     @new
        phx
        ldx     B9_T
        lda     f:Best9Item,x
        plx
        cmp     B9_ITEM
        beq     @skip
        inc     B9_T
        inc     B9_T
        bra     @dup
@new:   lda     B9_ITEM
        sta     B9_T
        asl
        clc
        adc     B9_T
        tax                             ; id * 3
        lda     f:LongItemName,x
        sta     B9_PTR
        lda     f:LongItemName+1,x
        sta     B9_PTR+1
        shorta
        inc     B9_LINE
        lda     B9_COL                  ; the rare one: the last slot
        cmp     #3
        bne     :+
        lda     #18
        ldy     #.loword(B9Dot)
        jsr     B9PutAt
:       lda     #19
        jsr     B9At
        lda     f:B9_PTR+2
        ldy     B9_PTR
        jsr     B9RowFar
@skip:  shorta
        inc     B9_COL
        lda     B9_COL
        cmp     #4
        beq     :+
        jmp     @i
:       rts

; [ a label (y: a string here) at line B9_LINE, column 17 / column a ]

B9Label:
        lda     #17
B9PutAt:
        phy
        jsr     B9At
        ply
        lda     #^B9L_SLAIN
        jmp     B9RowFar

; [ x = bg_pos (column a, line B9_LINE); a8 out ]

B9At:
        longa
        and     #$00ff
        asl
        sta     B9_T
        lda     B9_LINE
        and     #$00ff
        asl6
        clc
        adc     B9_T
        tax
        shorta
        rts

; [ a16 = n / x = low 16 bits, a8 = bits 16-23 -> the number right-aligned
;   to cell 30 of line B9_LINE; a8 out ]

B9Num16:
        tax
        shorta
        lda     #0
B9Num24:
        jsl     B9W_Dec7                ; digits, ones first, at $0163-$0169
        shorta
        ldx     #6                      ; the highest digit
@hi:    lda     $0163,x
        cmp     #$ff
        bne     :+
        dex
        bne     @hi
:       stx     B9_T                    ; digits - 1
        ldy     #0
@cp:    lda     $0163,x
        sta     B9_NUM,y
        iny
        dex
        bpl     @cp
        lda     #0
        sta     B9_NUM,y
        lda     #30                     ; column 30 - (digits - 1)
        sec
        sbc     B9_T
        pha
        jsr     B9At
        phx
        ldy     #.loword(B9_NUM)
        lda     #$7e
        jsr     B9RowFar
        plx
        pla                             ; yellow, as Advance: 31 - column
        eor     #$ff
        sec
        adc     #31
        sta     B9_TCNT
        lda     #B9_PAL_YELLOW
        jmp     B9Tint

; ------------------------------------------------------------------------------

; [ the picture (B5): Advance's monster over its battle background ]

; The entry screen runs in mode 1: its text (the BG1 buffer, map $6000,
; tiles $2000) is shown on BG3, which reads the same 2bpp tiles and colours
; 0-31; the picture is BG2 (the background, map $7000) and BG1 (the
; monster, map $7400: mode 1 draws BG1 in front), 4bpp tiles at $4000 + 16 * index (tools/
; gba_bestiary_pic.py: background 128-383 = $4800, empty 384 = $5800,
; monster 385-511 and 640-767 = $5810, $6800), palettes 1-6 and 7 (colours
; 16-127). (Not $6400: the text's transfer each frame covers $6000-$67ff.) The text keeps colours 0-15: the entry's buttons use palette 3.
; The field restores this VRAM itself after the menu; leaving the entry
; puts back the menu's BG2 / BG3 maps, the Config bars' tiles, the
; palettes and the scroll.

; [ save the palettes and the scroll shadows ] (on entering from the list)

.a8
B9PicSave:
        longa
        phb
        lda     #$00ff
        ldx     #$a000
        ldy     #.loword(B9P_SAVE)
        mvn     #$7e,#^B9P_SAVE
        plb
        shorta
        ldx     #0
@s:     lda     $8a,x
        sta     f:B9P_SCR,x
        inx
        cpx     #24
        bne     @s
        rts

; [ back to the list's screen ]

.a8
B9PicLeave:
        lda     #0
        sta     f:hBGMODE
        lda     #$62
        sta     f:hBG1SC
        lda     #$6a
        sta     f:hBG1SC+1
        lda     #$72
        sta     f:hBG1SC+2
        lda     #$22
        sta     f:hBG12NBA
        lda     #$13                    ; (Config's)
        sta     f:hTM
        ldx     #0
@s:     lda     f:B9P_SCR,x
        sta     $8a,x
        inx
        cpx     #24
        bne     @s
        longa
        phb
        lda     #$00ff
        ldx     #.loword(B9P_SAVE)
        ldy     #$a000
        mvn     #^B9P_SAVE,#$7e
        plb
        shorta
        jsl     UpdateScrollRegs_ext
        jsl     B9W_TfrPal
        jsl     B9W_TfrBG2              ; the menu's BG2 / BG3 maps
        jsl     B9W_TfrBG3
        lda     #^Cfg9BarGfx            ; the Window Color bars' tiles
        ldx     #.loword(Cfg9BarGfx)
        jsr     B9SetSrc
        ldx     #$5700
        ldy     #6 * 32
        jmp     B9DmaV

; [ the entry's picture (B9_CUR), with the screen off ]

.a8
B9PicLoad:
        lda     #$09                    ; mode 1, BG3 in front
        sta     f:hBGMODE
        lda     #$74                    ; BG1: the monster (in front of BG2)
        sta     f:hBG1SC
        lda     #$70                    ; BG2: the background
        sta     f:hBG1SC+1
        lda     #$62                    ; BG3: the text
        sta     f:hBG1SC+2
        lda     #$44
        sta     f:hBG12NBA
        lda     #$17
        sta     f:hTM
        longa                           ; BG3 where BG1 was; BG1, BG2 at 0
        lda     f:B9P_SCR + $90 - $8a
        sta     $9c
        lda     f:B9P_SCR + $93 - $8a
        sta     $9f
        stz     $90
        stz     $93
        stz     $8a
        stz     $8d
        lda     B9_CUR                  ; the entry's background and monster
        asl
        asl
        tax
        lda     f:B9PicEntry+1,x
        sta     f:B9P_MON
        lda     f:B9PicEntry+3,x
        and     #$00ff
        sta     f:B9P_MON+2
        lda     f:B9PicEntry,x
        and     #$00ff
        sta     B9_T
        asl
        clc
        adc     B9_T
        tax
        lda     f:B9PicBg,x
        sta     f:B9P_BG
        lda     f:B9PicBg+2,x
        and     #$00ff
        sta     f:B9P_BG+2
        shorta
        jsl     UpdateScrollRegs_ext
        lda     #^B9PicZero             ; the empty tile, both maps empty
        ldx     #.loword(B9PicZero)
        jsr     B9SetSrc
        ldx     #$5800
        ldy     #32
        jsr     B9DmaV
        lda     #^B9PicEmptyMap
        ldx     #.loword(B9PicEmptyMap)
        jsr     B9SetSrc
        ldx     #$7000
        ldy     #$0800
        jsr     B9DmaV
        lda     #^B9PicEmptyMap
        ldx     #.loword(B9PicEmptyMap)
        jsr     B9SetSrc
        ldx     #$7400
        ldy     #$0800
        jsr     B9DmaV
; the background: palettes 1-6, map, tiles
        longa
        lda     f:B9P_BG
        tax
        shorta
        lda     f:B9P_BG+2
        jsr     B9SetSrc
        ldx     #$a020
        ldy     #6 * 32
        jsr     B9DmaW
        ldx     #6 * 32
        jsr     B9SrcAdd
        ldx     #$7000
        jsr     B9MapRows
        jsr     B9Count
        ldx     #$4800
        jsr     B9DmaV
; the monster: palette 7, map, tiles (127 at $5810, the rest at $6800)
        longa
        lda     f:B9P_MON
        tax
        shorta
        lda     f:B9P_MON+2
        jsr     B9SetSrc
        ldx     #$a0e0
        ldy     #32
        jsr     B9DmaW
        ldx     #32
        jsr     B9SrcAdd
        ldx     #$7400
        jsr     B9MapRows
        jsr     B9Count
        cpy     #127 * 32 + 1
        bcc     @one
        ldy     #127 * 32
        ldx     #$5810
        jsr     B9DmaV
        ldx     #127 * 32
        jsr     B9SrcAdd
        longa
        lda     f:B9P_N
        sec
        sbc     #127
        asl
        asl
        asl
        asl
        asl
        tay
        shorta
        ldx     #$6800
        bra     @dma
@one:   ldx     #$5810
@dma:   jsr     B9DmaV
        longa                           ; palette 2: Advance's yellow (the
        lda     #B9_YELLOW              ; SNES one's shadow is green)
        sta     $a016
        lda     $a004
        sta     $a014                   ; palette 3: the buttons
        lda     #$7fff
        sta     $a01a
        lda     #$39ce
        sta     $a01c
        stz     $a01e
        shorta
        jsl     B9W_TfrPal
        rts

; [ the source: a = bank, x = address ]

.a8
B9SetSrc:
        sta     f:B9P_SRC+2
        longa
        txa
        sta     f:B9P_SRC
        shorta
        rts

; [ the source + x ]

.a8
B9SrcAdd:
        longa
        txa
        clc
        adc     f:B9P_SRC
        sta     f:B9P_SRC
        shorta
        rts

; [ the tile count at the source -> B9P_N; source + 2; y = bytes ]

.a8
B9Count:
        phb
        lda     f:B9P_SRC+2
        pha
        plb
        longa
        lda     f:B9P_SRC
        tax
        lda     a:$0000,x
        sta     f:B9P_N
        asl
        asl
        asl
        asl
        asl
        tay
        shorta
        plb
        ldx     #2
        jmp     B9SrcAdd

; [ 16 map rows (32 bytes each) from the source to map x, rows B9_PIC_ROW.. ]

.a8
B9MapRows:
        longa
        txa
        clc
        adc     #B9_PIC_ROW * 32
        sta     f:B9P_DST
        shorta
        lda     #16
        sta     B9_COL
@r:     longa
        lda     f:B9P_DST
        tax
        clc
        adc     #32
        sta     f:B9P_DST
        shorta
        ldy     #32
        jsr     B9DmaV
        ldx     #32
        jsr     B9SrcAdd
        dec     B9_COL
        bne     @r
        rts

; [ DMA (channel 7) of y bytes from the source to VRAM x / WRAM $7e:x ]

.a8
B9DmaV:
        cpy     #0
        beq     @z
        lda     #$80
        sta     f:hVMAINC
        longa
        txa
        sta     f:$002116
        lda     f:B9P_SRC
        sta     f:$004372
        tya
        sta     f:$004375
        shorta
        lda     f:B9P_SRC+2
        sta     f:$004374
        lda     #$01
        sta     f:$004370
        lda     #$18
        sta     f:$004371
        lda     #$80
        sta     f:hMDMAEN
@z:     rts

.a8
B9DmaW:
        cpy     #0
        beq     @z
        longa
        txa
        sta     f:hWMADDL
        shorta
        lda     #0
        sta     f:hWMADDL+2
        longa
        lda     f:B9P_SRC
        sta     f:$004372
        tya
        sta     f:$004375
        shorta
        lda     f:B9P_SRC+2
        sta     f:$004374
        lda     #$00
        sta     f:$004370
        lda     #$80
        sta     f:$004371
        lda     #$80
        sta     f:hMDMAEN
@z:     rts

; [ palette 4: Advance's buttons (L, R, A, B): white, a black letter, a
;   grey edge (BG1 palette 4: unused by the menu otherwise) ]

.a8
B9BtnPal:
        longa
        lda     #$7fff
        sta     $a022
        lda     $a002                   ; the window's colour
        sta     $a024
        stz     $a026
        shorta
        rts

; [ a button (y: its letter, a string here) at column a, line B9_LINE ]

.a8
B9Button:
        pha
        jsr     B9PutAt
        pla
        jsr     B9At
        phx
        longa                           ; its text tile, still in the VWF
        txa                             ; stage (sent at the next vblank):
        clc                             ; the letter 1 pixel right, the cell
        adc     $29                     ; filled and its corners rounded
        tax
        lda     a:$0000,x
        and     #$00ff
        asl_n   4
        tax
        shorta
        ldy     #8                      ; a box 7 pixels wide: colour 1 (white),
@r:     lda     f:$7fc000,x             ; the letter 3 (black), around it 2
        lsr                             ; (the window's); no shadow
        ora     #$80
        sta     f:$7fc000,x
        lda     f:$7fc001,x
        lsr
        and     f:$7fc000,x             ; both planes: the letter
        ora     #$01
        sta     f:$7fc001,x
        lda     #$fe
        sta     f:$7fc000,x
        inx
        inx
        dey
        bne     @r
        lda     #$7c                    ; the corners
        sta     f:$7fc000-16,x
        sta     f:$7fc000-2,x
        lda     f:$7fc001-16,x
        ora     #$83
        sta     f:$7fc001-16,x
        lda     f:$7fc001-2,x
        ora     #$83
        sta     f:$7fc001-2,x
        plx
        lda     #1
        sta     B9_TCNT
        lda     f:B9P_BTN
        ; fall through

; [ palette bits a for B9_TCNT cells from offset x (B9At) ]

B9Tint:
        sta     B9_TPAL
        longa
        txa
        clc
        adc     $29
        tax
        shorta
@c:     lda     a:$0001,x
        and     #$e3
        ora     B9_TPAL
        sta     a:$0001,x
        inx
        inx
        dec     B9_TCNT
        bne     @c
        rts

; [ a window from a definition here (x) ]

B9Win:
        jsr     B9Word
        sta     $2b
        inx
        inx
        jsr     B9Word
        sta     $2d
        shorta
        lda     $34
        sta     $2f
        jsl     B9W_WinTiles
        rts

; windows (bg_pos, width, height: as def_window)
B9EwName:       .word   bg_pos 0,0
                .byte   14,4
B9EwKeys:       .word   bg_pos 0,22
                .byte   14,4
B9EwPanel:      .word   bg_pos 16,0
                .byte   14,26

B9StatLabels:   .addr   B9L_STR, B9L_DEF, B9L_MAG, B9L_MDEF
B9TypeTbl:      .addr   B9L_T0, B9L_T1, B9L_T2, B9L_T3, B9L_T4, B9L_T5, B9L_T6, B9L_T7
B9ElemTbl:      .addr   B9L_E0, B9L_E1, B9L_E2, B9L_E3, B9L_E4, B9L_E5, B9L_NONE, B9L_NONE
B9StatTbl:      .addr   B9L_S0, B9L_S1, B9L_S2, B9L_S3, B9L_S4, B9L_S5, B9L_S6
                .addr   B9L_S7, B9L_S8, B9L_S9, B9L_S10, B9L_S11, B9L_S12, B9L_S13

B9L_SLAIN:      .byte   B9_SLAIN_STR,0
B9L_HP:         .byte   B9_HP_STR,0
B9L_STR:        .byte   B9_STR_STR,0
B9L_DEF:        .byte   B9_DEF_STR,0
B9L_MAG:        .byte   B9_MAG_STR,0
B9L_MDEF:       .byte   B9_MDEF_STR,0
B9L_GIL:        .byte   B9_GIL_STR,0
B9L_EXP:        .byte   B9_EXP_STR,0
B9L_TREAS:      .byte   B9_TREAS_STR,0
B9L_WEAK:       .byte   B9_WEAK_STR,0
B9L_RESIST:     .byte   B9_RESIST_STR,0
B9L_ABSORB:     .byte   B9_ABSORB_STR,0
B9L_SWITCH:     .byte   B9_SWITCH_STR,0
B9L_CANCEL:     .byte   CFG9_CANCEL_STR,0
B9L_NONE:       .byte   B9_NONE_STR,0
B9L_TYPE:       .byte   B9_TYPE_STR,0
B9L_L:          .byte   BEST9_L_STR,0
B9L_R:          .byte   BEST9_R_STR,0
B9L_A:          .byte   CFG9_KEY_A_STR,0
B9L_B:          .byte   CFG9_KEY_B_STR,0
B9L_T0:         .byte   B9_T0_STR,0
B9L_T1:         .byte   B9_T1_STR,0
B9L_T2:         .byte   B9_T2_STR,0
B9L_T3:         .byte   B9_T3_STR,0
B9L_T4:         .byte   B9_T4_STR,0
B9L_T5:         .byte   B9_T5_STR,0
B9L_T6:         .byte   B9_T6_STR,0
B9L_T7:         .byte   B9_T7_STR,0
B9L_E0:         .byte   B9_E0_STR,0
B9L_E1:         .byte   B9_E1_STR,0
B9L_E2:         .byte   B9_E2_STR,0
B9L_E3:         .byte   B9_E3_STR,0
B9L_E4:         .byte   B9_E4_STR,0
B9L_E5:         .byte   B9_E5_STR,0
B9L_S0:         .byte   B9_S0_STR,0
B9L_S1:         .byte   B9_S1_STR,0
B9L_S2:         .byte   B9_S2_STR,0
B9L_S3:         .byte   B9_S3_STR,0
B9L_S4:         .byte   B9_S4_STR,0
B9L_S5:         .byte   B9_S5_STR,0
B9L_S6:         .byte   B9_S6_STR,0
B9L_S7:         .byte   B9_S7_STR,0
B9L_S8:         .byte   B9_S8_STR,0
B9L_S9:         .byte   B9_S9_STR,0
B9L_S10:        .byte   B9_S10_STR,0
B9L_S11:        .byte   B9_S11_STR,0
B9L_S12:        .byte   B9_S12_STR,0
B9L_S13:        .byte   B9_S13_STR,0
B9Dot:          .byte   $40,0           ; (the menu font's white disc: Advance's dot)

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
B9W_WinTiles:   jsr     DrawWindowTiles
                rtl
B9W_TfrBG2:     jsr     TfrBG2Tiles
                rtl
B9W_TfrBG3:     jsr     TfrBG3Tiles
                rtl
B9W_TfrPal:     jsr     TfrPal
                rtl
B9W_Dec7:       jsr     HexToDec7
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
BK3:    def_ptxt 4,24,{CFG9_CONFIRM_STR,0}
BK5:    def_ptxt 22,24,{CFG9_CANCEL_STR,0}
