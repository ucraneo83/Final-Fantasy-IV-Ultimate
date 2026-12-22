; +----------------------------------------------------------------------------+
; | file: ex/world9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate P4G G3: the world maps drawn from the GBA        |
; |                                                                            |
; | tools/gba_world.py makes build/u/world9.asm: per world (overworld,        |
; | underground, moon) 256 mode 7 tiles of 64 bytes (8bpp, row-major), up to  |
; | 255 metatiles (4 planes of 256 tile ids at $7f4800: TL, TR, BL, BR), their |
; | properties (256 x 2), 128 colours, and the tilemap rebuilt from the GBA's  |
; | cells (a metatile per GBA picture and SNES properties). Triggers, events  |
; | and encounters are unchanged.                                             |
; +----------------------------------------------------------------------------+

.import ModOverworldTilemap

.a8
.i16

; [ transfer world map graphics to vram ] (replaces TfrWorldGfx)

; $1700: world (0 overworld, 1 underground, 2 moon). The tiles go to the
; high bytes of vram $0000-$3fff (mode 7 character data).

.proc TfrWorldGfx9
        jsl     Clear9                  ; (mist9.asm: no mist)
        php
        shorta
        longi
        lda     #$80                    ; increment after the high byte
        sta     f:hVMAINC
        ldx     #0
        stx     hVMADDL
        lda     #0
        sta     f:hMDMAEN
        sta     f:$004300               ; one register, a-bus increment
        lda     #<hVMDATAH
        sta     f:$004301
        lda     #0                      ; b = 0: tax moves 16 bits
        xba
        lda     f:$001700
        asl
        clc
        adc     f:$001700               ; world * 3
        tax
        longa
        lda     f:WorldGfx9Ptrs,x
        sta     f:$004302
        shorta
        lda     f:WorldGfx9Ptrs+2,x
        sta     f:$004304
        ldx     #$4000
        stx     $4305
        lda     #1
        sta     f:hMDMAEN
        lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl
.endproc

WorldGfx9Ptrs:
        .faraddr WorldGfx9_0, WorldGfx9_1, WorldGfx9_2

; ------------------------------------------------------------------------------

; [ decode a row of the world tilemap ] (replaces Decode*Tilemap)

; $3d: row * 2, $40: buffer position (row & $3f) * $100. Rows: ids, or
; $ff, count - 1, id. The moon's rows are 64 wide, repeated 4 times.

.proc DecodeWorldRow9
        php
        shorta
        longi
        pei     ($18)
        pei     ($1a)
        pei     ($1c)
        lda     #0                      ; b = 0: tax moves 16 bits
        xba
        lda     f:$001700
        asl
        clc
        adc     f:$001700
        tax
        longa
        lda     f:WorldRows9Ptrs,x      ; this world's row table
        sta     $18
        lda     f:WorldRows9Ptrs+1,x
        sta     $19
        lda     $3d                     ; row * 3
        lsr
        clc
        adc     $3d
        tay
        lda     [$18],y                 ; the row
        tax
        iny
        lda     [$18],y
        sta     $19
        stx     $18
        shorta
        lda     f:$001700
        sta     $1d                     ; 2: the moon
        ldy     #0
        ldx     $40
Next:   lda     [$18],y
        iny
        cmp     #$ff
        bne     Lit
        lda     [$18],y                 ; run: count - 1, id
        iny
        sta     $1c
        lda     [$18],y
        iny
        sta     $1b
Run:    lda     $1b
        jsr     Put
        bcs     Done
        dec     $1c
        lda     $1c
        cmp     #$ff
        bne     Run
        bra     Next
Lit:    jsr     Put
        bcc     Next
Done:   longa
        pla
        sta     $1c
        pla
        sta     $1a
        pla
        sta     $18
        lda     #0                      ; b = 0: the caller does tax with a8
        plp
        rtl
.a8

; a: id -> the buffer at x; carry set: the row is full
Put:    pha
        lda     $1d
        cmp     #2
        pla
        bcs     Moon
        sta     f:$7f5c71,x
        inx
        txa                             ; full when x low byte wraps to 0
        bra     Full
Moon:   sta     f:$7f5c71,x
        sta     f:$7f5cb1,x
        sta     f:$7f5cf1,x
        sta     f:$7f5d31,x
        inx
        txa
        and     #$3f                    ; 64 written
Full:   beq     :+
        clc
        rts
:       sec
        rts
.endproc

WorldRows9Ptrs:
        .faraddr WorldRows9_0, WorldRows9_1, WorldRows9_2

; ------------------------------------------------------------------------------

; [ overworld changes of events ] (wraps ModOverworldTilemap)

; The vanilla routine writes SNES metatile ids in x 96-127 of the row just
; decoded ($93): those cells are set to $ff first, then each cell it wrote
; gets its new id (WorldXlat9_0) and the others their decoded id back.

WMOD_TMP        = $7f9fc0               ; 32 bytes + 2 (was $7f9c40: inside
                                        ; the row buffer's slot 63, x 207-
                                        ; 238: world rows 63, 127, 191 and
                                        ; 255 lost cells, a band of sea
                                        ; across the opening's flight)

.proc ModOverworld9
        php
        shorta
        longi
        lda     $93
        and     #$3f
        xba
        lda     #96
        tax                             ; row * $100 + 96
        ldy     #0
:       lda     f:$7f5c71,x
        phx
        tyx
        sta     f:WMOD_TMP,x
        plx
        lda     #$ff
        sta     f:$7f5c71,x
        inx
        iny
        cpy     #32
        bne     :-
        jsl     ModOverworldTilemap
        lda     $93
        and     #$3f
        xba
        lda     #96
        tax
        ldy     #0
Cell:   lda     f:$7f5c71,x
        cmp     #$ff
        bne     Xlat
        phx
        tyx
        lda     f:WMOD_TMP,x
        plx
        bra     Put
Xlat:   phx                             ; this row in WorldMod9_0?
        pha
        phy
        ldx     #0
Row:    lda     f:WorldMod9_0,x
        cmp     #$ff
        beq     ById
        cmp     $93
        beq     ByPos
        longa
        txa
        clc
        adc     #33
        tax
        shorta
        bra     Row
ByPos:  longa
        tya
        sta     f:WMOD_TMP+32
        txa
        clc
        adc     f:WMOD_TMP+32           ; + x - 96
        tax
        shorta
        lda     f:WorldMod9_0+1,x
        cmp     #$ff
        bne     Got
ById:   ply                             ; by SNES id: WorldXlat9_0
        pla
        and     #$7f
        longa
        and     #$00ff
        tax
        shorta
        lda     f:WorldXlat9_0,x
        plx
        bra     Put
Got:    ply
        xba                             ; drop the SNES id (1 byte), keep a
        pla
        xba
        plx
        bra     Put
.a8
Put:    sta     f:$7f5c71,x
        inx
        iny
        cpy     #32
        bne     Cell
        lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ the Tower of Babil's flash colour, not flashing ] (UpdateBabilPal; a8,
;   i16, x = its palette offset: $1E overworld, $7E underground)

; Vanilla clears that entry; on the GBA's worlds it is one of their own
; colours (underground 63: a few pixels), so it gets it back.

.a8
.i16
.proc BabilPal9
        lda     $1700
        bne     :+
        lda     f:WorldPal9_0,x
        sta     $0cdb,x
        lda     f:WorldPal9_0+1,x
        sta     $0cdc,x
        rtl
:       lda     f:WorldPal9_1,x
        sta     $0cdb,x
        lda     f:WorldPal9_1+1,x
        sta     $0cdc,x
        rtl
.endproc

.export TfrWorldGfx9, WorldPal9_0, WorldPal9_1, WorldPal9_2, BabilPal9
.export WorldTileset9_0, WorldTileset9_1, WorldTileset9_2
.export WorldProp9_0, WorldProp9_1, WorldProp9_2, DecodeWorldRow9, ModOverworld9

.include "../build/u/world9.asm"
