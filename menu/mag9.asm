; +----------------------------------------------------------------------------+
; | file: menu/mag9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate W3 L7: Advance's Magic screen                    |
; |                                                                            |
; | The kinds of magic, the character (L / R: the others), the spells in      |
; | three columns, what the one at the cursor does and its MP. A picks a      |
; | spell; A on it again uses it, on another changes their places. On whom:    |
; | the party as in the main menu; left everyone, right one; the spell can be |
; | cast again and again. One that would change nothing costs nothing. The    |
; | effects are the SNES's (magic.asm). docs/w3_extras_menus_plan.md L7.       |
; +----------------------------------------------------------------------------+

; the SNES menu's: $1b7e-80 the lists (or $ff), $1b81 kind, $1b83 row, $1b84
; column, $1b85-86 the pick's, $1b88 1: picked, $1b8a target, $1b8b-8f who,
; $1b89 spell, $1b93 its MP, $1bbb $ff: everyone, $1a86 the caster's status
MG_LIST         = $1b55                 ; 0 the kinds, 1 the spells
MG_TOP          = $1b56                 ; first row shown (0-2)
MG_NONE         = $1b57                 ; 1: no magic
MG_K            = $1b58                 ; scratch: 2
MG_Y            = $1b5a                 ; scratch: 2
MG_COST         = $1b5c                 ; the MP of the spell at the cursor ($1b93,
                                        ; the SNES's, is also E9_DIRTY)
MG_ROWS         = 6
MG_SAVE         = $7fae98               ; 5 x 6: status and HP before a spell
MG_MP           = $7faeb6               ; 2: the caster's MP before it

.pushseg
.segment "ex_menu2"

.a8
.i16
MagicMenu9:
        jsr     MgRun
        rtl

MgRun:
        jsr01   SavePal1
        stz     MG_LIST
        stz     SH_FAT
        jsr     MgLoad
@show:  jsr     MgShow
@loop:  jsr     MgFrame
        lda     MG_LIST
        beq     @kinds
        jsr     MgList
        bra     @loop
@kinds: lda     $00
        and     #JOY_L|JOY_R
        beq     :+
        jsr     MgStore
        jsr     E9Step
        jsr     MgLoad
        bra     @show
:       jsr     MgKinds
        lda     $01
        and     #JOY_B
        beq     @loop
        jsr     MgStore
        jsr01   RestorePal1
        jmp     I9Leave

MgStore:
        lda     MG_NONE                 ; (a character without: nothing to keep)
        bne     :+
        jsl     SaveMagicCursorPos
:       rts

; [ character $e8: its lists, its cursor ]

MgLoad:
        lda     $e8
        jsr01   GetCharPtr
        stx     $60
        jsl     LoadMagicCursorPos
        stz     $1b87
        stz     $1b88
        stz     MG_NONE
        stz     MG_TOP
        ldy     #$0003
        lda     ($60),y
        sta     $1a86
        ldy     #$0001
        lda     ($60),y
        and     #$0f
        sta     E9_TMP
        asl
        adc     E9_TMP
        longa
        and     #$00ff
        tax
        lda     f:SpellListTbl,x
        sta     $1b7e
        shorta
        lda     f:SpellListTbl+2,x
        sta     $1b80
        and     $1b7e
        and     $1b7f
        bmi     @none                   ; ($ff in all three)
        lda     $1a86
        and     #$c4                    ; KO, stone, silenced
        beq     @kind
@none:  lda     #1
        sta     MG_NONE
        rts
@kind:  lda     $1b81                   ; a kind it has
        cmp     #3
        bcc     :+
        stz     $1b81
:       jsr     MgKind
        bpl     :+
        inc     $1b81
        bra     @kind
:       lda     $1b83
        cmp     #8
        bcc     :+
        stz     $1b83
:       lda     $1b84
        cmp     #3
        bcc     MgFollow
        stz     $1b84
        ; fall through

; [ MG_TOP: the cursor's row in view; carry set: scrolled ]

MgFollow:
        lda     $1b83
        cmp     MG_TOP
        bcc     @set
        sbc     #MG_ROWS - 1            ; (c set)
        bcc     @no
        cmp     MG_TOP
        beq     @no
        bcs     @set
@no:    clc
        rts
@set:   sta     MG_TOP
        sec
        rts

; a = the list of kind $1b81 ($ff: none)
MgKind: lda     $1b81
        longa
        and     #$00ff
        tax
        shorta
        lda     $1b7e,x
        rts

; [ the spell at row a, column $1b84: a, and its place y ($1560,y) ]

MgAt:   sta     E9_TMP
        asl
        adc     E9_TMP
        adc     $1b84
MgPlace:
        jsr01   _01b3d2
        longa
        tay
        shorta
        lda     $1560,y
        rts

; ------------------------------------------------------------------------------

; [ the page ]

MgShow:
        ldx     $1b85                   ; the pick and the target: the buttons'
        phx                             ; drawing (bestiary9.asm) uses their
        ldx     $1b87                   ; place
        phx
        ldx     $1b89
        phx
        jsr     MgDraw
        plx
        stx     $1b89
        plx
        stx     $1b87
        plx
        stx     $1b85
        jsr     I9Off
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        jsr     I9Arrows
        stz     E9_DIRTY
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        lda     #$30
        sta     $c1
        lda     $e8
        jsr01   CalcPortraitPos
        ldy     #$0868                  ; x 104, y 8
        lda     $60
        jsr01   DrawPortrait
        lda     $e8
        jsr01   GetCharPtr
        stx     $60
        jsr     MgSprites
        lda     #$13
        jmp     I9On

MgDraw:
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        ldy     #.loword(MgKindWindow)
        jsr01   DrawWindow
        ldy     #.loword(MgCharWindow)
        jsr01   DrawWindow
        ldy     #.loword(MgListWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShDescWindow)
        jsr01   DrawWindow
        jsr     E9DrawLR
        ldx     #MgTexts - S9Texts
        jsr     S9Labels
        lda     ($60)                   ; name, class
        ldy     #bg_pos 18,1
        jsr01   DrawCharName
        ldy     #$0001
        lda     ($60),y
        ldy     #bg_pos 23,1
        jsr01   DrawClassName
        jsr01   SelectBG1
        ldy     #$0002
        lda     ($60),y
        ldx     #bg_pos 20,4
        jsr     S9Num3
        ldx     #0
@n:     phx
        longa
        lda     f:MgNumbers,x
        tay
        lda     f:MgNumbers+2,x
        tax
        shorta
        jsr     MgNum4
        plx
        inx4
        cpx     #16
        bne     @n
        lda     #$c7                    ; "/"
        sta     $b600 + bg_pos 24,5
        sta     $b600 + bg_pos 24,6
        lda     MG_NONE
        beq     :+
        ldx     #MgTNone - S9Texts
        jmp     S9Labels
:       stz     MG_K                    ; the kinds
@k:     lda     MG_K
        longa
        and     #$00ff
        tax
        shorta
        lda     $1b7e,x
        bmi     @kn
        lda     ($60)
        and     #$1f
        cmp     #$12                    ; (Edge's second: ninjutsu)
        bne     :+
        ldx     #3
:       longa
        txa
        asl
        tax
        lda     f:MgKindTexts,x
        pha
        lda     MG_K
        and     #$00ff
        asl_n   7
        clc
        adc     #bg_pos 3,2
        tax
        ply
        shorta
        jsr     E9Str
@kn:    inc     MG_K
        lda     MG_K
        cmp     #3
        bne     @k
        jsr     MgRows
        jmp     MgInfo

; four digits of the record's word y at x (bg_pos)
MgNum4: stx     E9_X
        longa
        lda     ($60),y
        jsl     B9W_Dec4
        shorta
        ldx     E9_X
        lda     $5a
        sta     $b600,x
        lda     $5b
        sta     $b602,x
        lda     $5d
        sta     $b604,x
        lda     $5e
        sta     $b606,x
        rts

; [ the six rows of spells (grey: not to be used here) ]

MgRows:
        jsr     MgClear
        lda     $1b84
        pha
        stz     MG_K
@r:     stz     $1b84
@c:     lda     MG_K
        clc
        adc     MG_TOP
        jsr     MgAt
        beq     @n
        sta     $1b89
        pha
        lda     MG_K                    ; line 10 + 2 * row, less one
        longa
        and     #$00ff
        asl_n   7
        clc
        adc     #bg_pos 4,9
        sta     MG_Y
        lda     $1b84                   ; column 4 + 9 * column
        and     #$00ff
        sta     E9_TMP
        asl_n   3
        adc     E9_TMP
        asl
        adc     MG_Y
        tax
        shorta
        pla
        phx
        ldy     E9_DIRTY
        phy
        jsr01   DrawMagicName
        ply
        sty     E9_DIRTY
        plx
        jsr     MgHere                  ; Teleport, Sight, Warp: grey where
        bcs     @n                      ; they cannot be used
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        lda     #6
        sta     B9_TCNT
        lda     #$04
        jsr     B9Tint
@n:     inc     $1b84
        lda     $1b84
        cmp     #3
        beq     :+
        jmp     @c
:       inc     MG_K
        lda     MG_K
        cmp     #MG_ROWS
        beq     :+
        jmp     @r
:
        pla
        sta     $1b84
        lda     #1
        tsb     E9_DIRTY
        rts

; carry clear: spell $1b89 leads somewhere and the field does not allow it
MgHere: lda     $1b89
        ldy     #$1000
        cmp     #$1b
        beq     :+
        ldy     #$2000
        cmp     #$16
        beq     :+
        ldy     #$4000
        cmp     #$17
        beq     :+
        sec
        rts
:       longa
        tya
        shorta
        xba
        and     $1a04
        cmp     #1
        rts

MgClear:
        jsr01   SelectBG1
        ldx     #bg_pos 2,9
@r:     lda     #28
        jsr     E9Blank
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        cpx     #bg_pos 2,22
        bne     @r
        rts

; [ what the spell at the cursor does, its MP (in the list only) ]

MgInfo:
        lda     E9_DIRTY
        pha
        jsr01   SelectClearBG2
        lda     MG_LIST
        beq     @x
        lda     $1b83
        jsr     MgAt
        beq     @x
        sta     $1b89
        jsr01   _01b43c                 ; -> $1b93
        lda     $1b93
        sta     MG_COST
        lda     $1b89
        longa
        and     #$00ff
        sta     E9_TMP
        asl
        adc     E9_TMP
        tax
        lda     f:MagDesc9,x
        tay
        shorta
        lda     f:MagDesc9+2,x
        ldx     #bg_pos 3,24
        jsr     I9Lines
        ldy     #.loword(MgSUse)
        ldx     #bg_pos 21,26
        jsr     I9Str
        lda     MG_COST
        jsr01   HexToDec2
        sta     $a600 + bg_pos 28,26
        xba
        sta     $a600 + bg_pos 29,26
@x:     pla
        ora     #2
        sta     E9_DIRTY
        rts

; ------------------------------------------------------------------------------

; [ one frame ]

MgFrame:
        inc     SH_T
        jsr     MgSprites
        jsr01   TfrSpritesVblank
        lsr     E9_DIRTY
        bcc     :+
        jsr     E9SendBG1
:       lsr     E9_DIRTY
        bcc     :+
        jsr01   TfrBG2Tiles
:       stz     E9_DIRTY
        jsr01   UpdateCtrlMenu
        rts

; [ hands and arrows (the portrait's sprites stay) ]

MgSprites:
        lda     #$30
        sta     $3f
        ldy     #$0300
        jsr01   HideCursor
        ldy     #$0304
        jsr01   HideCursor
        ldy     #$0310
        jsr01   HideCursor
        lda     #$f0
        sta     $0481
        sta     $0485
        lda     MG_NONE
        beq     :+
        rts
:       lda     $1b81                   ; at the kind: lines 2, 4, 6
        inc
        asl4
        dec                             ; (level with the letters' top, as on Advance)
        xba
        lda     #8
        tax
        ldy     #$0300
        lda     MG_LIST
        beq     :+
        ldy     #$0304
        jsr     ShBlink
        beq     @list
:       jsr01   DrawCursor
@list:  lda     MG_LIST
        beq     @x
        lda     $1b83
        ldy     $1b84
        ldx     #$0300
        jsr     @at
        lda     $1b88                   ; the pick's, 4 pixels right, blinks
        beq     :+
        jsr     ShBlink
        beq     :+
        lda     $1b85
        ldy     $1b86
        ldx     #$0310
        jsr     @at
        lda     $0310
        clc
        adc     #4
        sta     $0310
:       lda     MG_TOP
        beq     :+
        lda     #60
        ldx     #$b100
        ldy     #$0480
        jsr     @arrow
:       lda     MG_TOP
        cmp     #8 - MG_ROWS
        beq     @x
        lda     #176
        ldx     #$3100
        ldy     #$0484
@arrow: jsr     ShArrow
        lda     #124
        sta     a:$0000,y
@x:     rts
; a hand (sprite x) at row a, column y (its low byte)
@at:    phx
        sec
        sbc     MG_TOP
        cmp     #MG_ROWS                ; (out of view)
        bcs     @out
        asl4
        clc
        adc     #79
        xba
        phy
        lda     1,s
        ply
        and     #$03
        sta     E9_TMP                  ; 16 + 72 * column
        asl3
        adc     E9_TMP
        asl3
        adc     #16
        tax
        ply
        jsr01   DrawCursor
        rts
@out:   plx
        rts

; ------------------------------------------------------------------------------

; [ the kinds ]

MgKinds:
        lda     MG_NONE
        beq     :+
        rts
:       lda     $01
        and     #JOY_UP
        beq     @d
:       lda     $1b81
        dec
        bpl     :+
        lda     #2
:       sta     $1b81
        jsr     MgKind
        bmi     :--
        jsr     MgRows
@d:     lda     $01
        and     #JOY_DOWN
        beq     @a
:       lda     $1b81
        inc
        cmp     #3
        bcc     :+
        lda     #0
:       sta     $1b81
        jsr     MgKind
        bmi     :--
        jsr     MgRows
@a:     lda     $00
        and     #JOY_A
        beq     @x
        inc     MG_LIST
        stz     $1b88
        jmp     MgInfo
@x:     rts

; [ the spells ]

MgList:
        lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     $1b84
        dec
        bpl     @col
        lda     #2
        bra     @col
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     $1b84
        inc
        cmp     #3
        bcc     @col
        lda     #0
@col:   sta     $1b84
        bra     @moved
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     $1b83
        beq     :+
        dec     $1b83
        bra     @moved
:       lda     $01
        and     #JOY_DOWN
        beq     @a
        lda     $1b83
        cmp     #7
        beq     @a
        inc     $1b83
@moved: jsr     MgFollow
        bcc     :+
        jsr     MgRows
:       jmp     MgInfo
@a:     lda     $00
        and     #JOY_A
        beq     @b
        lda     $1b88
        bne     @two
        inc     $1b88                   ; pick it
        lda     $1b83
        sta     $1b85
        lda     $1b84
        sta     $1b86
        rts
@two:   stz     $1b88
        lda     $1b83
        cmp     $1b85
        bne     @swap
        lda     $1b84
        cmp     $1b86
        bne     @swap
        jmp     MgUse
@swap:  lda     $1b83                   ; they change places
        jsr     MgAt
        phy
        lda     $1b85
        sta     E9_TMP
        asl
        adc     E9_TMP
        adc     $1b86
        jsr     MgPlace
        tyx
        ply
        lda     $1560,x
        pha
        lda     $1560,y
        sta     $1560,x
        pla
        sta     $1560,y
        jsr     MgRows
        jmp     MgInfo
@b:     lda     $01
        and     #JOY_B
        beq     @x
        lda     $1b88                   ; first the pick
        beq     :+
        stz     $1b88
        rts
:       stz     MG_LIST
        jmp     MgInfo
@x:     rts

; ------------------------------------------------------------------------------

; [ use the spell at the cursor ]

MgUse:
        lda     $1b83
        jsr     MgAt
        sta     $1b89
        jsr     MgCan
        bcs     :+
MgNo:   jsr01   ErrorSfx
        rts
:       lda     $1b89
        cmp     #$16                    ; Teleport, Sight, Warp: out of the
        beq     @exit                   ; menu at once if they can be used
        cmp     #$17
        beq     @sight
        cmp     #$1b
        beq     @warp
        jsr     MgTarget
        jsr     MgPtr
        ldy     #$0003
        lda     ($60),y
        sta     $1a86
        jmp     MgShow
@exit:  jsr01   MagicEffect_16
        rts
@sight: jsr01   MagicEffect_17
        rts
@warp:  jsr01   MagicEffect_1b
        rts

; $60 = the caster's record (the portraits' drawing uses it)
MgPtr:  lda     $e8
        jsr01   GetCharPtr
        stx     $60
        rts

; [ carry set: the caster can use spell $1b89 here ]

MgCan:
        jsr     MgPtr
        lda     $1b89
        cmp     #$0e
        bcc     @no
        cmp     #$1c
        bcs     @no
        jsr01   _01b43c                 ; -> $1b93
        ldy     #$0003
        lda     ($60),y
        and     #$c4
        bne     @no
        lda     ($60),y
        and     #$28
        beq     @mp
        lda     $1b89
        cmp     #$12                    ; Esuna: always
        beq     @mp
        lda     ($60),y                 ; a toad: Toad only
        and     #$20
        beq     :+
        lda     $1b89
        cmp     #$19
        bne     @no
        bra     @mp
:       lda     $1b89                   ; mini: Mini, as the SNES's list ($1a
        cmp     #$1a                    ; is Pig there: status bit 3 is pig)
        bne     @no
@mp:    lda     $1b93
        longa
        and     #$00ff
        sta     E9_TMP
        ldy     #$000b
        lda     ($60),y
        cmp     E9_TMP
        shorta
        rts                             ; (carry: enough MP)
@no:    clc
        rts

; [ on whom ]

MgTarget:
        jsr     MgDrawTarget
        jsr     MgTFirst
        stz     $1bbb
@loop:  jsr     MgTSprites
        inc     SH_T
        jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $1bbb
        bne     @ud
        lda     $01
        and     #JOY_UP
        beq     :+
        jsr     MgTPrev
:       lda     $01
        and     #JOY_DOWN
        beq     @ud
        jsr     MgTNext
@ud:    lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     $1b89                   ; everyone, if the spell can
        sec
        sbc     #$0e
        longa
        and     #$00ff
        tax
        shorta
        lda     f:MagicMultiTarget,x
        beq     :+
        lda     #$ff
        sta     $1bbb
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        stz     $1bbb
:       lda     $00
        and     #JOY_A
        beq     :+
        jsr     MgCast
        bra     @loop
:       lda     $01
        and     #JOY_B
        beq     @loop
        rts

; the target: the last one, if there still is one there
MgTFirst:
        lda     $1b8a
        cmp     #5
        bcc     :+
        stz     $1b8a
:       jsr     MgTThere
        bne     MgTx
MgTNext:
        lda     $1b8a
        inc
        cmp     #5
        bcc     :+
        lda     #0
:       sta     $1b8a
        jsr     MgTThere
        beq     MgTNext
MgTx:   rts
MgTPrev:
        lda     $1b8a
        dec
        bpl     :+
        lda     #4
:       sta     $1b8a
        jsr     MgTThere
        beq     MgTPrev
        rts
; zero clear: someone at $1b8a (a place on the screen)
MgTThere:
        lda     $1b8a
MgTWho: longa
        and     #$00ff
        tax
        shorta
        lda     f:CharOrderTbl,x
        jsr01   GetCharID
        rts

; the hands: one, or everyone's blinking
MgTSprites:
        lda     #$30
        sta     $3f
        lda     #4
        sta     MG_K
@h:     lda     MG_K                    ; sprite $300 + 4 k
        asl2
        sta     E9_TMP
        lda     #$03
        sta     E9_TMP+1
        ldy     E9_TMP
        phy
        jsr01   HideCursor
        lda     MG_K
        jsr     MgTWho
        beq     @n
        lda     $1bbb
        beq     @one
        jsr     ShBlink
        beq     @n
        bra     @draw
@one:   lda     MG_K
        cmp     $1b8a
        bne     @n
@draw:  lda     MG_K                    ; y = 24 + 40 k
        asl3
        sta     E9_TMP
        asl2
        adc     E9_TMP
        adc     #24
        xba
        lda     #2
        tax
        ply
        phy
        jsr01   DrawCursor
@n:     ply
        dec     MG_K
        bpl     @h
        rts

; [ the page: the party (BG3), the spell and the keys (BG2) ]

MgDrawTarget:
        jsr01   DrawAllCharBlocks
        jsr01   SelectClearBG2
        ldy     #.loword(I9TWin1)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin2)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin3)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin4)
        jsr01   DrawWindow
        jsr     I9TButtons
        ldx     #0
@t:     longa
        lda     f:MgTTexts,x
        bmi     @te
        phx
        pha
        lda     f:MgTTexts+2,x
        tay
        plx
        shorta
        jsr     I9Str
        plx
        inx4
        bra     @t
@te:    shorta
        ldx     #bg_pos 22,4            ; the spell, over it the caster
        lda     $1b89
        jsr01   DrawMagicName
        jsr     MgPtr
        lda     ($60)
        and     #$3f
        dec
        longa
        and     #$00ff
        tax
        lda     f:CharNameTbl,x
        and     #$00ff
        asl
        sta     E9_TMP
        asl
        adc     E9_TMP
        tay
        shorta
        lda     #$02                    ; ("$02 8", its letters, $00)
        sta     f:ML9_LINE
        lda     #8
        sta     f:ML9_LINE+1
        ldx     #0
:       lda     a:$1500,y
        cmp     #$ff
        beq     :+
        sta     f:ML9_LINE+2,x
        iny
        inx
        cpx     #6
        bne     :-
:       lda     #0
        sta     f:ML9_LINE+2,x
        ldx     #bg_pos 22,4
        ldy     #.loword(ML9_LINE)
        lda     #^ML9_LINE
        jsr     B9RowFar
        lda     $1b89
        sec
        sbc     #$0e
        longa
        and     #$00ff
        asl
        tax
        lda     f:MagDescT9,x
        tay
        shorta
        ldx     #bg_pos 22,9
        lda     #^MagDescT9
        jsr     I9Lines
        lda     MG_COST
        jsr01   HexToDec2
        sta     $a600 + bg_pos 28,20
        xba
        sta     $a600 + bg_pos 29,20
        jsr     I9Off
        jsr01   TfrBG3Tiles
        jsr01   TfrBG2Tiles
        jsr01   ResetBGScroll
        lda     #$16                    ; BG2, BG3, sprites
        jmp     I9Party

; [ cast it ]

MgCast:
        jsr     MgCan
        bcs     :+
        jmp     MgNo
:       ldx     #4                      ; on whom
:       lda     $1bbb
        bne     @all
        txa
        cmp     $1b8a
        bne     @off
        lda     #$ff
        bra     @set
@all:   phx
        txa
        jsr     MgTWho
        plx
        cmp     #0
        beq     @off
        lda     #$ff
        bra     @set
@off:   lda     #0
@set:   sta     $1b8b,x
        dex
        bpl     :-
        jsr     MgSnap                  ; status and HP before
        longa
        ldy     #$000b
        lda     ($60),y
        sta     f:MG_MP
        sec
        sbc     E9_TMP                  ; (its MP: MgCan)
        sta     ($60),y
        shorta
        lda     $1b89
        sec
        sbc     #$0e
        ldx     #.loword(MagicEffectTbl)
        jsr01   ExecJumpTbl
        jsr     MgSame
        bne     @done
        jsr     MgPtr
        longa                           ; nothing changed: the MP back
        lda     f:MG_MP
        ldy     #$000b
        sta     ($60),y
        shorta
        jmp     MgNo
@done:  lda     $1b89
        sec
        sbc     #$0e
        jsl     PlayMagicSfx
        lda     $1b89                   ; portraits: status spells
        cmp     #$12
        bcc     :+
        jsr01   LoadPortraits
:       jsr01   DrawAllCharBlocks
        jsr01   TfrBG3TilesVblank
        rts

; the party's status ($3-$6) and HP kept
MgSnap:
        longa
        ldx     #0
        ldy     #0
@c:     lda     a:$1003,y
        sta     f:MG_SAVE,x
        lda     a:$1005,y
        sta     f:MG_SAVE+2,x
        lda     a:$1007,y
        sta     f:MG_SAVE+4,x
        txa
        clc
        adc     #6
        tax
        tya
        clc
        adc     #64
        tay
        cpx     #30
        bne     @c
        lda     $1b93                   ; the cost again (E9_TMP)
        and     #$00ff
        sta     E9_TMP
        shorta
        rts

; [ a cure on everybody: each one's share ] (magic.asm CureEffect) $57: all of it ->
;   A, 16 bits. Among those neither down nor stone, as on Advance (0x80573ec); the
;   SNES gave a quarter to each, few or many.
CureShare9:
        stz     $54
        stz     $55
        lda     #0
@who:   pha
        sta     $43                     ; (Tax16)
        ldx     $43
        lda     f:CharOrderTbl,x
        jsr01   GetCharPtr
        lda     a:$0000,x
        beq     @no
        lda     a:$0003,x
        and     #$c0
        bne     @no
        inc     $54
@no:    pla
        inc
        cmp     #5
        bne     @who
        longa
        lda     $57
        ldx     #$ffff
        sec
:       inx
        sbc     $54
        bcs     :-
        txa
        rtl
        shorta

; zero set: as kept
MgSame:
        longa
        ldx     #0
        ldy     #0
@c:     lda     a:$1003,y
        cmp     f:MG_SAVE,x
        bne     @no
        lda     a:$1005,y
        cmp     f:MG_SAVE+2,x
        bne     @no
        lda     a:$1007,y
        cmp     f:MG_SAVE+4,x
        bne     @no
        txa
        clc
        adc     #6
        tax
        tya
        clc
        adc     #64
        tay
        cpx     #30
        bne     @c
        shorta
        lda     #0
        rts
@no:    shorta
        lda     #1
        rts

; ------------------------------------------------------------------------------

; record word, place
MgNumbers:
        .word   $0007, bg_pos 20,5, $0009, bg_pos 25,5
        .word   $000b, bg_pos 20,6, $000d, bg_pos 25,6
MgTexts:
        .word   bg_pos 18,4, .loword(MgSLv)
        .word   bg_pos 18,5, .loword(MgSHp)
        .word   bg_pos 18,6, .loword(MgSMp)
        .word   $ffff
MgTNone:
        .word   bg_pos 10,15, .loword(MgSNone)
        .word   $ffff
MgKindTexts:
        .word   .loword(MgSWhite), .loword(MgSBlack), .loword(MgSSummon), .loword(MgSNinja)
MgTTexts:
        .word   bg_pos 22,1, .loword(I9STarget)
        .word   bg_pos 22,20, .loword(MgSUse)
        .word   bg_pos 24,24, .loword(I9SConfirm)
        .word   bg_pos 24,26, .loword(I9SCancel)
        .word   $ffff

MgSLv:          .byte   MAIN_LV_STR,0
MgSHp:          .byte   HP_STR,0
MgSMp:          .byte   MP_STR,0
MgSUse:         .byte   MG9_USE_STR,0
MgSNone:        .byte   MG9_NONE_STR,0
MgSWhite:       .byte   MG9_WHITE_STR,0
MgSBlack:       .byte   MG9_BLACK_STR,0
MgSSummon:      .byte   MG9_SUMMON_STR,0
MgSNinja:       .byte   MG9_NINJA_STR,0
.popseg

; bank $01: the windows
MgKindWindow:   def_window 1,0,9,6
MgCharWindow:   def_window 12,0,17,6
MgListWindow:   def_window 1,8,28,13
