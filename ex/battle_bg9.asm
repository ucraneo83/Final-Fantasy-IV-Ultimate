; +----------------------------------------------------------------------------+
; | file: ex/battle_bg9.asm                                                    |
; |                                                                            |
; | description: FF4 Ultimate P4G G4: the battle backgrounds from the GBA      |
; |                                                                            |
; | tools/gba_battle_bg.py makes build/u/battle_bg9.asm: per background its   |
; | tile count (1 byte), BG palettes 1-2 (64 bytes), the 18 x 32 map (BG2     |
; | entries, $480 bytes) and up to 160 4bpp tiles for BG2 tiles $201-$228,    |
; | $253-$27F and $290-$2DA (docs/notes/battle_gfx.md). BtlBG9Ptrs is by      |
; | palette id: the battle bg id, or its alternate palette id 17-22.          |
; +----------------------------------------------------------------------------+

.a8
.i16

BBG_PAL         = 1
BBG_MAP         = 65
BBG_GFX         = 65 + $480

; [ this battle's palette id ] -> a (b = 0)

.proc BtlBGId9
        lda     #0
        xba
        lda     f:$7e1802
        and     #$1f
        tax
        lda     f:$7e1802
        and     #$20
        beq     :+
        lda     f:AltId,x               ; alternate palette (0: none)
        bne     :++
:       txa
:       rts
AltId:  .byte   22,0,0,0,17,0,0,18,20,0,0,19,21,0,0,0,0
.endproc

; [ [$00] = this battle's background ]

.proc BtlBGPtr9
        jsr     BtlBGId9
        longa
        sta     $00
        asl
        clc
        adc     $00
        tax
        lda     f:BtlBG9Ptrs,x
        sta     $00
        lda     f:BtlBG9Ptrs+1,x
        sta     $01
        shorta
        rts
.endproc

; ------------------------------------------------------------------------------

; [ load battle bg graphics and map ] (replaces Tfr3bppGfx + LoadBattleBGTiles)

; The tiles go to vram by dma (screen off), the map to the buffer $7e6cfd
; (sent to $5800 and, mirrored, $5c00 by the caller).

.proc LoadBattleBG9
        php
        shorta
        longi
        pei     ($00)
        pei     ($02)
        jsr     BtlBGPtr9
        lda     [$00]                   ; tiles
        sta     $03
; the map
        longa
        ldx     #0
        ldy     #BBG_MAP
:       lda     [$00],y
        sta     f:$7e6cfd,x
        iny2
        inx2
        cpx     #$0480
        bne     :-
        shorta
        lda     f:$7e1802               ; final boss: rows 14+ in front (as
        and     #$1f                    ; LoadBattleBGTiles)
        cmp     #$10
        bne     Gfx
        ldx     #0
:       lda     f:$7e707e,x
        ora     #$20
        sta     f:$7e707e,x
        inx2
        cpx     #$0440
        bne     :-
; the tiles: 3 runs of vram
Gfx:    lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     $02
        sta     f:$004304
        longa
        lda     $00
        clc
        adc     #BBG_GFX
        sta     f:$004302               ; (the dma moves it on)
        shorta
        ldx     #$4010                  ; tiles $201-$228
        lda     #40
        jsr     Run
        ldx     #$4530                  ; tiles $253-$27f
        lda     #45
        jsr     Run
        ldx     #$4900                  ; tiles $290-$2da
        lda     #75
        jsr     Run
        longa
        pla
        sta     $02
        pla
        sta     $00
        lda     #0                      ; b = 0 for the caller
        plp
        rtl
.a8

; x: vram, a: tiles in this run; $03: tiles left
Run:    cmp     $03
        bcc     :+
        lda     $03
:       sta     $04                     ; this run
        beq     Done
        lda     $03
        sec
        sbc     $04
        sta     $03
        longa
        txa
        sta     f:hVMADDL
        lda     $04
        and     #$00ff
        asl5                            ; 32 bytes a tile
        sta     f:$004305
        shorta
        lda     #1
        sta     f:hMDMAEN
Done:   rts
.endproc

; ------------------------------------------------------------------------------

; [ load battle bg palette ] (replaces LoadBattleBGPal): BG palettes 1-2

.proc LoadBattleBGPal9
        php
        shorta
        longi
        pei     ($00)
        pei     ($02)
        jsr     BtlBGPtr9
        ldy     #BBG_PAL
        ldx     #0
:       lda     [$00],y
        sta     f:$7eed70,x
        iny
        inx
        cpx     #64
        bne     :-
        longa
        pla
        sta     $02
        pla
        sta     $00
        lda     #0
        plp
        rtl
.endproc

.export LoadBattleBG9, LoadBattleBGPal9

.include "../build/u/battle_bg9.asm"
