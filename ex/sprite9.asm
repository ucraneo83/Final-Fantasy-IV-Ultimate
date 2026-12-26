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
.import NPCSpriteTbl: far, NpcPoseTbl9: far

NPC6_MASK       = $7f9fe2               ; 4 bytes: npc slots holding the
                                        ; GBA's 2nd walking frames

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
        iny                             ; the next record (6 bytes; not tya/
        iny                             ; adc/tay: with i16, tay also took
        iny                             ; the accumulator's hidden high byte,
        iny                             ; so only the first variant was ever
        iny                             ; found, 2026-12-18)
        iny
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
        sta     f:VAR_SIZE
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
        jsr     SlotBit                 ; none yet for this slot
        eor     #$ff
        pha
        and     f:NPC6_MASK,x
        sta     f:NPC6_MASK,x
        pla
        and     f:STEP_MASK,x
        sta     f:STEP_MASK,x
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
        jsr     NpcRec9                 ; this map's own NPC palettes:
        bcc     Shared                  ; the slot's variant key
        pla
        longa
        and     #$0003
        stx     $1a
        clc
        adc     $1a
        tax
        shorta
        lda     f:NpcSet9,x
        bra     Ent
Shared: pla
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
        lda     $ae
        jsl     StepSet
        lda     $06                     ; an npc graphic with the 2nd
        cmp     #$0e                    ; walking frames (over 16 tiles)
        bcc     :+
        lda     $1c                     ; (size $1b-$1c: > $0200)
        cmp     #$02
        bcc     :+
        bne     Six
        lda     $1b
        beq     :+
Six:    jsr     SlotBit
        ora     f:NPC6_MASK,x
        sta     f:NPC6_MASK,x
:       sec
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

; [ slot $ae's bit ] -> a bit, x its byte in NPC6_MASK (a8 i16)

.proc SlotBit
        lda     #0
        xba
        lda     $ae
        and     #7
        tax
        lda     f:Bits,x
        pha
        lda     $ae
        lsr3
        and     #3
        tax
        pla
        rts
Bits:   .byte   $01,$02,$04,$08,$10,$20,$40,$80
.endproc

; [ an npc's pose ] (DrawNPCs: in place of ldx $3d / lda #4): x = $3d, or
; for an npc whose slot holds the GBA's 2nd walking frames, the walk's 2nd
; step facing up ($10) or down ($50) -> NpcPoseTbl9 (the SNES mirrors the
; 1st frame's legs there); a = 4 (a8 i16)

.proc NpcPose9
        jsr     SlotBit
        and     f:STEP_MASK,x
        beq     Six
        lda     $ae
        ldx     $3d
        jsl     StepPoseF
        lda     #$04
        rtl
Six:    ldx     $3d
        cpx     #$0010
        beq     :+
        cpx     #$0050
        bne     Out
:       jsr     SlotBit
        and     f:NPC6_MASK,x
        beq     Keep
        ldx     #.loword(NpcPoseTbl9 - NPCSpriteTbl)
        lda     $3d
        cmp     #$50
        bne     Out
        ldx     #.loword(NpcPoseTbl9 - NPCSpriteTbl + 16)
        bra     Out
Keep:   ldx     $3d
Out:    lda     #$04
        rtl
.endproc

; ------------------------------------------------------------------------------

; The party's characters (as npcs and as the leader; also graphic $10, the
; toads and minis) fill a slot's 32 tiles with their 8 SNES frames. Their GBA
; second steps down and up (frames 1 and 3; the SNES mirrors the legs of the
; first ones: Rosa's hair, that hangs that low, jumped from side to side)
; come after them in the variant (+$400, +$480) and take the place of frame 0
; (tiles 0-3) or 2 (tiles 4-7) in vram while they are shown: StepWant notes a
; change, StepNmi9 sends it before the sprites that need it.

STEP_PLAYER     = 15                    ; the leader's slot here
STEP_MASK       = $7f9fe6               ; 4 bytes: slots with such frames
STEP_QH         = $7f9fea               ; the queue: first entry, next free
STEP_QT         = $7f9feb
STEP_PTR        = $7fb240               ; 16 x 4: the tiles; bit 0 / 1: the
                                        ;   2nd step is in front's / back's
STEP_Q          = $7fb280               ; 16: slot | $10 back | $20 2nd step
VAR_SIZE        = $7fb290               ; word: FindVar9's, not clipped

.pushseg
.segment "ex_portail"
.a8
.i16

; [ slot a was just loaded from [$18] ]

.proc StepSet
        pha
        lda     f:VAR_SIZE+1
        cmp     #$05
        pla
        bcs     :+
        cmp     #STEP_PLAYER            ; (npc: its bit is clear already)
        bne     Out
        lda     f:STEP_MASK+1
        and     #$7f
        sta     f:STEP_MASK+1
Out:    rtl
:       pha                             ; what waits for this slot is void
        ldx     #15
Void:   lda     f:STEP_Q,x
        and     #$0f
        cmp     1,s
        bne     :+
        lda     #$ff
        sta     f:STEP_Q,x
:       dex
        bpl     Void
        lda     #0
        xba
        lda     1,s
        asl
        asl
        tax
        lda     $18
        sta     f:STEP_PTR,x
        lda     $19
        sta     f:STEP_PTR+1,x
        lda     $1a
        sta     f:STEP_PTR+2,x
        lda     #0
        sta     f:STEP_PTR+3,x
        pla
        pha
        lsr3
        tax
        pla
        phx
        and     #7
        tax
        lda     f:SlotBit::Bits,x
        plx
        ora     f:STEP_MASK,x
        sta     f:STEP_MASK,x
        rtl
.endproc

; [ slot a in pose x (NPCSpriteTbl's rows of 16) ] -> x: the row to draw

.proc StepPose
        cpx     #21 * 16
        bcs     Out
        phx
        pha
        longa
        txa
        lsr4
        tax
        shorta
        lda     f:Rows,x
        bmi     Pop
        ora     1,s
        jsr     StepWant
        and     #$20
        beq     Pop
        pla
        longa                           ; the 2nd step: drawn as the first
        pla
        sec
        sbc     #16
        tax
        lda     #0
        shorta
        rts
Pop:    pla
        plx
Out:    rts
; per row: the frame it shows ($80: neither front nor back)
Rows:   .byte   $10,$30,$80,$80,$00,$20,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80
        .byte   $00,$10,$80,$80,$00
.endproc

StepPoseF:
        jsr     StepPose
        rtl

; [ a = slot | $10 back | $20 2nd step: have it in vram ] (a kept, b = 0)

.proc StepWant
        pha
        and     #$0f
        asl
        asl
        longa
        and     #$00ff
        tax
        shorta
        lda     1,s
        and     #$10
        beq     :+
        lda     #1
:       inc                             ; bit 0 front, 1 back
        pha
        and     f:STEP_PTR+3,x
        beq     :+
        lda     #$20
:       eor     2,s
        and     #$20
        beq     Same
        lda     1,s
        eor     f:STEP_PTR+3,x
        sta     f:STEP_PTR+3,x
        lda     #0
        xba
        lda     f:STEP_QT
        tax
        lda     2,s
        sta     f:STEP_Q,x
        txa
        inc
        and     #$0f
        sta     f:STEP_QT
Same:   pla
        lda     #0
        xba
        pla
        rts
.endproc

; [ the leader's pose $07 (PlayerSpriteTiles' rows of 8) ] -> x: the row

.proc PlayerPose9
        lda     f:STEP_MASK+1
        bpl     Old
        lda     $07
        longa
        and     #$00ff
        asl
        tax
        shorta
        lda     #STEP_PLAYER
        jsr     StepPose
        longa
        txa
        lsr
        tax
        lda     #0
        shorta
        lda     $07
        rtl
Old:    lda     $07
        tax
        rtl
.endproc

; [ field nmi, before the sprites: up to 3 steps' tiles ] (db = 0)

.proc StepNmi9
        jsl     Vm9Nmi                  ; people come in mid-scene
        lda     f:STEP_QH
        cmp     f:STEP_QT
        bne     :+
        rtl
:       phx
        phy
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldy     #3
Next:   lda     #0
        xba
        lda     f:STEP_QH
        cmp     f:STEP_QT
        beq     Done
        tax
        inc
        and     #$0f
        sta     f:STEP_QH
        lda     f:STEP_Q,x
        cmp     #$ff
        beq     Next
        phy
        pha
        and     #$0f
        pha
        asl
        asl
        tax                             ; its tiles: + $80 back, + $400 2nd
        lda     f:STEP_PTR+2,x
        sta     hDMAAB0
        lda     2,s
        longa
        and     #$0030
        asl3                            ; $10 -> $80; $20 -> $100
        cmp     #$0100
        bcc     :+
        adc     #$02ff                  ; (carry: + $300)
:       clc
        adc     f:STEP_PTR,x
        sta     hDMAAL0
        lda     #$0080
        sta     hDMADL0
        shorta
        pla                             ; vram $4200 + slot * $200, the
        inc                             ; leader's $4000; + $40 back
        and     #$0f
        asl
        ora     #$40
        xba
        pla
        and     #$10
        asl
        asl
        tax
        stx     hVMADDL
        lda     #1
        sta     hMDMAEN
        ply
        dey
        bne     Next
Done:   ply
        plx
        rtl
.endproc

.popseg

.export NpcPose9, PlayerPose9, StepNmi9

; [ load player graphics ] (LoadPlayerGfx, nmi): $06 graphic ($0e mini and
;   $0f toad: the leader's class's own, virtual graphics $6b+ / $79+)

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
        lda     f:$001700               ; a scene's own leader (ex/vm9.asm)
        cmp     #3
        beq     @scene
        lda     f:CID_ON                ; (on the world: Cid's trial, cid9.asm)
        bra     @own
@scene: lda     f:V_ON | $700000
@own:   cmp     #1
        bne     :+
        lda     f:V_LOOK | $700000
        beq     :+
        dec
        tax
        lda     $06
        cmp     #$0e                    ; (a mini, a toad, a pig: as he is)
        bcs     :+
        txa
        sta     $06
:
        lda     f:PlayerPalTbl,x
        sta     $1c
        lda     $06
        cmp     #$0e                    ; mini / toad: the class's own
        beq     @mini                   ; (tools/gba_sprites.py MINI9, TOAD9)
        cmp     #$0f
        bne     @find
        txa
        clc
        adc     #$79
        bra     @find
@mini:  txa
        clc
        adc     #$6b
@find:  jsr     FindVar9
        bcc     Out
        ldx     #$4000
        jsr     TfrVar9
        lda     #STEP_PLAYER
        jsl     StepSet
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
        ldx     #$0100                  ; OBJ palettes 0-3
        ldy     #64
        jsl     Tint9                   ; (mist9.asm)
        jsl     Vm9Pals
        lda     #0
        xba
        plp
        rtl
.endproc

; [ the current map's NPC palette record ] -> carry set: x = its offset in
; NpcSet9 (tools/gba_sprites.py npc_sets: 4 variant keys, then OBJ palettes
; 4-7, 132 bytes); carry clear: none (the shared entries 13-30)

.proc NpcRec9
        lda     f:$001701
        and     #1
        xba
        lda     f:$001702
        longa
        asl
        tax
        lda     f:MapNpc9,x
        beq     No
        dec
        asl2                            ; * 132
        pha
        asl5
        clc
        adc     1,s
        tax
        pla
        shorta
        sec
        rts
No:     shorta
        clc
        rts
.endproc

; [ load npc palettes ] (LoadNPCPal): a = pair, y = $00 (OBJ 4-5) or $40;
; a map with its own NPC palettes (MapNpc9): OBJ 4-7 from its record

.proc LoadNPCPal9
        php
        shorta
        longi
        phy
        sta     $3d
        jsr     NpcRec9
        bcc     Pair
        longa
        txa
        clc
        adc     #4
        clc
        adc     1,s                     ; + y
        tax
        shorta
        lda     #64
        sta     $3d
:       lda     f:NpcSet9,x
        sta     a:$0e5b,y               ; (db = 0)
        inx
        iny
        dec     $3d
        bne     :-
        longa                           ; (mist9.asm)
        pla
        clc
        adc     #$0180
        tax
        shorta
        ldy     #32
        jsl     Tint9
        lda     #0
        xba
        plp
        rtl
Pair:   lda     #0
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
        longa                           ; (mist9.asm)
        pla
        clc
        adc     #$0180
        tax
        shorta
        ldy     #32
        jsl     Tint9
        lda     #0
        xba
        plp
        rtl
.endproc

.export LoadNPC9, LoadPlayer9, LoadPlayerPal9, LoadNPCPal9

.include "../build/u/sprite9.asm"
