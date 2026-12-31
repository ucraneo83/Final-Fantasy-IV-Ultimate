; +----------------------------------------------------------------------------+
; | file: ex/sky9.asm                                                          |
; |                                                                            |
; | description: the sun, Earth and the moons in the ending, as on Advance     |
; |              (tools/gba_sky.py), where no movie plays (movie.asm)          |
; +----------------------------------------------------------------------------+

; Both flights (cutscene 0: behind the legend's verse, 1: the moon departs) are
; tables, a record each two frames. The NMI of an even frame shows a record
; (sprites, Earth's picture), then reads the next one; the odd frame's brings
; the moons' pictures for it and the sun's colours. In OBJ memory ($4000, 16
; tiles a row): Earth 8 x 8 tiles at $00, the moons and planets 4 x 4 at $08,
; $0c, $48, $4c, the sun at $80-$8b, the stars from $94.

.segment "ex_sky2"
.a8
.i16

SKY_FRAME       = $2000                 ; frames shown
SKY_PTR         = $2002                 ; the next record (3)
SKY_LEFT        = $2006                 ; records left
SKY_COUNT       = $2008                 ; records read
SKY_CUR         = $2010                 ; the picture in each body's place (5)
SKY_NEW         = $2018                 ; the one it needs (5)
SKY_HI          = $2020                 ; 20 sprites' ninth bits
SKY_BODY        = $2034                 ; the entry's body
SKY_SUN         = $2036                 ; the sun's colours, 0-5
SKY_ENTRY       = $2038                 ; where in the record (word)
SKY_TILE        = $203a                 ; a sprite's tile, look and size
SKY_LOOK        = $203b
SKY_LARGE       = $203c
SKY_X           = $203e
SKY_SPRITES     = 20                    ; for the bodies; the stars are after them

SKY_P           = $08                   ; dp

.macro sky_dma src, size
        ldx     #.loword(src)
        stx     $4352
        lda     #^(src)
        sta     $4354
        ldx     #size
        stx     $4355
        lda     #$20
        sta     hMDMAEN
.endmacro

; the screen is off, no NMI; DB = $7e, DP = 0; $64: 0 or 1
Sky9Init:
        phb
        clr_a
        pha
        plb
        lda     #$22                    ; 8 x 8 and 32 x 32 at $4000
        sta     hOBJSEL
        stz     hTMW                    ; the left 8 columns are not dark here
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     $4350
        lda     #<hVMDATAL
        sta     $4351
        ldy     #0
@sun:   longa                           ; four rows of 4 tiles
        tya
        asl6
        clc
        adc     #$4800
        sta     hVMADDL
        tya
        asl5
        clc
        adc     #.loword(SkySun)
        sta     $4352
        shorta0
        lda     #^SkySun
        sta     $4354
        ldx     #$0080
        stx     $4355
        lda     #$20
        sta     hMDMAEN
        iny4
        cpy     #16
        bne     @sun
        ldx     #$4840                  ; the eight tiles beside and below
        stx     hVMADDL
        sky_dma SkySun+$200, $100
        ldx     #$4940
        stx     hVMADDL
        sky_dma SkyStars, 160
        lda     $64
        beq     @colours
        ldx     #0                      ; the leaving moon: the mode 7 layer
        stx     hVMADDL
        lda     #$09                    ; (a fixed 0 to both bytes)
        sta     $4350
        ldx     #.loword(SkyZero)
        stx     $4352
        lda     #^SkyZero
        sta     $4354
        ldx     #$8000
        stx     $4355
        lda     #$20
        sta     hMDMAEN
        stz     $4350                   ; its map: 32 x 12 cells of the 128 x 128
        stz     hVMAINC
        lda     #^SkyBigMap
        sta     $4354
        ldx     #.loword(SkyBigMap)
        stx     $4352
        ldy     #0
@map:   sty     hVMADDL
        ldx     #32
        stx     $4355
        lda     #$20
        sta     hMDMAEN
        longa
        tya
        clc
        adc     #128
        tay
        shorta0
        cpy     #128 * 12
        bne     @map
        lda     #$80
        sta     hVMAINC
        lda     #<hVMDATAH
        sta     $4351
        ldx     #0
        stx     hVMADDL
        sky_dma SkyBigTiles, SKY_BIGTILES
@colours:
        plb
        longa
        ldx     #$001e
@pal:   lda     f:SkySunPal,x
        sta     $2203,x
        dex2
        bpl     @pal
        ldx     #$007e
@pals:  lda     f:SkyPals,x
        sta     $2223,x
        dex2
        bpl     @pals
        lda     $63                     ; ($64)
        and     #$ff00
        beq     @verse
        ldx     #$005e
@bigp:  lda     f:SkyBigPal,x
        sta     $2123,x
        dex2
        bpl     @bigp
        lda     #48                     ; the picture's middle
        sta     $8c
        sta     $8e
        lda     #.loword(SkyMoon)
        ldx     #SKY_MOON
        ldy     #^SkyMoon
        bra     @start
@verse: lda     #.loword(SkyVerse)
        ldx     #SKY_VERSE
        ldy     #^SkyVerse
@start: sta     a:SKY_PTR
        tya
        sta     a:SKY_PTR+2
        stx     a:SKY_LEFT
        stz     a:SKY_FRAME
        stz     a:SKY_COUNT
        stz     a:SKY_CUR
        stz     a:SKY_CUR+2
        stz     a:SKY_CUR+4
        stz     a:SKY_NEW
        stz     a:SKY_NEW+2
        stz     a:SKY_NEW+4
        stz     a:SKY_SUN
        shorta0
        ldx     #0                      ; the stars stay
@star:  lda     f:SkyStarTbl,x
        sta     $0300 + 4 * SKY_SPRITES,x
        inx
        cpx     #4 * SKY_STARS
        bne     @star
        lda     #$f0
@off:   sta     $0300 + 4 * SKY_SPRITES,x
        inx
        cpx     #$0200 - 4 * SKY_SPRITES
        bne     @off
        ldx     #$1f
@hi:    stz     $0500,x
        dex
        bpl     @hi
        lda     #$00                    ; all colours
        sta     f:hCGADD
        sta     f:$004350
        lda     #<hCGDATA
        sta     f:$004351
        lda     #$03                    ; ($7e2103)
        sta     f:$004352
        lda     #$21
        sta     f:$004353
        lda     #$7e
        sta     f:$004354
        lda     #$00
        sta     f:$004355
        lda     #$02
        sta     f:$004356
        lda     #$20
        sta     f:hMDMAEN
        jsr     SkyRecord
        rtl

; each frame, in the NMI: DB = $7e, DP = 0
Sky9Frame:
        lda     a:SKY_FRAME
        inc     a:SKY_FRAME
        lsr
        bcs     @odd
        phb
        clr_a
        pha
        plb
        ldx     #0
        stx     hOAMADDL
        lda     #$00
        sta     $4350
        lda     #<hOAMDATA
        sta     $4351
        ldx     #$0300
        stx     $4352
        lda     #$7e
        sta     $4354
        ldx     #$0220
        stx     $4355
        lda     #$20
        sta     hMDMAEN
        plb
        ldx     #0
        jsr     SkyPicture
        jsr     SkyLeaves
        jmp     SkyNext

@odd:   ldx     #4
@moon:  phx
        jsr     SkyPicture
        plx
        dex
        bne     @moon
        lda     a:SKY_FRAME             ; the sun's colours: each four frames
        and     #$02
        bne     @end
        lda     a:SKY_SUN
        inc
        cmp     #6
        bcc     :+
        clr_a
:       sta     a:SKY_SUN
        longa
        and     #$00ff
        asl5
        clc
        adc     #.loword(SkySunPal)
        sta     f:$004352
        lda     #$0020
        sta     f:$004355
        shorta0
        lda     #^SkySunPal
        sta     f:$004354
        clr_a
        sta     f:$004350
        lda     #<hCGDATA
        sta     f:$004351
        lda     #$80
        sta     f:hCGADD
        lda     #$20
        sta     f:hMDMAEN
@end:   rtl

; body +X's picture, if it is another one than there is
SkyPicture:
        lda     a:SKY_NEW,x
        cmp     a:SKY_CUR,x
        beq     @end
        sta     a:SKY_CUR,x
        longa
        and     #$00ff
        sta     SKY_P
        asl
        adc     SKY_P
        phx
        tax
        lda     f:SkyPicTbl,x
        sta     f:$004352
        lda     f:SkyPicTbl+1,x
        sta     f:$004353
        plx
        shorta0
        lda     #$01
        sta     f:$004350
        lda     #<hVMDATAL
        sta     f:$004351
        lda     #$80
        sta     f:hVMAINC
        lda     f:SkyAddrHi,x
        xba
        lda     f:SkyAddrLo,x
        tay                             ; its place
        ldx     #$0080                  ; 32 dots: four rows of 4 tiles
        lda     SKY_P
        cmp     #SKY_BIG
        bcc     :+
        ldx     #$0100                  ; 64: eight of 8
:       phb
        clr_a
        pha
        plb
        lda     #4
        cpx     #$0080
        beq     :+
        asl
:       sta     $7e0000 + SKY_P + 2
@row:   sty     hVMADDL
        stx     $4355
        lda     #$20
        sta     hMDMAEN
        longa
        tya
        clc
        adc     #$0100
        tay
        shorta0
        dec     z:SKY_P + 2
        bne     @row
        plb
@end:   rts

SkyAddrLo:
        .byte   $00,$80,$c0,$80,$c0
SkyAddrHi:
        .byte   $40,$40,$40,$44,$44

; the leaving moon's place for the frame that comes (written by the NMI)
SkyLeaves:
        lda     $64
        beq     @end
        longa
        lda     a:SKY_COUNT             ; (the record on the screen is one before)
        sec
        sbc     #SKY_LEAVES + 1
        bcc     @none
        sta     SKY_P
        asl
        adc     SKY_P
        asl
        tax
        lda     f:SkyLeave,x
        sta     a:$0061
        lda     f:SkyLeave+2,x
        sta     $5d
        lda     f:SkyLeave+4,x
        sta     $5f
        shorta0
        lda     #$11
        sta     $7d28
@end:   rts
@none:  shorta0
        lda     #$10
        sta     $7d28
        rts

SkyNext:
        jsr     SkyRecord
        rtl

; read a record: the sprites in $0300, the pictures they need
SkyRecord:
        ldx     a:SKY_LEFT
        bne     :+
        rts                             ; the last one stays
:       dex
        stx     a:SKY_LEFT
        ldx     a:SKY_COUNT
        inx
        stx     a:SKY_COUNT
        ldx     a:SKY_PTR
        stx     SKY_P
        lda     a:SKY_PTR+2
        sta     SKY_P+2
        ldx     #0                      ; +X: 4 x the sprite
        stz     a:SKY_ENTRY
        stz     a:SKY_ENTRY+1
@entry: ldy     a:SKY_ENTRY
        iny3
        lda     [SKY_P],y
        lsr
        cmp     #7
        beq     @next
        sta     a:SKY_BODY
        cmp     #5
        beq     @sun
        jsr     SkyBody
        bra     @next
@sun:   jsr     SkySunSprites
@next:  lda     a:SKY_ENTRY
        clc
        adc     #4
        sta     a:SKY_ENTRY
        cmp     #24
        bne     @entry
        lda     #$f0                    ; the rest away
@rest:  cpx     #4 * SKY_SPRITES
        bcs     @hi
        sta     $0301,x
        phx                             ; (small: a large one there would come
        longa                           ; back at the top)
        txa
        lsr2
        tax
        shorta0
        stz     a:SKY_HI,x
        plx
        lda     #$f0
        inx4
        bra     @rest
@hi:    clr_ax                          ; the ninth bits, four in a byte
        txy
@four:  lda     a:SKY_HI+3,y
        asl2
        ora     a:SKY_HI+2,y
        asl2
        ora     a:SKY_HI+1,y
        asl2
        ora     a:SKY_HI,y
        sta     $0500,x
        iny4
        inx
        cpx     #SKY_SPRITES / 4
        bne     @four
        ldx     a:SKY_PTR               ; the next record, in the next bank after
        longa                           ; the last whole one
        txa
        clc
        adc     #24
        cmp     #SKY_BANK
        bcc     :+
        inc     a:SKY_PTR+2
        lda     #$8000
:       sta     a:SKY_PTR
        shorta0
        rts

; one body: +Y at its fourth byte, +X the sprite
SkyBody:
        lda     [SKY_P],y               ; x: bit 8
        and     #$01
        sta     SKY_P+6
        dey
        lda     [SKY_P],y
        sta     SKY_P+7                 ; y
        dey
        lda     [SKY_P],y
        sta     SKY_P+5                 ; x: SKY_P+5, +6
        dey
        lda     [SKY_P],y
        phx
        pha
        lda     a:SKY_BODY
        longa
        and     #$00ff
        tax
        shorta0
        lda     f:SkyTiles,x
        sta     SKY_TILE
        lda     f:SkyAttr,x
        sta     SKY_LOOK
        pla
        sta     a:SKY_NEW,x
        plx
        cmp     #SKY_BIG
        bcc     SkyLarge
        jsr     SkyLarge                ; 64 x 64: four
        jsr     @right
        lda     SKY_TILE
        clc
        adc     #$04
        sta     SKY_TILE
        jsr     SkyLarge
        lda     SKY_P+7
        clc
        adc     #32
        sta     SKY_P+7
        lda     SKY_TILE
        clc
        adc     #$40
        sta     SKY_TILE
        jsr     SkyLarge
        longa
        lda     SKY_P+5
        sec
        sbc     #32
        and     #$01ff
        sta     SKY_X
        shorta0
        lda     SKY_X
        sta     SKY_P+5
        lda     SKY_X+1
        sta     SKY_P+6
        lda     SKY_TILE
        sec
        sbc     #$04
        sta     SKY_TILE
        bra     SkyLarge
@right: longa
        lda     SKY_P+5
        clc
        adc     #32
        and     #$01ff
        sta     SKY_X
        shorta0
        lda     SKY_X
        sta     SKY_P+5
        lda     SKY_X+1
        sta     SKY_P+6
        rts

; a sprite of 32 x 32 at SKY_P+5 (x), +7 (y), tile SKY_TILE, look SKY_LOOK
SkyLarge:
        lda     #$02
        bra     SkySprite
SkySmall:
        clr_a
SkySprite:
        sta     SKY_LARGE
        lda     SKY_P+5
        sta     $0300,x
        lda     SKY_P+7
        sta     $0301,x
        lda     SKY_TILE
        sta     $0302,x
        lda     SKY_LOOK
        sta     $0303,x
        phx
        longa
        txa
        lsr2
        tax
        shorta0
        lda     SKY_P+6
        and     #$01
        ora     SKY_LARGE
        sta     a:SKY_HI,x
        plx
        inx4
        rts

; the sun: a square of 32, four tiles beside it and four below
SkySunSprites:
        ldy     #0
@next:  jsr     @one
        iny3
        cpy     #27
        bne     @next
        rts
@one:   phy
        phx
        tyx
        lda     f:SkySunTbl,x
        sta     SKY_P+5
        stz     SKY_P+6
        lda     f:SkySunTbl+1,x
        sta     SKY_P+7
        lda     f:SkySunTbl+2,x
        plx
        sta     SKY_TILE
        stz     SKY_LOOK
        cmp     #$80
        beq     @big
        jsr     SkySmall
        ply
        rts
@big:   jsr     SkyLarge
        ply
        rts

SkySunTbl:                              ; x, y, tile
        .byte   108,92,$80, 140,92,$84, 140,100,$85, 140,108,$86, 140,116,$87
        .byte   108,124,$88, 116,124,$89, 124,124,$8a, 132,124,$8b
SkyTiles:
        .byte   $00,$08,$0c,$48,$4c
SkyAttr:
        .byte   1 << 1, 2 << 1, 2 << 1, 2 << 1, 3 << 1
SkyZero:
        .byte   0

.export Sky9Init, Sky9Frame

; ------------------------------------------------------------------------------

; the picture of the prologue (special $09), the screen off: tiles at $0000, the
; map of BG1 at $1800, palettes 2-7 in the field's copy

Prologue9:
        phb
        clr_a
        pha
        plb
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     $4350
        lda     #<hVMDATAL
        sta     $4351
        ldx     #$0000
        stx     hVMADDL
        sky_dma Prologue9Tiles, PROLOGUE9_TILES
        ldx     #$1800
        stx     hVMADDL
        sky_dma Prologue9Map, 32 * 28 * 2
        plb
        ldx     #6 * 32 - 1
@pal:   lda     f:Prologue9Pal,x
        sta     f:$000cdb + 2 * 32,x
        dex
        bpl     @pal
        lda     #<PROLOGUE9_SKY         ; the text's window: the sky
        sta     f:$000cdb + 2
        lda     #>PROLOGUE9_SKY
        sta     f:$000cdb + 3
        rtl

.export Prologue9

; ------------------------------------------------------------------------------

; the telescope of Agart (special $34), the screen off: the moon and the stars as
; on Advance, its grey round the circle

Telescope9:
        phb
        clr_a
        pha
        plb
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     $4350
        lda     #<hVMDATAL
        sta     $4351
        ldx     #$4000
        stx     hVMADDL
        sky_dma TeleMoon, 128
        ldx     #$4080
        stx     hVMADDL
        sky_dma SkyStars, 160
        plb
        ldx     #$001f
@pal:   lda     f:SkyPals + 32,x        ; the moon's
        sta     f:$000ddb,x
        lda     f:SkyPals + 96,x        ; the stars'
        sta     f:$000dfb,x
        dex
        bpl     @pal
        lda     #<$14a5                 ; what map $7c is of
        sta     f:$000cdb + 2 * $17
        lda     #>$14a5
        sta     f:$000cdb + 2 * $17 + 1
        rtl

; its sprites, each frame
TeleSprites9:
        ldx     #0
@spr:   lda     f:TeleSpr,x
        sta     f:$000300,x
        inx
        cpx     #4 * TELE_SPR
        bne     @spr
        lda     #$f0
@off:   sta     f:$000300,x
        inx
        cpx     #$0200
        bne     @off
        rtl

.export Telescope9, TeleSprites9
