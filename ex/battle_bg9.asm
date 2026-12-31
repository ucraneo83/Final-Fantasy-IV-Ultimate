; +----------------------------------------------------------------------------+
; | file: ex/battle_bg9.asm                                                    |
; |                                                                            |
; | description: FF4 Ultimate P4G G4: the battle backgrounds from the GBA      |
; |                                                                            |
; | tools/gba_battle_bg.py makes build/u/battle_bg9.asm: per background a     |
; | 0 byte, BG palettes 1-2 (64 bytes), pointers to its 18 x 32 map (the GBA  |
; | picture resampled from 16 rows) and its tile table, its tile count and    |
; | its tiles (in order of importance, in 5 chunks of 128 placed where the    |
; | ROM has room). The first 160 go to BG2 tiles $201-$228, $253-$27F, $290-  |
; | $2DA (docs/notes/battle_gfx.md), the rest to the monster tiles the        |
; | formation leaves unused, as many as there are (W3b, docs/notes/           |
; | battle_bg_options.md). BtlBG9Ptrs is by palette id: the battle bg id, or  |
; | its alternate palette id 17-22.                                           |
; +----------------------------------------------------------------------------+

.a8
.i16

BBG_PAL         = 1
BBG_MAP         = 65                    ; map: 18 x 32 words, tile | flips
BBG_INF         = 68                    ; per tile: parent | palette | flips
BBG_CNT         = 71                    ; word: tiles
BBG_CHK         = 73                    ; the tiles: 5 chunks of 128 (3 x 5)
BBG_OWN         = 160                   ; the background's own BG2 tiles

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

; [ the last boss sinks 160 lines ] (SetMonsterScroll; its map is 32 rows high
; since the monsters' entry: past 122 lines its feet would come back at the
; top. The lines above the picture show row 240, an empty one, instead.)

.import SetMonsterScroll
.pushseg
.segment "ex_portail"
.a8
.i16
.proc SinkScroll9
        jsl     SetMonsterScroll
        longa
        phx
        lda     f:$7ef408               ; - lines
        beq     Done
        eor     #$ffff
        inc
        cmp     #140                    ; the battlefield's lines
        bcc     :+
        lda     #140
:       tay
        ldx     #0
        lda     #240                    ; line n: 240 - n
Line:   sta     f:$7e7614,x             ; bg 1's v-scroll of this line
        dec
        inx4
        dey
        bne     Line
Done:   plx
        lda     #0
        shorta
        rtl
.endproc
.popseg

;------------------------------------------------------------------------------

; Monster tiles: each monster type sits at a fixed base tile ($000, $080,
; $100 or $180: the formation's mold) with as many tiles as its picture
; has, loaded once by LoadMonsterGfx (InitGfx); nothing rewrites tiles
; $000-$1FF later in battle (summons are sprites; boss frames only redraw
; the map) and BG1's empty cells are tile $200. LoadMonsterGfx notes each
; type's tiles in USED9; the background borrows every tile not in it.
; (Mold 0 with several types gives an address below $2000: no borrowing.)

; ($7fccc0-$7fcd35: the menu's tile stage, unused in battle)
USED9           = $7fccc0               ; 64: bit set = a monster's tile
RUNS9           = $7fcd00               ; 8 x (first tile, tiles): free runs
BBG_N           = $7fcd20               ; word: the background's tiles
BBG_F           = $7fcd22               ; word: a map entry being made
BBG_T           = $7fcd24               ; word: tile, scratch
BBG_C           = $7fcd26               ; word: count, scratch
BBG_ALL         = $7fcd28               ; word: not 0 = borrow nothing
BBG_FREE        = $7fcd2a               ; word: tiles in the runs
BBG_R           = $7fcd2c               ; word: runs x 4
BBG_V           = $7fcd2e               ; word: vram address, scratch
BBG_K           = $7fcd30               ; word: tiles left in the chunk
BBG_Q           = $7fcd32               ; word: the next chunk's pointer
BBG_E           = $7fcd34               ; word: tiles, scratch

; [ battle start, before LoadMonsterGfx ]

.proc ResetBBG9
        jsl     PoseInit9               ; ex/pose9.asm
        php
        longa
        phx
        lda     #0
        sta     f:BBG_ALL
        ldx     #62
:       sta     f:BLANK9,x              ; no tile known empty
        sta     f:USED9,x               ; no tile used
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

; ($7fcbe0-$7fcc5f is F9_ROW, the field's: kept clear)
BLANK9          = $7fcc60               ; 64: bit set = monster tile empty
SCAN_T          = $7fcca0               ; word: tile being checked
SCAN_N          = $7fcca2               ; word: tiles left
SCAN_W          = $7fcca4               ; word: words per tile (16 or 12)
SCAN_E          = $7fcca6               ; 1: the tile is empty
SCAN_M          = $7fcca7               ; its bit
SH_W            = $7fccb0               ; shadow: the monster's tile rectangle
SH_H            = $7fccb1
SH_BASE         = $7fccb2               ; word: its first tile (a tilemap word)
SH_C0           = $7fccb4               ; first / last column with art, last row
SH_C1           = $7fccb5
SH_R1           = $7fccb6
SH_I            = $7fccb7               ; scratch: column, row
SH_J            = $7fccb8
SH_N            = $7fccb9               ; the shadow's width
SH_UP           = $7fccba               ; rows the shadow moves up
SH_T            = $7fccbc               ; word: tile number, scratch
SH_M            = $7fccbe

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
        bne     :+
        lda     #2                      ; no tiles of its own (a boss drawn from the first
        sta     $00                     ; one's): a transfer of 0 bytes would be 64 KB. The
        shorta                          ; SNES's loader sent 256 tiles there, before those
        ply                             ; of the party come
        plx
        plp
        rtl
        .a16
:       lsr5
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
        jsl     PosesX9                 ; (all its pictures: ex/pose9.asm)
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
        bcc     All                     ; (mold 0, several types)
        lsr4
        sta     f:BBG_T                 ; its first tile
        clc
        adc     $00
        cmp     #$0201
        bcs     All                     ; past tile $1ff
        lda     $00
        beq     Done
        sta     f:BBG_C
Mark:   lda     f:BBG_T
        pha
        and     #7
        tax
        lda     f:BitMask9,x
        and     #$00ff
        sta     f:BBG_F
        pla
        lsr3
        tax
        shorta
        lda     f:BBG_F
        ora     f:USED9,x
        sta     f:USED9,x
        longa
        lda     f:BBG_T
        inc
        sta     f:BBG_T
        lda     f:BBG_C
        dec
        sta     f:BBG_C
        bne     Mark
        bra     Done
All:    lda     #1
        sta     f:BBG_ALL
Done:   lda     #0                      ; b = 0: the caller does lda/tax
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ load battle bg graphics and map ] (replaces Tfr3bppGfx + LoadBattleBGTiles)

; Per background (tools/gba_battle_bg.py): its tiles in order of importance,
; a map whose entries name a tile by that order (with flips), and per tile
; the tile that stands in for it when it is not loaded (its parent, earlier
; in the order) with the flips between them, and its palette. N tiles are
; loaded: the 160 own ones and one per free monster tile, at most all of
; them. A map entry whose tile is N or later follows the parents down to
; one below N. The tiles go to vram by dma (screen off), the map to the
; buffer $7e6cfd (sent to $5800 and, mirrored, $5c00 by the caller).

.proc LoadBattleBG9
        php
        shorta
        longi
        pei     ($00)
        pei     ($02)
        pei     ($04)
        pei     ($06)
        pei     ($08)
        pei     ($0a)
        jsr     BtlBGPtr9
        longa
        jsr     FreeRuns
        lda     f:BBG_FREE              ; the tiles loaded
        clc
        adc     #BBG_OWN
        ldy     #BBG_CNT
        cmp     [$00],y
        bcc     :+
        lda     [$00],y
:       sta     f:BBG_N
        ldy     #BBG_MAP
        lda     [$00],y
        sta     $04
        iny
        lda     [$00],y
        sta     $05                     ; [$04]: the map
        ldy     #BBG_INF
        lda     [$00],y
        sta     $08
        iny
        lda     [$00],y
        sta     $09                     ; [$08]: the tile table
; the map: 18 rows (the GBA picture resampled to them)
        ldy     #0
Cell:   phy
        lda     [$04],y
        pha
        and     #$c000
        sta     f:BBG_F                 ; its flips
        pla
        and     #$03ff
Walk:   cmp     f:BBG_N
        bcc     Got
        asl                             ; not loaded: its parent
        tay
        lda     [$08],y
        pha
        and     #$c000
        eor     f:BBG_F
        sta     f:BBG_F
        pla
        and     #$03ff
        bra     Walk
Got:    pha
        asl
        tay
        lda     [$08],y
        and     #$0c00                  ; its palette
        ora     f:BBG_F
        sta     f:BBG_F
        pla
        jsr     Slot
        ora     f:BBG_F
        ply
        tyx
        sta     f:$7e6cfd,x
        iny2
        cpy     #$0480
        bne     Cell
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
; the tiles: the own 160 in 3 runs of vram, then the free monster tiles;
; read from the background's chunks of 128 tiles in turn
Gfx:    lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        longa
        lda     #0
        sta     f:BBG_K                 ; no chunk yet
        sta     f:BBG_Q
        lda     #$4010                  ; tiles $201-$228
        ldx     #40
        jsr     Put
        lda     #$4530                  ; tiles $253-$27f
        ldx     #45
        jsr     Put
        lda     #$4900                  ; tiles $290-$2da
        ldx     #75
        jsr     Put
        lda     f:BBG_N
        sec
        sbc     #BBG_OWN
        beq     Done
        sta     f:BBG_C                 ; tiles left
        ldx     #0
Free:   lda     f:RUNS9+2,x
        cmp     f:BBG_C
        bcc     :+
        lda     f:BBG_C
:       sta     f:BBG_E                 ; this run's
        lda     f:BBG_C
        sec
        sbc     f:BBG_E
        sta     f:BBG_C
        phx
        lda     f:BBG_E
        pha
        lda     f:RUNS9,x
        asl4
        clc
        adc     #$2000
        plx
        jsr     Put
        plx
        lda     f:BBG_C
        beq     Done
        inx
        inx
        inx
        inx
        bra     Free
Done:   longa
        pla
        sta     $0a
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

; a = vram address, x = tiles: the next tiles there (a16, i16)
Put:    sta     f:BBG_V
        txa
        sta     f:BBG_T
@Loop:  lda     f:BBG_T
        beq     @Done
        lda     f:BBG_K
        bne     :+
        jsr     Chunk
:       lda     f:BBG_T
        cmp     f:BBG_K
        bcc     :+
        lda     f:BBG_K
:       sta     f:BBG_E                 ; this dma's tiles
        lda     f:BBG_V
        sta     f:hVMADDL
        lda     f:BBG_E
        asl5                            ; 32 bytes a tile
        sta     f:$004305
        shorta
        lda     #1
        sta     f:hMDMAEN
        longa
        lda     f:BBG_E
        asl4                            ; 16 words a tile
        clc
        adc     f:BBG_V
        sta     f:BBG_V
        lda     f:BBG_T
        sec
        sbc     f:BBG_E
        sta     f:BBG_T
        lda     f:BBG_K
        sec
        sbc     f:BBG_E
        sta     f:BBG_K
        bra     @Loop
@Done:  rts

; the dma's source: the next chunk (128 tiles)
Chunk:  lda     f:BBG_Q
        clc
        adc     #BBG_CHK
        tay
        lda     [$00],y
        sta     f:$004302
        iny
        iny
        lda     [$00],y
        shorta
        sta     f:$004304
        longa
        lda     f:BBG_Q
        clc
        adc     #3
        sta     f:BBG_Q
        lda     #128
        sta     f:BBG_K
        rts

.a16
; a = a tile by order -> its vram tile (clobbers x)
Slot:   cmp     #40
        bcs     :+
        adc     #$0201
        rts
:       cmp     #85
        bcs     :+
        adc     #$0253-40
        rts
:       cmp     #BBG_OWN
        bcs     :+
        adc     #$0290-85
        rts
:       sbc     #BBG_OWN                ; (c set) the k-th free tile
        ldx     #0
:       cmp     f:RUNS9+2,x
        bcc     :+
        sbc     f:RUNS9+2,x             ; (c set)
        inx
        inx
        inx
        inx
        bra     :-
:       adc     f:RUNS9,x               ; (c clear)
        rts

; the tiles USED9 leaves free, as runs (at most 8) -> RUNS9, BBG_R,
; BBG_FREE
FreeRuns:
        lda     #0
        sta     f:BBG_FREE
        sta     f:BBG_R
        sta     f:BBG_T
        lda     f:BBG_ALL
        bne     @Done
@Next:  lda     f:BBG_T
        cmp     #$0200
        bcs     @Done
        jsr     Used
        bne     @Skip
        lda     f:BBG_R                 ; a free run starts
        cmp     #8*4
        bcs     @Done
        tax
        lda     f:BBG_T
        sta     f:RUNS9,x
        lda     #0
        sta     f:RUNS9+2,x
@Grow:  lda     f:RUNS9+2,x
        inc
        sta     f:RUNS9+2,x
        lda     f:BBG_FREE
        inc
        sta     f:BBG_FREE
        lda     f:BBG_T
        inc
        sta     f:BBG_T
        cmp     #$0200
        bcs     @Close
        jsr     Used
        beq     @Grow
@Close: txa
        clc
        adc     #4
        sta     f:BBG_R
        bra     @Next
@Skip:  lda     f:BBG_T
        inc
        sta     f:BBG_T
        bra     @Next
@Done:  rts

; z set: tile BBG_T is free (keeps x)
Used:   phx
        lda     f:BBG_T
        pha
        and     #7
        tax
        lda     f:BitMask9,x
        and     #$00ff
        sta     f:BBG_C
        pla
        lsr3
        tax
        lda     f:USED9,x
        and     f:BBG_C
        plx                             ; (sets z by x:
        and     #$00ff                  ; test a again)
        rts
.a8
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
        ldx     #30                     ; palette 6: monsters small, toads, pigs, eggs (and
:       lda     f:TurnedPal9,x          ; the shadows); LoadAnimPal has just put the SNES's
        sta     f:$7eee10,x             ; there (tools/gba_monsters.py turned)
        dex
        dex
        bpl     :-
        ldx     #14                     ; OBJ palettes 0 and 6, colours 8-15: the numbers of
:       lda     f:MiscPal9,x            ; damage and healing and the signs (ex/dmg9.asm)
        sta     f:$7eee60,x
        lda     f:MiscPal9 + 16,x
        sta     f:$7eef20,x
        dex
        dex
        bpl     :-
        pla
        sta     $02
        pla
        sta     $00
        lda     #0
        plp
        rtl
.endproc

.export SinkScroll9, LoadBattleBG9, LoadBattleBGPal9, ResetBBG9, NoteTiles9

; ------------------------------------------------------------------------------

; The flying monsters' shadow was as wide as the monster's tile rectangle
; and one row below it. The GBA monsters' rectangles are padded, so the
; shadow sat beside or far below the art: for them it is drawn under the
; art's visual mass (MonsterShadow9).

; [ DrawMonster: the rectangle ] (a8; after GetMonsterTileBufPtr)

.a8
.proc ShadowNote9
        jsl     PoseTile9               ; the picture it shows (ex/pose9.asm)
        php
        shorta
        lda     $00
        sta     f:SH_W
        lda     $01
        sta     f:SH_H
        longa
        lda     $06
        sta     f:SH_BASE
        lda     #0                      ; b = 0: the caller's tax takes all of c
        plp
        rtl
.endproc

; [ DrawMonster: the shadow row ] ($04 = the row below the rectangle's, a8)
; A new monster's shadow is from MonsterShadow9 (tools/gba_monsters.py:
; first column, width, rows up), kept inside this draw's rectangle.

.a8
.i16
.proc ShadowDraw9
        php
        shorta
        longi
        lda     #0
        xba                             ; (b = 0 from here: tax and tay)
        lda     f:SH_W
        sta     f:SH_N
        lda     #0
        sta     f:SH_C0
        sta     f:SH_UP
        lda     $0a                     ; a new (GBA) monster: its own shadow
        tax
        lda     f:TYPE_HI9,x
        bne     :+
        jmp     Draw
:       lda     a:$29b1,x               ; its id: $100 + n
        longa
        and     #$00ff
        sta     f:SH_T
        asl
        clc
        adc     f:SH_T
        tax
        shorta
        lda     f:MonsterShadow9,x
        sta     f:SH_C0
        lda     f:MonsterShadow9+1,x
        sta     f:SH_N
        lda     f:MonsterShadow9+2,x
        sta     f:SH_UP
        lda     f:SH_W                  ; inside the rectangle
        cmp     f:SH_N
        bcs     :+
        sta     f:SH_N
:       lda     f:SH_C0
        clc
        adc     f:SH_N
        cmp     f:SH_W
        beq     :+
        bcc     :+
        lda     f:SH_W
        sec
        sbc     f:SH_N
        sta     f:SH_C0
:       lda     f:SH_H
        dec
        cmp     f:SH_UP
        bcs     :+
        sta     f:SH_UP
:       longa
        lda     f:SH_UP
        and     #$00ff
        asl6
        sta     f:SH_T
        lda     f:SH_C0
        and     #$00ff
        asl
        sec
        sbc     f:SH_T
        clc
        adc     $04
        sta     $04
        shorta
Draw:   lda     #0                      ; b = 0: tay below takes all of c
        xba
        lda     f:SH_N
        sta     $00
        ldy     #0
        lda     #$51                    ; left end
        sta     ($04),y
        iny
        lda     #$3a
        sta     ($04),y
        lda     $00
        dec
        asl
        tay
        lda     #$51                    ; right end (h-flipped)
        sta     ($04),y
        iny
        lda     #$7a
        sta     ($04),y
        dec     $00
        dec     $00
        beq     Done
        bmi     Done
        ldy     #2
Mid:    lda     #$52
        sta     ($04),y
        iny
        lda     #$3a
        sta     ($04),y
        iny
        dec     $00
        bne     Mid
Done:   plp
        rtl
.endproc
.a8

TYPE_HI9        = $7fcb88               ; (ex/items.asm TYPE_HI)

.export ShadowNote9, ShadowDraw9
.export MonGfx4Pre9, MonGfx3Pre9, MonTile9

.include "../build/u/battle_bg9.asm"
