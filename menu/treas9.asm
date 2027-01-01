; +----------------------------------------------------------------------------+
; | file: menu/treas9.asm                                                      |
; |                                                                            |
; | description: Advance's treasure screen, when the bag has no room           |
; |                                                                            |
; | "Found treasure.", then Take all / End; below the eight places of what was |
; | found and the bag, in two columns, and what the item at the hand is. A on  |
; | a place, then on one of the bag: they change places. Take all takes what   |
; | has room; the hand goes to End, which asks if something is left. Key items |
; | cannot stay. The lists are the shop's (shop9.asm); what is found is at     |
; | $ff28 (treasure.asm TreasureMenu, which this has in place of _01d7f2).     |
; +----------------------------------------------------------------------------+

TR_MODE         = $1b7c                 ; 0 "Found treasure.", 1 the bar, 2 what was
                                        ; found, 3 the bag, 4 End?, 5 a key item
TR_SEL          = $1b7d                 ; the bar: 0 Take all, 1 End
TR_SLOT         = $1b7e                 ; the place found
TR_ASK          = $1b7f                 ; 0 YES, 1 NO
TR_GOT          = $ff28                 ; 8 x 2
TR_BAG          = 14                    ; the bag's first text line

.pushseg
.segment "ex_menu2"
.a8
.i16

TreasMenu9:
        jsr     TrRun
        stz     SH_FAT
        rtl

TrRun:  lda     #3                      ; (ShAnySprites: these sprites)
        sta     SH_FAT
        lda     #1                      ; (ShBagRows: nothing grey)
        sta     SH_BAR
        lda     #SHM_SELL
        sta     SH_MODE
        stz     SH_T
        stz     SH_POS
        stz     SH_TOP
        stz     TR_MODE
        stz     TR_SEL
        stz     TR_SLOT
        jsr     I9Off
        jsr     ShTiles
        jsr     TrDraw
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        stz     E9_DIRTY
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        jsr01   UpdateScrollRegs_far
        jsr     TrSprites
        jsr01   TfrSprites
        lda     #$13
        sta     f:hTM
        stz     $88
        jsr01   FadeIn
@loop:  jsr     ShFrame
        jsr     @mode
        bcc     @loop
        rts
@mode:  lda     TR_MODE
        beq     TrFound
        dec
        bne     :+
        jmp     TrBar
:       dec
        bne     :+
        jmp     TrSlots
:       dec
        bne     :+
        jmp     TrList
:       dec
        bne     TrFound
        jmp     TrAsk

; [ a message, until a button; carry clear ]

TrFound:
        lda     $00
        and     #JOY_A
        bne     :+
        lda     $01
        and     #JOY_B
        beq     @x
:       lda     #1
        sta     TR_MODE
        jsr     TrShow
@x:     clc
        rts

; [ Take all / End; carry set to leave ]

TrBar:  lda     $01
        and     #JOY_LEFT|JOY_RIGHT|JOY_UP
        beq     :+
        lda     TR_SEL
        eor     #1
        sta     TR_SEL
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        inc     TR_MODE
        jmp     TrLook
:       lda     $01
        and     #JOY_B
        beq     :+
        lda     #1
        sta     TR_SEL
:       lda     $00
        and     #JOY_A
        beq     TrStay
        lda     TR_SEL
        bne     TrEnd
        jsr     TrTake
        lda     #1
        sta     TR_SEL
        jsr     TrLeft
        php
        jsr     TrShow
        plp
        bne     TrStay
        jsr01   WaitKeypress            ; (nothing left)
        sec
        rts
TrStay: clc
        rts
TrEnd:  jsr     TrLeft
        bne     :+
        sec
        rts
:       lda     #5
        jsr     TrKeyLeft
        bcs     :+
        lda     #1
        sta     TR_ASK
        lda     #4
:       sta     TR_MODE
        cmp     #5
        bne     :+
        jsr01   ErrorSfx
:       jsr     TrShow
        clc
        rts

; [ YES / NO; carry set to leave ]

TrAsk:  lda     $01
        and     #JOY_UP|JOY_DOWN
        beq     :+
        lda     TR_ASK
        eor     #1
        sta     TR_ASK
:       lda     $01
        and     #JOY_B
        bne     @no
        lda     $00
        and     #JOY_A
        beq     TrStay
        lda     TR_ASK
        bne     @no
        sec
        rts
@no:    lda     #1
        sta     TR_MODE
        jsr     TrShow
        clc
        rts

; [ the eight places ]

TrSlots:
        lda     $01
        and     #JOY_UP|JOY_DOWN|JOY_LEFT|JOY_RIGHT
        beq     @a
        lda     $01
        and     #JOY_UP
        beq     :+
        lda     TR_SLOT
        sec
        sbc     #2
        bcc     @bar                    ; over the first row: the bar
        sta     TR_SLOT
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     TR_SLOT
        clc
        adc     #2
        cmp     #8
        bcs     :+
        sta     TR_SLOT
:       lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     TR_SLOT
        beq     :+
        dec     TR_SLOT
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     TR_SLOT
        cmp     #7
        beq     :+
        inc     TR_SLOT
:       jmp     TrLook
@a:     lda     $00
        and     #JOY_A
        beq     :+
        inc     TR_MODE
        jmp     TrLook
:       lda     $01
        and     #JOY_B
        beq     :+
@bar:   dec     TR_MODE
        jmp     TrLook
:       clc
        rts

; [ the bag ]

TrList: jsr     ShMove
        beq     @a
        lda     #SH_ROWS
        jsr     ShFollow
        bcc     :+
        jsr     TrBagRows
:       jmp     TrLook
@a:     lda     $01
        and     #JOY_B
        beq     :+
        dec     TR_MODE
        jmp     TrLook
:       lda     $00
        and     #JOY_A
        beq     @x
        lda     SH_POS
        jsr     I9SlotX
        txy
        lda     a:$1440,y               ; a key item stays in the bag
        ldx     a:$1441,y
        jsr     TrKey
        bcs     @no
        lda     TR_SLOT
        jsr     I9SlotX
        jsl     TreasMergeYX            ; 0 merged, 1 too many, 2 another item
        beq     @one
        dec
        beq     @no
        longa
        lda     a:$1440,y
        pha
        lda     TR_GOT,x
        sta     a:$1440,y
        pla
        sta     TR_GOT,x
        shorta
        bra     @done
@one:   stz     TR_GOT,x
        stz     TR_GOT+1,x
@done:  dec     TR_MODE
        jsr     TrRows
        jsr     TrBagRows
        jmp     TrLook
@no:    jsr01   ErrorSfx
@x:     clc
        rts

; carry set: item a (its second byte in x) must not be left: the SNES's (the
; Legend Sword, the Crystal, from $ee up), not Advance's from $100 up
TrKey:  pha
        txa
        bmi     @no                     ; (bit 8 of the item)
        pla
        cmp     #$19
        beq     @yes
        cmp     #$c8
        beq     @yes
        cmp     #$ee
        rts
@yes:   sec
        rts
@no:    pla
        clc
        rts

; carry set: a key item is among those left (a kept)
TrKeyLeft:
        pha
        ldy     #0
:       ldx     TR_GOT+1,y
        lda     TR_GOT,y
        beq     @n
        jsr     TrKey
        bcs     @x
@n:     iny2
        cpy     #16
        bne     :-
        clc
@x:     pla
        rts

; zero set: nothing is left
TrLeft: ldx     #14
:       lda     TR_GOT,x
        bne     @x
        dex2
        bpl     :-
        lda     #0
@x:     rts

; [ into the bag what has room: onto a pile of its kind, else a free place ]

TrTake: ldy     #0
@y:     lda     TR_GOT,y
        beq     @n
        ldx     #0
@pile:  lda     a:$1440,x
        beq     :+
        jsl     TreasMerge
        bcc     @gone
:       inx2
        cpx     #96
        bne     @pile
        ldx     #0
@free:  lda     a:$1440,x
        beq     @put
        inx2
        cpx     #96
        bne     @free
        bra     @n
@put:   longa
        lda     TR_GOT,y
        sta     a:$1440,x
        shorta
@gone:  lda     #0
        sta     TR_GOT,y
        sta     TR_GOT+1,y
@n:     iny2
        cpy     #16
        bne     @y
        rts

; [ the page ]

TrDraw: jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        jsr     B9BtnOff
        ldy     #.loword(TrBarWindow)
        jsr01   DrawWindow
        ldy     #.loword(TrGotWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShDescWindow)
        jsr01   DrawWindow
        lda     TR_MODE
        bne     :+
        ldx     #TrTFound - S9Texts
        bra     :++
:       ldx     #TrTBar - S9Texts
:       jsr     S9Labels
        jsr     TrRows
        lda     TR_MODE
        cmp     #4
        bcs     @asks
        ldy     #.loword(TrBagWindow)
        jsr01   DrawWindow
        jsr     TrBagRows
        jmp     TrLook
@asks:  bne     @key
        ldy     #.loword(TrAskWindow)
        jsr01   DrawWindow
        ldy     #.loword(TrYesWindow)
        jsr01   DrawWindow
        ldx     #TrTAsk - S9Texts
        jsr     S9Labels
        jmp     TrLook
@key:   ldy     #.loword(TrBagWindow)
        jsr01   DrawWindow
        ldx     #TrTKey - S9Texts
        jsr     S9Labels
        jmp     TrLook

TrShow: jsr     TrDraw
        jsr01   ResetSprites
        jsr     TrSprites
        jmp     ShSend

; [ the rows of the bag, of what was found ]

TrBagRows:
        ldx     #bg_pos 2,TR_BAG
        jsr     TrBlank
        lda     #TR_BAG
        sta     SH_LINE
        ldx     #$1440
        stx     SH_BASE
        lda     #48
        sta     SH_CNT
        lda     #SH_ROWS
        jmp     ShBagRows
TrBlank:
        lda     #SH_ROWS * 2
TrBlankN:
@r:     pha
        lda     #28
        jsr     E9Blank
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        pla
        dec
        bne     @r
        rts

TrRows: lda     SH_TOP
        pha
        stz     SH_TOP
        ldx     #bg_pos 2,5
        lda     #7
        jsr     TrBlankN
        lda     #5
        sta     SH_LINE
        ldx     #TR_GOT
        stx     SH_BASE
        lda     #8
        sta     SH_CNT
        lda     #4
        jsr     ShBagRows
        pla
        sta     SH_TOP
        ldx     #$1440
        stx     SH_BASE
        lda     #48
        sta     SH_CNT
        rts

; [ what the item at the hand is; carry clear ]

TrLook: lda     #3
        sta     E9_DIRTY
        jsr01   SelectClearBG2
        lda     TR_MODE
        cmp     #2
        beq     @got
        cmp     #3
        bne     @x
        lda     SH_POS
        jsr     I9SlotX
        longa
        txa
        clc
        adc     #$1440
        bra     :+
@got:   lda     TR_SLOT
        jsr     I9SlotX
        longa
        txa
        clc
        adc     #TR_GOT
:       tax
        shorta
        jsr     ShBagId
        ldx     SH_ID
        beq     @x
        longa
        txa
        asl
        adc     SH_ID
        tax
        lda     f:ItemDescAll,x
        tay
        shorta
        lda     f:ItemDescAll+2,x
        ldx     #bg_pos 3,24
        jsr     I9Lines
@x:     clc
        rts

; [ hands, arrows ]

TrSprites:
        lda     #$30
        sta     $3f
        lda     TR_MODE
        bne     :+
        ldx     #$05e0                  ; a message: the button that goes on (each
@btn:   ldy     #.loword(B9L_A)         ; frame: ResetSprites clears it)
        jsr     B9BtnXY
        jmp     B9BtnForget
@none:  rts
:       ldx     #$80e0
        cmp     #5
        beq     @btn
        cmp     #1
        bne     @slot
        lda     #8                      ; the bar
        lda     TR_SEL
        beq     :+
        lda     #14
:       asl3
        clc
        adc     #8
        pha
        lda     #7
        xba
        pla
        bra     TrHand
@slot:  cmp     #4
        bne     @got
        lda     TR_ASK                  ; YES, NO
        asl4
        clc
        adc     #TR_BAG * 8 + 7
        xba
        lda     #23 * 8 - 16
        bra     TrHand
@got:   cmp     #2
        beq     :+
        jsr     ShBlink
        beq     @bag
:       lda     TR_SLOT
        pha
        lsr
        asl4
        clc
        adc     #5 * 8 - 1
        xba
        pla
        jsr     TrCol
        ldy     #$0304
        jsr     TrHandY
@bag:   lda     TR_MODE
        cmp     #3
        bne     @none
        lda     SH_POS
        lsr
        sec
        sbc     SH_TOP
        asl4
        clc
        adc     #TR_BAG * 8 - 1
        xba
        lda     SH_POS
        jsr     TrCol
        jsr     TrHand
        lda     SH_TOP
        beq     :+
        lda     #TR_BAG * 8 - 12
        ldx     #$b100
        ldy     #$0480
        jsr     ShArrow
:       lda     SH_TOP
        cmp     #24 - SH_ROWS
        beq     :+
        lda     #(TR_BAG + 8) * 8 - 8
        ldx     #$3100
        ldy     #$0484
        jsr     ShArrow
:       rts

; a = a place -> the hand's x in its column (b kept)
TrCol:  lsr
        lda     #8
        bcc     :+
        lda     #120
:       rts

TrHand: ldy     #$0300
TrHandY:
        tax
        jsr01   DrawCursor
        rts

TrTFound:
        .word   bg_pos 4,1, .loword(TrSFound)
        .word   $ffff
TrTBar: .word   bg_pos 3,1, .loword(TrSAll)
        .word   bg_pos 17,1, .loword(TrSEnd)
        .word   $ffff
TrTAsk: .word   bg_pos 3,(TR_BAG+1), .loword(TrSLeft)
        .word   bg_pos 3,(TR_BAG+3), .loword(TrSAny)
        .word   bg_pos 23,(TR_BAG+1), .loword(SvSYes)
        .word   bg_pos 23,(TR_BAG+3), .loword(SvSNo)
        .word   $ffff
TrTKey: .word   bg_pos 3,(TR_BAG+1), .loword(TrSKey1)
        .word   bg_pos 3,(TR_BAG+3), .loword(TrSKey2)
        .word   $ffff
TrSFound:       .byte   TR9_FOUND_STR,0
TrSAll:         .byte   TREASURE_TAKE_ALL_STR,0
TrSEnd:         .byte   TREASURE_EXIT_STR,0
TrSLeft:        .byte   TR9_LEFT_STR,0
TrSAny:         .byte   TR9_ANY_STR,0
TrSKey1:        .byte   TR9_KEY1_STR,0
TrSKey2:        .byte   TR9_KEY2_STR,0
.popseg

; (DrawWindow reads them in bank $01)
TrBarWindow:    def_window 1,0,28,2
; (until w72 the lower ones reached into the description's first row: its light shades showed below the question)
TrGotWindow:    def_window 1,4,28,7
TrBagWindow:    def_window 1,13,28,8
TrAskWindow:    def_window 1,13,19,8
TrYesWindow:    def_window 21,13,8,8
