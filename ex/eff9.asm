; +----------------------------------------------------------------------------+
; | file: ex/eff9.asm                                                          |
; |                                                                            |
; | description: FF4 Ultimate: Advance's drawings and movements of the spells  |
; |              and attacks (docs/notes/gba_effects.md; the data:             |
; |              tools/gba_effects.py). Called for every magic animation       |
; |              (btlgfx/magic.asm DoItemMagicAnim); an attack without a list, |
; |              or a reflected one, goes on to the SNES's own.                |
; +----------------------------------------------------------------------------+

.import PlayMagicSfx_far: far, ResetAnimSpritesLarge_far: far, MagicHitCharAnim: far
.import WeaponAnimProp: far, DisableShakeBG_far: far, EffTint9: far, EffPlain9: far

E9_REC          = $7fcd80               ; 24: the attack's record
E9_SIDE         = $7fcd83               ; $80: the targets are monsters
E9_MASK         = $7fcd84               ; the targets, a bit each from bit 7
E9_TIME         = $7fcd86               ; word: the next step (from the record)
E9_LEFT         = $7fcd88               ; frames of this one left
E9_PIC          = $7fcd89               ; the picture shown, $ff none
E9_LTIME        = $7fcd8a               ; word: the scenery's next step
E9_LLEFT        = $7fcd8c
E9_LV           = $7fcd8d               ; how light it is (of 16)
E9_KIND         = $7fcd8e               ; 1: the same place whoever is hit
E9_UP           = $7fcd8f               ; signed: lines lower on a monster
E9_BX           = $7fcd90               ; word: where the target is
E9_BY           = $7fcd92               ; word
E9_N            = $7fcd94               ; pieces left of this picture
E9_X            = $7fcd96               ; word
E9_Y            = $7fcd98               ; word
E9_W            = $7fcd9a               ; word: 16 or 8
E9_F            = $7fcd9c               ; flips, bit 0: 16 x 16
E9_T            = $7fcd9d
E9_K            = $7fcd9e               ; which target
E9_SFX          = $7fcd9f               ; 1: the sound has been played
E9_TINT         = $7fcd85               ; the colour the target is seen in, $ff none
E9_SPIN         = $7fcd95               ; .. its shades go round every 3 frames
E9_BG           = $7fcda0               ; 64: the scenery's own colours
E9_AX           = $7fcde0               ; words: the middle of the one who acts,
E9_AY           = $7fcde2
E9_T2X          = $7fcde4               ; .. and from there to the target
E9_T2Y          = $7fcde6
E9_SHAKE        = $7fcde9               ; 1: the ground shakes
E9_SHOWN        = $7fcde8               ; the picture that is drawn
E9_SNDP         = $7fce03               ; word: the next sound (Eff9Snd)
E9_CLK          = $7fce07               ; steps so far: 64 is the first picture
E9_PEND         = $7fce0b               ; E9_OAM is ready
E9_TICK         = $7fce08               ; $1813 as of the last step
E9_CNT          = $7fce09               ; steps to do now
E9_TOG          = $7fce0a
E9_BACK         = $7fce05               ; $5a: Reflect has been seen to
E9_NUM          = $7fce06               ; .. the attack
H9_SND          = $7fce0c               ; the weapon's own sound, 0: none (btlgfx/weapon.asm)
H9_GFX          = $7fce01               ; which of the weapons' drawings
H9_SHEET        = $7fce02               ; 3: the hit's tiles
H9_ON           = $7fcdfc               ; $5a: the hit is one of Advance's
H9_F            = $7fcdfd               ; its frame
H9_ANY          = $7fcdfe               ; it has been seen
E9_JX           = $7fcdff               ; signed: it is not always at the same place
E9_SUM          = $7fce00               ; a summon's: the attack's number, else 0
E9_OAM          = $dbe6                 ; 288: the sprites being made (the tiles' buffer)
E9_HI           = $7fcdea               ; 18: its bits of the high table

.pushseg
.segment "ex_eff"
.a8
.i16

; [ a magic animation ] (a = the attack's number, 1-) -> c: it was done here
.proc Eff9
        phb
        php
        longa
        and     #$00ff
        cmp     #194
        bcc     :+
No0:    jmp     No
:       sta     $00                     ; x 9
        asl
        tax
        lda     f:Eff9SndTab,x
        sta     f:E9_SNDP
        lda     $00
        cmp     #$004d                  ; a summon: when its routine says so (SumFx9)
        bcc     :+
        cmp     #$005e
        bcs     :+
        lda     f:E9_SUM
        and     #$00ff
        cmp     $00
        bne     No0
        lda     $00
:
        asl3
        clc
        adc     $00
        tax
        lda     $34c4                   ; on monsters: some have another one
        and     #$0080
        beq     Std
        phx
        ldx     #0
Find:   lda     f:Eff9Mon,x
        and     #$00ff
        beq     Same
        cmp     $00
        beq     Other
        txa
        clc
        adc     #10
        tax
        bra     Find
Same:   plx
        bra     Std
Other:  txa
        clc
        adc     #.loword(Eff9Mon) + 1 - .loword(Eff9Ptrs)
        tax
        pla
Std:    lda     f:Eff9Ptrs,x
        ora     f:Eff9Ptrs+1,x
        beq     No0
        shorta
        lda     $3522                   ; (some reflect it)
        beq     :+
        lda     f:E9_BACK
        cmp     #$5a
        beq     :+
        lda     $00
        plp
        plb
        jmp     Eff9Back
:
        lda     $34c5
        beq     No0
        sta     f:E9_MASK
        lda     $34c4
        and     #$80
        sta     f:E9_SIDE
        lda     f:Eff9Ptrs,x            ; the record
        sta     f:E9_REC
        lda     f:Eff9Ptrs+1,x
        sta     f:E9_REC+1
        lda     f:Eff9Ptrs+2,x
        sta     f:E9_REC+2
; its colours: object palette 7
        phx
        lda     f:Eff9Ptrs+6,x
        sta     $00
        lda     f:Eff9Ptrs+7,x
        sta     $01
        lda     f:Eff9Ptrs+8,x
        sta     $02
        ldy     #$001f
:       lda     [$00],y
        sta     $ef30,y
        dey
        bpl     :-
        plx
; its tiles
        jsr     EffRec9
        ldy     #2
        lda     [$00],y
        sta     f:E9_KIND
        iny
        lda     [$00],y
        sta     f:E9_UP
        ldy     #14
        lda     [$00],y
        sta     f:E9_CLK
        ldy     #10
        lda     [$00],y
        sta     f:E9_TINT
        iny
        lda     [$00],y
        sta     f:E9_SHAKE
        lda     #0
        sta     f:H9_ON
        sta     f:E9_JX
        sta     f:E9_SPIN
        phx
        jsr     EffSound9               ; one that begins before the picture
        plx
        jsr     EffRec9
        longa
        ldy     #15
        lda     [$00],y
        and     #$00ff
        shorta
        clc
        adc     f:E9_CLK                ; (one step was counted)
        dec
        sta     f:E9_CLK
        longa
        ldy     #4
        lda     [$00],y
        sta     f:E9_TIME
        ldy     #6
        lda     [$00],y
        sta     f:E9_LTIME
        lda     [$00]
        pha
        lda     f:Eff9Ptrs+3,x
        pha
        shorta
        lda     #0
        xba
        lda     f:Eff9Ptrs+5,x
        plx
        ply
        sty     $00
        ldy     #$1800
        jsr     Tfr9
        jsl     ResetAnimSpritesLarge_far
        ldx     #$003e                  ; the scenery's colours
        longa
:       lda     $ed70,x
        sta     f:E9_BG,x
        dex2
        bpl     :-
        shorta
        lda     #1
        sta     f:E9_LEFT
        sta     f:E9_LLEFT
        lda     #0
        sta     f:E9_SFX
        lda     #$ff
        sta     f:E9_PIC
        sta     f:E9_SHOWN
        lda     #16
        sta     f:E9_LV
        lda     #0
        sta     f:E9_PEND
        lda     $1813
        sta     f:E9_TICK
; a frame
Frame:  lda     f:E9_TINT
        cmp     #$ff
        beq     :++
        lda     f:E9_SFX                ; (from the first picture on)
        beq     :++
        lda     f:E9_SPIN
        inc
        cmp     #3
        bne     :+
        lda     #0
:       sta     f:E9_SPIN
        beq     Turn                    ; (every third frame)
        lda     #0
        bra     Set1
Turn:   lda     #1
Set1:   sta     $f481
:       lda     #0                      ; (wait for it; b = 0)
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        jsr     Ticks9                  ; as many steps as frames went by: a big picture
Step:   jsr     SumMove9                ; takes more than one
        jsr     EffSound9
        jsr     EffRec9
        jsr     EffLight9
        lda     f:E9_LEFT
        dec
        sta     f:E9_LEFT
        bne     Stepped
        longa
        lda     f:E9_TIME
        tay
        clc
        adc     #2
        sta     f:E9_TIME
        shorta
        iny
        lda     [$00],y
        bne     :+
        jmp     Done                    ; the end
:
        sta     f:E9_LEFT
        dey
        lda     [$00],y
        cmp     #$fe
        bne     :+
        jsr     EffPalB9                ; (its second palette; the picture stays)
        bra     Stepped
:       sta     f:E9_PIC
        cmp     #$ff
        beq     Stepped
        lda     f:E9_SFX
        bne     Stepped
        inc
        sta     f:E9_SFX
        lda     f:E9_SUM                ; (a summon's: the SNES's. The others: EffSound9)
        beq     :+
        cmp     #$c1
        beq     :+
        lda     #0
        xba
        jsl     PlayMagicSfx_far
:
        lda     f:E9_TINT
        cmp     #$ff
        beq     :+
        jsr     EffHue9
:
        jsr     EffRec9
        lda     #1                      ; (the first picture is seen)
        sta     f:E9_CNT
Stepped:
        lda     f:E9_CNT
        dec
        sta     f:E9_CNT
        beq     Draw
        jmp     Step
Draw:   jsr     EffShow9
        lda     f:E9_SHAKE
        beq     :+
        lda     $1813                   ; (as UpdateShakeBattleBG)
        and     #$07
        tax
        lda     f:EffShakeTbl,x
        jsr     EffGround9
:
        jmp     Frame
Done:   lda     #$fe                    ; (a last sound as the picture goes)
        sta     f:E9_CLK
        jsr     EffSound9
        lda     #0
        sta     f:E9_PEND
        xba
        lda     f:E9_SHAKE
        beq     :+
        lda     #0
        jsr     EffGround9
:       lda     #0
        lda     #$ff
        sta     f:E9_PIC
        lda     f:E9_TINT
        cmp     #$ff
        beq     :+
        stz     $f481
        lda     #0
        jsl     EffPlain9
:       jsl     ResetAnimSpritesLarge_far
Rest:   lda     #0                      ; the scenery comes back
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        jsr     Ticks9
:       jsr     EffRec9
        jsr     EffLight9
        lda     f:E9_CNT
        dec
        sta     f:E9_CNT
        bne     :-
        lda     f:E9_LLEFT
        cmp     #$ff
        bne     Rest
        ldx     #$003e
        longa
:       lda     f:E9_BG,x
        sta     $ed70,x
        dex2
        bpl     :-
        shorta
        lda     #0
        xba
        lda     f:E9_SUM                ; (a summon's: the SNES goes on)
        beq     :+
        plp
        plb
        sec
        rtl
:       lda     f:E9_SIDE
        sta     $f279
        sta     $f466
        lda     f:E9_MASK
        sta     $f284
        sta     $f467
        stz     $f42e                   ; (as _02f8f3)
        stz     $efc7
        stz     $efd7
        stz     $efe7
        stz     $eff7
        stz     $f007
        stz     $f281
        stz     $f283
        stz     $f451
        jsl     MagicHitCharAnim
        lda     #0
        xba
        jsl     DisableShakeBG_far
        lda     #0
        xba
        plp
        plb
        sec
        rtl
No:     shorta
        lda     #0
        xba
        plp
        plb
        clc
        rtl
.endproc

; [ how many frames went by ] -> E9_CNT, 1-8
.proc Ticks9
        lda     $1813
        sec
        sbc     f:E9_TICK
        bne     :+
        inc
:       cmp     #9
        bcc     :+
        lda     #8
:       sta     f:E9_CNT
        lda     $1813
        sta     f:E9_TICK
        rts
.endproc

; [ some have Reflect ] (a: the attack) -> c, as Eff9
; as Advance: the attack on those who have none; the wall before the others; the attack
; on those it falls back on
.proc Eff9Back
        sta     f:E9_NUM
        lda     #$5a
        sta     f:E9_BACK
        lda     $34c5
        beq     :+
        lda     #0
        xba
        lda     f:E9_NUM
        jsl     Eff9
:       lda     $34c5                   ; the wall: number $c1
        pha
        lda     $3522
        sta     $34c5
        lda     #0
        xba
        lda     #$c1
        sta     f:E9_SUM                ; (nobody is hurt, and no sound)
        jsl     Eff9
        lda     #0
        sta     f:E9_SUM
        pla
        sta     $34c5
        lda     $34c4                   ; and to the other side
        pha
        eor     #$80
        sta     $34c4
        lda     $34c5
        pha
        lda     $3523
        sta     $34c5
        lda     #0
        xba
        lda     f:E9_NUM
        jsl     Eff9
        pla
        sta     $34c5
        pla
        sta     $34c4
        lda     #0
        sta     f:E9_BACK
        xba
        sec
        rtl
.endproc

; [ who is hit, in the shades of one colour ] (a: which; they go round)
.proc EffHue9
        pha
        lda     #0
        xba
        lda     #0
        jsl     EffTint9                ; (as the SNES does it; its colours:)
        pla
        longa
        and     #$0007
        asl5
        sta     $04                     ; Advance's
        shorta
        lda     f:E9_SIDE
        bne     Mon
        lda     f:E9_MASK
        sta     $03
        ldy     #$ee70
Who:    asl     $03
        bcc     :+
        jsr     Copy
:       longa
        tya
        clc
        adc     #32
        tay
        shorta
        cpy     #$ee70 + 5 * 32
        bne     Who
        bra     Out
Mon:    ldy     #$ee30
        jsr     Copy
Out:    lda     #0
        xba
        jsr     EffRec9
        rts
Copy:   phy
        ldx     $04
        lda     #32
        sta     $06
:       lda     f:Eff9Tint,x
        sta     a:$0000,y
        inx
        iny
        dec     $06
        bne     :-
        ply
        rts
.endproc

; [ the second palette of an effect ]
.proc EffPalB9
        longa
        ldy     #12
        lda     [$00],y
        tax
        ldy     #$ef30
        shorta
        lda     #32
        sta     $06
:       lda     f:Eff9Pal,x
        sta     a:$0000,y
        inx
        iny
        dec     $06
        bne     :-
        rts
.endproc

EffShakeTbl:
        .byte   0,1,2,1,0,$ff,$fe,$ff

; [ the scenery a lines lower ]
.proc EffGround9
        pha
        lda     $1802
        and     #$3f
        cmp     #$10                    ; (the last battle's scrolls)
        beq     Out
        pla
        ldx     #0
:       sta     $7992,x
        sta     $7a1e,x
        sta     $7aaa,x
        sta     $7b36,x
        inx4
        cpx     #$008c
        bne     :-
        rts
Out:    pla
        rts
.endproc

.proc EffRec9
        lda     f:E9_REC
        sta     $00
        lda     f:E9_REC+1
        sta     $01
        lda     f:E9_REC+2
        sta     $02
        rts
.endproc

; [ the sounds ]: when Advance has them, counted from the first picture
.proc EffSound9
        lda     f:E9_SUM
        bne     Done
Next:   longa
        lda     f:E9_SNDP
        tax
        shorta
        lda     f:Eff9Snd,x             ; its step + 64, $ff: no more
        cmp     #$ff
        beq     Tick
        cmp     f:E9_CLK
        beq     :+
        bcs     Tick                    ; not yet
:       inx
        lda     f:Eff9Snd,x
        inx
        longa
        pha
        txa
        sta     f:E9_SNDP
        pla
        and     #$00ff
        shorta                          ; (b = 0)
        ldy     $f47f
        phy
        jsl     PlaySfx_far
        ply
        tya
        sta     $f47f
        bra     Next
Tick:   lda     f:E9_CLK
        inc
        sta     f:E9_CLK
Done:   lda     #0
        xba
        lda     #0
        rts
.endproc

; [ the scenery: background palettes 1 and 2, v sixteenths of their light ]
.proc EffLight9
        lda     f:E9_LLEFT
        cmp     #$ff
        beq     Done                    ; (all done)
        dec
        sta     f:E9_LLEFT
        beq     :+
Done:   rts
:
        longa
        lda     f:E9_LTIME
        tay
        clc
        adc     #2
        sta     f:E9_LTIME
        shorta
        iny
        lda     [$00],y
        bne     :+
        lda     #$ff
        sta     f:E9_LLEFT
        lda     #16
        bra     Set
:       sta     f:E9_LLEFT
        dey
        lda     [$00],y
Set:    cmp     f:E9_LV
        beq     Out
        sta     f:E9_LV
        cmp     #64                     ; a wash: a colour added
        bcc     :+
        jmp     EffWash9
:       ldx     #$003e
Col:    lda     f:E9_BG,x               ; red
        and     #$1f
        jsr     Times
        sta     $04
        longa
        lda     f:E9_BG,x               ; green
        lsr5
        shorta
        and     #$1f
        jsr     Times
        sta     $05
        lda     f:E9_BG+1,x             ; blue
        lsr2
        and     #$1f
        jsr     Times
        asl2
        sta     $07
        stz     $06
        longa
        lda     $05
        and     #$00ff
        asl5
        ora     $06
        shorta
        ora     $04
        longa
        sta     $ed70,x
        shorta
        dex2
        bpl     Col
Out:    rts

Times:  pha
        lda     f:E9_LV
        sta     f:$004202
        pla
        sta     f:$004203
        nop3
        longa
        lda     f:$004216
        lsr4
        cmp     #$0020
        bcc     :+
        lda     #$001f
:       shorta
        rts
.endproc

; [ the scenery with a colour added ] (a: 64 + which of Eff9Add)
.proc EffWash9
        longa
        and     #$003f
        sta     $04
        asl
        clc
        adc     $04
        tax
        shorta
        lda     f:Eff9Add,x
        sta     $04
        stz     $05
        lda     f:Eff9Add+1,x
        sta     $06
        stz     $07
        lda     f:Eff9Add+2,x
        sta     $08
        stz     $09
        ldx     #$003e
        longa
Col:    lda     f:E9_BG,x
        and     #$001f
        clc
        adc     $04
        cmp     #$0020
        bcc     :+
        lda     #$001f
:       sta     $ed70,x
        lda     f:E9_BG,x
        lsr5
        and     #$001f
        clc
        adc     $06
        cmp     #$0020
        bcc     :+
        lda     #$001f
:       asl5
        ora     $ed70,x
        sta     $ed70,x
        lda     f:E9_BG+1,x
        lsr2
        and     #$001f
        clc
        adc     $08
        cmp     #$0020
        bcc     :+
        lda     #$001f
:       xba
        asl2
        ora     $ed70,x
        sta     $ed70,x
        dex2
        bpl     Col
        shorta
        rts
.endproc

; [ the picture, at every target ]
.proc EffShow9
        lda     f:E9_PIC                ; (it takes a while: a new one only)
        cmp     f:E9_SHOWN
        bne     :+
        rts
:       sta     f:E9_SHOWN
        ldx     #$0010
        longa
        lda     #0
:       sta     f:E9_HI,x
        dex2
        bpl     :-
        shorta
        ldx     #0
        lda     f:E9_PIC
        cmp     #$ff
        bne     :+
        jmp     Full
:       lda     #0
        sta     f:E9_K
        ldx     #0                      ; the next sprite (x 4)
        lda     f:H9_ON
        cmp     #$5c                    ; (the first is what was thrown)
        bne     :+
        ldx     #4
        lda     $0340
        sta     E9_OAM
        lda     $0341
        sta     E9_OAM+1
        lda     $0342
        sta     E9_OAM+2
        lda     $0343
        sta     E9_OAM+3
        lda     #2
        sta     f:E9_HI
:
        lda     f:E9_MASK
        sta     $03
Target: asl     $03
        bcs     Hit
Next:   lda     f:E9_K
        inc
        sta     f:E9_K
        cmp     #8
        bne     Target
Out:    jmp     Full

Hit:    phx
        lda     #0
        xba
        lda     f:E9_K
        asl
        tax
        lda     f:E9_SIDE
        bne     Mon
        longa
        lda     $f053,x                 ; his corner
        and     #$00ff
        clc
        adc     #16
        sta     f:E9_BX
        lda     $f054,x
        and     #$00ff
        sec
        sbc     #8
        sta     f:E9_BY
        bra     Base
Mon:    longa
        lda     f:E9_JX
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       sta     f:E9_BX
        lda     $f043,x                 ; its middle
        and     #$00ff
        clc
        adc     f:E9_BX
        sta     f:E9_BX
        lda     f:E9_UP
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       clc
        adc     f:$7ef044,x
        and     #$00ff
        sec
        sbc     #12
        sta     f:E9_BY
Base:   lda     f:E9_KIND
        and     #$00ff
        beq     :+
        cmp     #2
        beq     Way
        lda     #20                     ; (the field's own place)
        sta     f:E9_BY
        lda     #8
        sta     f:E9_BX
        bra     :+
Way:    jsr     EffEnds9
:       plx
; its pieces
        ldy     #8
        lda     [$00],y
        sta     $04
        lda     f:E9_PIC
        and     #$00ff
        asl
        adc     $04
        tay
        lda     [$00],y
        tay
        shorta
        lda     [$00],y
        beq     PDone
        sta     f:E9_N
        iny
Piece:  cpx     #$0120
        bcs     Full
        jsr     EffPiece9
        lda     f:E9_N
        dec
        sta     f:E9_N
        bne     Piece
PDone:  lda     f:E9_KIND
        beq     :+
        jmp     Out                     ; (once)
:       jmp     Next
Full:   lda     #$f0                    ; the sprites it does not need
:       cpx     #$0120
        bcs     :+
        sta     E9_OAM+1,x
        inx4
        bra     :-
:       lda     #1                      ; (EffPut9 shows it)
        sta     f:E9_PEND
        rts
.endproc

; the nmi's (btlgfx.asm BattleNMI, with the other sprites): what the main thread made
.proc EffPutN9
        jsr     EffPut9
        rtl
.endproc

; [ the sprites that were made, all at once ] (in the nmi only: one that came in the
; middle of this showed half of each picture)
.proc EffPut9
        lda     f:E9_PEND
        beq     Out
        lda     #0
        sta     f:E9_PEND
        lda     f:H9_ON                 ; (a hit has 40 at most)
        beq     :+
        ldx     #$009e
        bra     Go
:       ldx     #$011e
Go:     longa
:       lda     E9_OAM,x
        sta     $0340,x
        dex2
        bpl     :-
        ldx     #$0010
:       lda     f:E9_HI,x
        sta     $0504,x
        dex2
        bpl     :-
        shorta
Out:    rts
.endproc

; [ a piece ] ([$00],y: x word, y, tile, flips; x: the sprite)
.proc EffPiece9
        longa
        lda     [$00],y
        sta     f:E9_X
        iny2
        lda     [$00],y
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       clc
        adc     f:E9_BY
        sta     f:E9_Y
        iny
        shorta
        lda     [$00],y
        sta     f:E9_T
        iny
        lda     [$00],y
        iny
        sta     f:E9_F
        lda     f:E9_KIND
        cmp     #2
        bne     :+
        jmp     EffWay9
:       lda     f:E9_F
        longa
        and     #$0001
        inc
        asl3
        sta     f:E9_W
        lda     f:E9_KIND               ; (3: the field, as it is)
        and     #$00ff
        cmp     #3
        beq     :+
        lda     f:E9_SIDE
        and     #$0080
        bne     Mon
:       lda     f:E9_X
        clc
        adc     f:E9_BX
        bra     Back
Mon:    lda     f:E9_KIND
        and     #$00ff
        beq     Own
        lda     #248                    ; the field, the other way round
        bra     :+
Own:    lda     f:E9_BX
        clc
        adc     #8
:       sec
        sbc     f:E9_X
        sbc     f:E9_W
        pha
        lda     f:E9_F
        eor     #$0040
        sta     f:E9_F
        pla
Back:   sta     f:E9_X
Turn:
        lda     $6cc0                   ; attacked from behind: all of it is
        and     #$00ff
        beq     :+
        lda     #256
        sec
        sbc     f:E9_X
        sbc     f:E9_W
        sta     f:E9_X
        lda     f:E9_F
        eor     #$0040
        sta     f:E9_F
:       lda     f:E9_X                  ; on the screen?
        cmp     #$0100
        bcc     :+
        clc
        adc     f:E9_W
        dec
        cmp     #$0010
        bcs     Off
:       lda     f:E9_Y
        cmp     #140
        bcc     :+
        cmp     #$fff1
        bcs     :+
Off:    shorta
        rts
:       shorta
        sta     E9_OAM+1,x
        lda     f:E9_X
        sta     E9_OAM,x
        lda     f:E9_T
        sta     E9_OAM+2,x
        lda     f:E9_F
        and     #$c0
        ora     #$3f                    ; palette 7, in front, tiles $100 on
        sta     E9_OAM+3,x
; its bits of the high table
        phx
        lda     f:E9_F
        and     #1
        asl
        sta     $04
        lda     f:E9_X+1
        and     #1
        ora     $04
        sta     $04
        longa
        txa
        lsr2
        pha
        lsr2
        sta     $06
        pla
        and     #$0003
        tax
        shorta
        lda     $04
:       dex
        bmi     :+
        asl2
        bra     :-
:       ldx     $06
        ora     f:E9_HI,x
        sta     f:E9_HI,x
        plx
        inx4
        rts
.endproc
; [ from where to where ] (a16; E9_BX, E9_BY: the target)
.a16
.proc EffEnds9
        phy
        lda     f:E9_SIDE               ; the target's middle
        and     #$00ff
        bne     :+
        lda     f:E9_BX
        clc
        adc     #8
        sta     f:E9_BX
:       lda     f:E9_BY
        clc
        adc     #12
        sta     f:E9_BY
        lda     $34c3                   ; who acts
        and     #$0007
        asl
        tax
        lda     $34c2
        and     #$0080
        bne     Mon
        lda     $f053,x
        and     #$00ff
        clc
        adc     #24
        sta     f:E9_AX
        lda     $f054,x
        and     #$00ff
        clc
        adc     #4
        bra     :+
Mon:    lda     $f043,x
        and     #$00ff
        sta     f:E9_AX
        lda     $f044,x
        and     #$00ff
:       sta     f:E9_AY
        lda     f:E9_BX
        sec
        sbc     f:E9_AX
        sta     f:E9_T2X
        lda     f:E9_BY
        sec
        sbc     f:E9_AY
        sta     f:E9_T2Y
        lda     #0
        sta     f:E9_BY
        ply
        rts
.endproc
.a8

; [ a piece on its way from the one who acts to the target ] (E9_X: how far, of
; 256; E9_Y holds BY + its distance from the line: BY is 0 here)
.proc EffWay9
        phx
        phy
        longa
        lda     f:E9_T2X                ; across
        jsr     Part
        clc
        adc     f:E9_AX
        sta     $04
        lda     f:E9_X+1                ; (before the one, behind the other)
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       ldx     $34c2                   ; one of the party acts: the other way
        pha
        txa
        and     #$0080
        beq     :+
        pla
        bra     :++
:       pla
        eor     #$ffff
        inc
:       clc
        adc     $04
        sta     $04
        lda     f:E9_T2Y
        jsr     Part
        clc
        adc     f:E9_AY
        clc
        adc     f:E9_Y
        sta     f:E9_Y
        lda     f:E9_F
        and     #$0001
        inc
        asl3
        sta     f:E9_W
        lsr
        pha
        eor     #$ffff
        sec
        adc     $04
        sta     f:E9_X
        pla
        eor     #$ffff
        sec
        adc     f:E9_Y
        sta     f:E9_Y
        shorta
        lda     $34c2                   ; one of the party acts: turned round
        bmi     :+
        lda     f:E9_F
        eor     #$40
        sta     f:E9_F
:       ply
        plx
        longa
        jmp     EffPiece9::Turn
; a: a distance, signed -> E9_X / 256 of it
Part:   .a16
        sta     $06
        bpl     :+
        eor     #$ffff
        inc
:       shorta
        sta     f:$004202
        lda     f:E9_X
        sta     f:$004203
        nop2
        longa
        lda     f:$004216
        xba
        and     #$00ff
        ldx     $06
        bpl     :+
        eor     #$ffff
        inc
:       rts
        .a8
.endproc

; [ a summon's show: Advance's, while the figure stands there ] ($f49a: the attack)
; -> c: it was done here
.proc SumFx9
        lda     $f49a
        cmp     #$4d
        bcc     No
        cmp     #$5e
        bcs     No
        cmp     #$5a                    ; Asura's gift, on a monster (Grimoire LA): Advance
        bcc     :+                      ; shows her faces and no more
        cmp     #$5d
        bcs     :+
        lda     $34c4
        bpl     :+
        lda     #0
        xba
        sec
        rtl
:       lda     $f49a
        sta     f:E9_SUM
        lda     #0
        xba
        lda     $f49a
        jsl     Eff9
        lda     #0
        sta     f:E9_SUM
        xba
        rtl                             ; (c: as Eff9 says)
No:     clc
        rtl
.endproc

; [ the figure moves meanwhile ]
.proc SumMove9
        lda     f:E9_SUM
        beq     Out
        cmp     #$57                    ; the Sylphs: all their pictures
        bne     :+
        lda     $f326
        inc
        and     #$0f
        sta     $f326
        bra     Out
        lda     #0
:       cmp     #$54                    ; Ifrit runs through his fire: 8 dots
        bne     Out                     ; every other frame (as the SNES moves him)
        lda     f:E9_TOG
        eor     #$01
        sta     f:E9_TOG
        bne     Out
        xba
        jsl     SumRun9
Out:    lda     #0
        xba
        rts
.endproc

; [ how many steps darker the scenery is behind a summon ] -> a
.proc DarkN9
        ldx     #0
:       lda     f:Black9,x
        beq     Tbl
        cmp     $f49a
        beq     Black
        inx
        bra     :-
Black:  lda     $f487                   ; darker, or light again?
        beq     :+
        lda     #$1f
        rtl
:       lda     #1                      ; (from black: sixteenths, two frames each)
        sta     f:E9_LV
Step:   lda     #0
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        lda     #0
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        ldx     #$003e
        longa
Copy:   lda     $f3c4,x                 ; (their own colours: LightenBattleBG)
        sta     f:E9_BG,x
        dex2
        bpl     Copy
        shorta
        lda     f:E9_LV
        inc
        pha
        dec
        dec                             ; (another than now: it is drawn)
        sta     f:E9_LV
        pla
        dec
        jsr     EffLight9::Set
        lda     f:E9_LV
        inc
        sta     f:E9_LV
        cmp     #16
        bne     Step
        lda     #0
        xba
        lda     #1
        rtl
Tbl:    lda     #0
        xba
        lda     $1802
        and     #$1f
        tax
        lda     f:DarkenBattleBGTbl,x
        rtl
Black9: .byte   $53,$54,$56,$59,$5d,0  ; Ramuh, Ifrit, the dragon, Leviathan, Bahamut
.endproc

; [ tiles to vram, 16 a frame ] (a, x: from where; y: to where, vram; $00: bytes)
; (as btlgfx's ExecTfr, which sends 4: a spell began half a second late)
.proc Tfr9
        sta     $02
        stx     $04
        sty     $06
:       lda     $efa8                   ; another one is waiting
        ora     $efb1
        beq     Send
        jsr     Wait
        bra     :-
Send:   lda     $02
        sta     $efaf
        ldx     $04
        stx     $efa9
        ldx     $06
        stx     $efab
        longa
        lda     $00
        cmp     #$0200
        bcc     :+
        lda     #$0200
:       sta     $efad
        clc
        adc     $04
        sta     $04
        lda     $efad
        lsr
        clc
        adc     $06
        sta     $06
        lda     $00
        sec
        sbc     $efad
        sta     $00
        shorta
        inc     $efa8
        jsr     Wait
        ldx     $00
        bne     Send
        lda     #0
        xba
        rts
; a frame ($00-$07 kept)
Wait:   ldx     $00
        phx
        ldx     $02
        phx
        ldx     $04
        phx
        ldx     $06
        phx
        lda     #0
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        plx
        stx     $06
        plx
        stx     $04
        plx
        stx     $02
        plx
        stx     $00
        rts
.endproc

; [ a weapon is in a hand: its colours and drawing, and its hit if Advance drew it anew ]
; ($4e the hand, $50, $51 the kinds of the two; a monster's: its kind alone; x: the
; kind x 4, kept) -> a: which drawing, $53 and $4f as the SNES's; c: Hit9Tiles is next
.a8
.i16
.proc Hit9Load
        phx
        phy
        php
        lda     f:WeaponAnimProp+3,x
        sta     $4f
        lda     f:WeaponAnimProp+2,x
        sta     $53
        lda     f:WeaponAnimProp+1,x
        sta     f:H9_GFX
        lda     #0
        xba
        lda     f:WeaponAnimProp,x
        jsl     WeapPal9
        lda     #0
        sta     f:H9_SND
        sta     f:H9_ON
        sta     f:H9_F
        sta     f:H9_ANY
        longa                           ; x: its kind x 4
        txa
        lsr2
        sta     $04                     ; the item: its kind, or the whole number of what
        shorta                          ; he holds
        lda     $04
        bne     :+
        jmp     Out
:       cmp     #$54                    ; arrows: the bow in the other hand says
        bcc     :++
        cmp     #$60
        bcs     :++
        lda     $50
        cmp     $04
        bne     :+
        lda     $51
        beq     :++
:       sta     $04
:       lda     $34c2
        ora     $f480
        bne     Item
        lda     #0
        xba
        lda     $4e                     ; (which hand has it)
        and     #$01
        tax
        lda     $50,x
        cmp     $04
        beq     :+
        txa
        eor     #$01
        tax
        lda     $50,x
        cmp     $04
        bne     Item
:       txa
        asl2
        sta     $06
        lda     #0
        xba
        lda     $48
        asl3
        ora     $06
        tax
        lda     $32dc,x
        bpl     Item
        lda     $32db,x
        sta     $04
        lda     #1
        sta     $05
Item:   longa
        lda     $04
        cmp     #$0155
        bcc     :+
Out0:   jmp     Out
:       tax
        asl2
        pha
        shorta
        lda     f:Hit9Snd,x
        sta     f:H9_SND
        plx
        lda     f:Hit9Of,x
        cmp     #$ff
        beq     :+
        sta     f:H9_GFX
:       lda     f:Hit9Of+1,x            ; the weapon's 8 colours
        cmp     #$ff
        beq     Out0
        ldy     #$ef30
        jsr     Pal
        lda     f:Hit9Of+2,x
        beq     Out0
        pha
        lda     f:Hit9Of+3,x            ; the hit's
        ldy     #$ef40
        jsr     Pal
        lda     #0
        xba
        pla
        dec
        longa
        sta     $04                     ; x 6
        asl
        clc
        adc     $04
        asl
        tax
        shorta
        lda     f:Hit9Ptrs,x
        sta     f:E9_REC
        lda     f:Hit9Ptrs+1,x
        sta     f:E9_REC+1
        lda     f:Hit9Ptrs+2,x
        sta     f:E9_REC+2
        jsr     EffRec9
        longa
        ldy     #4
        lda     [$00],y
        sta     f:E9_TIME
        lda     f:Hit9Ptrs+3,x          ; (Hit9Tiles)
        sta     f:H9_SHEET
        shorta
        lda     f:Hit9Ptrs+5,x
        sta     f:H9_SHEET+2
        lda     #0
        sta     f:E9_KIND
        sta     f:E9_UP
        lda     #$ff
        sta     f:E9_SHOWN
        sta     f:E9_PIC
        lda     #$80
        sta     f:E9_SIDE
        lda     $1813
        and     #$07
        sec
        sbc     #$04
        sta     f:E9_JX
        jsr     EffRec9
        ldy     #10
        lda     [$00],y                 ; (thrown: not before it is there)
        clc
        adc     #$5a
        sta     f:H9_ON
Out:    plp
        lda     #0
        xba
        ply
        plx
        lda     f:H9_ON                 ; (0, or $5a, $5b)
        cmp     #1
        lda     f:H9_GFX
        rtl
; 8 colours (a: which of Hit9Pal) to y
Pal:    phx
        pha
        lda     #0
        xba
        pla
        longa
        asl4
        tax
        shorta
        lda     #16
        sta     $06
:       lda     f:Hit9Pal,x
        sta     a:$0000,y
        inx
        iny
        dec     $06
        bne     :-
        plx
        rts
.endproc

; [ the hit's tiles, for $1a0 on ]
.proc Hit9Tiles
        phx
        phy
        jsr     EffRec9
        longa
        lda     [$00]
        tay
        lda     f:H9_SHEET
        tax
        shorta
        sty     $00
        lda     #0
        xba
        lda     f:H9_SHEET+2
        ldy     #$1a00
        jsr     Tfr9
        lda     #0
        xba
        ply
        plx
        rtl
.endproc

; [ the hit, at this step of the swing ] -> c: it is one of Advance's
.proc Hit9Draw
        lda     f:H9_ON
        cmp     #$5a
        beq     :+
        clc
        rtl
:       lda     $52                     ; 16 steps: 24 frames of Advance's
        beq     :+
        dec
:       and     #$0f
        sta     f:H9_F
        lsr
        clc
        adc     f:H9_F
        sta     f:H9_F
        lda     #1
        sta     f:H9_ANY
        jsr     Hit9Show
        jsr     EffPut9                 ; (in the nmi)
        xba                             ; (b = 0 on the way back: test/v3/b_clean.py)
        lda     #0
        xba
        sec
        rtl
.endproc

.proc Hit9Show
        phx
        phy
        ldy     $00
        phy
        ldy     $02
        phy
        ldy     $04
        phy
        ldy     $06
        phy
        jsr     EffRec9
        lda     #0
        xba
        lda     $49                     ; who is hit
        tax
        lda     f:HitBit9,x
        sta     f:E9_MASK
        lda     f:H9_F
        longa
        and     #$00ff
        clc
        adc     f:E9_TIME
        tay
        shorta
        lda     [$00],y
        sta     f:E9_PIC
        cmp     #$fe
        bne     :+
        lda     #0                      ; (over)
        sta     f:H9_ANY
        lda     #$ff
        sta     f:E9_PIC
:       jsr     EffShow9
        lda     #0
        xba
        ply
        sty     $06
        ply
        sty     $04
        ply
        sty     $02
        ply
        sty     $00
        ply
        plx
        rts
.endproc

; [ what was thrown is there ] -> c: it is one of Advance's
.proc Hit9Throw
        lda     f:H9_ON
        cmp     #$5b
        beq     :+
        clc
        rtl
:       inc
        sta     f:H9_ON
        lda     #0
        sta     f:H9_F
        sta     f:E9_JX
        jsr     Hit9Show
        sec
        rtl
.endproc

; [ the swing is over: what is left of the hit ]
.proc Hit9Tail
        lda     f:H9_ON
        cmp     #$5a
        bne     Out
        lda     f:H9_ANY
        beq     Out
        lda     #24
        sta     f:H9_F
:       lda     #0
        xba
        lda     #$0f
        jsl     ExecBtlGfx_ext
        jsr     Hit9Show
        lda     f:H9_F
        inc
        sta     f:H9_F
        lda     f:H9_ANY
        bne     :-
Out:    lda     #0
        sta     f:H9_ON
        xba
        rtl
.endproc

; [ a weapon's palette ] (a: the SNES's number of it)
.proc WeapPal9
        phx
        phy
        php
        longa
        and     #$003f
        tax
        shorta
        lda     f:Weap9Of,x
        cmp     #$ff
        beq     Own
        longa
        and     #$00ff
        asl4
        tax
        ldy     #0
:       lda     f:Hit9Pal,x
        sta     $ef30,y
        inx2
        iny2
        cpy     #16
        bne     :-
        bra     Out
Own:    longa
        txa
        asl4
        tax
        ldy     #0
:       lda     f:AnimPal,x
        sta     $ef30,y
        inx2
        iny2
        cpy     #16
        bne     :-
Out:    shorta
        plp
        ply
        plx
        lda     #0
        xba
        lda     #0
        rtl
.endproc

HitBit9:
        .byte   $80,$40,$20,$10,$08,$04,$02,$01

.import SumRun9: far, AnimPal: far, DarkenBattleBGTbl: far
.export EffPutN9, SumFx9, DarkN9, WeapPal9, Eff9, Hit9Tiles, Hit9Throw, Hit9Load, Hit9Draw, Hit9Tail

        .include "../build/u/eff9.asm"
.popseg
