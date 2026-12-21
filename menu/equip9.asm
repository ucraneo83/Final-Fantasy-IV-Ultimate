; +----------------------------------------------------------------------------+
; | file: menu/equip9.asm                                                      |
; |                                                                            |
; | description: FF4 Ultimate W3 L4: Advance's Equipment screen                |
; |                                                                            |
; | "Equipment / Best Equip." and the title, the character with the five      |
; | slots and attack / defense / magic defense, the items that fit the slot   |
; | (best first, "Remove" last), the item's description. In the list each     |
; | value shows what it would become, with a green, red or white arrow.       |
; | L / R change the character; B: list -> slots -> bar -> main menu.         |
; | Best Equip. (measured on the GBA, 130 bags): everything off (no room in   |
; | the bag: nothing changes), then the best weapon, or the best arrows and   |
; | bow when arrows + bow / 2 beat it; the other hand; head, body, arms.      |
; | In place of equip.asm's EquipMenu. docs/w3_extras_menus_plan.md L4.       |
; +----------------------------------------------------------------------------+

; BG1: the windows and texts (nothing scrolls: the list is drawn again);
; BG2: the description

E9_MODE         = $1b90                 ; 0 the bar, 1 the slots, 2 the list
E9_BAR          = $1b91                 ; 0 Equipment, 1 Best Equip.
E9_T            = $1b92                 ; frames
E9_DIRTY        = $1b93                 ; to send: bit 0 BG1, bit 1 BG2
; ($1b28-$1b36: the SNES equip menu's cursors, not used by this one; items9's
;  I9_TMP-I9_BANK are in use by the description)
E9_POS          = $1b28                 ; the list's cursor (E9_N: Remove)
E9_TOP          = $1b29                 ; its first row shown
E9_N            = $1b2a                 ; 2: items in the list
E9_ROW          = $1b2c                 ; scratch: the row / slot drawn
E9_TMP          = $1b2d                 ; 2
E9_ID           = $1b2f                 ; 2: an item's 9-bit id
E9_KIND         = $1b31                 ; its kind (an SNES id)
E9_X            = $1b32                 ; 2: a buffer offset

E9_SAV          = $7fad90               ; 160: the record and the bag kept
E9_LIST         = $7fa800               ; 48 x 2: bag offsets, best first
E9_KEY          = $7fa860               ; 48 x 2: their sort keys
E9_PAL          = $7faec0               ; 32: OBJ palette 7 kept
E9_NEW          = $7faee0               ; 3: the values with the list's item
E9_BESTW        = $7faee4               ; 2: Best Equip.: weapon,
E9_BESTA        = $7faee6               ; 2: arrows,
E9_BESTB        = $7faee8               ; 2: bow (bag offsets; $ffff none)
E9_LR           = $7fae60               ; 8: the L and R cells, two each
E9_SLOT         = $7faeee               ; 1: $1b37 kept
E9_W            = $7faef0               ; 2: an item, as in the bag

E9_ARROWS       = $5780                 ; OBJ tiles $178-$17a

.pushseg
.segment "ex_menu2"

.a8
.i16
EquipMenu9:
        jsr     E9Run
        rtl

E9Run:
        stz     E9_MODE
        stz     E9_BAR
        stz     E9_POS
        stz     E9_TOP
        jsr01   SavePal1
        longa                           ; the arrows' palette
        ldx     #30
:       lda     $a1e0,x
        sta     f:E9_PAL,x
        lda     f:E9ArrowPal,x
        sta     $a1e0,x
        dex2
        bpl     :-
        shorta
        jsr     E9Show
@loop:  jsr     E9Frame
        lda     E9_MODE
        beq     @bar
        cmp     #1
        beq     @slots
        jsr     E9List
        bra     @loop
@slots: jsr     E9Slots
        bra     @loop
@bar:   jsr     E9Bar
        bcc     @loop
; leave
        jsr01   RestorePal1
        longa
        ldx     #30
:       lda     f:E9_PAL,x
        sta     $a1e0,x
        dex2
        bpl     :-
        shorta
        jmp     I9Leave

; [ the whole screen for character $e8 (screen off while it goes out) ]

E9Show:
        jsr     E9Char
        jsr     E9DrawAll
        jsr     I9Off
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        stz     E9_DIRTY
        jsr     I9Arrows
        ldx     #E9_ARROWS
        stx     $1d
        ldx     #.loword(E9ArrowGfx)
        stx     $1f
        lda     #^E9ArrowGfx
        sta     $21
        ldx     #96
        stx     $22
        jsr01   TfrVRAM
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        lda     #$30                    ; the portrait
        sta     $c1
        lda     $e8
        jsr01   CalcPortraitPos
        ldy     #$2020                  ; x 32, y 32
        lda     $60
        jsr01   DrawPortrait
        jsr     E9Char
        lda     #$13                    ; BG1, BG2, sprites
        jmp     I9On

; [ the character's record and up-to-date values ]

E9Char:
        lda     $e8
        jsr01   GetCharPtr
        stx     $60
        stx     $e5
        lda     $e8
        jsl     UpdateEquip_ext
        rts

E9SendBG1:
        ldx     #$6000
        stx     $1d
        ldx     #$b600
        stx     $1f
        lda     #$7e
        sta     $21
        ldx     #$0800
        stx     $22
        jsr01   TfrVRAM
        rts

; [ one frame ]

E9Frame:
        jsr     E9Cursors
        jsr01   TfrSpritesVblank
        lsr     E9_DIRTY
        bcc     :+
        jsr     E9SendBG1
:       lsr     E9_DIRTY
        bcc     :+
        jsr01   TfrBG2Tiles
:       stz     E9_DIRTY
        inc     E9_T
        jsr01   UpdateCtrlMenu
        rts

; ------------------------------------------------------------------------------

; [ draw everything ]

E9DrawAll:
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        ldy     #.loword(E9BarWindow)
        jsr01   DrawWindow
        ldy     #.loword(E9TitleWindow)
        jsr01   DrawWindow
        ldy     #.loword(E9CharWindow)
        jsr01   DrawWindow
        ldy     #.loword(E9ListWindow)
        jsr01   DrawWindow
        ldy     #.loword(E9DescWindow)
        jsr01   DrawWindow
        jsr     E9DrawLR                ; first: B9Button's tiles must be
                                        ; among the first 256
        longa
        lda     $b600 + bg_pos 2,0
        sta     f:E9_LR
        lda     $b600 + bg_pos 29,0
        sta     f:E9_LR+2
        lda     $b600 + bg_pos 2,1
        sta     f:E9_LR+4
        lda     $b600 + bg_pos 29,1
        sta     f:E9_LR+6
        shorta
        ldx     #0                      ; the fixed texts
@t:     lda     f:E9Texts+3,x
        cmp     #$ff
        beq     @tend
        phx
        longa
        lda     f:E9Texts+2,x
        tay
        lda     f:E9Texts,x
        tax
        shorta
        jsr     E9Str
        plx
        inx4
        bra     @t
@tend:  ldx     #0                      ; the texts that change: 8 cells of
@w:     longa                           ; tiles for each now, so a longer one
        lda     f:E9Wide,x              ; later takes no new ones
        bmi     @wend
        phx
        tax
        shorta
        ldy     #.loword(E9SWide)
        jsr     E9Str
        plx
        inx2
        bra     @w
@wend:  shorta
        lda     $1b37
        cmp     #5
        bcc     :+
        stz     $1b37
:       lda     ($60)                   ; the name, the good hand
        ldy     #bg_pos 3,8
        jsr01   DrawCharName
        jsr     E9Handed
        ldx     #bg_pos 3,11
        lda     #8
        jsr     E9Blank
        jsr     E9Str
        ; fall through

; [ what an item changes: slots, values, list ]

E9Redraw:
        jsr     E9DrawSlots
        jsr     E9Values
        jsr     E9Fill
        ; fall through

; [ y = the text of the character's good hand (also status9.asm) ]

E9Handed:
        lda     ($60)
        and     #$c0
        lsr5                            ; (word index)
        longa
        and     #$00ff
        tax
        lda     f:E9Hands,x
        tay
        shorta
        rts

; [ draw the L and R buttons (also status9.asm) ]

E9DrawLR:
        jsr     B9BtnPal
        lda     #B9_PAL_BUTTON
        sta     f:B9P_BTN
        lda     #2
        ldy     #.loword(B9L_L)
        jsr     E9Tag
        lda     #29
        ldy     #.loword(B9L_R)
        ; fall through

; [ a button on the top border, column a, letter y: one pixel down (the
;   screen hides the first), its last row in the cell below ]

E9Tag:
        pha
        phy
        stz     B9_LINE
        jsr     B9Button
        inc     B9_LINE
        ply
        lda     1,s
        jsr     B9Button
        lda     1,s
        jsr     E9Tile
        phx
        stz     B9_LINE
        lda     3,s
        jsr     E9Tile
        longa
        lda     f:$7fc00e,x             ; the last row
        pha
        txa
        clc
        adc     #12
        tax
        ldy     #7
:       lda     f:$7fc000,x
        sta     f:$7fc002,x
        dex2
        dey
        bne     :-
        lda     #$00ff                  ; white, on the border
        sta     f:$7fc002,x
        pla
        plx
        sta     f:$7fc000,x
        ldy     #7
        lda     #$ff00                  ; the window's colour
:       sta     f:$7fc002,x
        inx2
        dey
        bne     :-
        shorta
        pla
        rts

; [ x = the text tile of column a, line B9_LINE, in the VWF stage ($7fc000) ]

E9Tile:
        jsr     B9At
        longa
        txa
        clc
        adc     $29
        tax
        lda     a:$0000,x
        and     #$00ff
        asl4
        tax
        shorta
        rts

; [ the L and R buttons: not in the list ]

E9Buttons:
        longa
        lda     f:E9_LR
        tax
        lda     f:E9_LR+2
        tay
        lda     f:E9_LR+4
        sta     $b600 + bg_pos 2,1
        lda     f:E9_LR+6
        sta     $b600 + bg_pos 29,1
        lda     E9_MODE
        and     #$00ff
        cmp     #2
        bne     :+
        lda     $b600 + bg_pos 3,1      ; the window's blank
        sta     $b600 + bg_pos 2,1
        sta     $b600 + bg_pos 29,1
        lda     $b600 + bg_pos 3,0      ; the window's top border
        tax
        tay
:       stx     $b600 + bg_pos 2,0
        sty     $b600 + bg_pos 29,0
        shorta
        lda     #1
        tsb     E9_DIRTY
        rts

; [ the string y of this bank at x (bg_pos), one row, BG1 ]

E9Str:
        jsr01   SelectBG1
        lda     #^E9SWide
        jmp     B9RowFar

; [ blank a cells from x (bg_pos) in BG1; x, y kept ]

E9Blank:
        phx
        phy
        longa
        and     #$00ff
        tay
        lda     #$00ff
:       sta     $b600,x
        inx2
        dey
        bne     :-
        shorta
        ply
        plx
        rts

; [ the five slots ]

E9DrawSlots:
        stz     E9_ROW
@s:     jsr     E9Worn
        longa                           ; row 4 + 2 * slot
        lda     E9_ROW
        and     #$00ff
        asl_n   7
        clc
        adc     #bg_pos 18,4
        sta     E9_X
        shorta
        jsr     E9Item
        lda     E9_ROW                  ; the hands' arrows: how many
        cmp     #2
        bcs     @n
        lda     f:E9_W+1
        and     #$7f
        cmp     #2
        bcc     @n
        jsr     E9Qty
@n:     inc     E9_ROW
        lda     E9_ROW
        cmp     #5
        bne     @s
        rts

; [ the item worn in slot E9_ROW -> E9_W, as in the bag (id, quantity with
;   the id's bit 8 on bit 7) ]

E9Worn:
        lda     E9_ROW
        cmp     #2
        bcs     @armor
        asl
        clc
        adc     #$33                    ; hands: $33, $35
        jsr     E9Y
        longa
        lda     ($60),y
        bra     @w
@armor: longa
        and     #$00ff
        tax
        shorta
        lda     f:E9Bits-2,x            ; bit 8: in $3a
        ldy     #$003a
        and     ($60),y
        beq     :+
        lda     #$80
:       inc
        xba                             ; (b: quantity 1)
        lda     E9_ROW
        clc
        adc     #$30 - 2
        jsr     E9Y
        lda     ($60),y
        longa
@w:     sta     f:E9_W
        shorta
        lda     f:E9_W
        bne     :+
        sta     f:E9_W+1                ; an empty slot: 0
:       rts

; a -> y (b kept)
E9Y:    sta     E9_TMP
        stz     E9_TMP+1
        ldy     E9_TMP
        rts

; [ an item (E9_W) at E9_X: its icon and name; 9 + 3 cells blanked ]

.a8
E9Item:
        ldx     E9_X
        lda     #12
        jsr     E9Blank
        lda     f:E9_W
        bne     :+
        rts
:       sta     $43
        lda     f:E9_W+1
        asl
        lda     #0
        rol
        sta     f:$7fe1e8               ; mv_idhi (ex/items.asm)
        sta     E9_ID+1
        lda     $43
        sta     E9_ID
        jsl     MenuItemIcon
        ldx     E9_X
        sta     $b600,x
        lda     #0
        sta     f:$7fe1e8
        longa                           ; the name
        lda     E9_ID
        asl
        adc     E9_ID
        tax
        lda     f:LongItemName,x
        sta     f:ML_PTR
        lda     f:LongItemName+2,x
        and     #$00ff
        sta     f:ML_PTR+2
        shorta
        lda     #$ff
        sta     f:ML_N
        ldx     #.loword(ML9_LINE)      ; ("$02 8": 8 cells at most)
        jsr     ML9Copy
        jsr01   SelectBG1
        ldx     E9_X
        inx2
        ldy     #.loword(ML9_LINE)
        lda     #^ML9_LINE
        jmp     B9RowFar

; [ the quantity a after the name at E9_X ]

E9Qty:
        longa
        and     #$00ff
        jsr     B9Digits3
        ldx     E9_X
        lda     B9_STR+1
        sta     $b600+20,x
        lda     B9_STR+2
        sta     $b600+22,x
        rts

; [ attack, defense, magic defense; in the list also what they become ]

E9Values:
        ldx     #0
@v:     phx
        lda     f:E9Stat,x
        jsr     E9Y
        lda     ($60),y
        pha
        longa
        txa
        asl
        tax
        lda     f:E9StatPos,x
        sta     E9_X
        shorta
        pla
        jsr     E9Num
        plx
        phx
        longa
        lda     E9_X
        clc
        adc     #8
        sta     E9_X
        shorta
        lda     E9_MODE
        cmp     #2
        beq     :+
        ldx     E9_X
        lda     #3
        jsr     E9Blank
        bra     @n
:       lda     f:E9_NEW,x
        jsr     E9Num
@n:     plx
        inx
        cpx     #3
        bne     @v
        lda     #1
        tsb     E9_DIRTY
        rts

E9Num:
        longa
        and     #$00ff
        jsr     B9Digits3
        ldx     E9_X
        lda     B9_STR
        sta     $b600,x
        lda     B9_STR+1
        sta     $b602,x
        lda     B9_STR+2
        sta     $b604,x
        rts

; ------------------------------------------------------------------------------

; [ the list for the slot under the cursor: make it and draw it ]

E9Fill:
        lda     E9_MODE
        beq     E9DrawList              ; (the bar: an empty window)
        jsr     E9Build
        ; fall through

E9DrawList:
        stz     E9_ROW                  ; 0-5: the entry in the window
@e:     lda     E9_ROW                  ; its place
        longa
        and     #$00ff
        asl
        tax
        lda     f:E9ListPos,x
        sta     E9_X
        shorta
        lda     E9_MODE
        beq     @blank
        lda     E9_TOP
        asl
        clc
        adc     E9_ROW
        cmp     E9_N
        beq     @last
        bcs     @blank
        jsr     E9Entry
        longa
        lda     a:$1440,x
        sta     f:E9_W
        shorta
        jsr     E9Item
        lda     f:E9_W+1
        and     #$7f
        jsr     E9Qty
        bra     @next
@last:  lda     E9_MODE                 ; after the items: Remove
        cmp     #2
        bne     @blank
        ldx     E9_X
        lda     #12
        jsr     E9Blank
        ldy     #.loword(E9SRemove)
        jsr     E9Str
        bra     @next
@blank: ldx     E9_X
        lda     #12
        jsr     E9Blank
@next:  inc     E9_ROW
        lda     E9_ROW
        cmp     #6
        bne     @e
        lda     #1
        tsb     E9_DIRTY
        rts

; [ make the list for slot $1b37: E9_N entries, best first ]

E9Build:
        stz     E9_N
        stz     E9_N+1
        ldx     #0
@i:     lda     a:$1440,x
        beq     @next
        phx
        jsl     MenuSlotProxy           ; its kind
        sta     E9_KIND
        jsr01   CheckItemEquip
        plx
        bcc     @next
        phx
        jsr     E9Sort                  ; its key -> E9_TMP
        longa
        lda     E9_N                    ; before the first lower one
        asl
        tax
@s:     cpx     #0
        beq     @put
        lda     f:E9_KEY-2,x
        cmp     E9_TMP
        bcs     @put
        sta     f:E9_KEY,x
        lda     f:E9_LIST-2,x
        sta     f:E9_LIST,x
        dex2
        bra     @s
@put:   lda     E9_TMP
        sta     f:E9_KEY,x
        lda     1,s
        sta     f:E9_LIST,x
        inc     E9_N
        shorta
        plx
@next:  inx2
        cpx     #96
        bne     @i
        rts

; [ entry a of the list -> x: its offset in the bag ]

E9Entry:
        longa
        and     #$00ff
        asl
        tax
        lda     f:E9_LIST,x
        tax
        shorta
        rts

; [ the sort key of the bag's item x -> E9_TMP: weapons first, attack or
;   defense, then the hit rate (weapons) or the magic defense ]

E9Sort:
        lda     a:$1441,x
        asl
        lda     a:$1440,x
        longa
        php                             ; (c: bit 8 of the id)
        and     #$00ff
        asl3
        tax
        plp
        bcs     @hi
        lda     f:EquipProp,x           ; magic defense, attack / defense
        sta     E9_TMP
        lda     f:EquipProp+2,x         ; hit rate
        bra     :+
@hi:    lda     f:EquipProp9,x
        sta     E9_TMP
        lda     f:EquipProp9+2,x
:       shorta
        xba                             ; (b: the hit rate)
        lda     E9_KIND
        cmp     #$60
        bcs     :+
        xba
        sta     E9_TMP
:       lda     E9_TMP                  ; high byte << 7 | the low 7 bits
        asl
        sta     E9_TMP
        longa
        lsr     E9_TMP
        shorta
        lda     E9_KIND
        cmp     #$60
        bcs     :+
        lda     #$80
        tsb     E9_TMP+1
:       rts

; ------------------------------------------------------------------------------

; [ slot $1b37 -> y: its place in the record ]

E9SlotY:
        lda     #0
        xba
        lda     $1b37
        tax
        lda     f:E9SlotAt,x
        jmp     E9Y

; [ put the bag's item x into slot $1b37 (what was there goes to the bag);
;   carry set: no room ]

E9Put:
        phx
        jsr     E9SlotY
        plx
        lda     $1b37
        cmp     #2
        bcs     :+
        jsl     EquipHand9
        rts
:       jsl     EquipArmor9
        rts

; [ take slot $1b37's item off: to its own kind in the bag, else to an empty
;   place; carry set: no room, nothing changed ]

E9TakeOff:
        lda     E9_ROW
        pha
        lda     $1b37
        sta     E9_ROW
        jsr     E9Worn                  ; E9_W
        pla
        sta     E9_ROW
        lda     f:E9_W
        bne     :+
        clc
        rts
:       lda     f:E9_W+1
        and     #$7f
        sta     E9_KIND                 ; (its quantity)
        ldx     #0
@same:  longa
        lda     a:$1440,x
        eor     f:E9_W
        and     #$80ff
        shorta
        bne     @n
        lda     a:$1441,x
        and     #$7f
        clc
        adc     E9_KIND
        cmp     #100
        bcs     @n
        lda     a:$1441,x
        clc
        adc     E9_KIND
        sta     a:$1441,x
        bra     @off
@n:     inx2
        cpx     #96
        bne     @same
        ldx     #0
@free:  lda     a:$1440,x
        beq     @here
        inx2
        cpx     #96
        bne     @free
        sec
        rts
@here:  longa
        lda     f:E9_W
        sta     a:$1440,x
        shorta
@off:   jsr     E9SlotY                 ; (x: the slot)
        lda     #0
        sta     ($60),y
        cpx     #2
        bcs     :+
        iny
        sta     ($60),y                 ; a hand: the quantity
        clc
        rts
:       lda     f:E9Bits-2,x            ; armor: bit 8 of the id
        eor     #$ff
        ldy     #$003a
        and     ($60),y
        sta     ($60),y
        clc
        rts

; [ the bag's item x with another place of its kind that has room ]

E9Merge:
        lda     a:$1440,x
        beq     @x
        ldy     #0
@y:     stx     E9_TMP
        cpy     E9_TMP
        beq     @n
        longa
        lda     a:$1440,x
        eor     a:$1440,y
        and     #$80ff
        shorta
        bne     @n
        lda     a:$1441,x
        and     #$7f
        sta     E9_KIND
        lda     a:$1441,y
        and     #$7f
        clc
        adc     E9_KIND
        cmp     #100
        bcs     @n
        lda     a:$1441,y
        clc
        adc     E9_KIND
        sta     a:$1441,y
        stz     a:$1440,x
        stz     a:$1441,x
        rts
@n:     iny2
        cpy     #96
        bne     @y
@x:     rts

; [ keep / give back the record and the bag ]

E9Keep:
        longa
        ldy     #0
        ldx     #0
:       lda     ($60),y
        sta     f:E9_SAV,x
        inx2
        iny2
        cpy     #64
        bne     :-
        ldy     #0
:       lda     a:$1440,y
        sta     f:E9_SAV,x
        inx2
        iny2
        cpy     #96
        bne     :-
        shorta
        rts

E9Back:
        longa
        ldy     #0
        ldx     #0
:       lda     f:E9_SAV,x
        sta     ($60),y
        inx2
        iny2
        cpy     #64
        bne     :-
        ldy     #0
:       lda     f:E9_SAV,x
        sta     a:$1440,y
        inx2
        iny2
        cpy     #96
        bne     :-
        shorta
        rts

; [ the change at the list's cursor; carry set: not possible ]

E9Change:
        lda     E9_POS
        cmp     E9_N
        bcc     *+5
        jmp     E9TakeOff
        jsr     E9Entry
        phx
        jsr     E9Put
        plx
        bcs     :+
        jsr     E9Merge
        clc
:       rts

; [ the values with the item at the list's cursor -> E9_NEW ]

E9Preview:
        jsr     E9Keep
        jsr     E9Change
        lda     $e8
        jsl     UpdateEquip_ext
        ldx     #0
:       lda     f:E9Stat,x
        jsr     E9Y
        lda     ($60),y
        sta     f:E9_NEW,x
        inx
        cpx     #3
        bne     :-
        jmp     E9Back

; [ Best Equip.; carry set: no room to take everything off ]

E9Best:
        jsr     E9Keep
        lda     $1b37
        sta     f:E9_SLOT
        stz     $1b37
@off:   jsr     E9TakeOff
        bcc     *+5
        jmp     @full
        inc     $1b37
        lda     $1b37
        cmp     #5
        bne     @off
        jsr     E9Main                  ; the good hand: weapon, arrows
        sta     $1b37
        jsr     E9Hand
        jsr     E9Main                  ; the other one: a bow for them
        eor     #1
        sta     $1b37
        longa
        lda     f:E9_BESTW
        pha
        lda     f:E9_BESTA
        pha
        shorta
        jsr     E9Hand
        longa
        pla
        sta     f:E9_BESTA
        pla
        sta     f:E9_BESTW
        lda     f:E9_BESTA
        bmi     @weapon
        lda     f:E9_BESTB
        bmi     @weapon
        lda     f:E9_BESTW
        bmi     @bow
        lda     f:E9_BESTB              ; arrows + bow / 2 over the weapon?
        jsr     E9Attack
        lsr
        sta     E9_ID
        lda     f:E9_BESTA
        jsr     E9Attack
        clc
        adc     E9_ID
        sta     E9_ID
        lda     f:E9_BESTW
        jsr     E9Attack
        cmp     E9_ID
        bcs     @weapon
@bow:   lda     f:E9_BESTB
        tax
        shorta
        jsr     E9Put
        jsr     E9Main
        sta     $1b37
        longa
        lda     f:E9_BESTA
        tax
        shorta
        jsr     E9Put
        bra     @armor
.a16
@weapon:
        shorta
        jsr     E9Main
        sta     $1b37
        longa
        lda     f:E9_BESTW
        bmi     :+
        tax
        shorta
        jsr     E9Put
:       shorta
        jsr     E9Main                  ; a shield, or a second weapon
        eor     #1
        sta     $1b37
        jsr     E9Hand
        longa
        lda     f:E9_BESTW              ; (the first that is no bow or arrow)
        bmi     @armor
        tax
        shorta
        jsr     E9Put
@armor: shorta
        lda     #2
@a:     sta     $1b37
        jsr     E9Build
        lda     E9_N
        beq     :+
        lda     #0
        jsr     E9Entry
        jsr     E9Put
:       lda     $1b37
        inc
        cmp     #5
        bne     @a
        lda     $e8
        jsl     UpdateEquip_ext
        clc
        bra     @x
@full:  jsr     E9Back
        sec
@x:     lda     f:E9_SLOT
        sta     $1b37
        rts

; the slot of the character's good hand -> a (0 right, 1 left; both: right)
E9Main:
        lda     ($60)
        and     #$c0
        cmp     #$40
        beq     :+
        lda     #0
        rts
:       lda     #1
        rts

; the best of slot $1b37's list: E9_BESTW (no bow or arrows), E9_BESTA
; (arrows), E9_BESTB (bow); $ffff: none
E9Hand:
        longa
        lda     #$ffff
        sta     f:E9_BESTW
        sta     f:E9_BESTA
        sta     f:E9_BESTB
        shorta
        jsr     E9Build
        stz     E9_ID
@e:     lda     E9_ID
        cmp     E9_N
        beq     @x
        jsr     E9Entry
        jsl     MenuSlotProxy
        ldy     #0                      ; (word offsets from E9_BESTW)
        cmp     #$4d
        bcc     :+
        cmp     #$60
        bcs     :+
        ldy     #4
        cmp     #$54
        bcc     :+
        ldy     #2
:       phx
        tyx
        longa
        lda     f:E9_BESTW,x
        bpl     :+                      ; (one better already)
        lda     1,s
        sta     f:E9_BESTW,x
:       shorta
        plx
        inc     E9_ID
        bra     @e
@x:     rts

; the attack of the bag's item at offset a (a16)
.a16
E9Attack:
        tax
        shorta
        lda     #0
        sta     E9_KIND
        jsr     E9Sort                  ; (the key's bits 7-14)
        longa
        lda     E9_TMP
        and     #$7fff
        asl
        xba
        and     #$00ff
        rts
.a8

; ------------------------------------------------------------------------------

; [ the bar; carry set to leave ]

E9Bar:
        lda     $01
        and     #JOY_LEFT|JOY_RIGHT
        beq     :+
        lda     E9_BAR
        eor     #1
        sta     E9_BAR
:       lda     $00
        and     #JOY_A
        beq     @lr
        lda     E9_BAR
        bne     @best
        inc     E9_MODE                 ; into the slots
        jsr     E9Fill
        clc
        rts
@best:  jsr     E9Best
        bcs     @no
        jsr     E9Redraw
        jsr01   CureSfx
        clc
        rts
@no:    jsr01   ErrorSfx
        clc
        rts
@lr:    jsr     E9Other
        lda     $01
        and     #JOY_B
        beq     :+
        sec
        rts
:       clc
        rts

; [ L / R: the character before / after, as shown in the main menu ]

E9Other:
        jsr     E9Step
        bcc     :+
        jmp     E9Show
:       rts

; the same, only $e7 and $e8; carry set: another character (also status9.asm)
E9Step:
        lda     $00
        and     #JOY_L|JOY_R
        bne     :+
        clc
        rts
:       and     #JOY_R
        sta     E9_KIND
@n:     lda     E9_KIND
        beq     @prev
        lda     $e7
        inc
        cmp     #5
        bcc     @set
        lda     #0
        bra     @set
@prev:  lda     $e7
        dec
        bpl     @set
        lda     #4
@set:   sta     $e7
        lda     #0
        xba
        lda     $e7
        tax
        lda     f:CharOrderTbl,x
        sta     $e8
        jsr01   GetCharPtr
        lda     a:$0000,x
        and     #$3f
        beq     @n
        sec
        rts

; [ the slots ]

E9Slots:
        lda     $01
        and     #JOY_UP
        beq     :++
        lda     $1b37
        dec
        bpl     :+
        lda     #4
:       sta     $1b37
        jsr     E9Fill
:       lda     $01
        and     #JOY_DOWN
        beq     :++
        lda     $1b37
        inc
        cmp     #5
        bcc     :+
        lda     #0
:       sta     $1b37
        jsr     E9Fill
:       lda     $00
        and     #JOY_A
        beq     :+
        inc     E9_MODE                 ; into the list
        stz     E9_POS
        stz     E9_TOP
        jsr     E9DrawList
        jsr     E9Buttons
        jmp     E9Look
:       lda     $01
        and     #JOY_B
        beq     :+
        stz     E9_MODE
        jmp     E9DrawList
:       jmp     E9Other

; [ the list ]

E9List:
        lda     E9_POS
        pha
        lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     E9_POS
        beq     :+
        dec     E9_POS
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     E9_POS
        cmp     E9_N
        beq     :+
        inc     E9_POS
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     E9_POS
        cmp     #2
        bcc     :+
        dec     E9_POS
        dec     E9_POS
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     E9_POS
        inc2
        cmp     E9_N
        beq     @dn
        bcs     :+
@dn:    sta     E9_POS
:       pla
        cmp     E9_POS
        beq     @keys
        lda     E9_POS                  ; moved: the rows shown follow
        lsr
        cmp     E9_TOP
        bcs     :+
        sta     E9_TOP
        jsr     E9DrawList
        bra     @look
:       sec
        sbc     #2
        bcc     @look
        cmp     E9_TOP
        beq     @look
        bcc     @look
        sta     E9_TOP
        jsr     E9DrawList
@look:  jsr     E9Look
@keys:  lda     $00
        and     #JOY_A
        beq     @b
        jsr     E9Change
        bcc     :+
        jsr01   ErrorSfx
        rts
:       lda     $e8
        jsl     UpdateEquip_ext
        bra     @back
@b:     lda     $01
        and     #JOY_B
        bne     @back
        rts
@back:  dec     E9_MODE
        stz     E9_TOP
        jsr01   SelectClearBG2          ; no description
        lda     #2
        tsb     E9_DIRTY
        jmp     E9Redraw

; [ the item at the list's cursor: what the values become, its description ]

E9Look:
        jsr     E9Preview
        jsr     E9Values
        jsr01   SelectClearBG2
        lda     #2
        tsb     E9_DIRTY
        lda     E9_POS
        cmp     E9_N
        beq     @x
        jsr     E9Entry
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
        ldx     #bg_pos 3,24
        jmp     I9Lines
@x:     rts

; ------------------------------------------------------------------------------

; [ the cursors and arrows ] (sprites 96-101: after the portraits')

E9Cursors:
        lda     #$30
        sta     $3f
        lda     E9_MODE                 ; the bar's: blinks when elsewhere
        beq     :+
        lda     E9_T
        and     #$02
        beq     :+
        ldy     #$0300
        jsr01   HideCursor
        bra     @slot
:       lda     #6
        xba
        lda     E9_BAR
        beq     :+
        lda     #76 - 12
:       clc
        adc     #12
        tax
        ldy     #$0300
        jsr01   DrawCursor
@slot:  lda     E9_MODE                 ; the slots': the same
        beq     @noslot
        cmp     #1
        beq     :+
        lda     E9_T
        and     #$02
        bne     @noslot
:       lda     $1b37                   ; line 4 + 2 * slot
        asl4
        clc
        adc     #30
        xba
        lda     #68
        tax
        ldy     #$0304
        jsr01   DrawCursor
        bra     @list
@noslot:
        ldy     #$0304
        jsr01   HideCursor
@list:  lda     E9_MODE
        cmp     #2
        beq     :+
        ldy     #$0308
        jsr01   HideCursor
        ldx     #0                      ; no arrows
        bra     @hide
:       lda     E9_POS
        lsr
        php
        sec
        sbc     E9_TOP
        asl4
        clc
        adc     #17 * 8 - 2
        xba
        plp
        lda     #12
        bcc     :+
        lda     #116
:       tax
        ldy     #$0308
        jsr01   DrawCursor
        ldx     #0                      ; the values' arrows
@a:     lda     f:E9Stat,x
        jsr     E9Y
        lda     ($60),y
        cmp     f:E9_NEW,x
        beq     @same
        bcc     @up
        lda     #$7a                    ; down: red
        bra     @tile
@same:  lda     #$78
        bra     @tile
@up:    lda     #$79                    ; up: green
@tile:  pha
        lda     f:E9ArrowX,x
        pha
        jsr     E9Oam
        pla
        sta     a:$0480,y
        lda     #14 * 8
        sta     a:$0481,y
        pla
        sta     a:$0482,y
        lda     #$3f                    ; palette 7, tiles $1xx, in front
        sta     a:$0483,y
        inx
        cpx     #3
        bne     @a
        bra     @more
@hide:  jsr     E9Oam
        lda     #$f0
        sta     a:$0481,y
        inx
        cpx     #3
        bne     @hide
@more:  lda     #$f0                    ; more rows above / below
        sta     $0491
        sta     $0495
        lda     #$76
        sta     $0492
        sta     $0496
        lda     #$b1
        sta     $0493
        lda     #$31
        sta     $0497
        lda     #124
        sta     $0490
        sta     $0494
        lda     E9_MODE
        beq     @x
        lda     E9_TOP
        beq     :+
        lda     #16 * 8
        sta     $0491
:       lda     E9_N                    ; the last entry's row
        ldx     E9_MODE
        cpx     #$0102                  ; (placeholder: replaced)
        lsr
        sec
        sbc     #2
        bcc     @x
        cmp     E9_TOP
        beq     @x
        bcc     @x
        lda     #22 * 8
        sta     $0495
@x:     rts

E9Oam:  txa                             ; arrow x -> y = x * 4
        asl2
        jmp     E9Y

; ------------------------------------------------------------------------------

E9SlotAt:       .byte   $33,$35,$30,$31,$32
E9Bits:         .byte   $01,$02,$04     ; $3a: bit 8 of $30-$32 (EquipArmor9)
E9Stat:         .byte   $1d,$2a,$24
E9ArrowX:       .byte   7*8, 16*8, 25*8
E9StatPos:      .word   bg_pos 4,14, bg_pos 13,14, bg_pos 22,14
E9ListPos:      .word   bg_pos 4,17, bg_pos 17,17, bg_pos 4,19
                .word   bg_pos 17,19, bg_pos 4,21, bg_pos 17,21

; the texts that change (8 cells each)
E9Wide:         .word   bg_pos 3,11
                .word   bg_pos 19,4, bg_pos 19,6, bg_pos 19,8, bg_pos 19,10
                .word   bg_pos 19,12
                .word   bg_pos 5,17, bg_pos 18,17, bg_pos 5,19, bg_pos 18,19
                .word   bg_pos 5,21, bg_pos 18,21, $ffff

E9Texts:        .word   bg_pos 4,1, .loword(E9SEquip)
                .word   bg_pos 12,1, .loword(E9SBest)
                .word   bg_pos 22,1, .loword(E9SEquip)
                .word   bg_pos 11,4, .loword(E9SRHand)
                .word   bg_pos 11,6, .loword(E9SLHand)
                .word   bg_pos 11,8, .loword(E9SHead)
                .word   bg_pos 11,10, .loword(E9SBody)
                .word   bg_pos 11,12, .loword(E9SArms)
                .word   bg_pos 3,14, .loword(E9SAtk)
                .word   bg_pos 12,14, .loword(E9SDef)
                .word   bg_pos 21,14, .loword(E9SMag)
                .word   $ffff, $ffff

; $40 left, $80 right, $c0 both
E9Hands:        .word   .loword(E9SRight), .loword(E9SLeft), .loword(E9SRight)
                .word   .loword(E9SBoth)

E9SEquip:       .byte   E9_EQUIP_STR,0
E9SBest:        .byte   E9_BEST_STR,0
E9SRHand:       .byte   E9_RHAND_STR,0
E9SLHand:       .byte   E9_LHAND_STR,0
E9SHead:        .byte   E9_HEAD_STR,0
E9SBody:        .byte   E9_BODY_STR,0
E9SArms:        .byte   E9_ARMS_STR,0
E9SRight:       .byte   E9_RIGHT_STR,0
E9SLeft:        .byte   E9_LEFT_STR,0
E9SBoth:        .byte   E9_BOTH_STR,0
E9SRemove:      .byte   E9_REMOVE_STR,0
E9SAtk:         .byte   $31,0           ; (the font's sword, shield, orb)
E9SDef:         .byte   $3b,0
E9SMag:         .byte   $41,0
E9SWide:        .byte   $02,8,$58,$58,$58,$58,$58,$58,$58,$58,$58,$58,$58,$58,0

; OBJ palette 7: 1 dark edge, 2 white, 3 green, 4 red
E9ArrowPal:     .word   $0000,$0842,$7fff,$03e0,$001f,0,0,0,0,0,0,0,0,0,0,0

; the values' arrows (drawn for this port): the same, up, down
E9ArrowGfx:
        .byte   $00,$00,$20,$40,$08,$70,$02,$7c,$00,$7f,$03,$7c,$0e,$70,$38,$40
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$60,$40,$78,$70,$7e,$7c,$7f,$7f,$7f,$7c,$7e,$70,$78,$40
        .byte   $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
        .byte   $00,$00,$20,$00,$08,$00,$02,$00,$00,$00,$03,$00,$0e,$00,$38,$00
        .byte   $00,$00,$40,$00,$70,$00,$7c,$00,$7f,$00,$7c,$00,$70,$00,$40,$00
.popseg

; bank $01: the windows
E9BarWindow:    def_window 1,0,17,1
E9TitleWindow:  def_window 20,0,9,1
E9CharWindow:   def_window 1,3,28,11
E9ListWindow:   def_window 1,16,28,5
E9DescWindow:   def_window 1,23,28,3
