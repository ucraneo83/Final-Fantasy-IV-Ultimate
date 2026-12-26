; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/face9.asm                                                         |
; |                                                                            |
; | description: speaker portraits in dialogue windows, as in the GBA         |
; |                                                                            |
; | The GBA text puts {16D + character} before a speaker's name; ex/vwf.asm   |
; | keeps it over that speaker's pages (vwf_face), starts their text          |
; | FACE_W px further right and leaves the page's portrait in FACE_WANT.      |
; | Here, in the field's nmi (every frame, TfrDlgText) and its dialogue irqs: |
; | - the portrait (the G6 menu portrait of the character's class, 32x32,     |
; |   4bpp: Portrait9 / PortraitPal9) is 16 8x8 sprites (priority 3, tiles    |
; |   $1F0-$1FF at vram $5F00: the last NPC graphic slot, never used, as no   |
; |   map has more than 12 NPCs), in the first four groups of four entries    |
; |   that are free (PutFace), in a palette no sprite on the screen uses as   |
; |   the window opens (ScanPal). FaceTail9 does that at the end of the nmi,  |
; |   a step a frame (before its vram transfers it took their time: a strip   |
; |   of the map stayed in the window after a portrait, 2026-12-22), and      |
; |   FaceMain9 in the main loop when the sprites are drawn again;            |
; | - the vram tiles and the palette under it are saved and put back when it  |
; |   goes, so no sprite there is spoiled;                                    |
; | - the window tiles under it lose their priority (bg3 low priority is     |
; |   below the sprites) and window 2 hides bg1/bg2 in its columns between    |
; |   the dialogue irqs (the window's lines), so the window colour shows      |
; |   through the portrait's transparent pixels.                              |
; | Text and portrait change in the same frame, as on Advance (measured frame |
; | by frame, 2026-12-22: until then the portrait came 3 frames after its     |
; | text): a box opens on the blank half ($bb one page back), its first page |
; | comes 3 frames after it is open; the main loop asks for each page        |
; | (FACE_FLIP 1), the nmi gets its portrait ready behind the old one         |
; | (VwfNmi9, FaceTail9), and the nmi that sends the sprites turns the page   |
; | (TfrSprites9). As the box closes the portrait leaves with the first step. |
; +----------------------------------------------------------------------------+

FACE_X = 8                              ; screen position of the portrait
                                        ; (the box moved 8 left: DlgIrqTop9)
FACE_Y = 20
FACE_TILE = $1f0                        ; its sprite tiles (vram $5F00)
; (Until 2026-12-21 it had OAM entries 80-87 and 116-123 and palette 7: the
; 9th to 12th NPC of a map draw there, so Baigan vanished at the castle door
; while a portrait was shown, and NPCs of palette 7 changed colour.)
FACE_VRAM = $4000 + FACE_TILE * 16
FACE_COL = 2                            ; bg3 columns 2-5 under it
OBJ_PALS = $0ddb                        ; sprite palettes (field cgram copy)
FACE_PAL = $7fb220                      ; word: its palette * 32
FACE_G = $7fb222                        ; 4 words: its groups' offsets in $0300
FACE_GN = $7f9fee                       ; word: groups * 2, 0 not in the buffer
                                        ; (kept over the menus, unlike $7fb...)
FACE_GH = $7fb22c                       ; 8: their high table bytes (by word)
FACE_PEND = $7faf57                     ; nmis until its sprites are put
FACE_USED = $7faf58                     ; bit n: sprite palette n is used
FACE_ATTR = $7fb234                     ; its sprites' last byte

; portrait class of each GBA character (0-11: Cecil, Kain, Rosa, Rydia, Cid,
; Tellah, Edward, Yang, Palom, Porom, Edge, FuSoYa): the first, or the
; second if a party member has it ($ff: none): Cecil paladin / dark knight,
; Rydia adult / child
FaceClass:
        .byte   9, 0,  1, $ff,  5, $ff,  11, 2,  10, $ff,  3, $ff
        .byte   4, $ff,  6, $ff,  7, $ff,  8, $ff,  12, $ff,  13, $ff
        .byte   14, $ff                 ; code $179: Golbez (0x0806DCD4)

; ------------------------------------------------------------------------------

; [ field nmi: the page text upload, then the portrait ]

; field nmi context: d = field_dp, db = 0, a8 i16 (TfrDlgText)

.a8
.i16
.proc VwfNmi9
        lda     f:FACE_BLANK            ; the half a box opens on, before its text
        beq     :++
        lda     $df
        bne     :++
        lda     f:FACE_BUSY             ; (not in a nmi that sends the map's
        bne     :+                      ; tiles too: a step after a box)
        jsl     BlankHalf9
:       lda     #0
        xba
        rtl
:       lda     $ed
        beq     :+
        jsl     VwfTfrText
:       lda     $cb                     ; (auto-scrolling text: none)
        bne     Hide
        lda     $df
        beq     Hide
        cmp     #8                      ; the window fully open?
        beq     Open
        lda     f:FACE_MASK             ; it opens (or closes: the portrait's
        bne     Gone                    ; things back)
        lda     f:FACE_STAGE
        bne     Keep
        lda     f:FACE_FLIP
        bne     Keep
        lda     f:FACE_WANT             ; opening: what is there is saved
        beq     Keep                    ; meanwhile
        lda     $ed
        bne     Keep
        jsr     SaveUnder
        lda     #1
        sta     f:FACE_STAGE
        bra     Keep
Open:   lda     $ed                     ; a page being sent: wait
        bne     Keep
        lda     f:FACE_FLIP             ; one is asked for
        beq     Rest
        cmp     #1
        bne     Keep
        jsr     Change
        bra     Keep
Rest:   lda     f:FACE_SHOWN            ; a page without a portrait after one
        bne     Keep                    ; with: the window's tiles and what was
        lda     f:FACE_MASK             ; under it back (2026-12-22: only as the
        beq     Keep                    ; box closed; a character behind the box
        lda     f:FACE_GN               ; showed through the text)
        bne     Keep
        jsr     PutBack
        bra     Keep
Hide:   lda     f:FACE_MASK
        beq     Keep
Gone:   lda     #0
        sta     f:FACE_FLIP
        sta     f:FACE_SHOWN            ; (its sprites: FacePull9, FaceTail9)
        lda     f:FACE_GN
        bne     Keep
        jsr     PutBack
Keep:   lda     #0                      ; b = 0 for the caller
        xba
        rtl                             ; (sprites: FaceTail9)
.endproc

; ------------------------------------------------------------------------------

; [ field nmi's sprite upload (every frame: VwfNmi9 runs every other one) ]

.a8
.i16
; BG3's base h-scroll while a dialogue window is open: 8, so the box's top
; and bottom borders (drawn at the base scroll, above the 1st and below the
; 2nd dialogue irq) move 8 left with its rows (DlgIrqTop9: $108); back to
; 0 once it is closed (BG3_SHIFT: it was set)
BG3_SHIFT       = $7f9ff0

.proc TfrSprites9
        lda     $94                     ; (the map's tiles go in this nmi: no
        sta     f:FACE_BUSY             ; blanking then, VwfNmi9)
        jsl     StepNmi9                ; (walking steps' tiles: sprite9.asm)
        jsl     TfrSprites
        jsr     Flip                    ; (these sprites' page)
        lda     $df                     ; a dialogue window (opening too)
        beq     Off
        lda     #8
        sta     f:hBG3HOFS
        lda     #0
        sta     f:hBG3HOFS
        lda     #1
        sta     f:BG3_SHIFT
        rtl
Off:    lda     f:BG3_SHIFT
        beq     :+
        lda     #1                      ; (closed: the next one opens on a
        sta     f:FACE_BLANK            ; blank half)
        lda     #0
        sta     f:BG3_SHIFT
        sta     f:hBG3HOFS
        sta     f:hBG3HOFS
        sta     f:FACE_STAGE
:       rtl

; the page that is ready: shown from this frame on (the dialogue irq reads $bb)
Flip:   lda     f:FACE_HOLD             ; (a box just open)
        beq     :+
        dec
        sta     f:FACE_HOLD
        bne     No
:       lda     f:FACE_FLIP
        cmp     #2
        beq     Turn
No:     rts
Turn:   lda     #0
        sta     f:FACE_FLIP
        lda     $bb
        clc
        adc     #$40
        sta     $bb
        rts
.endproc

; ------------------------------------------------------------------------------

; [ a page is asked for: its portrait ready behind the old page, then
;   FACE_FLIP 2 ] (every other nmi: vblank time)

; none -> one: what is under it saved, its tiles, its sprites (FaceTail9);
; one -> another: its tiles and colours in this nmi, the same sprites, and the
; page turns now; one -> none: its sprites leave the buffer (FaceTail9), the
; page turns with their upload, then things are put back

.a8
.i16
.proc Change
        lda     f:FACE_WANT
        cmp     f:FACE_SHOWN
        beq     Ready
        lda     f:FACE_SHOWN
        bne     Other
        lda     f:FACE_WANT             ; (0 with 0 is Ready)
        lda     f:FACE_MASK             ; the one before just left: first its
        beq     :+                      ; things back
        jmp     PutBack
:       lda     f:FACE_STAGE
        bne     :+
        jsr     SaveUnder
        lda     #1
        sta     f:FACE_STAGE
        rts
:       lda     #0
        sta     f:FACE_STAGE
        jsr     SavePal
        lda     #$df                    ; (window tiles below the sprites)
        jsr     PrioSet
        lda     #FACE_X                 ; window 2: its columns
        sta     hWH2
        lda     #FACE_X + 31
        sta     hWH3
        lda     #1
        sta     f:FACE_MASK
        lda     f:FACE_WANT
        sta     f:FACE_SHOWN
        jmp     LoadFace                ; (FaceTail9: its sprites, then the page)
Other:  lda     f:FACE_WANT
        sta     f:FACE_SHOWN
        beq     Ready                   ; (FaceTail9 takes the sprites away)
        jsr     LoadFace
        jsr     SendPal                 ; (the buffer goes with the next nmi)
        lda     #0
        jmp     TfrSprites9::Turn
Ready:  lda     #2
        sta     f:FACE_FLIP
        rts
.endproc

; [ no portrait any more: what was under it, the window's tiles ]

.proc PutBack
        lda     #0
        sta     f:FACE_MASK
        jsr     RestoreUnder
        lda     #$ff
        jsr     PrioSet
        stz     hWH2                    ; (as InitHWRegs)
        lda     #$ff
        sta     hWH3
        rts
.endproc

; [ its colours to cgram now ]

.proc SendPal
        longa
        lda     f:FACE_PAL
        tay
        lsr
        shorta
        ora     #$80
        sta     hCGADD
        ldx     #32
:       lda     OBJ_PALS,y
        sta     hCGDATA
        iny
        dex
        bne     :-
        rts
.endproc

; ------------------------------------------------------------------------------

.pushseg
.segment "ex_portail"
.a8
.i16

; [ the end of the field nmi ] (db = 0; what it changes in the sprite buffer
;   goes to the screen with the next nmi)

.proc FaceTail9
        lda     f:FACE_SHOWN
        beq     None
        lda     $df
        cmp     #8
        bne     None                    ; the box closes: it goes
        lda     f:FACE_GN
        bne     Out
        lda     f:FACE_PEND
        beq     Hold
        dec
        sta     f:FACE_PEND
        bne     Out
        jsr     UnderFace9
Out:    lda     #0                      ; b = 0 for the caller
        xba
        rtl
Hold:   lda     f:FACE_HOLD             ; (with the first page: not before it)
        cmp     #2
        bcs     Out
        jsr     PutFace
        lda     f:FACE_FLIP             ; they go with the next nmi: so its page
        beq     Out
        lda     #2
        sta     f:FACE_FLIP
        bra     Out
None:   lda     f:FACE_GN
        beq     :+
        jsr     PullFace
:       lda     f:UF_N
        beq     :+
        jsr     UnderFace9
:       lda     $df
        beq     Out
        cmp     #8
        bcs     Out
        jsr     ScanPal
        bra     Out
.endproc

; [ the main loop, after an nmi (WaitVblankShort, WaitVblankLong): the sprites
;   may have been drawn again ] (all registers kept)

; (once a frame in the field: it also comes back with b = 0, which the SNES
; code counts on after 8-bit work: tax)
.proc FaceMain9
        xba
        lda     #0
        xba
        pha
        lda     f:FACE_SHOWN
        beq     Left
        lda     f:FACE_GN
        bne     :+
No:     pla
        jml     _15c23d
Left:   lda     f:FACE_MASK             ; it just left: until the window's tiles
        beq     No                      ; are back, nobody behind them
        phx
        phy
        bra     Under
:       phx
        phy
        jsr     PullFace
        jsr     UnderFace9
        jsr     PutFace
        bra     Back
Under:  jsr     UnderFace9
Back:   ply
        plx
        lda     #0
        xba
        pla
        jml     _15c23d
.endproc

; ------------------------------------------------------------------------------

; [ the 16 sprites: into the sprite buffer for its upload, one row of the
;   portrait in each group of 4 entries that has none on the screen (the
;   first ones: in front of the others) ]

.a8
.i16
.proc PutFace
        lda     $08
        pha
        lda     $09
        pha
        stz     $08                     ; sprite 0-15
        ldx     #0                      ; group * 16
        ldy     #0                      ; groups taken * 2
Group:  lda     $0301,x
        cmp     #$e0
        bcc     Next
        lda     $0305,x
        cmp     #$e0
        bcc     Next
        lda     $0309,x
        cmp     #$e0
        bcc     Next
        lda     $030d,x
        cmp     #$e0
        bcc     Next
        jsr     Row
        cpy     #8
        beq     Done
Next:   longa
        txa
        clc
        adc     #16
        tax
        shorta
        cpx     #$0200
        bne     Group
Done:   longa
        tya
        sta     f:FACE_GN
        lda     #0
        shorta
        pla
        sta     $09
        pla
        sta     $08
        rts
; row $08 / 4 in group x; y + 2
Row:    phx
        longa
        txa
        tyx
        sta     f:FACE_G,x
        lsr4
        tay                             ; its high table byte: 8x8, x < 256
        shorta
        lda     $0500,y
        sta     f:FACE_GH,x
        lda     #0
        sta     $0500,y
        txy
        plx
        phx
        lda     #FACE_X
        sta     $09
:       lda     $09
        sta     $0300,x
        clc
        adc     #8
        sta     $09
        lda     $08
        and     #$0c
        asl
        adc     #FACE_Y
        sta     $0301,x
        lda     $08
        ora     #<FACE_TILE
        sta     $0302,x
        lda     f:FACE_ATTR
        sta     $0303,x
        inx4
        inc     $08
        lda     $08
        and     #3
        bne     :-
        plx
        iny2
        rts
.endproc


; [ and out of the buffer again (what is still there) ]

.proc PullFace
        longa
        lda     f:FACE_GN
        tax
        lda     #0
        sta     f:FACE_GN
        shorta
        cpx     #0
        beq     Done
Row:    dex2
        phx
        longa
        lda     f:FACE_G,x
        tay
        shorta
        txa                             ; the row's tiles
        asl
        ora     #<FACE_TILE
        cmp     $0302,y
        bne     Next
        ora     #3
        cmp     $030e,y
        bne     Next
        lda     #$f0
        sta     $0301,y
        sta     $0305,y
        sta     $0309,y
        sta     $030d,y
        lda     f:FACE_GH,x
        pha
        longa
        tya
        lsr4
        tax
        shorta
        pla
        sta     $0500,x
Next:   plx
        bne     Row
Done:   rts
.endproc

; [ while the window opens ($df 1-7): the palettes of 20 more sprites; at 7 one
;   that none has (the last such one, 7-0; 7 if all are used) -> FACE_PAL,
;   FACE_ATTR ]

.proc ScanPal
        lda     $08
        pha
        lda     $df
        dec
        bne     :+
        sta     f:FACE_USED
:       longa
        and     #$00ff
        asl4                            ; ($df - 1) * 80
        sta     f:VWF_NMI_TMP
        asl2
        clc
        adc     f:VWF_NMI_TMP
        tax
        shorta
        lda     f:FACE_USED
        sta     $08
        ldy     #20
Obj:    cpx     #$0200
        bcs     Last
        lda     $0301,x
        cmp     #$e0
        bcs     Next
        lda     $0303,x
        lsr
        and     #7
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Bits,x
        plx
        ora     $08
        sta     $08
Next:   inx4
        dey
        bne     Obj
Last:   lda     $08
        sta     f:FACE_USED
        lda     $df
        cmp     #7
        bne     Out
        ldx     #7
        lda     f:$7059e8               ; (V_FOG, vm9.asm: palettes 4-7 are in it)
        beq     :+
        ldx     #3
        lda     $08
        asl4
        sta     $08
:       lda     $08
:       asl
        bcc     Got
        dex
        bpl     :-
        ldx     #7
Got:    longa
        txa
        asl
        shorta
        ora     #$31                    ; priority 3, tile bit 8
        sta     f:FACE_ATTR
        longa
        txa
        asl5
        sta     f:FACE_PAL
        shorta
Out:    pla
        sta     $08
        rts
Bits:   .byte   $01,$02,$04,$08,$10,$20,$40,$80
.endproc

; [ the characters under the portrait: off the screen from when a page with one
;   is up, back when it goes ] (entries 64-127)

; (the window's tiles there have no priority, so a character behind it showed
; through the portrait's transparent corners: map $056, 2026-12-22)

UF_N            = $7f9fec               ; word: sprites taken * 2 (not at $7fb...
                                        ; as the rest: the menus save vram there)
UF_X            = $7fb2a2               ; 16 words: their offsets in $0400
UF_Y            = $7fb2c2               ; 16 words: their y

.proc UnderFace9
        lda     $df
        cmp     #8
        bne     Back
        lda     f:FACE_WANT
        ora     f:FACE_SHOWN
        ora     f:FACE_MASK             ; (a frame after the portrait: the window
        beq     Back                    ; is not in front of them yet, 2026-12-23)
        ldx     #0
Obj:    lda     $0400,x
        cmp     #FACE_X + 32
        bcs     Next
        lda     $0401,x
        cmp     #FACE_Y - 8
        bcc     Next
        cmp     #FACE_Y + 32
        bcc     Hide
        cmp     #75                     ; line 83, the box's last, is the next
        bcc     Next                    ; page's first and has no priority
        cmp     #83                     ; either: an 8 x 8 piece on it ends
        bcs     Next                    ; within the box
Hide:   jsr     Take
Next:   inx4
        cpx     #$0100
        bne     Obj
        rts
Back:   longa
        lda     f:UF_N
        beq     None
        tax
        lda     #0
        sta     f:UF_N
        shorta
:       dex2
        phx
        lda     f:UF_Y,x
        pha
        longa
        lda     f:UF_X,x
        tax
        shorta
        lda     $0401,x                 ; (not drawn again since)
        cmp     #$f0
        bne     :+
        lda     1,s
        sta     $0401,x
:       pla
        plx
        bne     :--
None:   shorta
        rts
; entry x: noted and off the screen
Take:   phy
        lda     $0401,x
        pha
        txy
        longa
        lda     f:UF_N
        tax
        beq     New
Same:   dex2                            ; noted before: its new y
        tya
        cmp     f:UF_X,x
        beq     Put
        cpx     #0
        bne     Same
        lda     f:UF_N
        cmp     #32
        bcs     Full
        tax
New:    tya
        sta     f:UF_X,x
        lda     f:UF_N
        inc2
        sta     f:UF_N
Put:    shorta
        lda     1,s
        sta     f:UF_Y,x
        lda     #$f0
        sta     $0401,y
Full:   shorta
        tyx
        pla
        ply
        rts
.endproc

; [ a box is about to open: its text page 0, on the half before it (blank) ]

.a8
.i16
.proc DlgOpen9
        lda     $cb                     ; (auto-scrolling text: as the SNES)
        beq     :+
        lda     #$ee                    ; ($ec there; two rows on, or a page being
        bra     :++                     ; replaced showed its last rows on top)
:       lda     #$ac
:       sta     $bb
        stz     $ba
        lda     #0
        sta     f:FACE_FLIP
        sta     f:FACE_HOLD
        sta     f:YN_ON                 ; (no YES / NO box yet)
        sta     f:YN_GIL
        rtl
.endproc

; [ the main loop asks for the next page ] / [ z set: it is shown ]

.proc FlipAsk9
        lda     f:FACE_FLIP
        bne     Out                     ; asked already
        lda     #1
        sta     f:FACE_FLIP
        lda     #20                     ; (never for ever)
        sta     f:VWF_WAIT
        lda     $bb                     ; the first page: 3 frames after the box
        cmp     #$ac                    ; is open, as on Advance
        bne     Out
        lda     $ba
        cmp     #2
        bcs     Out
        lda     #4
        sta     f:FACE_HOLD
        lda     f:FACE_WANT             ; whoever is behind its portrait goes now: the
        beq     Out                     ; box loses its priority there with the next nmi
        jsr     UnderFace9              ; (a hat was seen in it for a frame, 2026-12-25)
Out:    rtl
.endproc

.proc FlipDone9
        lda     f:FACE_FLIP
        beq     Out
        lda     f:VWF_WAIT
        dec
        sta     f:VWF_WAIT
        bne     Out
        sta     f:FACE_FLIP             ; no nmi does it (not on a map)
        lda     $bb
        clc
        adc     #$40
        sta     $bb
        lda     #0
Out:    rtl
.endproc

; [ the box closes: the portrait's sprites out of the buffer (main loop) ]

.proc FacePull9
        lda     f:FACE_GN
        beq     :+
        jsr     PullFace
        lda     #0
        xba
:       rtl
.endproc

; [ blank text half 1, two lines a nmi (what of it was written) ]

.proc BlankHalf9
        lda     f:VWF_RAM+(vwf_vram_lines & $ff)+1
        bne     :+
        sta     f:FACE_BLANK
        rtl
:       dec                             ; from the last two lines on
        and     #$fe
        pha
        longa
        and     #$00ff
        beq     :+
        lda     #VWF_LINE_BYTES         ; (2 lines, in words)
:       clc
        adc     #VWF_VRAM + VWF_HALF * 8
        sta     hVMADDL
        lda     #.loword(VwfBlankGfx)
        sta     hDMAAL0
        lda     #2 * VWF_LINE_BYTES
        sta     hDMADL0
        shorta
        lda     #^VwfBlankGfx
        sta     hDMAAB0
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        lda     #1
        sta     hMDMAEN
        pla
        sta     f:VWF_RAM+(vwf_vram_lines & $ff)+1
        bne     :+
        sta     f:FACE_BLANK            ; (done: the next box need not wait)
:       rtl
.endproc
.export DlgOpen9, FlipAsk9, FlipDone9, FacePull9

.popseg

; ------------------------------------------------------------------------------

; [ load portrait a (character + 1): tiles to vram, colours to its palette ]

.a8
.i16
.proc LoadFace
        longa                           ; (16-bit: tax takes b too)
        and     #$00ff
        dec
        asl
        tax
        shorta
        lda     f:FaceClass+1,x         ; a second class in the party?
        cmp     #$ff
        beq     First
        sta     f:VWF_NMI_TMP
        ldy     #0                      ; party records $1000 + $40 * slot
Scan:   lda     $1000,y
        and     #$1f
        beq     Next
        lda     $1001,y
        and     #$0f
        cmp     f:VWF_NMI_TMP
        beq     Found
Next:   longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Scan
First:  lda     f:FaceClass,x
Found:  longa
        and     #$00ff
        pha
        xba                             ; class * 512: its tiles
        asl
        clc
        adc     #.loword(Portrait9)
        sta     hDMAAL0
        shorta
        lda     #^Portrait9
        sta     hDMAAB0
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     #1                      ; a to b, 2 registers ($2118/9)
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        longa
        pla                             ; class * 32: its colours (1-15;
        asl5                            ; 0 is transparent)
        clc
        adc     #32
        pha                             ; (the end)
        sec
        sbc     #32
        tax
        lda     f:FACE_PAL
        tay
Pal:    lda     f:PortraitPal9,x
        sta     OBJ_PALS,y
        iny2
        inx2
        txa
        cmp     1,s
        bne     Pal
        pla
        shorta
        lda     #1
        sta     f:FACE_PEND
        rts
.endproc

; ------------------------------------------------------------------------------

; [ save / restore the sprite tiles and the palette under the portrait ]

.a8
.i16
.proc SaveUnder
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     hRVMDATAL               ; (the read latch)
        lda     #$81                    ; b to a, 2 registers ($2139/a)
        sta     hDMAP0
        lda     #<hRVMDATAL
        sta     hDMAB0
        ldx     #.loword(FACE_SAVE)
        stx     hDMAAL0
        lda     #^FACE_SAVE
        sta     hDMAAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        rts
.endproc

.proc SavePal                           ; (once the box is open: ScanPal)
        longa
        lda     f:FACE_PAL
        tay
        ldx     #0
:       lda     OBJ_PALS,y
        sta     f:FACE_PALSAVE,x
        iny2
        inx2
        cpx     #32
        bne     :-
        shorta
        rts
.endproc

.a8
.i16
.proc RestoreUnder
        lda     #$80
        sta     hVMAINC
        ldx     #FACE_VRAM
        stx     hVMADDL
        lda     #1
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #.loword(FACE_SAVE)
        stx     hDMAAL0
        lda     #^FACE_SAVE
        sta     hDMAAB0
        ldx     #512
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
        longa
        lda     f:FACE_PAL
        tay
        ldx     #0
:       lda     f:FACE_PALSAVE,x
        sta     OBJ_PALS,y
        iny2
        inx2
        cpx     #32
        bne     :-
        shorta
        rts
.endproc

; ------------------------------------------------------------------------------

; [ window tiles under the portrait: priority off ($df) / on ($ff) ]

; bg3 right screen ($2C00, DlgVwfMap): in each of the 4 page slots its first
; 4 tile rows (2 text lines), columns 2-5: 4 column DMAs (vram increment 32)
; from FacePrio (off) or FaceNoPrio (on): 32 rows each

; (DlgVwfMap's entry of row, col: $2000 | its vwf tile, as in ex/ex.asm)
FacePrio:
.repeat 4, col
    .repeat 32, row
        .if (row .mod 8) < 4
        .word   VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col
        .else
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
        .endif
    .endrepeat
.endrepeat
FaceNoPrio:
.repeat 4, col
    .repeat 32, row
        .word   $2000 | (VWF_TILE0 + ((row / 8) .mod 2) * VWF_HALF + ((row .mod 8) / 2) * (2 * VWF_COLS) + (row .mod 2) * VWF_COLS + col)
    .endrepeat
.endrepeat

.a8
.i16
.proc PrioSet
        ldx     #.loword(FacePrio)      ; a = $df: off, else on
        cmp     #$df
        beq     :+
        ldx     #.loword(FaceNoPrio)
:       stx     hDMAAL0
        lda     #^FacePrio
        sta     hDMAAB0
        lda     #$81                    ; vram increment 32 words
        sta     hVMAINC
        lda     #1                      ; a to b, $2118/9
        sta     hDMAP0
        lda     #<hVMDATAL
        sta     hDMAB0
        ldx     #$2c00 + FACE_COL
:       stx     hVMADDL
        ldy     #64
        sty     hDMADL0
        lda     #1                      ; (the source goes on: next column)
        sta     hMDMAEN
        inx
        cpx     #$2c00 + FACE_COL + 4
        bne     :-
        lda     #$80
        sta     hVMAINC
        rts
.endproc

; ------------------------------------------------------------------------------

; [ dialogue irqs: bg3 tiles (as before), and with a portrait window 2 hides
;   bg1/bg2 in its columns over the window's lines; the box 8 pixels left
;   (bg3 h-scroll $108, was $100): centred in Advance's 15 cells, x 0-239,
;   the field masking x 240-255 (InitHWRegs) ]

.a8
.proc DlgIrqTop9
        lda     #$08                    ; right screen, the box at x 0-239
        sta     hBG3HOFS                ; ($108: one write, in place of the
        lda     #$01                    ; irq's $100; a line between the two
        sta     hBG3HOFS                ; showed the top border unshifted)
        lda     $bb                     ; dialogue window scroll position
        sta     hBG3VOFS                ; (as the irq did)
        stz     hBG3VOFS
        lda     #$06                    ; bg3 tiles at $6000 (vwf)
        sta     hBG34NBA
        lda     f:FACE_MASK
        beq     :+
        lda     #$bb                    ; bg1/bg2: window 1 inverted (as
        sta     hW12SEL                 ; before) or window 2
:       rtl
.endproc

.a8
.proc DlgIrqBtm9
        lda     #$08                    ; left screen, 8 left as the box
        sta     hBG3HOFS                ; (TfrSprites9; in place of the
        stz     hBG3HOFS                ; irq's 0)
        lda     $df                     ; dialogue window height
        asl3
        eor     #$ff
        clc
        adc     #5
        sta     hBG3VOFS                ; bg3 v-scroll (as the irq did)
        stz     hBG3VOFS
        lda     #$02                    ; bg3 tiles back at $2000
        sta     hBG34NBA
        lda     f:FACE_MASK
        beq     :+
        lda     #$33                    ; as InitHWRegs
        sta     hW12SEL
:       rtl
.endproc

.a8
.proc DlgHofs9                          ; (InitDlgIRQ, every frame of a box:
        lda     #$08                    ; it set 0, which left the top
        sta     hBG3HOFS                ; border, above the 1st irq, where
        stz     hBG3HOFS                ; it was)
        rtl
.endproc

.import _15c23d: far
.export FaceTail9, FaceMain9, VwfNmi9, DlgIrqTop9, DlgIrqBtm9, TfrSprites9, DlgHofs9
