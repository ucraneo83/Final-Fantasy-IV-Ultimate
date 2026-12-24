; +----------------------------------------------------------------------------+
; | file: ex/clear9.asm                                                        |
; |                                                                            |
; | description: after THE END, as on Advance (docs/w3_extras_menus_plan.md    |
; |              E1): the moon changes its colours, dust rises where the Lunar |
; |              Ruins come out, a message for each member whose door opens,   |
; |              "Save cleared game data?", the title                          |
; |                                                                            |
; | ClearedGame9 (field9.asm) starts the event "ending_clear" the first time,  |
; | "clear_text" later (tools/gba_events.py). Their specials:                  |
; |   $af the moon   $b5 everything but the texts black                        |
; |   $b0 the next message, or the question   $b1 the save page (or $b2)       |
; |   $b2 "... has not been saved. Return ...?"   $b3 the title                |
; |   $b4 the question again                                                   |
; +----------------------------------------------------------------------------+

CLR9_SLOT       = EXT9+$74d             ; the party's next place (0-4, 5: none)
CLR9_SEEN       = EXT9+$74e             ; 2: a bit per door, its message shown
CLR9_NO         = EXT9+$750             ; 1: the next yes / no box starts at NO
CLR9_KEEP       = EXT9+$751             ; 11: $1700-$1707, $172c-$172d; 1 spare
CLR9_RES        = EXT9+$75c             ; 1: the save page saved
                                        ; (menu/save9.asm marks CLR9_ANY)

; the moon's scene only
CM_PAL          = $7fad00               ; 256: the world's colours (the menus')
CM_LUT          = $7fae00               ; 3 x 64: a channel's 32 values, tinted
CM_F            = $7ff600               ; 3 words: red, green, blue, 0-31
CM_T            = $7ff606               ; 3 words: where they go
CM_LEG          = $7ff60c               ; word
CM_N            = $7ff60e               ; word: frames
CM_Q            = $7ff610               ; word
CM_R            = $7ff612               ; word
CM_SEED         = $7ff614               ; word
CM_NEXT         = $7ff616               ; frames to the next puff
CM_SLOT         = $7ff617               ; its place, 0-4
CM_K            = $7ff618               ; word
CM_AGE          = $7ff61a               ; 5: frames + 1, 0: none
CM_X            = $7ff61f               ; 5
CM_Y            = $7ff624               ; 5
CM_BOOM         = $7ff629               ; frames to the next rumble

CM_TILE         = $140                  ; the dust's OBJ tiles (28)
CM_PALOFS       = $0cdb + 2 * (128 + 16) ; and palette 1
CM_LEFT         = 98                    ; the dust's least x and y: Advance's 98,
CM_TOP          = 81                    ; 58, its map 23 lines higher
CM_DUST         = 592                   ; frames of dust, and from when the
CM_DIM          = 368                   ; screen gets darker (a step in 16)

; x, y, tile, attributes; the lower half of the big ones is the upper one,
; turned round
.macro  dust_t  dx, dy, t
        .byte   <(dx), <(dy), <(CM_TILE + t), $33
.endmacro
.macro  dust_r  dx, dy, t
        .byte   <(dx), <(dy), <(CM_TILE + t), $f3
.endmacro
.import ClearSaveMenu_ext: far
.import sprite_ram_hi: absolute

.pushseg
.segment "ex_verse"
.a8
.i16

; [ special $af: the moon ] (world map, the screen dark; it is dark again after)
;
; Advance's (script 67): each channel goes 2 of 31 in 9 frames; blue, red,
; green, yellow and purple and back, then a blue green that stays.

.proc ClearMoon9
        php
        shorta
        longi
        phx
        phy
        phb
        jsr     Silence
        lda     #$80
        sta     f:hINIDISP
        lda     #0
        sta     f:hNMITIMEN
        lda     #$80
        sta     f:hVMAINC
        longa
        lda     #$4000 + CM_TILE * 16
        sta     f:hVMADDL
        ldx     #0
:       lda     f:Dust9Gfx,x
        sta     f:hVMDATAL
        inx2
        cpx     #28 * 32
        bne     :-
        ldx     #16
:       lda     f:Dust9Pal,x
        sta     f:$7e0000+CM_PALOFS,x
        dex2
        bpl     :-
        ldx     #254
:       lda     f:$7e0cdb,x
        sta     f:CM_PAL,x
        dex2
        bpl     :-
        shorta
        lda     #$7f
        pha
        plb
        ldx     #5                      ; (words)
        longa
        lda     #31
        sta     a:.loword(CM_F)
        sta     a:.loword(CM_F)+2
        sta     a:.loword(CM_F)+4
        lda     f:$7e067a
        ora     #1
        sta     a:.loword(CM_SEED)
        stz     a:.loword(CM_LEG)
        stz     a:.loword(CM_AGE)
        stz     a:.loword(CM_AGE)+2
        stz     a:.loword(CM_AGE)+4     ; (CM_X too)
        shorta
        jsr     Hide
        lda     #$81
        sta     f:hNMITIMEN
        jsr     Frame
        lda     #$0f
        sta     f:hINIDISP
        jsr     Frame                   ; (the first step after 10)
Leg:    longa
        ldx     a:.loword(CM_LEG)
        lda     f:Legs,x
        and     #$00ff
        sta     a:.loword(CM_T)
        lda     f:Legs+1,x
        and     #$00ff
        sta     a:.loword(CM_T)+2
        lda     f:Legs+2,x
        and     #$00ff
        sta     a:.loword(CM_T)+4
        inx3
        stx     a:.loword(CM_LEG)
        shorta
Step:   ldx     #9
        jsr     Frames
        jsr     Move
        php
        jsr     Tint
        plp
        bcs     Step
        ldx     a:.loword(CM_LEG)
        cpx     #LegsEnd - Legs
        bne     Leg
        ldx     #48
        jsr     Frames
        lda     #1
        sta     a:.loword(CM_NEXT)
        sta     a:.loword(CM_BOOM)
        lda     #0
        sta     a:.loword(CM_SLOT)
        ldx     #0
Dust:   stx     a:.loword(CM_N)
        dec     a:.loword(CM_BOOM)      ; the rumble (Advance's is the same, and
        bne     :+                      ; goes on; the SNES's is 128 frames long)
        lda     #116
        sta     a:.loword(CM_BOOM)
        lda     #$13
        jsr     Sound
:
        jsr     Puffs
        jsr     Frame
        ldx     a:.loword(CM_N)
        inx
        cpx     #CM_DIM
        bcc     Dust
        longa
        txa
        sec
        sbc     #CM_DIM
        bit     #15
        bne     :+
        lsr4
        sta     a:.loword(CM_K)
        lda     #14
        sec
        sbc     a:.loword(CM_K)
        shorta
        sta     f:hINIDISP
:       shorta
        cpx     #CM_DUST + 1
        bcc     Dust
        jsr     Hide
        jsr     Frame
        lda     #0                      ; dark for the next map
        sta     f:$7e0680
        plb
        ply
        plx
        plp
        rtl

; a sound effect
Sound:  phb
        pha
        lda     #0
        pha
        plb
        pla
        sta     a:$1e01
        lda     #$80
        sta     a:$1e02
        lda     #$ff
        sta     a:$1e03
        lda     #$02
        sta     a:$1e00
        jsl     ExecSound_ext
        plb
        rts

; no song from here to the title
Silence:
        phb
        lda     #0
        pha
        plb
        lda     #$86                    ; (field.asm FadeOutSongFast)
        sta     a:$1e00
        jsl     ExecSound_ext
        plb
        rts

; x frames
Frames: phx
        jsr     Frame
        plx
        dex
        bne     Frames
        rts

; one (field.asm WaitVblankShort)
Frame:  phb
        lda     #0
        pha
        plb
        lda     #1
        sta     $7e
:       lda     $7e
        bne     :-
        jsl     _15c23d
        inc     $7d
        plb
        rts

; no sprites
Hide:   longa
        ldx     #$0200-4
        lda     #$f000
:       sta     f:$7e0000+sprite_ram,x
        dex4
        bpl     :-
        ldx     #$1e
        lda     #0
:       sta     f:$7e0000+sprite_ram_hi,x
        dex2
        bpl     :-
        shorta
        rts

; the channels one step on; carry set: not all are there
Move:   longa
        stz     a:.loword(CM_K)
        ldx     #4
@c:     lda     a:.loword(CM_F),x
        cmp     a:.loword(CM_T),x
        beq     @n
        bcs     @down
        inc2
        cmp     a:.loword(CM_T),x
        bcc     @s
        bra     @end
@down:  dec
        beq     @end                    ; (1 -> 0)
        dec
        cmp     a:.loword(CM_T),x
        beq     @end
        bcs     @s
@end:   lda     a:.loword(CM_T),x
@s:     sta     a:.loword(CM_F),x
        cmp     a:.loword(CM_T),x
        beq     @n
        inc     a:.loword(CM_K)
@n:     dex2
        bpl     @c
        lda     #0
        cmp     a:.loword(CM_K)         ; carry set: 0 >= CM_K
        shorta
        bcs     :+
        sec
        rts
:       clc
        rts

; the world's colours with CM_F
Tint:   longa
        ldx     #0                      ; each channel's 32 values: n * F / 31
@ch:    lda     a:.loword(CM_F),x
        sta     a:.loword(CM_K)
        txa
        asl5
        tay                             ; its table, 64 bytes
        lda     f:Unit,x
        phx
        tax                             ; (x: one more of this channel)
        stz     a:.loword(CM_Q)
        stz     a:.loword(CM_R)
@v:     lda     a:.loword(CM_Q)
        sta     a:.loword(CM_LUT),y
        lda     a:.loword(CM_R)
        clc
        adc     a:.loword(CM_K)
        cmp     #31
        bcc     :+
        sbc     #31
        sta     a:.loword(CM_R)
        txa
        clc
        adc     a:.loword(CM_Q)
        sta     a:.loword(CM_Q)
        bra     :++
:       sta     a:.loword(CM_R)
:       iny2
        tya
        and     #$003f
        bne     @v
        plx
        inx2
        cpx     #6
        bne     @ch
        ldx     #254
@p:     lda     a:.loword(CM_PAL),x
        and     #$001f
        asl
        tay
        lda     a:.loword(CM_LUT),y
        sta     a:.loword(CM_Q)
        lda     a:.loword(CM_PAL),x
        lsr4
        and     #$003e
        tay
        lda     a:.loword(CM_LUT)+64,y
        ora     a:.loword(CM_Q)
        sta     a:.loword(CM_Q)
        lda     a:.loword(CM_PAL),x
        xba
        lsr
        and     #$003e
        tay
        lda     a:.loword(CM_LUT)+128,y
        ora     a:.loword(CM_Q)
        sta     f:$7e0cdb,x
        dex2
        bpl     @p
        shorta
        rts

; the dust: a puff each 8 frames, 40 frames each, at places by chance
Puffs:  dec     a:.loword(CM_NEXT)
        bne     @draw
        lda     #8
        sta     a:.loword(CM_NEXT)
        longa
        lda     a:.loword(CM_SEED)
        asl2
        clc
        adc     a:.loword(CM_SEED)
        adc     #$3619
        sta     a:.loword(CM_SEED)
        shorta
        lda     #0
        xba
        lda     a:.loword(CM_SLOT)
        tax
        inc
        cmp     #5
        bcc     :+
        lda     #0
:       sta     a:.loword(CM_SLOT)
        lda     #1
        sta     a:.loword(CM_AGE),x
        lda     a:.loword(CM_SEED)+1
        and     #$07
        asl2
        clc
        adc     #CM_LEFT
        sta     a:.loword(CM_X),x
        lda     a:.loword(CM_SEED)+1
        lsr
        and     #$1c
        clc
        adc     #CM_TOP
        sta     a:.loword(CM_Y),x
@draw:  jsr     Hide
        ldy     #0                      ; its place in the sprites
        ldx     #0
@puff:  lda     a:.loword(CM_AGE),x
        beq     @next
        dec                             ; (0-39)
        pha
        inc2
        cmp     #41
        bcc     :+
        lda     #0
:       sta     a:.loword(CM_AGE),x
        lda     a:.loword(CM_X),x
        sta     a:.loword(CM_Q)
        lda     a:.loword(CM_Y),x
        sta     a:.loword(CM_R)
        pla
        phx
        ldx     #0                      ; the picture: ten frames each
:       cmp     #10
        bcc     :+
        sbc     #10
        inx2
        bra     :-
:       longa
        lda     f:DustPics,x
        tax
        shorta
@part:  lda     f:DustPics,x
        cmp     #$80
        beq     @done
        clc
        adc     a:.loword(CM_Q)
        phx
        tyx
        sta     f:$7e0000+sprite_ram,x
        plx
        lda     f:DustPics+1,x
        clc
        adc     a:.loword(CM_R)
        phx
        tyx
        sta     f:$7e0001+sprite_ram,x
        plx
        lda     f:DustPics+2,x
        phx
        tyx
        sta     f:$7e0002+sprite_ram,x
        plx
        lda     f:DustPics+3,x
        phx
        tyx
        sta     f:$7e0003+sprite_ram,x
        plx
        inx4
        iny4
        bra     @part
@done:  plx
@next:  inx
        cpx     #5
        bne     @puff
        rts

Unit:   .word   1, 1 << 5, 1 << 10

Legs:   .byte   6,16,25, 31,31,31, 31,0,0, 31,31,31, 0,23,0, 31,31,31
        .byte   31,31,0, 31,31,31, 18,0,18, 31,31,31, 12,29,29
LegsEnd:

DustPics:
        .word   @p0 - DustPics, @p1 - DustPics, @p2 - DustPics, @p3 - DustPics
@p0:    dust_t  0, 0, 0
        dust_t  8, 0, 1
        dust_t  0, 8, 16
        dust_t  8, 8, 17
        .byte   $80
@p1:    dust_t  0, 0, 2
        dust_t  8, 0, 3
        dust_t  0, 8, 18
        dust_t  8, 8, 19
        .byte   $80
@p2:    dust_t  0, -8, 5
        dust_t  8, -8, 6
        dust_t  -8, 0, 20
        dust_t  0, 0, 21
        dust_t  8, 0, 22
        dust_t  16, 0, 23
        dust_r  -8, 8, 23
        dust_r  0, 8, 22
        dust_r  8, 8, 21
        dust_r  16, 8, 20
        dust_r  0, 16, 6
        dust_r  8, 16, 5
        .byte   $80
@p3:
.repeat 4, i
        dust_t  8 * i - 8, -8, 8 + i
        dust_t  8 * i - 8, 0, 24 + i
        dust_r  8 * i - 8, 8, 27 - i
        dust_r  8 * i - 8, 16, 11 - i
.endrepeat
        .byte   $80
.endproc

; ------------------------------------------------------------------------------

; [ special $b5: all black but the dialogue's window (Advance shows no map) ]

.proc ClearBlack9
        php
        shorta
        longi
        jsr     ClearMoon9::Silence
        longa
        phx
        lda     #0
        ldx     #$01f6
:       sta     f:$7e0ce3,x             ; from colour 4 on
        dex2
        bpl     :-
        sta     f:$7e0cdb               ; and the backdrop
        plx
        plp
        rtl
.endproc

; [ special $b0: the message for the next member whose door opens, else the
;   question ] (Palom and Porom have one door)

.proc ClearSeal9
        php
        shorta
        longi
        phx
        phy
Next:   lda     f:CLR9_SLOT
        cmp     #5
        bcs     Ask
        inc
        sta     f:CLR9_SLOT
        dec
        longa
        and     #$00ff
        xba
        lsr2                            ; $40 each
        tax
        lda     f:$7e1000,x
        and     #$001f
        tax
        lda     f:SealOf9,x
        and     #$00ff
        cmp     #$00ff
        beq     Skip
        asl
        tax
        lda     f:Bits,x
        and     f:CLR9_SEEN
        bne     Skip
        lda     f:CLR9_SEEN
        ora     f:Bits,x
        sta     f:CLR9_SEEN
        lda     f:Events,x
        bra     Start
Skip:   shorta
        bra     Next
Ask:    longa
        lda     #EV9_CLEAR_ASK
Start:  shorta                          ; (b:a kept)
        jsl     EvtStart9
        ply
        plx
        plp
        rtl

Bits:   .word   1, 2, 4, 8, $10, $20, $40, $80, $100
Events: .word   EV9_CLEAR_SEAL0, EV9_CLEAR_SEAL1, EV9_CLEAR_SEAL2, EV9_CLEAR_SEAL3
        .word   EV9_CLEAR_SEAL4, EV9_CLEAR_SEAL5, EV9_CLEAR_SEAL6, EV9_CLEAR_SEAL7
        .word   EV9_CLEAR_SEAL8
.endproc

; character id -> door (GBA text 4324 + n): 0 Cecil, 1 Kain, 2 Rosa, 3 Rydia,
; 4 Edge, 5 Cid, 6 Yang, 7 the twins, 8 Edward
SealOf9:
        .byte   $ff, 0, 1, 3, $ff, 8, 2, 6, 7, 7, $ff, 0, $ff, $ff, 5, $ff
        .byte   2, 3, 4, $ff, 1, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff, $ff

; [ special $b2 / $b4: the second question (at NO), the first one again ]

ClearAsk2_9:
        lda     #1
        sta     f:CLR9_NO
        lda     #>EV9_CLEAR_ASK2
        xba
        lda     #<EV9_CLEAR_ASK2
        jml     EvtStart9
ClearAsk9:
        lda     #>EV9_CLEAR_ASK
        xba
        lda     #<EV9_CLEAR_ASK
        jml     EvtStart9

; [ a yes / no box opens (field/window.asm) ] -> carry set: it starts at NO

.a8
YesNo9: lda     f:CLR9_NO
        cmp     #1
        lda     #0
        sta     f:CLR9_NO
        rtl

; its hand (in the vblank)
YesNoAtNo9:
        inc     $8c
        ldx     #$28c4
        stx     hVMADDL
        lda     #$ff
        sta     hVMDATAL
        lda     #$20
        sta     hVMDATAH
        ldx     #$2904
        stx     hVMADDL
        lda     #$14
        sta     hVMDATAL
        lda     #$20
        sta     hVMDATAH
        rtl

; [ special $b1: the save page ] -> carry set: saved
;
; The save is, as Advance's, on foot before the Crystal Palace.

.proc ClearSave9
        phx
        phy
        ldx     #7
:       lda     f:$7e1700,x
        sta     f:CLR9_KEEP,x
        dex
        bpl     :-
        longa
        lda     f:$7e172c
        sta     f:CLR9_KEEP+8
        lda     #0
        sta     f:$7e172c               ; (no maps to go back to)
        shorta
        lda     #2
        sta     f:$7e1700               ; the moon
        sta     f:$7e1705               ; looking down
        lda     #0
        sta     f:$7e1704               ; on foot
        lda     #28
        sta     f:$7e1706
        lda     #26
        sta     f:$7e1707
        lda     f:$7e1727               ; the Lunar Whale is on the moon (it
        cmp     #2                      ; took them there), by the palace
        bne     :+
        lda     f:$7e1724
        bne     @whale
:       lda     #1
        sta     f:$7e1724
        lda     #19
        sta     f:$7e1725
        lda     #39
        sta     f:$7e1726
        lda     #2
        sta     f:$7e1727
@whale: lda     #0
        sta     f:CLR9_RES
        jsl     ClearSaveMenu_ext
        ldx     #7
:       lda     f:CLR9_KEEP,x
        sta     f:$7e1700,x
        dex
        bpl     :-
        longa
        lda     f:CLR9_KEEP+8
        sta     f:$7e172c
        shorta
        ply
        plx
        lda     f:CLR9_RES
        bne     :+
        jsl     ClearAsk2_9
        clc
        rtl
:       sec
        rtl
.endproc

.popseg
.export ClearSave9, YesNo9, YesNoAtNo9
