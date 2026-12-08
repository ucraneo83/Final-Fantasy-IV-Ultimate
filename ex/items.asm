; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/items.asm                                                         |
; |                                                                            |
; | description: 9-bit item ids (P3, docs/p3_plan.md, docs/notes/item_ids.md)|
; +----------------------------------------------------------------------------+

; An item id has 9 bits: bit 8 is bit 7 of its quantity byte (inventory,
; hands) or a bit of $103A (head, body, arms). The menu passes bit 8 of
; the next name to draw in mv_idhi (MenuIdHi sets it, MenuVwfName uses and
; clears it), so routines not yet converted keep working on ids $00-$FF.

mv_idhi         = $e1e8                 ; bank $7f: bit 8 of the next item name
mv_tmp9         = $e1ea                 ; bank $7f: scratch

; ------------------------------------------------------------------------------

; [ menu: bit 8 of the item at ($5a) (inventory pair) ] (menu dp, db $7e)

.proc MenuIdHi
        php
        shorta
        longi
        phy
        ldy     #1
        lda     ($5a),y
        rol                             ; bit 7 -> carry
        lda     #0
        rol
        sta     f:$7f0000+mv_idhi
        ply
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ menu: icon of item $43 (bit 8: mv_idhi) ] a8 out

.proc MenuItemIcon
        php
        longai
        phx
        lda     $43
        and     #$00ff
        sta     $45                     ; (scratch: _9017 sets $45 next)
        asl
        asl
        asl
        clc
        adc     $45                     ; id * 9
        tax
        lda     f:$7f0000+mv_idhi
        and     #$00ff
        bne     :+
        lda     f:ItemName,x
        bra     :++
:       lda     f:ItemName9,x
:       plx
        plp
        rtl
.endproc

.export MenuIdHi, MenuItemIcon

; ------------------------------------------------------------------------------

; [ the kind of an item: a = 9-bit id (a16 in) -> a8 = an SNES id of the
;   same kind (ids < $100 unchanged) ]

.proc ItemProxy
        php
        longa
        phx
        cmp     #$0100
        bcc     :+
        and     #$00ff
        tax
        lda     f:ItemProxy9,x
:       plx
        plp
        rtl
.endproc

        .include "../build/u/item_proxy.asm"

; [ menu: the kind of the item at ($5a) (inventory pair) ] a8 out

.proc MenuIdProxy
        php
        shorta
        longi
        phy
        ldy     #1
        lda     ($5a),y                 ; bit 7 of the quantity = bit 8
        rol
        lda     #0
        rol
        xba
        lda     ($5a)
        jsl     ItemProxy
        ply
        plp
        rtl
.endproc

; [ sort: merge quantity ($1f),y into ($23) ] (menu dp)

; carry set if the ids differ in bit 8 (quantity bit 7) or the sum passes
; 99; else a8 = the sum with bit 8 kept

.a8
.proc MergeQty
        lda     ($1f),y
        eor     ($23)
        bmi     No                      ; different bit 8
        lda     ($1f),y
        and     #$7f
        sta     f:$7f0000+mv_tmp9
        lda     ($23)
        and     #$7f
        clc
        adc     f:$7f0000+mv_tmp9
        cmp     #100
        bcs     No
        sta     f:$7f0000+mv_tmp9
        lda     ($23)
        and     #$80
        ora     f:$7f0000+mv_tmp9
        clc
        rtl
No:     sec
        rtl
.endproc

; [ menu: the kind of inventory slot x (offset) ] a8 out
.proc MenuSlotProxy
        php
        shorta
        lda     $1441,x
        rol
        lda     #0
        rol
        xba
        lda     $1440,x
        jsl     ItemProxy
        plp
        rtl
.endproc

; [ menu: carry set if inventory slots x and y hold the same item ]
.a8
.proc SameItemXY
        lda     $1440,x
        cmp     $1440,y
        bne     No
        lda     $1441,x
        eor     $1441,y
        bmi     No
        sec
        rtl
No:     clc
        rtl
.endproc

; [ menu: quantity of slot x added to slot y: carry set if over 99, else
;   a8 = the sum with slot y's bit 8 ]
.a8
.proc MergeQtyXY
        lda     $1441,x
        and     #$7f
        sta     f:$7f0000+mv_tmp9
        lda     $1441,y
        and     #$7f
        clc
        adc     f:$7f0000+mv_tmp9
        cmp     #100
        bcs     :+
        sta     f:$7f0000+mv_tmp9
        lda     $1441,y
        and     #$80
        ora     f:$7f0000+mv_tmp9
        clc
:       rtl
.endproc

.export ItemProxy, MenuIdProxy, MergeQty, MenuSlotProxy, SameItemXY, MergeQtyXY
