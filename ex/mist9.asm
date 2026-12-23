; +----------------------------------------------------------------------------+
; | file: ex/mist9.asm                                                         |
; |                                                                            |
; | description: FF4 Ultimate: the mist of Mist's cave                         |
; |                                                                            |
; | Map $06C is one of the SNES's colour addition maps (MapProp +9 bit 0):    |
; | BG2 was a sheet of grey over it. Drawn with the GBA's map it has no BG2;   |
; | Advance blends the whole picture half and half with a grey (measured:     |
; | c * 0.5 + 65 of 255). Here: half addition of the fixed colour (16) on BG1, |
; | BG2 and the backdrop inside the 240 visible columns; the characters'      |
; | palettes are blended once as they load (Tint9), so a speaker's portrait   |
; | and the windows (BG3) stay clear.                                         |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_portail"
.a8
.i16

; [ z set: a map with mist ] (db = 0 or $7e)

.proc IsMist9
        lda     f:$001700
        cmp     #3
        bne     Out
        lda     f:$001701
        bne     Out
        lda     f:$001702
        cmp     #$6c
Out:    rts
.endproc

; [ colour addition of a map with it ] (in place of $02 -> $2130, $43 -> $2131)

.proc Blend9
        jsr     IsMist9
        beq     Mist
        lda     #$a2                    ; (black in the masked margin)
        sta     f:hCGSWSEL
        lda     #$43
        sta     f:hCGADSUB
        rtl
Mist:   lda     #$a0                    ; the fixed colour, not in the colour
        sta     f:hCGSWSEL              ; window; there black
        lda     #$63                    ; half; backdrop, bg1, bg2
        sta     f:hCGADSUB
        lda     #$f0
        sta     f:hCOLDATA
        lda     #$33                    ; colour window: outside x 0-239 (window
        sta     f:hWOBJSEL              ; 2 is a portrait's columns)
        lda     #$05                    ; the backdrop: the cave's dark red, as
        sta     f:$7e0cdb               ; round its walls (Advance's map goes on)
        lda     #$00
        sta     f:$7e0cdc
        rtl
.endproc

; [ no mist: InitHWRegs' values again ] (each map loads, a battle starts)
; The original never changes these two, and its tints (event command $f9, the
; colour addition maps) count on them: until 2026-12-22 Mist, entered from
; the cave, was washed out and burnt nearly black.

.proc Clear9
        php
        shorta
        pha
        lda     #$e0
        sta     f:hCOLDATA
        lda     #$33
        sta     f:hWOBJSEL
        lda     #$a0                    ; black in the masked margin (x 240-
        sta     f:hCGSWSEL              ; 255: a grey strip there with each
        pla                             ; flash until 2026-12-23)
        plp
        rtl
.endproc

; [ InitHWRegs, which resets some of it ] (a menu closes)

.proc InitHWMist9
        jsl     InitHWRegs
        lda     f:$001700
        cmp     #3
        bne     :+
        lda     f:$000fe4               ; a colour addition map (MapProp +9)
        lsr
        bcc     :+
        jsl     Blend9
:       lda     #0                      ; (b = 0 for the caller)
        rtl
.endproc

; [ y colours of the palettes' copy from $7e0cdb + x: half, plus 8 ]

.proc Tint9
        jsr     IsMist9
        bne     Out
        longa
:       lda     f:$7e0cdb,x
        lsr
        and     #$3def
        clc
        adc     #$2108
        sta     f:$7e0cdb,x
        inx2
        dey
        bne     :-
        shorta
Out:    rtl
.endproc

.popseg

.import InitHWRegs: far
.export Blend9, InitHWMist9, Tint9, Clear9
