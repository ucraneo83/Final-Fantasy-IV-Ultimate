; +----------------------------------------------------------------------------+
; | file: ex/vehicle9.asm                                                      |
; |                                                                            |
; | description: the world map's vehicles as on Advance (tools/gba_vehicle.py) |
; +----------------------------------------------------------------------------+

.segment "ex_font"

; [ over the SNES's (LoadVehicleGfx, screen off): OBJ tiles $30-$12f and
;   palettes 7 (all but three) and 5 (tank, ship or black chocobo) ]

.a8
.i16
.proc Vehicles9
        php
        shorta
        longi
        lda     #$80
        sta     f:hVMAINC
        ldx     #$4300
        ldy     #.loword(VehicleGfx9)
        longa
        lda     #$2000
        jsr     Send
        ldx     #$4200                  ; the yellow chocobo (tiles $20-$2f)
        ldy     #.loword(YellowGfx9)
        lda     #16 * 32
        jsr     Send
        lda     f:$001728               ; no ship: the Red Wings' airship in its
        and     #$00ff                  ; place (tiles $60-$77)
        bne     :+
        ldx     #$4600
        ldy     #.loword(RedWings9)
        lda     #24 * 32
        jsr     Send
:       ldx     #30
:       lda     f:VehiclePal9,x
        sta     f:$000ebb,x
        lda     f:YellowPal9,x
        sta     f:$000e5b,x
        dex
        dex
        bpl     :-
        lda     f:$001701               ; the underworld: the tanks
        and     #$00ff
        cmp     #1
        beq     Tank
        lda     f:$001728
        and     #$00ff
        beq     Choco
        ldx     #ShipPal9 - VehiclePal9
        bra     Five
Tank:   ldx     #TankPal9 - VehiclePal9
        bra     Five
Choco:  ldx     #ChocoPal9 - VehiclePal9
Five:   jsr     Pal5
        lda     #0
        plp
        rtl

; y (this bank): a bytes to vram x
.a16
Send:   sta     f:$004305
        txa
        sta     f:hVMADDL
        tya
        sta     f:$004302
        shorta
        lda     #0
        sta     f:$00420b
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     #^VehicleGfx9
        sta     f:$004304
        lda     #1
        sta     f:$00420b
        longa
        rts
.endproc

.a16
.proc Pal5                              ; palette 5: x from VehiclePal9
        ldy     #0
:       lda     f:VehiclePal9,x
        phx
        tyx
        sta     f:$000e7b,x
        plx
        inx
        inx
        iny
        iny
        cpy     #32
        bne     :-
        rts
.endproc

; [ the tanks' colours, as they are drawn in a scene ] (x, y kept)

.a8
.proc TankPal
        php
        longai
        phx
        phy
        ldx     #TankPal9 - VehiclePal9
        jsr     Pal5
        ply
        plx
        lda     #0
        plp
        rtl
.endproc

.export Vehicles9, TankPal
