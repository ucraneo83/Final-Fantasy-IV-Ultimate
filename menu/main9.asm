; +----------------------------------------------------------------------------+
; | file: menu/main9.asm                                                       |
; |                                                                            |
; | description: FF4 Ultimate W3 L1: Advance's main menu, the right column     |
; |                                                                            |
; | Advance's location window under the commands: the map's title on two      |
; | lines, broken where the GBA breaks it (FldMapTitleBrk, tools/gba_names.py) |
; | (DrawTimeGil draws the play time and gil window). docs/                    |
; | w3_extras_menus_plan.md L1.                                                |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_menu2"

ML9_LINE        = $7fad00               ; 64: line 1: "$02 8" (8 cells at most:
ML9_LINE2       = $7fad40               ; the VWF clears a cell per code) + text
ML9_CELLS       = 8                     ; 64: line 2
ML_T            = $7fad80               ; 2: scratch (own: the bestiary's $1b8c-
ML_N            = $7fad82               ; 2: line 2's offset   $1b9e are the
ML_C            = $7fad84               ; 1: bytes copied      field's while the
ML_PTR          = $7fad85               ; 3 (+1): the title    menu is open)
; ($7fad8a, $7fad8b: F9_ON and the title, kept by MenuVwfEnter)
ML_K            = $7fad89               ; 1: name codes left

; [ the commands: nine, one line each, from the window's first line ]

.a8
.i16
MainCmds9:
        ldy     #0
@c:     phy
        longa
        tya
        asl
        tax
        tya                             ; line 1 + 2 * n
        xba
        lsr                             ; n * $80
        clc
        adc     #bg_pos 23,1
        pha
        lda     f:MainCmdTbl9,x
        tay
        plx
        shorta
        lda     #^MainCmdTbl9
        jsr     B9RowFar
        ply
        iny
        cpy     #9
        bne     @c
        rtl
MainCmdTbl9:
        .addr   MC0, MC1, MC2, MC3, MC4, MC5, MC6, MC7, MC8
MC0:    .byte   ITEM_STR,0
MC1:    .byte   MAGIC_STR,0
MC2:    .byte   EQUIP_STR,0
MC3:    .byte   STATUS_STR,0
MC4:    .byte   ORDER_STR,0
MC5:    .byte   ROW_STR,0
MC6:    .byte   CONFIG_STR,0
MC7:    .byte   ACH_CMD_STR,0
MC8:    .byte   SAVE_STR,0

; [ the location window's text: from DrawTimeGil (every frame: drawn only
;   while its first cell is blank, i.e. once after the window) ]

.a8
.i16
MainLoc9:
        php                             ; (all registers kept: DrawTimeGil
        longai                          ; ended in DrawNum7 before)
        pha
        phx
        phy
        shorta
        phb
        lda     #$7e
        pha
        plb
        ldx     #bg_pos 22,19
        longa
        txa
        clc
        adc     $29
        tax
        shorta
        lda     a:$0000,x
        cmp     #$ff
        beq     :+
        jmp     @done                   ; drawn already
:
        lda     #0                      ; the worlds: "Overworld", "Underworld",
        xba                             ; "Moon" (none until 2026-12-24)
        lda     f:$001700
        cmp     #3
        beq     :+
        tax
        lda     f:LocWorld9,x
        bra     @name
:       lda     f:$7fad8a               ; a new map: its own title (field9.asm
        bne     @new                    ; F9_ON; MapExt9 +23 in F9_EXT, 0: none)
        lda     f:$001701               ; Advance's name of the map (LocMap9,
        and     #1                      ; tools/gba_names.py location_names)
        xba
        lda     f:$001702
        longa
        tax
        shorta
        lda     f:LocMap9,x
        beq     @old                    ; none: the SNES title
@name:  dec
        longa
        and     #$00ff
        tax
        lda     f:LocBrk9,x
        and     #$00ff
        sta     f:ML_N                    ; where line 2 starts (0: none)
        txa
        asl
        tax
        lda     f:LocName9,x
        sta     f:ML_PTR
        lda     #^LocName9
        sta     f:ML_PTR+2
        bra     @draw
.a8                                     ; (a8 again: after the a16 path above)
@new:   lda     f:$7fad8b
        bne     @title
        jmp     @done
@old:   lda     f:$000fe6               ; the map's SNES title (none if the
        bpl     @title                  ; field hides it)
        jmp     @done
@title: longa
        and     #$00ff
        tax
        sta     f:ML_T
        asl
        clc
        adc     f:ML_T
        sta     f:ML_T                    ; title * 3
        lda     f:FldMapTitleBrk,x
        and     #$00ff
        sta     f:ML_N
        lda     f:ML_T
        tax
        lda     f:FldMapTitleTbl,x
        sta     f:ML_PTR
        lda     f:FldMapTitleTbl+2,x
        and     #$00ff
        sta     f:ML_PTR+2
@draw:  shorta
        lda     f:ML_N                    ; line 1: up to the break (or all)
        bne     :+
        lda     #$ff
:       sta     f:ML_N
        ldx     #.loword(ML9_LINE)
        jsr     ML9Copy
        ldx     #bg_pos 22,19
        lda     #^ML9_LINE
        ldy     #.loword(ML9_LINE)
        jsr     B9RowFar
        lda     f:ML_N
        cmp     #$ff
        beq     @done
        longa                           ; line 2: from the break
        lda     f:ML_PTR
        clc
        adc     f:ML_N
        sta     f:ML_PTR
        shorta
        lda     #$ff
        sta     f:ML_N
        ldx     #.loword(ML9_LINE2)
        jsr     ML9Copy
        ldx     #bg_pos 22,20
        lda     #^ML9_LINE
        ldy     #.loword(ML9_LINE2)
        jsr     B9RowFar
@done:  plb
        longai
        ply
        plx
        pla
        plp
        rtl

; [ copy the title at ML_PTR, ML_N bytes at most (to its $00), to $7f:x,
;   after "$02 ML9_CELLS"; a8 ]

.a8
.i16
ML9Copy:
        lda     #$02
        sta     f:$7f0000,x
        lda     #ML9_CELLS
        sta     f:$7f0001,x
        inx
        inx
        phb
        lda     f:ML_PTR+2
        pha
        plb
        longa
        lda     f:ML_PTR
        tay
        shorta
        lda     #0
        sta     f:ML_C
@c:     lda     a:$0000,y
        beq     @end
        cmp     #$06                    ; "$06 slot": a character's name
        bne     @put
        jsr     ML9Name
        bra     @next
@put:   sta     f:$7f0000,x
        inx
@next:  iny
        lda     f:ML_C                  ; (a byte count, as ML_N)
        inc
        sta     f:ML_C
        cmp     f:ML_N
        bne     @c
@end:   lda     #0
        sta     f:$7f0000,x
        plb
        rts

; [ the name of the character in slot (y + 1) to $7f:x: its codes in ram
;   ($1500 + slot * 6, db's low mirror), the padding spaces left out; y at
;   the slot after (a8 i16) ]

ML9Name:
        iny
        lda     f:ML_C                  ; (the slot byte counts)
        inc
        sta     f:ML_C
        lda     a:$0000,y
        cmp     #$10                    ; ($10 + slot in the maps' titles)
        bcc     :+
        sbc     #$10
:
        phy
        longa
        and     #$00ff
        sta     f:ML_T
        asl
        clc
        adc     f:ML_T
        asl
        tay                             ; slot * 6
        shorta
        lda     #6
        sta     f:ML_K
@n:     lda     a:$1500,y
        cmp     #$ff
        beq     @x
        sta     f:$7f0000,x
        inx
        iny
        lda     f:ML_K
        dec
        sta     f:ML_K
        bne     @n
@x:     ply
        rts

; [ hide a window cell (the window animations, HideWindowRow / HideWindowCol):
;   tile low byte a (0) and the attribute's tile bits 8-9 cleared too: a
;   text cell's tile is $100 up (ex/menu_vwf.asm), so writing only the low
;   byte showed pool tile $100 (another string's first letters: "CeCeCe"
;   while the Status window opened) ] (a8, x = buffer address, db $7e)

.a8
HideCell9:
        sta     a:$0000,x
        pha
        lda     a:$0001,x
        and     #$fc
        sta     a:$0001,x
        pla
        rtl

; [ ClearText (menu/system.asm): a cells of two rows (the mark row and the
;   text row) at bg_pos y, carry set: tile $00, clear: $ff (blank); the
;   attribute's tile bits cleared too (a text cell's low byte alone left
;   pool tile $100 / $1ff: the Status window's "Or" + a black block) ]

.a8
ClearText9:
        stz     $1f
        bcs     :+
        dec     $1f
:       pha
        sta     $1d
        sta     $1e
        longa
        tya
        clc
        adc     $29
        tay
        shorta
        phy
        jsr     @row
        ply
        longa
        tya
        clc
        adc     #$0040                  ; next line
        tay
        shorta
        lda     $1e
        sta     $1d
        jsr     @row
        pla
        rtl
@row:   lda     $1f
        sta     a:$0000,y
        lda     a:$0001,y
        and     #$fc
        sta     a:$0001,y
        iny2
        dec     $1d
        bne     @row
        rts

.popseg
