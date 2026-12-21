; +----------------------------------------------------------------------------+
; | file: menu/status9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate W3 L5: Advance's Status screen                   |
; |                                                                            |
; | On top the character: portrait, name, class, good hand, level, HP, MP,    |
; | EXP and what the next level needs (0 at level 99). Below, two pages (A    |
; | switches): the abilities and battle values, the equipment. L / R: the     |
; | other characters, on the same page; B: the main menu. No ailment icons,   |
; | as on Advance (the portrait shows toad, mini, pig, stone, KO).            |
; | In place of status.asm's StatusMenuMain; helpers from equip9.asm.         |
; | docs/w3_extras_menus_plan.md L5.                                          |
; +----------------------------------------------------------------------------+

S9_PAGE         = $1b91                 ; 0 abilities, 1 equipment (E9_BAR's
                                        ; place: not in use here)

.pushseg
.segment "ex_menu2"

.a8
.i16
StatusMenu9:
        jsr     S9Run
        rtl

S9Run:
        stz     S9_PAGE
        jsr01   SavePal1
@show:  jsr     S9Show
@loop:  jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        beq     :+
        lda     S9_PAGE
        eor     #1
        sta     S9_PAGE
        bra     @show
:       jsr     E9Step
        bcs     @show
        lda     $01
        and     #JOY_B
        beq     @loop
        jsr01   RestorePal1
        jmp     I9Leave

S9Show:
        jsr     E9Char
        jsr     S9Draw
        jsr     I9Off
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        lda     #$30
        sta     $c1
        lda     $e8
        jsr01   CalcPortraitPos
        ldy     #$1018                  ; x 24, y 16
        lda     $60
        jsr01   DrawPortrait
        jsr     E9Char                  ; ($60: the record again)
        lda     #$11                    ; BG1, sprites
        jmp     I9On

S9Draw:
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        ldy     #.loword(S9TopWindow)
        jsr01   DrawWindow
        ldy     #.loword(S9TitleWindow)
        jsr01   DrawWindow
        ldy     #.loword(S9PageWindow)
        jsr01   DrawWindow
        jsr     E9DrawLR                ; (first: B9Button's tiles)
        lda     #26
        sta     B9_LINE
        lda     #21
        ldy     #.loword(B9L_A)
        jsr     B9Button
        ldx     #0
        jsr     S9Labels
        lda     ($60)                   ; name, class
        ldy     #bg_pos 8,1
        jsr01   DrawCharName
        ldy     #$0001
        lda     ($60),y
        ldy     #bg_pos 14,1
        jsr01   DrawClassName
        jsr     E9Handed                ; the good hand
        ldx     #bg_pos 8,4
        jsr     E9Str
        ldy     #$0002                  ; the level
        lda     ($60),y
        ldx     #bg_pos 5,7
        jsr     S9Num3
        ldx     #0                      ; HP, MP: now and most
@hp:    longa
        phx
        lda     f:S9Hp,x
        tay
        lda     ($60),y
        pha
        lda     f:S9Hp+2,x
        sta     E9_X
        pla
        jsl     B9W_Dec4                ; ($5a, $5b, $5d, $5e)
        ldx     E9_X
        shorta
        lda     $5a
        sta     $b600,x
        lda     $5b
        sta     $b602,x
        lda     $5d
        sta     $b604,x
        lda     $5e
        sta     $b606,x
        plx
        inx4
        cpx     #16
        bne     @hp
        lda     #$c7                    ; "/"
        sta     $b600 + bg_pos 9,9
        sta     $b600 + bg_pos 9,11
        ldy     #$0037                  ; EXP
        longa
        lda     ($60),y
        tax
        shorta
        iny2
        lda     ($60),y
        ldy     #bg_pos 29,9
        jsr     S9Num7
        jsr01   StatusNext              ; for the next level: $45-$47
        ldx     $45
        lda     $47
        ldy     #bg_pos 29,11
        jsr     S9Num7
        lda     S9_PAGE
        bne     @equip
; the abilities and battle values
        ldx     #S9Page1 - S9Texts
        jsr     S9Labels
        ldx     #0
@v:     lda     f:S9Values,x
        cmp     #$ff
        beq     @pct
        phx
        jsr     E9Y
        lda     ($60),y
        pha
        longa
        lda     f:S9Values+1,x
        tax
        shorta
        pla
        jsr     S9Num3
        plx
        inx3
        bra     @v
@pct:   lda     #$c6                    ; "%"
        sta     $b600 + bg_pos 29,16
        sta     $b600 + bg_pos 29,20
        sta     $b600 + bg_pos 29,24
        rts
; the equipment
@equip: ldx     #S9Page2 - S9Texts
        jsr     S9Labels
        stz     E9_ROW
@s:     jsr     E9Worn
        longa                           ; line 16 + 2 * slot
        lda     E9_ROW
        and     #$00ff
        asl_n   7
        clc
        adc     #bg_pos 16,16
        sta     E9_X
        shorta
        jsr     E9Item
        lda     E9_ROW
        cmp     #2
        bcs     @n
        lda     f:E9_W+1                ; arrows: how many
        and     #$7f
        cmp     #2
        bcc     @n
        jsr     E9Qty
@n:     inc     E9_ROW
        lda     E9_ROW
        cmp     #5
        bne     @s
        rts

; [ the texts from S9Texts + x, to $ffff ]

S9Labels:
        longa
        lda     f:S9Texts,x
        bmi     @x
        phx
        pha
        lda     f:S9Texts+2,x
        tay
        plx
        shorta
        jsr     E9Str
        plx
        inx4
        bra     S9Labels
@x:     shorta
        rts

; [ a (0-255) at x (bg_pos), three digits ]

S9Num3:
        stx     E9_X
        jmp     E9Num

; [ a:x, seven digits, the last at y (bg_pos) ]

S9Num7:
        phy
        jsl     B9W_Dec7                ; ones first, at $0163
        shorta
        ply
        ldx     #0
@d:     lda     $0163,x
        sta     $b600,y
        dey2
        inx
        cpx     #7
        bne     @d
        rts

; record offset, place (three digits)
S9Values:
        .byte   $14
        .word   bg_pos 11,16            ; Strength ... Spirit
        .byte   $15
        .word   bg_pos 11,18
        .byte   $16
        .word   bg_pos 11,20
        .byte   $17
        .word   bg_pos 11,22
        .byte   $18
        .word   bg_pos 11,24
        .byte   $1b                     ; Attack: times, power
        .word   bg_pos 23,14
        .byte   $1d
        .word   bg_pos 27,14
        .byte   $1c                     ; Precision
        .word   bg_pos 26,16
        .byte   $28                     ; Defense
        .word   bg_pos 23,18
        .byte   $2a
        .word   bg_pos 27,18
        .byte   $29                     ; Evasion
        .word   bg_pos 26,20
        .byte   $22                     ; Magic Defense
        .word   bg_pos 23,22
        .byte   $24
        .word   bg_pos 27,22
        .byte   $23                     ; Magic Evasion
        .word   bg_pos 26,24
        .byte   $ff

S9Hp:   .word   $0007, bg_pos 5,9, $0009, bg_pos 10,9
        .word   $000b, bg_pos 5,11, $000d, bg_pos 10,11

S9Texts:
        .word   bg_pos 23,2, .loword(S9SStatus)
        .word   bg_pos 22,26, .loword(S9SSwitch)
        .word   bg_pos 3,7, .loword(S9SLv)
        .word   bg_pos 3,9, .loword(S9SHp)
        .word   bg_pos 3,11, .loword(S9SMp)
        .word   bg_pos 15,9, .loword(S9SExp)
        .word   bg_pos 15,11, .loword(S9SNext)
        .word   $ffff
S9Page1:
        .word   bg_pos 3,14, .loword(S9SAbility)
        .word   bg_pos 4,16, .loword(S9SStr)
        .word   bg_pos 4,18, .loword(S9SAgi)
        .word   bg_pos 4,20, .loword(S9SSta)
        .word   bg_pos 4,22, .loword(S9SInt)
        .word   bg_pos 4,24, .loword(S9SSpi)
        .word   bg_pos 15,14, .loword(S9SAtk)
        .word   bg_pos 15,16, .loword(S9SPre)
        .word   bg_pos 15,18, .loword(S9SDef)
        .word   bg_pos 15,20, .loword(S9SEva)
        .word   bg_pos 15,22, .loword(S9SMde)
        .word   bg_pos 15,24, .loword(S9SMev)
        .word   $ffff
S9Page2:
        .word   bg_pos 3,14, .loword(E9SEquip)
        .word   bg_pos 8,16, .loword(E9SRHand)
        .word   bg_pos 8,18, .loword(E9SLHand)
        .word   bg_pos 8,20, .loword(E9SHead)
        .word   bg_pos 8,22, .loword(E9SBody)
        .word   bg_pos 8,24, .loword(E9SArms)
        .word   $ffff

S9SStatus:      .byte   S9_STATUS_STR,0
S9SSwitch:      .byte   S9_SWITCH_STR,0
S9SLv:          .byte   MAIN_LV_STR,0
S9SHp:          .byte   HP_STR,0
S9SMp:          .byte   MP_STR,0
S9SExp:         .byte   S9_EXP_STR,0
S9SNext:        .byte   S9_NEXT_STR,0
S9SAbility:     .byte   S9_ABILITY_STR,0
S9SStr:         .byte   S9_STR_STR,0
S9SAgi:         .byte   S9_AGI_STR,0
S9SSta:         .byte   S9_STA_STR,0
S9SInt:         .byte   S9_INT_STR,0
S9SSpi:         .byte   S9_SPI_STR,0
S9SAtk:         .byte   S9_ATK_STR,0
S9SPre:         .byte   S9_PRE_STR,0
S9SDef:         .byte   S9_DEF_STR,0
S9SEva:         .byte   S9_EVA_STR,0
S9SMde:         .byte   S9_MDE_STR,0
S9SMev:         .byte   S9_MEV_STR,0
.popseg

; bank $01: the windows
S9TopWindow:    def_window 1,0,28,11
S9TitleWindow:  def_window 20,0,9,3
S9PageWindow:   def_window 1,13,28,13
