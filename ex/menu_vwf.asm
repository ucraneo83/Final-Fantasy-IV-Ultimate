; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/menu_vwf.asm                                                      |
; |                                                                            |
; | description: proportional menu text in the GBA 8-pixel font (P1 V3)       |
; +----------------------------------------------------------------------------+

; The menu's string routine (DrawTextString, menu.asm) comes here
; (MenuVwfStr). A string is cut into pieces at double spaces (a double space
; keeps the 8x8 grid, so columns stay lined up); each piece is drawn in the
; GBA thin font into its own run of tiles from the pool of its BG, and those
; tile ids go where the 8x8 characters went (main row; the Japanese mark row
; above stays blank). A piece never uses more cells than its characters
; would have in the 8x8 font, nor more than the "$02, n" fit code allows.
;
; Pool: BG tile ids 256-767 (vram $2800-$37ff; the four BGs share the
; character base $2000). $2800-$2fff is the field's BG3 map (cleared on
; exit), $3000-$37ff half of its BG2 map (saved on entry, restored on exit:
; MenuVwfEnter / MenuVwfExit). Each BG has its own part, freed when that
; BG's buffer is cleared (MenuVwfClear):
;   BG1 (lists)  256-575, BG2 576-639, BG4 640-703, BG3 704-767.
; A run belongs to the buffer cell it was drawn for: the same text drawn
; again there reuses it (no tiles sent); other text there reuses its tiles
; if it needs no more. Tiles are drawn into a WRAM mirror of the pool and
; sent by MenuVwfFlush (before each TfrVRAM): all at once with the screen
; off, else up to MV_BUDGET bytes a vblank.
;
; Codes: $00 end, $01 newline + 2-byte position (DrawPosText), $02 n fit,
; $ff space; codes with a GBA glyph (menu_glyph.bin) are drawn
; proportionally; any other code is a fixed 8x8 tile (icons, symbols).

MV_POOL0        = $0100                 ; first pool tile id
MV_TILES        = 512
MV_BUDGET       = $0200                 ; bytes a vblank with the screen on
MV_MAGIC        = $4d56                 ; mv_active while the menu runs
MV_MAXLEN       = 64
MV_CACHE        = 48                    ; cache entries per BG
MV_BLOCK        = 32                    ; pool block (tiles)
MV_BLOCKS       = 16

; bank $7f (the menu does not use it; the field's data stays below $a000)
MV_SAVE         = $7fb000               ; vram $3000-$37ff (4 KB)
MV_STAGE        = $7fc000               ; pool tiles, 16 bytes each (8 KB)
MV_RAM          = $7fe000
; absolute in bank $7f (used with db = $7f)
mv_next         = $e000                 ; 4 x 2: next free tile per BG
mv_cur          = $e1e0                 ; 4 x 2: current block per BG ($ffff none)
mv_block        = $e800                 ; 16 x 2: owner of each block (BG part * 2, $ffff free)
mv_qn           = $e008                 ; 2: queued runs
mv_q            = $e010                 ; 64 x 4: tile, count
mv_str          = $e110                 ; MV_MAXLEN x 2: the piece (GBA codes)
mv_len          = $e190                 ; 2: codes in the piece
mv_cells        = $e192                 ; 2: cells of the piece
mv_px           = $e194                 ; 2: width
mv_tiles        = $e196                 ; 2: tiles needed
mv_tile         = $e198                 ; 2: first tile of the run
mv_bg           = $e19a                 ; 2: BG part 0-3 (x 2)
mv_dst          = $e19c                 ; 2: buffer address (bank $7e)
mv_fit          = $e19e                 ; 2: cells allowed (0 = no limit)
mv_hash         = $e1a0                 ; 2
mv_x            = $e1a2                 ; 2: pen x
mv_srcbank      = $e1a4                 ; 2: source bank of the string
mv_used         = $e1a6                 ; 2: cells used by this string so far
mv_active       = $e1a8                 ; 2: MV_MAGIC between enter and exit
mv_ret          = $e1aa                 ; 2: source after a label ($03 n)
mv_nest         = $e1ac                 ; 2: in a label
mv_ind          = $e1ae                 ; 2: pen x at the start of a piece (0; the
                                        ; main menu's HP / MP labels: 4)
mv_tmp          = $e1b0                 ; 8: scratch
mv_attr         = $e1b8                 ; 2: name attributes
mv_nt           = $e1ba                 ; 2: name table, cells
mv_nx           = $e1bc                 ; 2: name buffer address
mv_one          = $e1be                 ; 2: one-row text (no mark row)
mv_start        = $e1d4                 ; 2: buffer address of the string start
mv_name         = $e1d8                 ; 8: character name + $00
mv_t            = $e1c0                 ; 20: render scratch
mv_cache        = $e200                 ; 4 x MV_CACHE x 8: dst, tile, n, hash
mv_map          = $e900                 ; MV_TILES: Sweep: this tile is on the BG


.a8
.i16

; ------------------------------------------------------------------------------

; [ menu entry / exit ]

; entry (after SaveDlgGfx): save vram $3000-$37ff, empty the pools.
; exit (after RestoreDlgGfx): restore it, clear $2800-$2fff (field BG3 map).
; Screen off in both.

.proc MenuVwfEnter
        php
        phb
        shorta
        longi
        lda     #0                      ; db = 0 (registers)
        pha
        plb
        lda     #$80
        sta     f:hVMAINC
        ldx     #$3000
        stx     hVMADDL
        lda     f:hRVMDATAL               ; dummy read (prefetch)
        lda     #$81                    ; vram -> wram, 2 registers
        sta     f:hDMAP0
        lda     #<hRVMDATAL
        sta     f:hDMAB0
        ldx     #.loword(MV_SAVE)
        stx     hDMAAL0
        lda     #.bankbyte(MV_SAVE)
        sta     f:hDMAAB0
        ldx     #$1000
        stx     hDMADL0
        lda     #1
        sta     f:hMDMAEN
        lda     f:$7fcba0               ; F9_ON and the new map's title (F9_EXT
        sta     f:$7fad8a               ; + 23) for the main menu's location
        lda     f:$7fcbb0+23            ; window (main9.asm): the pool's tiles
        sta     f:$7fad8b               ; go over them
        jsr     ResetAll
        longa
        lda     #MV_MAGIC
        sta     f:$7f0000+mv_active
        lda     #0
        sta     f:$7f0000+mv_ind
        shorta
        plb
        plp
        rtl
.endproc

.proc MenuVwfExit
        php
        phb
        shorta
        longi
        lda     #0                      ; db = 0 (registers)
        pha
        plb
        lda     #$80
        sta     f:hVMAINC
        ldx     #$3000
        stx     hVMADDL
        lda     #$01
        sta     f:hDMAP0
        lda     #<hVMDATAL
        sta     f:hDMAB0
        ldx     #.loword(MV_SAVE)
        stx     hDMAAL0
        lda     #.bankbyte(MV_SAVE)
        sta     f:hDMAAB0
        ldx     #$1000
        stx     hDMADL0
        lda     #1
        sta     f:hMDMAEN
        ldx     #$2800                  ; clear the field's BG3 map
        stx     hVMADDL
        lda     #$09                    ; fixed source
        sta     f:hDMAP0
        ldx     #.loword(Zero)
        stx     hDMAAL0
        lda     #.bankbyte(Zero)
        sta     f:hDMAAB0
        ldx     #$1000
        stx     hDMADL0
        lda     #1
        sta     f:hMDMAEN
        jsr     ResetAll                ; nothing left queued
        longa
        lda     #0
        sta     f:$7f0000+mv_active
        sta     f:$7fca88               ; the stage lies over the field's FLD_ID8,
        sta     f:$7fca8a               ; FLD_T and FLD_B10, too: 0 (a long list,
        sta     f:$7fca8c               ; then a boss: battle 512 + n, until
        shorta                          ; 2026-12-24)
        lda     a:$1700                 ; the stage ($7fc000-$7fdfff) lies over
        cmp     #3                      ; the sub-map's F9_ON-F9_ROW and its
        bne     :+                      ; triggers (field9.asm): set again (a
        jsl     F9Menu                  ; long item list broke the exits and
:       plb                             ; the return to the field, 2026-12-21)
        plp
        rtl
Zero:   .word   0
.endproc

; empty the pools, the cache and the queue (db any)
.proc ResetAll
        phb
        lda     #$7f
        pha
        plb
        longa
        lda     #$ffff                  ; every block free
        ldx     #MV_BLOCKS * 2 - 2
:       sta     mv_block,x
        dex2
        bpl     :-
        ldx     #6
:       jsr     ResetBG
        dex2
        bpl     :-
        stz     mv_qn
        shorta
        plb
        rts
.endproc

; x = BG part * 2 (db = $7f, a16): free its blocks and cache; x, y kept
.proc ResetBG
.a16
        phx
        phy
        lda     #$ffff
        sta     mv_cur,x
        txa
        ldy     #MV_BLOCKS * 2 - 2
:       cmp     mv_block,y
        bne     :+
        pha
        lda     #$ffff
        sta     mv_block,y
        pla
:       dey
        dey
        bpl     :--
        txa                             ; cache of this part: dst = 0
        asl
        asl
        asl
        asl
        asl
        asl
        sta     mv_tmp                  ; part * 2 * 64
        asl
        clc
        adc     mv_tmp                  ; + part * 2 * 128 = MV_CACHE * 8 * part
        tax
        ldy     #MV_CACHE
:       stz     mv_cache,x
        inx
        inx
        inx
        inx
        inx
        inx
        inx
        inx
        dey
        bne     :-
        ply
        plx
        rts
.endproc

; mv_tile = mv_tiles new tiles for part mv_bg (db = $7f, a16)
.proc Alloc
.a16
        ldx     mv_bg
        lda     mv_cur,x
        bmi     Grab
        inc                             ; end of the current block
        asl
        asl
        asl
        asl
        asl
        clc
        adc     #MV_POOL0
        sta     mv_tmp+4
        lda     mv_next,x
        clc
        adc     mv_tiles
        cmp     mv_tmp+4
        beq     Take
        bcs     Grab
Take:   lda     mv_next,x
        sta     mv_tile
        clc
        adc     mv_tiles
        sta     mv_next,x
Out:    rts
Grab:   jsr     Free                    ; a free block
        bpl     Own
        jsr     Sweep                   ; none: tiles of its own nobody shows any more
        bcs     Out
        jsr     ResetBG                 ; none: give up this BG's own blocks
        jsr     Free
        bpl     Own
        lda     #0                      ; still none (cannot happen with 4 BGs)
Own:    sta     mv_cur,x
        asl
        tay
        txa
        sta     mv_block,y
        tya
        asl
        asl
        asl
        asl                             ; block * 32
        clc
        adc     #MV_POOL0
        sta     mv_next,x
        bra     Take
; a = a free block (n clear), or $ffff
Free:   ldy     #0
:       lda     mv_block,y
        bmi     :+
        iny
        iny
        cpy     #MV_BLOCKS * 2
        bne     :-
        lda     #$ffff
        rts
:       tya
        lsr
        rts
.endproc

; the pool is empty: mv_tile = mv_tiles tiles in a row in the blocks of part mv_bg that no cell of its BG shows
; (carry clear: there are none); what the cache has there is forgotten. Until w72 the part gave up all its blocks
; at once, those on the screen too: 20 rows down the achievements the title was a piece of a description.
; (db = $7f, a16; x, y kept)
.proc Sweep
.a16
        phx
        phy
        lda     #0
        ldy     #MV_TILES - 2
:       sta     mv_map,y
        dey
        dey
        bpl     :-
        lda     mv_bg                   ; its buffer: $a600 + $1000 * part
        xba
        asl
        asl
        asl
        clc
        adc     #$a600
        tax
        ldy     #$0800
Cell:   lda     $7e0000,x
        and     #$03ff
        sec
        sbc     #MV_POOL0
        bcc     :+
        cmp     #MV_TILES
        bcs     :+
        phx
        tax
        shorta
        lda     #1
        sta     mv_map,x
        longa
        plx
:       inx
        inx
        dey
        bne     Cell
        ldx     #0
Block:  lda     mv_block,x
        cmp     mv_bg
        bne     Next
        txa
        asl
        asl
        asl
        asl                             ; block * 32
        tay
        stz     mv_tmp+6                ; free ones in a row
        lda     #MV_BLOCK
        sta     mv_tmp+4
Tile:   lda     mv_map,y
        and     #$00ff
        bne     Used
        inc     mv_tmp+6
        lda     mv_tmp+6
        cmp     mv_tiles
        bcs     Found
        bra     :+
Used:   stz     mv_tmp+6
:       iny
        dec     mv_tmp+4
        bne     Tile
Next:   inx
        inx
        cpx     #MV_BLOCKS * 2
        bne     Block
        ply
        plx
        clc
        rts
Found:  tya                             ; y: the last of them
        sec
        sbc     mv_tiles
        clc
        adc     #MV_POOL0 + 1
        sta     mv_tile
        clc
        adc     mv_tiles
        sta     mv_tmp+4                ; (behind them)
        ldx     mv_bg
        lda     #$ffff                  ; no more from the block in use: its rest may be these
        sta     mv_cur,x
        txa                             ; the cache of this part: part * 2 * 192
        asl
        asl
        asl
        asl
        asl
        asl
        sta     mv_tmp+6
        asl
        clc
        adc     mv_tmp+6
        tax
        ldy     #MV_CACHE
Entry:  lda     mv_cache,x
        beq     :+
        lda     mv_cache+2,x
        cmp     mv_tmp+4
        bcs     :+
        clc
        adc     mv_cache+4,x
        dec
        cmp     mv_tile
        bcc     :+
        stz     mv_cache,x
:       txa
        clc
        adc     #8
        tax
        dey
        bne     Entry
        ply
        plx
        sec
        rts
.endproc

; ------------------------------------------------------------------------------

; [ a BG buffer is cleared ]

; In: X = buffer ($a600 BG2, $b600 BG1, $c600 BG4, $d600 BG3)

.proc MenuVwfClear
        php
        phb
        longai
        pha                             ; the fill value (ClearBG)
        phx
        txa
        sec
        sbc     #$a600
        xba
        lsr
        lsr
        lsr                             ; (x - $a600) >> 12 = part
        and     #$0006                  ; * 2
        tax
        shorta
        lda     #$7f
        pha
        plb
        longa
        jsr     ResetBG
        plx
        pla
        plb
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ send queued tiles ] (start of TfrVRAM, before a tilemap goes out)

; With the screen off: all of them. With the screen on we are in vblank
; and a tilemap (up to 4 KB) follows, so at most MV_BUDGET bytes go per
; vblank, waiting for further vblanks while more are queued: the tilemap
; then never shows tiles that are not there yet.

; [ room for a transfer ] (all kept)
; a8: the lines it takes. With the screen on and not so many left of this vblank: the next one's
; start. What comes later the PPU does not take (the menus' palettes came up to three lines, their
; second screens up to twenty lines into the picture; the first colour written there is colour 0).

.a8
.i16
.proc VbRoom9
        php
        longa
        phx
        pha
        and     #$00ff
        tax
        shorta
        lda     f:$000188               ; menu dp $0100: $88 = INIDISP copy
        bmi     Out                     ; forced blank: any time
        lda     f:$004212
        bpl     Wait                    ; not in the vblank at all
        phx
        lda     f:$002137               ; latch the line
        lda     f:$00213f
        lda     f:$00213d
        xba
        lda     f:$00213d
        and     #1
        xba
        longa
        clc
        adc     1,s
        plx
        cmp     #262
        shorta
        bcc     Out
:       lda     f:$004212               ; too late in this one
        bmi     :-
Wait:   lda     f:$004212
        bpl     Wait
Out:    longa
        pla
        plx
        plp
        rtl
.endproc

.proc MenuVwfFlush
        php
        phb
        shorta
        longi
        phx
        phy
        lda     #$7f
        pha
        plb
        longa
        lda     mv_active
        cmp     #MV_MAGIC
        bne     Done
Frame:  lda     mv_qn
        beq     Done
        lda     #MV_BUDGET              ; screen on: a budget
        sta     mv_tmp
        lda     f:$000188               ; menu dp $0100: $88 = INIDISP copy
        and     #$0080
        beq     :+
        lda     #$ffff                  ; forced blank: everything
        sta     mv_tmp
:       jsr     Send
        lda     mv_qn
        beq     Done
        shorta                          ; more: wait for the next vblank
:       lda     f:hRDNMI
        and     #$80
        bne     :-
:       lda     f:hRDNMI
        and     #$80
        beq     :-
        longa
        bra     Frame
Done:   longa
        ply
        plx
        plb
        plp
        rtl

; send runs while they fit in mv_tmp bytes (a16, db = $7f)
Send:   ldy     #0
Run:    cpy     mv_qn
        bcs     Shift
        tya
        asl
        asl
        tax
        lda     mv_q+2,x                ; bytes of this run
        asl
        asl
        asl
        asl
        cmp     mv_tmp
        beq     :+
        bcc     :+
        cpy     #0                      ; a run bigger than the budget goes
        bne     Shift                   ; alone
:       sta     f:hDMADL0
        eor     #$ffff
        sec
        adc     mv_tmp
        bcs     :+
        lda     #0
:       sta     mv_tmp
        lda     mv_q,x                  ; tile -> vram $2000 + tile * 8
        asl
        asl
        asl
        clc
        adc     #$2000
        sta     f:hVMADDL
        lda     mv_q,x                  ; source: stage + (tile - 256) * 16
        sec
        sbc     #MV_POOL0
        asl
        asl
        asl
        asl
        clc
        adc     #.loword(MV_STAGE)
        sta     f:hDMAAL0
        shorta
        lda     #.bankbyte(MV_STAGE)
        sta     f:hDMAAB0
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:hDMAP0
        lda     #<hVMDATAL
        sta     f:hDMAB0
        lda     #1
        sta     f:hMDMAEN
        longa
        iny
        bra     Run
; drop the runs sent (y of them)
Shift:  sty     mv_tmp+2
        ldx     #0
:       cpy     mv_qn
        bcs     :+
        tya
        asl
        asl
        phy
        tay
        lda     mv_q,y
        sta     mv_q,x
        lda     mv_q+2,y
        sta     mv_q+2,x
        ply
        inx
        inx
        inx
        inx
        iny
        bra     :-
:       lda     mv_qn
        sec
        sbc     mv_tmp+2
        sta     mv_qn
        rts
.endproc

; ------------------------------------------------------------------------------

; [ draw a string ] (in place of DrawTextString's loop)

; In: db = source bank, y = source, x = buffer address (bank $7e), a8.
; Out: y at the terminator (as the original), db kept. Uses DrawPosText's
; $29 (menu dp) for the newline position.

.proc MenuVwfStr
        php
        shorta
        phb
        pla                             ; source bank (db on entry)
        pha
        sta     f:$7f0000+mv_srcbank
        longai
        txa
        sta     f:$7f0000+mv_dst
        sta     f:$7f0000+mv_start
        lda     #0
        sta     f:$7f0000+mv_fit
        sta     f:$7f0000+mv_used
        sta     f:$7f0000+mv_nest
        sta     f:$7f0000+mv_one
        bra     Piece
; one-row text (CopyText): x = the row itself, no mark row
::MenuVwfStrRow:
        php
        shorta
        phb
        pla
        pha
        sta     f:$7f0000+mv_srcbank
        longai
        txa
        sec
        sbc     #$0040
        sta     f:$7f0000+mv_dst
        sta     f:$7f0000+mv_start
        lda     #1
        sta     f:$7f0000+mv_one
        lda     #0
        sta     f:$7f0000+mv_fit
        sta     f:$7f0000+mv_used
        sta     f:$7f0000+mv_nest
        bra     Piece
; the same with mv_fit, mv_dst, mv_srcbank set and db = source (MenuVwfName)
::MenuVwfStrFit:
        php
        phb
        longai
        lda     #0
        sta     f:$7f0000+mv_used
        sta     f:$7f0000+mv_nest
        sta     f:$7f0000+mv_one
Piece:  longa                           ; db = source: read one piece
        lda     #0
        sta     f:$7f0000+mv_len
        sta     f:$7f0000+mv_cells
        shorta
Char:   lda     a:$0000,y
        beq     Flush                   ; end
        cmp     #$01
        beq     Flush                   ; newline: handled after the piece
        cmp     #$05
        beq     Flush                   ; tab: handled after the piece
        cmp     #$03
        bne     :+
        jmp     Label
:       cmp     #$04
        bne     :+
        jmp     Gba
:       cmp     #$02
        bne     :+
        iny                             ; fit code
        lda     a:$0000,y
        sta     f:$7f0000+mv_fit
        lda     #0
        sta     f:$7f0000+mv_fit+1
        iny
        bra     Char
:       cmp     #$ff
        bne     Glyph
        lda     f:$7f0000+mv_len        ; a leading space: a blank cell
        beq     Flush
        lda     a:$0001,y               ; double space: end of piece
        cmp     #$ff
        beq     Flush
        lda     #$ff
Glyph:  jsr     Push                    ; a = SNES code; adds to the piece
        bcs     Flush                   ; (carry: fixed tile, piece ended)
        iny
        bra     Char
Flush:  phy
        jsl     DrawPiece
        ply
        lda     a:$0000,y
        bne     :+
        jmp     End
:       cmp     #$05
        bne     :+
        jmp     Tab
:       cmp     #$01
        bne     Space
        iny                             ; newline: next position
        longa
        lda     a:$0000,y
        clc
        adc     $29
        sta     f:$7f0000+mv_dst
        sta     f:$7f0000+mv_start
        iny
        iny
        lda     #0
        sta     f:$7f0000+mv_fit
        sta     f:$7f0000+mv_used
        brl     Piece
.a8
Space:  cmp     #$ff                    ; spaces between pieces: one cell each
        bne     Fixed
:       lda     a:$0000,y
        cmp     #$ff
        beq     :+
        brl     Piece
:       jsr     Blank
        iny
        bra     :--
.a8
Fixed:  jsr     Tile                    ; fixed 8x8 tile
        iny
        brl     Piece
; $05 n: on at cell n of the string (blank cells up to it; back over
; blank cells if the text before was narrower)
.a8
Tab:    longa
        lda     a:$0001,y
        and     #$00ff
        sta     f:$7f0000+mv_used       ; the fit counts from here
        asl
        clc
        adc     f:$7f0000+mv_start
        sta     f:$7f0000+mv_tmp+6      ; target cell
        iny
        iny
:       lda     f:$7f0000+mv_dst
        cmp     f:$7f0000+mv_tmp+6
        bcs     :+
        shorta
        jsr     Blank
        longa
        bra     :-
:       lda     f:$7f0000+mv_tmp+6
        sta     f:$7f0000+mv_dst
        brl     Piece

; end of a string: back from a label, or done
.a8
End:    lda     f:$7f0000+mv_nest
        beq     Done
        lda     #0
        sta     f:$7f0000+mv_nest
        lda     f:$7f0000+mv_srcbank
        pha
        plb
        longa
        lda     f:$7f0000+mv_ret
        tay
        brl     Piece
Done:   plb
        plp
        rtl

; $03 n: the text of label n (MenuLabel), then on after the code
Label:  longa
        lda     a:$0001,y
        and     #$00ff
        asl
        tax
        iny
        iny
        tya
        sta     f:$7f0000+mv_ret
        lda     f:MenuLabel,x
        tay
        shorta
        lda     #1
        sta     f:$7f0000+mv_nest
        lda     #.bankbyte(MenuLabel)
        pha
        plb
        jmp     Char

; $04 lo hi: GBA glyph lo + hi * 256
Gba:    longa
        lda     a:$0001,y
        iny
        iny
        shorta
        jsr     PushG
        iny
        jmp     Char

; add SNES code a to the piece; carry set if it is a fixed tile (not added)
Push:   phx
        longa
        and     #$00ff
        cmp     #$0080                  ; digits: fixed (numbers in columns)
        bcc     :+
        cmp     #$008a
        bcc     Fix
:       cmp     #$00ff
        beq     :+                      ; space
        asl
        tax
        lda     f:MenuGlyph,x
        beq     Fix
        bra     :++
:       lda     #0                      ; GBA space (code 0 is the space)
:       bra     Add
; add GBA glyph a (a16 in, any) to the piece
PushG:  phx
        longa
Add:    pha
        lda     f:$7f0000+mv_len
        cmp     #MV_MAXLEN
        bcs     Full
        asl
        tax
        pla
        sta     f:$7f0000+mv_str,x
        lda     f:$7f0000+mv_len
        inc
        sta     f:$7f0000+mv_len
        lda     f:$7f0000+mv_cells
        inc
        sta     f:$7f0000+mv_cells
        shorta
        plx
        clc
        rts
Full:   pla
Fix:    shorta
        plx
        lda     f:$7f0000+mv_len
        bne     :+
        sec                             ; empty piece: just the tile
        rts
:       sec
        rts

; write the 8x8 tile a (low byte) at the next cell, attributes kept
Tile:   pha
        longa
        lda     f:$7f0000+mv_dst
        tax
        shorta
        pla
        sta     $7e0040,x
        lda     f:$7f0000+mv_one
        bne     :+
        lda     #$ff
        sta     $7e0000,x
:       lda     $7e0041,x               ; tile bits 8-9 off
        and     #$fc
        sta     $7e0041,x
        longa
        txa
        inc
        inc
        sta     f:$7f0000+mv_dst
        shorta
        rts

Blank:  lda     #$ff
        bra     Tile
.endproc

; ------------------------------------------------------------------------------

; [ draw the piece in mv_str ] (jsl; any db; a8 in, kept)

.proc DrawPiece
        php
        phb
        lda     #$7f
        pha
        plb
        longai
        lda     mv_len
        bne     :+
        jmp     Done
; width (clipped to the cells it may use)
:       lda     mv_cells
        ldx     mv_fit
        beq     :+
        sec                             ; fit: what is left of the n cells
        lda     mv_fit
        sbc     mv_used
        bpl     :+
        lda     #0
:       cmp     mv_cells
        bcc     :+
        lda     mv_cells
:       cmp     #MV_BLOCK               ; a run fits in a block
        bcc     :+
        lda     #MV_BLOCK
:       sta     mv_tmp+2                ; cells allowed
        asl
        asl
        asl
        sta     mv_tmp                  ; pixels allowed
        lda     mv_ind
        sta     mv_px
        stz     mv_hash
        ldy     #0
:       cpy     mv_len
        bcs     :+
        tya
        asl
        tax
        lda     mv_str,x
        tax
        eor     mv_hash
        asl
        adc     #$3a
        sta     mv_hash
        lda     f:FontThinWidth,x
        and     #$00ff
        clc
        adc     mv_px
        cmp     mv_tmp
        bcc     @fits
        beq     @fits
        lda     mv_tmp                  ; clipped
@fits:  sta     mv_px
        iny
        bra     :-
:       lda     mv_px
        clc
        adc     #7
        lsr
        lsr
        lsr
        sta     mv_tiles
; BG part of the destination (one-row text: mv_dst is the row above, which
; for a BG's first row is in the BG before: its tiles went with that one)
        lda     mv_dst
        ldx     mv_one
        beq     BgOf
        clc
        adc     #$0040
BgOf:   sec
        sbc     #$a600
        xba
        lsr
        lsr
        lsr
        and     #$0006
        sta     mv_bg
; cache: same text at the same cell -> reuse
        jsr     FindCache               ; x = entry (or $ffff), carry: same text
        bcc     :+
        lda     mv_cache+2,x
        sta     mv_tile
        jmp     Write
:       cpx     #$ffff
        beq     New
        lda     mv_cache+4,x            ; other text: reuse its tiles if enough
        cmp     mv_tiles
        bcc     New
        lda     mv_cache+2,x
        sta     mv_tile
        lda     mv_hash
        sta     mv_cache+6,x
        bra     Draw
New:    jsr     Alloc
        jsr     AddCache
Draw:   jsr     Render
        jsr     Queue
; tile ids into the buffer (bank $7e): pool tiles, then blank cells
Write:  ldx     mv_dst
        ldy     #0
Cell:   cpy     mv_tmp+2                ; cells allowed
        bcs     Next
        shorta
        lda     $7e0041,x               ; a window's frame ($f7-$fe) stays: a long text's blank cells, or its
                                        ; last shadow, took a piece of it (until w72, in the bestiary)
        and     #$03
        bne     Put
        lda     $7e0040,x
        cmp     #$f7
        bcc     Put
        cmp     #$ff
        bcc     Keep
Put:    lda     mv_one
        bne     :+
        lda     #$ff                    ; mark row blank
        sta     $7e0000,x
:       lda     $7e0041,x
        and     #$fc
        sta     $7e0041,x
        cpy     mv_tiles
        bcs     :+
        longa
        tya
        clc
        adc     mv_tile
        shorta
        sta     $7e0040,x
        xba
        and     #$03
        ora     $7e0041,x
        sta     $7e0041,x
        bra     :++
:       lda     #$ff
        sta     $7e0040,x
:
Keep:   longa
        inx
        inx
        iny
        bra     Cell
Next:   stx     mv_dst
        lda     mv_used
        clc
        adc     mv_tmp+2                ; cells allowed (= cells written)
        sta     mv_used
Done:   plb
        plp
        rtl

; cache entry for (dst): x = entry or $ffff; carry set if the same text
FindCache:
        lda     mv_bg                   ; part * 2 * 192 = MV_CACHE * 8 * part
        asl
        asl
        asl
        asl
        asl
        asl
        sta     mv_tmp+4
        asl
        clc
        adc     mv_tmp+4
        tax
        ldy     #MV_CACHE
:       lda     mv_cache,x
        cmp     mv_dst
        beq     :+
        txa
        clc
        adc     #8
        tax
        dey
        bne     :-
        ldx     #$ffff
        clc
        rts
:       lda     mv_cache+6,x
        cmp     mv_hash
        bne     :+
        lda     mv_cache+4,x
        cmp     mv_tiles
        bne     :+
        sec
        rts
:       clc
        rts

; new cache entry (first free, else the first of the part)
AddCache:
        lda     mv_bg
        asl
        asl
        asl
        asl
        asl
        asl
        sta     mv_tmp+4
        asl
        clc
        adc     mv_tmp+4
        tax
        phx
        ldy     #MV_CACHE
:       lda     mv_cache,x
        beq     :+
        txa
        clc
        adc     #8
        tax
        dey
        bne     :-
        plx
        bra     :++
:       pla
:       lda     mv_dst
        sta     mv_cache,x
        lda     mv_tile
        sta     mv_cache+2,x
        lda     mv_tiles
        sta     mv_cache+4,x
        lda     mv_hash
        sta     mv_cache+6,x
        rts

; queue the run for vram
Queue:  lda     mv_qn
        cmp     #64
        bcs     :+
        asl
        asl
        tax
        lda     mv_tile
        sta     mv_q,x
        lda     mv_tiles
        sta     mv_q+2,x
        inc     mv_qn
:       rts
.endproc

; ------------------------------------------------------------------------------

; [ render mv_str into the staging tiles of the run ] (db = $7f, a16)

.proc Render
; clear: plane 0 = $ff (colour 1, the window), plane 1 = 0
        lda     mv_tile
        sec
        sbc     #MV_POOL0
        asl
        asl
        asl
        asl
        tax
        ldy     mv_tiles
        beq     Done
:       lda     #$00ff
        .repeat 8, i
        sta     .loword(MV_STAGE)+i*2,x
        .endrepeat
        txa
        clc
        adc     #16
        tax
        dey
        bne     :-
        lda     mv_ind
        sta     mv_x
        ldy     #0
Glyph:  cpy     mv_len
        bcs     Done
        phy
        tya
        asl
        tax
        lda     mv_str,x
        jsr     DrawGlyph
        ply
        iny
        bra     Glyph
Done:   rts

; draw GBA glyph a (8 rows of p0, p1 words) at mv_x
DrawGlyph:
        sta     mv_t
        tax
        lda     f:FontThinWidth,x
        and     #$00ff
        sta     mv_t+2
        clc
        adc     mv_x
        sec
        sbc     #1
        lsr
        lsr
        lsr
        cmp     mv_tiles                ; past the last tile: not drawn
        bcc     :+
        lda     mv_x
        clc
        adc     mv_t+2
        sta     mv_x
        rts
:       lda     mv_t                  ; glyph data: code * 32
        asl
        asl
        asl
        asl
        asl
        sta     mv_t+4
        ldy     #0                      ; row
Row:    ldx     mv_t+4
        lda     f:FontThinGfx,x         ; ink (gba bit 0)
        sta     mv_t+16
        lda     f:FontThinGfx+2,x       ; shadow (gba bit 1)
        sta     mv_t+18
        ora     mv_t+16
        beq     NextRow
        sta     mv_t+6                ; set plane 1
        lda     mv_t+16
        eor     #$ffff
        and     mv_t+18
        sta     mv_t+8                ; clear plane 0
        stz     mv_t+10
        stz     mv_t+12
        lda     mv_x
        and     #7
        tax
        beq     :++
:       lsr     mv_t+6
        ror     mv_t+10
        lsr     mv_t+8
        ror     mv_t+12
        dex
        bne     :-
:       lda     mv_x                    ; stage offset: tile * 16 + row * 2
        lsr
        lsr
        lsr
        asl
        asl
        asl
        asl
        sta     mv_t+14
        lda     mv_tile
        sec
        sbc     #MV_POOL0
        asl
        asl
        asl
        asl
        clc
        adc     mv_t+14
        sta     mv_t+14
        tya
        asl
        clc
        adc     mv_t+14
        tax
        shorta
        lda     mv_t+7                ; left tile
        ora     .loword(MV_STAGE)+1,x
        sta     .loword(MV_STAGE)+1,x
        lda     mv_t+9
        eor     #$ff
        and     .loword(MV_STAGE),x
        sta     .loword(MV_STAGE),x
        lda     mv_t+6                ; next tile
        ora     .loword(MV_STAGE)+17,x
        sta     .loword(MV_STAGE)+17,x
        lda     mv_t+8
        eor     #$ff
        and     .loword(MV_STAGE)+16,x
        sta     .loword(MV_STAGE)+16,x
        longa
NextRow:
        lda     mv_t+4
        clc
        adc     #4
        sta     mv_t+4
        iny
        cpy     #8
        beq     :+
        jmp     Row
:       lda     mv_x
        clc
        adc     mv_t+2
        sta     mv_x
        rts
.endproc

; ------------------------------------------------------------------------------

; [ draw a name by id ]

; In: a8 = id, x = buffer address (bank $7e), y = table * 256 + cells
; (tables: NameTbl). Any db; registers kept but a.

.proc MenuVwfName
        php
        phb
        longai
        phx
        phy
        pha
        txa
        sta     f:$7f0000+mv_dst
        sta     f:$7f0000+mv_start
        tya
        and     #$00ff
        sta     f:$7f0000+mv_fit
        tya
        xba
        and     #$0007
        asl
        tax
        lda     f:NameTbl,x             ; table base
        sta     f:$7f0000+mv_tmp+6
        lda     f:$7f0000+mv_idhi       ; bit 8 of an item id (ex/items.asm)
        and     #$0001
        xba
        sta     f:$7f0000+mv_tmp+4
        pla
        and     #$00ff
        ora     f:$7f0000+mv_tmp+4
        sta     f:$7f0000+mv_tmp+4
        lda     #0                      ; used: clear it
        sta     f:$7f0000+mv_idhi
        lda     f:$7f0000+mv_tmp+4
        asl
        clc
        adc     f:$7f0000+mv_tmp+4      ; id * 3 (.faraddr)
        clc
        adc     f:$7f0000+mv_tmp+6
        tax
        lda     f:NameTbl & $ff0000,x
        tay
        shorta
        lda     #.bankbyte(NameTbl)
        sta     f:$7f0000+mv_srcbank
        pha
        plb
        jsl     MenuVwfStrFit
        longai
        ply
        plx
        plb
        plp
        rtl
.endproc

; [ draw a name by id, icon and attributes first ]

; In: a8 = attribute (vhopppcc for every cell, both rows), x = buffer
; address, y = table * 256 + cells (bit 15: no icon), $45 (menu dp) = id,
; $46 = icon tile. Registers kept but a.

.proc MenuVwfIconName
        php
        longai
        phx
        phy
        pha
        tya
        sta     f:$7f0000+mv_nt
        txa
        sta     f:$7f0000+mv_nx
        pla
        shorta
        sta     f:$7f0000+mv_attr
        longa
        lda     f:$7f0000+mv_nt         ; cells (+ the icon cell)
        and     #$00ff
        tay
        lda     f:$7f0000+mv_nt
        bmi     :+
        iny
:       shorta
        lda     f:$7f0000+mv_attr
:       sta     $7e0001,x
        sta     $7e0041,x
        inx
        inx
        dey
        bne     :-
        longa
        lda     f:$7f0000+mv_nx
        tax
        lda     f:$7f0000+mv_nt
        bmi     NoIcon
        shorta
        lda     $46                     ; icon (main row), mark row blank
        sta     $7e0040,x
        lda     #$ff
        sta     $7e0000,x
        inx
        inx
        longa
NoIcon: lda     f:$7f0000+mv_nt
        and     #$7fff
        tay
        shorta
        lda     $45
        jsl     MenuVwfName
        longai
        ply
        plx
        plp
        rtl
.endproc

; [ draw a character name (6 codes in ram) ]

; In: x = name address (bank $7e), y = buffer address. Registers kept but a.

.proc MenuVwfCharName
        php
        phb
        longai
        phx
        phy
        tya
        sta     f:$7f0000+mv_dst
        sta     f:$7f0000+mv_start
        lda     #6
        sta     f:$7f0000+mv_fit
        shorta
        ldy     #0
:       lda     $7e0000,x
        phx
        tyx
        sta     f:$7f0000+mv_name,x
        plx
        inx
        iny
        cpy     #6
        bne     :-
        lda     #0
        sta     f:$7f0000+mv_name+6
        lda     #$7f
        sta     f:$7f0000+mv_srcbank
        pha
        plb
        ldy     #mv_name
        jsl     MenuVwfStrFit
        longai
        ply
        plx
        plb
        plp
        rtl
.endproc

NameTbl:
        .word   .loword(LongItemName), .loword(LongMagicName)
        .word   .loword(LongAttackName), .loword(LongMonsterName)
        .word   .loword(LongCmdName), .loword(LongClassName)
        .word   .loword(LongStatusName), .loword(LongItemName)
        .word   .loword(BtlMsgText), .loword(BtlDlgText)
        .word   .loword(FldMapTitleTbl)

        .include "../build/u/long_names.asm"

MenuGlyph:
        .incbin "../build/u/menu_glyph.bin"

        .include "../build/u/menu_labels.asm"

.export VbRoom9
.export MenuVwfEnter, MenuVwfExit, MenuVwfClear, MenuVwfFlush, MenuVwfStr
.export MenuVwfStrRow, MenuVwfName, MenuVwfIconName, MenuVwfCharName

; ------------------------------------------------------------------------------
