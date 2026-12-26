; +----------------------------------------------------------------------------+
; | FINAL FANTASY IV ULTIMATE: cmd9.asm                                        |
; |                                                                            |
; | What the prizes of the trials do in battle (FF4 Advance: 0x073600 the      |
; | names, 0x086E40 the blows, 0x09CE18 the weapons, 0x0A03E0-0A2C40, 0x0ADA20):|
; |   Dragoon Gloves    Jump is Dbl Jmp: he lands twice, twice the damage      |
; |   Hanzo Gloves      Steal is Plunder: he strikes the one he stole from     |
; |   Discipline Armlet Power is Deadly: three times the power (and his guard  |
; |                     falls to a third)                                      |
; |   White Ring        Pray is Miracle: Cura for three in four                |
; |   Mist Ring         her Mist Dragon gives the party an image each          |
; |   Harmonious Ring   Sing is Chant: Protect and Shell on the party          |
; |   Twin Stars        if both wear them, half of their magic is Double Meteor|
; |   Lightbringer, Abel's Lance, Fiery Hammer: after a blow, Holy one time in |
; |                     four, Tornado one in ten, Flare one in four            |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_ai9"

; items $116-$11c, low bytes
GLOVES          = $16
HANZO           = $17
ARMLET          = $18
WHITERING       = $19
MISTRING        = $1a
HARMONY         = $1b
STARS           = $1c

FO_STATE        = $7fcd70               ; 1: his command goes on, 2: it does
FO_KIND         = $7fcd71               ; with a blow (0) or a spell
FO_CMD          = $7fcd72               ; 5: his command, kept ($2050-$2054)
FO_MP           = $7fcd78               ; word
FO_MUTE         = $7fcd7a
DJ_DONE         = $7fcd7b               ; the first landing is over

; zero: character a wears armlet or ring x (low byte of $1xx)
.a8
.i16
.proc Worn9
        phx
        phy
        cmp     #5
        bcs     No
        longa
        and     #$00ff
        asl6
        tay
        shorta
        lda     a:$103a,y
        and     #$04
        beq     No
        lda     a:$1032,y
        ply
        plx
        pha
        txa
        cmp     1,s
        beq     Yes
        pla
        lda     #1
        rts
Yes:    pla
        lda     #0
        rts
No:     ply
        plx
        lda     #1
        rts
.endproc

; the same for the attacker / the target (nobody but a character)
.proc Mine9
        lda     $cd
        jmp     Worn9
.endproc

.proc His9
        lda     $ce
        jmp     Worn9
.endproc

; a: 0-255 / 0-99 by chance
.proc Rnd9
        phx
        longa
        lda     $97
        and     #$00ff
        tax
        shorta
        inc     $97
        lda     a:$1900,x
        plx
        rts
.endproc

.proc Rnd99
        jsr     Rnd9
        sta     f:$004202
        lda     #100
        sta     f:$004203
        nop
        nop
        nop
        nop
        lda     f:$004217
        rts
.endproc

; ------------------------------------------------------------------------------

; [ a16 i16: command a, x = $3302 + 28 x slot + .. ] -> its name's number
.a16
.i16
.proc CmdSpan9
        phx
        pha
        txa
        sec
        sbc     #$3302
        ldx     #0
:       cmp     #28
        bcc     :+
        sbc     #28
        inx
        bra     :-
:       pla
        jsl     CmdAlias9
        plx
        rtl
.endproc

; [ a16 i16: command a of the character in slot x ] -> its name's number
.a16
.i16
.proc CmdAlias9
        phx
        pha
        txa
        asl6
        tax
        lda     f:$7e103a,x
        and     #$0004
        beq     Same
        lda     f:$7e1032,x
        and     #$00ff
        sec
        sbc     #GLOVES
        cmp     #7
        bcs     Same
        tax
        lda     f:Cmds,x
        and     #$00ff
        cmp     1,s
        bne     Same
        pla
        txa
        clc
        adc     #32
        plx
        rtl
Same:   pla
        plx
        rtl
Cmds:   .byte   $06,$17,$0d,$0b,$ff,$08,$ff
.endproc
.a8

; ------------------------------------------------------------------------------

; [ attack power: Power's; x = the power once, $3902 twice ]
.a8
.i16
.proc PowerHit9
        lda     a:$2685
        and     #$08
        beq     Out
        phx
        ldx     #ARMLET
        jsr     Mine9
        bne     No
        longa
        lda     1,s
        clc
        adc     a:$3902
        sta     a:$3902
        lda     #0
        shorta
No:     plx
Out:    rtl
.endproc

; [ defense $3904 of one who gathers his power: half, or a third ]
.proc PowerDef9
        ldx     #ARMLET
        jsr     His9
        beq     :+
        lsr     a:$3905
        ror     a:$3904
        rtl
:       longa
        lda     a:$3904
        sta     f:$004204
        shorta
        lda     #3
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
        sta     a:$3904
        lda     #0
        shorta
        rtl
.endproc

; [ -> a: Power's message ]
.proc PowerMsg9
        ldx     #ARMLET
        jsr     Mine9
        beq     :+
        lda     #$39
        rtl
:       lda     #59                     ; "... triple attack power!"
        rtl
.endproc

; [ damage $a4 of a jump: twice ]
.proc JumpHit9
        lda     a:$2685
        and     #$02
        beq     Out
        ldx     #GLOVES
        jsr     Mine9
        bne     Out
        longa
        lda     $a4
        asl
        cmp     #9999
        bcc     :+
        lda     #9999
:       sta     $a4
        lda     #0
        shorta
Out:    rtl
.endproc

; [ CmdAnim_1e, he has landed ] -> carry: up he goes and down again
.proc DblJump9
        lda     f:DJ_DONE
        bne     End
        lda     a:$34c3
        ldx     #GLOVES
        jsr     Worn9
        bne     No
        lda     #1
        sta     f:DJ_DONE
        lda     #$28
        jsl     PlaySfx_far
        longa
        lda     $48
        and     #$000f
        asl4
        tax
        lda     #0
        shorta
Up:     phx
        jsl     WaitFrame_far
        plx
        lda     a:$efc6,x
        sec
        sbc     #12
        sta     a:$efc6,x
        bcs     Up
        lda     #$f0                    ; out of sight
        sta     a:$efc6,x
        lda     a:$efce,x               ; (turned again as he dives)
        eor     #$01
        sta     a:$efce,x
        ldx     #6
:       phx
        jsl     WaitFrame_far
        plx
        dex
        bne     :-
        lda     #0
        sec
        rtl
End:    lda     #0
        sta     f:DJ_DONE
No:     lda     #0
        clc
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ Pray ] -> carry: it is Miracle; a = the spell, zero: nothing happens
.proc Miracle9
        ldx     #WHITERING
        jsr     Mine9
        beq     :+
        clc
        rtl
:       jsr     Rnd99
        cmp     #5
        bcs     :+
        lda     #$0e                    ; Cure
        bra     Got
:       cmp     #75
        bcs     :+
        lda     #$0f                    ; Cura
        bra     Got
:       lda     #0
Got:    sec
        rtl
.endproc

; [ Twin ] -> carry: both wear Twin Stars; a = their magic
.proc Twins9
        ldx     #STARS
        lda     a:$3539
        jsr     Worn9
        bne     No
        lda     a:$353a
        jsr     Worn9
        beq     :+
No:     clc
        rtl
:       jsr     Rnd9
        cmp     #$40
        bcs     :+
        lda     #$40
        sec
        rtl
:       cmp     #$80
        lda     #$41
        bcc     :+
        lda     #$5e
:       sec
        rtl
.endproc

; [ Twin's magic is on its way ]: the prize's has its own name
.proc TwinName9
        lda     a:$26d2
        cmp     #$5e
        bne     :+
        ldx     #STARS
        lda     a:$3539
        jsr     Worn9
        bne     :+
        lda     #$ad                    ; "Double Meteor"
        sta     a:$34c8
:       rtl
.endproc

; [ Sing ] -> carry: Chant, all done
.proc Chant9
        ldx     #HARMONY
        jsr     Mine9
        beq     :+
        clc
        rtl
:       phy
        lda     #5                      ; Protect, then Shell
        sta     a:$33c5
        inc
        sta     a:$33c6
        lda     #$f8
        sta     a:$33c7
        lda     #$04
        sta     a:$33c8
        lda     #$ff
        sta     a:$33c9
        stz     a:$34c5
        ldx     #0
        ldy     #0
Who:    lda     a:$3540,y
        bne     Next
        lda     a:$2003,x
        and     #$c0
        bne     Next
        lda     #5
        clc
        adc     a:$202a,x
        bcc     :+
        lda     #$ff
:       sta     a:$202a,x
        lda     #3
        clc
        adc     a:$2024,x
        bcc     :+
        lda     #$ff
:       sta     a:$2024,x
        phx
        tyx
        lda     f:Bits,x
        plx
        ora     a:$34c5
        sta     a:$34c5
Next:   longa
        txa
        clc
        adc     #$0080
        tax
        lda     #0
        shorta
        iny
        cpy     #5
        bne     Who
        lda     #$40                    ; the party
        sta     a:$34c4
        lda     #$08                    ; "Chant" (CmdAlias9)
        sta     a:$34c8
        lda     #$10
        sta     a:$34c7
        ply
        sec
        rtl
Bits:   .byte   $80,$40,$20,$10,$08
.endproc

; [ something was stolen ]
.proc Plunder9
        ldx     #HANZO
        jsr     Mine9
        bne     :+
        lda     #0
        sta     f:FO_KIND
        lda     #1
        sta     f:FO_STATE
:       rtl
.endproc

; ------------------------------------------------------------------------------

; [ an act is over ] -> carry: there is more of it ($2051.. of object $d2)
.proc Follow9
        phx
        phy
        lda     $cd
        cmp     #5
        bcs     No                      ; (a monster)
        lda     f:FO_STATE
        cmp     #2
        bne     :+
        jmp     Over
:       cmp     #1
        beq     Go
        jsr     Weapon
        bcs     Go
        jsr     Mist
No:     lda     #0
        sta     f:FO_STATE
        ply
        plx
        clc
        rtl
Go:     lda     $ce                     ; only at a monster that lives
        bpl     No
        and     #$07
        longa
        and     #$00ff
        tay
        xba
        lsr
        tax
        shorta
        lda     a:$3545,y
        bne     No
        lda     a:$2283,x
        and     #$c0
        bne     No
        lda     a:$2287,x
        ora     a:$2288,x
        ora     a:$22f1,x
        beq     No
        phy
        jsr     Me
        lda     a:$2003,x               ; dead, stone, toad, small, pig: no
        and     #$f8
        beq     :+
        ply
        bra     No
:       phx                             ; what he was told
        ldy     #0
:       lda     a:$2050,x
        phx
        tyx
        sta     f:FO_CMD,x
        plx
        inx
        iny
        cpy     #5
        bne     :-
        plx
        ply
        lda     $cd
        sta     $d2
        phx
        tyx
        lda     f:Bits,x
        plx
        sta     a:$2053,x
        stz     a:$2054,x
        stz     a:$2050,x
        lda     #2
        sta     f:FO_STATE
        lda     f:FO_KIND
        sta     a:$2052,x
        beq     :+
        lda     #2                      ; a spell costs him nothing
:       sta     a:$2051,x
        lda     a:$2003,x
        sta     f:FO_MUTE
        longa
        lda     a:$200b,x
        sta     f:FO_MP
        shorta
        lda     f:FO_KIND
        beq     :+
        longa
        lda     #999
        sta     a:$200b,x
        shorta
        lda     a:$2003,x               ; (nor need he speak)
        and     #$fb
        sta     a:$2003,x
:       longa
        lda     #0
        shorta
        ply
        plx
        sec
        rtl

Over:   jsr     Me
        phx
        ldy     #0
:       phx
        tyx
        lda     f:FO_CMD,x
        plx
        sta     a:$2050,x
        inx
        iny
        cpy     #5
        bne     :-
        plx
        longa
        lda     f:FO_MP
        sta     a:$200b,x
        shorta
        lda     f:FO_MUTE
        and     #$04
        ora     a:$2003,x
        sta     a:$2003,x
        longa
        lda     #0
        shorta
        jmp     No

; x: his record
Me:     longa
        lda     $cd
        and     #$0007
        xba
        lsr
        tax
        lda     #0
        shorta
        rts

; carry: the weapon of a blow has a spell
Weapon: lda     a:$26d1
        bne     W0
        longa
        lda     $cd
        and     #$0007
        asl6
        tax
        lda     #0
        shorta
        lda     a:$1034,x               ; right hand, then left
        bpl     :+
        lda     a:$1033,x
        jsr     Spell
        bcs     W1
:       lda     a:$1036,x
        bpl     W0
        lda     a:$1035,x
        jsr     Spell
        bcs     W1
W0:     clc
W1:     rts
Spell:  phx
        ldx     #0
:       cmp     f:Arms,x
        beq     :+
        inx
        inx
        inx
        cpx     #9
        bne     :-
        plx
        clc
        rts
:       jsr     Rnd99
        cmp     f:Arms+1,x
        bcs     :+
        lda     f:Arms+2,x
        sta     f:FO_KIND
        plx
        sec
        rts
:       plx
        clc
        rts
Arms:   .byte   $11,25,$0b              ; Lightbringer, one time in four: Holy
        .byte   $14,10,$27              ; Abel's Lance, one in ten: Tornado
        .byte   $15,25,$30              ; Fiery Hammer, one in four: Flare
Bits:   .byte   $80,$40,$20,$10,$08,$04,$02,$01

; the Mist Dragon came, and someone wears the Mist Ring
Mist:   lda     a:$26d2
        cmp     #$56
        bne     M0
        lda     a:$26d1
        cmp     #$04
        beq     :+
        lda     a:$38ed
        beq     M0
:       ldx     #MISTRING
        lda     #4
:       pha
        jsr     Worn9
        beq     :+
        pla
        dec
        bpl     :-
        rts
:       pla
        ldx     #0
        ldy     #0
M1:     lda     a:$3540,y
        bne     :+
        lda     a:$2006,x
        ora     #$04
        sta     a:$2006,x
:       longa
        txa
        clc
        adc     #$0080
        tax
        lda     #0
        shorta
        iny
        cpy     #5
        bne     M1
M0:     rts
.endproc

; [ the pictures of an act are about to be shown ]: a weapon's spell comes
; without him stepping forward ($33c4, the command)
.proc Script9
        lda     f:FO_STATE
        cmp     #2
        bne     Out
        lda     f:FO_KIND
        beq     Out
        ldx     #0
:       lda     a:$33c5,x
        sta     a:$33c4,x
        inx
        cpx     #16
        bne     :-
Out:    rtl
.endproc

.export CmdSpan9, CmdAlias9, PowerHit9, PowerDef9, PowerMsg9, JumpHit9, DblJump9, Miracle9
.export TwinName9, Twins9, Chant9, Plunder9, Follow9, Script9
.popseg
