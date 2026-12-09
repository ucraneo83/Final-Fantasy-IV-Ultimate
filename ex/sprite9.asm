; +----------------------------------------------------------------------------+
; | file: ex/sprite9.asm                                                       |
; |                                                                            |
; | description: FF4 Ultimate P4G G5: the field sprites from the GBA (4bpp)    |
; |                                                                            |
; | tools/gba_sprites.py makes build/u/sprite9.asm: MapSpritePal9 (37 x 16     |
; | colours: the party's entries 0-3 and the NPC pairs 13-30 from the GBA's   |
; | colours, the others the SNES ones) and per SNES graphic its 4bpp variants |
; | by palette entry (Sprite9Var: count, then entry, 24-bit tiles, size).     |
; | The OBJ tiles in vram are 4bpp already: the same addresses and OAM.       |
; +----------------------------------------------------------------------------+

.import NPCProp: far, PlayerPalTbl: far, GetTopCharPtr

.a8
.i16

; [ the variant of graphic a for palette entry $1c ] -> [$18], size $1b;
; carry clear: none

.proc FindVar9
        sta     $1d
        lda     #0
        xba
        lda     $1d
        longa
        sta     $18
        asl
        clc
        adc     $18                     ; graphic * 3
        tax
        lda     f:Sprite9Var,x
        sta     $18
        lda     f:Sprite9Var+1,x
        sta     $19
        shorta
        lda     [$18]                   ; variants
        beq     None
        sta     $1d
        ldy     #1
Next:   lda     [$18],y
        cmp     $1c
        beq     Got
        dec     $1d
        beq     First
        tya
        clc
        adc     #6
        tay
        bra     Next
First:  ldy     #1                      ; no variant for this entry: the first
Got:    longa
        iny
        lda     [$18],y                 ; tiles
        tax
        iny
        lda     [$18],y
        pha
        iny2
        lda     [$18],y                 ; size
        cmp     #$0400                  ; at most a slot (32 tiles)
        bcc     :+
        lda     #$0400
:       sta     $1b
        pla
        sta     $19
        stx     $18
        shorta
        sec
        rts
None:   clc
        rts
.endproc

; [ [$18] (size $1b) -> vram word address x ]

.proc TfrVar9
        lda     #$80
        sta     f:hVMAINC
        longa
        txa
        sta     f:hVMADDL
        lda     $18
        sta     f:$004302
        lda     $1b
        sta     f:$004305
        shorta
        lda     $1a
        sta     f:$004304
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     #1
        sta     f:hMDMAEN
        rts
.endproc

; ------------------------------------------------------------------------------

; [ load npc graphics ] (LoadNPCGfx): $06 graphic, $09cf its NPCProp record,
; $ae the slot. Carry clear: no variant (the vanilla 3bpp path).

.proc LoadNPC9
        php
        shorta
        longi
        pei     ($18)
        pei     ($1a)
        pei     ($1c)
        lda     #0
        xba
        lda     $06
        cmp     #$0e
        bcs     Npc
        tax                             ; a party member: its own palette
        lda     f:PlayerPalTbl,x
        bra     Ent
Npc:    ldx     $09cf
        lda     f:NPCProp+3,x
        and     #$0c
        lsr2                            ; 0-3: the map's pair 1 or 2
        pha
        cmp     #2
        lda     $0fe1
        bcs     :+
        asl4
:       lsr4                            ; the pair
        asl
        clc
        adc     #13
        sta     $1c
        pla
        and     #1
        clc
        adc     $1c
Ent:    sta     $1c
        lda     $06
        jsr     FindVar9
        bcc     Out
        lda     $ae                     ; vram $4200 + slot * $200
        asl
        clc
        adc     #$42
        xba
        lda     #0
        tax
        jsr     TfrVar9
        sec
Out:    longa
        pla
        sta     $1c
        pla
        sta     $1a
        pla
        sta     $18
        lda     #0
        shorta
        bcs     :+
        plp
        clc
        rtl
:       plp
        sec
        rtl
.endproc

; [ load player graphics ] (LoadPlayerGfx, nmi): $06 graphic

.proc LoadPlayer9
        php
        shorta
        longi
        pei     ($18)
        pei     ($1a)
        pei     ($1c)
        jsl     GetTopCharPtr
        lda     #0
        xba
        lda     $1001,x
        and     #$1f
        tax
        lda     f:PlayerPalTbl,x
        sta     $1c
        lda     $06
        jsr     FindVar9
        bcc     Out
        ldx     #$4000
        jsr     TfrVar9
        sec
Out:    longa
        pla
        sta     $1c
        pla
        sta     $1a
        pla
        sta     $18
        lda     #0
        shorta
        bcs     :+
        plp
        clc
        rtl
:       plp
        sec
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ load player sprite palettes ] (LoadPlayerPal): entries 0-3 -> OBJ 0-3

.proc LoadPlayerPal9
        php
        shorta
        longi
        ldx     #0
:       lda     f:MapSpritePal9,x
        sta     f:$7e0ddb,x
        inx
        cpx     #$0080
        bne     :-
        lda     #0
        xba
        plp
        rtl
.endproc

; [ load npc palettes ] (LoadNPCPal): a = pair, y = $00 (OBJ 4-5) or $40

.proc LoadNPCPal9
        php
        shorta
        longi
        phy
        sta     $3d
        lda     #0
        xba
        lda     $3d
        longa
        asl6                            ; pair * 64
        clc
        adc     #13*32
        tax
        shorta
        lda     #64
        sta     $3d
:       lda     f:MapSpritePal9,x
        sta     a:$0e5b,y               ; (db = 0)
        inx
        iny
        dec     $3d
        bne     :-
        ply
        lda     #0
        xba
        plp
        rtl
.endproc

.export LoadNPC9, LoadPlayer9, LoadPlayerPal9, LoadNPCPal9

.include "../build/u/sprite9.asm"
