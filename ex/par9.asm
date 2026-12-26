; +----------------------------------------------------------------------------+
; | file: ex/par9.asm                                                          |
; |                                                                            |
; | description: FF4 Ultimate: BG2's scroll on a map with the GBA's layer A    |
; |                                                                            |
; | Most maps: BG1's (the two layers are one picture; it streams, Bg2Stream9). |
; | GBA map flags bit 5 (18 of the SNES's maps scroll BG2 so too, MapProp +9   |
; | = $46): layer A is far below and moves at half the speed. Its 32 x 32      |
; | cells are the GBA's own; the converter gives where the SNES's cell 0, 0 is |
; | on them (ox, oy), so that                                                  |
; |   x = (bg1 + 16 ox) / 2,  y = (bg1 + 16 oy) / 2 - 20                       |
; | shows beside the party what Advance shows (its party stands 40 lines       |
; | higher on the screen: half of that).                                       |
; +----------------------------------------------------------------------------+

PAR9X           = $7f9ff1               ; ox (signed); with PAR9 0: the metatile BG2
                                        ; is outside the map (Bg2Big: a room's sky)
PAR9            = $7f9ff2               ; $40 + oy; 0: BG2 scrolls with BG1

.pushseg
.segment "ex_portail"

; [ G2 layers apart ] (UpdateBG2Scroll, nmi) -> carry set on such a map
; (RepExt9 +13: its BG2 layout), BG2's scroll ($5e, $60) from BG1's ($5a,
; $5c); carry clear elsewhere

.a8
.i16
.proc Bg2Split9
        lda     f:F9_GFX
        beq     No
        lda     f:$7059e8               ; (V_FOG: it stands still, vm9.asm)
        beq     :+
        ldx     #0
        stx     $5e
        stx     $60
        sec
        rtl
:
        lda     f:B2PTR
        ora     f:B2PTR+1
        ora     f:B2PTR+2
        beq     No
        lda     f:PAR9
        bne     Far
        longa
        lda     $5a
        sta     $5e
        lda     $5c
        sta     $60
Out:    lda     #0                      ; b = 0 for the caller
        shorta
        sec
        rtl
.a8
No:     clc
        rtl
Far:    longa
        lda     f:PAR9X
        and     #$00ff
        eor     #$0080                  ; sign
        sec
        sbc     #$0080
        asl4
        clc
        adc     $5a
        and     #$07ff
        lsr
        sta     $5e
        lda     f:PAR9
        and     #$00ff
        sec
        sbc     #$0040
        asl4
        clc
        adc     $5c
        and     #$07ff
        lsr
        sec
        sbc     #20
        sta     $60
        bra     Out
.endproc

; ------------------------------------------------------------------------------

; [ the sky's speed ] (UpdateBG2Scroll, continuous scroll) -> carry set on a
; map with a G2 background (RepExt9 +26): Z set when it moves this frame,
; 3 frames of 8 (0.375 px a frame, as Advance's sky; vanilla: 0.5 px, every
; other frame); carry clear elsewhere (vanilla's rate)

.a8
.proc SkyStep9
        lda     f:F9_GFX
        beq     Van
        jsl     SkyAt9
        beq     Van
        lda     f:SKY9_TALL             ; the underworld from above: its left and
        beq     :+                      ; right sides do not meet: 15 of its 16
        longa                           ; columns, the seam off the screen
        lda     #0                      ; (scrolled with the map until 2026-12-23)
        sec
        sbc     $5a
        sta     $66
        lda     #0                      ; (b = 0 for the caller's tay)
        shorta
:       lda     $7a                     ; frames 0, 3 and 5 of 8
        and     #7
        beq     Move
        cmp     #3
        beq     Move
        cmp     #5
        beq     Move
        lda     #1
        sec
        rtl
Move:   lda     #0
        sec
        rtl
Van:    clc
        rtl
.endproc

.export SkyStep9

.popseg

.export Bg2Split9
