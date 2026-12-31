; +----------------------------------------------------------------------------+
; | FINAL FANTASY IV ULTIMATE: grim9.asm                                       |
; |                                                                            |
; | The Grimoires, as Advance has them (its effects $84-$8C, 0x08B2E4-8B8B8):  |
; |  - on any monsters the summon comes, and each of them loses 9999 HP;       |
; |  - on Zeromus EG a spell is seen instead, and each has its own effect:     |
; |    LO wears his defense away, LL slows him, LA takes his spell power and   |
; |    LS his agility for five turns, LI stops him, LR has him only strike,    |
; |    LT and LD make him small or a toad, LB costs him 9999 HP on each of his |
; |    next three turns.                                                       |
; | His script (tools/gba_ai.py) calls ZegAi9 at the start of every turn.      |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_ai9"

GRIM9           = $7fcd60               ; the Grimoire being used + 1, 0 none
G_DEF           = $7fcd61               ; his defense is wearing away
G_MAG           = $7fcd62               ; turns without spell power
G_AGI           = $7fcd63               ; turns slowed
G_BOM           = $7fcd64               ; hits of 9999 to come
G_OLDMAG        = $7fcd65
G_OLDAGI        = $7fcd66
G_HIT           = $7fcd67               ; the next of them is due
G_OLDSPD        = $7fcd68               ; word
G_SPD           = $7fcd6a               ; word

ZEG9            = 260 - 224             ; Zeromus EG among the new monsters

; [ Cmd_01: the item used (slot $26d5) is a Grimoire: $26d2 the attack to show,
;   all monsters its targets ] -> carry set
.a8
.i16
.proc Grimoire9
        php
        phx
        longa
        lda     a:$26d5
        sec
        sbc     #$321a
        cmp     #$00c0
        bcs     No
        tax
        lda     f:BQ_USE,x
        sta     f:BQ_T
        sec
        sbc     #$011d
        cmp     #9
        bcs     No
        pha
        lda     f:BQ_T                  ; its name in the name window
        sta     f:BV_ITEM9
        plx
        shorta
        txa
        inc
        sta     f:GRIM9
        lda     #$81                    ; (cleared before every command)
        sta     a:$38ed
        phx
        jsr     Zeg
        plx
        bcs     :+
        lda     #$e5                    ; the summon comes
        sta     a:$33c4
        inc     a:$3584
        lda     f:GrimoireAtk,x
        bra     :++
:       lda     f:ZegAtk,x
:       sta     a:$26d2
        sta     a:$33c5
        lda     #$80
        sta     $ce
        lda     #$ff
        sta     a:$26d3
        stz     a:$26d4
        plx
        plp
        sec
        rtl
No:     shorta                          ; not a Grimoire: no 9-bit name
        lda     #0
        sta     f:GRIM9
        longa
        lda     #0
        sta     f:BV_ITEM9
        shorta
        plx
        plp
        clc
        rtl
.endproc

GrimoireAtk:                            ; the SNES summons' attacks
        .byte   $58,$59,$5a,$52,$54,$53,$55,$5d,$56
ZegAtk: .byte   $0c,$07,$0c,$0c,$2c,$02,$15,$0c,$19
ZegAnim:                                ; items that look so (0: nothing is seen)
        .byte   $13,$be,$13,$13,$bb,$15,$70,$13,$00

; carry: Zeromus EG is here (he fights alone)
.a8
.i16
.proc Zeg
        lda     a:$29b5
        cmp     #3
        bcs     No
        jsr     Kind9
        bcc     No
        cpx     #ZEG9
        beq     Yes
No:     clc
Yes:    rts                             ; (equal: carry is set)
.endproc

; [ DoMagicAttack, a target ready in $2700 ] -> carry clear: nothing special;
; set: done, or (not zero) the spell's own effect now, whatever its chances
.a8
.i16
.proc GrimHit9
        lda     a:$38ed
        bpl     No
        lda     $ce
        bpl     No
        lda     a:$3881                 ; (nothing touches the last ones yet)
        beq     :+
No:     clc
        rtl
:       jsr     Zeg
        bcs     :+
        ldx     #9999
        stx     $a4
        sec
        lda     #0
        rtl
:       lda     f:GRIM9
        dec
        longa
        and     #$00ff
        tax
        shorta
        lda     f:ZegAnim,x
        sta     a:$33c5
        lda     #$c1                    ; (nothing for him to answer)
        sta     a:$35ff
        longa
        txa
        asl
        tax
        shorta
        jsr     (.loword(Effects),x)
        php
        lda     #0
        xba
        lda     #0
        plp
        php
        pla
        and     #$02
        eor     #$02
        sec                             ; (not zero: the spell's own)
        rtl

Effects:
        .word   .loword(LO), .loword(LL), .loword(LA), .loword(LS), .loword(LI)
        .word   .loword(LR), .loword(LT), .loword(LB), .loword(LD)

LO:     lda     #1
        sta     f:G_DEF
        bra     Done
LL:     lda     a:$273b
        clc
        adc     #24
        bcc     :+
        lda     #$ff
:       sta     a:$273b
        bra     Done
LA:     lda     a:$2717
        sta     f:G_OLDMAG
        lda     #6                      ; (his next turn is the first of five)
        sta     f:G_MAG
        bra     Done
LS:     lda     a:$2715
        sta     f:G_OLDAGI
        longa
        lda     a:$2760
        sta     f:G_OLDSPD
        shorta
        jsr     Slower
        lda     #6
        sta     f:G_AGI
        bra     Done
LI:     lda     #1                      ; Stop, as the spell does it
        rts
LR:     lda     #1
        bra     Phase
LB:     lda     #3
        sta     f:G_BOM
        bra     Done
LT:     lda     #$10
        bra     :+
LD:     lda     #$20
:       ora     a:$2703
        sta     a:$2703
        lda     #2
Phase:  sta     a:$35f3
Done:   lda     #0
        rts
.endproc

; G_SPD = $2760 x his agility / 30: the time between his turns with agility 30
.a8
.i16
.proc Slower
        lda     a:$2760
        sta     f:$004202
        lda     a:$2715
        sta     f:$004203
        nop
        nop
        nop
        nop
        longa
        lda     f:$004216
        sta     f:$004204
        shorta
        lda     #30
        sta     f:$004206
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        longa
        lda     f:$004214
        bne     :+
        inc
:       sta     f:G_SPD
        lda     #0
        shorta
        rts
.endproc

; [ item a's animation (x = a) ] ($70, an armor: the spell Mini)
.a8
.i16
.proc ItemAnim9
        tax
        cpx     #$70
        beq     :+
        lda     f:ItemMagicAnim,x
        rtl
:       lda     #$15
        rtl
.endproc

.proc ItemAnim9x
        txa
        jsl     ItemAnim9
        cmp     #0
        rtl
.endproc

; [ his script: $a9 = $7e a turn of his begins, $7d no longer small or a toad ]
; $a6: his record
.a8
.i16
.proc ZegAi9
        phx
        ldx     $a6
        lda     $a9
        cmp     #$7e
        beq     Turn
        lda     a:$2003,x
        and     #$cf
        sta     a:$2003,x
        plx
        rtl
Turn:   lda     f:G_DEF
        beq     Mag
        lda     a:$202a,x
        cmp     #1
        bne     :+
        lda     #0                      ; the last of it: 4 and 40 again
        sta     f:G_DEF
        lda     #4
        sta     a:$202a,x
        lda     #40
        bra     :++
:       dec     a:$202a,x
        lda     a:$2024,x
        sec
        sbc     #10
        bcs     :+
        lda     #0
:       sta     a:$2024,x
Mag:    lda     f:G_MAG
        beq     Agi
        dec
        sta     f:G_MAG
        beq     :+
        lda     #5
        bra     :++
:       lda     f:G_OLDMAG
:       sta     a:$2017,x
Agi:    lda     f:G_AGI
        beq     Bom
        dec
        sta     f:G_AGI
        beq     :+
        lda     #30
        sta     a:$2015,x
        longa
        lda     f:G_SPD
        bra     :++
:       lda     f:G_OLDAGI
        sta     a:$2015,x
        longa
        lda     f:G_OLDSPD
:       sta     a:$2060,x
        lda     #0
        shorta
Bom:    lda     f:G_BOM
        beq     Out
        dec
        sta     f:G_BOM
        lda     #1
        sta     f:G_HIT
        jsr     Tick
Out:    plx
        rtl

; the poison timer of the first monster runs out at once (Bomb9 then hits)
Tick:   ldx     #5 * $15
        lda     #1
        sta     a:$2a04 + 9,x
        stz     a:$2a05 + 9,x
        lda     #$40
        sta     a:$2a06 + 9,x
        lda     a:$29eb + 10
        ora     #$10
        sta     a:$29eb + 10
        rts
.endproc

; [ poison, damage $a9 of object $d2: Bahamut's instead? ] a16
.a16
.i16
.proc Bomb9
        lda     f:G_HIT
        and     #$0001
        beq     Out
        lda     $d2
        and     #$00ff
        cmp     #5
        bne     Out
        lda     #9999
        sta     $a9
        shorta
        lda     #2
        sta     f:G_HIT
        lda     a:$29eb + 10            ; once
        and     #$ef
        sta     a:$29eb + 10
        longa
Out:    lda     $a9
        rtl
.endproc
.a8

; carry: that damage was Bahamut's
.a8
.i16
.proc BombMsg9
        lda     f:G_HIT
        cmp     #2
        bne     :+
        lda     #0
        sta     f:G_HIT
        sec
        rtl
:       clc
        rtl
.endproc

; [ UpdateBG1Tiles, monster $02 ] -> minus: it is drawn as a boss
.a8
.i16
.proc BossSmall9
        phx
        lda     f:GFXBUF
        bpl     Out
        longa
        lda     $02
        and     #$0007
        xba
        lsr
        tax
        lda     #0
        shorta
        lda     a:$2283,x
        and     #$38
        beq     :+
        lda     #0
        bra     Out
:       lda     f:GFXBUF
Out:    plx
        cmp     #0
        rtl
.endproc

; [ LoadSummonGfx, the summon in its buffers: a Grimoire's is the Lunar one ]
.a8
.i16
.proc LunarGfx9
        phx
        phy
        lda     a:$38ed
        bmi     :+
        lda     8,s                     ; Rydia's own: the summon's number (LoadSummonGfx's
        clc                             ; last pha, over it the way back and x, y)
        adc     #9 + 1
        bra     :++
:       lda     f:GRIM9
:       longa
        and     #$00ff
        dec
        pha
        asl
        tax
        lda     f:LunarNum9,x
        sta     f:BQ_T
        lda     1,s                     ; its 16 colours
        asl5
        tax
        ldy     #0
:       lda     f:LunarPal9,x
        sta     a:$eed0,y
        inx
        inx
        iny
        iny
        cpy     #32
        bne     :-
        pla
        sta     $02
        asl
        clc
        adc     $02
        tax
        lda     f:LunarPtr9,x
        sta     $02
        shorta
        lda     f:LunarPtr9+2,x
        sta     $04
        longa
        ldy     #0
:       lda     [$02],y
        sta     a:$dbe6,y
        iny
        iny
        tya
        cmp     f:BQ_T
        bne     :-
        lda     #0
        shorta
        ply
        plx
        rtl
.endproc

.pushseg
        .include "../build/u/lunar9.asm"
.popseg

; [ a battle keeps the song there is: not Zeromus EG's (Advance: song $C4) ]
.a8
.i16
.proc ZegSong9
        lda     a:$1801
        cmp     #>728
        bne     :+
        lda     a:$1800
        cmp     #<728
        bne     :+
        lda     #$07
        jml     PlayBattleSong
:       rtl
.endproc

; [ zero: the last battle, or Zeromus EG's: he sinks away as Zeromus does ]
.a8
.i16
.proc Final9
        ldy     a:$1800
        cpy     #728
        beq     :+
        cpy     #$01b7
:       rtl
.endproc

; [ InitMonster: a / x its highest and lowest agility ] -> a new monster's own
.a8
.i16
.proc MonAgi9
        pha
        lda     $bc
        beq     No
        pla
        longa
        lda     $bb
        and     #$00ff
        asl
        tax
        lda     #0
        shorta
        lda     f:MonsterAgi9+1,x
        pha
        lda     f:MonsterAgi9,x
        tax
        pla
        rtl
No:     lda     $bb                     ; three moon dragons are slower on
        cmp     #149                    ; Advance: 43 to 86, not always 86
        beq     Slow3
        cmp     #155
        beq     Slow3
        cmp     #159
        bne     :+
Slow3:  ldx     #43
:       pla
        rtl
.endproc

; [ InitMonster: attack and defenses of object x, if it is a new monster ]
.a8
.i16
.proc MonStat9
        lda     $bc
        beq     No
        phy
        txy
        longa
        lda     $bb
        and     #$00ff
        asl
        asl
        asl
        tax
        shorta
        lda     f:MonsterStat9,x
        sta     a:$201b,y
        lda     f:MonsterStat9+1,x
        sta     a:$201c,y
        lda     f:MonsterStat9+2,x
        sta     a:$201d,y
        lda     f:MonsterStat9+3,x
        sta     a:$2028,y
        lda     f:MonsterStat9+4,x
        sta     a:$202a,y
        lda     f:MonsterStat9+5,x
        sta     a:$2022,y
        lda     f:MonsterStat9+6,x
        sta     a:$2024,y
        tyx
        ply
        longa
        lda     #0
        shorta
No:     rtl
.endproc

.import ItemMagicAnim: far
.import PlayBattleSong: far
.export Final9, ZegSong9, LunarGfx9, BombMsg9, BossSmall9, MonAgi9, MonStat9, ItemAnim9, ItemAnim9x, Grimoire9, GrimHit9, ZegAi9, Bomb9
.popseg
