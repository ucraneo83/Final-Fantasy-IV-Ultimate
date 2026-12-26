; +----------------------------------------------------------------------------+
; | file: ex/cast9.asm                                                         |
; |                                                                            |
; | description: FF4 Ultimate: the last scenes with another party              |
; |                                                                            |
; | Advance lets five others stand in for Kain, Rosa, Rydia and Edge. In its   |
; | last scenes (scripts 536-539) each of the four has a place; the place of   |
; | one who is not in the party goes to the first of Edward, Yang, Palom,      |
; | Porom, Cid who is and has none yet. In Mysidia's prayer it is the other    |
; | way round: the place of one who fights goes to one who was left out. The   |
; | people drawn (CastNpc9) and the lines (code $7F3 of the text, tools/       |
; | gba_cast.py) go by the place.                                              |
; +----------------------------------------------------------------------------+

CW_PLACE        = $7fcd7c
CW_J            = $7fcd7d
CW_S            = $7fcd7e
CW_IN           = $7fcd7f

.pushseg
.segment "ex_ai9"

.a8
.i16
; [ is class a in the party? ] -> z: yes (x lost)
.proc CastIn
        pha
        phy
        ldx     #0
        ldy     #5
L:      lda     f:$7e1000,x
        and     #$3f
        beq     N
        lda     f:$7e1001,x
        and     #$1f
        cmp     $03,s
        beq     Yes
N:      longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        dey
        bne     L
        ply
        pla
        lda     #1
        rts
Yes:    ply
        pla
        lda     #0
        rts
.endproc

; [ who has place a? ] -> a: his class (0-3 the party's: Rosa's, Kain's,
; Rydia's, Edge's; 5-9 Mysidia's: Palom's, Porom's, Yang's, Edward's, Cid's)
.proc CastWho
        phx
        sta     f:CW_PLACE
        cmp     #5                      ; the first place of its scene, its first
        lda     #0                      ; stand-in
        bcc     :+
        lda     #5
:       sta     f:CW_J
        bcc     :+
        lda     #6
:       sta     f:CW_S
Next:   lda     #0
        xba
        lda     f:CW_J
        tax
        lda     f:CastOwn,x
        pha
        jsr     There
        beq     Got
Other:  pla                             ; the next stand-in who can
        lda     #0
        xba
        lda     f:CW_S
        tax
        inc
        sta     f:CW_S
        lda     f:CastSpare,x
        pha
        lda     f:CastSpare+1,x         ; (the last takes it in any case)
        cmp     #$ff
        beq     Got
        lda     $01,s
        jsr     There
        bne     Other
Got:    lda     f:CW_J                  ; $01,s: who has place CW_J
        cmp     f:CW_PLACE
        beq     Done
        inc
        sta     f:CW_J
        pla
        bra     Next
Done:   lda     #0
        xba
        pla
        plx
        rts

; is class a at this scene (he fights; Mysidia: he does not)? -> z: yes
There:  jsr     CastIn
        beq     In
        lda     f:CW_PLACE
        cmp     #5
        lda     #0
        bcs     :+
        inc
:       cmp     #0
        rts
In:     lda     f:CW_PLACE
        cmp     #5
        lda     #0
        bcc     :+
        inc
:       cmp     #0
        rts
.endproc
CastOwn:
        .byte   5,1,11,12,0
        .byte   7,8,6,4,10
CastSpare:
        .byte   4,6,7,8,10,$ff
        .byte   5,1,11,12,$ff

; [ a line of a battle, a ] (BtlDlgPrep): in the prayer against Zeromus the ones who fight
; do not pray from afar; the line is that of whoever has their place -> a
.proc CastLine9
        phx
        phy
        pha
        ldx     #4
:       lda     f:CastSaid,x
        cmp     $01,s
        beq     :+
        dex
        bpl     :-
        bra     Out
:       phx
        txa
        clc
        adc     #5                      ; (his place)
        jsr     CastWho
        plx
        cmp     f:CastOwn+5,x
        beq     Out                     ; himself
        ldy     #0                      ; one of the four
        phx
        ldx     #0
:       cmp     f:CastOwn,x
        beq     :+
        inx
        cpx     #3
        bne     :-
:       txa
        plx
        clc
        adc     f:CastSay,x
        sta     $01,s
Out:    lda     #0
        xba
        pla
        ply
        plx
        rtl
.endproc
CastSaid:                               ; Palom's, Porom's, Yang's, Edward's, Cid's
        .byte   $9d,$9e,$a0,$9a,$a1
CastSay:                                ; the first of the four others' (tools/gba_ai.py MSG_EXTRA)
        .byte   200,204,208,212,216

; [ a person's picture, $06 ] (LoadNPCGfx): the one who has his place, on the
; core's last map and in Mysidia's prayer (right after the battle with Zemus)
.proc CastNpc9
        php
        shorta
        longi
        phx
        lda     $06
        cmp     #$0e
        bcs     No
        lda     $1702
        ldx     #4                      ; (its places: 0-3, 5-9)
        cmp     #$72
        bne     :+
        lda     $1701
        beq     No
        bra     Find
:       cmp     #$da
        bne     No
        lda     f:$7e1800
        cmp     #$b4
        bne     No
        ldx     #10
Find:   dex
        bmi     No
        cpx     #4
        beq     No
        lda     f:CastOwn,x
        cmp     $06
        bne     Find
        txa
        jsr     CastWho
        sta     $06
No:     lda     #0
        xba
        plx
        plp
        rtl
.endproc

; [ text code $7F3 ] (ex/vwf.asm GetCode; a16, $18-$1a the text, after the
; code): n, then n times (place, class; place, class or $ff $ff; 2 bytes: from
; themselves to the line said if both hold); else the line after them. Place
; $0f: is that class in the party?
.a16
.proc CastAlt9
        phx
        phy
        lda     [$18]
        and     #$00ff
        pha
        ldy     #1
Rec:    lda     $01,s
        beq     Default
        dec
        sta     $01,s
        lda     [$18],y
        jsr     Holds
        bne     Skip
        iny2
        lda     [$18],y
        cmp     #$ffff
        beq     :+
        jsr     Holds
        bne     Skip2
:       iny2
        tya
        clc
        adc     [$18],y
        bra     Go
Skip:   iny2
Skip2:  iny4
        bra     Rec
Default:
        tya
Go:     clc
        adc     $18
        sta     $18
        pla
        ply
        plx
        rtl
; a: place, class -> z
Holds:  shorta
        cmp     #$0f
        beq     Any
        jsr     CastWho                 ; (b lost: read it again)
        sta     f:CW_IN
        longa
        lda     [$18],y
        xba
        shorta
        cmp     f:CW_IN
        longa
        rts
        .a8
Any:    xba
        jsr     CastIn
        longa
        rts
.endproc

; [ text code $7F4 ]: on to the place its two bytes say, from themselves
.a16
.proc CastJump9
        lda     [$18]
        clc
        adc     $18
        sta     $18
        rtl
.endproc
.a8
.export CastLine9, CastNpc9, CastAlt9, CastJump9

.popseg
