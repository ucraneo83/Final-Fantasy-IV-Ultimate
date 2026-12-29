
; +----------------------------------------------------------------------------+
; | FINAL FANTASY IV ULTIMATE: rules9.asm                                      |
; |                                                                            |
; | The rules of battle where Advance's own differ from the SNES's. Found by   |
; | running both games' battle code on the same numbers (test/rules/, the GBA  |
; | routines named here by their address). battle/*.asm calls these; b = 0 on  |
; | the way out: the battle code transfers a to x.                             |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_ai9"
.a8
.i16

; [ 0x88bc4: a drain takes, and gives, no more than its victim has left ]
; $a4 the damage; an undead target drains the one who drains
.proc DrainCap9
        lda     a:$2740
        bmi     Undead
        lda     a:$2700+HP_HI
        bne     Out
        ldx     a:$2707
        bra     Cap
Undead: lda     a:$2680+HP_HI
        bne     Out
        ldx     a:$2687
Cap:    cpx     $a4
        bcs     Out
        stx     $a4
Out:    rtl
.endproc

; [ 0x89750: Esuna takes Berserk away too (and leaves Haste and Slow) ]
; $aa: status 2 before; the command it gave him is taken back as Dispel does
.proc Esuna9
        lda     $aa
        and     #$04
        beq     Out
        lda     $cf
        tax
        stz     a:$356d,x
        lda     #$21
        cpx     #5
        bcc     :+
        lda     #$e1
:       sta     a:$2751
Out:    lda     $a9                     ; (what the caller goes on with)
        rtl
.endproc

; [ 0x871ec: an item is thrown eight times against its hit rate ]
.proc ItemBase9
        lda     a:$352a
        beq     Out
        lda     a:$289f                 ; (one hit fixed: so it is)
        bmi     Out
        lda     #8
        sta     a:$38fb
Out:    rtl
.endproc

; [ 0x872f8: a weapon's spell and the summons' book are not defended against ]
.proc NoDef9
        lda     a:$38eb
        ora     a:$38ed
        beq     Out
        stz     a:$38fd
Out:    rtl
.endproc

; [ 0x895fc, 0x89a30: attacks by somebody's HP never miss by a roll ] carry: hits
.proc NeverMiss9
        lda     a:$3584                 ; (a summon at a hero: the game wants no hit)
        beq     :+
        lda     $ce
        bpl     No
:       lda     a:$289f
        and     #$7f
        cmp     #$14
        beq     Yes
        cmp     #$1e
        beq     Yes
No:     clc
        rtl
Yes:    sec
        rtl
.endproc

; [ 0x8709c: half the attack of the weapons in his hands ] a
.proc CritHand9
        lda     a:$3977
        and     #$c0
        cmp     #$c0
        beq     Two
        lda     a:$289d
        lsr
        rtl
Two:    lda     a:$289d
        clc
        adc     a:$28a8
        bcc     :+
        lda     #$ff
:       lsr
        rtl
.endproc

; [ 0x87cac: the chance to steal, of 101: four for each level above, 5 to 95 ]
.proc StealRate9
        lda     a:$272f                 ; (level + 10, or 1: made to cry)
        sec
        sbc     #10
        bcs     :+
        lda     #0
:       sta     $aa
        lda     a:$2682
        sec
        sbc     $aa
        beq     Low
        bcc     Low
        cmp     #24
        bcs     High
        asl
        asl
        rtl
Low:    lda     #5
        rtl
High:   lda     #95
        rtl
.endproc

; [ 0x87a80: Salve gives each 12 to 19 HP ] $a4; the Potion on everybody is Salve
.proc Salve9
        lda     a:$352a
        beq     Out
        lda     a:$26d2
        cmp     #$ce
        bne     Out
        lda     a:$26d4
        cmp     #$f8
        bne     Out
        phx
        lda     $97                     ; (the battle's place in the list of random numbers)
        inc     $97
        tax
        lda     a:$1900,x
        and     #7
        clc
        adc     #12
        sta     $a4
        stz     $a5
        plx
Out:    lda     $a5
        ora     #$80
        rtl
.endproc

; [ 0xa691c: no Odin's blade with a boss there ] carry: a boss
.proc OdinBoss9
        ldx     #5
        ldy     #$0280
Next:   lda     a:$3540,x
        bne     :+
        lda     a:$2070,y
        bmi     Boss
:       longa
        tya
        clc
        adc     #$0080
        tay
        lda     #0
        shorta
        inx
        cpx     #13
        bne     Next
        clc
        rtl
Boss:   sec
        rtl
.endproc

.export DrainCap9, Esuna9, ItemBase9, NoDef9, NeverMiss9, CritHand9, StealRate9, Salve9, OdinBoss9
.popseg
