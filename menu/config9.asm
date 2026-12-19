; +----------------------------------------------------------------------------+
; | file: menu/config9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate W3: Advance's Config screen                      |
; |                                                                            |
; | Rows as Advance (GBA text 2738-2796): Battle Mode (Wait / Active), Battle |
; | Speed and Battle Msg. (1-6), B Button Dsh. (ON / OFF), Cursor Pos.        |
; | (Default / Keep), Window Color (R, G, B: 0-7), Bestiary. The value in use |
; | is white, the others grey; the row's help is in the window at the bottom; |
; | up / down move (wrapping), left / right change, B leaves. The SNES rows   |
; | Advance does not have (Sound, Controller) are gone; their settings keep   |
; | their values. In place of ConfigMenuSelect (config.asm).                  |
; +----------------------------------------------------------------------------+

CFG9_ROWS       = 7
CFG9_ROW        = $1b48                 ; the cursor's row (as RosterMenu)
CFG9_LEVEL      = $1b49                 ; 3 bytes: window color R, G, B (0-7)
CFG9_COMP       = $1b4c                 ; window color: the component (0-2)

; attribute bytes of bg1 (15, y) (buffer $7e:b600 + y * 64 + x * 2 + 1), on
; the values' main rows 7-15
CFG9_A7         = $b600 + 7 * 64 + 31
CFG9_A9         = $b600 + 9 * 64 + 31
CFG9_A11        = $b600 + 11 * 64 + 31
CFG9_A13        = $b600 + 13 * 64 + 31
CFG9_A15        = $b600 + 15 * 64 + 31

ConfigMenuSelect9:
        jsr     SelectBG1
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
        jsr     Cfg9Levels
        stz     CFG9_ROW
        jsr     Cfg9Help
        jsr     Cfg9Colors
        jsr     TfrBG1Tiles
        jsr     FadeIn
; frame loop
@loop:  lda     CFG9_ROW                ; cursor: x 8, on the row's main row
        asl4
        clc
        adc     #$36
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
        bne     @no_a
        jsr     Cfg9Color               ; Window Color: R, G, B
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
        beq     @loop
        lda     #$01
        jsr     Cfg9Change
        jmp     @loop

; [ change the row's value by a (+1 / -1) ]

Cfg9Change:
        sta     $45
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
        lda     f:DASH9_CFG             ; 3: B Button Dash (bit 0: OFF)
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
@step6: clc                             ; a + $45, kept in 0-5
        adc     $45
        bmi     @lo
        cmp     #6
        bcc     :+
        lda     #5
:       rts
@lo:    tdc
        rts

; [ window color: up / down pick R, G or B, left / right its level (0-7),
;   the windows' colour changing at once; A or B back to the rows ]
; (Advance has a window of its own here, with bars: not yet)

Cfg9Color:
        stz     CFG9_COMP
@loop:  lda     CFG9_COMP               ; cursor: before the letter
        asl2
        clc
        adc     #13                     ; x 13, 17, 21 (cells) * 8
        asl3
        xba
        lda     #$86                    ; y: row 5's main row (17 * 8 - 2)
        xba
        tax
        tdc
        ldy     #$0300
        jsr     DrawCursor
        jsr     TfrSpritesVblank
        jsr     TfrBG1Tiles
        jsr     TfrPal
        jsr     UpdateCtrlMenu
        lda     $01
        and     #JOY_B
        bne     @out
        lda     $00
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
        beq     @loop
        lda     #$01
        jsr     @step
        bra     @loop
@out:   rts
; the component's level + a (0-7), the colour from the levels
@step:  sta     $45
        lda     CFG9_COMP
        jsr     Tax16
        lda     CFG9_LEVEL,x
        clc
        adc     $45
        bmi     @no
        cmp     #8
        bcs     @no
        sta     CFG9_LEVEL,x
        jsr     Cfg9SetColor
        jmp     Cfg9Colors
@no:    rts

; [ $16aa (the window colour) from the levels: each component
;   round(level * 31 / 7) ]

Cfg9SetColor:
        lda     CFG9_LEVEL+2            ; blue: bits 10-14
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        asl5
        sta     $45
        shorta
        lda     CFG9_LEVEL+1            ; green: bits 5-9
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        ora     $45
        asl5
        sta     $45
        shorta
        lda     CFG9_LEVEL              ; red: bits 0-4
        jsr     Tax16
        lda     f:Cfg9CompOf,x
        longa
        and     #$001f
        ora     $45
        sta     $16aa
        shorta
        jmp     UpdateWindowColor_far

Cfg9CompOf:
        .byte   0,4,9,13,18,22,27,31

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
        ldx     #CFG9_A13       ; ON / OFF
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
        sta     $44
        lda     #7                      ; left: white if a = 0, else grey
        sta     $43
        lda     $44
        beq     :+
        lda     #$04
:       jsr     Cfg9Run
        lda     #7                      ; right (x is there now): white if 1
        sta     $43
        lda     $44
        eor     #$01
        beq     :+
        lda     #$04
:       jmp     Cfg9Run

; [ 1-6 (cells 15, 17, ... 25): a = the one in use ]

Cfg9Six:
        sta     $44
        stz     $45
@n:     lda     #1
        sta     $43
        lda     $45
        cmp     $44
        beq     :+
        lda     #$04
        bra     :++
:       tdc
:       jsr     Cfg9Run
        inx2                            ; (Cfg9Run left x after the cell)
        inc     $45
        lda     $45
        cmp     #6
        bne     @n
        rts

; [ palette a (0 white, 4 grey) for $43 cells from attribute x; x after ]

Cfg9Run:
        sta     $42
@c:     lda     a:$0000,x
        and     #$e3
        ora     $42
        sta     a:$0000,x
        inx2
        dec     $43
        bne     @c
        rts

; ------------------------------------------------------------------------------

; level (0-7) of each 5-bit component: the nearest of round(L * 31 / 7)
Cfg9LevelOf:
        .byte   0,0,0,1,1,1,1,2,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,5,6,6,6,6,7,7,7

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
Cfg9HelpWindow:
        def_window 1,22,18,4
Cfg9KeyWindow:
        def_window 21,22,8,4

CFG9_FIXED = 20
Cfg9FixedTbl:
        .addr   CF0, CF1, CF2, CF3, CF4, CF5, CF6, CF7, CF8, CF9
        .addr   CF10, CF11, CF12, CF13, CF14, CF15, CF16, CF17, CF18, CF19
CF0:    def_ptxt 3,6,{BATTLE_MODE_STR,0}
CF1:    def_ptxt 3,8,{BATTLE_SPEED_STR,0}
CF2:    def_ptxt 3,10,{BATTLE_MSG_STR,0}
CF3:    def_ptxt 3,12,{CFG9_DASH_STR,0}
CF4:    def_ptxt 3,14,{CURSOR_POS_STR,0}
CF5:    def_ptxt 3,16,{CFG9_COLOR_STR,0}
CF6:    def_ptxt 3,18,{CFG9_BESTIARY_STR,0}
CF7:    def_ptxt 15,6,{CFG9_WAIT_STR,0}
CF8:    def_ptxt 22,6,{CFG9_ACTIVE_STR,0}
CF9:    def_ptxt 15,12,{CFG9_ON_STR,0}
CF10:   def_ptxt 22,12,{CFG9_OFF_STR,0}
CF11:   def_ptxt 15,14,{CFG9_DEFAULT_STR,0}
CF12:   def_ptxt 22,14,{CFG9_KEEP_STR,0}
CF13:   def_ptxt 15,16,{CFG9_R_STR,0}
CF14:   def_ptxt 19,16,{CFG9_G_STR,0}
CF15:   def_ptxt 23,16,{CFG9_B_STR,0}
CF16:   def_ptxt 22,23,{CFG9_KEY_A_STR,0}
CF17:   def_ptxt 22,25,{CFG9_KEY_B_STR,0}
CF18:   def_ptxt 24,23,{CFG9_CONFIRM_STR,0}
CF19:   def_ptxt 24,25,{CFG9_CANCEL_STR,0}

; the help of each row: two lines (0: none)
Cfg9HelpTbl:
        .addr   CH0A, CH0B, CH1A, 0, CH2A, CH2B, CH3A, CH3B
        .addr   CH4A, CH4B, CH5A, 0, CH6A, 0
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

; the level digits (CopyText: one row) and their places (R, G, B)
Cfg9DigitTbl:
        .addr   CD0, CD1, CD2, CD3, CD4, CD5, CD6, CD7
CD0:    .byte   $80,0
CD1:    .byte   $81,0
CD2:    .byte   $82,0
CD3:    .byte   $83,0
CD4:    .byte   $84,0
CD5:    .byte   $85,0
CD6:    .byte   $86,0
CD7:    .byte   $87,0
Cfg9DigitPos:
        .word   bg_pos 16,17, bg_pos 20,17, bg_pos 24,17
