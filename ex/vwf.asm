; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/vwf.asm                                                           |
; |                                                                            |
; | description: dialogue VWF renderer (docs/dialogue_vwf_plan.md, D3)        |
; |                                                                            |
; | Text is in FF4 Advance codes: $000-$154 glyphs of the GBA dialogue font,  |
; | $156 newline, $16C end of page, $158-$163 character names, $00C end;      |
; | $16D-$179 a speaker's portrait (ex/face9.asm), $17A/$182 none.           |
; +----------------------------------------------------------------------------+

.segment "ex_vwf"

; ------------------------------------------------------------------------------

; [ start a dialogue text ]

; Called at the end of each GetDlgPtr (field code: d = field_dp, so $b2 is the
; dialogue id and $18-$1a are free). Each finds the GBA text of the SNES
; dialogue in the tables made by tools/gba_dlg.py --import:
;   VwfStartMap   map dialogue: map $1702 (+256 if $1701), string $b2
;   VwfStartE1L   event dialogue bank 1, id $b2
;   VwfStartE1H   event dialogue bank 1, id $b2 + 256
;   VwfStartE2    event dialogue bank 2, id $b2

.a8
.i16
.proc VwfStartE1L
        php
        longa
        lda     $b2
        and     #$00ff
        bra     VwfStartE1HE1
.endproc

.a8
.i16
.proc VwfStartE1H
        php
        longa
        lda     $b2
        and     #$00ff
        ora     #$0100
E1:     sta     $18                     ; id * 3
        asl
        adc     $18
        tax
        lda     f:DlgPtrE1,x
        sta     f:VWF_RAM+(vwf_ptr & $ff)
        lda     f:DlgPtrE1+1,x
        jmp     VwfStartPtr
.endproc
VwfStartE1HE1 := VwfStartE1H::E1

.a8
.i16
.proc VwfStartE2
        php
        longa
        lda     $b2
        and     #$00ff
        sta     $18
        asl
        adc     $18
        tax
        lda     f:DlgPtrE2,x
        sta     f:VWF_RAM+(vwf_ptr & $ff)
        lda     f:DlgPtrE2+1,x
        jmp     VwfStartPtr
.endproc

.a8
.i16
.proc VwfStartMap
        php
        longa
        lda     f:F9_ON                 ; a new map: its own table (P4,
        and     #$00ff                  ; ex/field9.asm)
        beq     :+
        lda     f:F9_IDX
        and     #$00ff
        sta     $18
        asl
        adc     $18
        tax
        lda     f:DlgPtrMap9,x
        sta     $18
        lda     f:DlgPtrMap9+1,x
        sta     $19
        bra     Table
:       lda     $1702                   ; map id (+256 for $1701 != 0)
        and     #$00ff
        tax
        lda     $1701
        and     #$00ff
        beq     :+
        txa
        ora     #$0100
        tax
:       txa
        sta     $18                     ; * 3
        asl
        adc     $18
        tax
        lda     f:DlgPtrMap,x           ; that map's table -> $18-$1a
        sta     $18
        lda     f:DlgPtrMap+1,x
        sta     $19
Table:  lda     $b2                     ; string * 3
        and     #$00ff
        sta     f:VWF_RAM+(vwf_tmp0 & $ff)
        asl
        adc     f:VWF_RAM+(vwf_tmp0 & $ff)
        tay
        lda     [$18],y
        sta     f:VWF_RAM+(vwf_ptr & $ff)
        iny
        lda     [$18],y
        jmp     VwfStartPtr
.endproc

; a16 on entry: A = bytes 1-2 of the 24-bit pointer (byte 2 = bank)
.a16
.i16
.proc VwfStartPtr
        xba
        shorta
        sta     f:VWF_RAM+(vwf_ptr & $ff)+2
        longa
        lda     #VWF_LINES | (VWF_LINES << 8)   ; vram content unknown
        sta     f:VWF_RAM+(vwf_vram_lines & $ff)
        shorta
        lda     #0
        sta     f:VWF_RAM+(vwf_in_name & $ff)
        sta     f:VWF_RAM+(vwf_face & $ff)      ; a new text: no portrait yet
        sta     f:VWF_RAM+(vwf_face & $ff)+1
        sta     f:VWF_RAM+(vwf_left & $ff)+1
        lda     #VWF_LEFT
        sta     f:VWF_RAM+(vwf_left & $ff)
        lda     $cb                     ; auto-scrolling text: no window, so
        sta     f:VWF_MAP_PENDING       ; the nmi sends the plain tilemap
        lda     #0                      ; b = 0 for the caller
        xba
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ decode and draw one page ]

; called from field code, so d = field_dp ($0600) and $18-$1a, $ba, $de,
; $ed are the field's direct page variables.
;
; in place of DecodeDlgText: draws the next page of the text into the page
; buffer for half ($ba & 1), sets $ed (upload needed) and $de (1: the text
; ends after this page)

.a8
.i16
.proc VwfDecodePage
        php
        phb
        lda     #$7f
        pha
        plb
        lda     $ba
        and     #1
        sta     vwf_up_half
        stz     vwf_up_half+1
        longa
        lda     vwf_ptr                 ; text pointer to dp $18-$1a
        sta     $18
        shorta
        lda     vwf_ptr+2
        sta     $1a
        jsr     ClearBuf
        longa
        lda     vwf_left                ; (right of the portrait if any)
        sta     vwf_x
        stz     vwf_line

Loop:   jsr     GetCode                 ; a16 on return
        cmp     #$000c
        bne     :+
        brl     End
:
        cmp     #$016c
        bne     :+
        brl     PageEnd
:
        cmp     #$0156
        bne     :+
        brl     Newline
:
        cmp     #$0155
        bcs     :+
        brl     Glyph
:
        cmp     #$0158
        bcc     Loop                    ; $155-$157: nothing
        cmp     #$0164
        bcs     Other
; character name: draw the default GBA name, then come back
        sec
        sbc     #$0158
        asl3
        clc
        adc     #.loword(VwfNames)
        tax
        lda     #.bankbyte(VwfNames)
        brl     Insert

; $7f0-$7f2: SNES text commands (tools/gba_dlg.py); $180: item name
; ($08fb); $17e, $181: number ($08f8-$08fa); others draw nothing
Other:  cmp     #$016d                  ; $16D-$179: a speaker's portrait (Golbez's
        bcc     NotFace
        cmp     #$017a                  ; $179 until 2026-12-22 nobody's: the last
        bcs     NotFace                 ; speaker's face stayed by his words)
        sec
        sbc     #$016c                  ; character + 1
        sta     vwf_tmp0
        lda     f:$001700               ; (a sub-map only: the portrait is
        and     #$00ff                  ; drawn by the sub-map's nmi)
        cmp     #3
        beq     :+
        brl     Loop
:       lda     vwf_tmp0
        ldx     #VWF_LEFT + FACE_W
        bra     Face
NotFace:
        cmp     #$017a                  ; an NPC or narration: none
        beq     :+
        cmp     #$0182
        bne     NoFace
:       lda     #0
        ldx     #VWF_LEFT
Face:   sta     vwf_face
        lda     vwf_x                   ; at a line's start: the new margin
        cmp     vwf_left                ; now
        bne     :+
        stx     vwf_x
:       stx     vwf_left
        brl     Loop
NoFace: cmp     #$07f0
        beq     Song
        cmp     #$07f1
        beq     Wait
        cmp     #$07f2
        beq     NoKey
        cmp     #$0180
        beq     Item
        cmp     #$0181                  ; (an inn's price)
        beq     :+
        cmp     #$017e
        beq     :+
        brl     Loop
:       jsr     MakeNumber
        ldx     #.loword(VWF_NUMBER)
        lda     #.bankbyte(VWF_NUMBER)
        bra     Insert
Item:   lda     f:$0008fb
        and     #$00ff
        sta     vwf_tmp0
        lda     f:$7fca88               ; FLD_ID8: bit 8 (ex/items.asm)
        and     #$0001
        xba
        ora     vwf_tmp0
        sta     vwf_tmp0
        asl
        adc     vwf_tmp0
        tax
        lda     f:ItemNamePtr+2,x
        pha
        lda     f:ItemNamePtr,x
        tax
        pla
        brl     Insert

; play a song (as text command $03)
Song:   jsr     GetCode
        shorta
        sta     f:$001e01
        lda     #1
        sta     f:$001e00
        phx
        phy
        phb
        lda     #0
        pha
        plb
        jsl     ExecSound_ext
        plb
        ply
        plx
        longa
        jmp     Loop

; wait, then the page goes on without a key (as text command $05)
Wait:   jsr     GetCode
        asl3
        sta     f:$0008f4
        lda     #0
        sta     f:$0008f6
        jmp     Loop

; the text ends here and the window closes without a key (command $06)
NoKey:  shorta
        lda     #2
        sta     $de
        longa
        jmp     Done

; draw the string at A:X (A = bank) in place, then go on with the text
Insert: pha
        lda     $18
        sta     vwf_save
        stx     $18
        shorta
        lda     $1a
        sta     vwf_save+2
        pla
        sta     $1a
        pla                             ; (high byte of the pushed word)
        lda     #1
        sta     vwf_in_name
        longa
        jmp     Loop

Glyph:  sta     vwf_code
        jsr     DrawGlyph
        longa
        brl     Loop

Newline:
        lda     vwf_left
        sta     vwf_x
        inc     vwf_line
        lda     vwf_line
        cmp     #VWF_LINES
        beq     :+
        brl     Loop
:
        bra     Done                    ; window full: next page

End:    shorta
        lda     vwf_in_name
        beq     :+
        stz     vwf_in_name             ; end of a name: back to the text
        longa
        lda     vwf_save
        sta     $18
        lda     vwf_save+2
        sta     $1a
        brl     Loop
.a8                                     ; (reached with a8)
:       lda     #1                      ; end of text: close after a key
        sta     $de
        longa
        bra     Done

PageEnd:
        jsr     PeekCode                ; a GBA page often starts with a
        cmp     #$0156                  ; newline: skip it
        bne     :+
        jsr     GetCode
        jsr     PeekCode
:       cmp     #$000c
        bne     Done
        shorta
        lda     #1                      ; nothing after this page
        sta     $de
        longa

; page done: lines to upload = max(lines drawn, lines in vram for this half)
Done:   lda     vwf_line
        cmp     #VWF_LINES
        bcc     :+
        lda     #VWF_LINES - 1
:       inc
        sta     vwf_lines_used
        stz     vwf_up_line
        ldx     vwf_up_half
        shorta
        cmp     vwf_vram_lines,x
        bcs     :+
        lda     vwf_vram_lines,x
:       sta     vwf_up_end
        stz     vwf_up_end+1
        lda     vwf_lines_used
        sta     vwf_vram_lines,x
        longa
        lda     $18                     ; save the text pointer
        sta     vwf_ptr
        shorta
        lda     $1a
        sta     vwf_ptr+2
        lda     vwf_face                ; the page's portrait (shown with it:
        sta     f:FACE_WANT             ; ex/face9.asm)
        lda     #0                      ; b = 0 for the caller (it was the text's
        xba                             ; address: a direction held as the box
        lda     #1                      ; closed threw the party off the map)
        sta     $ed                     ; upload needed
        plb
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ write the number at $08f8-$08fa as GBA digits to VWF_NUMBER ]

; db = $7f, a16. No leading zeros; "0" for zero.

.a16
.i16
.proc MakeNumber
        lda     f:$0008f8               ; value: tmp1 (low word), tmp0 (high byte)
        sta     vwf_tmp1
        lda     f:$0008fa
        and     #$00ff
        sta     vwf_tmp0
        ldy     #0                      ; output offset
        ldx     #0                      ; power index (4 bytes a power)
        stz     vwf_code                ; 1 once a digit was written
Power:  stz     vwf_width               ; digit
Sub:    lda     vwf_tmp1                ; value - power, if not negative
        sec
        sbc     f:Powers,x
        pha
        lda     vwf_tmp0
        sbc     f:Powers+2,x
        bcc     Done1
        sta     vwf_tmp0
        pla
        sta     vwf_tmp1
        inc     vwf_width
        bra     Sub
Done1:  pla
        lda     vwf_width
        ora     vwf_code
        bne     Put
        cpx     #6 * 4                  ; always write the last digit
        bne     Next
Put:    lda     #1
        sta     vwf_code
        phx
        lda     vwf_width
        asl
        tax
        lda     f:VwfDigits,x           ; two-byte code
        tyx
        sta     .loword(VWF_NUMBER),x
        plx
        iny2
Next:   inx_n   4
        cpx     #7 * 4
        bne     Power
        tyx
        lda     #$000c                  ; end
        sta     .loword(VWF_NUMBER),x
        rts
.endproc

Powers:
        .dword  1000000, 100000, 10000, 1000, 100, 10, 1

; ------------------------------------------------------------------------------

; [ clear the page buffer to the window colour (1) ]

; db = $7f

.a8
.i16
.proc ClearBuf
        longa
        ldx     #0
        lda     #$00ff                  ; plane 0 = $ff, plane 1 = 0
:       sta     .loword(VWF_BUF),x
        inx2
        cpx     #VWF_BUF_SIZE
        bne     :-
        shorta
        rts
.endproc

; ------------------------------------------------------------------------------

; [ read the next code ]

; [$18] -> a (16 bit, returned with a16), pointer advanced

.a8
.i16
.proc GetCode
        longa
        lda     [$18]
        tax
        and     #$0080
        bne     Two
        txa
        and     #$007f
        pha
        lda     #1
        bra     Advance
Two:    txa
        and     #$001f
        asl6
        sta     vwf_tmp0
        txa
        xba
        and     #$003f
        ora     vwf_tmp0
        pha
        lda     #2
Advance:
        clc
        adc     $18
        sta     $18
        bcc     :+
        lda     #$8000                  ; crossed into the next rom bank
        sta     $18
        shorta
        inc     $1a
        longa
:       pla
        cmp     #$07f3                  ; one of several lines (ex/cast9.asm)
        bcc     :++
        beq     :+
        cmp     #$07f4
        bne     :++
        jsl     CastJump9
        shorta
        jmp     GetCode
:       jsl     CastAlt9
        shorta
        jmp     GetCode
:       rts
.endproc

; [ read the next code without moving the pointer ] (a16 in and out)

.a16
.i16
.proc PeekCode
        lda     $18
        pha
        lda     $1a
        pha
        jsr     GetCode
        sta     vwf_tmp1
        pla
        shorta
        sta     $1a
        longa
        pla
        sta     $18
        lda     vwf_tmp1
        rts
.endproc

; ------------------------------------------------------------------------------

; [ draw a glyph ]

; vwf_code: glyph, at (vwf_x, vwf_line); advances vwf_x. db = $7f, a16.
; A glyph that would pass the right edge is not drawn.

.a16
.i16
.proc DrawGlyph
        ldx     vwf_code
        lda     f:FontDlgWidth,x
        and     #$00ff
        sta     vwf_width
        clc
        adc     vwf_x
        cmp     #VWF_COLS * 8 + 1
        bcc     :+
        rts
:       lda     vwf_x
        and     #7
        sta     vwf_shift
        lda     vwf_x
        lsr3
        sta     vwf_col
        lda     vwf_code                ; 48 bytes a glyph (12 rows x 4)
        asl4
        sta     vwf_tmp0
        asl
        clc
        adc     vwf_tmp0
        sta     vwf_gly
        stz     vwf_row

Row:    ldx     vwf_gly
        lda     f:FontDlgGfx,x          ; gba bit 0 (ink)
        sta     vwf_tmp0
        lda     f:FontDlgGfx+2,x        ; gba bit 1 (shadow)
        sta     vwf_tmp1
        ora     vwf_tmp0
        bne     :+
        brl     Next                    ; empty row
:
        sta     vwf_set                 ; ink and shadow: plane 1 set
        lda     vwf_tmp0
        eor     #$ffff
        and     vwf_tmp1
        sta     vwf_clr                 ; shadow only: plane 0 cleared
        stz     vwf_setx
        stz     vwf_clrx
        ldy     vwf_shift
        beq     Offset
:       lsr     vwf_set
        ror     vwf_setx
        lsr     vwf_clr
        ror     vwf_clrx
        dey
        bne     :-

; buffer offset: (((line * 2 + k) * 28 + col) * 16) + ty * 2, py = row + top
Offset: lda     vwf_row
        clc
        adc     #VWF_TOP
        pha
        and     #7
        asl
        sta     vwf_tmp0                ; ty * 2
        pla
        lsr3
        sta     vwf_tmp1                ; k
        lda     vwf_line
        asl
        clc
        adc     vwf_tmp1
        asl2
        sta     vwf_tmp1                ; * 4
        asl3                            ; * 32
        sec
        sbc     vwf_tmp1                ; * 28
        clc
        adc     vwf_col
        asl4
        clc
        adc     vwf_tmp0
        tax
        shorta
        lda     vwf_set+1               ; left tile
        ora     .loword(VWF_BUF)+1,x
        sta     .loword(VWF_BUF)+1,x
        lda     vwf_clr+1
        eor     #$ff
        and     .loword(VWF_BUF),x
        sta     .loword(VWF_BUF),x
        lda     vwf_set                 ; middle tile
        ora     .loword(VWF_BUF)+17,x
        sta     .loword(VWF_BUF)+17,x
        lda     vwf_clr
        eor     #$ff
        and     .loword(VWF_BUF)+16,x
        sta     .loword(VWF_BUF)+16,x
        lda     vwf_setx+1              ; right tile
        ora     .loword(VWF_BUF)+33,x
        sta     .loword(VWF_BUF)+33,x
        lda     vwf_clrx+1
        eor     #$ff
        and     .loword(VWF_BUF)+32,x
        sta     .loword(VWF_BUF)+32,x
        longa

Next:   lda     vwf_gly
        clc
        adc     #4
        sta     vwf_gly
        inc     vwf_row
        lda     vwf_row
        cmp     #12
        beq     :+
        brl     Row
:
        lda     vwf_x
        clc
        adc     vwf_width
        sta     vwf_x
        rts
.endproc

; ------------------------------------------------------------------------------

; [ upload the page (nmi) ]

; called from TfrDlgText when $ed is set: sends up to 2 lines (1792 bytes)
; to vram; after the last one clears $ed and advances the page slot ($ba),
; as the original did. Skips the frame the window tilemap was sent.

.a8
.i16
.proc VwfTfrText
        php
        lda     f:VWF_MAP_PENDING
        beq     NoMap
        lda     #0
        sta     f:VWF_MAP_PENDING
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        lda     #.bankbyte(DlgVwfMapPlain)
        sta     hDMAAB0
        longa
        lda     #.loword(DlgVwfMapPlain)
        sta     hDMAAL0
        lda     #$2c00
        sta     hVMADDL
        lda     #$0800
        sta     hDMADL0
        shorta
        lda     #1
        sta     hMDMAEN
        plp
        rtl
NoMap:  lda     f:VWF_NMI_BUSY
        beq     :+
        lda     #0
        sta     f:VWF_NMI_BUSY
        plp
        rtl
:       longa
        lda     f:VWF_RAM+(vwf_up_line & $ff)
        cmp     f:VWF_RAM+(vwf_up_end & $ff)
        bcs     Finish
        asl
        tax
        lda     f:LineOfs,x             ; source
        clc
        adc     #.loword(VWF_BUF)
        sta     hDMAAL0
        lda     f:VramLineOfs,x         ; destination
        sta     f:VWF_NMI_TMP
        lda     f:VWF_RAM+(vwf_up_half & $ff)
        beq     :+
        lda     #VWF_HALF * 8
:       clc
        adc     #VWF_VRAM
        adc     f:VWF_NMI_TMP
        sta     hVMADDL
        lda     f:VWF_RAM+(vwf_up_end & $ff)
        sec
        sbc     f:VWF_RAM+(vwf_up_line & $ff)
        cmp     #3
        bcc     :+
        lda     #2                      ; at most 2 lines a frame
:       pha
        asl
        tax
        lda     f:LineOfs,x             ; size
        sta     hDMADL0
        pla
        clc
        adc     f:VWF_RAM+(vwf_up_line & $ff)
        sta     f:VWF_RAM+(vwf_up_line & $ff)
        shorta
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        lda     #.bankbyte(VWF_BUF)
        sta     hDMAAB0
        lda     #1
        sta     hMDMAEN
        longa
        lda     f:VWF_RAM+(vwf_up_line & $ff)
        cmp     f:VWF_RAM+(vwf_up_end & $ff)
        bcc     Return
Finish: shorta
        stz     $ed                     ; page in vram
        inc     $ba                     ; next page slot
Return:
        plp
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ prophecy (special $32) ]

; In place of the two decode + transfer calls and the tilemap loop of
; Special_32 (screen in forced blank, no dialogue irq): draws the two pages
; (8 lines) into the two vwf tile halves, sends them, the font copy and the
; plain tilemap with BG3 palette = line (the special fades the lines in by
; animating palettes 0-7), and sets the BG3 tiles to $6000.

.a8
.i16
.proc VwfProphecy
        php
        stz     $ba
        jsl     VwfDecodePage
        jsr     SendPage
        inc     $ba
        jsl     VwfDecodePage
        jsr     SendPage
        stz     $ed
        stz     $ba
        lda     #$80
        sta     hVMAINC
        longa
        lda     #$6000                  ; font copy (frame and blank tiles)
        sta     hVMADDL
        lda     #.loword(WindowGfx)
        ldx     #$1000
        shorta
        ldy     #.bankbyte(WindowGfx)
        jsr     DmaVram
        longa
        lda     #$2c00                  ; tilemap rows 0-15, palette = row / 2
        sta     hVMADDL
        ldx     #0
MapRow: txa
        asl3                            ; x = byte offset, 64 a row, so
        and     #$1c00                  ; (x / 128) << 10 = palette row / 2
        sta     f:VWF_RAM+(vwf_tmp0 & $ff)
        lda     f:DlgVwfMapPlain,x
        cmp     #$2000                  ; outside the text: the blank window
        bne     :+                      ; tile, as the original fills it
        lda     #$20ff
:       ora     f:VWF_RAM+(vwf_tmp0 & $ff)
        sta     hVMDATAL
        inx
        inx
        cpx     #$0400                  ; 16 rows of 32 words
        bne     MapRow
        shorta
        lda     #$06                    ; bg3 tiles at $6000
        sta     hBG34NBA
        longa                           ; every line's shadow (colour 2, which
        ldx     #$38                    ; the SNES's font does not have): the
:       lda     #$4000                  ; ground's blue, until its line comes
        sta     $0cdf,x                 ; (2026-12-22: the map's colour stayed
        txa                             ; there, and all could be read at once)
        sec
        sbc     #8
        tax
        bpl     :-
        plp
        rtl

; send the page just drawn (4 lines) to its tile half
SendPage:
        longa
        lda     $ba
        and     #1
        beq     :+
        lda     #VWF_HALF * 8
:       clc
        adc     #VWF_VRAM
        sta     hVMADDL
        lda     #.loword(VWF_BUF)
        ldx     #VWF_LINES * VWF_LINE_BYTES
        shorta
        lda     #$80
        sta     hVMAINC
        longa
        lda     #.loword(VWF_BUF)
        shorta
        ldy     #.bankbyte(VWF_BUF)
        jsr     DmaVram
        rts

; dma X bytes from Y:A (A 16-bit loword set just before shorta) to vram
DmaVram:
        stx     hDMADL0
        longa
        sta     hDMAAL0
        shorta
        tya
        sta     hDMAAB0
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        lda     #1
        sta     hMDMAEN
        rts
.endproc

; ------------------------------------------------------------------------------

; [ reload the dialogue tiles after the menu ]

; The menu's tilemaps use vram $6000-$7fff: send the font copy ($6000) and
; blank vwf tiles ($6800) again (screen off; FadeInMenu, sub-maps only).

.a8
.i16
.proc VwfReloadVram
        php
        lda     #$80
        sta     hVMAINC
        longa
        lda     #$6000
        sta     hVMADDL
        lda     #.loword(WindowGfx)
        ldx     #$1000
        ldy     #.bankbyte(WindowGfx)
        jsr     Dma
        lda     #$6800
        sta     hVMADDL
        lda     #.loword(VwfBlankGfx)
        ldx     #2 * VWF_HALF * 16
        ldy     #.bankbyte(VwfBlankGfx)
        jsr     Dma
        lda     #VWF_LINES | (VWF_LINES << 8)   ; vram content known again
        sta     f:VWF_RAM+(vwf_vram_lines & $ff)
        lda     #0                      ; b = 0 for the caller
        plp
        rtl

; a16: dma X bytes from Y:A to vram
Dma:    sta     hDMAAL0
        stx     hDMADL0
        shorta
        tya
        sta     hDMAAB0
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        lda     #1
        sta     hMDMAEN
        longa
        rts
.endproc

LineOfs:
        .word   0, VWF_LINE_BYTES, 2 * VWF_LINE_BYTES, 3 * VWF_LINE_BYTES
        .word   4 * VWF_LINE_BYTES
VramLineOfs:
        .word   0, VWF_LINE_BYTES / 2, VWF_LINE_BYTES, 3 * VWF_LINE_BYTES / 2

; ------------------------------------------------------------------------------

; the 12 default character names (GBA strings 244-255), 8 bytes each
VwfNames:
        .incbin "../build/gba/names.bin"


.export VwfStartE1L, VwfStartE1H, VwfStartE2, VwfStartMap
; [ a line of the prophecy a step brighter ] a: its colour (r = g, the ground's
; blue), x = line * 8; its shadow at half of it

.a16
.i16
.proc ProphecyFade9
        sta     $0ce1,x
        and     #$001f
        lsr
        sta     $22                     ; (made again at the next step)
        asl5
        ora     $22
        ora     #$4000
        sta     $0cdf,x
        lda     #0
        shorta
        rtl
.endproc

.export ProphecyFade9
.export VwfDecodePage, VwfTfrText, VwfProphecy, VwfReloadVram
.import WindowGfx


; ------------------------------------------------------------------------------
