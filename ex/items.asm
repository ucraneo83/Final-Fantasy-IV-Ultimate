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
mv_id9          = $e1ec                 ; bank $7f: the 9-bit id of the last menu proxy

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
:       and     #$00ff                  ; b = 0 for the caller
        plx
        plp
        rtl
.endproc

.export MenuIdHi, MenuItemIcon, FatSlotProxy, MenuId8, ClassMask9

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
        jsr     KeepId9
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
        jsr     KeepId9
        jsl     ItemProxy
        plp
        rtl
.endproc

; [ menu: the kind of Fat Chocobo slot x (offset) ] a8 out
.proc FatSlotProxy
        php
        shorta
        lda     $1341,x
        rol
        lda     #0
        rol
        xba
        lda     $1340,x
        jsr     KeepId9
        jsl     ItemProxy
        plp
        rtl
.endproc

; [ menu: an 8-bit id (a8) for the next class check ]
.proc MenuId8
        php
        longa
        and     #$00ff
        sta     f:$7f0000+mv_id9
        plp
        rtl
.endproc

; [ keep the 9-bit id in B:A (a8) for ClassMask9 ]
.a8
.proc KeepId9
        longa
        sta     f:$7f0000+mv_id9
        shorta
        rts
.endproc

; [ menu CheckClassEquip: the job mask of a 9-bit id ]

; carry set and $45 = ItemMask9 entry if the last proxied id is $100+ and
; its proxy is the item being checked ($1B39); else carry clear (the SNES
; class table is used)

.proc ClassMask9
        php
        longai
        phx
        lda     f:$7f0000+mv_id9
        cmp     #$0100
        bcc     No
        and     #$00ff
        tax
        shorta
        lda     f:ItemProxy9,x
        cmp     a:$1b39
        bne     No
        longa
        txa
        asl
        tax
        lda     f:ItemMask9,x
        sta     $45
        plx
        plp
        sec
        rtl
No:     plx
        plp
        clc
        rtl
.endproc

        .include "../build/u/item_mask9.asm"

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

; ------------------------------------------------------------------------------

; [ battle: the 5 equipment slots of a character ] (LoadEquipProp, battle dp)

; dp $86 = its record + $30; $ad-$af head, body, arms; $b0/$b1 hand A id
; and quantity, $b2/$b3 hand B. Keeps each slot's bit 8 and low id, and
; puts the kind (proxy) in $ad-$b0/$b2 for the range checks that follow.

bq_hi           = $ca90                 ; bank $7f: 5 x bit 8
bq_lo           = $ca98                 ; 5 x low id

.proc BtlEquipGather
        php
        shorta
        longi
        phx
        phy
        ldy     #$000a                  ; $3A: bit 8 of head, body, arms
        lda     ($86),y
        pha
        and     #$01
        sta     f:$7f0000+bq_hi+0
        pla
        pha
        lsr
        and     #$01
        sta     f:$7f0000+bq_hi+1
        pla
        lsr
        lsr
        and     #$01
        sta     f:$7f0000+bq_hi+2
        lda     $b1                     ; hands: quantity bit 7
        rol
        lda     #0
        rol
        sta     f:$7f0000+bq_hi+3
        lda     $b3
        rol
        lda     #0
        rol
        sta     f:$7f0000+bq_hi+4
        lda     $ad
        sta     f:$7f0000+bq_lo+0
        lda     $ae
        sta     f:$7f0000+bq_lo+1
        lda     $af
        sta     f:$7f0000+bq_lo+2
        lda     $b0
        sta     f:$7f0000+bq_lo+3
        lda     $b2
        sta     f:$7f0000+bq_lo+4
        lda     f:$7f0000+bq_hi+0
        beq     :+
        xba
        lda     $ad
        jsl     ItemProxy
        sta     $ad
:
        lda     f:$7f0000+bq_hi+1
        beq     :+
        xba
        lda     $ae
        jsl     ItemProxy
        sta     $ae
:
        lda     f:$7f0000+bq_hi+2
        beq     :+
        xba
        lda     $af
        jsl     ItemProxy
        sta     $af
:
        lda     f:$7f0000+bq_hi+3
        beq     :+
        xba
        lda     $b0
        jsl     ItemProxy
        sta     $b0
:
        lda     f:$7f0000+bq_hi+4
        beq     :+
        xba
        lda     $b2
        jsl     ItemProxy
        sta     $b2
:
        ply
        plx
        plp
        rtl
.endproc

; [ battle: equipment record of slot $ab -> $289c (8 bytes) ]

.proc BtlEquipProp
        php
        shorta
        longi
        phx
        phy
        lda     $ab
        xba
        lda     #0
        xba
        tax                             ; slot
        phb
        lda     #$7e
        pha
        plb
        lda     f:$7f0000+bq_hi,x
        bne     Hi
        lda     $ad,x                   ; SNES id: EquipProp
        jsr     Index
:       lda     f:EquipProp,x
        sta     a:$289c,y
        inx
        iny
        cpy     #8
        bne     :-
        bra     Done
Hi:     lda     f:$7f0000+bq_lo,x       ; id $1xx: EquipProp9
        jsr     Index
:       lda     f:EquipProp9,x
        sta     a:$289c,y
        inx
        iny
        cpy     #8
        bne     :-
Done:   plb
        ply
        plx
        lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl
; x = a * 8, y = 0
Index:  longa
        and     #$00ff
        asl
        asl
        asl
        tax
        ldy     #0
        shorta
        rts
.endproc

        .include "../build/u/equip_prop9.asm"

.export EquipProp9
.export BtlEquipGather, BtlEquipProp

; ------------------------------------------------------------------------------

; [ menu: bit 8 of equipment slot y ($30-$35) of the record at ($60) ]
.proc EquipIdHi
        php
        shorta
        longi
        phx
        phy
        cpy     #$0033
        bcs     Hand
        tya                             ; head, body, arms: $3A bit y - $30
        sec
        sbc     #$30
        tax
        ldy     #$003a
        lda     ($60),y
:       dex
        bmi     :+
        lsr
        bra     :-
:       and     #$01
        bra     Set
Hand:   iny                             ; hands: quantity bit 7
        lda     ($60),y
        rol
        lda     #0
        rol
Set:    sta     f:$7f0000+mv_idhi
        ply
        plx
        plp
        rtl
.endproc

.export EquipIdHi

; ------------------------------------------------------------------------------

; [ equip menu: inventory slot x <-> armour slot y ($30-$32) of ($60) ]

; As EquipItem's armour part, with 9-bit ids: the slot's bit 8 is bit
; (y - $30) of $3A, the inventory's is quantity bit 7. Carry set: the old
; item found no room in the inventory.

; ($7fcaa0 before: inside the menu's text tiles)
EQ_SID          = $7fa8c0               ; slot item (9 bits)
EQ_IID          = $7fa8c2               ; inventory item (9 bits)
EQ_BIT          = $7fa8c4               ; the slot's bit in $3A
EQ_X            = $7fa8c6               ; inventory slot offset
EQ_Y            = $7fa8c8               ; record offset of the slot
EQ_T            = $7fa8ca               ; scratch (6 bytes)

.proc EquipArmor9
        php
        phb
        shorta
        longi
        lda     #$7e
        pha
        plb
        longa
        txa
        sta     f:EQ_X
        tya
        sta     f:EQ_Y
        sec
        sbc     #$0030
        tax
        lda     f:Bits,x
        and     #$00ff
        sta     f:EQ_BIT
        ldy     #$003a                  ; the slot's item
        lda     ($60),y
        and     f:EQ_BIT
        beq     :+
        lda     #$0100
:       sta     f:EQ_SID
        lda     f:EQ_Y
        tay
        lda     ($60),y
        and     #$00ff
        ora     f:EQ_SID
        sta     f:EQ_SID
        lda     f:EQ_X                  ; the inventory's item
        tax
        lda     $1440,x
        and     #$80ff
        bpl     :+
        and     #$00ff
        ora     #$0100
:       sta     f:EQ_IID
        lda     f:EQ_SID
        and     #$00ff
        bne     Full
        lda     f:EQ_IID                ; empty slot: equip
        and     #$00ff
        beq     Done
        lda     f:EQ_IID
        jsr     SetSlot
        jsr     DecInv
        bra     Done
Full:   lda     f:EQ_IID
        and     #$00ff
        bne     :+
        lda     f:EQ_SID                ; empty inventory slot: unequip
        jsr     SetInv1
        lda     #0
        jsr     SetSlot
        bra     Done
:       lda     f:EQ_IID
        cmp     f:EQ_SID
        beq     Done                    ; the same item
        lda     f:EQ_X
        tax
        lda     $1441,x
        and     #$007f
        cmp     #1
        bne     Many
        lda     f:EQ_SID                ; one: swap
        pha
        lda     f:EQ_IID
        jsr     SetSlot
        pla
        jsr     SetInv1
        bra     Done
Many:   lda     f:EQ_SID                ; more: the old one goes elsewhere
        jsr     Stash
        bcs     Fail
        lda     f:EQ_IID
        jsr     SetSlot
        jsr     DecInv
Done:   jsr     Restore
        plb
        plp
        clc
        rtl
Fail:   jsr     Restore
        plb
        plp
        sec
        rtl

; x, y as on entry
Restore:
        lda     f:EQ_X
        tax
        lda     f:EQ_Y
        tay
        rts

; the slot := a (9 bits)
SetSlot:
        pha
        lda     f:EQ_Y
        tay
        pla
        pha
        shorta
        sta     ($60),y
        longa
        ldy     #$003a
        pla
        and     #$0100
        beq     :+
        lda     ($60),y                 ; set the bit
        ora     f:EQ_BIT
        bra     :++
:       lda     f:EQ_BIT                ; clear it
        eor     #$ffff
        and     ($60),y
:       shorta
        sta     ($60),y
        longa
        rts

; the inventory slot := a (9 bits), quantity 1
SetInv1:
        pha
        lda     f:EQ_X
        tax
        pla
        jsr     Pair
        ora     #$0100                  ; quantity 1
        sta     $1440,x
        rts

; a (9 bits) -> id in the low byte, bit 8 as quantity bit 7 (bit 15)
Pair:   bit     #$0100
        beq     :+
        and     #$00ff
        ora     #$8000
        rts
:       and     #$00ff
        rts

; one less in the inventory slot (empty at 0)
DecInv: lda     f:EQ_X
        tax
        shorta
        lda     $1441,x
        and     #$7f
        dec
        bne     :+
        stz     $1440,x
        stz     $1441,x
        longa
        rts
.a8                                     ; (it was assembled a16: a BRK, with
:       sta     f:EQ_T                  ; two or more of the item, 2026-12-21)
        lda     $1441,x
        and     #$80
        ora     f:EQ_T
        sta     $1441,x
        longa
        rts

; a (9 bits) into the inventory: onto the same item (under 99), else an
; empty slot; carry set if neither
Stash:  jsr     Pair
        sta     f:EQ_T+2
        ldx     #0
:       lda     $1440,x                 ; same id and bit 8?
        eor     f:EQ_T+2
        and     #$80ff
        bne     :+
        lda     $1441,x
        and     #$007f
        cmp     #99
        bcs     :+
        shorta
        inc     $1441,x                 ; (below 99: bit 7 untouched)
        longa
        clc
        rts
:       inx
        inx
        cpx     #$0060                  ; 48 slots (no Sort, Trash: L3)
        bcc     :--
        ldx     #0
:       lda     $1440,x
        and     #$00ff
        beq     :+
        inx
        inx
        cpx     #$0060
        bcc     :-
        sec
        rts
:       lda     f:EQ_T+2
        ora     #$0100
        sta     $1440,x
        clc
        rts

Bits:   .byte   $01, $02, $04
.endproc

.export EquipArmor9

; ------------------------------------------------------------------------------

; [ equip menu: inventory slot x <-> hand slot y ($33/$35) of ($60) ]

; As EquipItem's weapon part, with 9-bit ids (bit 8: quantity bit 7 in
; both places). Carry set: no room in the inventory.

.proc EquipHand9
        php
        phb
        shorta
        longi
        lda     #$7e
        pha
        plb
        longa
        txa
        sta     f:EQ_X
        tya
        sta     f:EQ_Y
        lda     ($60),y                 ; slot: id, quantity
        jsr     Id9
        sta     f:EQ_SID
        lda     $1440,x                 ; inventory: id, quantity
        jsr     Id9
        sta     f:EQ_IID
        lda     f:EQ_SID
        and     #$00ff
        bne     Full
; empty hand: equip
        lda     f:EQ_IID
        and     #$00ff
        bne     :+
        jmp     Done
:       jsr     IsArrows
        bcc     One
        lda     $1440,x                 ; arrows: all of them
        sta     ($60),y
        stz     $1440,x
        jmp     Done
One:    lda     $1440,x                 ; one of them
        and     #$80ff
        ora     #$0100
        sta     ($60),y
        jsr     DecInv
        jmp     Done
Full:   lda     f:EQ_IID
        and     #$00ff
        bne     :+
        lda     ($60),y                 ; empty inventory slot: unequip
        sta     $1440,x
        lda     #0
        sta     ($60),y
        jmp     Done
:       lda     f:EQ_IID
        cmp     f:EQ_SID
        bne     Other
        jsr     IsArrows                ; the same item: arrows merge
        bcs     :+
        jmp     Done
:       lda     $1441,x
        and     #$007f
        sta     f:EQ_T
        iny
        lda     ($60),y
        dey
        and     #$007f
        clc
        adc     f:EQ_T
        cmp     #100
        bcs     :+
        sta     f:EQ_T                  ; all in the hand
        jsr     SetSlotQty
        stz     $1440,x
        jmp     Done
:       sec                             ; 99 in the hand, the rest stays
        sbc     #99
        sta     f:EQ_T
        jsr     SetInvQty
        lda     #99
        sta     f:EQ_T
        jsr     SetSlotQty
        jmp     Done
Other:  jsr     IsArrows
        bcs     Swap
        lda     $1441,x
        and     #$007f
        cmp     #1
        bne     Many
Swap:   lda     ($60),y                 ; swap id and quantity (bit 8 too)
        pha
        lda     $1440,x
        sta     ($60),y
        pla
        sta     $1440,x
        jmp     Done
Many:   lda     f:EQ_SID                ; the hand's item goes elsewhere
        sta     f:EQ_T+4
        iny
        lda     ($60),y
        and     #$007f
        sta     f:EQ_T+2                ; with its quantity
        jsr     StashN
        bcs     Fail
        lda     f:EQ_X                  ; then one of the inventory's
        tax
        lda     f:EQ_Y
        tay
        lda     $1440,x
        and     #$80ff
        ora     #$0100
        sta     ($60),y
        jsr     DecInv
Done:   jsr     Restore
        plb
        plp
        clc
        rtl
Fail:   jsr     Restore
        plb
        plp
        sec
        rtl

Restore = EquipArmor9::Restore
DecInv = EquipArmor9::DecInv
Pair = EquipArmor9::Pair

; a16 = id | quantity << 8 -> 9-bit id
Id9:    and     #$80ff
        bpl     :+
        and     #$00ff
        ora     #$0100
:       rts

; carry set if the inventory's item is arrows (its kind $54-$5F)
IsArrows:
        lda     f:EQ_IID
        jsl     ItemProxy
        and     #$00ff
        cmp     #$0054
        bcc     :+
        cmp     #$0060
        bcs     :++
        sec
        rts
:       clc
        rts
:       clc
        rts

; the hand's quantity := EQ_T (bit 8 kept)
SetSlotQty:
        iny
        shorta
        lda     ($60),y
        and     #$80
        ora     f:EQ_T
        sta     ($60),y
        longa
        dey
        rts

; the inventory slot's quantity := EQ_T (bit 8 kept)
SetInvQty:
        shorta
        lda     $1441,x
        and     #$80
        ora     f:EQ_T
        sta     $1441,x
        longa
        rts

; EQ_T+4 (9-bit id) x EQ_T+2 into the inventory: onto the same item if the
; sum stays under 100, else an empty slot; carry set if neither
StashN: lda     f:EQ_T+4
        jsr     Pair
        sta     f:EQ_T+4
        ldx     #0
:       lda     $1440,x
        eor     f:EQ_T+4
        and     #$80ff
        bne     :+
        lda     $1441,x
        and     #$007f
        clc
        adc     f:EQ_T+2
        cmp     #100
        bcs     :+
        sta     f:EQ_T
        jsr     SetInvQty
        clc
        rts
:       inx
        inx
        cpx     #$0060
        bcc     :--
        ldx     #0
:       lda     $1440,x
        and     #$00ff
        beq     :+
        inx
        inx
        cpx     #$0060
        bcc     :-
        sec
        rts
:       lda     f:EQ_T+2
        xba
        ora     f:EQ_T+4
        sta     $1440,x
        clc
        rts
.endproc

.export EquipHand9

; ------------------------------------------------------------------------------

; Battle inventory ($321A: flags, id, quantity, spell) and hands ($32DA,
; same layout): bit 8 of an id is bit 7 of its quantity, as in the menu.
; Range checks use the item's kind (ItemProxy); B is left 0 (battle code
; transfers A to X with 16-bit index registers). Callers: a8 i16, db $7e.

bq_icon         = $caa0 - 2             ; bank $7f: bit 8 of the text drawn
.a8
.i16

; [ kind of inventory slot x / y (offset), of hand x ] a8 out, n/z set
.proc BtlInvKindX
        lda     a:$321c,x
        rol
        lda     #0
        rol
        xba
        lda     a:$321b,x
        jmp     Kind
.endproc

.proc BtlInvKindY
        lda     a:$321c,y
        rol
        lda     #0
        rol
        xba
        lda     a:$321b,y
        jmp     Kind
.endproc

.proc BtlHandKindX
        lda     a:$32dc,x
        rol
        lda     #0
        rol
        xba
        lda     a:$32db,x
        jmp     Kind
.endproc

; [ kind of the slot at ($80) (y = 1: id, y + 1: quantity); an inventory
;   slot's 9-bit id is kept in BQ_USE for the effect (BtlItemProp9) ]
.proc BtlPtrKind
        phx
        longa
        lda     $80
        sec
        sbc     #$321a
        cmp     #$00c0
        bcs     :+
        tax                             ; slot * 4
        lda     ($80),y                 ; id, quantity
        and     #$80ff
        bpl     :++
        and     #$00ff
        ora     #$0100
        bra     :++
:       lda     #0
        ldx     #$00c0                  ; (not the inventory: no stash)
:       cpx     #$00c0
        bcs     :+
        sta     f:BQ_USE,x
:       shorta
        plx
        iny
        lda     ($80),y
        dey
        rol
        lda     #0
        rol
        xba
        lda     ($80),y
        jmp     Kind
.endproc

; b:a = 9-bit id -> a = battle kind, b = 0 (the proxy, but the Megalixir
; targets all allies as the Alarm Clock does)
.proc Kind
        longa
        cmp     #$0152
        beq     Mega
        cmp     #$011d                  ; Grimoires $11D-$125: the Summon
        bcc     :+                      ; Book's kind (its summon path)
        cmp     #$0126
        bcs     :+
        shorta
        lda     #$ca
        bra     Done
Mega:   shorta
        lda     #$cc
        bra     Done
:       shorta
        jsl     ItemProxy
Done:   xba
        lda     #0
        xba
        rtl
.endproc

BQ_USE          = $7fcac0               ; 48 x 4 (slot * 4): the 9-bit id used

BV_ITEM9        = $7fcb80               ; the 9-bit item being used (0: none)
BQ_T            = $7fcb82               ; battle scratch (3)

; [ DoMagicAttack, after the ItemProp record is loaded to $289c: a 9-bit
;   item used from slot $26d5 gives its own record and its name (BV_ITEM9) ]
.proc BtlItemProp9
        php
        longai
        phx
        lda     a:$352a
        and     #$00ff
        beq     Out                     ; (summons keep a Grimoire's name)
        lda     #0
        sta     f:BV_ITEM9
        lda     a:$26d5
        sec
        sbc     #$321a
        cmp     #$00c0
        bcs     Out
        tax
        lda     f:BQ_USE,x
        cmp     #$0100
        bcc     Out
        sta     f:BQ_T
        shorta                          ; (b:a = the 9-bit id)
        jsl     Kind                    ; is it the item being used?
        cmp     a:$26d2
        longa
        bne     Out
        lda     f:BQ_T
        sta     f:BV_ITEM9
        cmp     #$0152                  ; Megalixir: Elixir on all allies
        bne     Out
        lda     #$0040                  ; 40 00 64 16 00 80
        sta     a:$289c
        lda     #$1664
        sta     a:$289e
        lda     #$8000
        sta     a:$28a0
Out:    plx
        plp
        rtl
.endproc

; [ use one of the slot at ($80) (y = quantity offset) ] z set if empty
.a8
.proc BtlDecQty
        lda     ($80),y
        dec
        sta     ($80),y
        and     #$7f
        bne     :+
        sta     ($80),y                 ; none left: quantity 0, bit 8 too
:       rtl
.endproc

; [ equipment record of inventory slot x / hand x -> $289c (8 bytes) ]
.proc BtlInvProp
        phx
        phy
        lda     a:$321c,x
        pha
        lda     a:$321b,x
        jmp     Prop9
.endproc

.proc BtlHandProp
        phx
        phy
        lda     a:$32dc,x
        pha
        lda     a:$32db,x
        jmp     Prop9
.endproc

; a = low id; stack: quantity (bit 7 = bit 8), y, x
.proc Prop9
        longa
        and     #$00ff
        asl
        asl
        asl
        tax
        shorta
        ldy     #0
        pla
        bmi     Hi
:       lda     f:EquipProp,x
        sta     a:$289c,y
        inx
        iny
        cpy     #8
        bne     :-
        bra     Done
Hi:     lda     f:EquipProp9,x
        sta     a:$289c,y
        inx
        iny
        cpy     #8
        bne     Hi
Done:   longa
        lda     #0
        shorta
        ply
        plx
        rtl
.endproc

; [ UpdateEnabledItems: who can equip inventory slot x (a = its kind) ]

; carry set and $353d = 0 (can) / 1 (cannot) for equipment with bit 8
; (ItemMask9 & the character's bit in $a9); else carry clear, a kept
.proc BtlCanUse9
        pha
        lda     a:$321c,x
        bpl     No
        lda     1,s
        cmp     #$b0
        bcs     No
        phx
        longa
        lda     a:$321b,x
        and     #$00ff
        asl
        tax
        lda     f:ItemMask9,x
        and     $a9
        tax                             ; (x16: z kept as the mask test)
        shorta
        beq     Cant
        stz     $353d
        bra     Yes
Cant:   lda     #1
        sta     $353d
Yes:    plx
        pla
        sec
        rtl
No:     pla
        clc
        rtl
.endproc

; [ equip change: z set if hand x and inventory slot y hold the same item ]
.proc BtlSameHandInv
        lda     a:$32db,x
        cmp     a:$321b,y
        bne     :+
        lda     a:$32dc,x
        eor     a:$321c,y
        and     #$80
:       rtl
.endproc

; [ battle item text: keep bit 8 of quantity a for the icon/name; a = count ]
.proc BtlQtyFlag
        pha
        and     #$80
        sta     f:$7f0000+bq_icon
        pla
        and     #$7f
        rtl
.endproc

; [ icon / name byte x of the item text (x = low id * 9 + k) ]
.proc BtlItemByte
        lda     f:$7f0000+bq_icon
        bne     :+
        lda     f:ItemName,x
        rtl
:       lda     f:ItemName9,x
        rtl
.endproc

.export BtlInvKindX, BtlInvKindY, BtlHandKindX, BtlPtrKind, BtlDecQty, BtlItemProp9
.export BV_ITEM9
.export BtlInvProp, BtlHandProp, BtlCanUse9, BtlSameHandInv, BtlQtyFlag
.proc BtlItemByte1
        lda     f:$7f0000+bq_icon
        bne     :+
        lda     f:ItemName+1,x
        rtl
:       lda     f:ItemName9+1,x
        rtl
.endproc

; [ equip change: hand x back onto inventory slot y (the same item) ]
.proc BtlHandOntoInv
        lda     a:$32dc,x
        and     #$7f
        sta     f:BQ_T
        lda     a:$321c,y
        and     #$7f
        clc
        adc     f:BQ_T
        cmp     #100
        bcc     :+
        lda     #99
:       sta     f:BQ_T
        lda     a:$321c,y
        and     #$80
        ora     f:BQ_T
        sta     a:$321c,y
        rtl
.endproc

; [ equip change: the hand's quantity $04 with bit 8 of slot y ] a out
.proc BtlHandQty
        lda     a:$321c,y
        and     #$80
        ora     $04
        rtl
.endproc

; [ equip change: more of the same arrows from slot y onto hand x (to 20) ]
.proc BtlArrowsOntoHand
        lda     a:$32dc,x
        and     #$7f
        eor     #$ff
        sec
        adc     #20                     ; room = 20 - hand
        sta     $00
        lda     a:$321c,y
        and     #$7f
        sta     $01                     ; count in the slot
        cmp     $00
        bcc     All
        beq     All
        lda     a:$32dc,x               ; part: fill the hand
        clc
        adc     $00
        sta     a:$32dc,x
        lda     a:$321c,y
        sec
        sbc     $00                     ; (bit 7 kept: count > room)
        sta     a:$321c,y
        rtl
All:    lda     a:$32dc,x               ; all of the slot
        clc
        adc     $01
        sta     a:$32dc,x
        lda     #$80
        sta     a:$321a,y
        lda     #0
        sta     a:$321b,y
        sta     a:$321c,y
        rtl
.endproc

.export BtlItemByte, BtlItemByte1, BtlHandOntoInv, BtlHandQty, BtlArrowsOntoHand

; ------------------------------------------------------------------------------

; Field (db 0): the item given or selected is $08FB; its bit 8 is FLD_ID8.
; Spoils ($1804-$180B, the treasure menu): bit n of $1815 is bit 8 of
; spoil n; bit 7 of $1815 holds a monster chest's bit 8 over its battle.

FLD_ID8         = $7fca88               ; bit 8 of $08FB (0 or 1)
FLD_T           = $7fca8a               ; 2: count, bit 7 of the quantity

; [ give item $08FB (+ FLD_ID8): carry set if the inventory is full ]
.a8
.proc GiveItem9
        php
        shorta
        longi
        phx
        phy
        lda     f:FLD_ID8
        and     #$01
        xba
        lda     a:$08fb
        jsl     ItemProxy               ; arrows come 10 at a time
        ldx     #1
        cmp     #$54
        bcc     :+
        cmp     #$60
        bcs     :+
        ldx     #10
:       txa
        sta     f:FLD_T
        lda     f:FLD_ID8
        lsr
        lda     #0
        ror                             ; bit 8 -> $80
        sta     f:FLD_T+1
Loop:   ldy     #0                      ; the same item, not yet 99
Same:   lda     a:$1440,y
        cmp     a:$08fb
        bne     :+
        lda     a:$1441,y
        eor     f:FLD_T+1
        bmi     :+
        cmp     #99
        bne     Add
:       iny
        iny
        cpy     #$0060
        bne     Same
        ldy     #0                      ; an empty slot
Empty:  lda     a:$1440,y
        beq     Put
        iny
        iny
        cpy     #$0060
        bne     Empty
        ply
        plx
        plp
        sec
        rtl
Put:    lda     a:$08fb
        sta     a:$1440,y
        lda     f:FLD_T+1
        sta     a:$1441,y
Add:    lda     a:$1441,y
        and     #$7f
        clc
        adc     f:FLD_T
        cmp     #100
        bcc     Fit
        sbc     #99                     ; (carry set) the rest elsewhere
        sta     f:FLD_T
        lda     #99
        ora     f:FLD_T+1
        sta     a:$1441,y
        bra     Loop
Fit:    ora     f:FLD_T+1
        sta     a:$1441,y
        ply
        plx
        plp
        clc
        rtl
.endproc

; [ event $E1 / $FC: take item a (bit 8 = FLD_ID8) from the inventory or a
;   character's first hand ]
.proc TakeItem9
        php
        shorta
        longi
        phx
        phy
        sta     f:FLD_T
        lda     f:FLD_ID8
        lsr
        lda     #0
        ror
        sta     f:FLD_T+1
        ldy     #0
Inv:    lda     a:$1440,y
        cmp     f:FLD_T
        bne     :+
        lda     a:$1441,y
        eor     f:FLD_T+1
        bpl     Take
:       iny
        iny
        cpy     #$0060
        bne     Inv
        ldy     #0
Hand:   lda     a:$1033,y
        cmp     f:FLD_T
        bne     :+
        lda     a:$1034,y
        eor     f:FLD_T+1
        bpl     TakeH
:       longa
        tya
        clc
        adc     #$0040
        tay
        shorta
        cpy     #$0140
        bne     Hand
        bra     Done
TakeH:  lda     #0
        sta     a:$1033,y
        sta     a:$1034,y
        bra     Done
Take:   lda     #0
        sta     a:$1440,y
        sta     a:$1441,y
Done:   lda     #0
        sta     f:FLD_ID8
        ply
        plx
        plp
        rtl
.endproc

F7_ID8          = $70470e               ; 1: the next $f7 asks for item $100 + n
                                        ; (special $ac; EXT9 +$70E, cleared
                                        ; on a new game)

; [ special $ac: the next event command $f7 asks for item $100 + n;
;   $ad: it has a fail branch (F7 n L: L bytes run with the item, the
;   rest without it) ]
.proc F7Hi9
        lda     f:F7_ID8
        ora     #1
        sta     f:F7_ID8
        rtl
.endproc

.proc F7Br9
        lda     f:F7_ID8
        ora     #2
        sta     f:F7_ID8
        rtl
.endproc

; [ $f7: x = the event buffer offset of its item byte ($09d5,x): carry
;   set: go on (the item chosen, $08fb / FLD_ID8, is the one asked for,
;   F7_ID8 bit 0 its bit 8: one taken; or a fail branch, special $ad);
;   v set: none chosen. F7_ID8 cleared. ]
.proc F7Check9
        lda     f:F7_ID8
        pha                             ; 1,s: $ac / $ad bits
        lda     #0
        sta     f:F7_ID8
        lda     a:$08fb
        cmp     #$ff
        beq     Fail
        lda     a:$09d5,x
        cmp     a:$08fb
        bne     Fail
        lda     1,s
        and     #1
        cmp     f:FLD_ID8
        bne     Fail
        sta     f:F7_ID8                ; (bit 8, for F7Take9)
        lda     a:$08fb
        jsl     F7Take9                 ; one taken (F7_ID8 cleared)
        lda     1,s
        and     #2
        beq     Go0
        lda     #1                      ; the branch: past its length byte
        bra     Go
Fail:   lda     1,s
        and     #2
        beq     No
        jsr     ReadL                   ; the branch: past it, to the rest
        inc     a
Go:     longa
        and     #$00ff
        clc
        adc     f:$0009d3
        sta     f:$0009d3
        shorta
Go0:    pla
        sec
        clv
        rtl
No:     pla
        lda     a:$08fb
        cmp     #$ff
        bne     :+
        sep     #$40                    ; v: none chosen
        clc
        rtl
:       clc
        clv
        rtl

; the script byte at $09d3 (an extended event's)
ReadL:  phx
        php
        longa
        lda     f:$0009d3
        tax
        shorta
        lda     f:EVT9_BANK
        phb
        pha
        plb
        lda     a:$0000,x
        plb
        plp
        plx
        rts
.endproc

; [ $f7: one of item a (low byte; bit 8 = F7_ID8) taken from the
;   inventory (quantity bit 7 is the id's bit 8); the vanilla $ec-$fd are
;   kept (key items) ]
.proc F7Take9
        php
        shorta
        longi
        phx
        pha                             ; 1,s: the low byte
        lda     f:F7_ID8
        bne     Take
        lda     1,s
        cmp     #$ec
        beq     Out
        cmp     #$fe
        bcs     Take
        cmp     #$ed
        bcs     Out
Take:   ldx     #0
Find:   lda     a:$1440,x
        cmp     1,s
        bne     Next
        lda     a:$1441,x
        and     #$80
        beq     :+
        lda     #1
:       cmp     f:F7_ID8
        beq     Less
Next:   inx
        inx
        cpx     #$0060
        bne     Find
        bra     Out
Less:   lda     a:$1441,x
        dec     a
        sta     a:$1441,x
        and     #$7f
        bne     Out
        stz     a:$1440,x
        stz     a:$1441,x
Out:    pla
        lda     #0
        sta     f:F7_ID8
        plx
        plp
        rtl
.endproc

; [ field item window: inventory pair x listed? carry set (by its kind:
;   ItemProxy; field-usable $ce-$e6 and key items $eb-$fd, as vanilla) ]
.proc FldListOk9
        php
        longa
        lda     a:$1440,x               ; id, quantity (bit 7: id bit 8)
        bit     #$8000
        php
        and     #$00ff
        plp
        beq     :+
        ora     #$0100
:       jsl     ItemProxy
        and     #$00ff
        shorta
        cmp     #$ce
        bcc     No
        cmp     #$e7
        bcc     Yes
        cmp     #$eb
        bcc     No
        cmp     #$fe
        bcs     No
Yes:    plp
        sec
        rtl
No:     plp
        clc
        rtl
.endproc

; [ field item window: 9 letters of the name of list entry $3d (x = its
;   low id * 9) to $0774,y (bit 8: quantity bit 7) ]
.proc FldItemName9
        php
        shorta
        longi
        phx
        ldx     $3d
        lda     a:$0713,x
        plx
        pha                             ; 1,s: bit 7 = id bit 8
        lda     #9
        sta     $08
Loop:   lda     1,s
        bmi     :+
        lda     f:ItemName,x
        bra     :++
:       lda     f:ItemName9,x
:       sta     a:$0774,y
        iny
        inx
        dec     $08
        bne     Loop
        pla
        plp
        rtl
.endproc

; [ field item window: FLD_ID8 = bit 8 of inventory pair x ($0712 list) ]
.proc FldSelId8
        php
        shorta
        lda     a:$0713,x
        rol
        lda     #0
        rol
        sta     f:FLD_ID8
        plp
        rtl
.endproc

; [ treasure menu: spoil x (0-7) of $1815 into quantity bit 7 ] a = qty
.proc TreasQty
        pha
        phx
        lda     a:$1815
:       cpx     #0
        beq     :+
        lsr
        dex
        bra     :-
:       plx
        lsr
        pla
        bcc     :+
        ora     #$80
:       rtl
.endproc

; [ treasure menu: spoil pair y onto inventory pair x if the same 9-bit
;   item and the sum fits: carry clear if merged ]
.proc TreasMerge
        lda     $ff28,y
        cmp     a:$1440,x
        bne     No
        lda     $ff29,y
        eor     a:$1441,x
        bmi     No
        lda     $ff29,y
        and     #$7f
        sta     f:FLD_T
        lda     a:$1441,x
        and     #$7f
        clc
        adc     f:FLD_T
        cmp     #100
        bcs     No
        sta     f:FLD_T
        lda     a:$1441,x
        and     #$80
        ora     f:FLD_T
        sta     a:$1441,x
        clc
        rtl
No:     sec
        rtl
.endproc

; [ treasure menu: spoil pair x onto inventory pair y ] a8 out: 0 merged,
;   1 the same item but over 99 (z from a)
.proc TreasMergeYX
        phx
        phy
        plx                             ; x = inventory, y = spoil
        ply
        lda     $ff28,y
        cmp     a:$1440,x
        bne     Other
        lda     $ff29,y
        eor     a:$1441,x
        bmi     Other
        jsl     TreasMerge
        lda     #0
        bcc     Done
        lda     #1
        bra     Done
Other:  lda     #2
Done:   phx                             ; swap back
        phy
        plx
        ply
        cmp     #0
        rtl
.endproc

.export GiveItem9, TakeItem9, FldSelId8, F7Check9, FldListOk9, FldItemName9, TreasQty, TreasMerge, TreasMergeYX

; ------------------------------------------------------------------------------

; Shops (menu, db $7e): stock from ShopTbl9 (9-bit ids); SHOP_HI[row] is
; bit 8 of shop row n; prices from ItemPriceU24 (24-bit, all 512 ids).

; (not at $7fcab0, until 2026-12-24: the menu's text tiles go over it)
SHOP_HI         = $7fa8e0               ; 9 bytes
SELL_UNIT       = $7fa8ea               ; 3: unit sell price

        .include "../build/u/shop9.asm"

.a8
.i16

; [ shop row y: a = low id ($FF: end); SHOP_HI[y] = bit 8 ]
.proc ShopItem9
        php
        phx
        longa
        lda     a:$1a00
        and     #$00ff
        asl
        asl
        asl
        asl
        sta     f:$7f0000+mv_tmp9
        tya
        asl
        clc
        adc     f:$7f0000+mv_tmp9
        tax
        lda     f:ShopTbl9,x
        tyx
        xba
        sta     f:SHOP_HI,x             ; (+1 gets the low id: rewritten)
        xba
        and     #$00ff
        plx
        plp
        rtl
.endproc

; [ x = 3 * (9-bit id: low a8 + SHOP_HI[row x]) ] (internal, a16 out)
.a8
.proc Id9Times3
        pha
        lda     f:SHOP_HI,x
        and     #$01
        xba
        pla
        longa
        sta     f:$7f0000+mv_tmp9
        asl
        clc
        adc     f:$7f0000+mv_tmp9
        tax
        rts
.endproc

; [ shop row $1a80, id $5d: ($51) = its 24-bit price, $51 += 2; x = low
;   16 bits, a = high byte ]
.proc ShopPrice9
        php
        shorta
        longi
        ldx     a:$1a80
        lda     $5d
        jsr     Id9Times3
        lda     f:ItemPriceU24,x
        sta     ($51)
        inc     $51
        inc     $51
        pha
        shorta
        lda     f:ItemPriceU24+2,x
        sta     ($51)
        plx
        plp
        rtl
.endproc

; [ shop list: mv_idhi = bit 8 of row $1a80 (a kept) ]
.proc ShopIdHi
        php
        longa
        pha
        lda     a:$1a80
        and     #$00ff
        tax
        lda     f:SHOP_HI,x
        and     #$0001
        sta     f:$7f0000+mv_idhi
        pla
        plp
        rtl
.endproc

; [ shop: the item under the cursor ($1b7b) for CheckClassEquip: a = low
;   id in, its kind out; mv_id9 = the 9-bit id ]
.proc ShopClassId
        php
        phx
        shorta
        longi
        pha
        lda     a:$1b7b
        longa
        and     #$00ff
        tax
        shorta
        lda     f:SHOP_HI,x
        and     #$01
        xba
        pla
        longa
        sta     f:$7f0000+mv_id9
        jsl     ItemProxy
        and     #$00ff
        plx
        plp
        rtl
.endproc

; [ the 9-bit id a (a16) -> its kind (a, 8 bits), and mv_id9 for
;   CheckClassEquip (menu/shop9.asm) ]
.pushseg
.segment "ex_menu2"
.proc ShopKind9
        php
        longa
        phx
        sta     f:$7f0000+mv_id9
        jsl     ItemProxy
        and     #$00ff
        plx
        plp
        rtl
.endproc
.popseg
.export ShopKind9

; [ buy: inventory pair x gets bit 8 of the row bought ($1b7b) ]
.proc ShopBuyHi
        php
        shorta
        longi
        phx
        lda     a:$1b7b
        longa
        and     #$00ff
        tax
        shorta
        lda     f:SHOP_HI,x
        plx
        lsr
        bcc     :+
        lda     a:$1441,x
        ora     #$80
        sta     a:$1441,x
:       plp
        rtl
.endproc

; [ sell: SELL_UNIT = half the price of inventory pair $1b98 (1 for the
;   ethers $D1-$D3) ]
.proc SellUnit9
        php
        shorta
        longi
        phx
        ldx     a:$1b98
        lda     a:$1441,x
        rol
        lda     #0
        rol
        xba
        lda     a:$1440,x
        longa
        sta     f:$7f0000+mv_tmp9
        cmp     #$00d1
        bcc     :+
        cmp     #$00d4
        bcs     :+
        lda     #1
        sta     f:SELL_UNIT
        lda     #0
        sta     f:SELL_UNIT+2
        bra     Done
:       lda     f:$7f0000+mv_tmp9
        asl
        clc
        adc     f:$7f0000+mv_tmp9
        tax
        shorta                          ; price >> 1, 24 bits
        lda     f:ItemPriceU24+2,x
        lsr
        sta     f:SELL_UNIT+2
        lda     f:ItemPriceU24+1,x
        ror
        sta     f:SELL_UNIT+1
        lda     f:ItemPriceU24,x
        ror
        sta     f:SELL_UNIT
Done:   plx
        plp
        rtl
.endproc

; [ sell: $37-$39 = SELL_UNIT x $60 (24 bits) ]
.proc SellTotal9
        php
        shorta
        longi
        stz     $37
        stz     $38
        stz     $39
        lda     $60
        beq     Done
Add:    longa
        lda     $37
        clc
        adc     f:SELL_UNIT
        sta     $37
        shorta
        lda     $39
        adc     f:SELL_UNIT+2
        sta     $39
        dec     $60
        bne     Add
Done:   plp
        rtl
.endproc

; [ sell: mv_idhi = bit 8 of inventory pair $1b98 (a kept) ]
.proc SellIdHi
        php
        longa
        pha
        ldx     a:$1b98
        lda     a:$1441,x
        and     #$0080
        beq     :+
        lda     #1
:       sta     f:$7f0000+mv_idhi
        pla
        plp
        rtl
.endproc

; [ sell: inventory pair $1b98 loses $1b97 items (bit 8 kept) ]
.proc SellQty9
        php
        shorta
        longi
        ldx     a:$1b98
        lda     a:$1441,x
        sec
        sbc     a:$1b97
        sta     a:$1441,x
        and     #$7f
        bne     :+
        sta     a:$1441,x
        sta     a:$1440,x
:       plp
        rtl
.endproc

; shop kinds (0 weapons, 1 armour, 2 items): the SNES 0-31, then the GBA's
ShopTypeTbl9:
        .byte   0,0,0,0,0,0,0,0,0,0,1,1,1,1,1,1
        .byte   1,1,2,2,2,2,0,1,2,2,0,1,0,1,2,2
        .byte   1,2,2,0,2,2,2,0,1,2,0,1,2,2,2,2

; [ Fat Chocobo: carry set if pair y ($1340) holds inventory pair x's item
;   (bit 8 too) and the sum fits in 99 ]
.proc FatSame
        lda     a:$1340,y
        cmp     a:$1440,x
        bne     No
        lda     a:$1341,y
        eor     a:$1441,x
        bmi     No
        lda     a:$1341,y
        and     #$7f
        sta     f:$7f0000+mv_tmp9
        lda     a:$1441,x
        and     #$7f
        clc
        adc     f:$7f0000+mv_tmp9
        cmp     #100
        bcs     No
        sec
        rtl
No:     clc
        rtl
.endproc

; [ Fat Chocobo: a = quantity of pair y + inventory pair x, bit 8 of x ]
.proc FatPut
        lda     a:$1341,y
        and     #$7f
        sta     f:$7f0000+mv_tmp9
        lda     a:$1441,x
        and     #$7f
        clc
        adc     f:$7f0000+mv_tmp9
        sta     f:$7f0000+mv_tmp9
        lda     a:$1441,x
        and     #$80
        ora     f:$7f0000+mv_tmp9
        rtl
.endproc

; [ item menu: use 9-bit item of inventory pair x: carry set if used ]
; Megalixir: every party member not dead or stone gets full HP and MP.
.proc MenuUse9
        php
        shorta
        longi
        lda     a:$1440,x
        cmp     #$52
        bne     No
        lda     a:$1441,x
        bpl     No
        phx
        ldx     #0
Char:   lda     a:$1000,x
        and     #$1f
        beq     Next
        lda     a:$1003,x
        and     #$c0
        bne     Next
        longa
        lda     a:$1009,x               ; max HP -> HP
        sta     a:$1007,x
        lda     a:$100d,x               ; max MP -> MP
        sta     a:$100b,x
        shorta
Next:   longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Char
        plx
        lda     a:$1441,x               ; one used (bit 8 kept)
        dec
        sta     a:$1441,x
        and     #$7f
        bne     :+
        sta     a:$1441,x
        sta     a:$1440,x
:       plp
        sec
        rtl
No:     plp
        clc
        rtl
.endproc

.export FatSame, FatPut, MenuUse9
.export ShopTypeTbl9
.export ShopItem9, ShopPrice9, ShopIdHi, ShopClassId, ShopBuyHi
.export SellUnit9, SellTotal9, SellIdHi, SellQty9

; ------------------------------------------------------------------------------

; Monster HP above 65535 (P3 M0): battle object +$71 is bit 16-23 of the
; current HP, +$72 of the max HP (never used before; InitRAM clears them,
; so characters keep 0 there). The attacker/target buffers copy whole
; records, so the bytes follow.

HP_HI           = $71                   ; + object: current HP bits 16-23
HPM_HI          = $72                   ; max HP bits 16-23

; [ ApplyDmg for target y (damage buffer index), object x ($a9) ]
; a16 i16 db $7e in and out; HP, dead and critical status as the original
.a16
.proc BtlApplyHp9
        lda     a:$34d4,y
        bpl     Dmg
        and     #$3fff                  ; restore
        clc
        adc     a:$2007,x
        sta     a:$2007,x
        shorta
        lda     a:$2000+HP_HI,x
        adc     #0
        sta     a:$2000+HP_HI,x
        longa
        bra     Cap
Dmg:    and     #$bfff
        sta     a:$2898
        shorta
        lda     a:$2007,x
        ora     a:$2008,x
        ora     a:$2000+HP_HI,x
        longa
        beq     Dead0                   ; already 0
        sec
        lda     a:$2007,x
        sbc     a:$2898
        sta     a:$2007,x
        shorta
        lda     a:$2000+HP_HI,x
        sbc     #0
        sta     a:$2000+HP_HI,x
        bcc     Died                    ; below 0
        ora     a:$2007,x
        ora     a:$2008,x
        longa
        bne     Cap
Died:   longa
        jsl     Deathless9              ; ex/pose9.asm
        bcs     Cap
        shorta
        inc     a:$3907                 ; targets that died
        longa
Dead0:  tya
        asl
        tax
        shorta
        lda     a:$338e,x               ; dead status
        and     #$fe
        ora     #$80
        sta     a:$338e,x
        longa
        ldx     $a9
        lda     #0
        sta     a:$2007,x
        shorta
        sta     a:$2000+HP_HI,x
        longa
Cap:    shorta                          ; current >= max: = max
        lda     a:$2000+HP_HI,x
        cmp     a:$2000+HPM_HI,x
        longa
        bcc     Crit
        bne     Max
        lda     a:$2007,x
        cmp     a:$2009,x
        bcc     Crit
Max:    lda     a:$2009,x
        sta     a:$2007,x
        shorta
        lda     a:$2000+HPM_HI,x
        sta     a:$2000+HP_HI,x
        longa
        bra     NoCrit
Crit:   lda     a:$2009,x               ; max / 4 (24 bits) >= current?
        sta     f:BQ_T
        shorta
        lda     a:$2000+HPM_HI,x
        lsr
        sta     f:BQ_T+2
        longa
        lda     f:BQ_T
        ror
        sta     f:BQ_T
        shorta
        lda     f:BQ_T+2
        lsr
        sta     f:BQ_T+2
        longa
        lda     f:BQ_T
        ror
        sta     f:BQ_T                  ; BQ_T (3) = max / 4
        shorta
        lda     f:BQ_T+2
        cmp     a:$2000+HP_HI,x
        longa
        bcc     NoCrit                  ; max/4 < current
        bne     Set
        lda     f:BQ_T
        cmp     a:$2007,x
        bcc     NoCrit
Set:    tya
        asl
        tax
        shorta
        lda     a:$3391,x               ; critical status
        ora     #$01
        sta     a:$3391,x
        longa
        ldx     $a9
        rtl
NoCrit: shorta
        lda     a:$2006,x               ; clear critical status
        and     #$fe
        sta     a:$2006,x
        longa
        rtl
.endproc
.a8

.a16
; [ target buffer: $a4 = max HP - HP (24 bits), at most 9999 ] a16
.proc HpDiffA4
        sec
        lda     a:$2709
        sbc     a:$2707
        sta     $a4
        shorta
        lda     a:$2700+HPM_HI
        sbc     a:$2700+HP_HI
        longa
        bne     Cap
        lda     $a4
        cmp     #10000
        bcc     :+
Cap:    lda     #9999
        sta     $a4
:       rtl
.endproc

; [ attacker HP, at most $ffff ] a16 out
.proc AtkHpSat
        shorta
        lda     a:$2680+HP_HI
        longa
        bne     :+
        lda     a:$2687
        rtl
:       lda     #$ffff
        rtl
.endproc

; [ object x max HP, at most $ffff ] a16 out
.proc ObjMaxSat
        shorta
        lda     a:$2000+HPM_HI,x
        longa
        bne     :+
        lda     a:$2009,x
        rtl
:       lda     #$ffff
        rtl
.endproc
.a8

; [ $3945 = attacker HP / target max HP / target HP, at most $ffff ] a8
.proc AtkHp3945
        php
        longa
        jsl     AtkHpSat
        sta     a:$3945
        lda     #0                      ; (b = 0: the caller transfers a to x)
        plp
        rtl
.endproc

.proc TgtMax3945
        php
        longa
        shorta
        lda     a:$2700+HPM_HI
        longa
        bne     Sat
        lda     a:$2709
        bra     Put
Sat:    lda     #$ffff
Put:    sta     a:$3945
        lda     #0
        plp
        rtl
.endproc

.proc TgtCur3945
        php
        shorta
        lda     a:$2700+HP_HI
        longa
        bne     Sat
        lda     a:$2707
        bra     Put
Sat:    lda     #$ffff
Put:    sta     a:$3945
        lda     #0
        plp
        rtl
.endproc

.export BtlApplyHp9, HpDiffA4, AtkHpSat, ObjMaxSat, AtkHp3945, TgtMax3945, TgtCur3945

; ------------------------------------------------------------------------------

; 9-bit monster ids (P3 M0): the GBA's new monsters are $100-$13A (no low
; byte $FF: it means "none" in the type lists). Bit 8 of the three monster
; types of a formation is BattleHi9 (bit n = type n); in battle it is kept
; per type slot in TYPE_HI (the slot of $29AD, $29B1, $358B, $3588).

TYPE_HI         = $7fcb88               ; 3: bit 8 of monster type slot 0-2
GFXBUF          = $7fcb8c               ; 4: MonsterGfxProp entry being read

        .include "../build/u/monster9.asm"
        .include "../build/u/item_name9.asm"
        .include "../build/u/monster_name9.asm"

        .include "../build/u/battle9.asm"       ; BattleProp9, BattleHi9 (768)
        .include "../build/u/monster_gfx9.asm"  ; the new monsters' sprites
        .include "../build/u/monster_gfxv9.asm" ; the SNES's monsters, as Advance has them
OLD_COUNT       = $e0                   ; (tools/gba_monsters.py)
.segment "ex_items"
GFX9_OWN        = $7fcb90               ; 1: the monster being loaded uses MonsterGfx9,
                                        ; 2: MonsterGfxV9 (the size is the SNES's)

.a8
.i16

; [ formation loaded: TYPE_HI from BattleHi9 ($1800, 9 bits) ]
.proc BtlTypesHi
        php
        phx
        longa
        lda     a:$1800
        and     #$03ff                  ; (10 bits: $1801 bit 1 = bit 9)
        tax
        shorta
        lda     f:BattleHi9,x
        ldx     #0
:       lsr
        pha
        lda     #0
        rol
        sta     f:TYPE_HI,x
        pla
        inx
        cpx     #3
        bne     :-
        plx
        lda     #0
        xba                             ; (b = 0)
        plp
        rtl
.endproc

; [ a formation's monster positions -> $29a5-$29ac ] (x = set * 8, y = 0;
; MonsterPos, or MonsterPosHi9 when the formation's BattleHi9 bit 3 is set)
.proc MonPos9
        php
        shorta
        phx
        longa
        lda     a:$1800
        and     #$03ff
        tax
        shorta
        lda     f:BattleHi9,x
        plx
        and     #8
        bne     Hi
:       lda     f:MonsterPos,x
        sta     a:$29a5,y
        inx
        iny
        cpy     #8
        bne     :-
        bra     Out
Hi:     lda     f:MonsterPosHi9,x
        sta     a:$29a5,y
        inx
        iny
        cpy     #8
        bne     Hi
Out:    lda     #0
        xba                             ; (b = 0)
        plp
        rtl
.endproc

; [ duplicate types: z set if type x (a = its low id) is type y ]
.proc SameTypeXY
        cmp     a:$29ad,y
        bne     :+
        phx
        lda     f:TYPE_HI,x
        tyx
        eor     f:TYPE_HI,x
        plx
        and     #$01
:       rtl
.endproc

; [ monster type slot x: $bc = bit 8 ]
.proc TypeHiBc
        lda     f:TYPE_HI,x
        sta     $bc
        rtl
.endproc

; [ InitMonster: carry set if $bb/$bc is $1xx (MonsterProp9 -> $289c) ]
.proc LoadMonster9
        lda     #0
        sta     f:AI9
        dec                             ; (either list)
        sta     f:MOON9
        lda     $bc
        beq     No
        phx
        phy
        php
        longa
        lda     $bb
        and     #$00ff
        sta     f:BQ_T
        asl
        asl
        clc
        adc     f:BQ_T                  ; * 5
        asl
        asl                             ; * 20
        tax
        lda     $bb                     ; converted GBA AI: the tables 9
        and     #$00ff
        phx
        tax
        shorta
        lda     f:MonsterAI9Own,x
        sta     f:AI9
        plx
        ldy     #0
:       lda     f:MonsterProp9,x
        sta     a:$289c,y
        inx
        iny
        cpy     #20
        bne     :-
        plp
        ply
        plx
        sec
        rtl
No:     phx                             ; an original: whose actions are its?
        lda     $bb
        longa
        and     #$00ff
        tax
        shorta
        lda     f:MonMoon9,x
        sta     f:MOON9
        lda     f:MonsterAiO9,x         ; one that acts as on Advance?
        beq     Own                     ; (tools/gba_ai.py originals)
        phy
        php
        sta     f:AI9
        longa
        and     #$00ff
        dec
        sta     f:BQ_T
        asl
        asl
        clc
        adc     f:BQ_T                  ; * 5
        asl
        asl                             ; * 20
        tax
        shorta
        ldy     #0
:       lda     f:MonsterPropA9,x
        sta     a:$289c,y
        inx
        iny
        cpy     #20
        bne     :-
        plp
        ply
        plx
        sec
        rtl
Own:    plx
        clc
        rtl
.endproc

; [ InitMonster, object x: HP bits 16-23 and MP = HP / 16 (at most $ffff) ]
.proc MonsterHpHi
        lda     $bc
        beq     Done
        phy
        phx
        longa
        lda     $bb
        and     #$00ff
        tax
        shorta
        lda     f:MonsterHpHi9,x
        plx
        phx
        sta     a:$2000+HP_HI,x
        sta     a:$2000+HPM_HI,x
        cmp     #8 
        bcs     Max
        sta     f:BQ_T+2
        longa
        lda     a:$2007,x
        sta     f:BQ_T
        ldy     #3                      ; MP = HP / 8, as on Advance (0x8f258)
Sh:     shorta                          ; BQ_T (24 bits) >> 1
        lda     f:BQ_T+2
        lsr
        sta     f:BQ_T+2
        longa
        lda     f:BQ_T
        ror
        sta     f:BQ_T
        dey
        bne     Sh
        bra     Put
Max:    longa
        lda     #$ffff
        sta     f:BQ_T
Put:    lda     f:BQ_T
        sta     a:$200b,x
        sta     a:$200d,x
        lda     #0                      ; (b = 0: battle code transfers a to x)
        shorta
        plx
        ply
Done:   rtl
.endproc

; [ victory: add the XP / gil of monster type slot x to $3591 / $3594 ]
.proc AddMonsterXP
        php
        jsr     Index9
        lda     f:BQ_T
        bne     Hi
        lda     f:MonsterXP,x
        bra     Add
Hi:     lda     f:MonsterXP9,x
Add:    clc
        adc     a:$3591
        sta     a:$3591
        shorta
        lda     a:$3593
        adc     #0
        sta     a:$3593
        longa                           ; (b = 0)
        lda     #0
        plp
        rtl
.endproc

.a8
.proc AddMonsterGil
        php
        jsr     Index9g
        lda     f:BQ_T
        bne     Hi
        lda     f:MonsterGil,x
        bra     Add
Hi:     lda     f:MonsterGil9,x
Add:    clc
        adc     a:$3594
        sta     a:$3594
        shorta
        lda     a:$3596
        adc     #0
        sta     a:$3596
        longa                           ; (b = 0)
        lda     #0
        plp
        rtl
.endproc

; [ DropGil: $393d = gil of monster type slot y ]
.a8
.proc GilOfSlot
        php
        phx
        tyx
        jsr     Index9g
        lda     f:BQ_T
        bne     Hi
        lda     f:MonsterGil,x
        bra     Put
Hi:     lda     f:MonsterGil9,x
Put:    sta     a:$393d
        plx
        plp
        rtl
.endproc

; x = type slot -> x = id * 2 (low byte), BQ_T = bit 8; a16 out
.a8
Index9: lda     a:$358b,x
        bra     Ix
Index9g:
        lda     a:$3588,x
Ix:     pha
        lda     f:TYPE_HI,x
        sta     f:BQ_T
        lda     #0
        sta     f:BQ_T+1
        pla
        longa
        and     #$00ff
        asl
        tax
        lda     f:BQ_T
        and     #$00ff
        rts
.a8

; [ btlgfx: GFXBUF = MonsterGfxProp entry of type a (low id), slot $0a ]
.proc GfxPropBuf
        php
        phx
        pha
        longa
        lda     $0a
        and     #$00ff
        tax
        shorta
        lda     f:TYPE_HI,x
        xba
        pla
        longa
        cmp     #$0100
        bcs     Hi
        asl
        asl
        tax
        cpx     #OLD_COUNT * 4
        bcs     Snes
        lda     f:MonsterGfxPropV9,x    ; Advance's picture?
        ora     f:MonsterGfxPropV9+2,x
        beq     Snes
        lda     f:MonsterGfxPropV9,x
        sta     f:GFXBUF
        lda     f:MonsterGfxPropV9+2,x
        sta     f:GFXBUF+2
        lda     #2
        bra     Own
Snes:   lda     f:MonsterGfxProp,x
        sta     f:GFXBUF
        lda     f:MonsterGfxProp+2,x
        sta     f:GFXBUF+2
        bra     Done
Hi:     and     #$00ff
        pha
        asl
        asl
        tax
        lda     f:MonsterGfxProp9,x
        sta     f:GFXBUF
        lda     f:MonsterGfxProp9+2,x
        sta     f:GFXBUF+2
        plx
        lda     f:MonsterGfx9Own,x
        bra     Own
Done:   lda     #0
Own:    shorta
        sta     f:GFX9_OWN
        plx
        plp
        rtl
.endproc

; [ ChangeBossFrame, slot y (a: the form): GFXBUF is that monster's, not the last one drawn's ]
.proc FrameProp9
        php
        pha
        phx
        phy
        lda     $0a
        pha
        lda     a:$29b5,y
        cmp     #$ff
        beq     Out
        sta     $0a
        tax
        lda     a:$29b1,x
        jsl     GfxPropBuf
Out:    pla
        sta     $0a
        ply
        plx
        pla
        plp
        rtl
.endproc
.export FrameProp9

; [ loader, normal monster: size byte x (x = size index * 2 (+1)) ]
.proc GfxSize9
        lda     f:GFX9_OWN
        lsr                             ; (carry: a new monster)
        bcs     :+
        lda     f:MonsterGfxSize,x
        rtl
:       lda     f:MonsterGfxSize9,x
        rtl
.endproc

; [ loader: bank of the graphics (a = bank field 0-7) ]
.proc GfxBank9
        pha
        lda     f:GFX9_OWN
        bne     :+
        pla
        clc
        adc     #$09                    ; ^MonsterGfx1
        rtl
:       dec
        beq     :+
        pla
        clc
        adc     #^MonsterGfxV9_0        ; (one bank after the other: ff4u.lnk)
        pha
        lda     f:GFXBUF
        bpl     Low
        pla                             ; a boss's: the second eight
        clc
        adc     #8
        rtl
Low:    pla
        rtl
:       pla
        clc
        adc     #$b8                    ; ex_mgfx0
        cmp     #$bb                    ; ex_mgfx3 (the banks between are full)
        bcc     :+
        sbc     #$bb-$9f
:       rtl
.endproc

; [ loader: palette index a into BG palette x (as LoadMonsterPal);
;   carry set if loaded here (new monster sprites) ]
.proc GfxPal9
        pha
        lda     f:GFX9_OWN
        bne     :+
        pla
        clc
        rtl
:       pla
        php
        phx
        phy
        longa
        and     #$00ff
        asl
        asl
        asl
        asl                             ; index * 16 (2 per monster: 32 bytes)
        sta     f:BQ_T
        txa
        and     #$00ff
        asl
        asl
        asl
        asl
        asl
        tay                             ; BG palette * 32
        lda     f:GFX9_OWN
        and     #$0002
        bne     Old
        lda     f:BQ_T
        tax
        shorta
        lda     #32
        sta     f:BQ_T+2
@c:     lda     f:MonsterPal9,x
        sta     a:$ed50,y
        inx
        iny
        lda     f:BQ_T+2
        dec
        sta     f:BQ_T+2
        bne     @c
        longa                           ; (b = 0: callers transfer a to x)
        lda     #0
        shorta
        ply
        plx
        plp
        jsl     MorePals9               ; (three palettes: ex/pose9.asm)
        sec
        rtl
.a16
Old:    lda     f:GFXBUF                ; an old monster's 16 colours: by the monster (two
        bit     #$0080                  ; bosses can have one form), but some forms have
        beq     :+                      ; their own ($f49e; not right yet as the tiles are
        lda     a:$f49e                 ; loaded, but DrawBoss comes after)
        and     #$003f
        tax
        lda     f:BossPalV9,x
        and     #$00ff
        beq     :+
        dec
        bra     :++
:       lda     f:GFXBUF+1
        and     #$00ff
:       asl
        asl
        asl
        asl
        asl
        tax
        lda     #16
        sta     f:BQ_T
:       lda     f:MonsterPalV9,x
        sta     a:$ed50,y
        inx
        inx
        iny
        iny
        lda     f:BQ_T
        dec
        sta     f:BQ_T
        bne     :-
        shorta                          ; (b = 0)
        ply
        plx
        plp
        sec
        rtl
.a8
.endproc

.export GfxSize9, GfxBank9, GfxPal9

; [ btlgfx monster name of slot x (a = low id; not for the egg): b = bit 8 ]
.proc NameHiSlot
        pha
        lda     f:TYPE_HI,x
        xba
        pla
        rtl
.endproc

; [ byte x of the formation records (x = id * 8 + k): ids 512+ from
;   BattleProp9 ] a8 out
.proc BattlePropByte
        cpx     #$1000
        bcs     :+
        lda     f:BattleProp,x
        rtl
:       lda     f:BattleProp9 - $1000,x
        rtl
.endproc

.export BattlePropByte

; ------------------------------------------------------------------------------

; The new monsters' AI (tools/gba_ai.py): AIScript9, AICondScript9,
; AICond9, AIAction9 in place of the SNES tables when the monster being
; set up is $1xx (AI9, set by LoadMonster9); thresholds 17+ in AICondHP9.

AI9             = $7fcb92               ; 1: the monster being set up is $1xx
THR_HI          = $7fcb93               ; AI HP threshold bits 16-23
STEAL_HI        = $7fcb94               ; $80: the item being stolen is $1xx
MOON9           = $7fcb96               ; the original monster being set up:
                                        ; 1 moon's actions, 0 earth's, $ff
                                        ; the battle's place decides
MSG_HI          = $7fcb95               ; 1: message variable 3 is item $1xx
                                        ; (cleared once shown, btl_vwf.asm)

.pushseg
.segment "ex_ai9"
        .include "../build/u/ai9.asm"
.popseg

.a8
.i16

; [ GetScriptPtr arguments: y = table, a = its bank ]
.proc AiSelScript
        lda     f:AI9
        bne     :+
        ldy     #.loword(AIScript)
        lda     #^AIScript
        rtl
:       ldy     #.loword(AIScript9)
        lda     #^AIScript9
        rtl
.endproc

.proc AiSelCondScript
        lda     f:AI9
        bne     :+
        ldy     #.loword(AICondScript)
        lda     #^AICondScript
        rtl
:       ldy     #.loword(AICondScript9)
        lda     #^AICondScript9
        rtl
.endproc

; the SNES goes by the place ($38ef); Advance gave each monster its own
; script, and its new battles mix moon and earth monsters. -> z: earth's
.proc AiMoon
        lda     f:MOON9
        bpl     :+
        lda     a:$38ef
:       rtl
.endproc

.proc AiSelAction
        lda     f:AI9
        bne     :++
        jsl     AiMoon
        php
        ldy     #.loword(AIAction1)     ; the moon's: AIAction2
        plp
        beq     :+
        ldy     #.loword(AIAction2)
:       lda     #^AIAction1
        rtl
:       ldy     #.loword(AIAction9)
        lda     #^AIAction9
        rtl
.endproc

; [ byte x of the table ]
.proc AiRdScript
        lda     f:AI9
        bne     :+
        lda     f:AIScript,x
        rtl
:       lda     f:AIScript9,x
        rtl
.endproc

.proc AiRdCondScript
        lda     f:AI9
        bne     :+
        lda     f:AICondScript,x
        rtl
:       lda     f:AICondScript9,x
        rtl
.endproc

.proc AiRdCond
        lda     f:AI9
        bne     :+
        lda     f:AICond,x
        rtl
:       lda     f:AICond9,x
        rtl
.endproc

.proc AiRdAct1
        lda     f:AI9
        bne     :+
        lda     f:AIAction1,x
        rtl
:       lda     f:AIAction9,x
        rtl
.endproc

.proc AiRdAct2
        lda     f:AI9
        bne     :+
        lda     f:AIAction2,x
        rtl
:       lda     f:AIAction9,x
        rtl
.endproc

.pushseg
.segment "ex_ai9"
; [ $a9: bit 7 set / clear, + $80 the switch (tools/gba_ai.py AI_FLAGS) ]
; x: where in the monster's script ($3839 its turn, $3659 a counter): done
; once, it becomes "add 0 to variable 0" (the pictures' part knows no $f8)
.proc AiSwitch
        lda     a:$3838,x
        cmp     #$f8
        bne     :+
        lda     a:$3839,x
        cmp     $a9
        bne     :+
        lda     #$f4
        sta     a:$3838,x
        stz     a:$3839,x
        bra     Do
:       lda     a:$3658,x
        cmp     #$f8
        bne     Do
        lda     #$f4
        sta     a:$3658,x
        stz     a:$3659,x
Do:     lda     $a9                     ; (Zeromus EG's: ex/grim9.asm)
        cmp     #$7e
        beq     Zeg
        cmp     #$7d
        bne     :+
Zeg:    jml     ZegAi9
:       phx
        lda     $a9
        and     #$07
        tax
        lda     #0
        sec
:       rol
        dex
        bpl     :-
        pha                             ; its bit
        lda     $a9
        and     #$7f
        lsr3
        clc
        adc     #$10
        xba
        lda     #0
        xba
        tax
        pla
        bit     $a9
        bpl     Off
        ora     a:$1280,x
        bra     :+
Off:    eor     #$ff
        and     a:$1280,x
:       sta     a:$1280,x
        plx
        rtl
.endproc

.export AiSwitch

; [ $a9 set: a battle won without the party's dance ] (the SNES's list, and
; Advance's own: $08 in its record of 725, 726, 728, 745)
.proc NoWinAnim9
        phx
        php
        stz     $a9
        longa
        longi
        ldx     #0
:       lda     f:List,x
        beq     Out
        cmp     a:$1800
        beq     Yes
        inx
        inx
        bra     :-
Yes:    shorta
        inc     $a9
Out:    plp
        plx
        rtl
List:   .word   $00eb,$00f5,$00f0,$00fa,$01a9,$00fe,$00f3,$01b4,$01b7
        .word   $02d5,$02d6,$02d8,$02e9,0
.endproc

.export NoWinAnim9
.popseg

; [ AICond_01: threshold x / 2 -> $ad (16 bits), THR_HI (bits 16-23) ]
.proc AiHpThr
        php
        longa
        cpx     #17 * 2
        bcs     :+
        lda     f:AICondHP,x
        sta     $ad
        shorta
        lda     #0
        bra     Hi
:       lda     f:AICondHP9 - 17 * 2,x
        sta     $ad
        txa
        lsr
        tax
        shorta
        lda     f:AICondHPHi9 - 17,x
Hi:     sta     f:THR_HI
        plp
        rtl
.endproc

; [ AICond_01, a16: carry set if the threshold >= the HP of object x ]
.a16
.proc AiHpGe
        shorta
        lda     f:THR_HI
        cmp     a:$2000+HP_HI,x
        longa
        bne     :+                      ; (carry from the high bytes)
        lda     $ad
        cmp     a:$2007,x
:       rtl
.endproc
.a8
.import MonsterPos: far
.export MonPos9
.export BtlTypesHi, SameTypeXY, TypeHiBc, LoadMonster9, MonsterHpHi
; [ btlgfx: monster name byte x (x = id * 8 + k; ids $100+ from $800) ]
.proc MonNameByte
        cpx     #$0800
        bcs     :+
        lda     f:MonsterName,x
        rtl
:       lda     f:MonsterName9 - $800,x
        rtl
.endproc

.export AddMonsterXP, AddMonsterGil, GilOfSlot, GfxPropBuf, NameHiSlot, MonNameByte

.export AiMoon, AiSelScript, AiSelCondScript, AiSelAction, AiRdScript, AiRdCondScript
.export AiRdCond, AiRdAct1, AiRdAct2, AiHpThr, AiHpGe

; ------------------------------------------------------------------------------

; New boss-path sprites (Zeromus EG): BossGfxProp9 / BossTilemap9 when the
; monster being drawn uses MonsterGfx9 (GFX9_OWN)
.a8
.i16

.proc BossByte0
        lda     f:GFX9_OWN
        lsr                             ; (carry: a new monster)
        bcs     :+
        lda     f:BossGfxProp,x
        rtl
:       lda     f:BossGfxProp9,x
        rtl
.endproc

.proc BossByte1
        lda     f:GFX9_OWN
        lsr                             ; (carry: a new monster)
        bcs     :+
        lda     f:BossGfxProp+1,x
        rtl
:       lda     f:BossGfxProp9+1,x
        rtl
.endproc

.proc BossByte2
        lda     f:GFX9_OWN
        lsr                             ; (carry: a new monster)
        bcs     :+
        lda     f:BossGfxProp+2,x
        rtl
:       lda     f:BossGfxProp9+2,x
        rtl
.endproc

; [ x = tilemap index * 2: $26-$28 = its address ]
.proc BossTmPtr
        lda     f:GFX9_OWN
        lsr                             ; (carry: a new monster)
        bcs     New
        beq     Snes
        phx                             ; an old one: has its form ($f49e) a tilemap of ours?
        longa
        lda     f:GFXBUF+2              ; (the Elemental Lord: forms others have too)
        cmp     #BossAlt9
        bne     Shared
        shorta
        ldx     #0
        lda     a:$f49e
        and     #$3f
        cmp     f:BossAltForms9
        beq     First
        ldx     #2
First:  longa
        lda     f:BossMapAlt9,x
        plx
        bra     Ours
Shared: lda     a:$f49e
        and     #$003f
        asl
        tax
        lda     f:BossMapV9,x
        plx
        cmp     #0
        beq     None
Ours:   sta     $26
        lda     #0
        shorta
        lda     #^BossMapV9
        sta     $28
        rtl
None:   shorta                          ; (a = 0)
Snes:
        lda     f:BossTilemapPtrs,x
        sta     $26
        lda     f:BossTilemapPtrs+1,x
        sta     $27
        lda     #^BossTilemapPtrs
        sta     $28
        rtl
New:    lda     #<BossTilemap9
        sta     $26
        lda     #>BossTilemap9
        sta     $27
        lda     #^BossTilemap9
        sta     $28
        rtl
.endproc

; [ boss sizes: index x (* 2) -> $06/$07 (or $00/$01) and $6cc3/$6cc4,y ]
.proc GfxSize06
        jsl     GfxSize9
        sta     $06
        sta     a:$6cc3,y
        inx
        jsl     GfxSize9
        sta     $07
        sta     a:$6cc4,y
        rtl
.endproc

.proc GfxSize00
        jsl     GfxSize9
        sta     $00
        sta     a:$6cc3,y
        inx
        jsl     GfxSize9
        sta     $01
        sta     a:$6cc4,y
        rtl
.endproc

.export BossByte0, BossByte1, BossByte2, BossTmPtr, GfxSize06, GfxSize00

; ------------------------------------------------------------------------------

; [ victory drops of monster type slot $b7 (x = set * 4): $289c-$289f =
;   the four items, $28a0-$28a3 their bit 8 ] (db $7e)
.a8
.i16
.proc DropSet9
        phx
        lda     #0
        sta     a:$28a0
        sta     a:$28a1
        sta     a:$28a2
        sta     a:$28a3
        ldx     $b7
        lda     f:TYPE_HI,x
        bne     New
        plx
        ldy     #0
:       lda     f:MonsterItems,x
        sta     a:$289c,y
        inx
        iny
        cpy     #4
        bne     :-
        rtl
New:    lda     a:$358b,x               ; low id of the type
        longa
        and     #$00ff
        asl
        asl
        tax
        shorta
        ldy     #0
:       lda     f:MonsterItems9,x
        sta     a:$289c,y
        lda     f:MonsterItemsHi9,x
        sta     a:$28a0,y
        inx
        iny
        cpy     #4
        bne     :-
        plx
        rtl
.endproc

; [ a = drop chosen (0-3): spoil $b5 (and its bit 8 in $1815, spoils 0-6) ]
.proc DropPut
        longa
        and     #$00ff
        tax
        shorta
        ldy     $b5
        cpy     #8
        beq     Done
        lda     a:$289c,x
        sta     a:$1804,y
        lda     a:$28a0,x
        beq     :+
        cpy     #7
        bcs     :+
        lda     #1                      ; $1815 |= 1 << spoil
        phx
        tyx
@sh:    cpx     #0
        beq     @set
        asl
        dex
        bra     @sh
@set:   ora     a:$1815
        sta     a:$1815
        plx
:       inc     $b5
Done:   rtl
.endproc

.export DropSet9, DropPut

; [ steal: the first item of the target's set (x = set * 4 for an SNES
;   monster); a new monster: MonsterItems9 of its type. a8 = low id (0:
;   none), STEAL_HI = $80 for an id $1xx; b = 0 ]
.a8
.proc StealItem9
        php
        shorta
        longi
        lda     #0
        sta     f:STEAL_HI
        phx
        lda     $cd                     ; target: monsters are 5-12
        sec
        sbc     #5
        longa
        and     #$00ff
        tax
        shorta
        lda     a:$29b5,x               ; its type slot
        longa
        and     #$00ff
        tax
        shorta
        lda     f:TYPE_HI,x
        beq     Old
        lda     a:$358b,x               ; low id of the type
        longa
        and     #$00ff
        asl
        asl
        tax
        shorta
        lda     f:MonsterItemsHi9,x
        beq     :+
        lda     #$80
        sta     f:STEAL_HI
:       lda     f:MonsterItems9,x
        plx
        bra     Done
Old:    plx
        lda     f:MonsterItems,x
Done:   longa
        and     #$00ff                  ; b = 0
        plp
        rtl
.endproc

; [ a8 = the SNES kind of the stolen item a8 (proxy of an id $1xx); b = 0 ]
.a8
.proc StealProxy9
        php
        longa
        and     #$00ff
        pha
        lda     f:STEAL_HI
        and     #$0080
        beq     :+
        pla
        ora     #$0100
        jsl     ItemProxy
        longa
        and     #$00ff
        bra     :++
:       pla
:       plp
        rtl
.endproc

.export StealItem9, StealProxy9, STEAL_HI, MSG_HI
