; +----------------------------------------------------------------------------+
; | file: ex/field9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate P4: the GBA's new field maps                     |
; |                                                                            |
; | New sub-maps have ids $17F-$1FA ($1701 = 1, $1702 >= $7F). Their           |
; | properties come from MapProp9 and MapExt9 (build/u/field9.asm, made by    |
; | tools/gba_field.py), each with its own tile set (128 metatiles, 4bpp      |
; | graphics, tile properties, BG palettes 1-7) and a layout of up to 64x64.  |
; | BG1 shows the map (the GBA's two layers merged); BG2 is empty, or a G2    |
; | ship's sky (Bg2Sky9).                                                     |
; | Vanilla maps take the vanilla path with SUB_W = SUB_H = 32.               |
; | Formats: docs/notes/field_formats.md.                                     |
; +----------------------------------------------------------------------------+

F9_ON           = $7fcba0               ; 1 on a new map
F9_IDX          = $7fcba1               ; its index (map id - $17F)
SUB_W           = $7fcba2               ; map width (32 on vanilla maps)
SUB_H           = $7fcba3               ; map height
F9_GFX          = $7fcba4               ; 1: the map's picture comes from
                                        ; F9_EXT (a new map, or a vanilla map
                                        ; drawn with its GBA map: MapRep9)
F9_EXT          = $7fcbb0               ; its MapExt9 record (32 bytes):
                                        ; +0 w, +1 h, +2 graphics (24-bit),
                                        ; +5 graphics size, +7 tile set
                                        ; (24-bit), +10 layout (24-bit),
                                        ; +13 treasures, +14 entry event
                                        ; high byte, +16 triggers
                                        ; (24-bit), +19 their size (16),
                                        ; +21 half of exits to ids < $7F,
                                        ; +22 entry event (trigger script
                                        ; + 1, low byte), +23 title,
                                        ; +24 Anim9Data + 1, +26 encounter
                                        ; rate, +27 group, +28 1: per-run
                                        ; chests (a Lunar Ruins pool floor)
B2PTR           = $7fcbd0               ; (F9_EXT + 32) the map's layer A
                                        ; layout on BG2 (24-bit, 0: none):
                                        ; RepExt9 +13 or NewBg2_9[F9_IDX]
F9_ROW          = $7fcbe0               ; 64 words: y * SUB_W (npc map rows)
; $7fc000-$7fdfff is the menu's tile stage: all of the above is set again
; by F9Refresh when the map is reloaded, and by F9Menu when a menu closes.
TRIG_RAM        = $7fd400               ; the map's trigger list ($400 bytes, in
TRIG_MAX        = $0400                 ; the menu's tile stage: F9Refresh
                                        ; copies it again; was $7f9e80, $180)
FORM9           = $7f4400               ; tile formation: 4 planes of 256
                                        ; words, $200 apart (was $7f4800,
                                        ; 128 words, $100 apart)
PROP9           = $7f9c80               ; tile properties: 256 x 2 (was $0edb)
; formation and properties are copied again by F9Refresh on every reload
EVT9_BANK       = $7f9c78               ; bank of the running extended event
                                        ; (0: a vanilla event in bank $12)
F9_BG1          = $7f9c7a               ; 1: DecodeSub9 decodes BG1, 0: BG2
F9_PENDING      = $7f9c79               ; entry trigger script + 1 of a new
                                        ; map just loaded (0: none): low
                                        ; byte; the high byte is at
                                        ; F9_PENDING + 2 ($7f9c7b)
F9_FIRST        = $7f                   ; $1702 of the first new map

; The Lunar Ruins (docs/p4_plan.md): the save ram extension keeps the run.
; Id $17F + F9_VIRT stands for whichever pool floor RUIN_SEL names.
RUIN_SEL        = $704600               ; the pool floor shown by the virtual id
RUIN_NEXT       = $704601               ; RUIN_SEL once exit 0 is taken
RUIN_RNG        = $704602               ; word: the shuffle's random state
RUIN_LIST       = $704610               ; 41: the run's floors (list entries:
                                        ; a new map's index, or $80 + pool
                                        ; floor)
RUIN_CLIST      = $704640               ; 12: Cecil's trial
RUIN_CPOS       = $70464c               ; the party's place in it (its hall comes
                                        ; five times)
RUIN_CHESTS     = $704660               ; 32: per-run chest flags (pool floors)
RUIN_POOLS      = $704680               ; 64: the pools, shuffled
RUIN_CUR        = $7046c0               ; 11: each pool's next unused entry

; tile set: formation ($800), properties ($200), BG palettes 1-7 ($e0)
F9_SET_PROP     = $0800
F9_SET_PAL      = $0a00

; ------------------------------------------------------------------------------

; [ copy $1e bytes from [$18] to [$1b] ] (a8, i16; dp temporaries)

.a8
.i16
; [ the leader's cell, properties in $1e ]: the top cell of an Advance stair is
; the upper level whichever way he came ($10), its foot the lower one ($20); a
; cell of both would let him step off its side (on to the lake of the Cave of
; Trials, until 2026-12-25)
.a8
.i16
.proc StairLevel9
        lda     f:F9_ON
        dec
        bne     No
        lda     $1e
        and     #$30
        beq     No
        cmp     #$20
        lda     #2
        bcc     :+
        lda     #1
:       pha
        lda     $1e
        and     #$fc
        ora     $01,s
        sta     $1e
        pla
No:     rtl
.endproc
.export StairLevel9

; [ the player on a walkway over another way: before the front layer, as on
;   Advance (its walls and floors there are layer B, over the sprites) ]
; A bridge whose upper way is level 1 (Advance's lower plane says 5: the party
; gets priority 2 there on level 1, else 3); also while he steps on or off it.
; Until 2026-12-27 the walkway over Baron's gate hid him. (dp $0600, the
; field's db; a8, i16, b = 0; keeps nothing)
.proc Over9
        lda     $d2                     ; his level
        lsr
        bcc     No
        lda     f:F9_GFX                ; (the SNES's own maps have no such layer)
        beq     No
        lda     $a1                     ; the cell
        and     #$07
        cmp     #$05
        beq     Up
        lda     $ab                     ; the one he goes to
        beq     No
        asl
        tay
        lda     a:$06a1,y
        and     #$07
        cmp     #$05
        bne     No
Up:     lda     #$30
        ora     a:$0473
        sta     a:$0473
        lda     #$30
        ora     a:$0477
        sta     a:$0477
        lda     #$30
        ora     a:$04f3
        sta     a:$04f3
        lda     #$30
        ora     a:$04f7
        sta     a:$04f7
No:     rtl
.endproc
.export Over9

; [ field nmi: the map in blocks, a := hMOSAIC ]
; As on Advance: $c2 (someone is poisoned) at every step, $c1 (hot ground) for
; the first 11 pixels of one; the blocks go by the pixels of the step he has
; done: 0-4 and back to 0, twice, + 1. (Until 2026-12-28 the SNES's: blocks by
; the clock for poison, the map's colours turned around on hot ground.)
; dp $0600, db 0, a8
.proc Mosaic9
        lda     $c1
        ora     $c2
        beq     No
        lda     $ab                     ; he walks,
        beq     Off
        lda     $d9                     ; no wipe, no event, on foot
        ora     $b1
        ora     a:$1704
        bne     No
        lda     $5a                     ; pixels into the cell: right, down
        ora     $5c
        and     #$0f
        sta     $77
        lda     $ab                     ; 1 up, 2 right, 3 down, 4 left
        and     #$03
        cmp     #$02
        bcs     :+
        lda     #$10                    ; up, left: from the other side
        sec
        sbc     $77
        and     #$0f
        sta     $77
:       lda     $c2
        bne     :+
        lda     $77
        cmp     #$0c
        bcs     Off
:       lda     $77
        and     #$07
        cmp     #$05
        bcc     :+
        eor     #$07                    ; 5, 6, 7: 3, 2, 1
        inc
:       asl4
        ora     #$03
        sta     $77
        rtl
Off:    lda     #$03
        sta     $77
No:     lda     $77
        rtl
.endproc
.export Mosaic9

.proc CopyLong9
        ldy     #0
:       lda     [$18],y
        sta     [$1b],y
        iny
        cpy     $1e
        bne     :-
        rts
.endproc

; ------------------------------------------------------------------------------

; [ unpack an LZSS blob to UNPACK9 ] (a8, i16; dp $18-$1e)

; At: x = offset of the blob's 24-bit pointer in F9_EXT; Unpack9: [$18].
; The map graphics, tile set and layout are packed (tools/lzss9.py): a
; 16-bit size, then a flag byte (bit 0 first) per 8 items, flag 1 = a
; literal, 0 = a word w: (w >> 12) + 3 bytes from (w & $fff) + 1 back.
; UNPACK9 is the load-time temp of the vanilla layout decoder (the world
; map's mode 7 tables). Returns x = the size.

UNPACK9         = $7f0000

.a8
.i16
.proc Unpack9
At:     lda     f:F9_EXT,x
        sta     $18
        lda     f:F9_EXT+1,x
        sta     $19
        lda     f:F9_EXT+2,x
        sta     $1a
Go:     phb
        lda     #^UNPACK9
        pha
        plb
        longa
        lda     [$18]
        sta     $1b                     ; size
        shorta
        ldy     #2
        ldx     #0
Group:  cpx     $1b
        bcs     Done
        lda     [$18],y
        iny
        sta     $1d                     ; flags
        lda     #8
        sta     $1e
Item:   cpx     $1b
        bcs     Done
        lsr     $1d
        bcc     Match
        lda     [$18],y
        iny
        sta     a:.loword(UNPACK9),x
        inx
        bra     Next
Match:  longa
        lda     [$18],y
        iny
        iny
        phy                             ; stream position
        txy                             ; y = destination
        pha                             ; w
        and     #$0fff
        eor     #$ffff                  ; -(distance)
        phy
        clc
        adc     1,s
        ply
        tax                             ; x = source
        pla
        xba
        and     #$00f0
        lsr4
        inc2                            ; count - 1 = (w >> 12) + 2
        mvn     #^UNPACK9,#^UNPACK9     ; ascending: overlaps repeat
        tyx
        ply
        shorta
Next:   dec     $1e
        bne     Item
        bra     Group
Done:   plb
        rts
.endproc

; [ [$18] = UNPACK9 ]

.a8
.i16
.proc SrcUnpacked
        ldx     #.loword(UNPACK9)
        stx     $18
        lda     #^UNPACK9
        sta     $1a
        rts
.endproc

; ------------------------------------------------------------------------------

; [ copy the tile formation and properties to FORM9 / PROP9 ] (a8, i16)

; vanilla: 4 planes of $100 from MapTileset + tileset * $400 (the planes
; $200 apart) and $100 bytes of MapTileProp; new map: its tile set as is.

.proc CopyTileset
        lda     f:F9_GFX
        bne     New
        lda     #.bankbyte(MapTileset)
        sta     $1a
        lda     $0fdd                   ; tileset
        asl2
        clc
        adc     #>MapTileset
        sta     $19
        lda     #<MapTileset
        sta     $18
        ldx     #.loword(FORM9)
        stx     $1b
        lda     #.bankbyte(FORM9)
        sta     $1d
        ldx     #$0100
        stx     $1e
        lda     #4
        pha
:       jsr     CopyLong9
        inc     $19                     ; next plane
        inc     $1c
        inc     $1c
        pla
        dec
        pha
        bne     :-
        pla
        lda     #.bankbyte(MapTileProp)
        sta     $1a
        lda     $0fdd
        clc
        adc     #>MapTileProp
        sta     $19
        lda     #<MapTileProp
        sta     $18
        bra     Prop
New:    ldx     #7                      ; tile set
        jsr     Unpack9::At
        jsr     SrcUnpacked
        ldx     #.loword(FORM9)
        stx     $1b
        lda     #.bankbyte(FORM9)
        sta     $1d
        ldx     #$0800
        stx     $1e
        jsr     CopyLong9
        longa
        lda     $18
        clc
        adc     #F9_SET_PROP
        sta     $18
        shorta
Prop:   ldx     #.loword(PROP9)
        stx     $1b
        lda     #.bankbyte(PROP9)
        sta     $1d
        ldx     #$0200
        stx     $1e
        jmp     CopyLong9
.endproc

; ------------------------------------------------------------------------------

; [ set F9_ON, F9_IDX, SUB_W, SUB_H and F9_EXT from the current map id ]

.a8
.proc F9Refresh
        php
        shorta
        longi
        phx
        phy
        ldx     $18                     ; dp temporaries $18-$1f
        phx
        ldx     $1a
        phx
        ldx     $1c
        phx
        ldx     $1e
        phx
        lda     #0
        sta     f:F9_ON
        sta     f:F9_GFX
        lda     #32
        sta     f:SUB_W
        sta     f:SUB_H
        lda     $1701
        beq     Vanilla
        lda     $1702
        sec
        sbc     #F9_FIRST
        bcc     Vanilla
        cmp     #F9_IDS
        bcs     Vanilla
        cmp     #F9_VIRT
        bne     :+
        lda     f:RUIN_SEL              ; a pool floor: its own record
        clc
        adc     #F9_VIRT
:       sta     f:F9_IDX
        longa
        and     #$00ff
        asl5
        tax
        shorta
        ldy     #0
:       lda     f:MapExt9,x
        phx
        tyx
        sta     f:F9_EXT,x
        plx
        inx
        iny
        cpy     #32
        bne     :-
        lda     f:F9_EXT
        beq     Vanilla                 ; a map the converter skipped
        sta     f:SUB_W
        lda     f:F9_EXT+1
        sta     f:SUB_H
        lda     #1
        sta     f:F9_ON
        sta     f:F9_GFX
        lda     f:F9_EXT+16             ; triggers
        sta     $18
        lda     f:F9_EXT+17
        sta     $19
        lda     f:F9_EXT+18
        sta     $1a
        longa
        lda     f:F9_EXT+19
        tax
        shorta
        jmp     Copy
; vanilla: MapTriggers1 + MapTriggersPtrs[id], up to the next pointer;
; drawn with its GBA map if MapRep9[id] (record n - 1 of RepExt9)
Vanilla:
        lda     $1701
        and     #1
        xba
        lda     $1702
        longa
        asl
        tax
        lda     f:MapRep9,x             ; words (G2: up to 384 maps)
        beq     NoRep
        dec
        asl5
        tax
        shorta
        ldy     #0
:       lda     f:RepExt9,x
        phx
        tyx
        sta     f:F9_EXT,x
        plx
        inx
        iny
        cpy     #32
        bne     :-
        lda     f:F9_EXT
        sta     f:SUB_W
        lda     f:F9_EXT+1
        sta     f:SUB_H
        lda     #1
        sta     f:F9_GFX
NoRep:  shorta
        lda     #.bankbyte(MapTriggers1)
        sta     $1a
        lda     $1701
        and     #1
        xba
        lda     $1702
        longa
        asl
        tax
        lda     f:MapTriggersPtrs+2,x
        sec
        sbc     f:MapTriggersPtrs,x
        pha
        lda     f:MapTriggersPtrs,x
        clc
        adc     #.loword(MapTriggers1)
        sta     $18
        plx
        shorta
Copy:   cpx     #TRIG_MAX
        bcc     :+
        ldx     #TRIG_MAX
:       stx     $1e
        ldx     #.loword(TRIG_RAM)
        stx     $1b
        lda     #.bankbyte(TRIG_RAM)
        sta     $1d
        ldx     $1e
        beq     :+
        jsr     CopyLong9
:       lda     f:F9_ON                 ; a vanilla map drawn from the GBA:
        bne     Tset                    ; its extra triggers (RepExt9 +16,
        lda     f:F9_GFX                ; +19) after the vanilla ones
        beq     Tset
        longa
        lda     f:F9_EXT+19
        beq     Tset16
        pha                             ; (vanilla + extra < TRIG_MAX)
        lda     #.loword(TRIG_RAM)
        clc
        adc     $1e
        sta     $1b
        lda     f:F9_EXT+16
        sta     $18
        lda     f:F9_EXT+17
        sta     $19
        pla
        sta     $1e
        shorta
        jsr     CopyLong9
Tset16: shorta
Tset:   jsr     RuinPatch9              ; the Lunar Ruins' exit 0
        jsr     CopyTileset
        longa                           ; row offsets for the npc map
        lda     f:SUB_W                 ; (no hardware multiplier: the
        and     #$00ff                  ; dialogue irq uses it)
        pha
        lda     #0
        ldx     #0
:       sta     f:F9_ROW,x
        clc
        adc     1,s
        inx2
        cpx     #128
        bne     :-
        pla
        shorta
        plx
        stx     $1e
        plx
        stx     $1c
        plx
        stx     $1a
        plx
        stx     $18
        ply
        plx
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ load map properties, tile properties and tile formation ]

; Replaces the copy in LoadSubMap: $0FDB-$0FE7, $0711 (treasures),
; $0EDB (tile properties), $7F:4800 (tile formation).

.a8
; the Hall of Prayers and the foot of Mt. Ordeals after the Giant's fall: Advance's
; own maps (tools/gba_field.py HALL). $1701, $1702, $1706, $1707: map, cell
.i16
.proc Reroute9
        lda     $1701
        lsr
        bcc     :+
        lda     $1702                   ; $133: the Hall event $F5 leads to once $48 is set.
        cmp     #$33                    ; (Until 2026-12-29 it was not known here: nobody
        bne     No                      ; could join, the Cave of Trials stayed shut)
:       lda     f:$001280+(RR_SW_FALLEN>>3)
        and     #1<<(RR_SW_FALLEN&7)
        beq     No
        lda     $1701
        lsr
        bcs     Hall
        lda     $1702
        cmp     #$17
        beq     Hall
        cmp     #$da
        beq     Hall
        cmp     #$84
        bne     No
        ldx     #RR_FOOT_OPEN           ; the path is there
        lda     f:$001280+(RR_SW_PATH>>3)
        and     #1<<(RR_SW_PATH&7)
        bne     Foot
        ldx     #RR_FOOT_SHUT           ; it is about to open
        lda     f:$001280+(RR_SW_CLOUD>>3)
        and     #1<<(RR_SW_CLOUD&7)
        beq     No
Foot:   inc     $1707
        bra     Put
Hall:   lda     f:$001800               ; (not in the prayer of the last battle)
        cmp     #$b4
        bne     :+
        lda     f:$001801
        cmp     #1
        beq     No
:       ldx     #RR_HALL
        inc     $1706
        inc     $1707
Put:    txa
        sta     $1702
        lda     #1
        sta     $1701
No:     rts
.endproc

.proc LoadMapProp9
        php
        shorta
        longi
        jsr     Reroute9
        jsl     F9Refresh
        lda     f:F9_ON
        bne     New
; vanilla: record = MapProp + id * 13
        lda     #.bankbyte(MapProp)
        sta     $1a
        longa
        lda     $1701                   ; $1701 = 0/1, $1702 = low byte
        xba
        and     #$01ff
        jsr     Mul13
        clc
        adc     #.loword(MapProp)
        sta     $18
        shorta
        jsr     CopyProp
        ldy     #13+12                  ; next map's treasure offset
        lda     [$18],y
        sec
        sbc     $0fe7
        sta     $0711
        jsl     F9Refresh               ; formation, properties, triggers
        plp
        rtl
; new map: record = MapProp9 + index * 13
New:    lda     #.bankbyte(MapProp9)
        sta     $1a
        lda     f:F9_IDX
        longa
        and     #$00ff
        jsr     Mul13
        clc
        adc     #.loword(MapProp9)
        sta     $18
        shorta
        jsr     CopyProp
        lda     f:F9_EXT+13
        sta     $0711
        lda     #0                      ; no patches yet (GBA op 6E: the
        ldx     #8                      ; entry event applies them again)
:       sta     f:PATCH_MASK,x
        dex
        bpl     :-
        lda     f:F9_EXT+22             ; entry event: run once the map is in
        sta     f:F9_PENDING            ; (field/trigger.asm, not on reloads)
        lda     f:F9_EXT+14
        sta     f:F9_PENDING+2
        jsl     F9Refresh               ; formation, properties, triggers
        plp
        rtl

; [ the Save and Load screens (menu/save9.asm): the title of the place where
;   save $1a3c, copied to $1000, was made: $0fe6 and the main menu's pair
;   $7fad8a-8b (menu/main9.asm), as the field and MenuVwfEnter set them ]

.pushseg
.segment "ex_menu2"                     ; (bank $c0 is full)
.a8
.proc SlotTitle9
        php
        shorta
        longi
        phx
        phy
        lda     #0
        sta     f:$7fad8a
        lda     #$ff                    ; no title
        sta     f:$000fe6
        lda     f:$001700
        cmp     #3
        beq     :+
        jmp     Done                    ; a world map
:
        lda     f:$001701
        beq     Vanilla
        lda     f:$001702
        sec
        sbc     #F9_FIRST
        bcc     Vanilla
        cmp     #F9_IDS
        bcs     Vanilla
        cmp     #F9_VIRT
        bne     :+
        lda     f:$001a3c               ; a pool floor: the save's RUIN_SEL
        dec
        asl3
        xba
        lda     #0
        tax
        lda     f:$702000 + $600,x
        clc
        adc     #F9_VIRT
:       longa
        and     #$00ff
        asl5
        tax
        shorta
        lda     f:MapExt9,x
        beq     Vanilla                 ; a map the converter skipped
        lda     f:MapExt9+23,x
        sta     f:$7fad8b
        lda     #1
        sta     f:$7fad8a
        bra     Done
Vanilla:
        longa
        lda     f:$001701
        xba
        and     #$01ff
        pha                             ; * 13
        asl2
        clc
        adc     1,s
        sta     1,s
        asl
        adc     1,s
        pha
        lda     f:$001701
        xba
        and     #$01ff
        asl
        sta     f:$7fad80               ; (ML_T)
        pla
        sec
        sbc     f:$7fad80
        plx
        tax
        shorta
        lda     f:MapProp+11,x
        sta     f:$000fe6
Done:   ply
        plx
        plp
        rtl
.endproc
.export SlotTitle9
.popseg

; a16 = a16 * 13
.a16
Mul13:  pha
        asl2
        clc
        adc     1,s                     ; 5x
        asl                             ; 10x
        clc
        adc     1,s
        clc
        adc     1,s
        clc
        adc     1,s                     ; 13x
        sta     1,s
        pla
        rts
.a8

CopyProp:                               ; 13 bytes [$18] -> $0fdb
        ldx     #$0fdb
        stx     $1b
        lda     #$7e
        sta     $1d
        ldx     #13
        stx     $1e
        jsr     CopyLong9
        lda     f:F9_GFX                ; a GBA picture: outside the map is
        beq     :+                      ; metatile 0 (empty), not the SNES
        lda     $0fdf                   ; tile set's fill
        and     #$80
        sta     $0fdf
:       rts

.endproc

; ------------------------------------------------------------------------------

; [ load map bg graphics ] (replaces jsl LoadBGGfx)

.a8
.proc LoadBGGfx9
        lda     f:F9_GFX
        bne     New
        jml     LoadBGGfx
New:    php
        shorta
        longi
        ldx     #2                      ; graphics
        jsr     Unpack9::At
        lda     #$80
        sta     f:$002115
        lda     #0
        sta     f:$00420b
        lda     #$01
        sta     f:$004300
        lda     #$18
        sta     f:$004301
        lda     #^UNPACK9
        sta     f:$004304
        longa
        lda     #.loword(UNPACK9)
        sta     f:$004302
        lda     f:F9_EXT+5
        sta     f:$004305
        lda     #0
        sta     f:$002116
        shorta
        lda     #1
        sta     f:$00420b
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ load map palette ] (replaces jsl LoadMapPal): BG palettes 1-7

.a8
.proc LoadMapPal9
        jsl     Clear9                  ; (mist9.asm: no mist)
        lda     f:F9_GFX
        bne     New
        jml     LoadMapPal
New:    php
        shorta
        longi
        ldx     #7                      ; tile set
        jsr     Unpack9::At
        jsr     SrcUnpacked
        longa
        lda     $18
        clc
        adc     #F9_SET_PAL
        sta     $18
        shorta
        ldx     #$0cfb
        stx     $1b
        lda     #$7e
        sta     $1d
        ldx     #$00e0
        stx     $1e
        jsr     CopyLong9
        lda     #0                      ; backdrop (colour 0): black, as
        sta     f:$7e0cdb               ; the GBA's map borders
        sta     f:$7e0cdc
        jsl     Vm9Colors               ; (its scenes tint them)
        lda     #0
        xba                             ; b = 0 for the caller
        lda     #0
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ bg tile animation of GBA-drawn maps ]

; Anim9Data (tools/gba_field.py AnimTable), referred to by F9_EXT+24
; (offset + 1, 0: none): the number of animations, then per animation its
; number of frames and 16 bytes per frame: duration, transfers (1-2), then
; 2 x (vram word address, 24-bit graphics, size). Each animation has a
; timer and a frame here; LoadBGAnimGfx9 starts them, TfrBGAnimGfx9 (nmi,
; every second frame: the durations are half of Advance's) counts down and
; sends the next frame's tiles, or colours (the towers' lights).

; (until 2026-12-21 at $7f9c64: the last cells of the map buffer $7f5c71 +
; $4000, on screen above a map's left edge: a stray tile, map $033)
ANIM9_T         = $7faf60               ; timers (8 animations)
ANIM9_F         = $7faf68               ; frames
ANIM9_N         = $7faf70               ; animations left
ANIM9_NF        = $7faf71               ; frames of this animation
ANIM9_B         = $7faf72               ; its frame 0 (Anim9Data offset)
SKY9_TALL       = $7faf74               ; Bg2Sky9: the background is 32 rows high
SKY9_AT         = $7faf75               ; 24: the background (SkyAt9), 0 none

.a8
.proc LoadBGAnimGfx9
        lda     f:F9_GFX
        bne     :+
        jml     LoadBGAnimGfx
:       jsl     FogMap9                 ; (vm9.asm: Rydia's fog on BG2)
        php
        shorta
        longi
        ldx     #0
:       lda     #1                      ; frame 0 at the next nmi
        sta     f:ANIM9_T,x
        lda     #$ff
        sta     f:ANIM9_F,x
        inx
        cpx     #8
        bne     :-
        plp
        rtl
.endproc

.a8
.proc TfrBGAnimGfx9
        lda     f:F9_GFX
        bne     New
        jml     TfrBGAnimGfx
New:    lda     $1700                   ; only on a sub-map, as TfrBGAnimGfx: the
        cmp     #3                      ; burning Mist's flames went over the
        beq     :+                      ; world's tiles in Titan's quake
        rtl
:       php
        longa
        longi
        lda     f:F9_EXT+24
        bne     :+
        plp
        rtl
:       dec
        tax
        shorta
        lda     f:Anim9Data,x
        sta     f:ANIM9_N
        inx
        ldy     #0
Anim:   lda     f:Anim9Data,x           ; frames
        sta     f:ANIM9_NF
        inx
        longa
        txa
        sta     f:ANIM9_B
        shorta
        tyx
        lda     f:ANIM9_T,x
        dec
        sta     f:ANIM9_T,x
        bne     Next
        lda     f:ANIM9_F,x             ; next frame
        inc
        cmp     f:ANIM9_NF
        bcc     :+
        lda     #0
:       sta     f:ANIM9_F,x
        longa
        and     #$00ff
        asl4
        clc
        adc     f:ANIM9_B
        tax
        shorta
        lda     f:Anim9Data,x           ; duration
        phx
        tyx
        sta     f:ANIM9_T,x
        plx
        lda     f:Anim9Data+1,x         ; transfers
        pha
        inx2
        jsr     Xfer
        pla
        cmp     #2
        bcc     Next
        longa
        txa
        clc
        adc     #7
        tax
        shorta
        jsr     Xfer
Next:   lda     f:ANIM9_NF              ; the next animation
        longa
        and     #$00ff
        asl4
        clc
        adc     f:ANIM9_B
        tax
        shorta
        iny
        lda     f:ANIM9_N
        dec
        sta     f:ANIM9_N
        beq     :+
        jmp     Anim
:       lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl

; x: a transfer (vram word address, 24-bit graphics, size) -> vram; address
; $8000 + n: colours to byte n of the palettes ($0cdb, sent at the next nmi)
Xfer:   lda     f:Anim9Data+1,x
        bpl     Tiles
        jsl     Lights9
        rts
Tiles:  lda     #$80
        sta     f:$002115
        lda     #0
        sta     f:$00420b
        lda     #$01
        sta     f:$004300
        lda     #$18
        sta     f:$004301
        lda     f:Anim9Data+4,x
        sta     f:$004304
        longa
        lda     f:Anim9Data,x
        sta     f:$002116
        lda     f:Anim9Data+2,x
        sta     f:$004302
        lda     f:Anim9Data+5,x
        sta     f:$004305
        shorta
        lda     #1
        sta     f:$00420b
        rts
.endproc

; [ bg 1 and 2's h-scroll ] (nmi; a = the shake, signed)
.pushseg
.segment "ex_portail"
.a8
.i16
.proc HScroll9
        longa
        and     #$00ff
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       pha
        clc
        adc     $5a
        shorta
        sta     f:hBG1HOFS
        xba
        sta     f:hBG1HOFS
        longa
        pla
        clc
        adc     $5e
        shorta
        sta     f:hBG2HOFS
        xba
        sta     f:hBG2HOFS
        jsl     Wave9                   ; (vm9.asm: a scene's ripple)
        jsl     Fog9
        lda     #0
        xba
        lda     #0
        rtl
.endproc
.popseg

; colours of a transfer of TfrBGAnimGfx9's (x) into the palettes at $0cdb
.pushseg
.segment "ex_portail"
.a8
.i16
.proc Lights9
        lda     #0
        sta     f:$00420b
        sta     f:$004300
        sta     f:$002183
        lda     #$80
        sta     f:$004301
        lda     f:Anim9Data+4,x
        sta     f:$004304
        longa
        lda     f:Anim9Data,x
        and     #$01ff
        clc
        adc     #$0cdb
        sta     f:$002181
        lda     f:Anim9Data+2,x
        sta     f:$004302
        lda     f:Anim9Data+5,x
        sta     f:$004305
        shorta
        lda     #1
        sta     f:$00420b
        rtl
.endproc
.popseg

; ------------------------------------------------------------------------------

; [ decode a sub-map layout ] (top of DecodeSubTilemap)

; a: layout id. Carry clear: a vanilla map (a kept). On a new map the
; layout is decoded here (carry set): id 0 = BG2, empty (metatile 0), a G2
; map's layer A (RepExt9 +13: Bg2Split9) or a G2 background (Bg2Sky9); any
; other = BG1, the map's layout at y * $100 + x, the rest the fill tile.

.a8
.proc DecodeSub9
        pha
        lda     f:F9_GFX
        bne     New
        pla
        clc
        rtl
New:    pla
        php
        shorta
        longi
        lda     f:F9_BG1                ; which layer (not the layout id:
        sta     $1c                     ; a vanilla BG1 layout can be 0)
        lda     $0fdf                   ; outside fill tile
        and     #$7f
        ldx     $1c-1                   ; (high byte = BG1 flag)
        cpx     #$0100
        bcs     :+
        lda     #0                      ; BG2: empty
:       ldx     #0
Fill:   sta     f:$7f5c71,x
        inx
        cpx     #$4000
        bne     Fill
        lda     $1c
        bne     BG1
        lda     #0
        sta     f:$7f0000+B2BIG
        sta     f:B2SKY
        jsr     B2Ptr                   ; BG2: the map's layer A
        lda     f:B2PTR
        ora     f:B2PTR+1
        ora     f:B2PTR+2
        beq     Sky
        lda     f:PAR9                  ; a floor far below stays where it is
        bne     Done                    ; (32 x 32, half the scroll: par9.asm)
        lda     #1                      ; it streams (Bg2Big; BG2 stays empty
        sta     f:$7f0000+B2BIG         ; here), on small maps too: the ring's
        bra     Done                    ; empty cells past a 32 x 32 map's edge
                                        ; are on its other side (until
                                        ; 2026-12-22 not streamed: Kaipo's inn
                                        ; lost its bedroom's floor)
Sky:    jsr     Bg2Sky9                 ; BG2: a G2 map's background
        bra     Done
BG1:    jsr     B2Ptr                   ; (this map's: the first time, before BG2, it was still the
                                        ; last map's until 2026-12-31. A state of another build, whose
                                        ; map lay elsewhere, unpacked 45 KB of nothing over $7f)
        ldx     #10                     ; layout
        jsr     Lay
        jsr     PatchAll9               ; (a reload: the patches so far)
        lda     f:B2PTR
        ora     f:B2PTR+1
        ora     f:B2PTR+2
        bne     :+
        jsr     SkyCopy                 ; a ship's sky: a copy for the menu
        bra     Done
:       jsr     Bg2Big                  ; layer A beside BG1's, BG2's ring
                                        ; (a big map streams from it, the
                                        ; menu's return redraws BG2 from it)
Done:   plp
        sec
        rtl
; a G2 background (Bg2Sky9) beside BG1's layout too: x $80-$bf of 64 rows,
; its 32 x 32 copied to 64 x 64 (B2Ring reads (x & 63, y & 63))
SkyCopy:
        jsl     SkyAt9
        bne     :+
        rts
:       lda     #1
        sta     f:B2SKY
        jsr     Bg2Sky9
        lda     #0
        sta     f:B2SKY
        ldx     #0
:       txa                             ; x $a0-$bf = x $80-$9f
        and     #$e0
        cmp     #$a0
        bne     :+
        phx
        longa
        txa
        sec
        sbc     #$0020
        tax
        shorta
        lda     f:$7f5c71,x
        plx
        sta     f:$7f5c71,x
:       inx
        cpx     #$2000                  ; rows 0-31
        bne     :--
        ldx     #$2000                  ; rows 32-63 = rows 0-31
:       txa
        and     #$c0
        cmp     #$80
        bne     :+
        phx
        longa
        txa
        sec
        sbc     #$2000
        tax
        shorta
        lda     f:$7f5c71,x
        plx
        sta     f:$7f5c71,x
:       inx
        cpx     #$4000
        bne     :--
        rts
; B2PTR: a new map's from NewBg2_9, a G2 map's from RepExt9 +13
B2Ptr:  lda     f:F9_ON
        beq     G2
        lda     #0
        xba
        lda     f:F9_IDX
        longa
        sta     $1e
        asl
        clc
        adc     $1e
        tax
        lda     f:NewBg2_9,x
        sta     f:B2PTR
        shorta
        lda     f:NewBg2_9+2,x
        sta     f:B2PTR+2
        longa
        lda     $1e
        asl
        tax
        lda     f:NewPar9,x
        sta     f:PAR9X                 ; and PAR9
        shorta
        rts
G2:     lda     f:F9_EXT+13
        sta     f:B2PTR
        lda     f:F9_EXT+14
        sta     f:B2PTR+1
        lda     f:F9_EXT+15
        sta     f:B2PTR+2
        lda     f:F9_EXT+30
        sta     f:PAR9X
        lda     f:F9_EXT+31
        sta     f:PAR9
        rts
; the layout at F9_EXT + x (W x H) to $7f5c71 + y * $100 + x
Lay:    jsr     Unpack9::At
        jsr     SrcUnpacked
        lda     f:F9_EXT+1
        sta     $1b                     ; rows
        ldx     #0
        ldy     #0
Row:    stx     $1e
        lda     f:F9_EXT
        sta     $1d                     ; columns
Col:    lda     [$18],y
        sta     f:$7f5c71,x
        inx
        iny
        dec     $1d
        bne     Col
        longa
        lda     $1e
        clc
        adc     #$0100
        tax
        shorta
        dec     $1b
        bne     Row
        rts
.endproc

; [ after a menu (MenuVwfExit; db = 0): its tiles were over all of this ]

.a8
.i16
.proc F9Menu
        jsl     F9Refresh
        lda     f:F9_GFX
        beq     :+
        ldx     $1e
        phx
        jsr     DecodeSub9::B2Ptr       ; layer A's layout: BG2 streams from it
        plx
        stx     $1e
:       rtl
.endproc

; ------------------------------------------------------------------------------

; [ G2: a ship's background on BG2 ] (DecodeSub9; a8, i16; dp $18-$1f)

; A vanilla map drawn from the GBA (F9_ON clear: on a new map +26 is the
; encounter rate) whose RepExt9 +26 points at a background
; (tools/gba_field.py BG2_REP: the sky or the underworld behind a deck, as
; the GBA draws them on BG3): width, height, then its metatiles, repeated
; over the 32 x 32 BG2 layout. 0: BG2 stays empty.

BG9_ROW         = $7f9c7c               ; the source row
BG9_N           = $7f9c7d               ; rows left
B2SKY           = $7f9fb3               ; 1: Bg2Sky9 writes its copy at x $80

; (SkyStep9, the sky's speed: ex/par9.asm)

; (Bg2Split9, BG2's scroll with a layer A: ex/par9.asm)

; ------------------------------------------------------------------------------

; G2 layers apart (B2BIG: a map with a layer A): BG2's vram is a ring of 32
; x 32 metatiles (64 x 64 tiles at $3000), so layer A streams in as BG1's
; layout does (UpdateScrollSub): a column or row of 16 metatiles when the
; party steps, 32 rows around the party when the map is drawn. Layer A is
; kept beside BG1's layout, in its unused columns: $7f5c71 + y * $100 +
; $80 + x (Bg2Big). Addresses below are in bank $7F (db = $7F).

B2BUF   = $9e80                         ; 2 lines of up to 64 tile words
B2SEG   = $9f80                         ; up to 6 runs: vmain, vram (16),
                                        ; words, buffer offset (16)
B2N     = $9fa4                         ; runs to send (TfrBg2Stream9)
B2BIG   = $9fa5                         ; 1: layer A streams on this map
B2MX    = $9fa6                         ; first metatile x, y; count
B2MY    = $9fa7
B2CNT   = $9fa8
B2I     = $9fa9
B2A     = $9faa                         ; tile along the line (x or y)
B2C     = $9fab                         ; tile across (y or x)
B2REM   = $9fac                         ; tiles left in the line
B2OFF   = $9fad                         ; buffer offset (16)
B2VM    = $9faf                         ; vmain: $80 a row, $81 a column
B2NB    = $9fb0                         ; runs being built
B2T     = $9fb1                         ; word: temporary
B2LAY   = $5c71 + $80                   ; layer A: + y * $100 + x

; [ the metatile at column a, row B2T ] (past the map's edges: what is outside
; it, not its other end, as RowIn9 in field/tilemap.asm; a floor far below goes on)
.a8
.i16
.proc B2Cell
        sta     B2T+1
        lda     a:.loword(PAR9)
        bne     In
        lda     B2T
        ora     B2T+1
        and     #$c0
        beq     In
        lda     a:.loword(PAR9X)
        rts
In:     lda     B2T
        and     #$3f
        xba
        lda     B2T+1
        and     #$3f
        tax
        lda     B2LAY,x
        rts
.endproc

; [ a row of B2CNT metatiles of layer A from (B2MX, B2MY) ] (a8 i16, db $7F)

.a8
.i16
.proc B2Row
        stz     B2I
Mt:     lda     B2MY
        sta     B2T
        lda     B2MX
        clc
        adc     B2I
        jsr     B2Cell
        longa
        and     #$00ff
        asl
        tax
        lda     B2I
        and     #$00ff
        asl2
        tay
        lda     .loword(FORM9)+$000,x   ; top line: TL TR, bottom: BL BR
        sta     B2BUF,y
        lda     .loword(FORM9)+$200,x
        sta     B2BUF+2,y
        lda     .loword(FORM9)+$400,x
        sta     B2BUF+128,y
        lda     .loword(FORM9)+$600,x
        sta     B2BUF+130,y
        shorta
        inc     B2I
        lda     B2I
        cmp     B2CNT
        bne     Mt
        lda     #$80                    ; runs along x
        sta     B2VM
        stz     B2NB
        ldy     #0
        lda     B2MY
        and     #$1f
        asl
        sta     B2C
        ldx     #0
        jsr     Line
        inc     B2C
        ldx     #128
        jsr     Line
        lda     B2NB
        sta     B2N
        rts
Line:   stx     B2OFF
        lda     B2MX
        and     #$1f
        asl
        sta     B2A
        lda     B2CNT
        asl
        sta     B2REM
        jmp     B2Runs
.endproc

; [ a column of B2CNT metatiles of layer A from (B2MX, B2MY) ]

.proc B2Col
        stz     B2I
Mt:     lda     B2MY
        clc
        adc     B2I
        sta     B2T
        lda     B2MX
        jsr     B2Cell
        longa
        and     #$00ff
        asl
        tax
        lda     B2I
        and     #$00ff
        asl2
        tay
        lda     .loword(FORM9)+$000,x   ; left column: TL BL, right: TR BR
        sta     B2BUF,y
        lda     .loword(FORM9)+$400,x
        sta     B2BUF+2,y
        lda     .loword(FORM9)+$200,x
        sta     B2BUF+128,y
        lda     .loword(FORM9)+$600,x
        sta     B2BUF+130,y
        shorta
        inc     B2I
        lda     B2I
        cmp     B2CNT
        bne     Mt
        lda     #$81                    ; runs along y (vram + 32)
        sta     B2VM
        stz     B2NB
        ldy     #0
        lda     B2MX
        and     #$1f
        asl
        sta     B2C
        ldx     #0
        jsr     Line
        inc     B2C
        ldx     #128
        jsr     Line
        lda     B2NB
        sta     B2N
        rts
Line:   stx     B2OFF
        lda     B2MY
        and     #$1f
        asl
        sta     B2A
        lda     B2CNT
        asl
        sta     B2REM
        jmp     B2Runs
.endproc

; [ cut a line (B2A, B2C, B2REM tiles from B2OFF) into runs that stay in one
;   32 x 32 tile screen; y = the run table's offset ]

.proc B2Runs
Run:    lda     B2A                     ; tiles to the screen's edge
        and     #$1f
        eor     #$1f
        inc
        cmp     B2REM
        bcc     :+
        lda     B2REM
:       sta     B2SEG+3,y               ; words
        lda     B2VM
        sta     B2SEG,y
        cmp     #$81
        beq     :+
        lda     B2A                     ; a row: x = along, y = across
        xba
        lda     B2C
        bra     :++
:       lda     B2C                     ; a column: x = across, y = along
        xba
        lda     B2A
:       xba                             ; a = x, b = y
        longa
        sta     B2T
        and     #$1f00                  ; (y & 31) * 32
        lsr3
        sta     B2SEG+1,y
        lda     B2T
        and     #$001f                  ; + (x & 31)
        clc
        adc     B2SEG+1,y
        clc
        adc     #$3000
        sta     B2SEG+1,y
        lda     B2T                     ; x & 32: the right screens
        and     #$0020
        beq     :+
        lda     B2SEG+1,y
        clc
        adc     #$0400
        sta     B2SEG+1,y
:       lda     B2T
        and     #$2000                  ; y & 32: the lower screens
        beq     :+
        lda     B2SEG+1,y
        clc
        adc     #$0800
        sta     B2SEG+1,y
:       lda     B2OFF
        sta     B2SEG+4,y
        lda     B2SEG+3,y               ; offset += words * 2
        and     #$00ff
        asl
        clc
        adc     B2OFF
        sta     B2OFF
        shorta
        lda     B2A                     ; along += words (ring of 64)
        clc
        adc     B2SEG+3,y
        and     #$3f
        sta     B2A
        lda     B2REM
        sec
        sbc     B2SEG+3,y
        sta     B2REM
        iny
        iny
        iny
        iny
        iny
        iny
        inc     B2NB
        lda     B2REM
        beq     :+
        jmp     Run
:       rts
.endproc

; [ the party steps: layer A's new column or row ] (UpdateScrollSub; a8 i16)

.proc Bg2Stream9
        php
        shorta
        longi
        lda     f:$7f0000+B2BIG
        beq     Done
        lda     f:F9_GFX
        beq     Done
        lda     $ab
        beq     Done
        phb
        lda     #$7f
        pha
        plb
        lda     #16
        sta     B2CNT
        lda     $ab
        lsr
        bcs     Vert
        lda     $ab                     ; right: x + 9, left: x - 8
        and     #$02
        beq     :+
        lda     f:$001706
        clc
        adc     #9
        bra     :++
:       lda     f:$001706
        sec
        sbc     #8
:       sta     B2MX
        lda     f:$001707
        sec
        sbc     #7
        sta     B2MY
        jsr     B2Col
        bra     Out
Vert:   lda     $ab                     ; down: y + 8, up: y - 8
        and     #$02
        beq     :+
        lda     f:$001707
        clc
        adc     #8
        bra     :++
:       lda     f:$001707
        sec
        sbc     #8
:       sta     B2MY
        lda     f:$001706
        sec
        sbc     #7
        sta     B2MX
        jsr     B2Row
Out:    plb
        lda     #0                      ; b = 0 for the caller
        xba
Done:   plp
        rtl
.endproc

; [ send the runs to vram ] (field nmi; or with the screen off)

.proc TfrBg2Stream9
        php
        shorta
        longi
        lda     f:$7f0000+B2N
        beq     Done
        phb
        lda     #$7f
        pha
        plb
        ldx     #0
Run:    lda     a:B2SEG,x
        sta     f:hVMAINC
        longa
        lda     a:B2SEG+1,x
        sta     f:hVMADDL
        lda     a:B2SEG+4,x
        clc
        adc     #B2BUF
        sta     f:$004302
        lda     a:B2SEG+3,x
        and     #$00ff
        asl
        sta     f:$004305
        shorta
        lda     #$7f
        sta     f:$004304
        lda     #$01
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     #1
        sta     f:hMDMAEN
        inx
        inx
        inx
        inx
        inx
        inx
        dec     a:B2N
        bne     Run
        lda     #$80
        sta     f:hVMAINC
        plb
Done:   plp
        rtl
.endproc

; [ layer A beside BG1's layout, and BG2's ring around the party ]
; (DecodeSub9, a big map's BG1; the screen is off)

.proc Bg2Big
        php
        shorta
        longi
        phb
        lda     #$7f
        pha
        plb
        stz     B2T                     ; columns $80-$bf of 64 rows: empty,
        lda     a:.loword(PAR9)         ; or a room's sky (PAR9X with PAR9 0)
        bne     :+
        lda     a:.loword(PAR9X)
        sta     B2T
:       ldx     #0
:       txa
        and     #$c0
        cmp     #$80
        bne     :+
        lda     B2T
        sta     $5c71,x
:       inx
        cpx     #$4000
        bne     :--
        plb
        ldx     #32                     ; layer A (W x H) at B2PTR
        jsr     Unpack9::At
        jsr     SrcUnpacked
        lda     f:F9_EXT+1
        sta     $1b                     ; rows
        ldx     #$0080
        ldy     #0
Row:    stx     $1e
        lda     f:F9_EXT
        sta     $1d
Col:    lda     [$18],y
        sta     f:$7f5c71,x
        inx
        iny
        dec     $1d
        bne     Col
        longa
        lda     $1e
        clc
        adc     #$0100
        tax
        shorta
        dec     $1b
        bne     Row
        plp
        jmp     B2Ring
.endproc

; [ BG2's ring: 32 rows of 32 metatiles of layer A around the party ] (the
; screen off: a map's load, the menu's return)

.proc B2Ring
        php
        shorta
        longi
        phb
        lda     #$7f
        pha
        plb
        lda     #32
        sta     B2CNT
        lda     f:$001706
        sec
        sbc     #16
        sta     B2MX
        lda     f:$001707
        sec
        sbc     #16
        sta     B2MY
        lda     a:.loword(PAR9)         ; a floor far below: from its own 0, 0
        beq     :+
        stz     B2MX
        stz     B2MY
:
        lda     #32
        pha
:       jsr     B2Row
        jsl     TfrBg2Stream9
        inc     B2MY
        pla
        dec
        pha
        bne     :-
        pla
        plb
        plp
        rts
.endproc

.export Bg2Stream9, TfrBg2Stream9

; [ the menu's return: BG2 again ] (FadeInMenu, a sub-map, the screen off)
; The menu draws over BG2's map in vram ($3000-$3fff): a map with layer A
; on BG2 gets it back from its copy beside BG1's layout (Bg2Big).

.proc Bg2Restore9
        php
        shorta
        longi
        lda     f:F9_GFX
        beq     Done
        lda     f:B2PTR
        ora     f:B2PTR+1
        ora     f:B2PTR+2
        bne     :+
        jsl     SkyAt9                  ; a G2 background (a ship's sky)
        beq     Done
:       jsr     B2Ring
Done:   plp
        rtl
.endproc

.export Bg2Restore9

; [ the background behind the map, repeated ] (z: none): RepExt9 +26, a new map's
; NewSky9 -> SKY9_AT (x kept)

.a8
.i16
.proc SkyAt9
        lda     f:F9_ON
        bne     New
        lda     f:F9_EXT+26
        sta     f:SKY9_AT
        lda     f:F9_EXT+27
        sta     f:SKY9_AT+1
        lda     f:F9_EXT+28
        sta     f:SKY9_AT+2
        bra     Test
New:    phx
        longa
        lda     f:F9_IDX
        and     #$00ff
        pha
        asl
        clc
        adc     1,s
        tax
        pla
        lda     f:NewSky9,x
        sta     f:SKY9_AT
        shorta
        lda     f:NewSky9+2,x
        sta     f:SKY9_AT+2
        lda     #0
        xba
        plx
Test:   lda     f:SKY9_AT
        ora     f:SKY9_AT+1
        ora     f:SKY9_AT+2
        rtl
.endproc
.export SkyAt9

.a8
.i16
.proc Bg2Sky9
        jsl     SkyAt9
        bne     :+
        rts
:       lda     f:SKY9_AT
        sta     $18
        lda     f:SKY9_AT+1
        sta     $19
        lda     f:SKY9_AT+2
        sta     $1a
        lda     [$18]
        sta     $1b                     ; width
        ldy     #1
        lda     [$18],y
        sta     $1c                     ; height
        and     #32
        sta     f:SKY9_TALL
        lda     #0
        sta     f:BG9_ROW
        lda     #32
        sta     f:BG9_N
        ldy     #2                      ; the source row's first metatile
        sty     $1e
        ldx     #0                      ; layout: y * $100 + x
        lda     f:B2SKY
        beq     Row
        ldx     #$0080                  ; (a copy beside BG1's layout)
Row:    phx
        ldy     $1e
        stz     $1d                     ; column in the source row
Col:    lda     [$18],y
        sta     f:$7f5c71,x
        inx
        iny
        inc     $1d
        lda     $1d
        cmp     $1b
        bcc     :+
        stz     $1d                     ; the row again
        ldy     $1e
:       txa
        and     #$1f
        bne     Col                     ; 32 columns
        plx
        longa
        txa
        clc
        adc     #$0100
        tax
        lda     $1b
        and     #$00ff
        clc
        adc     $1e
        sta     $1e                     ; next source row
        shorta
        lda     f:BG9_ROW
        inc
        cmp     $1c
        bcc     :+
        ldy     #2                      ; the first row again
        sty     $1e
        lda     #0
:       sta     f:BG9_ROW
        lda     f:BG9_N
        dec
        sta     f:BG9_N
        bne     Row
Done:   rts
.endproc

; ------------------------------------------------------------------------------

; [ npc map index: $3d = a * SUB_W + $3d ] (a: y, $3d: x)

.a8
.proc NPCMapIdx9
        php
        longai
        phx
        and     #$003f
        asl
        tax
        lda     $3d
        and     #$00ff
        clc
        adc     f:F9_ROW,x
        sta     $3d
        lda     #0                      ; b = 0 (callers tax/tay)
        shorta
        lda     $3d
        plx
        plp
        rtl
.endproc

; [ clear the npc map ] (a new map uses up to $0C00 bytes: no bg animation)

.a8
.proc ResetNPCMap9
        php
        shorta
        longi
        lda     #0
        ldx     #0
:       sta     f:$7f4c00,x
        inx
        cpx     #$0400
        bne     :-
        lda     f:F9_GFX                 ; new map: up to $0C00 bytes
        beq     Done
        lda     #0
:       sta     f:$7f4c00,x
        inx
        cpx     #$0c00
        bne     :-
Done:   plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ start an extended event ] (b:a: index in EvtPtr9)

; $09d3 = its address, EVT9_BANK = its bank; the loader reads the script
; through EvtByte (field/event.asm). Returns with a = b = 0: the event
; engine's vanilla code does tay/tax with 16-bit index registers after
; 8-bit loads (GetEventSwitchOffset), so b must be 0 (with b != 0 a
; switch command set nothing).

.a8
.proc EvtStart9
        php
        longai
        phx
        sta     $3d
        asl
        clc
        adc     $3d
        tax
        lda     f:EvtPtr9,x
        sta     $09d3
        shorta
        lda     f:EvtPtr9+2,x
        sta     f:EVT9_BANK
        longa
        lda     #0
        plx
        plp
        rtl
.endproc

; [ a new map's entry event ] -> v set: none pending; else b:a: the event
; of its trigger script (z set: none, then a = b = 0). For
; field/trigger.asm, a8.

.a8
.proc EntryTrig9
        jsr     TrigAgain9              ; (a trigger after a trigger)
        lda     f:F9_PENDING+2          ; trigger script + 1 (16-bit)
        xba
        lda     f:F9_PENDING
        longa
        beq     None
        dec
        pha
        shorta                          ; (F9_PENDING + 1 is F9_BG1)
        lda     #0
        sta     f:F9_PENDING
        sta     f:F9_PENDING+2
        longa
        pla
        shorta
        jsl     ExtTrigger9
        clv
        longa
        cmp     #$ffff
        bne     :+
        lda     #0                      ; none: z set, b = 0 for the field
:       shorta                          ; (sep keeps z)
        rtl
None:   shorta
        jsl     TwinCheck9              ; L/R: the twins' swap (ex/sram9.asm)
        bcc     :+
        clv
        rtl
:       sep     #$40                    ; v set
        rtl
.endproc

; [ on a new map, a trigger tile right after another one ]
; The field fires a trigger only once the player has stood on a tile with
; none ($d6, field/trigger.asm @9c07); the GBA fires the next one at once
; (the twins' pig gate (8,5) of GBA 408 is the only way to the exit (8,4)).
; Here, on a new map: while $d6 is 0, the cell the player stands on is
; noted; on any other cell, $d6 is set again (not on the same one: no
; trigger fires twice in place).

T9_SET          = $70470b               ; 1: T9_X, T9_Y hold a cell
T9_X            = $70470c
T9_Y            = $70470d

.proc TrigAgain9
        lda     f:F9_ON
        beq     Out
        lda     $d6
        bne     Unset
        lda     f:T9_SET
        beq     Mark
        lda     $1706
        cmp     f:T9_X
        bne     Moved
        lda     $1707
        cmp     f:T9_Y
        beq     Out
Moved:  lda     #1
        sta     $d6
Unset:  lda     #0
        sta     f:T9_SET
Out:    rts
Mark:   lda     $1706
        sta     f:T9_X
        lda     $1707
        sta     f:T9_Y
        lda     #1
        sta     f:T9_SET
        rts
.endproc

; [ an extended trigger record ] (x: its offset in TRIG_RAM) -> b:a: the
; event of its script (z set: none, then a = b = 0). +3: the script's low
; byte, +4 bits 0-6: its high byte (bit 7 marks the record on vanilla
; maps).

.a8
.proc RecTrig9
        lda     f:TRIG_RAM+4,x
        and     #$7f
        xba
        lda     f:TRIG_RAM+3,x
        jsl     ExtTrigger9
        longa
        cmp     #$ffff
        bne     :+
        lda     #0                      ; none: z set, b = 0 for the field
:       shorta                          ; (sep keeps z)
        rtl
.endproc

; [ run an extended trigger script ] (b:a: index in ExtTrig9) -> b:a:
; event index in EvtPtr9, or $ffff for none

; As the SNES trigger scripts: blocks of conditions ending in $ff and the
; event; a condition is n (switch n clear), $fe n (switch n set) or $fd c
; (a party member of job class c); the first block whose conditions hold
; gives the event.

.a8
.proc ExtTrigger9
        php
        shorta
        longi
        phx
        phy
        ldx     $18
        phx
        ldx     $1a
        phx
        longa
        sta     $18
        asl
        clc
        adc     $18
        tax
        lda     f:ExtTrig9Ptrs,x
        sta     $18
        shorta
        lda     f:ExtTrig9Ptrs+2,x
        sta     $1a
        ldy     #0
Cond:   lda     [$18],y
        cmp     #$ff
        beq     Found
        cmp     #$fd
        bne     :+
        iny                             ; $fd c: job class c in the party
        lda     [$18],y
        jsr     Party
        beq     Fail
        bra     Next
:       cmp     #$f9                    ; $f9-$fc m: a status test
        bcc     :+
        cmp     #$fd
        bcs     :+
        jsr     Status
        beq     Fail
        bra     Next
:       cmp     #$fe
        bne     Clear
        iny
        lda     [$18],y
        jsr     Switch
        beq     Fail                    ; not set
        bra     Next
Clear:  jsr     Switch
        bne     Fail                    ; set
Next:   iny
        bra     Cond
Fail:   lda     [$18],y                 ; skip the rest of the block
        iny
        cmp     #$ff
        bne     Fail
        iny2                            ; and its event (16-bit)
        bra     Cond
Found:  iny
        longa
        lda     [$18],y                 ; the event (16-bit)
        shorta                          ; a: low byte, b: high byte
        plx
        stx     $1a
        plx
        stx     $18
        ply
        plx
        plp
        rtl

; a: $fc / $fb m: a party member has / none has status 1 bits m ($1003),
; $fa / $f9 m: the same for status 2 ($1004; the GBA's status word is the
; two). y: at the code, then at m. z clear if the test holds.
Status: pha                             ; the code
        iny
        lda     [$18],y                 ; m
        phy
        pha
        lda     #0
        pha                             ; 1,s found, 2,s m, 3,s y, 5,s code
        ldx     #0
SSlot:  lda     a:$1000,x
        and     #$1f
        beq     SNext
        lda     5,s
        cmp     #$fb
        bcc     :+
        lda     a:$1003,x
        bra     :++
:       lda     a:$1004,x
:       and     2,s
        beq     SNext
        lda     #1
        sta     1,s
SNext:  longa
        txa
        clc
        adc     #$40
        tax
        shorta
        cpx     #$0140
        bne     SSlot
        pla
        eor     4,s                     ; found ^ code bit 0: $fc, $fa found,
        lsr                             ; $fb, $f9 not (carry: holds)
        pla
        ply
        pla
        lda     #0
        rol
        rts

; z clear if a party member has job class a ($1000 + slot * $40: +0 the
; character id, 0 for an empty slot; +1 the class)
Party:  phy
        pha                             ; 1,s: the class
        ldx     #0
Slot:   lda     a:$1000,x
        and     #$3f
        beq     :+
        lda     a:$1001,x
        cmp     1,s
        beq     Yes
:       longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Slot
        pla
        ply
        lda     #0                      ; z set: none
        rts
Yes:    pla
        ply
        lda     #1                      ; z clear
        rts

; z clear if event switch a is set
Switch: pha
        lsr3
        longa
        and     #$001f
        tax
        shorta
        pla
        and     #$07
        phy
        longa
        and     #$0007
        tay
        shorta
        lda     a:$1280,x
:       cpy     #0
        beq     :+
        lsr
        dey
        bra     :-
:       ply
        and     #$01
        rts
.endproc

; ------------------------------------------------------------------------------

; [ map exit: set $1701 for the destination ] (a: destination, kept)

; On a new map, an exit to an id below $7F goes to half F9_EXT+21 (the Cave
; of Trials leads to Mt. Ordeals, overworld half); ids $7F+ stay new maps.

.a8
.proc ExitHalf9
        pha
        lda     f:F9_ON
        beq     Done
        lda     1,s
        cmp     #F9_FIRST
        bcs     Done
        lda     f:F9_EXT+21
        sta     $1701
Done:   pla
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ encounter rate / group of the current sub-map ] (x = map id; a8)
; New maps keep theirs in MapExt9 (+26, +27): the pool floors share an id.

.proc SubRate9
        lda     f:F9_ON
        beq     :+
        lda     f:F9_EXT+26
        rtl
:       lda     f:SubBattleRate9,x
        rtl
.endproc

.proc SubGrp9
        lda     f:F9_ON
        beq     :+
        lda     f:F9_EXT+27
        rtl
:       lda     f:SubBattleGrp9,x
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ a sign on a vanilla map ] (field/npc.asm: he looks at nobody) -> a: its
; dialogue (bank 2), 0 none. The developers' in the dwarves' castle ($129).
.a8
.proc Sign9
        lda     f:$001705
        bne     No
        lda     f:F9_ON
        dec
        beq     No
        lda     f:$001701
        beq     No
        lda     f:$001702
        cmp     #$29
        bne     No
        lda     f:$001706
        cmp     #4
        bne     No
        lda     f:$001707
        cmp     #15
        bne     No
        lda     #176
        rtl
No:     lda     #0
        rtl
.endproc
.export Sign9

; [ per-run chests ] ($08fc = treasure index; a8, i16)
; Carry clear: not a pool floor (the vanilla flags apply). Carry set: a =
; the flag (check), or its old value after setting it (set); b = 0.

.proc RunChestCheck9
        jsr     RunBit
        bcc     :++
        pha
        lda     f:F9_EXT+28
        cmp     #2
        beq     Over
        pla
        and     f:RUIN_CHESTS,x
        bra     :+
Over:   pla                             ; (a vanilla map's own chests: overworld half)
        and     f:$0012a0,x
:       beq     Set
        lda     #1
Set:    sec
:       rtl
.endproc

.proc RunChestSet9
        jsr     RunBit
        bcc     :+
        pha
        lda     f:F9_EXT+28
        cmp     #2
        beq     Over
        lda     $01,s
        and     f:RUIN_CHESTS,x
        sta     $07
        pla
        ora     f:RUIN_CHESTS,x
        sta     f:RUIN_CHESTS,x
        lda     $07
        sec
:       rtl
Over:   lda     $01,s
        and     f:$0012a0,x
        sta     $07
        pla
        ora     f:$0012a0,x
        sta     f:$0012a0,x
        lda     $07
        sec
        rtl
.endproc

; -> carry set and x = byte, a = mask on a pool floor; else carry clear
.proc RunBit
        lda     f:F9_ON
        beq     No
        lda     f:F9_EXT+28
        beq     No
        lda     #0
        xba
        lda     $08fc
        lsr3
        tax
        lda     $08fc
        and     #7
        tay
        lda     #1
:       dey
        bmi     :+
        asl
        bra     :-
:       sec
        rts
No:     clc
        rts
.endproc

; ------------------------------------------------------------------------------

; Lunar Ruins floors (docs/p4_plan.md, docs/notes/lunar_ruins.md). Exit 0 of
; every ruins map leads to the next entry of the run's list: when the map
; loads, its exit 0 records (MapExt9 +30, +31) in TRIG_RAM are pointed at
; the next entry's map and arrival point (RuinArrive9); taking one commits
; the pool floor the virtual id shows (RUIN_NEXT -> RUIN_SEL).

; [ point exit 0 at the next floor ] (F9Refresh; a8, i16; dp $18-$1f free)

.proc RuinPatch9
        lda     f:F9_ON
        beq     Done
        lda     f:F9_EXT+29             ; which list (0: not a ruins map)
        beq     Done
        sta     $1f
; this map's entry
        lda     f:F9_IDX
        cmp     #F9_FORTUNE             ; (the room after floor 474's questions)
        beq     :+
        cmp     #F9_VIRT
        bcc     :++
:       lda     f:RUIN_SEL
        ora     #$80
:       sta     $18
; find it in the list
        ldx     #0
        lda     $1f
        cmp     #2
        beq     Cecil
        lda     f:RuinPlan9             ; floors
        sta     $19
        stz     $1a
:       lda     f:RUIN_LIST,x
        cmp     $18
        beq     Main
        inx
        cpx     $19                     ; (x < 256: the high byte is 0)
        bcc     :-
Done:   rts
Main:   inx
        cpx     $19
        bcs     Done                    ; the last floor
        lda     f:RUIN_LIST,x
        bra     Next
Cecil:  lda     f:RuinCPlan9
        sta     $19
        stz     $1a
        lda     #0
        xba
        lda     f:RUIN_CPOS             ; where the last way out led
        cmp     #12
        bcs     :+
        tax
        lda     f:RUIN_CLIST,x
        cmp     $18
        beq     CMain
:       ldx     #0                      ; (into the trial: its first hall)
:       lda     f:RUIN_CLIST,x
        cmp     $18
        beq     CMain
        inx
        cpx     $19
        bcc     :-
        rts
CMain:  txa
        sta     f:RUIN_CPOS
        inx
        cpx     $19
        bcs     CDone
        lda     f:RUIN_CLIST,x
; a = the next entry: its id ($1702), index, the floor the id then shows
Next:   bmi     Pool
        sta     $1a                     ; index
        clc
        adc     #F9_FIRST
        sta     $1b                     ; id
        lda     f:RUIN_SEL
        bra     :+
Pool:   and     #$7f
        pha
        clc
        adc     #F9_VIRT
        sta     $1a
        lda     #F9_FIRST+F9_VIRT
        sta     $1b
        pla
        bra     :+
CDone:  rts
:       sta     f:RUIN_NEXT
; its arrival point
        lda     #0
        xba
        lda     $1a
        longa
        sta     $1c
        asl
        adc     $1c
        tax
        shorta
        lda     f:RuinArrive9+2,x       ; dir
        asl6
        ora     f:RuinArrive9,x         ; x
        sta     $1c
        lda     f:RuinArrive9+1,x       ; y
        sta     $1d
; the records
        lda     #0
        xba
        lda     f:F9_EXT+30
        longa
        sta     $1e
        asl2
        adc     $1e
        tax                             ; record * 5
        shorta
        lda     f:F9_EXT+31
        sta     $1e
:       lda     $1b
        sta     f:TRIG_RAM+2,x
        lda     $1c
        sta     f:TRIG_RAM+3,x
        lda     $1d
        sta     f:TRIG_RAM+4,x
        inx5
        dec     $1e
        bne     :-
        rts
.endproc

; [ an exit is taken ] (x = its record * 5; keeps a, x, y)

RUIN_TMP        = $7046e0               ; 2 words: scratch

.proc RuinExit9
        php
        longa
        pha
        phx
        lda     f:F9_ON
        and     #$00ff
        beq     Done
        lda     f:F9_EXT+29
        and     #$00ff
        beq     Done
        lda     f:F9_EXT+30             ; first exit 0 record * 5
        and     #$00ff
        sta     f:RUIN_TMP
        asl2
        adc     f:RUIN_TMP
        sta     f:RUIN_TMP
        txa
        sec
        sbc     f:RUIN_TMP
        bcc     Done                    ; before them
        sta     f:RUIN_TMP
        lda     f:F9_EXT+31             ; count * 5
        and     #$00ff
        sta     f:RUIN_TMP+2
        asl2
        adc     f:RUIN_TMP+2
        cmp     f:RUIN_TMP
        beq     Done
        bcc     Done                    ; after them
        shorta
        lda     f:RUIN_NEXT             ; exit 0: the next floor
        sta     f:RUIN_SEL
        lda     f:F9_EXT+29
        cmp     #2
        bne     Done
        lda     f:RUIN_CPOS             ; of Cecil's trial
        inc
        sta     f:RUIN_CPOS
Done:   longa
        plx
        pla
        plp
        rtl
.endproc

; [ a new run: the floor lists, shuffled ] (special $BD: the entrance)

.proc RuinBuild9
        php
        shorta
        longi
        phx
        phy
; seed the random state (it keeps running between runs)
        longa
        lda     f:RUIN_RNG
        eor     $17ee
        ora     #1
        sta     f:RUIN_RNG
        shorta
; the pools to the save ram extension
        ldx     #0
:       lda     f:RuinPoolData9,x
        sta     f:RUIN_POOLS,x
        inx
        cpx     #RUIN_POOL_BYTES
        bne     :-
; shuffle each pool (Fisher-Yates)
        ldy     #0                      ; pool
Pool:   tyx
        lda     #0
        sta     f:RUIN_CUR,x
        lda     f:RuinPoolLen9,x
        sta     $07                     ; i + 1 (counts down)
Swap:   lda     $07
        cmp     #2
        bcc     NextPool
        jsr     Rand                    ; a = rand % (i + 1)
        sta     $06                     ; j
        dec     $07                     ; i
        lda     f:RuinPoolOfs9,x
        clc
        adc     $06
        sta     $06                     ; ofs + j
        lda     f:RuinPoolOfs9,x
        clc
        adc     $07
        sta     $05                     ; ofs + i
        phx
        lda     #0
        xba
        lda     $05
        tax
        lda     f:RUIN_POOLS,x
        pha
        lda     $06
        tax
        lda     f:RUIN_POOLS,x
        pha
        lda     $05
        tax
        pla
        sta     f:RUIN_POOLS,x
        lda     $06
        tax
        pla
        sta     f:RUIN_POOLS,x
        plx
        bra     Swap
NextPool:
        iny
        cpy     #11
        bne     Pool
; the lists
        ldx     #0
:       lda     f:RuinPlan9+1,x
        jsr     Entry
        sta     f:RUIN_LIST,x
        inx
        txa
        cmp     f:RuinPlan9
        bne     :-
        ldx     #0
:       lda     f:RuinCPlan9+1,x
        jsr     Entry
        sta     f:RUIN_CLIST,x
        inx
        txa
        cmp     f:RuinCPlan9
        bne     :-
; per-run state: chests, and event switches $A0-$DF (the GBA's per-run
; flags, tools/gba_script.py)
        lda     #0
        ldx     #31
:       sta     f:RUIN_CHESTS,x
        dex
        bpl     :-
        ldx     #7
:       sta     f:$7e1280+$a0/8,x
        dex
        bpl     :-
        sta     f:RUIN_SEL
        sta     f:RUIN_NEXT
        jsr     RuinPatch9              ; this map's exit 0 (the entrance)
        ply
        plx
        plp
        rtl

; plan byte -> list entry (a pool's next one); keeps x
Entry:  cmp     #$c0
        bcc     :+
        phx
        and     #$3f
        tax
        lda     f:RUIN_CUR,x
        pha
        inc
        sta     f:RUIN_CUR,x
        pla
        clc
        adc     f:RuinPoolOfs9,x
        tax
        lda     f:RUIN_POOLS,x
        plx
:       rts

; a = random % $07 (a8; keeps x)
Rand:   longa
        lda     f:RUIN_RNG              ; xorshift (7, 9, 8)
        asl7
        eor     f:RUIN_RNG
        sta     f:RUIN_RNG
        lsr8
        lsr
        eor     f:RUIN_RNG
        sta     f:RUIN_RNG
        asl8
        eor     f:RUIN_RNG
        sta     f:RUIN_RNG
        and     #$00ff
        shorta
:       cmp     $07
        bcc     :+
        sec
        sbc     $07
        bra     :-
:       rts
.endproc

; ------------------------------------------------------------------------------

; The cleared game (docs/p4_plan.md R3): after the credits come the moon, the
; doors' messages and the save page (ex/clear9.asm), with the GBA's flags:
; cleared (0x988) and "Zeromus beaten with X" (0x989-0x991) for the party.

SW_CLEARED      = $60                   ; event switches (tools/gba_events.py)

; [ moon world entrance: a = destination ] -> carry set: closed

; (first Cid's trial: ex/cid9.asm)
.proc RuinGate9
        jsl     CidGate9
        bcc     :+
        rtl
:       cmp     #$88                    ; the Lunar Ruins' entrance ($188)
        bne     Open
        pha
        lda     f:$7e1700
        cmp     #2                      ; (the moon)
        bne     :+
        lda     f:$7e1280+SW_CLEARED/8
        and     #1 << (SW_CLEARED & 7)
        bne     :+
        pla
        sec
        rtl
:       pla
Open:   clc
        rtl
.endproc

.pushseg
.segment "ex_verse"                     ; (room there)

; [ the credits are over ] (special $39; a8, i16)

.proc ClearedGame9
        php
        longi
        phx
        phy
        longa                           ; the doors open before (ex/clear9.asm)
        lda     #0
        sta     f:CLR9_SEEN
        lda     f:$7e1280+SW_CLEARED/8  ; (switches $60-$69)
        tay
        ldx     #0
Seen:   tya
        lsr
        tay
        bcc     :+
        lda     f:DoorOf9,x
        ora     f:CLR9_SEEN
        sta     f:CLR9_SEEN
:       inx2
        cpx     #20
        bne     Seen
        shorta
        lda     #0
        sta     f:CLR9_SLOT
        sta     f:CLR9_NO
        lda     #$5a                    ; (ex/vm9.asm V_CLR)
        sta     f:$7059ee
        lda     f:$7e1280+SW_CLEARED/8
        ora     #1 << (SW_CLEARED & 7)
        sta     f:$7e1280+SW_CLEARED/8
        lda     f:$7e128a               ; the coronation is over: the guards of
        and     #<~(1 << 6)             ; event switch $56 (field/sprite.asm)
        sta     f:$7e128a               ; stood in every map, and the party was
        lda     #0                      ; not seen (event command $c8: dp $d3)
        sta     f:$7e06d3
        ldx     #0                      ; the party: who beat Zeromus
Slot:   lda     #0                      ; (b = 0 for tax)
        xba
        lda     f:$7e1000,x
        and     #$1f
        phx
        tax
        lda     f:CharBeat9,x
        beq     :+
        jsr     SetSw
:       plx
        longa
        txa
        clc
        adc     #$40
        tax
        shorta
        cpx     #$0140
        bne     Slot
        lda     f:CLR9_SEEN             ; the event goes on with this one: the
        lsr                             ; first time with the moon
        bcs     :+
        lda     #>EV9_ENDING_CLEAR
        xba
        lda     #<EV9_ENDING_CLEAR
        bra     :++
:       lda     #>EV9_CLEAR_TEXT
        xba
        lda     #<EV9_CLEAR_TEXT
:       jsl     EvtStart9
        ply
        plx
        plp
        rtl

; switches $60-$69 (cleared, "Zeromus beaten with ...") -> the door's bit
DoorOf9:
        .word   1, 2, 4, 8, $100, $40, $80, $80, $20, $10

; set event switch a (b = 0)
SetSw:  pha
        lsr3
        tax
        pla
        and     #7
        tay
        lda     #1
:       dey
        bmi     :+
        asl
        bra     :-
:       ora     f:$7e1280,x
        sta     f:$7e1280,x
        rts
.endproc

; character id -> "Zeromus beaten with" switch (0: none): Kain 2/20,
; Rydia 3/17, Edward 5, Rosa 6/16, Yang 7, Palom 8, Porom 9, Cid 14, Edge 18
CharBeat9:
        .byte   0, 0, $61, $63, 0, $64, $62, $65, $66, $67, 0, 0, 0, 0, $68, 0
        .byte   $62, $63, $69, 0, $61, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0

.popseg
.export RuinGate9, ClearedGame9

; [ special $bb: the map's entry script runs again once the event is over
; (a GBA map script starts over after a battle); $bc: a trial starts (its
; switches $a0-$df cleared); $bd: a new run (RuinBuild9) ]

.proc RuinSpecial9
        cmp     #$a6
        bcs     :+
        sbc     #$71                    ; (carry clear: n - $72)
        jml     Patch9                  ; $72-$a5: a map patch (GBA op 6E)
:       cmp     #$a8
        bcs     :+
        jml     Float9                  ; $a6 / $a7: float on / off
:       bne     :+
        jml     TrialRestore9           ; $a8: a full restore (ex/sram9.asm)
:       cmp     #$a9
        bne     :+
        jml     RandJump9               ; $a9: a random warp
:       cmp     #$ac
        bcs     :+
        jml     SwSkip9                 ; $aa / $ab: if a switch is set / clear
:       bne     :+
        jml     F7Hi9                   ; $ac: the next $f7 asks for $100 + n
:       cmp     #$ad
        bne     :+
        jml     F7Br9                   ; $ad: and has a fail branch
:       cmp     #$ae
        bne     :+
        jml     Back9                   ; $ae: a step back
:       cmp     #$b7
        bcs     @twin
        cmp     #$b0                    ; $af-$b5: after THE END (ex/clear9.asm;
        bcs     :+                      ; $b1, $b3: field/special.asm)
        jml     ClearMoon9
:       bne     :+
        jml     ClearSeal9
:       cmp     #$b2
        bne     :+
        jml     ClearAsk2_9
:       cmp     #$b4
        bne     :+
        jml     ClearAsk9
:       cmp     #$b5
        bne     :+
        jml     ClearBlack9
:       jml     CidStart9               ; $b6: Cid's trial (ex/cid9.asm)
@twin:
        cmp     #$b9
        beq     Yes                     ; $b9: a script's question: yes
        bcs     :+
        sbc     #$b6                    ; (carry clear: n - $b7)
        jml     TwinDest9               ; $b7/$b8: the other twin (ex/sram9.asm)
:       cmp     #$ba
        bne     :+
        jml     TrialAdd9               ; (ex/sram9.asm)
:       cmp     #$bd
        bne     :+
        jml     RuinBuild9
:       cmp     #$bb
        bne     :++
        lda     f:F9_ON                 ; (F9_EXT holds the last new map's)
        beq     :+
        lda     f:F9_EXT+22
        sta     f:F9_PENDING
        lda     f:F9_EXT+14
        sta     f:F9_PENDING+2
:       rtl
:       php
        shorta
        phx
        ldx     #7
        lda     #0
:       sta     f:$7e1280+$a0/8,x
        dex
        bpl     :-
        plx
        plp
None:   rtl
Yes:    lda     #1
        sta     f:V_RES | $700000       ; (ex/vm9.asm)
        rtl
.endproc

; [ special $a6 / $a7: the party floats / stops floating ] (GBA ops 95 / 8D
; with status 0x4000: status 2 bit $40)

; [ special $a9: FD $A9 n L, then n alternatives of L bytes: the event
; goes on with a random one (GBA op 96, a random warp) ]

; The event loader copies a command at a time from the script ($09d3, now
; past this command): moving $09d3 skips script bytes.

.a8
.proc RandJump9
        php
        longai
        phx
        lda     f:$0009d3
        tax
        shorta
        lda     f:EVT9_BANK
        beq     Done                    ; (an extended event only)
        phb
        pha
        plb
        lda     a:$0001,x
        xba                             ; b = L
        lda     a:$0000,x               ; a = n
        plb
        pha                             ; 2,s: n
        xba
        pha                             ; 1,s: L
        longa                           ; a random byte (as Rand)
        lda     $78
        and     #$00ff
        tax
        shorta
        inc     $78
        lda     f:RNGTbl,x
Mod:    cmp     2,s                     ; mod n
        bcc     :+
        sbc     2,s
        bra     Mod
:       xba                             ; b = r
        lda     #2                      ; a = 2 + r * L
Mul:    xba
        beq     :+
        dec     a
        xba
        clc
        adc     1,s
        bra     Mul
:       xba
        longa
        and     #$00ff
        clc
        adc     f:$0009d3
        sta     f:$0009d3
        shorta
        pla
        pla
Done:   plx
        plp
        rtl
.endproc

; [ special $aa / $ab: FD $AA s L: the next L script bytes run only if
; switch s is set ($ab: clear) (GBA op 25: a variable's test) ]

.a8
.proc SwSkip9
        php
        shorta
        longi
        phx
        phy
        pha                             ; 3,s: $aa / $ab
        longa
        lda     f:$0009d3
        tax
        shorta
        lda     f:EVT9_BANK
        beq     Out
        phb
        pha
        plb
        lda     a:$0001,x
        xba                             ; b = L
        lda     a:$0000,x               ; a = s
        plb
        pha                             ; 2,s: s
        xba
        pha                             ; 1,s: L
        lda     2,s
        lsr3
        longa
        and     #$001f
        tax
        shorta
        lda     2,s
        longa
        and     #$0007
        tay
        shorta
        lda     f:$7e1280,x
:       cpy     #0
        beq     :+
        lsr
        dey
        bra     :-
:       and     #$01
        sta     2,s                     ; the switch
        lda     3,s                     ; the special
        and     #$01
        eor     2,s
        beq     Skip                    ; $aa and clear, $ab and set: skip
        lda     #2
        bra     Add
Skip:   lda     1,s
        clc
        adc     #2
Add:    longa
        and     #$00ff
        clc
        adc     f:$0009d3
        sta     f:$0009d3
        shorta
        pla
        pla
Out:    pla
        ply
        plx
        plp
        rtl
.endproc

; [ special $ae: a step back: FD $AE, then C8 C2 C9 FF, C8 C3 C9 FF, C8 C0
; C9 FF, C8 C1 C9 (FF): the one opposite the party's facing ($1705) runs,
; walking through (a lock it walked into) ]

.proc Back9
        php
        longa
        lda     f:$001705
        and     #$0003
        asl
        asl
        clc
        adc     f:$0009d3
        sta     f:$0009d3
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

.proc Float9
        php
        shorta
        longi
        phx
        ldx     #0
Slot:   cmp     #$a6
        bne     Off
        pha
        lda     a:$1004,x
        ora     #$40
        bra     Set
Off:    pha
        lda     a:$1004,x
        and     #$bf
Set:    sta     a:$1004,x
        pla
        pha
        longa
        txa
        clc
        adc     #$40
        tax
        shorta
        pla
        cpx     #$0140
        bne     Slot
        lda     #1                      ; the party's sprites (as $e3/$e4)
        sta     $cc
        plx
        plp
        rtl
.endproc

.export RuinBuild9, RuinExit9, RuinSpecial9

; ------------------------------------------------------------------------------

; Map patches (GBA op 6E: tiles of a GBA layer replaced; tools/gba_field.py
; gives each patched cell its metatile): PatchPtr9 by new map index, each
; map's patches in order: n, then n cells x, y, metatile. Special $72 + k
; applies patch k of the current map (layout and, on screen, VRAM: the
; chest/door transfer, a cell a frame) and marks it in PATCH_MASK, which
; LoadMapProp9 clears for a new map and DecodeSub9 applies again after a
; reload (layout only).

PATCH_MASK      = $7046fc               ; 9: patches applied (EXT9 + $6fc)
P9_K            = $704705               ; scratch: patch, cells left, cell
P9_N            = $704706
P9_X            = $704707
P9_Y            = $704708
P9_M            = $704709
P9_DRAW         = $70470a

; [ special $72 + a: apply patch a ]

.proc Patch9
        php
        shorta
        longi
        phx
        phy
        pha
        jsr     PatchBit9               ; x: its byte, a: its bit
        ora     f:PATCH_MASK,x
        sta     f:PATCH_MASK,x
        lda     f:V_LOADING | $700000   ; (a map that is about to show)
        eor     #1
        tax
        pla                             ; x 1: on screen too
        jsr     PatchOne9
        ply
        plx
        plp
        rtl
.endproc

; [ the layout: every patch in PATCH_MASK ] (DecodeSub9; a8, i16)

.proc PatchAll9
        lda     #0
Next:   sta     f:P9_K
        pha
        jsr     PatchBit9
        and     f:PATCH_MASK,x
        beq     :+
        pla
        pha
        ldx     #0                      ; layout only
        jsr     PatchOne9
:       pla
        inc
        cmp     #72
        bne     Next
        rts
.endproc

; [ patch a of the current new map; x: 1 = also on screen ]

.proc PatchOne9
        sta     f:P9_K
        txa
        sta     f:P9_DRAW
        ldx     $18                     ; (dp $18-$1a kept)
        phx
        lda     $1a
        pha
        lda     #0
        xba
        lda     f:F9_IDX                ; PatchPtr9 + index * 3
        longa
        sta     $18
        asl
        clc
        adc     $18
        tax
        shorta
        lda     f:PatchPtr9,x
        sta     $18
        lda     f:PatchPtr9+1,x
        sta     $19
        lda     f:PatchPtr9+2,x
        sta     $1a
        ora     $19
        ora     $18
        beq     Done                    ; no patches here
        ldy     #0
Skip:   lda     f:P9_K                  ; skip k patches
        beq     Apply
        dec
        sta     f:P9_K
        lda     [$18],y                 ; n cells: 1 + 3n bytes
        sta     f:P9_N
        asl
        clc
        adc     f:P9_N
        inc
        longa
        and     #$00ff
        sta     f:P9_N
        tya
        clc
        adc     f:P9_N
        tay
        shorta
        bra     Skip
Apply:  lda     [$18],y
        iny
        sta     f:P9_N
Cell:   lda     f:P9_N
        beq     Done
        dec
        sta     f:P9_N
        lda     [$18],y
        sta     f:P9_X
        iny
        lda     [$18],y
        sta     f:P9_Y
        iny
        lda     [$18],y
        sta     f:P9_M
        iny
        phy
        lda     f:P9_Y                  ; layout: $7f5c71 + y * $100 + x
        xba
        lda     f:P9_X
        tax
        lda     f:P9_M
        sta     f:$7f5c71,x
        lda     f:P9_DRAW
        beq     :+
        jsr     PatchDraw9
:       ply
        bra     Cell
Done:   pla
        sta     $1a
        plx
        stx     $18
        lda     #0
        xba
        rts
.endproc

; [ a patched cell on screen: P9_X, P9_Y, P9_M ] (as a chest opens:
; GetBG1VRAMPtr, GetTreasureTiles, TfrChestDoor in the next nmi)

.proc PatchDraw9
        longa
        lda     $5a                     ; the bg1 scroll: its left column
        lsr4
        shorta
        sta     f:P9_K
        lda     f:P9_X
        sec
        sbc     f:P9_K
        inc                             ; -1..16 -> 0..17
        and     #$7f                    ; (the scroll is 11 bits)
        cmp     #18
        bcs     Off1
        longa
        lda     $5c                     ; its top row
        lsr4
        shorta
        sta     f:P9_K
        lda     f:P9_Y
        sec
        sbc     f:P9_K
        inc                             ; -1..14 -> 0..15
        and     #$7f                    ; (above the map's edge too: until
                                        ; 2026-12-25 not drawn there)
        cmp     #16
        bcc     :+
Off1:   rts
:       ldx     #0                      ; the previous one sent
:       lda     $d4
        beq     :+
        dex
        bne     :-
:       lda     #0                      ; vram: $1800 + (y & $0f) * $40 +
        xba                             ; (x & $0f) * 2 + (x & $10) * $40
        lda     f:P9_Y
        and     #$0f
        longa
        asl6
        sta     f:$0006fe
        shorta
        lda     f:P9_X
        and     #$0f
        asl
        longa
        and     #$00ff
        clc
        adc     f:$0006fe
        sta     f:$0006fe
        shorta
        lda     f:P9_X
        and     #$10
        beq     :+
        lda     f:$0006ff
        clc
        adc     #$04
        sta     f:$0006ff
:       lda     f:$0006ff
        clc
        adc     #$18
        sta     f:$0006ff
        lda     #0
        xba
        lda     f:P9_M                  ; its four tiles
        longa
        asl
        tax
        lda     f:FORM9+$000,x
        sta     f:$000700
        lda     f:FORM9+$200,x
        sta     f:$000702
        lda     f:FORM9+$400,x
        sta     f:$000704
        lda     f:FORM9+$600,x
        sta     f:$000706
        shorta
        lda     #1
        sta     $d4
        ldx     #0                      ; sent before the next cell
:       lda     $d4
        beq     Off
        dex
        bne     :-
        stz     $d4
Off:    rts
.endproc

; [ patch a -> x: its PATCH_MASK byte, a: its bit ] (y changed; as
; ex/sram9.asm TrialBit9, which is in another bank)

.proc PatchBit9
        pha
        lda     #0
        xba
        pla
        pha
        lsr3
        tax
        pla
        and     #7
        tay
        lda     #1
:       dey
        bmi     :+
        asl
        bra     :-
:       rts
.endproc

.export Patch9

; [ door check ] (MovePlayer) a8: A = the metatile the party steps into (up
; or down) -> Z set if it is a door, DOOR9_OPEN = its open metatile
; (GetDoorTiles). Vanilla maps: $70 and $71 both open as $6F. A vanilla map
; drawn from the GBA (G2) has n door pairs (RepExt9 +29), a new map four
; ($70-$73 are kept for doors there): $70 + i opens as $6F - i, i < n,
; each the GBA's own closed and open door pictures (tools/gba_field.py
; DOOR_IDS, DOOR_OPEN; GBA exit records +8).

DOOR9_OPEN      = $7fcba5               ; the door being opened

.a8
.proc IsDoor9
        sec
        sbc     #$70
        bcc     No
        cmp     #4
        bcs     No
        pha                             ; i
        lda     f:F9_ON
        bne     New
        lda     f:F9_GFX
        bne     G2
        pla                             ; vanilla: $70, $71
        cmp     #2
        bcs     No
        lda     #$6f
        bra     Yes
New:    lda     #4                      ; n
        bra     :+
G2:     lda     f:F9_EXT+29
:       sec
        sbc     1,s                     ; n - i
        beq     No1
        bcc     No1
        pla
        eor     #$ff                    ; $6f - i
        clc
        adc     #$70
Yes:    sta     f:DOOR9_OPEN
        lda     #0
        rtl
No1:    pla
No:     lda     #1
        rtl
.endproc

.export IsDoor9, DOOR9_OPEN

; [ map dialogue on a new map ] (GetDlgPtr0) -> carry set: started
; (VwfStartMap takes the map's own table; the vanilla table has no entry for
; ids $17F+, and scanning it for the string could take very long)

.proc DlgPtrNew9
        lda     f:F9_ON
        bne     :+
        clc
        rtl
:       stz     $dd
        jsl     VwfStartMap
        sec
        rtl
.endproc

.export SubRate9, SubGrp9, RunChestCheck9, RunChestSet9, RUIN_SEL, RUIN_CHESTS, DlgPtrNew9

.export ExitHalf9, TRIG_RAM, FORM9, PROP9, EVT9_BANK, F9_PENDING
.export EvtStart9, ExtTrigger9, EntryTrig9, RecTrig9
.export SubBattleRate9, SubBattleGrp9, SubBattles9, SubBattlesHi9
.export HScroll9
.export LoadMapProp9, LoadBGGfx9, LoadMapPal9, LoadBGAnimGfx9, TfrBGAnimGfx9
.export DecodeSub9, NPCMapIdx9, ResetNPCMap9, F9Refresh
.export F9_ON, SUB_W, SUB_H, F9_ROW, F9_GFX, F9_BG1

        .include "../build/u/field9.asm"
