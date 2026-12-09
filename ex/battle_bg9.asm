; +----------------------------------------------------------------------------+
; | file: ex/battle_bg9.asm                                                    |
; |                                                                            |
; | description: FF4 Ultimate P4G G4: the battle backgrounds from the GBA      |
; |                                                                            |
; | tools/gba_battle_bg.py makes build/u/battle_bg9.asm: per background a     |
; | 0 byte, BG palettes 1-2 (64 bytes), pointers to its 416 tiles and to its  |
; | 18 x 32 maps for 160, 288 and 416 tiles. 160 go to BG2 tiles $201-$228,   |
; | $253-$27F and $290-$2DA (docs/notes/battle_gfx.md), the rest to monster   |
; | tiles the formation leaves free. BtlBG9Ptrs is by palette id: the battle  |
; | bg id, or its alternate palette id 17-22.                                 |
; +----------------------------------------------------------------------------+

.a8
.i16

BBG_PAL         = 1
BBG_GFX         = 65                    ; tiles (3 bytes)
BBG_MAP         = 68                    ; maps: 160, 288, 416 tiles (3 x 3)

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

;------------------------------------------------------------------------------

; Monster tiles: each monster type sits at a fixed base tile ($000, $080,
; $100 or $180: the formation's mold) and nothing rewrites tiles $000-$1FF
; later in battle (summons are sprites; boss frames only redraw the map).
; LoadMonsterGfx notes the highest tile it fills; the background borrows
; the tiles above it: $180-$1FF (128) or $100-$1FF (256).

BBG_HI          = $7fcb96               ; word: first tile above the monsters

; [ battle start, before LoadMonsterGfx ]

.proc ResetBBG9
        php
        longa
        phx
        lda     #0
        sta     f:BBG_HI
        ldx     #62
:       sta     f:BLANK9,x              ; no tile known empty
        dex2
        bpl     :-
        plx
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; Monsters are BG1 tile rectangles: where two overlap (GBA formations of
; many monsters, tools/gba_data.py), the one drawn later cut into the
; other with its empty tiles. LoadMonsterGfx notes which tiles are empty
; (BLANK9) and DrawMonster leaves those cells alone.

BLANK9          = $7fcc00               ; 64: bit set = monster tile empty
SCAN_T          = $7fcc40               ; word: tile being checked
SCAN_N          = $7fcc42               ; word: tiles left
SCAN_W          = $7fcc44               ; word: words per tile (16 or 12)
SCAN_E          = $7fcc46               ; 1: the tile is empty
SCAN_M          = $7fcc47               ; its bit

; [ before a monster's 4bpp graphics go to vram ] (x = source, y = vram,
; $00 = bytes, the bank on the stack under the return; also does the
; replaced vmainc write)

.a8
.proc MonGfx4Pre9
        lda     #$80
        sta     f:hVMAINC
        php
        phx
        phy
        longa
        lda     $00
        lsr5
        sta     f:SCAN_N
        lda     #16
        sta     f:SCAN_W
        shorta
        lda     9,s                     ; the bank
        jsr     ScanBlank9
        ply
        plx
        plp
        rtl
.endproc

; [ the same for 3bpp graphics ] ($00 = tiles)

.proc MonGfx3Pre9
        php
        phx
        phy
        longa
        lda     $00
        sta     f:SCAN_N
        lda     #12
        sta     f:SCAN_W
        shorta
        lda     9,s
        jsr     ScanBlank9
        ply
        plx
        plp
        rtl
.endproc

; a8 = bank, x = source, y = vram
.proc ScanBlank9
        phb
        pha
        plb
        longa
        tya
        sec
        sbc     #$2000
        lsr4
        sta     f:SCAN_T
Tile:   lda     f:SCAN_N
        beq     Done
        lda     f:SCAN_W
        tay
        lda     #0
:       ora     a:$0000,x
        inx2
        dey
        bne     :-
        tay                             ; (z: empty)
        shorta
        lda     #0
        cpy     #0
        bne     :+
        inc
:       sta     f:SCAN_E
        longa
        lda     f:SCAN_T
        cmp     #$0200
        bcs     Next
        phx
        and     #7
        tax
        shorta
        lda     f:BitMask9,x
        sta     f:SCAN_M
        longa
        lda     f:SCAN_T
        lsr3
        tax
        shorta
        lda     f:SCAN_E
        bne     :+
        lda     f:SCAN_M                ; not empty: clear the bit
        eor     #$ff
        and     f:BLANK9,x
        bra     :++
:       lda     f:SCAN_M
        ora     f:BLANK9,x
:       sta     f:BLANK9,x
        longa
        plx
Next:   lda     f:SCAN_T
        inc
        sta     f:SCAN_T
        lda     f:SCAN_N
        dec
        sta     f:SCAN_N
        bra     Tile
Done:   shorta
        plb
        rts
.endproc

BitMask9:
        .byte   $01,$02,$04,$08,$10,$20,$40,$80

; [ draw one monster tile: ($04),y = $06 unless that tile is empty ]
; (DrawMonster; a16, i16)

.a16
.proc MonTile9
        lda     $06
        and     #$03ff
        cmp     #$0200
        bcs     Put
        phx
        and     #7
        tax
        shorta
        lda     f:BitMask9,x
        sta     f:SCAN_M
        longa
        lda     $06
        and     #$03ff
        lsr3
        tax
        shorta
        lda     f:BLANK9,x
        and     f:SCAN_M
        longa                           ; (rep keeps z)
        bne     Skip
        plx                             ; (x: the caller's counter)
Put:    lda     $06
        sta     ($04),y
        rtl
Skip:   plx
        rtl
.endproc
.a8

; [ a monster type's tiles: x = count, $0a = type slot ] (does the
; replaced stx $00 / stx $2a; clobbers x)

.proc NoteTiles9
        stx     $00
        stx     $2a
        php
        longa
        lda     $0a
        and     #$00ff
        asl
        tax
        lda     f:$7e6ccb,x             ; its vram address
        sec
        sbc     #$2000
        lsr4
        clc
        adc     $00
        cmp     f:BBG_HI
        bcc     :+
        sta     f:BBG_HI
:       lda     #0                      ; b = 0: the caller does lda/tax
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ load battle bg graphics and map ] (replaces Tfr3bppGfx + LoadBattleBGTiles)

; Per background (tools/gba_battle_bg.py): 416 tiles, of which the first 160
; go to the background's own slots and the rest (stored in vram order) to
; the borrowed monster tiles, and a map for 160, 288 and 416 tiles. The
; tiles go to vram by dma (screen off), the map to the buffer $7e6cfd (sent
; to $5800 and, mirrored, $5c00 by the caller).

.proc LoadBattleBG9
        php
        shorta
        longi
        pei     ($00)
        pei     ($02)
        pei     ($04)
        pei     ($06)
        pei     ($08)
        jsr     BtlBGPtr9
; the tier: what the monsters leave free
        longa
        ldx     #0
        ldy     #BBG_MAP
        lda     #$0200
        sec
        sbc     f:BBG_HI
        bcc     Tier                    ; (no room)
        cmp     #256
        bcc     :+
        ldx     #256
        ldy     #BBG_MAP+6
        bra     Tier
:       cmp     #128
        bcc     Tier
        ldx     #128
        ldy     #BBG_MAP+3
Tier:   stx     $08                     ; tiles borrowed
        lda     [$00],y
        sta     $04
        iny
        lda     [$00],y
        sta     $05                     ; [$04]: the tier's map
; the map
        ldy     #0
:       lda     [$04],y
        tyx
        sta     f:$7e6cfd,x
        iny2
        cpy     #$0480
        bne     :-
        ldy     #BBG_GFX
        lda     [$00],y
        sta     $04
        iny
        lda     [$00],y
        sta     $05                     ; [$04]: the tiles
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
; the tiles: 3 runs of vram, then the borrowed ones
Gfx:    lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     $06
        sta     f:$004304
        longa
        lda     $04
        sta     f:$004302               ; (the dma moves it on)
        shorta
        lda     #160
        sta     $03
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
        lda     $08
        beq     Done
        cmp     #256
        beq     :+
        lda     f:$004302               ; 128: skip the first 128 borrowed
        clc
        adc     #128*32
        sta     f:$004302
        lda     #$2000+$180*16
        ldx     #128*32
        bra     :++
:       lda     #$2000+$100*16
        ldx     #256*32
:       sta     f:hVMADDL
        txa
        sta     f:$004305
        shorta
        lda     #1
        sta     f:hMDMAEN
Done:   longa
        pla
        sta     $08
        pla
        sta     $06
        pla
        sta     $04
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
        beq     :+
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
:       rts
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

.export LoadBattleBG9, LoadBattleBGPal9, ResetBBG9, NoteTiles9
.export MonGfx4Pre9, MonGfx3Pre9, MonTile9

.include "../build/u/battle_bg9.asm"
