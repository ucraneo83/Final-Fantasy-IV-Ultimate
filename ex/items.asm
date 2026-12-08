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
