; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/btl_vwf.asm                                                       |
; |                                                                            |
; | description: battle text in the GBA 8-pixel font (P1 V5)                  |
; +----------------------------------------------------------------------------+

; The battle's DrawText (btlgfx/menu.asm) draws as before; BtlVwfPost then
; re-typesets the cells it wrote: runs of letters become pieces drawn in
; the GBA thin font (MenuVwf's Render), each cell getting a tile id of its
; own. Names recorded by the escapes (BtlSpan*) are drawn in full from the
; GBA name tables instead of the 8-cell short forms.
;
; Tile ids: BG3 ids $300-$3FF (vram $6800-$6FFF: cleared at battle start)
; and the kana ids English does not use. $6800-$6FFF is also the lower half
; of BG1's map (64 x 64 at $6000), on screen while the monsters slide in at
; the start: the kana ids are taken first, $300-$37F last, or the text's
; tiles showed as a map (garbage in the fade-in, 2026-12-21;
; test/v3/battle_start.py). An id
; belongs to the buffer cell it was written to; it is free again when that
; cell no longer holds it. Tiles go to vram in the battle nmi (BtlVwfNmi),
; ahead of the window tilemaps.
;
; Lists (inventory, spell lists, equipment) are skipped here (V5b).

BV_SLOTS        = 256 + 105
BV_QMAX         = 160                   ; queued tiles
BV_QSIZE        = 18                    ; id + 16 bytes
BV_NMI_TILES    = 40                    ; tiles sent per nmi
BV_SPANS        = 8
BV_CMDS         = 32                    ; battle commands with names

; bank $7f, absolute (db = $7f)
bv_q            = $d000                 ; BV_QMAX x BV_QSIZE
bv_owner        = $db40                 ; BV_SLOTS x 2: owner cell (0 = free)
bv_qhead        = $de20                 ; next entry the nmi sends
bv_qtail        = $de22                 ; next entry to fill
bv_rot          = $de24                 ; allocation rotor (slot * 2)
bv_nspan        = $de26
bv_mark         = $de28                 ; row 0 (marks) of the text, bank $7e
bv_main         = $de2a                 ; row 1 (letters)
bv_end          = $de2c                 ; bytes drawn
bv_i            = $de2e                 ; cell (bytes)
bv_j            = $de30
bv_cells        = $de32
bv_k            = $de34
bv_id           = $de36
bv_tmp          = $de38                 ; 4
bv_spans        = $de40                 ; BV_SPANS x 8: start, cells, table, id
bv_magic        = $de80
bv_sig          = $e820                 ; BV_SLOTS x 2: the text a slot's tile
                                        ; shows (hash, bit 15 set; 0: unknown)
bv_hash         = $eaf6                 ; the text being drawn (as bv_sig)
bv_same         = $eaf8                 ; not 0: its tiles are there already
bv_turn         = $eafa                 ; redraws: one in 256 is drawn anyway
bv_slot         = $eafc                 ; BtlAlloc: the slot (* 2)
bv_stop         = $eafe                 ; the end of the text's letters
bv_cell         = $f600                 ; $400 x 2: (cell / 2) & $3ff -> its slot
                                        ; * 2 + 2 (if bv_owner agrees)
bv_ntmp         = $de3c                 ; nmi scratch (never the main thread's)                 ; BV_MAGIC while a battle runs
BV_MAGIC        = $5642

; ------------------------------------------------------------------------------

; [ name spans ] (from the escapes; all registers kept)

; a = monster id, y = cell
.proc BtlSpanMonster
        php
        longai
        pha
        and     #$01ff                  ; (b: bit 8)
        sta     f:$7f0000+bv_tmp+2
        lda     #$0308                  ; monsters, 8 cells
        bra     BtlSpanAdd
.endproc

; $26 = item id, y = cell
.proc BtlSpanItem
        php
        longai
        pha
        lda     $26
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        lda     #$0008                  ; items, 8 cells
        bra     BtlSpanAdd
.endproc

; $26 = attack (AttackName index), y = cell
.proc BtlSpanAttack
        php
        longai
        pha
        lda     $26
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        lda     #$0208                  ; attacks, 8 cells
        bra     BtlSpanAdd
.endproc

; $26 = spell, y = cell of its icon (the name follows)
.proc BtlSpanMagic
        php
        longai
        pha
        lda     $26
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        iny
        iny
        lda     #$0105                  ; spells, 5 cells
        jsr     BtlSpanAdd2
        dey
        dey
        pla
        plp
        rtl
.endproc

; x = status (bit), the name is cells 0-7 of the text
.proc BtlSpanStatus
        php
        longai
        pha
        phy
        txa
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        ldy     #0
        lda     #$0608                  ; statuses, 8 cells
        jsr     BtlSpanAdd2
        ply
        pla
        plp
        rtl
.endproc

; a = command, the name is cells 0-4 of the text
.proc BtlSpanCmd
        php
        longai
        pha
        phy
        and     #$00ff
        cmp     #BV_CMDS                ; an empty slot: no name
        bcs     :+
        jsl     CmdSpan9                ; (his ring may change it: ex/cmd9.asm)
        sta     f:$7f0000+bv_tmp+2
        ldy     #0
        lda     #$0405                  ; commands, 5 cells
        jsr     BtlSpanAdd2
:       ply
        pla
        plp
        rtl
.endproc

; a = table * 256 + cells, bv_tmp+2 = id, y = cell; pla, plp, rtl
.proc BtlSpanAdd
        jsr     BtlSpanAdd2
        pla
        plp
        rtl
.endproc

; a = table * 256 + cells, bv_tmp+2 = id, y = cell (a16 i16; x, y kept)
.proc BtlSpanAdd2
        phx
        phb
        pha
        shorta
        lda     #$7f
        pha
        plb
        longa
        pla
        sta     bv_tmp
        lda     bv_magic                ; first use in this battle: reset
        cmp     #BV_MAGIC
        beq     :+
        jsr     BtlVwfReset
:       lda     bv_nspan
        cmp     #BV_SPANS
        bcs     Done
        asl
        asl
        asl
        tax
        tya
        sta     bv_spans,x              ; start (bytes)
        lda     bv_tmp
        and     #$00ff
        sta     bv_spans+2,x            ; cells
        lda     bv_tmp
        xba
        and     #$00ff
        sta     bv_spans+4,x            ; table
        lda     bv_tmp+2
        sta     bv_spans+6,x            ; id
        inc     bv_nspan
Done:   plb
        plx
        rts
.endproc

; free every id, empty the queue (db = $7f, a16 i16)
; a battle begins: its font is loaded over the last one's tiles, so nothing
; of them holds (the first text drawn resets the tables). a, x, y kept
.proc BtlVwfStart
        php
        shorta
        pha
        lda     #0
        sta     f:$7f0000+bv_magic
        sta     f:$7f0000+bv_magic+1
        sta     f:$7f0000+bv_busy
        sta     f:$7f0000+bv_busy+1
        pla
        plp
        rtl
.endproc
.export BtlVwfStart

.a16
.i16
.proc BtlVwfReset
        phx
        ldx     #BV_SLOTS * 2 - 2
:       stz     bv_owner,x
        stz     bv_sig,x
        dex
        dex
        bpl     :-
        ldx     #$07fe
:       stz     bv_cell,x
        dex
        dex
        bpl     :-
        stz     bv_qhead
        stz     bv_qtail
        stz     bv_rqhead
        stz     bv_rqtail
        stz     bv_kind
        lda     #127 * 2                ; the first ids: the kana's (BtlAlloc)
        sta     bv_rot
        stz     bv_nspan
        lda     #BV_MAGIC
        sta     bv_magic
        plx
        rts
.endproc

; ------------------------------------------------------------------------------

; [ re-typeset the text DrawText just drew ]

; dp (battle, d = 0): $32 row 0, $34 row 1 (bank $7e), y = bytes drawn,
; $ef52 (bank $7e) = text buffer. Registers kept.

.proc BtlVwfPost
        php
        longai
        pha
        phx
        phy
        phb
        lda     f:$7f0000+bv_busy       ; (first: the nmi may use all the others)
        inc
        sta     f:$7f0000+bv_busy
        tya
        sta     f:$7f0000+bv_end
        lda     $32
        sta     f:$7f0000+bv_mark
        lda     $34
        sta     f:$7f0000+bv_main
        shorta
        lda     #$7f
        pha
        plb
        longa
        lda     bv_magic
        cmp     #BV_MAGIC
        beq     :+
        jsr     BtlVwfReset
; lists are drawn row by row elsewhere (V5b)
:       lda     f:$7eef52
        cmp     #$8ea6                  ; inventory and spell lists
        bcc     :+
        cmp     #$b966
        bcc     Done
:       cmp     #$bc86                  ; equipment
        bcc     :+
        cmp     #$be66
        bcc     Done
:       stz     bv_i
        lda     bv_main
        clc
        adc     bv_end
        sta     bv_stop
Loop:   lda     bv_i
        cmp     bv_end
        bcs     Done
        ldy     bv_nspan
        bne     Spans
; no names: on to the next letter (blanks and digits, the most of a window,
; stay as they are: this runs a dozen times a round of the battle's loop)
        adc     bv_main                 ; (carry clear)
        tax
        bra     :++
:       inx
        inx
:       cpx     bv_stop
        bcs     Done
        lda     $7e0000,x
        and     #$00ff
        cmp     #$00ff
        beq     :--
        cmp     #$0080
        bcc     :+
        cmp     #$008a
        bcc     :--
:       txa
        sec
        sbc     bv_main
        sta     bv_i
Spans:  jsr     FindSpan                ; x = span or carry clear
        bcc     :+
        jsr     DoSpan
        bra     Loop
:       jsr     Code                    ; a = code at bv_i
        cmp     #$00ff
        beq     Skip                    ; blank
        jsr     CellGlyph
        beq     Skip                    ; a fixed tile
        jsr     DoPiece
        bra     Loop
Skip:   inc     bv_i
        inc     bv_i
        bra     Loop
Done:   stz     bv_nspan
        jsr     BtlListLeave
        plb
        ply
        plx
        pla
        plp
        rtl

; a = letter code of the cell at bv_i (a16)
Code:   lda     bv_main
        clc
        adc     bv_i
        tax
        lda     $7e0000,x
        and     #$00ff
        rts

; the same for a text cell: digits stay fixed tiles (numbers in columns)
CellGlyph:
        cmp     #$0080
        bcc     Glyph
        cmp     #$008a
        bcs     Glyph
        lda     #0
        rts

; a = GBA glyph of SNES code a (0 = none), z set if none; space -> $ffff
Glyph:  cmp     #$00ff
        beq     :+
        asl
        tax
        lda     f:MenuGlyph,x
        rts
:       lda     #$ffff
        rts

; carry set if a span starts at bv_i; x = its offset
FindSpan:
        ldx     #0
        ldy     bv_nspan
        beq     :++
:       lda     bv_spans,x
        cmp     bv_i
        beq     :++
        txa
        clc
        adc     #8
        tax
        dey
        bne     :-
:       clc
        rts
:       sec
        rts

; a piece of letters from bv_i (single spaces inside, a double space,
; fixed tile, span or the end ends it)
DoPiece:
        stz     mv_len
        lda     bv_i
        sta     bv_j
@cell:  lda     bv_j
        cmp     bv_end
        bcs     @done
        lda     bv_i                    ; a span starts here (not first)
        pha
        lda     bv_j
        sta     bv_i
        jsr     FindSpan
        pla
        sta     bv_i
        bcs     @done
        lda     bv_main
        clc
        adc     bv_j
        tax
        lda     $7e0000,x
        and     #$00ff
        cmp     #$00ff
        bne     @glyph
        lda     bv_j                    ; space: only between letters
        inc
        inc
        cmp     bv_end
        bcs     @done
        lda     $7e0002,x
        and     #$00ff
        cmp     #$00ff
        beq     @done
        jsr     CellGlyph
        beq     @done
        lda     #0                      ; GBA space
        bra     @add
@glyph: jsr     CellGlyph
        beq     @done
@add:   jsr     AddCode
        inc     bv_j
        inc     bv_j
        bra     @cell
@done:  lda     bv_j
        sec
        sbc     bv_i
        lsr
        sta     bv_cells
        lda     bv_j                    ; (Typeset uses bv_j: without this
        pha                             ; the last cell was read again, its
        jsr     Typeset                 ; new tile id taken for a letter)
        pla
        sta     bv_i
        rts

; add GBA glyph a to mv_str
AddCode:
        pha
        lda     mv_len
        cmp     #MV_MAXLEN
        bcs     :+
        asl
        tax
        pla
        sta     mv_str,x
        inc     mv_len
        rts
:       pla
        rts

; a span at bv_i (x = span): the full GBA name in its cells
DoSpan: lda     bv_spans+2,x
        sta     bv_cells
        lda     bv_spans+6,x            ; id
        pha
        lda     bv_spans+4,x            ; table
        ply
        jsr     LoadName
        jsr     Typeset
        lda     bv_cells
        asl
        clc
        adc     bv_i
        sta     bv_i
        rts
.endproc

; ------------------------------------------------------------------------------

; [ mv_str = GBA name: a = table (NameTbl), y = id ] (db = $7f, a16 i16)

; Tables 8 and 9 (battle messages, dialogue) may hold "$06 t" variables.

.proc LoadName
        stz     mv_len
.endproc

; append name y of table a to mv_str
.proc AppendName
        asl
        tax
        sty     bv_tmp
        tya
        asl
        clc
        adc     bv_tmp                  ; id * 3
        clc
        adc     f:NameTbl,x             ; + table base
        tax
        lda     f:1 + (NameTbl & $ff0000),x     ; the name, and its bank
        and     #$ff00
        sta     bv_bank
        xba
        ora     bv_bank
        sta     bv_bank
        lda     f:NameTbl & $ff0000,x
        tay
Code:   tyx
        jsr     Fetch
        and     #$00ff
        beq     Done
        iny
        cmp     #$0004                  ; $04 lo hi: a GBA glyph
        bne     :+
        inx                             ; lo hi
        jsr     Fetch
        iny
        iny
        bra     Add
:       cmp     #$0006                  ; $06 t: a variable
        bne     :+
        inx
        jsr     Fetch
        and     #$00ff
        iny
        phy
        sta     bv_tmp
        lda     bv_bank                 ; (a name in the text has its own)
        pha
        lda     bv_tmp
        jsr     Var
        pla
        sta     bv_bank
        ply
        bra     Code
:       jsr     BtlVwfPost::Glyph
        beq     Code                    ; no glyph: left out
        cmp     #$ffff
        bne     Add
        lda     #0                      ; space
Add:    jsr     BtlVwfPost::AddCode
        bra     Code
Done:   rts
; the word at x of the name's bank
Fetch:  phb
        lda     bv_bank
        pha
        plb
        plb
        lda     a:$0000,x
        plb
        rts
.endproc

; [ a variable of a battle text: a = type ] (db = $7f, a16 i16)

.proc Var
        cmp     #2
        bcs     :+
        sta     bv_tmp                  ; 0, 1: numbers at $359a, $359d
        asl
        clc
        adc     bv_tmp                  ; * 3
        tax
        jmp     Number
:       bne     :+
        lda     f:$7e359a               ; 2: a character in battle
        and     #$00ff
        xba
        lsr                             ; slot * 128
        tax
        lda     f:$7e2000,x
        dec
        and     #$003f
        tax
        lda     f:BtlCharNameTbl,x
        and     #$00ff
        jmp     CharName
:       cmp     #3
        bne     :+
        lda     f:$7e359a               ; 3: item (9-bit after a steal)
        and     #$00ff
        pha
        lda     f:MSG_HI
        and     #$0001
        xba
        ora     1,s
        tay
        pla
        lda     #0
        shorta
        sta     f:MSG_HI
        longa
        jmp     AppendName
:       cmp     #4
        bne     :++
        lda     f:$7e359a               ; 4: spell or monster attack
        and     #$00ff
        cmp     #$48
        bcs     :+
        tay
        lda     #1
        jmp     AppendName
:       sbc     #$48
        tay
        lda     #2
        jmp     AppendName
:       sec                             ; $10 + n: the name of character n
        sbc     #$10
; the 6 codes of name a (ram $1500)
CharName:
        sta     bv_tmp
        asl
        clc
        adc     bv_tmp
        asl                             ; * 6
        tax
        ldy     #6
:       lda     f:$7e1500,x
        and     #$00ff
        phx
        jsr     BtlVwfPost::Glyph
        beq     :+
        cmp     #$ffff
        beq     :+                      ; (the padding)
        jsr     BtlVwfPost::AddCode
:       plx
        inx
        dey
        bne     :--
        rts
; the 24-bit number at $7e359a + x, no leading zeros
Number: lda     f:$7e359a,x
        sta     bv_tmp
        lda     f:$7e359c,x
        and     #$00ff
        sta     bv_tmp+2
        ldx     #0                      ; power of ten
        stz     bv_k                    ; a digit was written
Pow:    ldy     #0                      ; the digit
:       lda     bv_tmp                  ; n -= 10^k while it can
        sec
        sbc     f:PowLo,x
        sta     bv_j
        lda     bv_tmp+2
        sbc     f:PowHi,x
        bcc     :+
        sta     bv_tmp+2
        lda     bv_j
        sta     bv_tmp
        iny
        bra     :-
:       tya
        bne     :+
        lda     bv_k
        bne     :+
        cpx     #5 * 2                  ; the ones are always written
        bne     Skip
:       inc     bv_k
        tya
        clc
        adc     #$0080                  ; SNES digit
        phx
        jsr     BtlVwfPost::Glyph
        jsr     BtlVwfPost::AddCode
        plx
Skip:   inx
        inx
        cpx     #6 * 2
        bcc     Pow
        rts
PowLo:  .word   .loword(100000), .loword(10000), 1000, 100, 10, 1
PowHi:  .word   .hiword(100000), 0, 0, 0, 0, 0
.endproc

; name for each character (as btlgfx's CharNameTbl)
BtlCharNameTbl:
        .byte   $00,$01,$02,$03,$04,$05,$06,$07,$08,$03,$00,$03,$06,$09,$01,$05
        .byte   $02,$0a,$0b,$01,$0c,$0d,$0e,$0f

; ------------------------------------------------------------------------------

; [ battle message / dialogue / attack name: spans before DrawText ]

; message a: the text buffer gets 24 blanks, a span draws the GBA text
.proc BtlMsgPrep
        php
        longai
        pha
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        lda     #$0818                  ; messages, 24 cells
        bra     BtlTextPrep
.endproc

.proc BtlDlgPrep
        jsl     CastLine9               ; (who prays: ex/cast9.asm)
        php
        longai
        pha
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        lda     #$0918                  ; dialogue, 24 cells
.endproc

; a = table * 256 + cells (pha, php done)
.proc BtlTextPrep
        phx
        phy
        ldx     #0
        pha
        lda     #$ffff
:       sta     f:$7e74fd,x
        inx
        inx
        cpx     #24
        bcc     :-
        lda     #0
        sta     f:$7e74fd,x
        pla
        ldy     #0
        jsr     BtlSpanAdd2
        ply
        plx
        pla
        plp
        rtl
.endproc

; the attack name window ($34c7 kind, $34c8 id): the full name
.proc BtlNamePrep
        php
        longai
        pha
        phx
        phy
        lda     f:$7e34c8
        and     #$00ff
        sta     f:$7f0000+bv_tmp+2
        tax
        lda     f:$7e34c7
        and     #$0070
        ldy     #0
        cmp     #$10
        bne     :+
        lda     f:$7e34c2
        and     #$0080
        bne     @cmd
        lda     f:$7e34c3
        and     #$00ff
        cmp     #5
        bcs     @cmd
        tax
        lda     f:$7f0000+bv_tmp+2
        jsl     CmdAlias9
        sta     f:$7f0000+bv_tmp+2
@cmd:   lda     #$0408                  ; command, 8 cells
        bra     Add
:       cpx     #0                      ; (no name: no window)
        beq     Done
        cmp     #$20
        bne     :+
        lda     f:BV_ITEM9              ; a 9-bit item (ex/items.asm)
        beq     @i8
        sta     f:$7f0000+bv_tmp+2
@i8:    lda     #$0008                  ; item, 8 cells
        bra     Add
:       cmp     #$40
        bne     Done
        cpx     #$48
        bcc     :+
        txa                             ; monster attack, 8 cells
        sec
        sbc     #$48
        sta     f:$7f0000+bv_tmp+2
        lda     #$0208
        bra     Add
:       ldy     #2                      ; spell: icon, then 7 cells
        lda     #$0107
Add:    jsr     BtlSpanAdd2
Done:   ply
        plx
        pla
        plp
        rtl
.endproc

        .include "../build/u/battle_text.asm"

.export BtlNamePrep, BtlMsgPrep, BtlDlgPrep


; ------------------------------------------------------------------------------

; [ draw mv_str into bv_cells cells at bv_i ] (db = $7f, a16 i16)

; The battle draws its names and numbers again all the time. Text whose
; tiles are still there (each its cell's own, with this text's signature) is
; not drawn nor sent again: a monster's name took a whole frame each time,
; and the battle's clock ran 10% slow (until 2026-12-22;
; test/v3/turn_time.py). One text in 256 is drawn anyway.

.proc Typeset
; width, clipped to the cells
        lda     bv_cells
        asl
        asl
        asl
        sta     bv_tmp                  ; pixels allowed
        stz     mv_px
        lda     mv_len
        sta     bv_hash
        ldy     #0
:       cpy     mv_len
        bcs     :+
        tya
        asl
        tax
        lda     bv_hash                 ; * 5 + the code
        asl
        asl
        adc     bv_hash
        adc     mv_str,x
        sta     bv_hash
        lda     mv_str,x
        tax
        lda     f:FontThinWidth,x
        and     #$00ff
        clc
        adc     mv_px
        sta     mv_px
        iny
        bra     :-
:       lda     mv_px
        cmp     bv_tmp
        bcc     :+
        lda     bv_tmp
:       clc
        adc     #7
        lsr
        lsr
        lsr
        sta     mv_tiles
        jsr     Same                    ; its tiles are there: bv_ids
        beq     :+
        ldy     #bv_ids
        jmp     PutCells
:
        lda     #MV_POOL0               ; render into the first stage tiles
        sta     mv_tile
        jsr     Render
; the cells: a tile of its own each, then blanks
        stz     bv_k
Cell:   lda     bv_k
        cmp     bv_cells
        bcc     BrFix479
        jmp     Done
BrFix479:
        asl
        clc
        adc     bv_i
        sta     bv_j                    ; cell offset
        clc
        adc     bv_mark
        tax
        shorta
        lda     #$ff                    ; row 0 blank
        sta     $7e0000,x
        lda     $7e0001,x
        and     #$fc
        sta     $7e0001,x
        longa
        lda     bv_j
        clc
        adc     bv_main
        tax
        lda     bv_k
        cmp     mv_tiles
        bcs     Blank
        jsr     BtlAlloc                ; a = id (x = cell kept)
        sta     bv_id
        phx
        pha
        lda     bv_k
        asl
        tax
        pla
        sta     bv_ids,x                ; (for the list cache)
        plx
        shorta
        sta     $7e0000,x
        lda     $7e0001,x
        and     #$fc
        ora     bv_id+1
        sta     $7e0001,x
        longa
        ldx     bv_slot                 ; what the tile shows from now on
        jsr     Sig
        sta     bv_sig,x
        lda     bv_k                    ; stage tile k -> queue
        asl
        asl
        asl
        asl
        clc
        adc     #.loword(MV_STAGE)
        jsr     Queue
        bra     Next
Blank:  shorta
        lda     #$ff
        sta     $7e0000,x
        lda     $7e0001,x
        and     #$fc
        sta     $7e0001,x
        longa
Next:   inc     bv_k
        brl     Cell
Done:   rts

; a = the signature of tile bv_k of the text
Sig:    lda     bv_hash
        clc
        adc     bv_k
        ora     #$8000
        rts

; bv_same (and z clear) if each of the mv_tiles cells still has its own tile
; with this text
Same:   stz     bv_same
        inc     bv_turn
        lda     bv_turn
        and     #$00ff
        beq     No
        stz     bv_k
Each:   lda     bv_k
        cmp     mv_tiles
        bcs     Yes
        asl
        adc     bv_i                    ; (carry clear)
        adc     bv_main
        sta     bv_slot                 ; its cell
        and     #$07fe
        tay
        lda     bv_cell,y
        beq     No
        dec
        dec
        tax
        lda     bv_owner,x
        cmp     bv_slot
        bne     No
        jsr     Sig
        cmp     bv_sig,x
        bne     No
        jsr     BtlSlotId
        pha
        lda     bv_k
        asl
        tax
        pla
        sta     bv_ids,x
        inc     bv_k
        bra     Each
Yes:    inc     bv_same
No:     lda     bv_same
        rts
.endproc

; [ the cells of a text: mv_tiles ids from y (bank $7f), then blanks; row 0
;   blank ] (bv_mark, bv_main, bv_i, bv_cells; db = $7f, a16 i16)

.proc PutCells
        lda     bv_mark
        clc
        adc     bv_i
        tax
        lda     bv_cells
        beq     Done
        sta     bv_k
:       lda     $7e0000,x               ; the flags kept, tile $ff
        and     #$fc00
        ora     #$00ff
        sta     $7e0000,x
        inx
        inx
        dec     bv_k
        bne     :-
        lda     bv_main
        clc
        adc     bv_i
        tax
        lda     mv_tiles
        sta     bv_tmp
        lda     bv_cells
        sta     bv_k
:       lda     bv_tmp
        beq     Blank
        dec     bv_tmp
        lda     $7e0000,x
        and     #$fc00
        ora     a:$0000,y
        sta     $7e0000,x
        iny
        iny
        bra     Next
Blank:  lda     $7e0000,x
        and     #$fc00
        ora     #$00ff
        sta     $7e0000,x
Next:   inx
        inx
        dec     bv_k
        bne     :-
Done:   rts
.endproc

; ------------------------------------------------------------------------------

; [ allocate a tile id for the cell at x (bank $7e) ] (db = $7f, a16 i16)

; a free slot, or one whose owner cell no longer holds its id. x kept.

; A cell that owns a tile keeps it: the battle redraws its names and numbers
; in the text buffer all the time and copies the buffer to the window's map
; later or not at all, so with new ids each time the window went on showing
; freed ones, and other text came up in the party's names (2026-12-22).

.proc BtlAlloc
        phx
        stx     bv_tmp+2                ; new owner
        txa
        and     #$07fe
        tay
        lda     bv_cell,y               ; the last slot given to such a cell
        beq     New
        dec
        dec
        tax
        lda     bv_owner,x
        cmp     bv_tmp+2
        bne     New
        stx     bv_slot
        jsr     BtlSlotId                  ; still its own
        plx
        rts
New:
        ldy     #BV_SLOTS
        ldx     bv_rot
Slot:   inx                             ; the next slot: 256-360 (kana ids),
        inx                             ; 128-255 ($380-), 0-127 ($300-)
        cpx     #BV_SLOTS * 2
        bcc     :+
        ldx     #128 * 2
        bra     Try
:       cpx     #256 * 2
        bne     :+
        ldx     #0
        bra     Try
:       cpx     #128 * 2
        bne     Try
        ldx     #256 * 2
Try:    lda     bv_owner,x
        beq     Take
        phx
        tax                             ; does the owner cell hold this id?
        lda     $7e0000,x
        and     #$03ff
        plx
        sta     bv_tmp
        jsr     BtlSlotId
        cmp     bv_tmp
        bne     Take
        dey
        bne     Slot
Take:   stx     bv_rot                  ; (all alive: the rotor's next one)
        lda     bv_tmp+2
        sta     bv_owner,x
        and     #$07fe
        tay
        txa
        stx     bv_slot
        inc
        inc
        sta     bv_cell,y
        jsr     BtlSlotId
        plx
        rts

.endproc

; a = tile id of slot x / 2
.proc BtlSlotId
        txa
        lsr
        cmp     #256
        bcs     :+
        ora     #$0300                  ; $300-$3ff
        rts
:       phx
        sec
        sbc     #256
        tax
        lda     f:BtlKanaIds,x
        and     #$00ff
        plx
        rts
.endproc

; ids English leaves free in the battle font (105): the title's and the save
; screen's, the "HP" the gauges took the place of, Japanese brackets, kana
; ($b6-$c1: the gauges, ex/gauge9.asm)
BtlKanaIds:
        .byte   $04,$05,$06,$07,$14,$15
        .repeat $b6-$8a, i
        .byte   $8a+i
        .endrepeat
        .repeat $80-$77, i
        .byte   $77+i
        .endrepeat
        .repeat $f7-$c9, i
        .byte   $c9+i
        .endrepeat

; such an id -> its slot - 256 (the ids of BtlKanaIds)
BtlKanaSlot:
        .repeat 256, n
        .if n >= $04 .and n <= $07
        .byte   n - $04
        .elseif n >= $14 .and n <= $15
        .byte   4 + n - $14
        .elseif n >= $8a .and n <= $b5
        .byte   6 + n - $8a
        .elseif n >= $77 .and n <= $7f
        .byte   6 + $b6 - $8a + n - $77
        .elseif n >= $c9 .and n <= $f6
        .byte   6 + $b6 - $8a + $80 - $77 + n - $c9
        .else
        .byte   0
        .endif
        .endrepeat

; ------------------------------------------------------------------------------

; [ queue a tile for vram ] a = stage address (bank $7f), bv_id = tile id

.proc Queue
        sta     bv_tmp
; wait while full (the nmi empties it); give up after a while
        ldy     #0
Wait:   lda     bv_qtail
        inc
        cmp     #BV_QMAX
        bcc     :+
        lda     #0
:       cmp     bv_qhead
        bne     Room
        dey
        bne     Wait
        rts                             ; no nmi: the tile is lost
Room:   lda     bv_qtail                ; entry address
        sta     bv_tmp+2
        asl
        asl
        asl
        clc
        adc     bv_tmp+2
        asl                             ; * 18
        clc
        adc     #bv_q
        tay
        lda     bv_id
        sta     a:$0000,y
        phx
        ldx     bv_tmp
        .repeat 8, i
        lda     a:i*2,x
        sta     a:2+i*2,y
        .endrepeat
        plx
        lda     bv_qtail
        inc
        cmp     #BV_QMAX
        bcc     :+
        lda     #0
:       sta     bv_qtail
        rts
.endproc

; ------------------------------------------------------------------------------

; [ battle nmi: send queued tiles ] (any registers; all kept)

.proc BtlVwfNmi
        jsl     GradTop9                ; (the windows' gradient: ex/grad9.asm)
        php
        phb
        longai
        pha
        phx
        phy
        jsl     GaugeSend               ; (gauge9.asm)
        shorta
        lda     #$7f
        pha
        plb
        longa
        lda     bv_magic
        cmp     #BV_MAGIC
        beq     :+
        jmp     Done
:       ldy     #BV_NMI_TILES
Tile:   lda     bv_qhead
        cmp     bv_qtail
        beq     Rows
        jsl     NmiLate                    ; (40 went past the vblank on a busy frame,
        bcs     Stop                    ; and the last ones got lost: kana in the
                                        ; commands, 2026-12-23; test/v3/kana.py)
        sta     bv_ntmp
        asl
        asl
        asl
        clc
        adc     bv_ntmp
        asl
        clc
        adc     #bv_q
        tax
        lda     a:$0000,x               ; id -> vram $5000 + id * 8
        asl
        asl
        asl
        clc
        adc     #$5000
        sta     f:hVMADDL
        inx
        inx
        txa
        sta     f:$4342                 ; dma 4: the 16 bytes
        lda     #16
        sta     f:$4345
        shorta
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$4340
        lda     #<hVMDATAL
        sta     f:$4341
        lda     #$7f
        sta     f:$4344
        lda     #$10
        sta     f:hMDMAEN
        longa
        lda     bv_qhead
        inc
        cmp     #BV_QMAX
        bcc     :+
        lda     #0
:       sta     bv_qhead
        dey
        beq     Done
        jmp     Tile
Stop:   jmp     Done
; tilemap rows, once their tiles are there
Rows:   ldy     #4
Row:    lda     bv_rqhead
        cmp     bv_rqtail
        beq     Done
        jsl     NmiLate
        bcs     Done
        asl
        asl
        tax
        lda     bv_rq,x
        sta     f:hVMADDL
        lda     bv_rq+2,x
        sta     f:$4342
        lda     #$0040
        sta     f:$4345
        shorta
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$4340
        lda     #<hVMDATAL
        sta     f:$4341
        lda     #$7e
        sta     f:$4344
        lda     #$10
        sta     f:hMDMAEN
        longa
        lda     bv_rqhead
        inc
        cmp     #BV_RQMAX
        bcc     :+
        lda     #0
:       sta     bv_rqhead
        dey
        bne     Row
Done:   longa
        ply
        plx
        pla
        plb
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ lists ]

; The inventory (24 rows of 2 items) is a 48-row tilemap scrolled by hdma:
; only the rows around the visible five are drawn in the GBA font (top - 1
; to top + 5); rows that leave get their 8x8 text back. Spell lists (8 rows
; of 3) are drawn whole.

BV_INV_TILEMAP  = $c52a                 ; row r: + r * $80 (2 tile rows)
BV_INV_TEXT     = $8ea6                 ; slot: 48 bytes (12 cells x 2 rows)
BV_INV_DATA     = $321a                 ; slot: 4 bytes (+1 item)
bv_kind         = $de82                 ; 1 inventory, 2 spells
bv_rows         = $de84                 ; 24 bytes: inventory row drawn
bv_top          = $de9c
bv_r            = $de9e
bv_c            = $dea0
bv_base         = $dea2
bv_rqhead       = $dea4
bv_rqtail       = $dea6
bv_rq           = $deb0                 ; 32 x 4: vram, source (bank $7e)
BV_RQMAX        = 32

; A list slot keeps the tile ids of its name (BV_CACHE entries: inventory
; slots 0-47, spells 48-71): the battle copies the lists again every few
; frames, and a slot whose name did not change gets its ids back without
; drawing or sending anything.
BV_CACHE        = 74                    ; (+ 2: equipped hands)
BV_CSIZE        = 20                    ; key (name id + 1), count, 8 ids
bv_cache        = $c400                 ; BV_CACHE x BV_CSIZE
bv_ids          = $ca00                 ; 32 x 2: ids of the last Typeset
bv_busy         = $eaf4                 ; how many draw (main thread); + $100: a list was
                                        ; scrolled meanwhile (in the nmi: BtlListDown)
bv_e            = $dea8                 ; cache entry
bv_nid          = $deaa                 ; name id
bv_bank         = $eaf2                 ; AppendName: the name's bank, twice (not $deae:
                                        ; that is bv_pass, and the item list broke)
bv_tbl          = $deac                 ; name table
bv_pass         = $deae                 ; 1: cached names only

; draw the name of entry bv_e (bv_tbl, bv_nid; bv_mark, bv_main, bv_i,
; bv_cells set): carry set if done (pass 1 does cached names only)
.proc SlotDraw
        jsr     Entry
        lda     bv_cache,x
        dec
        cmp     bv_nid
        beq     BrFix803
        jmp     New
BrFix803:
        jsr     Valid                   ; its ids not given away since?
        bcs     BrFix1053
        jmp     New
BrFix1053:
        lda     bv_cache+2,x            ; cached: write its ids
        sta     mv_tiles
        txa
        clc
        adc     #bv_cache+4
        tay
        jsr     PutCells
Done:   sec
        rts
New:    lda     bv_pass
        cmp     #1
        bne     :+
        clc
        rts
:       lda     bv_tbl
        ldy     bv_nid
        jsr     LoadName
        jsr     Typeset
        jsr     Entry                   ; remember the ids
        lda     bv_nid
        inc
        sta     bv_cache,x
        lda     mv_tiles
        sta     bv_cache+2,x
        ldy     #0
:       lda     bv_ids,y
        sta     bv_cache+4,x
        inx
        inx
        iny
        iny
        cpy     #16
        bcc     :-
        sec
        rts
; carry set if every id of entry x still belongs to its cell (x kept)
Valid:  stx     bv_tmp+2
        stz     bv_k
@id:    lda     bv_k
        cmp     bv_cache+2,x
        bcs     @yes
        asl
        clc
        adc     bv_tmp+2
        tay
        lda     bv_cache+4,y            ; id -> slot
        cmp     #$0300
        bcc     :+
        sbc     #$0300
        bra     :++
:       tax                             ; kana id
        lda     f:BtlKanaSlot,x
        and     #$00ff
        clc
        adc     #256
        ldx     bv_tmp+2
:       asl
        tay
        lda     bv_k                    ; its cell: main + i + 2k
        asl
        clc
        adc     bv_i
        clc
        adc     bv_main
        cmp     bv_owner,y
        bne     @no
        inc     bv_k
        bra     @id
@yes:   sec
        rts
@no:    clc
        rts

; x = entry bv_e * BV_CSIZE
Entry:  lda     bv_e
        asl
        asl
        sta     bv_tmp
        asl
        asl
        clc
        adc     bv_tmp
        tax
        rts
.endproc

; forget entry bv_e
.proc SlotForget
        jsr     SlotDraw::Entry
        stz     bv_cache,x
        rts
.endproc

; TfrInventoryList copied the list: draw the rows around the cursor
.proc BtlListInv
        php
        phb
        longai
        pha
        phx
        phy
        jsr     BtlListEnter
        inc     bv_busy
        lda     #1
        sta     bv_kind
        ldx     #22
:       stz     bv_rows,x
        dex
        dex
        bpl     :-
        lda     #1                      ; cached names first, then new ones
        sta     bv_pass
        lda     f:$7eef86
        and     #$00ff
        jsr     InvSync
        lda     #2
        sta     bv_pass
        lda     f:$7eef86
        and     #$00ff
        jsr     InvSync
        jsr     BtlListLeave
        jmp     BtlListExit
.endproc

; the main thread has drawn something: if the list was scrolled meanwhile (the cursor
; moves in the nmi: until 2026-12-26 its rows were drawn there and then, with the
; variables of the text it interrupted, and names came out mixed), its rows now
; (db = $7f, a16 i16)
.proc BtlListLeave
        dec     bv_busy
        lda     bv_busy
        cmp     #$0100
        bne     Out
        lda     #1
        sta     bv_busy
        lda     bv_kind
        cmp     #1
        bne     BtlListLeave
        lda     #2
        sta     bv_pass
        lda     f:$7eef86
        and     #$00ff
        cmp     #24
        bcs     BtlListLeave
        jsr     InvSync
        bra     BtlListLeave
Out:    rts
.endproc

; carry set: the main thread draws, the rows come after it; else the caller's bv_tmp
; is kept in x, y
.proc BtlListMay
        lda     bv_busy
        and     #$00ff
        beq     :+
        lda     bv_busy
        ora     #$0100
        sta     bv_busy
        sec
        rts
:       ldx     bv_tmp
        ldy     bv_tmp+2
        clc
        rts
.endproc

; a list scrolls (ScrollListDown/Up, before $ef86 changes)
.proc BtlListDown
        php
        phb
        longai
        pha
        phx
        phy
        jsr     BtlListEnter
        lda     bv_kind
        cmp     #1
        bne     :+
        jsr     BtlListMay
        bcs     :+
        phx
        phy
        lda     #2
        sta     bv_pass
        lda     f:$7eef86
        and     #$00ff
        inc
        jsr     InvSync
        pla
        sta     bv_tmp+2
        pla
        sta     bv_tmp
:       jmp     BtlListExit
.endproc

.proc BtlListUp
        php
        phb
        longai
        pha
        phx
        phy
        jsr     BtlListEnter
        lda     bv_kind
        cmp     #1
        bne     :+
        jsr     BtlListMay
        bcs     :+
        phx
        phy
        lda     #2
        sta     bv_pass
        lda     f:$7eef86
        and     #$00ff
        dec
        jsr     InvSync
        pla
        sta     bv_tmp+2
        pla
        sta     bv_tmp
:       jmp     BtlListExit
.endproc

; db = $7f, battle started (a16 i16)
.proc BtlListEnter
        shorta
        lda     #$7f
        pha
        plb
        longa
        lda     bv_magic
        cmp     #BV_MAGIC
        beq     :+
        jsr     BtlVwfReset
:       rts
.endproc

.proc BtlListExit
        longai
        ply
        plx
        pla
        plb
        plp
        rtl
.endproc

; rows top - 1 .. top + 5 drawn, the others 8x8 (a = top)
.proc InvSync
        sta     bv_top
        stz     bv_r
Row:    lda     bv_r
        cmp     #24
        bcs     Done
        tax
        lda     bv_rows,x
        and     #$00ff
        sta     bv_tmp+2                ; drawn now
        lda     bv_r                    ; wanted: top - 1 <= r <= top + 5
        clc
        adc     #1
        cmp     bv_top
        bcc     No
        lda     bv_top
        clc
        adc     #5
        cmp     bv_r
        bcc     No
        lda     bv_tmp+2
        bne     Next
        jsr     DrawRow
        bcc     Next                    ; (pass 1: not cached)
        shorta
        ldx     bv_r
        lda     #1
        sta     bv_rows,x
        longa
        lda     bv_kind                 ; scrolling: send the row (after a
        cmp     #1                      ; copy the whole list goes)
        bne     Next
        lda     bv_pass
        cmp     #2
        bne     Next
        lda     f:$7e1824               ; (a copy is being sent)
        and     #$00ff
        bne     Next
        jsr     QueueRow
        bra     Next
No:     lda     bv_tmp+2
        beq     :+
        jsr     UndoRow
        shorta
        ldx     bv_r
        stz     bv_rows,x
        longa
:       jsr     ForgetRow
Next:   inc     bv_r
        bra     Row
Done:   rts

; both items of row bv_r: carry set if done
DrawRow:
        stz     bv_c
        lda     #1
        sta     bv_tmp+2
@item:  jsr     Slot                    ; x = slot * 4, bv_base = cells
        lda     f:$7e0000+BV_INV_DATA+1,x
        and     #$80ff                  ; id, quantity bit 7 = id bit 8
        bpl     :+
        and     #$00ff
        ora     #$0100
:       beq     @next                   ; no item
        sta     bv_nid
        txa
        lsr
        lsr
        sta     bv_e
        stz     bv_tbl                  ; items
        lda     bv_base
        sta     bv_mark
        clc
        adc     #$0040
        sta     bv_main
        lda     #2                      ; name: cells 1-8 (cell 0 icon)
        sta     bv_i
        lda     #8
        sta     bv_cells
        lda     bv_tmp+2
        pha
        jsr     SlotDraw
        pla
        sta     bv_tmp+2
        bcs     @next
        stz     bv_tmp+2                ; not done
@next:  inc     bv_c
        lda     bv_c
        cmp     #2
        bcc     @item
        lda     bv_tmp+2
        lsr                             ; carry = done
        rts

; forget the names of row bv_r
ForgetRow:
        lda     bv_r
        asl
        sta     bv_e
        jsr     SlotForget
        inc     bv_e
        jmp     SlotForget

; the 8x8 text of both items back (cells 1-8, both rows)
UndoRow:
        stz     bv_c
@item:  jsr     Slot
        txa                             ; text: slot * 48 = slot * 4 * 12
        sta     bv_tmp
        asl
        clc
        adc     bv_tmp
        asl
        asl
        clc
        adc     #BV_INV_TEXT
        tax                             ; text of the slot
        ldy     #2
@cell:  phx
        phy
        tya
        clc
        adc     bv_base
        tay
        lda     $7e0000,x               ; row 0
        phx
        tyx
        sta     $7e0000,x
        plx
        lda     $7e0000+24,x            ; row 1
        tyx
        sta     $7e0040,x
        ply
        plx
        inx
        inx
        iny
        iny
        cpy     #18
        bcc     @cell
        inc     bv_c
        lda     bv_c
        cmp     #2
        bcc     @item
        rts

; x = slot * 4 (slot = r * 2 + c), bv_base = row 0 address of its cell 0
Slot:   lda     bv_r
        asl
        clc
        adc     bv_c
        asl
        asl
        tax
        lda     bv_r                    ; tilemap: r * $80 + c * 14 cells
        xba
        lsr
        sta     bv_base
        lda     bv_c
        beq     :+
        lda     #$001c
:       clc
        adc     bv_base
        clc
        adc     #BV_INV_TILEMAP+2       ; (cell 0 of the text is cell 1)
        sta     bv_base
        rts

; tile rows 1 + 2r and 2 + 2r of the inventory tilemap to vram
QueueRow:
        lda     bv_r
        asl
        inc
        jsr     QueueTileRow
        lda     bv_r
        asl
        inc
        inc
; tile row a of the inventory tilemap ($c4e6: vram $7400, $7600, $7c00 by 16)
QueueTileRow:
        xba
        lsr
        lsr                             ; * $40
        clc
        adc     #$c4e6
        sta     bv_tmp                  ; source
        ldx     #$7400
        cmp     #$c8e6
        bcc     :+
        ldx     #$7600
        sbc     #$0400
        cmp     #$c8e6
        bcc     :+
        ldx     #$7c00
        sbc     #$0400
:       sec
        sbc     #$c4e6
        lsr
        stx     bv_tmp+2
        clc
        adc     bv_tmp+2
        sta     bv_tmp+2                ; vram
        lda     bv_rqtail
        inc
        cmp     #BV_RQMAX
        bcc     :+
        lda     #0
:       cmp     bv_rqhead
        beq     @full
        pha
        lda     bv_rqtail
        asl
        asl
        tax
        lda     bv_tmp+2
        sta     bv_rq,x
        lda     bv_tmp
        sta     bv_rq+2,x
        pla
        sta     bv_rqtail
@full:  rts
.endproc

; the spell list was copied (x = text offset after it): all of it
.proc BtlListMagic
        php
        phb
        longai
        pha
        phx
        phy
        txa
        sec
        sbc     #576                    ; 8 rows x 72 bytes
        sta     f:$7f0000+bv_tmp+2      ; start: char buffer + list (the bank is
                                        ; still $7e: until 2026-12-22 it went there,
                                        ; and every list was taken for the summons)
        jsr     BtlListEnter
        inc     bv_busy
        lda     #2
        sta     bv_kind
        lda     f:$7e1822               ; character
        and     #$00ff
        asl
        tax
        lda     bv_tmp+2
        sec
        sbc     f:MagicListTextBufPtrs,x
        ldy     #0                      ; list: text $000/$240/$480 = data
        cmp     #$0240                  ; 0, 96, 192
        bcc     :+
        ldy     #96
        cmp     #$0480
        bcc     :+
        ldy     #192
:       tya
        clc
        adc     f:MagicListPtrs,x
        sta     bv_base+0               ; spell data (bank $7e)
        sta     bv_top
        lda     #1
        sta     bv_pass
Pass:   stz     bv_r                    ; slot
Spell:  lda     bv_r
        cmp     #24
        bcs     Again
        asl
        asl
        clc
        adc     bv_top
        tax
        lda     $7e0001,x               ; spell id
        and     #$00ff
        beq     Next
        sta     bv_nid
        lda     bv_r
        clc
        adc     #48
        sta     bv_e
        lda     #1                      ; spells
        sta     bv_tbl
        lda     bv_r                    ; row = slot / 3, col = slot mod 3
        ldx     #0
:       cmp     #3
        bcc     :+
        sbc     #3
        inx
        bra     :-
:       sta     bv_c
        asl
        asl
        asl
        sec
        sbc     bv_c                    ; col * 7 cells (14 bytes)
        asl
        sta     bv_c
        txa
        xba
        lsr                             ; row * $80
        clc
        adc     bv_c
        clc
        adc     #BV_INV_TILEMAP
        sta     bv_mark
        clc
        adc     #$0040
        sta     bv_main
        lda     #2                      ; name: cells 1-5 (cell 0 icon)
        sta     bv_i
        lda     #5
        sta     bv_cells
        jsr     SlotDraw
Next:   inc     bv_r
        bra     Spell
Again:  lda     bv_pass
        cmp     #2
        bcs     Done
        inc     bv_pass
        brl     Pass
Done:   jsr     BtlListLeave
        jmp     BtlListExit
.endproc

; the equipped items window was copied: both hands' names
.proc BtlListEquip
        php
        phb
        longai
        pha
        phx
        phy
        jsr     BtlListEnter
        inc     bv_busy
        lda     #2                      ; (cached or drawn)
        sta     bv_pass
        stz     bv_c
Hand:   lda     f:$7e1822               ; character
        and     #$00ff
        asl
        tax
        lda     bv_c
        asl
        asl
        clc
        adc     f:EquipDataPtrs,x
        tax
        lda     $7e0001,x               ; item
        and     #$80ff                  ; quantity bit 7 = id bit 8
        bpl     :+
        and     #$00ff
        ora     #$0100
:       beq     Next
        sta     bv_nid
        stz     bv_tbl
        lda     bv_c
        clc
        adc     #72
        sta     bv_e
        lda     #$d1ec + $80            ; R: left column, L: right
        ldx     bv_c
        beq     :+
        lda     #$d208 + $80
:       sta     bv_mark
        clc
        adc     #$0040
        sta     bv_main
        lda     #2                      ; name: cells 1-8 (cell 0 icon)
        sta     bv_i
        lda     #8
        sta     bv_cells
        jsr     SlotDraw
Next:   inc     bv_c
        lda     bv_c
        cmp     #2
        bcc     Hand
        jsr     BtlListLeave
        jmp     BtlListExit
.endproc

EquipDataPtrs:
        .word   $32da,$32e2,$32ea,$32f2,$32fa

.export BtlListEquip

; per character: spell list text buffers, spell data (as btlgfx)
MagicListTextBufPtrs:
        .word   $0000,$06c0,$0d80,$1440,$1b00
MagicListPtrs:
        .word   $2c7a,$2d9a,$2eba,$2fda,$30fa

.export BtlListInv, BtlListDown, BtlListUp, BtlListMagic
.export BtlVwfPost, BtlVwfNmi, BtlSpanMonster, BtlSpanItem, BtlSpanAttack
.export BtlSpanMagic, BtlSpanCmd, BtlSpanStatus
