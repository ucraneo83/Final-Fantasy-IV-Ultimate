; +----------------------------------------------------------------------------+
; | file: menu/config9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate W3: Advance's Config screen                      |
; |                                                                            |
; | Rows as Advance (GBA text 2738-2796): Battle Mode (Wait / Active), Battle |
; | Speed and Battle Msg. (1-6), Auto-Dash (OFF / ON, as FF5 / FF6 Ultimate;  |
; | Advance's B Button Dsh. was ON / OFF), Cursor Pos.                          |
; | (Default / Keep), Window Color (R, G, B: 0-7), Bestiary. The value in use |
; | is white, the others grey; the row's help is in the window at the bottom; |
; | up / down move (wrapping), left / right change, B leaves. A: the hand goes |
; | to the value, which has a help of its own; A keeps it, B does not. The SNES |
; | rows                                                                       |
; | Advance does not have (Sound, Controller) are gone; their settings keep   |
; | their values. In place of ConfigMenuSelect (config.asm).                  |
; +----------------------------------------------------------------------------+

CFG9_ROWS       = 7
CFG9_ROW        = $1b48                 ; the cursor's row (as RosterMenu)
CFG9_LEVEL      = $1b49                 ; 3 bytes: window color R, G, B (0-7)
CFG9_COMP       = $1b4c                 ; window color: the component (0-2)
CFG9_SAVE       = $1b4d                 ; 5 bytes: $16aa and the levels on
                                        ; entry to Window Color (B: back)
CFG9_PAL        = $1b60                 ; 32 bytes: OBJ palette 7 kept
CFG9_OAM        = $0340                 ; 27 sprites: the bars (3 x 9)
CFG9_T0         = $1b52                 ; scratch (not the menu's direct page
CFG9_T1         = $1b53                 ; $42-$45: UpdateCtrl reads $43-$44 as
CFG9_T2         = $1b54                 ; its button map index, so a value
CFG9_T3         = $1b55                 ; left in $44 scrambled the buttons)
CFG9_SEL        = $1b56                 ; the value the hand is at (Cfg9Value)
CFG9_BLINK      = $1b57
CFG9_BAR        = $70                   ; OBJ tiles $170-$175 (vram $5700)

; attribute bytes of bg1 (15, y) (buffer $7e:b600 + y * 64 + x * 2 + 1), on
; the values' main rows 7-15
CFG9_A7         = $b600 + 7 * 64 + 31
CFG9_A9         = $b600 + 9 * 64 + 31
CFG9_A11        = $b600 + 11 * 64 + 31
CFG9_A13        = $b600 + 13 * 64 + 31
CFG9_A15        = $b600 + 15 * 64 + 31

ConfigMenuSelect9:
        ldx     #$5700                  ; the bars' tiles (OBJ $170-$175)
        stx     $1d
        ldx     #.loword(Cfg9BarGfx)
        stx     $1f
        lda     #^Cfg9BarGfx
        sta     $0121
        ldx     #6 * 32
        stx     $0122
        jsr     TfrVRAM
        jsr     SelectBG1
        jsr     Cfg9DrawMain
        stz     CFG9_ROW
        jsr     Cfg9Help
        jsr     Cfg9Colors
        jsr     TfrBG1Tiles
        jsr     TfrSprites
        jsr     FadeIn
        jmp     Cfg9Loop

; [ the main screen: windows, labels, values ]

Cfg9DrawMain:
        jsr     ClearBG1Tiles
        ldy     #.loword(Cfg9TitleWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9TitleText)
        jsr     DrawPosText
        ldy     #.loword(Cfg9NameWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9NameText)
        jsr     DrawPosText
        ldy     #.loword(Cfg9MainWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9KeyWindow)
        jsr     DrawWindow
        jsl     Btn9Config              ; its buttons (menu/btn9.asm)
        ldx     #0                      ; the widest text of each place that has
@wide:  phx                             ; several, once: the others take its tiles
        longa                           ; (until 2026-12-26 each wider one took new
        lda     f:Cfg9WideTbl,x         ; ones, and the first labels' were gone)
        tay
        shorta
        jsr     DrawPosText
        plx
        inx2
        cpx     #CFG9_WIDE * 2
        bne     @wide
        ldy     #.loword(Cfg9TitleWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9TitleText)
        jsr     DrawPosText
        ldx     #0
@lab:   phx                             ; the labels and fixed values
        longa
        txa
        asl
        tax
        lda     f:Cfg9FixedTbl,x
        tay
        shorta
        jsr     DrawPosText
        plx
        inx
        cpx     #CFG9_FIXED
        bne     @lab
        ldx     #bg_pos 15,9            ; 1-6 (battle speed, battle msg.:
        ldy     #.loword(BattleNumText) ; one row, on the labels' main row)
        jsr     CopyText
        ldx     #bg_pos 15,11
        ldy     #.loword(BattleNumText)
        jsr     CopyText
        jmp     Cfg9Levels

; frame loop
Cfg9Loop:
@loop:  lda     CFG9_ROW                ; cursor: x 8, on the row's main row
        asl4
        clc
        adc     #$37
        xba
        lda     #$08
        tax
        tdc
        ldy     #$0300
        jsr     DrawCursor
        jsr     TfrSpritesVblank
        jsr     TfrBG1Tiles
        jsr     UpdateCtrlMenu
        lda     $01
        and     #JOY_B
        beq     @no_b
        rts
@no_b:  lda     $00
        and     #JOY_A
        beq     @no_a
        lda     CFG9_ROW
        cmp     #5
        bne     :+
        jsr     Cfg9Color               ; Window Color: R, G, B
        jsr     Cfg9Release
        jmp     @loop
:       bcs     :+
        jsr     Cfg9Value               ; Battle Mode .. Cursor Pos.: the value
        jmp     @loop
:       cmp     #6
        bne     @no_a
        jsl     Bestiary9               ; Bestiary (bestiary9.asm; it leaves
        jsr     Cfg9DrawMain            ; the screen faded out)
        jsr     Cfg9Help
        jsr     Cfg9Colors
        lda     #$f0                    ; (the bestiary's cursor: off until
        sta     $0301                   ; the loop draws this screen's)
        jsr     TfrSprites
        jsr     TfrBG1Tiles
        jsr     FadeIn
        jsr     Cfg9Release
        jmp     @loop
@no_a:  lda     $01
        and     #JOY_DOWN
        beq     @no_d
        lda     CFG9_ROW
        inc
        cmp     #CFG9_ROWS
        bcc     :+
        tdc
:       sta     CFG9_ROW
        jsr     Cfg9Help
@no_d:  lda     $01
        and     #JOY_UP
        beq     @no_u
        lda     CFG9_ROW
        dec
        bpl     :+
        lda     #CFG9_ROWS - 1
:       sta     CFG9_ROW
        jsr     Cfg9Help
@no_u:  lda     $01
        and     #JOY_LEFT
        beq     @no_l
        lda     #$ff
        jsr     Cfg9Change
@no_l:  lda     $01
        and     #JOY_RIGHT
        bne     :+
        jmp     @loop
:       lda     #$01
        jsr     Cfg9Change
        jmp     @loop

; [ the row's value, as on Advance: the hand goes there (the row's blinks), the
;   window above has the row's name, the one below what the value does; A: it
;   is the one from now on, B: it is not ]

Cfg9Value:
        ldy     #.loword(Cfg9TitleWindow)
        jsr     DrawWindow
        lda     CFG9_ROW
        asl
        jsr     Tax16
        longa
        lda     f:Cfg9RowTbl,x
        tay
        shorta
        jsr     DrawPosText
        jsr     Cfg9Get
        sta     CFG9_SEL
        jsr     Cfg9ValHelp
        jsr     Cfg9Release             ; (the A that opened it)
@loop:  lda     CFG9_ROW                ; the hand before the value
        asl4
        clc
        adc     #$37
        xba
        lda     CFG9_SEL
        ldy     CFG9_ROW                ; (its low byte: rows 1 and 2 have six)
        jsr     @where
        ldy     #$0300
        jsr     Cfg9Hand
        lda     CFG9_BLINK              ; .. and the row's: 3 frames on, 3 off
        inc
        cmp     #6
        bcc     :+
        lda     #0
:       sta     CFG9_BLINK
        lda     CFG9_ROW
        asl4
        clc
        adc     #$37
        xba
        lda     CFG9_BLINK
        cmp     #3
        bcc     :+
        lda     #$f0
        xba
:       lda     #$08
        ldy     #$0304
        jsr     Cfg9Hand
        jsr     TfrSpritesVblank
        jsr     TfrBG1Tiles
        jsr     UpdateCtrlMenu
        lda     $01
        and     #JOY_B
        bne     @out
        lda     $00
        and     #JOY_A
        bne     @keep
        lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     CFG9_SEL
        beq     :+
        dec     CFG9_SEL
        jsr     Cfg9ValHelp
:       lda     $01
        and     #JOY_RIGHT
        beq     @loop
        jsr     @six
        lda     #1
        bcc     :+
        lda     #5
:       cmp     CFG9_SEL
        beq     @loop
        inc     CFG9_SEL
        jsr     Cfg9ValHelp
        jmp     @loop
@keep:  jsr     Cfg9Set
@out:   lda     #$f0
        sta     $0305
        ldy     #.loword(Cfg9TitleWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9TitleText)
        jsr     DrawPosText
        jsr     Cfg9Help
        jsr     Cfg9Colors
        jmp     Cfg9Release
; carry set: the row has 1-6
@six:   lda     CFG9_ROW
        dec
        cmp     #2
        bcs     :+
        sec
        rts
:       clc
        rts
; a = a value -> its hand's x (b kept)
@where: xba
        pha
        xba
        pha
        jsr     @six
        pla
        bcs     :+
        asl     a                       ; two: 7 cells apart
        asl     a
        asl     a
        sta     CFG9_T0
        asl     a
        asl     a
        asl     a
        sec
        sbc     CFG9_T0
        bra     :++
:       asl4                            ; six: 2 cells
:       clc
        adc     #15 * 8 - 16
        sta     CFG9_T0
        pla
        xba
        lda     CFG9_T0
        rts

; [ a hand at x = a, y = b, in the sprites from y ]

Cfg9Hand:
        longa
        tax
        tdc
        shorta
        jmp     DrawCursor

; [ the row's value ]

Cfg9Get:
        lda     CFG9_ROW
        bne     :+
        lda     $16be
        bra     @bit
:       cmp     #1
        bne     :+
        lda     $16ac
        rts
:       cmp     #2
        bne     :+
        lda     $16ad
        rts
:       cmp     #3
        bne     :+
        lda     f:DASH9_CFG
        bra     @bit
:       lda     $16b7
@bit:   and     #$01
        rts

; [ .. is CFG9_SEL now ]

Cfg9Set:
        lda     CFG9_ROW
        cmp     #1
        beq     @speed
        cmp     #2
        beq     @msg
        jsr     Cfg9Get                 ; (the others: turned if it is not)
        cmp     CFG9_SEL
        beq     :+
        jmp     Cfg9Change
:       rts
@speed: lda     CFG9_SEL
        sta     $16ac
        rts
@msg:   lda     CFG9_SEL
        sta     $16ad
        rts

; [ what the value does ]

Cfg9ValHelp:
        ldy     #.loword(Cfg9HelpWindow)
        jsr     DrawWindow
        lda     CFG9_ROW                ; a help for each value, but one for 1-6
        jsr     Tax16
        lda     f:Cfg9ValFirst,x
        cpx     #1
        beq     :+
        cpx     #2
        beq     :+
        clc
        adc     CFG9_SEL
:       sta     CFG9_T0
        asl
        clc
        adc     CFG9_T0
        asl
        jsr     Tax16                   ; three lines, the last one first (a line
        lda     #3                      ; clears the row above its own)
@line:  pha
        phx
        longa
        lda     f:Cfg9ValTbl,x
        beq     :+
        tay
        shorta
        jsr     DrawPosText
:       shorta
        plx
        inx2
        pla
        dec
        bne     @line
        rts

; [ change the row's value by a (+1 / -1) ]

Cfg9Change:
        sta     CFG9_T3
        lda     CFG9_ROW
        bne     @speed
        lda     $16be                   ; 0: Wait / Active
        eor     #$01
        sta     $16be
        bra     @done
@speed: cmp     #1
        bne     @msg
        lda     $16ac                   ; 1: battle speed 0-5
        jsr     @step6
        sta     $16ac
        bra     @done
@msg:   cmp     #2
        bne     @dash
        lda     $16ad                   ; 2: battle message speed 0-5
        jsr     @step6
        sta     $16ad
        bra     @done
@dash:  cmp     #3
        bne     @cur
        lda     f:DASH9_CFG             ; 3: Auto-Dash (bit 0: on)
        eor     #$01
        sta     f:DASH9_CFG
        bra     @done
@cur:   cmp     #4
        bne     @none
        lda     $16b7                   ; 4: cursor Default / Keep
        eor     #$01
        sta     $16b7
@done:  jmp     Cfg9Colors
@none:  rts
@step6: clc                             ; a + CFG9_T3, kept in 0-5
        adc     CFG9_T3
        bmi     @lo
        cmp     #6
        bcc     :+
        lda     #5
:       rts
@lo:    tdc
        rts

; [ Window Color: Advance's window: R, G and B, each a level 0-7 with a bar;
;   up / down pick one, left / right its level, the windows' colour
;   changing at once; A keeps it, B puts back the one on entry ]

Cfg9Color:
        longa
        lda     $16aa
        sta     CFG9_SAVE
        lda     CFG9_LEVEL
        sta     CFG9_SAVE+2
        shorta
        lda     CFG9_LEVEL+2
        sta     CFG9_SAVE+4
        ldx     #0                      ; OBJ palette 7: the bars' colours
@pal:   lda     $a1e0,x
        sta     CFG9_PAL,x
        lda     f:Cfg9BarPal,x
        sta     $a1e0,x
        inx
        cpx     #32
        bne     @pal
        ldy     #.loword(Cfg9TitleWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9ColorTitle)
        jsr     DrawPosText
        ldy     #.loword(Cfg9MainWindow)
        jsr     DrawWindow
        ldy     #.loword(Cfg9LessWindow)
        jsr     DrawWindow
        ldx     #0
@lab:   phx
        longa
        txa
        asl
        tax
        lda     f:Cfg9SubTbl,x
        tay
        shorta
        jsr     DrawPosText
        plx
        inx
        cpx     #CFG9_SUB
        bne     @lab
        ldy     #.loword(Cfg9HelpWindow)
        jsr     DrawWindow
        ldy     #.loword(CH5A)
        jsr     DrawPosText
        jsr     Cfg9SubDigits
        stz     CFG9_COMP
        jsr     Cfg9Release             ; (the A that opened it)
@loop:  lda     CFG9_COMP               ; cursor: before R, G or B (x 16)
        asl5                            ; y 70, 102, 134
        clc
        adc     #71
        xba
        lda     #$10
        tax
        tdc
        ldy     #$0300
        jsr     DrawCursor
        jsr     Cfg9Bars
        jsr     TfrSpritesVblank
        jsr     TfrBG1Tiles
        jsr     TfrPal
        jsr     UpdateCtrlMenu
        lda     $01
        and     #JOY_B
        beq     :+
        longa                           ; B: the colour on entry
        lda     CFG9_SAVE
        sta     $16aa
        lda     CFG9_SAVE+2
        sta     CFG9_LEVEL
        shorta
        lda     CFG9_SAVE+4
        sta     CFG9_LEVEL+2
        jsr     UpdateWindowColor_far
        bra     @out
:       lda     $00
        and     #JOY_A
        bne     @out
        lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     CFG9_COMP
        inc
        cmp     #3
        bcc     @setc
        tdc
@setc:  sta     CFG9_COMP
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     CFG9_COMP
        dec
        bpl     @setc2
        lda     #2
@setc2: sta     CFG9_COMP
:       lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     #$ff
        jsr     @step
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     #$01
        jsr     @step
:       jmp     @loop
@out:   ldx     #0                      ; OBJ palette 7 back, the bars off
:       lda     CFG9_PAL,x
        sta     $a1e0,x
        inx
        cpx     #32
        bne     :-
        ldx     #0
:       lda     #$f0
        sta     CFG9_OAM+1,x
        inx4
        cpx     #27 * 4
        bne     :-
        jsr     Cfg9DrawMain            ; the main screen again
        jsr     Cfg9Help
        jmp     Cfg9Colors
; the component's level + a (0-7), the colour from the levels
@step:  sta     CFG9_T3
        lda     CFG9_COMP
        jsr     Tax16
        lda     CFG9_LEVEL,x
        clc
        adc     CFG9_T3
        bmi     @no
        cmp     #8
        bcs     @no
        sta     CFG9_LEVEL,x
        jsr     Cfg9SetColor
        jmp     Cfg9SubDigits
@no:    rts

; [ wait until no button is held (the menu's reads repeat a held one) ]

Cfg9Release:
        jsr     TfrSpritesVblank
        jsr     TfrBG1Tiles
        jsr     TfrPal
        jsr     UpdateCtrl_far
        lda     $00
        ora     $01
        bne     Cfg9Release
        rts

; [ the bars: 9 sprites each (left cap, 7 segments, right cap), the first
;   (level) segments in the component's colour; x 64, y 72 / 104 / 136 ]

Cfg9Bars:
        ldy     #0                      ; OAM offset
        stz     CFG9_T0                     ; component
@c:     lda     #0
        xba
        lda     CFG9_T0
        tax
        lda     CFG9_LEVEL,x
        sta     CFG9_T1
        lda     f:Cfg9BarY,x
        sta     CFG9_T2
        stz     CFG9_T3                     ; segment 0-8
@s:     lda     CFG9_T3
        asl3
        clc
        adc     #64
        sta     CFG9_OAM,y
        lda     CFG9_T2
        sta     CFG9_OAM+1,y
        lda     CFG9_T3
        beq     @lcap
        cmp     #8
        beq     @rcap
        dec                             ; segment n (1-7) filled if n <= level
        cmp     CFG9_T1
        bcs     @empty
        lda     CFG9_T0
        clc
        adc     #CFG9_BAR + 3
        bra     @t
@empty: lda     #CFG9_BAR + 2
        bra     @t
@lcap:  lda     #CFG9_BAR
        bra     @t
@rcap:  lda     #CFG9_BAR + 1
@t:     sta     CFG9_OAM+2,y
        lda     #$3f                    ; priority 3, palette 7, tile + $100
        sta     CFG9_OAM+3,y
        iny4
        inc     CFG9_T3
        lda     CFG9_T3
        cmp     #9
        bne     @s
        inc     CFG9_T0
        lda     CFG9_T0
        cmp     #3
        bne     @c
        rts

; [ the levels' digits in the Window Color window ]

Cfg9SubDigits:
        ldx     #0
@lv:    phx
        lda     CFG9_LEVEL,x
        asl
        jsr     Tax16
        longa
        lda     f:Cfg9DigitTbl,x
        tay
        lda     1,s
        and     #$00ff
        asl
        tax
        lda     f:Cfg9SubDigitPos,x
        tax
        shorta
        jsr     CopyText
        plx
        inx
        cpx     #3
        bne     @lv
        rts

; [ $16aa (the window colour) from the levels: each component
;   round(level * 31 / 7) ]

Cfg9SetColor:
        lda     CFG9_LEVEL+2            ; blue: bits 10-14
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        asl5
        sta     CFG9_T3
        shorta
        lda     CFG9_LEVEL+1            ; green: bits 5-9
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        ora     CFG9_T3
        asl5
        sta     CFG9_T3
        shorta
        lda     CFG9_LEVEL              ; red: bits 0-4
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        ora     CFG9_T3
        sta     $16aa
        shorta
        jmp     UpdateWindowColor_far

; [ the help window: the row's help text ]

Cfg9Help:
        ldy     #.loword(Cfg9HelpWindow)
        jsr     DrawWindow
        lda     CFG9_ROW
        asl2
        jsr     Tax16
        longa
        lda     f:Cfg9HelpTbl,x
        tay
        shorta
        phx
        jsr     DrawPosText
        plx
        longa
        lda     f:Cfg9HelpTbl+2,x
        beq     :+
        tay
        shorta
        jsr     DrawPosText
:       shorta
        rts

; [ the window color levels (R, G, B 0-7) from the color in use ($16aa) ]

Cfg9Levels:
        longa
        lda     $16aa
        and     #$001f
        shorta
        jsr     @lev
        sta     CFG9_LEVEL
        longa
        lda     $16aa
        lsr5
        and     #$001f
        shorta
        jsr     @lev
        sta     CFG9_LEVEL+1
        longa
        lda     $16aa
        xba
        lsr2
        and     #$001f
        shorta
        jsr     @lev
        sta     CFG9_LEVEL+2
        rts
@lev:   jsr     Tax16                   ; the level nearest to component a
        lda     f:Cfg9LevelOf,x
        rts

; [ the values' colours: the one in use white, the others grey; the window
;   color levels ]

Cfg9Colors:
        ldx     #CFG9_A7        ; Wait / Active
        lda     $16be
        jsr     Cfg9Pair
        ldx     #CFG9_A9        ; battle speed
        lda     $16ac
        jsr     Cfg9Six
        ldx     #CFG9_A11       ; battle msg.
        lda     $16ad
        jsr     Cfg9Six
        ldx     #CFG9_A13       ; OFF / ON
        lda     f:DASH9_CFG
        and     #$01
        jsr     Cfg9Pair
        ldx     #CFG9_A15       ; Default / Keep
        lda     $16b7
        and     #$01
        jsr     Cfg9Pair
        ldx     #0                      ; window color: R, G, B levels
@lv:    phx
        lda     CFG9_LEVEL,x
        asl
        jsr     Tax16
        longa
        lda     f:Cfg9DigitTbl,x
        tay
        lda     1,s
        and     #$00ff
        asl
        tax
        lda     f:Cfg9DigitPos,x
        tax
        shorta
        jsr     CopyText
        plx
        inx
        cpx     #3
        bne     @lv
        rts

; [ two values (cells 15-21, 22-28 of the row at attribute x): a = the one
;   in use (0 left, 1 right) ]

Cfg9Pair:
        sta     CFG9_T2
        lda     #7                      ; left: white if a = 0, else grey
        sta     CFG9_T1
        lda     CFG9_T2
        beq     :+
        lda     #$04
:       jsr     Cfg9Run
        lda     #7                      ; right (x is there now): white if 1
        sta     CFG9_T1
        lda     CFG9_T2
        eor     #$01
        beq     :+
        lda     #$04
:       jmp     Cfg9Run

; [ 1-6 (cells 15, 17, ... 25): a = the one in use ]

Cfg9Six:
        sta     CFG9_T2
        stz     CFG9_T3
@n:     lda     #1
        sta     CFG9_T1
        lda     CFG9_T3
        cmp     CFG9_T2
        beq     :+
        lda     #$04
        bra     :++
:       tdc
:       jsr     Cfg9Run
        inx2                            ; (Cfg9Run left x after the cell)
        inc     CFG9_T3
        lda     CFG9_T3
        cmp     #6
        bne     @n
        rts

; [ palette a (0 white, 4 grey) for CFG9_T1 cells from attribute x; x after ]

Cfg9Run:
        sta     CFG9_T0
@c:     lda     a:$0000,x
        and     #$e3
        ora     CFG9_T0
        sta     a:$0000,x
        inx2
        dec     CFG9_T1
        bne     @c
        rts

; ------------------------------------------------------------------------------

Cfg9TitleWindow:
        def_window 1,1,18,2
Cfg9TitleText:
        def_ptxt 3,2,{CONFIG_STR,0}
Cfg9NameWindow:
        def_window 21,1,8,2
Cfg9NameText:
        def_ptxt 23,2,{CONFIG_STR,0}
Cfg9MainWindow:
        def_window 1,5,28,15
Cfg9ColorTitle:
        def_ptxt 3,2,{CFG9_COLOR_STR,0}
Cfg9LessWindow:
        def_window 20,7,8,7
Cfg9HelpWindow:
        def_window 1,22,18,4
Cfg9KeyWindow:
        def_window 21,22,8,4

CFG9_FIXED = 18
CF0:    def_ptxt 3,6,{BATTLE_MODE_STR,0}
CF1:    def_ptxt 3,8,{BATTLE_SPEED_STR,0}
CF2:    def_ptxt 3,10,{BATTLE_MSG_STR,0}
CF3:    def_ptxt 3,12,{CFG9_DASH_STR,0}
CF4:    def_ptxt 3,14,{CURSOR_POS_STR,0}
CF5:    def_ptxt 3,16,{CFG9_COLOR_STR,0}
CF6:    def_ptxt 3,18,{CFG9_BESTIARY_STR,0}
CF7:    def_ptxt 15,6,{CFG9_WAIT_STR,0}
CF8:    def_ptxt 22,6,{CFG9_ACTIVE_STR,0}
CF9:    def_ptxt 15,12,{CFG9_OFF_STR,0}
CF10:   def_ptxt 22,12,{CFG9_ON_STR,0}
CF11:   def_ptxt 15,14,{CFG9_DEFAULT_STR,0}
CF12:   def_ptxt 22,14,{CFG9_KEEP_STR,0}
CF13:   def_ptxt 15,16,{CFG9_R_STR,0}
CF14:   def_ptxt 19,16,{CFG9_G_STR,0}
CF15:   def_ptxt 23,16,{CFG9_B_STR,0}
CF18:   def_ptxt 24,23,{CFG9_CONFIRM_STR,0}
CF19:   def_ptxt 24,25,{CFG9_CANCEL_STR,0}

; the help of each row: two lines (0: none)
CH0A:   def_ptxt 3,23,{CFG9_H0A_STR,0}
CH0B:   def_ptxt 3,25,{CFG9_H0B_STR,0}
CH1A:   def_ptxt 3,23,{CFG9_H1A_STR,0}
CH2A:   def_ptxt 3,23,{CFG9_H2A_STR,0}
CH2B:   def_ptxt 3,25,{CFG9_H2B_STR,0}
CH3A:   def_ptxt 3,23,{CFG9_H3A_STR,0}
CH3B:   def_ptxt 3,25,{CFG9_H3B_STR,0}
CH4A:   def_ptxt 3,23,{CFG9_H4A_STR,0}
CH4B:   def_ptxt 3,25,{CFG9_H4B_STR,0}
CH5A:   def_ptxt 3,23,{CFG9_H5A_STR,0}
CH6A:   def_ptxt 3,23,{CFG9_H6A_STR,0}

; .. of each value
CV0A:  def_ptxt 3,23,{CFG9_V0A_STR,0}
CV0B:  def_ptxt 3,25,{CFG9_V0B_STR,0}
CV1A:  def_ptxt 3,23,{CFG9_V1A_STR,0}
CV1B:  def_ptxt 3,25,{CFG9_V1B_STR,0}
CV2A:  def_ptxt 3,23,{CFG9_V2A_STR,0}
CV2B:  def_ptxt 3,25,{CFG9_V2B_STR,0}
CV3A:  def_ptxt 3,23,{CFG9_V3A_STR,0}
CV3B:  def_ptxt 3,24,{CFG9_V3B_STR,0}
CV3C:  def_ptxt 3,25,{CFG9_V3C_STR,0}
CV4A:  def_ptxt 3,23,{CFG9_V4A_STR,0}
CV4B:  def_ptxt 3,24,{CFG9_V4B_STR,0}
CV4C:  def_ptxt 3,25,{CFG9_V4C_STR,0}
CV5A:  def_ptxt 3,23,{CFG9_V5A_STR,0}
CV5B:  def_ptxt 3,24,{CFG9_V5B_STR,0}
CV5C:  def_ptxt 3,25,{CFG9_V5C_STR,0}
CV6A:  def_ptxt 3,23,{CFG9_V6A_STR,0}
CV6B:  def_ptxt 3,25,{CFG9_V6B_STR,0}
CV7A:  def_ptxt 3,23,{CFG9_V7A_STR,0}
CV7B:  def_ptxt 3,25,{CFG9_V7B_STR,0}
; the rows' names in the window above
CN0:    def_ptxt 3,2,{BATTLE_MODE_STR,0}
CN1:    def_ptxt 3,2,{BATTLE_SPEED_STR,0}
CN2:    def_ptxt 3,2,{BATTLE_MSG_STR,0}
CN3:    def_ptxt 3,2,{CFG9_DASH_STR,0}
CN4:    def_ptxt 3,2,{CURSOR_POS_STR,0}

; the level digits (CopyText: one row) and their places (R, G, B)
CD0:    .byte   $80,0
CD1:    .byte   $81,0
CD2:    .byte   $82,0
CD3:    .byte   $83,0
CD4:    .byte   $84,0
CD5:    .byte   $85,0
CD6:    .byte   $86,0
CD7:    .byte   $87,0

; the Window Color window's labels
CFG9_SUB = 7
CS0:    def_ptxt 4,8,{CFG9_R_STR,0}
CS1:    def_ptxt 4,12,{CFG9_G_STR,0}
CS2:    def_ptxt 4,16,{CFG9_B_STR,0}
CS3:    def_ptxt 22,9,{CFG9_LT_STR,0}
CS4:    def_ptxt 24,9,{CFG9_LESS_STR,0}
CS5:    def_ptxt 22,12,{CFG9_GT_STR,0}
CS6:    def_ptxt 24,12,{CFG9_MORE_STR,0}

; (long-addressed data: in bank $88, bank $01 being full; bank $B6, where
;  it was, is full with the menu labels)
.pushseg
.segment "ex_menu2"
; level (0-7) of each 5-bit component: the nearest of round(L * 31 / 7)
Cfg9LevelOf:
        .byte   0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7
Cfg9CompOf:
        .byte   0,4,9,13,18,22,27,31
Cfg9BarY:
        .byte   72, 104, 136

; OBJ palette 7 in the Window Color window: 1 light edge, 2 dark edge,
; 3 empty, 4 red, 5 green, 6 blue
Cfg9BarPal:
        .word   $0000, $6318, $1084, $0c63, $001f, $03e0, $7c00, $0000
        .word   $0000, $0000, $0000, $0000, $0000, $0000, $0000, $0000

; the bars' tiles (4bpp, drawn for this port): left cap, right cap, empty,
; red, green, blue
Cfg9BarGfx:
        .byte   $00,$00,$7f,$00,$7f,$3f,$7f,$3f,$7f,$3f,$7f,$3f,$00,$7f,$00,$00
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$fe,$00,$fe,$fc,$fe,$fc,$fe,$fc,$fe,$fc,$00,$fe,$00,$00
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$ff,$00,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$00,$ff,$00,$00
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$ff,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$ff,$00,$00
        .byte   $00,$00,$00,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$00,$00,$00,$00
        .byte   $00,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$00,$ff,$00,$00
        .byte   $00,$00,$00,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$00,$00,$00,$00
        .byte   $00,$00,$ff,$00,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$00
        .byte   $00,$00,$00,$00,$ff,$00,$ff,$00,$ff,$00,$ff,$00,$00,$00,$00,$00
.popseg

; (the pointer tables, read long: in bank $88, bank $01 being full; what
;  they point to stays in bank $01, read by DrawPosText / CopyText there)
.pushseg
.segment "ex_menu2"
Cfg9FixedTbl:
        .addr   CF0, CF1, CF2, CF3, CF4, CF5, CF6, CF7, CF8, CF9
        .addr   CF10, CF11, CF12, CF13, CF14, CF15, CF18, CF19
Cfg9HelpTbl:
        .addr   CH0A, CH0B, CH1A, 0, CH2A, CH2B, CH3A, CH3B
        .addr   CH4A, CH4B, CH5A, 0, CH6A, 0
CFG9_WIDE = 4
Cfg9WideTbl:
        .addr   CN1, CV0A, CV5B, CV2B
Cfg9RowTbl:
        .addr   CN0, CN1, CN2, CN3, CN4
Cfg9ValFirst:
        .byte   0, 2, 3, 4, 6
Cfg9ValTbl:
        .addr   0, CV0B, CV0A, 0, CV1B, CV1A, 0, CV2B, CV2A, CV3C, CV3B, CV3A
        .addr   CV4C, CV4B, CV4A, CV5C, CV5B, CV5A, 0, CV6B, CV6A, 0, CV7B, CV7A
Cfg9DigitTbl:
        .addr   CD0, CD1, CD2, CD3, CD4, CD5, CD6, CD7
Cfg9DigitPos:
        .word   bg_pos 16,17, bg_pos 20,17, bg_pos 24,17
Cfg9SubTbl:
        .addr   CS0, CS1, CS2, CS3, CS4, CS5, CS6
Cfg9SubDigitPos:
        .word   bg_pos 6,9, bg_pos 6,13, bg_pos 6,17
.popseg
