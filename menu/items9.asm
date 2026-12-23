; +----------------------------------------------------------------------------+
; | file: menu/items9.asm                                                      |
; |                                                                            |
; | description: FF4 Ultimate W3 L3: Advance's Items screen                    |
; |                                                                            |
; | "Use / Sort / Trash" and "Items" on top, nine rows of two items, the      |
; | item's description at the bottom. The list opens at once; B goes up to    |
; | the bar, B again leaves. Use: A picks an item, A on it again uses it, on  |
; | another swaps them. Sort: Advance's order (ItemOrder9). Trash: the same   |
; | picking, A twice throws the item away (not the key items). A target is    |
; | chosen on the party's blocks, and the screen stays while any is left.     |
; | In place of item.asm's ItemMenu / SelectItem / DrawItemDesc.              |
; | docs/w3_extras_menus_plan.md L3.                                          |
; +----------------------------------------------------------------------------+

; BG1: the list (scrolls); BG2 (high priority): the bar, the title, the
; list's frame, the description; BG3: the party's blocks (target)

I9_MODE         = $1b90                 ; 0 use, 1 sort, 2 trash
I9_BAR          = $1b91                 ; 1: the cursor is in the bar
I9_T            = $1b92                 ; frames
I9_DIRTY        = $1b93                 ; BG2 to send
I9_TMP          = $1b94                 ; 2
I9_ID           = $1b96                 ; 2
I9_BANK         = $1b98
I9_BUF          = $7fad90               ; 96: the sorted inventory
I9_ROWS         = 9
I9_TOPMAX       = 24 - I9_ROWS
I9_ARROW        = $5760                 ; OBJ tiles $176-$177 (after Config's)

; call a routine of bank $01 that ends in rts (all registers and flags kept)
.macro jsr01 addr
        phk
        pea     .loword(*+9)            ; (after the jml, - 1: no label, which
        pea     .loword(Rtl01-1)        ; would end the @ labels' scope)
        jml     addr
.endmacro

Rtl01           = B9W_Dec7+3            ; an rtl in bank $01

.pushseg
.segment "ex_menu2"

.a8
.i16
ItemMenu9:
        jsr     I9Run
        rtl

I9Run:
        jsr     I9Drop                  ; the SNES's Sort and Trash items
        lda     $1b1a                   ; (the SNES showed ten rows)
        cmp     #I9_TOPMAX + 1
        bcc     :+
        lda     #I9_TOPMAX
        sta     $1b1a
:       lda     $1b23
        cmp     #I9_ROWS
        bcc     :+
        lda     #I9_ROWS - 1
        sta     $1b23
:       stz     $1b19
        stz     $1b1f
        stz     I9_MODE
        stz     I9_BAR
        inc     $1bc9
        ldx     #$ce|($ea<<8)           ; items $ce-$ea valid (consumables)
        stx     $1b1d
        jsr     I9ShowList
@loop:  jsr     I9Frame
        lda     I9_BAR
        bne     @bar
        jsr     I9List
        bra     @loop
@bar:   jsr     I9Bar
        bcc     @loop
; leave: the main menu again (also equip9.asm)
I9Leave:
        stz     $1bc9
        stz     $86
        jsr01   DrawMainMenu
        jsr01   ClearBG1Tiles
        jsr01   ClearBG2Tiles
        jsr     I9Off
        jsr01   TfrBG1Tiles
        jsr01   TfrBG2Tiles
        jsr01   TfrBG3Tiles
        jsr01   TfrBG4Tiles
        jsr01   ResetBGScroll
        lda     #$1f
        jmp     I9Party                 ; the portraits; screen on

; [ screen off (in vblank) / on ]

I9Off:
        lda     #$80
        sta     $88
        jsr01   WaitVblank
        rts

; a: the main screen
I9On:
        sta     f:hTM
        jsr01   UpdateScrollRegs_far
        jsr01   TfrSprites
        lda     #$0f
        sta     $88
        jsr01   WaitVblank
        rts

; [ the party's portraits; screen on with main screen a ]

I9Party:
        pha
        jsr01   ResetSprites
        jsr01   DrawAllPortraits
        pla
        bra     I9On

; [ draw the list screen and show it ]

I9ShowList:
        jsr     I9Free
        jsr     I9DrawList
        jsr     I9DrawTop
        jsr     I9Off
        jsr     I9SendFree
        jsr01   TfrBG1Tiles
        jsr01   TfrBG2Tiles
        stz     I9_DIRTY
        jsr     I9Arrows
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        jsr     I9Scroll
        lda     #$13                    ; BG1, BG2, sprites
        jmp     I9On

; [ free the main menu's text tiles (drawn again on leaving): a full list
;   would take tiles in use, there being 16 blocks for all ]

I9Free:
        jsr01   ClearBG3Tiles
        jsr01   ClearBG4Tiles
        rts

; ... and their maps, not shown now (screen off)
I9SendFree:
        jsr01   TfrBG3Tiles
        jsr01   TfrBG4Tiles
        rts

; [ BG1's scroll: the first row shown on the screen's line 4 ]

I9Scroll:
        longa
        lda     $1b1a
        and     #$00ff
        asl4
        sec
        sbc     #24
        sta     $93
        sta     $1ba5
        shorta
        rts

; [ the list: 48 slots in BG1's buffer ]

I9DrawList:
        jsr01   SelectClearBG1
        ldy     #.loword(I9ListWindow)
        jsr01   DrawWindow
        ldx     #$1440
        stx     $5a
        lda     #48
        sta     $e1
        jsr01   DrawItemList
        rts

; the list changed: draw and send it
I9Redraw:
        jsr     I9DrawList
        jsr01   TfrBG1TilesVblank
        bra     I9DrawTop

; [ BG2: the windows, the labels, the description of the cursor's item ]

I9DrawTop:
        jsr01   SelectClearBG2
        ldy     #.loword(I9BarWindow)
        jsr01   DrawWindow
        ldy     #.loword(I9TitleWindow)
        jsr01   DrawWindow
        ldy     #.loword(I9FrameWindow)
        jsr01   DrawWindow
        ldy     #.loword(I9DescWindow)
        jsr01   DrawWindow
        longa                           ; the frame's inside: see-through
        ldx     #$a600 + bg_pos 2,4
        lda     #18
        sta     I9_TMP
@row:   ldy     #28
        lda     $a600                   ; (a cell outside the windows)
@cell:  sta     a:$0000,x
        inx2
        dey
        bne     @cell
        txa
        clc
        adc     #8
        tax
        dec     I9_TMP
        bne     @row
        shorta
        ldy     #.loword(I9SUse)
        ldx     #bg_pos 4,1
        jsr     I9Str
        ldy     #.loword(I9SSort)
        ldx     #bg_pos 9,1
        jsr     I9Str
        ldy     #.loword(I9STrash)
        ldx     #bg_pos 14,1
        jsr     I9Str
        ldy     #.loword(I9SItems)
        ldx     #bg_pos 23,1
        jsr     I9Str
        inc     I9_DIRTY
        lda     I9_BAR
        beq     :+
@none:  rts
:       jsr     I9Slot
        lda     a:$1441,x
        ora     a:$1440,x
        beq     @none
        jsr     I9GetId
        longa
        lda     I9_ID
        asl
        adc     I9_ID
        tax
        lda     f:ItemDescAll,x
        tay
        shorta
        lda     f:ItemDescAll+2,x
        ldx     #bg_pos 3,24            ; (Advance: from the first line)
        ; fall through

; [ lines of text at a:y, each with its $00, to $ff: from x (bg_pos) down ]

I9Lines:
        sta     I9_BANK
        stx     I9_TMP
@line:  phb
        lda     I9_BANK
        pha
        plb
        lda     a:$0000,y
        plb
        cmp     #$ff
        beq     @end
        phy
        ldx     I9_TMP
        lda     I9_BANK
        jsr     B9RowFar
        longa
        lda     I9_TMP
        clc
        adc     #$0040
        sta     I9_TMP
        shorta
        ply                             ; the next line
        phb
        lda     I9_BANK
        pha
        plb
:       lda     a:$0000,y
        iny
        cmp     #0
        bne     :-
        plb
        bra     @line
@end:   rts

; [ the string y of this bank at x (bg_pos), one row ]

I9Str:
        lda     #^I9SUse
        jmp     B9RowFar

; [ the cursor's slot: x = slot * 2 (a: slot) ]

I9Slot:
        lda     $1b23
        clc
        adc     $1b1a
        asl
        adc     $1b22
; slot a -> x = a * 2
I9SlotX:
        longa
        and     #$00ff
        asl
        tax
        lsr
        shorta
        rts

; [ the item of slot x: I9_ID = its 9-bit id ]

I9GetId:
        lda     a:$1440,x
        sta     I9_ID
        lda     a:$1441,x
        asl
        lda     #0
        rol
        sta     I9_ID+1
        rts

; [ one frame: cursors, arrows, what is to be sent, the buttons ]

I9Frame:
        jsr     I9Cursors
        jsr01   TfrSpritesVblank
        lda     I9_DIRTY
        beq     :+
        jsr01   TfrBG2Tiles
        stz     I9_DIRTY
:       jsr01   UpdateScrollRegs_far
        inc     I9_T
        jsr01   UpdateCtrlMenu
        rts

I9Cursors:
        lda     #$30                    ; over BG2
        sta     $3f
; the list's
        lda     I9_BAR
        beq     :+
        ldy     #$0300
        jsr01   HideCursor
        bra     @pick
:       lda     $1b23
        asl4
        clc
        adc     #38
        xba
        lda     $1b22
        beq     :+
        lda     #$70 - 4
:       clc
        adc     #4
        tax
        ldy     #$0300
        jsr01   DrawCursor
@pick:  lda     $1b19                   ; the picked item's, 4 pixels right
        beq     @nopick
        lda     $1b25
        sec
        sbc     $1b1a
        cmp     #I9_ROWS                ; (off the list: hidden)
        bcs     @nopick
        asl4
        clc
        adc     #38
        xba
        lda     $1b24
        beq     :+
        lda     #$70 - 4
:       clc
        adc     #8
        tax
        ldy     #$0310
        jsr01   DrawCursor
        bra     @bar
@nopick:
        ldy     #$0310
        jsr01   HideCursor
@bar:   lda     I9_BAR                  ; the bar's: blinks (2 frames on, 2
        bne     :+                      ; off) while in the list
        lda     I9_T
        and     #$02
        beq     :+
        ldy     #$0304
        jsr01   HideCursor
        bra     @arrow
:       lda     #6
        xba
        lda     #0
        ldx     #0
        lda     I9_MODE
        beq     :+
        ldx     #1
        dec
        beq     :+
        ldx     #2
:       lda     f:I9BarX,x
        tax                             ; (b: y)
        ldy     #$0304
        jsr01   DrawCursor
@arrow: lda     #$ff                    ; the arrows: 16 of 24 frames
        sta     $0340
        sta     $0344
        lda     #$f0
        sta     $0341
        sta     $0345
        lda     I9_T
:       cmp     #24
        bcc     :+
        sbc     #24
        bra     :-
:       sta     I9_T
        cmp     #16
        lda     #$76                    ; tile $176, off: $177
        adc     #0
        sta     $0342
        sta     $0346
        lda     #$b1                    ; up: flipped
        sta     $0343
        lda     #$31
        sta     $0347
        lda     $1b1a
        beq     :+
        lda     #124
        sta     $0340
        lda     #24
        sta     $0341
:       lda     $1b1a
        cmp     #I9_TOPMAX
        bcs     :+
        lda     #124
        sta     $0344
        lda     #176
        sta     $0345
:       rts

; [ the bar: carry set to leave ]

I9Bar:
        lda     $01
        and     #JOY_RIGHT
        beq     :++
        lda     I9_MODE
        inc
        cmp     #3
        bcc     :+
        lda     #0
:       sta     I9_MODE
:       lda     $01
        and     #JOY_LEFT
        beq     :++
        lda     I9_MODE
        dec
        bpl     :+
        lda     #2
:       sta     I9_MODE
:       lda     $00
        and     #JOY_A
        beq     @b
        lda     I9_MODE
        cmp     #1
        beq     @sort
        stz     I9_BAR                  ; Use, Trash: into the list
        jsr     I9DrawTop
        clc
        rts
@sort:  jsr     I9Sort
        jsr     I9Redraw
        jsr01   CureSfx
        clc
        rts
@b:     lda     $01
        and     #JOY_B
        beq     :+
        sec
        rts
:       clc
        rts

; [ the list ]

I9List:
        jsr     I9Slot
        pha
        lda     $01                     ; left: the right item of the row
        and     #JOY_LEFT               ; above from the left column
        beq     @r
        lda     $1b22
        beq     :+
        stz     $1b22
        bra     @r
:       lda     $1b23
        ora     $1b1a
        beq     @r
        inc     $1b22
        bra     @u2
@r:     lda     $01
        and     #JOY_RIGHT
        beq     @u
        lda     $1b22
        bne     :+
        inc     $1b22
        bra     @u
:       lda     $1b23
        clc
        adc     $1b1a
        cmp     #23
        bcs     @u
        stz     $1b22
        bra     @d2
@u:     lda     $01
        and     #JOY_UP
        beq     @d
@u2:    lda     $1b23
        beq     :+
        dec     $1b23
        bra     @moved
:       lda     $1b1a
        beq     @moved
        dec     $1b1a
        ldx     #$fffe
        bra     @scroll
@d:     lda     $01
        and     #JOY_DOWN
        beq     @moved
@d2:    lda     $1b23
        cmp     #I9_ROWS - 1
        bcs     :+
        inc     $1b23
        bra     @moved
:       lda     $1b1a
        cmp     #I9_TOPMAX
        bcs     @moved
        inc     $1b1a
        ldx     #$0002
@scroll:
        jsr     I9Slide                 ; (keeps scrolling while held)
        pla
        jsr     I9DrawTop
        jsr     I9Frame
        lda     $01
        bne     :+
        lda     $03
        and     #JOY_UP|JOY_DOWN
        sta     $01
:       jmp     I9List
@moved: jsr     I9Slot
        cmp     1,s
        beq     :+
        jsr     I9DrawTop
:       pla
        lda     $00
        and     #JOY_A
        beq     @b
        lda     $1b19
        bne     @two
        lda     $1b1a                   ; pick it
        clc
        adc     $1b23
        sta     $1b25
        lda     $1b22
        sta     $1b24
        inc     $1b19
        rts
@two:   jsr     I9Slot
        pha
        lda     $1b25
        asl
        adc     $1b24
        jsr     I9SlotX
        cmp     1,s
        beq     @same
        stx     I9_TMP                  ; another: swap or put together
        pla
        jsr     I9SlotX
        txy
        ldx     I9_TMP
        stz     $1b19
        jsr     I9Swap
        jmp     I9Redraw
@same:  pla
        stz     $1b19
        lda     a:$1441,x
        ora     a:$1440,x
        beq     I9No
        lda     I9_MODE
        beq     I9Use
        bra     I9Trash
@b:     lda     $01
        and     #JOY_B
        beq     @x
        lda     $1b19
        beq     :+
        stz     $1b19
        rts
:       inc     I9_BAR
        jmp     I9DrawTop
@x:     rts

I9No:   jsr01   ErrorSfx
        rts

; [ throw the item of slot x away ]

I9Trash:
        jsr     I9GetId
        longa
        lda     I9_ID
        ldy     #0
:       phx
        tyx
        cmp     f:I9Keep,x              ; first, last + 1
        bcc     @next
        cmp     f:I9Keep+2,x
        bcs     @next
        plx
        shorta
        bra     I9No
@next:  plx
        iny4
        cpy     #I9KeepEnd - I9Keep
        bne     :-
        stz     a:$1440,x
        shorta
        jmp     I9Redraw

; [ use the item of slot x ]

I9Use:
        lda     a:$1441,x
        bpl     @snes
        jsl     MenuUse9                ; ids $100+: Megalixir
        bcc     I9No
        jsr01   CureSfx
        jmp     I9Redraw
@snes:  lda     a:$1440,x
        cmp     #$ed                    ; whistle
        bne     :++
        dec     a:$1441,x
        bne     :+
        stz     a:$1440,x
:       jsr01   FatChocoWhistle         ; (does not come back)
:       cmp     #$ce
        bcc     I9No
        cmp     #$eb
        bcs     I9No
        sta     $1b3b
        stx     $1b3c
        cmp     #$de                    ; alarm, tent...: no target
        beq     @now
        cmp     #$e2
        bcc     I9Target
@now:   jsr01   UseItem                 ; (or leaves the menu)
        stz     $1a82
        jmp     I9Redraw

; [ use it on characters, while any is left ]

I9Target:
        lda     $e7
        pha
        lda     $1b3e
        sta     $e7
        jsr01   DrawAllCharBlocks
        jsr     I9DrawTarget
        jsr     I9Off
        jsr01   TfrBG3Tiles
        jsr01   TfrBG2Tiles
        jsr01   ResetBGScroll
        lda     #$16                    ; BG2, BG3, sprites
        jsr     I9Party
@loop:  lda     #$30
        sta     $3f
        jsr01   SelectChar
        lda     $e8
        bmi     @out
        jsr01   UseItem
        stz     $1a82
        lda     $1b3b
        cmp     #$d4                    ; toad, mini: their portraits
        bcc     :+
        jsr01   LoadPortraits
:       jsr01   DrawAllCharBlocks
        jsr     I9Left
        jsr01   TfrBG3TilesVblank
        jsr01   TfrBG2TilesVblank
        ldx     $1b3c
        lda     a:$1441,x
        bne     @loop
        jsr01   WaitKeypress            ; the last one
@out:   lda     $e7
        sta     $1b3e
        pla
        sta     $e7
        jmp     I9ShowList

; [ the target windows' buttons (also mag9.asm) ]

I9TButtons:
        jsr     B9BtnOff                ; (A) Confirm, (B) Cancel
        lda     #24
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #26
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_B)
        jsr     B9Button
        rts

I9DrawTarget:
        jsr01   SelectClearBG2
        ldy     #.loword(I9TWin1)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin2)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin3)
        jsr01   DrawWindow
        ldy     #.loword(I9TWin4)
        jsr01   DrawWindow
        ldy     #.loword(I9STarget)
        ldx     #bg_pos 22,1
        jsr     I9Str
        ldy     #.loword(I9SLeft)
        ldx     #bg_pos 22,5
        jsr     I9Str
        jsr     I9TButtons
        ldy     #.loword(I9SConfirm)
        ldx     #bg_pos 24,24
        jsr     I9Str
        ldy     #.loword(I9SCancel)
        ldx     #bg_pos 24,26
        jsr     I9Str
        lda     $1b3b                   ; the item's name
        longa
        and     #$00ff
        sta     I9_TMP
        asl
        adc     I9_TMP
        tax
        lda     f:LongItemName,x
        sta     f:ML_PTR
        lda     f:LongItemName+2,x
        and     #$00ff
        sta     f:ML_PTR+2
        shorta
        lda     #$ff
        sta     f:ML_N
        ldx     #.loword(ML9_LINE)      ; (8 cells at most: main9.asm)
        jsr     ML9Copy
        ldx     #bg_pos 22,4
        lda     #^ML9_LINE
        ldy     #.loword(ML9_LINE)
        jsr     B9RowFar
        lda     $1b3b                   ; its description, line by line
        sec
        sbc     #$ce
        longa
        and     #$00ff
        asl
        tax
        lda     f:ItemDescT9,x
        tay
        shorta
        ldx     #bg_pos 22,9
        lda     #^ItemDescT9
        jsr     I9Lines
        ; fall through

; [ how many are left ]

I9Left:
        jsr01   SelectBG2
        ldx     $1b3c
        lda     a:$1441,x
        and     #$7f
        jsr01   HexToDec2
        sta     $a600 + bg_pos 28,5
        xba
        sta     $a600 + bg_pos 29,5
        rts

; [ swap the items of slots x (picked) and y (cursor), or add x's to y's ]

I9Swap:
        jsl     SameItemXY              ; all 9 bits
        bcc     @swap
        jsl     MergeQtyXY
        bcs     @swap
        sta     a:$1441,y
        longa
        stz     a:$1440,x
        shorta
        rts
@swap:  longa
        lda     a:$1440,x
        pha
        lda     a:$1440,y
        sta     a:$1440,x
        pla
        sta     a:$1440,y
        shorta
        rts

; [ Sort: the same items together (SortItems), then Advance's order ]

I9Sort:
        lda     #$63
        sta     $e3
        ldx     #$1440
        jsr01   SortItems
        longa
        ldx     #94
        lda     #0
:       sta     f:I9_BUF,x
        dex2
        bpl     :-
        ldy     #0                      ; y: the next place in I9_BUF
        ldx     #0
@id:    lda     f:ItemOrder9,x
        bmi     @rest
        phx
        jsr     I9Take                  ; every slot with it
        plx
        inx2
        bra     @id
@rest:  ldx     #0                      ; what the order does not name
:       lda     a:$1440,x
        beq     :+
        jsr     I9Put
:       inx2
        cpx     #96
        bne     :--
        ldx     #94
:       lda     f:I9_BUF,x
        sta     a:$1440,x
        dex2
        bpl     :-
        shorta
        rts

.a16
I9Take:
        cmp     #$0100                  ; as in the inventory: bit 8 in the
        bcc     :+                      ; quantity's bit 7
        eor     #$8100
:       sta     I9_ID
        ldx     #0
@s:     lda     a:$1440,x
        beq     @n
        and     #$80ff
        cmp     I9_ID
        bne     @n
        lda     a:$1440,x
        jsr     I9Put
@n:     inx2
        cpx     #96
        bne     @s
        rts

; a = slot x's word: to I9_BUF + y
I9Put:
        stz     a:$1440,x
        phx
        tyx
        sta     f:I9_BUF,x
        plx
        iny2
        rts
.a8

; [ drop the SNES's Sort ($fe) and Trash ($ff) entries ]

I9Drop:
        ldx     #0
@s:     lda     a:$1440,x
        cmp     #$fe
        bcc     @n
        lda     a:$1441,x
        bmi     @n
        stz     a:$1440,x
        stz     a:$1441,x
@n:     inx2
        cpx     #96
        bne     @s
        rts

; [ slide the list a row: 8 frames, x pixels each ]

I9Slide:
        stx     I9_TMP
        lda     #8
@f:     pha
        longa
        lda     $93
        clc
        adc     I9_TMP
        sta     $93
        sta     $1ba5
        shorta
        jsr     I9Cursors
        inc     I9_T
        jsr01   TfrSpritesVblank
        jsr01   UpdateScrollRegs_far
        pla
        dec
        bne     @f
        rts

; [ the arrows' tiles ]

I9Arrows:
        ldx     #I9_ARROW
        stx     $1d
        ldx     #.loword(I9ArrowGfx)
        stx     $1f
        lda     #^I9ArrowGfx
        sta     $21
        ldx     #64
        stx     $22
        jsr01   TfrVRAM
        rts

I9BarX: .byte   12, 52, 92             ; the bar's cursor

; the items Trash refuses, as Advance (tried with every id): first, last + 1
I9Keep: .word   $0019,$001a, $00c8,$00c9, $00ee,$00fc, $0116,$0126
        .word   $014a,$0151, $0153,$0155
I9KeepEnd:

I9SUse:         .byte   I9_USE_STR,0
I9SSort:        .byte   I9_SORT_STR,0
I9STrash:       .byte   I9_TRASH_STR,0
I9SItems:       .byte   ITEM_STR,0
I9STarget:      .byte   I9_TARGET_STR,0
I9SLeft:        .byte   I9_LEFT_STR,0
I9SConfirm:     .byte   CFG9_CONFIRM_STR,0
I9SCancel:      .byte   CFG9_CANCEL_STR,0

; a small arrow down (drawn for this port): white, and its dark phase
; (cursor palette: 2 white, 5 dark)
I9ArrowGfx:
        .byte   $ff,$00,$42,$3c,$24,$18,$18,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $ff,$00,$42,$00,$24,$00,$18,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$ff,$3c,$42,$18,$24,$00,$18,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$3c,$00,$18,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00

.popseg

; bank $01: the windows (DrawWindow reads them from there)
I9ListWindow:   def_window 1,0,28,48
I9BarWindow:    def_window 1,0,17,1
I9TitleWindow:  def_window 20,0,9,1
I9FrameWindow:  def_window 1,3,28,18
I9DescWindow:   def_window 1,23,28,3
I9TWin1:        def_window 21,0,8,1
I9TWin2:        def_window 21,3,8,2
I9TWin3:        def_window 21,7,8,14
I9TWin4:        def_window 21,23,8,3
