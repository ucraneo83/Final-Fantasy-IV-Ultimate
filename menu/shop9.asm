; +----------------------------------------------------------------------------+
; | file: menu/shop9.asm                                                       |
; |                                                                            |
; | description: FF4 Ultimate W3 L6: Advance's shop                            |
; |                                                                            |
; | Buy: four rows of the stock, how many the party has and wears, the party  |
; | (who can wear it steps, with =, up or down: the attack or defense it      |
; | would give, ShMark), the description; then a panel for the number (up /    |
; | down 10, right / left 1, no more than 99 or than the gil allows). Sell:   |
; | the bag in two columns, grey what no shop takes, the same panel. Nothing  |
; | wraps. In place of shop.asm's menus. docs/w3_extras_menus_plan.md L6.     |
; +----------------------------------------------------------------------------+

; BG1: windows and texts; BG2: the description
SH_MODE         = $1b55                 ; SHM_*
SH_BAR          = $1b56                 ; 0 Buy, 1 Sell, 2 Exit
SH_POS          = $1b57                 ; the list's cursor (buy: row, sell: place)
SH_TOP          = $1b58                 ; its first row shown
SH_N            = $1b59                 ; rows (buy)
SH_QTY          = $1b5a
SH_MAX          = $1b5b
SH_ID           = $1b5c                 ; 2: the item at the cursor (0: none)
SH_UNIT         = $1b5e                 ; 3: its price
SH_TOT          = $1b61                 ; 3: price x number
SH_T            = $1b64                 ; frames
SH_CASE         = $1b65                 ; how it is worn (ShopCase9)
SH_MARK         = $1b66                 ; 5: 0 cannot wear it, 1 =, 2 up, 3 down
SH_CUR          = $1b6b                 ; attack / defense now,
SH_NEW          = $1b6c                 ; with it
SH_TWO          = $1b6d                 ; 1: try the other hand too
SH_OFF          = $1b6e                 ; 1: with the first hand empty (after it)
SH_K            = $1b6f                 ; scratch: 0-4
SH_BAG          = $1b70                 ; 2: scratch: a place in the bag
SH_LEFT         = $1b72                 ; scratch
SH_LAST         = $1b73                 ; 2: the item the marks are for
SH_NEXT         = $1b75                 ; the next mark to work out (5: done)
SH_SCROLLS      = $1b76                 ; rows scrolled since the page was drawn
SH_FAT          = $1b77                 ; 1 Fat Chocobo, 2 Namingway (fat9.asm), 3 treasure (treas9.asm)
SH_BASE         = $1b78                 ; 2: the list sold from ($1440), kept in
SH_LINE         = $1b7a                 ; its first text line
SH_CNT          = $1b7b                 ; its places
SH_NOW          = $7faea0               ; 10: the party's attack, defense now
SH_IDS          = $7fae78               ; 18: the stock's ids
SHM_BAR         = 0
SHM_BUY         = 1
SHM_BUYQ        = 2
SHM_SELL        = 3
SHM_SELLQ       = 4
SH_ROWS         = 4                     ; rows shown: buy,
SH_SROWS        = 7                     ; sell

.pushseg
.segment "ex_menu2"

.a8
.i16
ShopMenu9:
        jsr     ShRun
        rtl

ShRun:
        stz     SH_MODE
        stz     SH_BAR
        stz     SH_POS
        stz     SH_TOP
        stz     SH_T
        jsr01   LoadCharGfx
        jsr01   TfrCharPal
        jsr     I9Off
        jsr     ShTiles
        stz     SH_FAT
        ldx     #$1440
        stx     SH_BASE
        lda     #48
        sta     SH_CNT
        lda     #8
        sta     SH_LINE
        jsr     ShStock
        jsr     ShNow
        jsr     ShDraw
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        stz     E9_DIRTY
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        jsr01   UpdateScrollRegs_far
        jsr     ShSprites
        jsr01   TfrSprites
        lda     #$13                    ; BG1, BG2, sprites
        sta     f:hTM
        stz     $88
        jsr01   FadeIn
@loop:  jsr     ShFrame
        lda     SH_MODE
        beq     @bar
        dec
        beq     @buy
        dec
        beq     @qty
        dec
        beq     @sell
@qty:   jsr     ShQty
        bra     @marks
@buy:   jsr     ShBuy
@marks: jsr     ShMarkNext
        bra     @loop
@sell:  jsr     ShSell
        bra     @loop
@bar:   jsr     ShBar
        bcc     @loop
        rts

; [ the arrows' and signs' tiles, OBJ palette 1 (also fat9.asm; screen off) ]

ShTiles:
        longa
        ldx     #30
:       lda     f:E9ArrowPal,x
        sta     $a120,x
        dex2
        bpl     :-
        shorta
        jsr     I9Arrows
        ldx     #E9_ARROWS
        stx     $1d
        ldx     #.loword(ShGfx)
        stx     $1f
        lda     #^ShGfx
        sta     $21
        ldx     #256
        stx     $22
        jsr01   TfrVRAM
        rts

; [ the sprites of the screen shown ]

ShAnySprites:
        lda     SH_FAT
        bne     :+
        jmp     ShSprites
:       dec
        bne     :+
        jmp     FtSprites
:       dec
        bne     :+
        jmp     NmSprites
:       jmp     TrSprites

; [ one frame ]

ShFrame:
        inc     SH_T
        jsr01   ResetSprites
        jsr     ShAnySprites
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

; ------------------------------------------------------------------------------

; [ Buy / Sell / Exit; carry set to leave ]

ShBar:
        lda     $01
        and     #JOY_LEFT
        beq     :+
        stz     SH_BAR
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     SH_BAR
        bne     :+
        inc     SH_BAR
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     #2
        sta     SH_BAR
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     SH_BAR
        beq     :+
        lda     #1
        sta     SH_BAR
:       lda     $01
        and     #JOY_B
        bne     @out
        lda     $00
        and     #JOY_A
        beq     @no
        lda     SH_BAR
        cmp     #2
        beq     @out
        asl                             ; 1: SHM_BUY, 3: SHM_SELL
        inc
        sta     SH_MODE
        stz     SH_POS
        stz     SH_TOP
        jsr     ShShow
@no:    clc
        rts
@out:   sec
        rts

; [ the stock ]

ShBuy:
        lda     $01
        and     #JOY_UP
        beq     @d
        lda     SH_POS
        beq     @d
        dec     SH_POS
        bra     @moved
@d:     lda     $01
        and     #JOY_DOWN
        beq     @a
        lda     SH_POS
        inc
        cmp     SH_N
        bcs     @a
        inc     SH_POS
@moved: lda     #SH_ROWS
        jsr     ShFollow
        bcs     :+
        jmp     ShLook
:       jmp     ShPart
@a:     lda     $00
        and     #JOY_A
        beq     ShB
        ldx     #0                      ; (as on both games: an empty place is
:       lda     a:$1440,x               ; asked for even when a pile has room)
        beq     @room
        inx2
        cpx     #96
        bne     :-
        ldx     #ShTFull - S9Texts
        jmp     ShMsg
@room:  jsr     ShUnit
        jsr     ShMaxBuy
        lda     #1
        sta     SH_QTY
        inc     SH_MODE                 ; SHM_BUYQ
        jmp     ShPart
; B in a list: the bar
ShB:    lda     $01
        and     #JOY_B
        beq     :+
        stz     SH_MODE
        jmp     ShShow
:       rts

; [ the bag ]

ShSell:
        jsr     ShMove
        bne     :+
        jmp     @a
:       lda     SH_TOP
        pha
        lda     #SH_SROWS
        jsr     ShFollow
        pla
        bcs     :+
        jmp     ShLook
:       pha
        inc     SH_SCROLLS              ; (now and then all anew: a longer name
        lda     SH_SCROLLS              ; leaves the shorter one's tiles behind)
        and     #$0f
        bne     :+
        pla
        jmp     ShDraw
:       pla
        cmp     SH_TOP
        bcs     @above
; a row down: lines 10-21 to 8-19 (their text tiles go with them)
        phb
        longa
        lda     #12 * 64 - 1
        ldx     #$b600 + 10 * 64
        ldy     #$b600 + 8 * 64
        mvn     #$7e,#$7e
        shorta
        plb
        ldx     #.loword(-2 * 64)
        ldy     #12 * 64
        jsr     ShRuns
        ldx     #bg_pos 2,20
        lda     #2 * (SH_SROWS - 1)
        bra     @new
@above: phb
        longa
        lda     #12 * 64 - 1
        ldx     #$b600 + 20 * 64 - 1
        ldy     #$b600 + 22 * 64 - 1
        mvp     #$7e,#$7e
        shorta
        plb
        ldx     #2 * 64
        ldy     #.loword(-12 * 64)
        jsr     ShRuns
        ldx     #bg_pos 2,8
        lda     #0
@new:   sta     SH_K
        inc
        inc
        sta     SH_LEFT
        lda     #28
        jsr     E9Blank
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        lda     #28
        jsr     E9Blank
        jsr     ShBagSome
        jmp     ShLook
@a:     lda     $00
        and     #JOY_A
        bne     :+
        jmp     ShB
:       ldx     SH_ID
        beq     @no
        jsr     ShSells
        bcc     @no
        jsr     ShUnit
        lsr     SH_UNIT+2               ; half the price
        ror     SH_UNIT+1
        ror     SH_UNIT
        ldx     SH_ID
        cpx     #$00d1                  ; (the ethers: 1, as on both games)
        bcc     :+
        cpx     #$00d4
        bcs     :+
        ldx     #1
        stx     SH_UNIT
        stz     SH_UNIT+2
:       jsr     ShPlace
        lda     a:$1441,x
        and     #$7f
        sta     SH_MAX
        lda     #1
        sta     SH_QTY
        inc     SH_MODE                 ; SHM_SELLQ
        jmp     ShShow
@no:    jsr01   ErrorSfx
        rts

; [ the cursor of a list in two columns (SH_CNT places): zero clear if moved ]

ShMove:
        lda     SH_POS
        sta     SH_K
        lda     $01
        and     #JOY_UP
        beq     :+
        lda     SH_POS
        sec
        sbc     #2
        bcc     :+
        sta     SH_POS
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     SH_POS
        clc
        adc     #2
        cmp     SH_CNT
        bcs     :+
        sta     SH_POS
:       lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     SH_POS
        beq     :+
        dec     SH_POS
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     SH_POS
        inc
        cmp     SH_CNT
        bcs     :+
        inc     SH_POS
:       lda     SH_POS
        cmp     SH_K
        rts

; [ the text runs of lines 8-21 go with their lines: x further, or y if that
;   leaves the list (ex/menu_vwf.asm mv_cache: 48 x 8 bytes a BG, +0 the
;   buffer address less a line) ]

ShRuns:
        stx     SH_BAG
        sty     E9_TMP
        longa
        ldx     #0
@e:     lda     f:$7fe200 + 48 * 8,x    ; BG1's
        cmp     #$b600 + 7 * 64
        bcc     @n
        cmp     #$b600 + 21 * 64
        bcs     @n
        clc
        adc     SH_BAG
        cmp     #$b600 + 7 * 64
        bcc     @wrap
        cmp     #$b600 + 21 * 64
        bcc     @set
@wrap:  sec
        sbc     SH_BAG
        clc
        adc     E9_TMP
@set:   sta     f:$7fe200 + 48 * 8,x
@n:     txa
        clc
        adc     #8
        tax
        cpx     #48 * 8
        bne     @e
        shorta
        rts

; [ how many ]

ShQty:
        lda     SH_QTY
        sta     SH_K
        lda     $01
        and     #JOY_UP
        beq     :+
        lda     #10
        jsr     @add
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     #<-10
        jsr     @add
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     #1
        jsr     @add
:       lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     #<-1
        jsr     @add
:       lda     SH_QTY
        cmp     SH_K
        beq     @a
        jsr     ShNumbers
        lda     #1
        tsb     E9_DIRTY
        rts
@add:   clc                             ; within 1-SH_MAX (99 at most)
        adc     SH_QTY
        beq     @one
        bmi     @one
        cmp     SH_MAX
        bcc     :+
        lda     SH_MAX
:       sta     SH_QTY
        rts
@one:   lda     #1
        sta     SH_QTY
        rts
@a:     lda     $01
        and     #JOY_B
        bne     @back
        lda     $00
        and     #JOY_A
        beq     @x
        lda     SH_MODE
        cmp     #SHM_BUYQ
        bne     @sell
        lda     SH_QTY
        jsr     ShTotal
        jsr     ShCan
        bcs     :+
        ldx     #ShTPoor - S9Texts
        jmp     ShMsg
:       jsr     ShGet
        bra     @done
@sell:  jsr     ShGive
@done:  lda     #$2b                    ; the cash register
        jsr01   PlaySfx
@back:  dec     SH_MODE                 ; its list
        lda     SH_MODE
        cmp     #SHM_BUY
        beq     ShPart
        jmp     ShShow
@x:     rts

; [ Buy: the list or the panel drawn again (the rest stays) ]

ShPart:
        ldx     #bg_pos 2,8
@r:     lda     #19
        jsr     E9Blank
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        cpx     #bg_pos 2,16
        bne     @r
        lda     SH_MODE
        cmp     #SHM_BUY
        bne     :+
        jsr     ShStockRows
        bra     :++
:       lda     #8
        jsr     ShPanelText
:       jsr     ShGil
        jmp     ShLook

; [ a page with a message (x: its texts), until A; then the list ]

ShMsg:
        phx
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        jsr     B9BtnOff
        ldy     #.loword(ShMsgWindow)
        jsr01   DrawWindow
        lda     #25
        sta     B9_LINE
        lda     #29
        ldy     #.loword(B9L_A)
        jsr     B9Button
        jsr     ShHead
        plx
        jsr     S9Labels
        jsr01   ResetSprites
        jsr     ShSend
        jsr01   ErrorSfx
:       jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        beq     :-
        lda     SH_MODE                 ; from the panel: its list
        cmp     #SHM_BUYQ
        bne     ShShow
        dec     SH_MODE
        ; fall through

; [ draw the page and show it at once (the screen off while it goes out) ]

ShShow:
        jsr     ShDraw
        jsr01   ResetSprites
        jsr     ShSprites
ShSend:
        jsr     I9Off
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        jsr01   TfrPal
        stz     E9_DIRTY
        lda     #$13
        jmp     I9On

; ------------------------------------------------------------------------------

; [ keep the cursor's row in the a rows shown; carry set: scrolled ]

ShFollow:
        sta     SH_LEFT
        jsr     ShRow
        cmp     SH_TOP
        bcc     @up
        sbc     SH_TOP                  ; (c set)
        cmp     SH_LEFT
        bcc     @x
        jsr     ShRow
        sbc     SH_LEFT                 ; (c set)
        inc
        sta     SH_TOP
        sec
@x:     rts
@up:    sta     SH_TOP
        sec
        rts

; a = the cursor's row (carry kept)
ShRow:
        php
        lda     SH_MODE
        cmp     #SHM_SELL
        lda     SH_POS
        bcc     :+
        lsr
:       plp
        rts

; [ the stock: SH_IDS, SH_N ]

ShStock:
        stz     SH_N
        longa
        lda     $1a00
        and     #$00ff
        asl4
        tax
        ldy     #0
@i:     lda     f:ShopTbl9,x
        phx
        tyx
        sta     f:SH_IDS,x
        plx
        and     #$00ff
        cmp     #$00ff
        beq     @x
        shorta
        inc     SH_N
        longa
        inx2
        iny2
        cpy     #16
        bne     @i
        lda     $1a00                   ; one shop has nine things
        and     #$00ff
        cmp     #41
        bne     @x
        lda     #ShopNinth9
        sta     f:SH_IDS+16
        shorta
        inc     SH_N
@x:     shorta
        rts

; [ x = the address of the list's pair a ]

ShPtr:
        jsr     I9SlotX
        longa
        txa
        clc
        adc     SH_BASE
        tax
        shorta
        rts

; [ x = the bag's place under the cursor (sell) ]

ShPlace:
        lda     SH_POS
        jmp     I9SlotX

; [ SH_ID = the item at the cursor ]

ShItem:
        ldx     #0
        stx     SH_ID
        lda     SH_MODE
        beq     @x
        cmp     #SHM_SELL
        bcs     @bag
        lda     SH_POS
        jsr     I9SlotX
        longa
        lda     f:SH_IDS,x
        and     #$01ff
        sta     SH_ID
        shorta
@x:     rts
@bag:   lda     SH_POS
        jsr     ShPtr
        ; fall through

; [ the pair at address x -> SH_ID ]

ShBagId:
        lda     a:$0000,x
        sta     SH_ID
        beq     :+                      ; (an empty place: 0)
        lda     a:$0001,x
        asl
        lda     #0
        rol
:       sta     SH_ID+1
        rts

; [ carry set: a shop buys item x. The ones it refuses are Trash's (Advance,
;   tried with every item from $EC up; below, the SNES's two) ]

ShSells:
        stx     SH_BAG
        ldx     #0
@r:     longa
        lda     SH_BAG
        cmp     f:I9Keep,x
        bcc     @n
        cmp     f:I9Keep+2,x
        bcs     @n
        shorta
        clc
        rts
@n:     shorta
        inx4
        cpx     #I9KeepEnd - I9Keep
        bne     @r
        sec
        rts

; [ SH_UNIT = the price of SH_ID ]

ShUnit:
        longa
        lda     SH_ID
        asl
        adc     SH_ID
        tax
        lda     f:ItemPriceU24,x
        sta     SH_UNIT
        shorta
        lda     f:ItemPriceU24+2,x
        sta     SH_UNIT+2
        rts

; [ SH_TOT = SH_UNIT x a ]

ShTotal:
        ldx     #0
        stx     SH_TOT
        stz     SH_TOT+2
:       pha
        jsr     ShMore
        pla
        dec
        bne     :-
        rts
ShMore: longa
        lda     SH_TOT
        clc
        adc     SH_UNIT
        sta     SH_TOT
        shorta
        lda     SH_TOT+2
        adc     SH_UNIT+2
        sta     SH_TOT+2
        rts

; [ carry set: the gil is enough for SH_TOT ]

ShCan:
        longa
        lda     $16a0
        cmp     SH_TOT
        shorta
        lda     $16a2
        sbc     SH_TOT+2
        rts

; [ SH_MAX: what the gil allows, 1-99 ]

ShMaxBuy:
        ldx     #0
        stx     SH_TOT
        stz     SH_TOT+2
        stz     SH_MAX
@n:     jsr     ShMore
        jsr     ShCan
        bcc     @end
        inc     SH_MAX
        lda     SH_MAX
        cmp     #99
        bne     @n
@end:   lda     SH_MAX
        bne     :+
        inc     SH_MAX
:       rts

; [ pay, and SH_QTY of SH_ID to the bag: first to its piles ]

ShGet:
        longa
        lda     $16a0
        sec
        sbc     SH_TOT
        sta     $16a0
        shorta
        lda     $16a2
        sbc     SH_TOT+2
        sta     $16a2
        lda     SH_ID+1                 ; bit 8 of the id, on bit 7
        lsr
        ror
        and     #$80
        sta     SH_K
        lda     SH_QTY
        sta     SH_LEFT
        ldx     #0
@pile:  lda     a:$1440,x
        cmp     SH_ID
        bne     @n
        lda     a:$1441,x
        eor     SH_K
        bmi     @n
        clc
        adc     SH_LEFT
        cmp     #100
        bcs     @full
        ora     SH_K
        sta     a:$1441,x
        rts
@full:  sbc     #99                     ; (c set)
        sta     SH_LEFT
        lda     #99
        ora     SH_K
        sta     a:$1441,x
@n:     inx2
        cpx     #96
        bne     @pile
        ldx     #0                      ; the rest: an empty place
:       lda     a:$1440,x
        beq     :+
        inx2
        cpx     #96
        bne     :-
        rts
:       lda     SH_ID
        sta     a:$1440,x
        lda     SH_LEFT
        ora     SH_K
        sta     a:$1441,x
        rts

; [ SH_QTY of the cursor's item for gil (9999999 at most) ]

ShGive:
        lda     SH_QTY
        jsr     ShTotal
        longa
        lda     $16a0
        clc
        adc     SH_TOT
        sta     $16a0
        shorta
        lda     $16a2
        adc     SH_TOT+2
        sta     $16a2
        cmp     #^9999999
        bcc     @ok
        bne     @cap
        longa
        lda     $16a0
        cmp     #.loword(9999999)
        shorta
        bcc     @ok
@cap:   ldx     #.loword(9999999)
        stx     $16a0
        lda     #^9999999
        sta     $16a2
@ok:    jsr     ShPlace
        lda     a:$1441,x
        sec
        sbc     SH_QTY
        sta     a:$1441,x
        and     #$7f
        bne     :+
        stz     a:$1440,x
        stz     a:$1441,x
:       rts

; ------------------------------------------------------------------------------

; [ the top windows: the greeting, Weapons / Armor / Items ]

ShHead:
        ldy     #.loword(ShMsg1Window)
        jsr01   DrawWindow
        ldy     #.loword(ShTypeWindow)
        jsr01   DrawWindow
        ldx     #ShTWelcome - S9Texts
        jsr     S9Labels
        lda     $1a01
        longa
        and     #$00ff
        asl
        tax
        lda     f:ShTypes,x
        tay
        shorta
        ldx     #bg_pos 24,1
        jmp     E9Str

ShGil:
        ldx     $16a0
        lda     $16a2
        ldy     #bg_pos 29,4
        jmp     S9Num7

; [ the whole page for SH_MODE, to the buffers ]

ShDraw:
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        jsr     ShHead
        ldy     #.loword(ShBarWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShGilWindow)
        jsr01   DrawWindow
        ldx     #ShTBar - S9Texts
        jsr     S9Labels
        jsr     ShGil
        lda     SH_MODE
        bne     :+
        ldy     #.loword(ShBlankWindow)
        jsr01   DrawWindow
        lda     #3
        sta     E9_DIRTY
        rts
:       ldy     #.loword(ShDescWindow)
        jsr01   DrawWindow
        lda     SH_MODE
        cmp     #SHM_SELL
        bcs     @sell
        ldy     #.loword(ShListWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShQtyWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShPartyWindow)
        jsr01   DrawWindow
        lda     SH_MODE
        cmp     #SHM_BUY
        bne     :+
        jsr     ShStockRows
        bra     @info
:       lda     #8
        jsr     ShPanelText
        bra     @info
@sell:  lda     SH_MODE
        cmp     #SHM_SELLQ
        beq     :+
        ldy     #.loword(ShBagWindow)
        jsr01   DrawWindow
        lda     #SH_SROWS
        jsr     ShBagRows
        bra     ShLook
:       ldy     #.loword(ShBag2Window)
        jsr01   DrawWindow
        ldy     #.loword(ShList2Window)
        jsr01   DrawWindow
        ldy     #.loword(ShQty2Window)
        jsr01   DrawWindow
        lda     #2
        jsr     ShBagRows
        lda     #14
        jsr     ShPanelText
@info:  ldx     #bg_pos 23,8
        jsr     ShDown
        ldy     #.loword(ShSQuantity)
        jsr     E9Str
        ; fall through

; [ what the cursor's item changes: how many, the marks, the description ]

ShLook:
        lda     #3
        sta     E9_DIRTY
        jsr     ShItem
        jsr     ShCase
        jsr     ShCounts
        lda     SH_FAT
        bne     :+
        lda     SH_MODE
        cmp     #SHM_SELL
        bcs     :++
:       jsr     ShMarks
:       jsr01   SelectClearBG2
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
        jmp     I9Lines
@x:     rts

; x: six rows down in the Sell panel
ShDown:
        lda     SH_MODE
        cmp     #SHM_SELLQ
        bne     :+
        longa
        txa
        clc
        adc     #6 * 64
        tax
        shorta
:       rts

; [ how many of SH_ID in the bag and worn ]

ShCounts:
        lda     SH_MODE
        beq     @x0
        cmp     #SHM_SELL
        bne     :+
@x0:    rts
:       ldx     #0                      ; the bag
        stx     E9_TMP
@b:     lda     a:$1440,x
        cmp     SH_ID
        bne     @n
        lda     a:$1441,x
        asl
        lda     #0
        rol
        cmp     SH_ID+1
        bne     @n
        lda     a:$1441,x
        and     #$7f
        clc
        adc     E9_TMP
        sta     E9_TMP
        bcc     @n
        inc     E9_TMP+1
@n:     inx2
        cpx     #96
        bne     @b
        ldx     #bg_pos 27,10
        jsr     ShDown
        stx     E9_X
        longa
        lda     E9_TMP
        jsr     B9Digits3
        shorta
        ldx     E9_X
        lda     B9_STR
        sta     $b600,x
        lda     B9_STR+1
        sta     $b602,x
        lda     B9_STR+2
        sta     $b604,x
        ldx     #bg_pos 23,12
        jsr     ShDown
        lda     SH_CASE
        bne     @worn
        lda     #7                      ; (no equipment: no "Equipped")
        jsr     E9Blank
        longa
        txa
        clc
        adc     #2 * 64
        tax
        shorta
        lda     #7
        jmp     E9Blank
@worn:  lda     $b600,x                 ; (there already?)
        cmp     #$ff
        bne     :+
        ldy     #.loword(ShSEquipped)
        jsr     E9Str
:       stz     SH_LEFT
        stz     SH_K
@c:     lda     SH_K
        jsr01   GetCharPtr
        stx     $60
        lda     ($60)
        and     #$3f
        beq     @nc
        stz     E9_ROW
@s:     jsr     E9Worn
        lda     f:E9_W
        cmp     SH_ID
        bne     :+
        lda     f:E9_W+1
        asl
        lda     #0
        rol
        cmp     SH_ID+1
        bne     :+
        inc     SH_LEFT
:       inc     E9_ROW
        lda     E9_ROW
        cmp     #5
        bne     @s
@nc:    inc     SH_K
        lda     SH_K
        cmp     #5
        bne     @c
        ldx     #bg_pos 27,14
        jsr     ShDown
        stx     E9_X
        lda     SH_LEFT
        jmp     E9Num

; [ the four rows of the stock ]

ShStockRows:
        stz     SH_K
@r:     lda     SH_TOP
        clc
        adc     SH_K
        cmp     SH_N
        bcs     @x
        jsr     I9SlotX
        longa
        lda     f:SH_IDS,x
        and     #$01ff
        sta     SH_ID
        lda     SH_K                    ; line 8 + 2 * row
        and     #$00ff
        asl_n   7
        clc
        adc     #bg_pos 4,8
        sta     E9_X
        shorta
        jsr     ShName
        jsr     ShUnit
        longa
        lda     E9_X
        clc
        adc     #2 * 15
        tay
        shorta
        ldx     SH_UNIT
        lda     SH_UNIT+2
        jsr     S9Num7
        inc     SH_K
        lda     SH_K
        cmp     #SH_ROWS
        bne     @r
@x:     rts

; [ SH_ID's icon and name at E9_X ]

ShName:
        lda     SH_ID
        sta     f:E9_W
        lda     SH_ID+1
        lsr
        ror
        and     #$80
        ora     #1
        sta     f:E9_W+1
        jmp     E9Item

; [ a rows of the bag ]

ShBagRows:
        asl
        sta     SH_LEFT
        stz     SH_K
; from place SH_K to before SH_LEFT (of those shown)
ShBagSome:
@i:     lda     SH_TOP
        asl
        clc
        adc     SH_K
        cmp     SH_CNT
        bcs     @n
        jsr     ShPtr
        jsr     ShBagId
        phx
        ldy     SH_ID
        beq     @none
        lda     SH_K                    ; line + 2 * (k / 2), column 3 / 17
        lsr
        php
        asl
        clc
        adc     SH_LINE
        plp
        longa
        and     #$00ff
        php
        asl_n   6
        clc
        adc     #bg_pos 3,0
        plp
        bcc     :+
        adc     #2 * 14 - 1             ; (c set)
:       sta     E9_X
        shorta
        jsr     ShName
        plx
        lda     a:$0001,x
        and     #$7f
        jsr     E9Qty
        lda     SH_BAR                  ; (his store: all to be taken)
        and     SH_FAT
        bne     @n
        ldx     SH_ID
        jsr     ShSells
        bcs     @n
        ldx     E9_X                    ; grey
        lda     #12
        sta     B9_TCNT
        lda     #$04
        jsr     B9Tint
        bra     @n
@none:  plx
@n:     inc     SH_K
        lda     SH_K
        cmp     SH_LEFT
        bne     @i
        rts

; [ the panel, from line a ]

ShPanelText:
        pha
        jsr     ShItem
        pla
        longa
        and     #$00ff
        asl_n   6
        pha
        clc
        adc     #bg_pos 4,0
        sta     E9_X
        shorta
        jsr     ShName
        ldx     #0
@t:     longa
        lda     f:ShHelp,x
        bmi     @x
        clc
        adc     1,s
        phx
        pha
        lda     f:ShHelp+2,x
        tay
        plx
        shorta
        jsr     E9Str
        plx
        inx4
        bra     @t
@x:     plx                             ; "10", "1": the figures' own cells
        shorta
        lda     #$81
        sta     $b600 + bg_pos 9,4,x
        sta     $b600 + bg_pos 10,5,x
        sta     $b600 + bg_pos 17,4,x
        sta     $b600 + bg_pos 17,5,x
        dec
        sta     $b600 + bg_pos 10,4,x
        sta     $b600 + bg_pos 11,5,x
        ; fall through

; [ the panel's number and total ]

ShNumbers:
        ldx     #bg_pos 17,8
        jsr     ShDown
        stx     E9_X
        lda     SH_QTY
        jsr     E9Num
        lda     SH_QTY
        jsr     ShTotal
        ldx     #bg_pos 14,10
        jsr     ShDown
        txy
        ldx     SH_TOT
        lda     SH_TOT+2
        jmp     S9Num7

; ------------------------------------------------------------------------------

; [ how SH_ID is worn: SH_CASE ]

ShCase:
        stz     SH_CASE
        ldx     SH_ID
        beq     :+
        cpx     #$0155
        bcs     :+
        lda     f:ShopCase9,x
        sta     SH_CASE
:       rts

; [ the marks: for each of the party that can wear SH_ID, its attack
;   (weapons) or defense with it against now, as Advance (0x806A50C). One a
;   frame (UpdateEquip takes about two): the cursor does not wait for them ]

ShMarks:
        ldx     SH_ID
        cpx     SH_LAST
        beq     @x
        stx     SH_LAST
        ldx     #4
:       stz     SH_MARK,x
        dex
        bpl     :-
        stz     SH_NEXT
        lda     SH_CASE
        bne     @x
        lda     #5
        sta     SH_NEXT
@x:     rts

ShMarkNext:
        lda     E9_DIRTY                ; (first show the move)
        bne     @x
@next:  lda     SH_FAT
        bne     :+
        lda     SH_MODE
        dec
        cmp     #SHM_BUYQ
        bcs     @x
:
        lda     SH_NEXT
        cmp     #5
        bcs     @x
        inc     SH_NEXT
        sta     SH_K
        jsr     ShWho
        sta     $57
        jsr01   GetCharID
        beq     @next
        stx     $e5
        stx     $60
        longa
        lda     SH_ID
        jsl     ShopKind9
        shorta
        sta     $1b39
        jsr01   CheckClassEquip
        bcc     @next
        jsr     ShMark
        pha
        lda     SH_K
        longa
        and     #$00ff
        tax
        shorta
        pla
        sta     SH_MARK,x
@x:     rts

; [ the party's attack and defense now: SH_NOW (nothing changes it here) ]

ShNow:
        ldx     #$ffff
        stx     SH_LAST
        lda     #5
        sta     SH_NEXT
        stz     $57
@c:     lda     $57
        jsr01   GetCharID
        beq     @n
        stx     $60
        stx     $e5
        lda     $57
        jsl     UpdateEquip_ext
        jsr     ShNowAt
        ldy     #$001d
        lda     ($60),y
        sta     f:SH_NOW,x
        ldy     #$002a
        lda     ($60),y
        sta     f:SH_NOW+1,x
@n:     inc     $57
        lda     $57
        cmp     #5
        bne     @c
        rts
; x = character $57's place in SH_NOW
ShNowAt:
        lda     $57
        jmp     I9SlotX

; the party's k-th from the left (the main menu's order): its place
ShWho:
        xba                             ; (Fat Chocobo: the party's own order)
        lda     SH_FAT
        beq     :+
        xba
        rts
:       xba
        longa
        and     #$00ff
        tax
        shorta
        lda     f:CharOrderTbl,x
        rts

; [ one character ($57, $60): a = 1 equal, 2 more, 3 less ]

ShMark:
        jsr     ShNowAt
        lda     SH_CASE
        cmp     #4
        bcc     :+
        cmp     #7
        beq     :+
        lda     f:SH_NOW,x
        bra     :++
:       lda     f:SH_NOW+1,x
:       sta     SH_CUR
        longa                           ; the record kept
        ldy     #0
        ldx     #0
:       lda     ($60),y
        sta     f:E9_SAV,x
        inx2
        iny2
        cpy     #64
        bne     :-
        shorta
        stz     SH_TWO
        stz     SH_OFF
        lda     SH_CASE
        cmp     #4
        bcs     @hands
; helmet, armor, arms
        pha
        clc
        adc     #$30 - 1
        jsr     E9Y
        lda     SH_ID
        sta     ($60),y
        pla
        dec
        longa
        and     #$00ff
        tax
        shorta
        ldy     #$003a                  ; bit 8 of the id
        lda     f:E9Bits,x
        eor     #$ff
        and     ($60),y
        sta     ($60),y
        lda     SH_ID+1
        beq     @value1
        lda     f:E9Bits,x
        ora     ($60),y
        sta     ($60),y
@value1:
        jmp     @value
@hands: cmp     #8
        bcc     :+
        jmp     @bow
:       cmp     #5
        beq     @both
        pha
        jsr     ShBow                   ; a bow or arrows go off
        pla
        bcc     @nobow
        inc     SH_OFF
        jsr     ShClr1
        jsr     ShClr2
        cmp     #7                      ; (a shield then: nothing in the hands)
        beq     @value1
@nobow: cmp     #4
        beq     @any
        cmp     #7
        beq     @shield
        jsr     ShHandOf                ; one hand, the good one
        beq     @right
        dec
        beq     @left
@any:   inc     SH_TWO                  ; any: the better one
@right: jsr     ShPut1
        bra     @value
@left:  jsr     ShPut2
        bra     @value
@shield:
        jsr     ShHandOf                ; the other hand
        beq     @left
        dec
        beq     @right
        bra     @any
@both:  jsr     ShClr1                  ; two hands
        jsr     ShClr2
        jsr     ShHandOf
        beq     @right
        dec
        beq     @left
        inc     SH_OFF
        bra     @any
@bow:   ldy     #$0035                  ; in place of its like
        jsr     ShWorn
        cmp     SH_CASE
        beq     @left
        ldy     #$0033
        jsr     ShWorn
        cmp     SH_CASE
        beq     @right
        jsr     ShClr2
        inc     SH_OFF
        bra     @any
@value: jsr     ShStat
        sta     SH_NEW
        lda     SH_TWO
        beq     @cmp
        ldy     #$0033                  ; the first hand as it was, or empty
        lda     SH_OFF
        beq     :+
        jsr     ShClr1
        bra     :++
:       longa
        lda     f:E9_SAV+$33
        sta     ($60),y
        shorta
:       jsr     ShPut2
        jsr     ShStat
        cmp     SH_NEW
        bcc     @cmp
        sta     SH_NEW
@cmp:   longa
        ldy     #0
        ldx     #0
:       lda     f:E9_SAV,x
        sta     ($60),y
        inx2
        iny2
        cpy     #64
        bne     :-
        shorta
        lda     SH_NEW
        cmp     SH_CUR
        beq     @eq
        bcc     @less
        lda     #2
        rts
@less:  lda     #3
        rts
@eq:    lda     #1
        rts

; the attack, or the defense, now
ShStat:
        lda     $57
        jsl     UpdateEquip_ext
        ldy     #$001d
        lda     SH_CASE
        cmp     #4
        bcc     @def
        cmp     #7
        bne     @get
@def:   ldy     #$002a
@get:   lda     ($60),y
        rts

; the good hand: 0 right, 1 left, 2 both
ShHandOf:
        lda     ($60)
        and     #$c0
        cmp     #$80
        beq     @r
        cmp     #$40
        beq     @l
        lda     #2
        rts
@l:     lda     #1
        rts
@r:     lda     #0
        rts

ShPut1: ldy     #$0033
        bra     ShPut
ShPut2: ldy     #$0035
ShPut:  lda     SH_ID
        sta     ($60),y
        iny
        lda     SH_ID+1
        lsr
        ror
        and     #$80
        ora     #1
        sta     ($60),y
        rts
ShClr1: ldy     #$0033
        bra     ShClr
ShClr2: ldy     #$0035
ShClr:  pha
        lda     #0
        sta     ($60),y
        iny
        sta     ($60),y
        pla
        rts

; the case of the item in hand y ($33 / $35)
ShWorn: lda     ($60),y
        beq     @none
        sta     E9_TMP
        iny
        lda     ($60),y
        asl
        lda     #0
        rol
        sta     E9_TMP+1
        ldx     E9_TMP
        cpx     #$0155
        bcs     @none
        lda     f:ShopCase9,x
        rts
@none:  lda     #0
        rts

; carry set: a bow or arrows in a hand
ShBow:  ldy     #$0033
        jsr     ShWorn
        cmp     #8
        bcs     :+
        ldy     #$0035
        jsr     ShWorn
        cmp     #8
:       rts

; ------------------------------------------------------------------------------

; [ hands, arrows, party, marks ]

ShSprites:
        lda     #$30
        sta     $3f
        lda     SH_BAR                  ; the bar's hand (none blinks here, as on Advance)
        longa
        and     #$00ff
        asl
        tax
        lda     f:ShBarPos,x
        tax
        shorta
        ldy     #$0300
        lda     SH_MODE
        beq     :+
        ldy     #$0304
:       jsr01   DrawCursor
@list:  lda     SH_MODE
        bne     :+
        rts
:       cmp     #SHM_BUYQ
        beq     @panel                  ; (the panel is over the list)
        jsr     ShRow                   ; the list's
        sec
        sbc     SH_TOP
        sta     SH_LEFT
        asl4
        clc
        adc     #63
        xba                             ; b: y
        lda     SH_MODE
        cmp     #SHM_SELL
        lda     #16
        bcc     :+
        lda     SH_POS
        lsr
        lda     #8
        bcc     :+
        lda     #120
:       tax
        ldy     #$0300
        lda     SH_MODE
        cmp     #SHM_SELLQ
        bne     :+
        lda     SH_LEFT                 ; (the rows still in view)
        cmp     #2
        bcs     @panel
        ldy     #$0308
:       jsr01   DrawCursor
@panel: lda     SH_MODE
        lsr
        bcs     @more                   ; (1, 3: a list)
        cmp     #1                      ; the panel's hand, the d-pad
        bne     :+
        ldx     #(63 << 8) | 16
        lda     #96
        bra     :++
:       ldx     #(111 << 8) | 16
        lda     #144
:       sta     $04b1
        sta     $04b5
        clc
        adc     #8
        sta     $04b9
        sta     $04bd
        ldy     #$0300
        jsr01   DrawCursor
        lda     #24
        sta     $04b0
        sta     $04b8
        lda     #32
        sta     $04b4
        sta     $04bc
        lda     #$7c
        sta     $04b2
        inc
        sta     $04b6
        inc
        sta     $04ba
        inc
        sta     $04be
        lda     #$33
        sta     $04b3
        sta     $04b7
        sta     $04bb
        sta     $04bf
        bra     @party
@more:  lda     SH_TOP                  ; more rows above / below
        beq     :+
        lda     #52
        ldx     #$b100
        ldy     #$0480
        jsr     ShArrow
:       lda     SH_MODE
        cmp     #SHM_SELL
        beq     @bag
        lda     SH_TOP
        clc
        adc     #SH_ROWS
        cmp     SH_N
        bcs     @party
        lda     #128
        bra     :+
@bag:   lda     SH_TOP
        cmp     #24 - SH_SROWS
        bcs     @party
        lda     #176
:       ldx     #$3100
        ldy     #$0484
        jsr     ShArrow
@party: lda     SH_MODE
        cmp     #SHM_SELL
        bcc     :+
        rts
:       lda     #$20
        sta     $c1
        lda     SH_K
        pha
        stz     SH_K
@c:     lda     SH_K
        jsr     ShWho
        sta     $1d
        lda     SH_K                    ; x = 24 + 48 * k
        asl
        adc     SH_K
        asl4
        adc     #24
        sta     $1f
        lda     #148
        sta     $20
        jsr     ShMember
        inc     SH_K
        lda     SH_K
        cmp     #5
        beq     :+
        jmp     @c
:       pla
        sta     SH_K
        rts

; [ character $1d at $1f, $20 with its mark (SH_MARK, SH_K) ]

ShMember:
        stz     $1e
        lda     SH_K
        longa
        and     #$00ff
        tax
        shorta
        lda     SH_MARK,x
        beq     @draw
        cmp     #4                      ; (Namingway: only the step)
        beq     @step
        pha
        lda     SH_K                    ; its mark: sprite $488 + 4 k
        asl2
        clc
        adc     #$88
        sta     E9_TMP
        lda     #$04
        sta     E9_TMP+1
        ldy     E9_TMP
        lda     $1f
        sec
        sbc     #10
        sta     a:$0000,y
        pla
        longa
        and     #$00ff
        tax
        shorta
        lda     $20
        clc
        adc     f:ShMarkY-1,x
        sta     a:$0001,y
        lda     f:ShMarkTile-1,x
        sta     a:$0002,y
        lda     #$33
        sta     a:$0003,y
@step:  lda     SH_T                    ; who can wear it: a pose every 32
        and     #$20
        bne     @draw
        lda     #8
        sta     $1e
@draw:  jsr01   DrawCharSprite
        rts

; zero set: a waiting hand is off (2 frames on, 2 off; x, y kept)
ShBlink:
        lda     SH_T
        and     #$02
        rts

; the same where Advance has 3 on, 3 off (the Fat Chocobo, Namingway)
ShBlink3:
        lda     SH_T
        sec
:       sbc     #6
        bcs     :-
        adc     #3                      ; (-6..-1: carry set from the fourth)
        lda     #0
        rol
        rts

; [ an arrow at line a (x: its attribute << 8, y: the sprite): light 16 of 24
;   frames ]

ShArrow:
        sta     a:$0001,y
        lda     SH_MODE
        cmp     #SHM_SELL
        lda     #84
        bcc     :+
        lda     #124
:       sta     a:$0000,y
        longa
        txa
        shorta
        xba
        sta     a:$0003,y
        lda     SH_T
:       cmp     #24
        bcc     :+
        sbc     #24
        bra     :-
:       cmp     #16
        lda     #$76
        adc     #0
        sta     a:$0002,y
        rts

ShMarkY:        .byte   10, 0, 16               ; =, up, down
ShMarkTile:     .byte   $7b, $79, $7a
ShBarPos:       .word   $1f10, $1f58, $2758     ; (y << 8) | x: 16 left of the word, level with its top

; the signs drawn for this port: a line, up, down, "=", the d-pad (four tiles)
ShGfx:
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$7e
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$00,$18,$18,$3c,$3c,$7e,$7e,$ff,$00,$ff,$00,$00,$00,$00
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$00,$ff,$00,$81,$00,$42,$00,$24,$00,$18,$00,$00,$00,$00
        .byte   $00,$00,$00,$00,$7e,$00,$3c,$00,$18,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$00,$fe,$00,$fe,$00,$00,$00,$00,$00,$fe,$00,$fe,$00,$00
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$07,$00,$07,$00,$07,$00,$07,$00,$07,$00,$ff,$00,$ff,$00,$ff
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$e0,$00,$e0,$00,$e0,$00,$e0,$00,$e0,$00,$ff,$00,$ff,$00,$ff
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$ff,$00,$ff,$00,$ff,$00,$07,$00,$07,$00,$07,$00,$07,$00,$07
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$ff,$00,$ff,$00,$ff,$00,$e0,$00,$e0,$00,$e0,$00,$e0,$00,$e0
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00

ShTWelcome:
        .word   bg_pos 3,1, .loword(ShSWelcome)
        .word   $ffff
ShTBar: .word   bg_pos 4,4, .loword(ShSBuy)
        .word   bg_pos 13,4, .loword(ShSSell)
        .word   bg_pos 13,5, .loword(ShSExit)
        .word   bg_pos 24,5, .loword(ShSGil)
        .word   $ffff
ShTFull:
        .word   bg_pos 9,13, .loword(ShSFull1)
        .word   bg_pos 9,14, .loword(ShSFull2)
        .word   bg_pos 12,15, .loword(ShSFull3)
        .word   $ffff
ShTPoor:
        .word   bg_pos 9,14, .loword(ShSPoor)
        .word   $ffff
; (rows from the panel's first line)
ShHelp: .word   bg_pos 16,2, .loword(ShSGil)
        .word   bg_pos 6,4, .loword(ShSUp)
        .word   bg_pos 6,5, .loword(ShSDown)
        .word   bg_pos 13,4, .loword(ShSRight)
        .word   bg_pos 13,5, .loword(ShSLeft)
        .word   $ffff

ShTypes:        .word   .loword(ShSWeapons), .loword(ShSArmor), .loword(ShSItems)
ShSWeapons:     .byte   SH9_WEAPONS_STR,0
ShSArmor:       .byte   SH9_ARMOR_STR,0
ShSItems:       .byte   SH9_ITEMS_STR,0
ShSWelcome:     .byte   SH9_WELCOME_STR,0
ShSBuy:         .byte   SH9_BUY_STR,0
ShSSell:        .byte   SH9_SELL_STR,0
ShSExit:        .byte   SH9_EXIT_STR,0
ShSGil:         .byte   SH9_GIL_STR,0
ShSQuantity:    .byte   SH9_QUANTITY_STR,0
ShSEquipped:    .byte   SH9_EQUIPPED_STR,0
ShSUp:          .byte   SH9_UP_STR,0
ShSDown:        .byte   SH9_DOWN_STR,0
ShSRight:       .byte   SH9_RIGHT_STR,0
ShSLeft:        .byte   SH9_LEFT_STR,0
ShSFull1:       .byte   SH9_FULL1_STR,0
ShSFull2:       .byte   SH9_FULL2_STR,0
ShSFull3:       .byte   SH9_FULL3_STR,0
ShSPoor:        .byte   SH9_POOR_STR,0
.popseg

; bank $01: the windows
ShMsg1Window:   def_window 1,0,19,1
ShTypeWindow:   def_window 22,0,7,1
ShBarWindow:    def_window 1,3,19,2
ShGilWindow:    def_window 22,3,7,2
ShMsgWindow:    def_window 1,3,28,23
ShBlankWindow:  def_window 1,7,28,19
ShListWindow:   def_window 1,7,19,8
ShQtyWindow:    def_window 22,7,7,8
ShPartyWindow:  def_window 1,17,28,4
ShDescWindow:   def_window 1,23,28,3
ShBagWindow:    def_window 1,7,28,14
ShBag2Window:   def_window 1,7,28,4
ShList2Window:  def_window 1,13,19,8
ShQty2Window:   def_window 22,13,7,8
