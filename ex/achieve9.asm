; +----------------------------------------------------------------------------+
; | file: ex/achieve9.asm                                                      |
; |                                                                            |
; | description: FF4 Ultimate P8: achievements, as FF6 Ultimate's              |
; |                                                                            |
; | 27 (tools/achievements.txt; the first: all the others). Nothing is shown  |
; | when one unlocks; they are kept per save file, in the save ram extension  |
; | (docs/notes/sram9.md), and listed from the main menu (menu/achieve9.asm). |
; | All are checked from the saved data when the menu opens (AchAll9); what   |
; | may not last until then (a place, gil, an item, who is in the party) also |
; | on the way: AchStep9, at each tile, one a time.                           |
; +----------------------------------------------------------------------------+

ACH_GOT         = EXT9+$746             ; 4: achievement n = bit n
ACH_VER         = EXT9+$74a             ; 1: ACH_VERSION, else all start anew
ACH_EV          = EXT9+$74b             ; 1: things done: bit 0 the party changed
ACH_TURN        = EXT9+$74c             ; 1: AchStep9's next check
ACH_VERSION     = $a1                   ; (another order or list: another number)
T0              = 0                     ; 4: scratch, on the stack (d points there)

.segment "ex_ach"

.include "../build/u/achieve9.asm"

; ------------------------------------------------------------------------------

; [ the party is on a tile: the places at once, one of the others ]
; (field/trigger.asm; every register kept)

.a8
.i16
.proc AchStep9
        php
        longai
        pha
        phx
        phy
        phb
        shorta
        lda     #$7e
        pha
        plb
        phd
        longa
        tsc
        sec
        sbc     #4
        tcs
        inc
        tcd
        shorta
        jsr     Ready
        ldx     #0
Next:   lda     f:Light,x
        bmi     Turn                    ; the places: every time
        phx
        jsr     One
        plx
        inx
        bra     Next
Turn:   lda     f:ACH_TURN
        inc
        cmp     #LIGHT_N
        bcc     :+
        lda     #0
:       sta     f:ACH_TURN
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Turns,x
        jsr     One
        longa
        tsc
        clc
        adc     #4
        tcs
        shorta
        pld
        plb
        longai
        ply
        plx
        pla
        plp
        rtl
Light:  .byte   ACH_PLACES, $ff
Turns:  .byte   ACH_PASSING
LIGHT_N = * - Turns
.endproc

; [ the same on a world map, one frame in 16 ] (field/sprite.asm: every frame)

.a8
.i16
.proc AchWorld9
        php
        shorta
        pha
        lda     f:$00067a               ; (the field's frame counter)
        and     #$0f
        bne     :+
        jsl     AchStep9
:       pla
        plp
        rtl
.endproc
.export AchWorld9

; [ all of them, then the first ] (the menu; every register kept)

.a8
.i16
.proc AchAll9
        php
        longai
        pha
        phx
        phy
        phb
        shorta
        lda     #$7e
        pha
        plb
        phd
        longa
        tsc
        sec
        sbc     #4
        tcs
        inc
        tcd
        shorta
        jsr     Ready
        lda     #1
:       pha
        jsr     One
        pla
        inc
        cmp     #ACH_COUNT
        bcc     :-
        lda     #1                      ; all the others: the master
:       pha
        jsr     Got
        pla
        bcc     Done
        inc
        cmp     #ACH_COUNT
        bcc     :-
        lda     #0
        jsr     Set
Done:
        longa
        tsc
        clc
        adc     #4
        tcs
        shorta
        pld
        plb
        longai
        ply
        plx
        pla
        plp
        rtl
.endproc

; [ the party was changed ] (ex/sram9.asm RosterToggle9)

.a8
.i16
.proc AchRoster9
        php
        longai
        pha
        phx
        shorta
        jsr     Ready
        lda     f:ACH_EV
        ora     #1
        sta     f:ACH_EV
        longai
        plx
        pla
        plp
        rtl
.endproc

; [ carry set: achievement a is unlocked ] / [ a = how many are ] (menu)

.a8
.i16
.proc AchGot9
        php
        phx
        phy
        jsr     Got
        ply
        plx
        bcs     :+
        plp
        clc
        rtl
:       plp
        sec
        rtl
.endproc

.a8
.i16
.proc AchCount9
        phx
        phy
        ldy     #0
        lda     #0
Loop:   pha
        phy
        jsr     Got
        ply
        bcc     :+
        iny
:       pla
        inc
        cmp     #ACH_COUNT
        bcc     Loop
        tya
        ply
        plx
        rtl
.endproc

.export AchStep9, AchAll9, AchRoster9, AchGot9, AchCount9

; ------------------------------------------------------------------------------

; a save without them (or with another list): start anew. (a8 i16)
.a8
.i16
.proc Ready
        lda     f:ACH_VER
        cmp     #ACH_VERSION
        beq     Done
        ldx     #6
        lda     #0
:       sta     f:ACH_GOT,x
        dex
        bpl     :-
        lda     #ACH_VERSION
        sta     f:ACH_VER
Done:   rts
.endproc

; x = the byte of bit a, a = its mask
.a8
.i16
.proc Bit
        pha
        and     #$07
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Masks,x
        xba
        pla
        lsr
        lsr
        lsr
        longa
        pha
        and     #$00ff
        tax
        pla
        shorta
        xba
        rts
Masks:  .byte   $01,$02,$04,$08,$10,$20,$40,$80
.endproc

.a8
.i16
.proc Got
        jsr     Bit
        and     f:ACH_GOT,x
        cmp     #1                      ; carry: not 0
        rts
.endproc

.a8
.i16
.proc Set
        jsr     Bit
        ora     f:ACH_GOT,x
        sta     f:ACH_GOT,x
        rts
.endproc

; [ check achievement a, if it is not unlocked yet ] (a8 i16, db $7e)

.a8
.i16
.proc One
        pha
        jsr     Got
        bcs     Done
        lda     1,s
        longa
        and     #$00ff
        asl
        asl
        tax
        lda     f:AchCheck9+2,x         ; the argument
        tay
        lda     f:AchCheck9,x           ; the kind (* 2)
        tax
        shorta
        jsr     (.loword(Kinds),x)
        bcc     Done
        lda     1,s
        jsr     Set
Done:   pla
        rts
.endproc

; each: y = the argument; carry set: unlocked (a8 i16 in and out, db $7e)
Kinds:  .addr   KNone, KClass, KWorld, KMap, KKills, KSwitches, KAny, KSpells, KItem, KTreasures, KGil
        .addr   KBest, KLevel, KEvent
.assert (* - Kinds) = ACH_K_EVENT + 2, error, "Kinds"

KNone:  clc
        rts

; the class (+1, 4 bits) of one of the party, or of those who wait
.a8
.i16
.proc KClass
        sty     T0
        ldx     #0
Party:  lda     $1000,x
        and     #$3f
        beq     :+
        lda     $1001,x
        and     #$0f
        cmp     T0
        beq     Yes
:       jsr     NextRecord
        cpx     #5 * $40
        bne     Party
        ldx     #0
Wait:   lda     f:EXT9,x
        and     #$3f
        beq     :+
        lda     f:EXT9+1,x
        and     #$0f
        cmp     T0
        beq     Yes
:       jsr     NextRecord
        cpx     #16 * $40
        bne     Wait
        clc
        rts
Yes:    sec
        rts
.endproc

; the same for a level (+2) of y or more
.a8
.i16
.proc KLevel
        sty     T0
        ldx     #0
Party:  lda     $1000,x
        and     #$3f
        beq     :+
        lda     $1002,x
        cmp     T0
        bcs     Yes
:       jsr     NextRecord
        cpx     #5 * $40
        bne     Party
        ldx     #0
Wait:   lda     f:EXT9,x
        and     #$3f
        beq     :+
        lda     f:EXT9+2,x
        cmp     T0
        bcs     Yes
:       jsr     NextRecord
        cpx     #16 * $40
        bne     Wait
        clc
Yes:    rts
.endproc

.a8
.i16
NextRecord:
        longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        rts

; on world map y
.a8
.i16
.proc KWorld
        tya
        cmp     $1700
        beq     Yes
        clc
        rts
Yes:    sec
        rts
.endproc

; on map y ($1701 the high bit)
.a8
.i16
.proc KMap
        lda     $1700
        cmp     #3
        bne     No
        sty     T0
        lda     $1702
        cmp     T0
        bne     No
        lda     $1701
        and     #1
        cmp     T0+1
        bne     No
        sec
        rts
No:     clc
        rts
.endproc

; each monster of the list at y (offsets of its kills in EXT9, $ffff) slain
.a8
.i16
.proc KKills
        longa
Loop:   tyx
        lda     f:AchCheck9 & $ff0000,x
        cmp     #$ffff
        beq     Yes
        tax
        lda     f:EXT9,x
        beq     No
        iny
        iny
        bra     Loop
Yes:    shorta
        sec
        rts
.a16
No:     shorta
        clc
        rts
.endproc

; each of the event switches at y ($ff) set
.a8
.i16
.proc KSwitches
        tyx
        lda     f:AchCheck9 & $ff0000,x
        cmp     #$ff
        beq     Yes
        jsr     Switch
        beq     No
        iny
        bra     KSwitches
Yes:    sec
        rts
No:     clc
        rts
.endproc

; any of them
.a8
.i16
.proc KAny
        tyx
        lda     f:AchCheck9 & $ff0000,x
        cmp     #$ff
        beq     No
        jsr     Switch
        bne     Yes
        iny
        bra     KAny
Yes:    sec
        rts
No:     clc
        rts
.endproc

; z clear: event switch a is set
.a8
.i16
.proc Switch
        jsr     Bit
        and     $1280,x
        rts
.endproc

; each spell of the list at y (its place in ram, the ids, $ff) is known
.a8
.i16
.proc KSpells
        tyx
        longa
        lda     f:AchCheck9 & $ff0000,x
        sta     T0
        shorta
        iny
        iny
Loop:   tyx
        lda     f:AchCheck9 & $ff0000,x
        cmp     #$ff
        beq     Yes
        phy
        ldx     T0
        ldy     #ACH_SPELL_ROOM
Look:   cmp     a:$0000,x
        beq     Known
        inx
        dey
        bne     Look
        ply
        clc
        rts
Known:  ply
        iny
        bra     Loop
Yes:    sec
        rts
.endproc

; item y (below $100) in the bag, or in someone's hands
.a8
.i16
.proc KItem
        sty     T0
        ldx     #0
Bag:    lda     $1440,x
        cmp     T0
        bne     :+
        lda     $1441,x                 ; (bit 7: an id of $100 up)
        beq     :+
        bpl     Yes
:       inx
        inx
        cpx     #48 * 2
        bne     Bag
        ldx     #0
Hands:  lda     $1000,x
        and     #$3f
        beq     Next
        lda     $1033,x
        cmp     T0
        bne     :+
        lda     $1034,x
        bpl     Yes
:       lda     $1035,x
        cmp     T0
        bne     Next
        lda     $1036,x
        bpl     Yes
Next:   jsr     NextRecord
        cpx     #5 * $40
        bne     Hands
        clc
        rts
Yes:    sec
        rts
.endproc

; y treasures or more, of the SNES game's ($12a0: 256 bits, then the
; underground half's, to ACH_TREASURE_LAST)
.a8
.i16
.proc KTreasures
        sty     T0
        stz     T0+2
        stz     T0+3
        ldx     #0
Byte:   lda     $12a0,x
        cpx     #32 + ACH_TREASURE_LAST / 8
        bne     :+
        and     #(2 << (ACH_TREASURE_LAST & 7)) - 1
:       beq     Next
Bits:   lsr
        bcc     :+
        ldy     T0+2
        iny
        sty     T0+2
:       cmp     #0
        bne     Bits
Next:   inx
        cpx     #32 + ACH_TREASURE_LAST / 8 + 1
        bne     Byte
        ldy     T0+2
        cpy     T0
        rts
.endproc

; gil: y * 256 + 64 or more (1,000,000)
.a8
.i16
.proc KGil
        sty     T0
        ldx     $16a1
        cpx     T0
        bne     Done                    ; (carry: more)
        lda     $16a0
        cmp     #64
Done:   rts
.endproc

; y entries of the bestiary or more
.a8
.i16
.proc KBest
        sty     T0
        longa
        ldy     #0
        ldx     #0
Entry:  txa
        jsl     Best9Kills
        cmp     #0
        beq     :+
        iny
:       inx
        cpx     #BEST9_COUNT
        bne     Entry
        shorta
        cpy     T0
        rts
.endproc

; the bits y of ACH_EV
.a8
.i16
.proc KEvent
        tya
        and     f:ACH_EV
        cmp     #1
        rts
.endproc

.a8
.i16
