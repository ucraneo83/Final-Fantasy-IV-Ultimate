; +----------------------------------------------------------------------------+
; | FINAL FANTASY IV ULTIMATE: pose9.asm                                       |
; |                                                                            |
; | What Advance's new monsters do in battle besides fighting:                 |
; |  - some have two or three pictures (the Lunar summons, Rydia's lost ones,  |
; |    the monks), and the Lunar summons three palettes, tile by tile;         |
; |  - scenes: the ghosts scatter and gather again, Ramuh comes with the       |
; |    light, Dark Kain leaps away;                                            |
; |  - the battle that plays itself in Edward's trial (726).                   |
; | tools/gba_monsters.py has the pictures, tools/gba_ai.py the commands.      |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_ai9"

; ($7fcd40-$7fcdff: the menu's tile stage, unused in battle)
POSE9           = $7fcd40               ; 8: which picture each monster shows, $ff none
P_COUNT         = $7fcd48               ; word: tiles of one picture
P_SUM           = $7fcd4a               ; word
P_TYPE          = $7fcd4c               ; word: type slot 0-2
P_ALL           = $7fcd4e               ; byte: all palettes, whoever has them
P_ATTR          = $7fcd4f               ; byte: the attribute its cells were given
P_W             = $7fcd50
P_H             = $7fcd51
P_N             = $7fcd52
P_SLOT          = $7fcd54               ; word
P_CMD           = $7fcd56
P_OLD           = $7fcd57
P_WHO           = $7fcd5e               ; word: whose picture or scene
P_AUTO          = $7fcd58               ; 5: how far each one's part in battle 726 is

.a8
.i16

; [ a battle starts ] (ResetBBG9)
.a8
.i16
.proc PoseInit9
        php
        shorta
        longi
        phx
        ldx     #7
        lda     f:$7e1801
        cmp     #>735
        bne     :+
        lda     f:$7e1800
        cmp     #<735                   ; Ramuh is not there yet
        bne     :+
        lda     #$ff
        bra     :++
:       lda     #0
:       sta     f:POSE9,x
        dex
        bpl     :-
        lda     f:$7e1800               ; the battle that plays itself
        cmp     #<726
        bne     :+
        lda     f:$7e1801
        cmp     #>726
        bne     :+
        lda     #$20
        sta     f:$7e388b
:
        lda     #0
        sta     f:P_ALL
        ldx     #31                     ; (ex/grim9.asm, cmd9.asm)
:       sta     f:$7fcd60,x
        dex
        bpl     :-
        ldx     #4
:       sta     f:P_AUTO,x
        dex
        bpl     :-
        plx
        plp
        rtl
.endproc

; -> x: the new monster (0-58) of type slot a; carry clear: it is not one.
; ($7e29b1: its id's low byte)
.a8
.i16
.proc Kind9
        longa
        and     #$0003
        sta     f:P_TYPE
        tax
        shorta
        lda     f:TYPE_HI,x
        and     #$01
        beq     No
        longa
        lda     f:$7e29b1,x
        and     #$00ff
        cmp     #59
        bcs     No1
        tax
        shorta
        sec
        rts
No1:    shorta
No:     clc
        rts
.endproc

; [ LoadMonsterGfx: x tiles of type slot $0a -> of all its pictures ]
.a8
.i16
.proc PosesX9
        php
        shorta
        longi
        longa
        txa
        sta     f:P_COUNT
        sta     f:P_SUM
        shorta
        lda     $0a
        jsr     Kind9
        bcc     Out
        lda     f:MonPics9,x
        dec
        beq     Out
        sta     f:P_N
        longa
:       lda     f:P_SUM
        clc
        adc     f:P_COUNT
        sta     f:P_SUM
        shorta
        lda     f:P_N
        dec
        sta     f:P_N
        longa
        bne     :-
        shorta
Out:    longa
        lda     f:P_SUM
        tax
        lda     #0
        plp
        rtl
.endproc

; [ the monster in slot x: its type, $ff if there is nothing to draw ]
.a8
.i16
.proc Slot9
        lda     f:POSE9,x
        cmp     #$ff
        beq     :+
        lda     a:$29b5,x
        rtl
:       lda     #$ff
        rtl
.endproc

; [ DrawMonster: $06/07 the first tile and its attributes, $02 the slot, $0a the
;   type slot ] -> that of the picture it shows
.a8
.i16
.proc PoseTile9
        php
        shorta
        longi
        phx
        lda     $07                     ; (a toad, a pig ..: palette 6)
        and     #$1c
        cmp     #$18
        beq     Out
        lda     #0
        xba
        lda     $02
        tax
        lda     f:POSE9,x
        beq     Out
        cmp     #3
        bcs     Out
        sta     f:P_N
        lda     $0a
        jsr     Kind9
        bcc     Out
        longa
        txa
        asl
        tax
:       lda     $06
        clc
        adc     f:MonCount9,x
        sta     $06
        shorta
        lda     f:P_N
        dec
        sta     f:P_N
        longa
        bne     :-
        shorta
Out:    plx
        lda     #0
        xba
        plp
        rtl
.endproc

; [ the monsters are drawn: the ghosts of characters, then the palettes ]
.a8
.i16
.proc Ghost9
        jsl     DrawGhostChars
        php
        shorta
        longi
        ldx     #0
Slot:   phx
        longa
        txa
        sta     f:P_SLOT
        shorta
        lda     f:POSE9,x
        cmp     #$ff
        bne     :+
        jmp     Next
:       lda     a:$29b5,x
        bpl     :+
        jmp     Next
:       jsr     Kind9
        bcs     :+
        jmp     Next
:       longa
        txa
        asl
        tax
        lda     f:MonWhose9,x
        bne     :+
        jmp     Next
:       sta     f:P_SUM
        lda     f:MonCount9,x
        sta     f:P_COUNT
        lda     f:P_SLOT                ; its picture's part of the list
        tax
        lda     f:POSE9,x
        and     #$0003
        tay
        beq     :++
:       lda     f:P_SUM
        clc
        adc     f:P_COUNT
        sta     f:P_SUM
        dey
        bne     :-
:       lda     f:P_TYPE                ; its cells: palette 3 + type
        clc
        adc     #3
        asl
        asl
        shorta
        sta     f:P_ATTR
        longa
        lda     f:P_TYPE
        asl
        tax
        lda     a:$6cc3,x
        shorta
        sta     f:P_W
        xba
        sta     f:P_H
        longa                           ; where it stands
        lda     f:P_SLOT
        tax
        lda     a:$29a5,x
        and     #$000f
        xba
        lsr
        lsr
        sta     f:P_COUNT
        lda     a:$29a5,x
        and     #$00f0
        lsr
        lsr
        lsr
        clc
        adc     #4 + $6cfd + 1
        adc     f:P_COUNT
        tay
        lda     f:P_SUM
        tax
        shorta
Row:    phy
        lda     f:P_W
        sta     f:P_N
Cell:   lda     a:$0000,y
        and     #$1c
        cmp     f:P_ATTR
        bne     Skip
        lda     f:MonWhose9 & $ff0000,x
        beq     Skip
        phx
        pha
        lda     #0
        xba
        pla
        dec                             ; palette 3 + (type + 1 or 2) mod 3
        longa
        and     #$0001
        asl
        asl
        clc
        adc     f:P_TYPE
        tax
        shorta
        lda     a:$0000,y
        and     #$e3
        ora     f:Pals,x
        sta     a:$0000,y
        plx
Skip:   inx
        iny
        iny
        lda     f:P_N
        dec
        sta     f:P_N
        bne     Cell
        longa
        pla
        clc
        adc     #$0040
        tay
        shorta
        lda     f:P_H
        dec
        sta     f:P_H
        bne     Row
Next:   shorta
        plx
        inx
        cpx     #8
        beq     :+
        jmp     Slot
:       lda     #0
        xba
        plp
        rtl
Pals:   .byte   4 << 2, 5 << 2, 3 << 2, 0       ; the second palette, by type
        .byte   5 << 2, 3 << 2, 4 << 2, 0       ; the third
.endproc

; [ GfxPal9: the other two palettes of the monster of type slot $0a ]
.a8
.i16
.proc MorePals9
        php
        shorta
        longi
        phx
        phy
        lda     $0a
        jsr     Kind9
        bcc     Out
        longa
        txa
        asl
        tax
        lda     f:MonMore9,x
        beq     Out
        tax
        lda     f:P_TYPE
        inc                             ; the second's place: (type + 1) mod 3
        jsr     One
        lda     f:P_TYPE
        inc
        inc
        jsr     One
Out:    longa                           ; (b = 0: callers transfer a to x)
        lda     #0
        shorta
        ply
        plx
        plp
        rtl
; palette a mod 3 from x on (not the first monster's, if another comes later)
.a16
One:    cmp     #3
        bcc     :+
        sbc     #3
:       cmp     #0
        bne     Copy
        lda     f:P_TYPE
        beq     Copy
        lda     f:P_ALL
        and     #$00ff
        bne     :+
        txa                             ; (skipped)
        clc
        adc     #32
        tax
        rts
:       lda     #0
Copy:   clc
        adc     #3
        asl5
        tay
        lda     #16
        sta     f:P_N
:       lda     f:MonMore9 & $ff0000,x
        sta     a:$ed50,y
        inx
        inx
        iny
        iny
        lda     f:P_N
        dec
        sta     f:P_N
        bne     :-
        rts
.a8
.endproc

; ------------------------------------------------------------------------------

; [ graphics script $f0 nn of a new monster ] -> carry clear: not one, nothing done
.a8
.i16
.proc PoseCmd9
        lda     a:$34c2
        bpl     No
        lda     $48                     ; who
        and     #$07
        longa
        and     #$00ff
        tax
        sta     f:P_WHO
        shorta
        lda     a:$29bd,x
        cmp     #3
        bcs     No
        jsr     Kind9
        bcc     No
        ldx     $3f                     ; the next byte
        inx
        stx     $3f
        lda     ($3f)
        sta     f:P_CMD
        bmi     Scene
        jsr     ChangePic
        sec
        rtl
No:     longa
        lda     #0
        shorta
        clc
        rtl
Scene:  longa
        and     #$0007
        asl
        tax
        shorta
        jsr     (.loword(Scenes),x)
        longa
        lda     #0
        shorta
        sec
        rtl
Scenes: .word   .loword(Scatter), .loword(LightUp), .loword(Tremble), .loword(LeapOff)
        .word   .loword(Out), .loword(Out), .loword(Out), .loword(Out)
Out:    rts
.endproc

; the picture P_CMD of monster P_WHO
.a8
.i16
.proc ChangePic
        longa
        lda     f:P_WHO
        tax
        shorta
        lda     f:P_CMD
        and     #$03
        sta     f:POSE9,x
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        lda     f:P_CMD
        and     #$40
        bne     Flick
        lda     #0
        jsl     BossTransition_far      ; there at once
        ldx     #28
        lda     f:P_CMD
        and     #$20
        beq     WaitN
        ldx     #13
        bra     WaitN
; the two in turn, 10, 10, 9, 9 .. 3, 3 frames
Flick:  lda     #$59
        jsl     PlaySfx_far
        jsl     TfrLeft9
        lda     #10
        sta     f:P_OLD
:       lda     #1
        jsr     ShowPic
        lda     #0
        jsr     ShowPic
        lda     f:P_OLD
        dec
        sta     f:P_OLD
        cmp     #2
        bne     :-
        lda     #0
        jsl     BossTransition_far
        rts
.endproc

; x frames
.a8
.i16
.proc WaitN
:       phx
        jsl     WaitFrame_far
        plx
        dex
        bne     :-
        rts
.endproc

; screen a (0 the old picture, 1 the new) for P_OLD frames
.a8
.i16
.proc ShowPic
        ldx     #0
:       sta     a:$7613,x               ; (as SwapMonsterScreen)
        inx
        inx
        inx
        inx
        cpx     #$0230
        bne     :-
        longa
        lda     f:P_OLD
        and     #$00ff
        tax
        shorta
        jmp     WaitN
.endproc

; the ghost scatters as the dead do, and gathers again, as strong as before
.a8
.i16
.proc Scatter
        longa
        lda     f:P_WHO
        tax
        shorta
        lda     a:$29b5,x
        pha
        lda     #$ff
        sta     a:$29b5,x
        stz     a:$38e6
        lda     #$10                    ; battle graphics $10: the dead go
        jsl     ExecBtlGfx_ext
        longa
        lda     f:P_WHO
        tax
        shorta
        pla
        sta     a:$29b5,x
        sta     a:$f123,x
        longa                           ; its HP: object 5 + slot
        txa
        clc
        adc     #5
        xba
        lsr
        tax
        lda     a:$2009,x
        sta     a:$2007,x
        lda     #0                      ; (b = 0 for the battle's own code)
        shorta
        lda     a:$2072,x
        sta     a:$2071,x
        ldx     #40
        jsr     WaitN
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        lda     #3                      ; it gathers
        jsl     BossTransition_far
        ldx     #20
        jmp     WaitN
.endproc

; Ramuh comes: all turns white, slowly, and he is there
.a8
.i16
.proc LightUp
        lda     #$e0
        sta     a:$ef88
        stz     a:$f433
        stz     a:$f434
        stz     a:$f435
        stz     a:$f436
        stz     a:$ef89
        stz     a:$ef8a
        lda     #4                      ; (rises to $f436)
        sta     a:$ef87
:       inc     a:$f436
        ldx     #2
        jsr     WaitN
        lda     a:$f436
        cmp     #$1f
        bne     :-
        ldx     #24
        jsr     WaitN
        ldx     #7
        lda     #0
:       sta     f:POSE9,x
        dex
        bpl     :-
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        lda     #0
        jsl     BossTransition_far
        lda     #$1f
:       sta     a:$f433                 ; and back, 2 frames a step
        sta     a:$f434
        sta     a:$f435
        sta     a:$f436
        pha
        ldx     #2
        jsr     WaitN
        pla
        dec
        bne     :-
        stz     a:$ef87
        ldx     #10
        jmp     WaitN
.endproc

; the ground trembles under the monster before a great blow
.a8
.i16
.proc Tremble
        ldx     #36
:       phx
        jsl     WaitFrame_far
        jsl     UpdateShakeMonstersOnly
        plx
        dex
        bne     :-
        jsl     DisableShakeBG_far
        rts
.endproc

; Dark Kain leaps out of sight, and the ground where he stood goes up in flames
.a8
.i16
.proc LeapOff
        ldx     #7                      ; (the lists have the next one already)
        lda     #$ff
:       sta     f:POSE9,x
        dex
        bpl     :-
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        lda     #0
        jsl     BossTransition_far
        lda     #$3d
        jsl     PlaySfx_far
        ldx     #24
        jsr     WaitN
        ldx     #7                      ; the flames: Mega Flare's, on his place
:       lda     a:$34c2,x
        pha
        lda     f:Props,x
        sta     a:$34c2,x
        dex
        bpl     :-
        lda     #$a6
        jsl     MagicAnim9
        ldx     #0
:       pla
        sta     a:$34c2,x
        inx
        cpx     #8
        bne     :-
        ldx     #7
        lda     #0
:       sta     f:POSE9,x
        dex
        bpl     :-
        jsl     NextForm9
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        lda     #0
        jsl     BossTransition_far
        rts
Props:  .byte   $00,$00,$80,$80,$00,$00,$00,$00
.endproc

; [ Odin's cut: boss picture a ] ($2c as he strikes, $2a after) the Lunar
; Odin's own: his blade raised, then as he stands. (No other screen: he is away
; from his place by BG1's scroll.)
.a8
.i16
.proc OdinFrame9
        pha
        lda     $48
        and     #$07
        longa
        and     #$00ff
        tax
        sta     f:P_WHO
        shorta
        lda     a:$29bd,x
        cmp     #3
        bcs     Old
        jsr     Kind9
        bcc     Old
        longa
        lda     f:P_WHO
        tax
        shorta
        pla
        cmp     #$2c
        beq     :+
        lda     #0
        bra     :++
:       lda     #1
:       sta     f:POSE9,x
        jsl     UpdateBG1Tiles_far
        jsl     ModifyBG1Tiles
        jsl     TfrRight9
        rtl
Old:    longa
        lda     #0
        shorta
        pla
        jsl     _02cc5e
        rtl
.endproc

; [ a monster is about to act ] (ExecGfxScript, before it flashes): a new one
; takes its other picture first. -> a, n: $34c2
.a8
.i16
.proc PosePre9
        lda     a:$34c2
        bpl     Out
:       lda     ($3f)
        cmp     #$f0
        bne     Out
        jsl     PoseCmd9
        bcc     Out
        ldx     $3f                     ; (past it)
        inx
        stx     $3f
        bra     :-
Out:    lda     a:$34c2
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ SpecialAnim_ad: the next form comes ] its palettes, all of them
.a8
.i16
.proc NextForm9
        php
        shorta
        longi
        phx
        lda     #1
        sta     f:P_ALL
        ldx     #7
Slot:   lda     a:$29b5,x
        bmi     Skip
        phx
        ldx     $0a
        phx
        sta     $0a
        stz     $0b
        jsl     MorePals9
        plx
        stx     $0a
        plx
Skip:   dex
        bpl     Slot
        lda     #0
        sta     f:P_ALL
        plx
        lda     #0
        xba
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ a song is sung ] (Cmd_08) -> a, z: is the singer a toad; in battles 725 and
; 726 the ghosts have heard it (variable 3)
.a8
.i16
.proc Sing9
        lda     a:$1801
        cmp     #>725
        bne     :+
        lda     a:$1800
        sec
        sbc     #<725
        cmp     #2
        bcs     :+
        lda     #1
        sta     a:$35f6
:       lda     a:$2683
        and     #$20
        rtl
.endproc

; [ an act is over ] (before DoRetal): a ghost answers a song though it had no
; effect on it (the SNES drops a target it missed)
.a8
.i16
.proc Sung9
        jsr     IsGhost
        bne     No
        lda     a:$35ff
        cmp     #$c8
        bne     No
        lda     a:$35f6
        beq     No
        lda     #$80
        sta     a:$34c4
        sta     a:$34c5
No:     rtl
.endproc

; [ a status is set ] (SetMagicStatus): a monster's own "vanish" works on him
; though he is safe from death (as on Advance)
.a8
.i16
.proc SelfEnd9
        lda     a:$28a3
        cmp     #$80
        bne     No
        lda     $cd
        bpl     No
        cmp     $ce
        bne     No
        lda     #0
        sta     a:$2740
        sta     a:$272b
        sta     a:$272c
No:     lda     a:$28a3
        rtl
.endproc

; -> z: Edward's ghosts' battles
.proc IsGhost
        lda     a:$1801
        cmp     #>725
        bne     No
        lda     a:$1800
        cmp     #<725
        beq     No
        cmp     #<726
No:     rts
.endproc

; [ object x would die of a blow, a16 ] -> carry set: not Edward's ghosts,
; blows only scatter them (as on Advance)
.a16
.proc Deathless9
        cpx     #$0280
        bcc     No
        shorta
        jsr     IsGhost
        longa
        bne     No
        lda     #1
        sta     a:$2007,x
        shorta
        lda     #0
        sta     a:$2000+$71,x
        longa
        sec
        rtl
No:     clc
        rtl
.endproc

; [ battle 726 plays itself ] (GetAutoCmd; $d0: whose turn) -> carry set: $a9,
; $aa are his command. Cecil strikes, Edward sings at last (the GBA's battle
; scripts 745-747).
.a8
.i16
.proc AutoCmd9
        lda     a:$1801
        cmp     #>726
        bne     No
        lda     a:$1800
        cmp     #<726
        bne     No
        phx
        phy
        ldx     $a6
        lda     a:$2001,x               ; his class
        and     #$1f
        ldy     #0
        cmp     #0                      ; Cecil, dark or bright
        beq     :+
        cmp     #9
        beq     :+
        ldy     #16
        cmp     #4                      ; Edward: he sings once he has said
        beq     Edward                  ; "Wait!" (variable 0)
        ldy     #32
:       lda     #0
        xba
        lda     $d0
        tax
        lda     f:P_AUTO,x
        pha
        inc
        cmp     #15
        bcc     :+
        lda     #0
:       sta     f:P_AUTO,x
        pla
        longa
        and     #$00ff
        sta     f:P_SUM
        tya
        clc
        adc     f:P_SUM
        tax
        shorta
        lda     f:Parts,x
        sta     $a9
        stz     $aa
        ply
        plx
        lda     #0
        xba
        lda     #0
        sec
        rtl
Edward: lda     a:$35f3
        cmp     #3
        lda     #$c8
        bcs     :+
        lda     #$e1
:       sta     $a9
        stz     $aa
        ply
        plx
        lda     #0
        xba
        lda     #0
        sec
        rtl
No:     clc
        rtl
Parts:  .byte   $c0,$c0,$c0,$c0,$c0,$c0,$c0,$c0,$c0,$c0,$c0,$e1,$c0,$c0,$e1,0
        .byte   $e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$c8,$e1,$e1,$c8,0
        .byte   $e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,$e1,0
.endproc

.import DrawGhostChars, UpdateBG1Tiles_far, ModifyBG1Tiles, BossTransition_far: far
.import _02cc5e, TfrRight9, PlaySfx_far, WaitFrame_far, TfrLeft9, MagicAnim9, ExecBtlGfx_ext: far
.import UpdateShakeMonstersOnly, DisableShakeBG_far: far
.export PoseInit9, PosesX9, Slot9, PoseTile9, Ghost9, MorePals9, PoseCmd9
.export SelfEnd9, Sung9, Deathless9, OdinFrame9, NextForm9, Sing9, AutoCmd9, PosePre9
.popseg
