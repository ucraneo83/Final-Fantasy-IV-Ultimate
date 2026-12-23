; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/gauge9.asm                                                        |
; |                                                                            |
; | description: the battle's time gauges, as on Advance                       |
; |                                                                            |
; | Beside each character's HP (the most HP left out, as there): empty when    |
; | an action is over, 32 pixels when the next turn comes, then a yellow line  |
; | until that action is over (watched on Advance, 2026-12-23). The SNES game  |
; | counts each wait down (timer 3 of the character's seven at $2a04); the     |
; | wait's length is noted as it is set (GaugeTimer).                          |
; |                                                                            |
; | Six text tiles of BG3 a gauge (tools/gba_names.py GAUGE, kana ids) in      |
; | palette 3, which no text of the battle has: colour 1 the window, 2 the     |
; | frame, 3 its dark edge and, on the frame's middle line alone, the bar:     |
; | white or yellow, by hdma (channel 3) for each row. The battle's nmi writes |
; | the cells into the window's map in wram, which it sends every few frames.  |
; +----------------------------------------------------------------------------+

GAUGE_ID        = $b6                   ; left end, right end, bar 0-8, full
GAUGE_CELL      = $bf16                 ; the first row's, in the main window's map
GAUGE_LINE      = 155                   ; the first row's middle line
GAUGE_MAIN      = 19                    ; that line in bg3's map (& $1ff); in the
GAUGE_CMD       = 123                   ; copies beside the commands and for
GAUGE_TARGET    = 371                   ; choosing a target
GAUGE_FRAME     = $5ef7
GAUGE_DARK      = $4a52
GAUGE_WHITE     = $7fff
GAUGE_YELLOW    = $039f

G_MAX           = $7ffe00               ; 5 words: each character's wait
G_W             = $7ffe0a               ; word: pixels, bit 15 yellow
G_N             = $7ffe0c               ; word: the row (0-4) drawn next
G_T             = $7ffe0e               ; 2 words
G_SENT          = $7ffe12               ; word: 0 the row below is on the screen
G_CELLS         = $7ffe14               ; 6 words: a row's cells
G_TBL           = $7ffe20               ; 61: the hdma table
G_SHOWN         = $7ffe60               ; 5 words: each character's G_W
G_ROW           = $7ffe6a               ; word: that row * $40
G_COL           = $7ffe6c               ; word: its line's colour
G_TICK          = $7ffe6e               ; word: frames
G_KEY           = $7ffe70               ; 5 words: what each row shows

.pushseg
.segment "ex_portail"

; [ a timer is set ] (battle SetTimer: x its place from $2a04, $d4 the time;
;   a8, all kept)

.a8
.i16
.proc GaugeTimer
        php
        longa
        pha
        phy
        phx
        ldy     #0
        txa
:       cmp     #3                      ; timer 3 of character y / 2
        beq     Mine
        sec
        sbc     #21
        bcc     Out
        iny2
        cpy     #10
        bcc     :-
        bra     Out
Mine:   tyx
        lda     $d4
        sta     f:G_MAX,x
Out:    plx
        ply
        pla
        plp
        rtl
.endproc
.export GaugeTimer

; [ the battle's hdma is set up ] (InitHDMA: db = 0, a8 i16; the first
;   timers are set by then: G_MAX is not cleared)

.a8
.i16
.proc GaugeInit
        phb
        lda     #0
        pha
        plb
        ldx     #0
:       lda     f:Table,x
        sta     f:G_TBL,x
        inx
        cpx     #TableEnd - Table
        bne     :-
        longa                           ; (the last battle's)
        lda     #0
        ldx     #8
:       sta     f:G_SHOWN,x
        dex2
        bpl     :-
        sta     f:G_N
        sta     f:G_SENT
        sta     f:G_TICK
        shorta
        lda     #$03                    ; $2121 twice, $2122 twice
        sta     $4330
        lda     #<hCGADD
        sta     $4331
        ldx     #.loword(G_TBL)
        stx     $4332
        lda     #^G_TBL
        sta     $4334
        plb
        lda     #$8f                    ; hdma 0-2, 7, and 3
        rtl
.endproc
.export GaugeInit

Table:
        .byte   127, 15, 15, <GAUGE_DARK, >GAUGE_DARK
        .byte   GAUGE_LINE - 127, 15, 15, <GAUGE_DARK, >GAUGE_DARK
        .repeat 5
        .byte   1, 15, 15, <GAUGE_WHITE, >GAUGE_WHITE
        .byte   11, 15, 15, <GAUGE_DARK, >GAUGE_DARK
        .endrepeat
        .byte   0
TableEnd:

; [ the gauges ] (end of the battle nmi: d = 0, db = $7e, a8 i16; b = 0 back)

.a8
.i16
.proc BtlGauge
        longa
        lda     #GAUGE_FRAME            ; palette 3 (InitPal: the menus' orange)
        sta     $ed50 + 14 * 2
        lda     #GAUGE_DARK
        sta     $ed50 + 15 * 2
; where the bars' lines are: the party's window, or its copy for choosing a
; target, 4 lines lower for each window it lies over (bg3's v-scroll by line)
        lda     #GAUGE_MAIN
        sta     f:G_T
        lda     #GAUGE_CMD
        sta     f:G_T+2
        lda     $4d
        and     #$0080
        beq     :+
        lda     #GAUGE_TARGET
        sta     f:G_T
        sta     f:G_T+2
:
        ldx     #GAUGE_LINE * 4
Line9:  txa
        lsr2
        sec
        adc     $7d14,x
        and     #$01ff
        cmp     f:G_T
        beq     Here
        cmp     f:G_T+2
        beq     Here
        txa
        clc
        adc     #16
        tax
        cpx     #(GAUGE_LINE + 16) * 4
        bcc     Line9
        bra     Rows                    ; (it slides: as it was)
Here:   txa
        lsr2
        sec
        sbc     #127
        shorta
        sta     f:G_TBL + 5
        longa
; one row a frame: all of them took the battle's clock 9% of its time
; (test/v3/turn_time.py)
Rows:   lda     f:G_N
        sta     f:G_T
        ldx     #0
Who:    lda     f:Prop,x                ; the row's character: the row-th shown
        tay                             ; (CheckShowCharName)
        lda     a:$0000,y
        and     #$00ff
        beq     Next
        phx
        lda     f:Order,x
        tax
        lda     $f2c1,x
        plx
        and     #$00ff
        bne     Next
        lda     f:G_T
        beq     Found
        dec
        sta     f:G_T
Next:   inx2
        cpx     #10
        bne     Who
        lda     #$4000                  ; nobody: blank
        jsr     Seen
        bcc     :+
        jmp     Turn
:       lda     #$00ff
        ldx     #10
:       sta     f:G_CELLS,x
        dex2
        bpl     :-
        lda     #GAUGE_DARK
        sta     f:G_COL
        bra     Put
Found:  jsr     Width
        txa                             ; the character (x: as his timer's), bits 8-11
        xba
        ora     f:G_W
        jsr     Seen
        bcc     :+
        jmp     Turn
:       jsr     Draw
; into the three maps the window has in wram (sent every few frames), and
; GaugeSend puts it on the screen itself, the colour with it
Put:    lda     f:G_N
        xba
        lsr
        lsr
        sta     f:G_ROW                 ; * $40
        asl
        tax
        lda     GAUGE_CELL - 2,x        ; attributes: the HP's
        and     #$e000
        sta     f:G_T
        .repeat 6, i
        lda     f:G_CELLS + 2 * i
        ora     f:G_T
        sta     f:G_CELLS + 2 * i
        sta     GAUGE_CELL + 2 * i,x
        sta     GAUGE_CELL + $0340 + 2 * i,x ; (beside the commands)
        sta     GAUGE_CELL + $1828 + 2 * i,x ; (for choosing a target)
        .endrepeat
        lda     #1
        sta     f:G_SENT
Turn:   lda     f:G_N
        inc
        cmp     #5
        bcc     :+
        lda     #0
:       sta     f:G_N
        lda     #0
        shorta
        rtl

.a16
; carry set: row G_N shows a already (all five rows are drawn again now and
; then all the same: the windows' maps are the battle's)
Seen:   pha
        lda     f:G_N
        asl
        tax
        lda     f:G_TICK
        inc
        sta     f:G_TICK
        and     #$00ff
        cmp     #5
        pla
        bcc     New
        cmp     f:G_KEY,x
        beq     :+
New:    sta     f:G_KEY,x
        clc
:       rts

; the bar of the character with the record y, order x: G_W
Width:  lda     a:$0003,y               ; dead or stone: empty
        and     #$00c0
        pha
        lda     f:Timer,x
        tay
        lda     f:Order,x
        and     #$00ff
        asl
        tax
        pla
        beq     Alive
Zero:   jmp     Empty
Alive:  lda     a:$0002,y               ; the timer's flags: 0, it waits
        and     #$00ff
        beq     Waits
        jmp     Full
Waits:  lda     f:G_MAX,x
        beq     Zero
        sta     f:G_T
        lda     #0
        sta     f:G_T+2
        lda     $3538                   ; frames left of this step of the timers
        and     #$00ff                  ; (0: an action, or the step just now:
        bne     :+                      ; what is shown stays, but a full gauge)
        lda     f:G_SHOWN,x
        bmi     Step
        jmp     Set
:       phx                             ; frames of a step, and gone by in it
        pha
        lda     $16ac
        and     #$0007
        asl
        tax
        lda     f:Speed,x
        sec
        sbc     1,s
        bcs     :+
        lda     #0
:       sta     f:G_T+2
        pla
        plx
Step:   lda     f:G_T                   ; steps gone by
        sec
        sbc     a:$0000,y
        bcc     Empty
        phx
        pha
        lda     $16ac
        and     #$0007
        asl
        tax
        lda     f:Speed,x
        tay
        lda     f:G_T+2                 ; frames gone by
:       clc
        adc     1,s
        dey
        bne     :-
        sta     f:G_T+2
        lda     f:Speed,x               ; the whole wait's
        tay
        lda     #0
:       clc
        adc     f:G_T
        dey
        bne     :-
        sta     f:G_T
        pla
        plx
        lda     f:G_T+2                 ; 32 * those / these
        cmp     f:G_T
        bcs     All
        phx
        ldx     #5
        ldy     #0
:       asl
        pha
        tya
        asl
        tay
        pla
        cmp     f:G_T
        bcc     :+
        sbc     f:G_T
        iny
:       dex
        bne     :--
        plx
        tya
        cmp     f:G_SHOWN,x             ; it never goes back (a yellow one,
        bcs     Set                     ; $8000, ends)
        lda     f:G_SHOWN,x
        bpl     Set
        tya
        bra     Set
All:    lda     #32
        bra     Set
Empty:  lda     #0
        bra     Set
Full:   lda     #$8000
Set:    sta     f:G_W
        sta     f:G_SHOWN,x
        rts

; its six cells, and its line's colour
Draw:   lda     #$0c00 | GAUGE_ID
        sta     f:G_CELLS
        inc
        sta     f:G_CELLS + 10
        lda     #GAUGE_YELLOW
        sta     f:G_COL
        lda     f:G_W
        bpl     White
        lda     #$0c00 | GAUGE_ID + 11
        sta     f:G_CELLS + 2
        sta     f:G_CELLS + 4
        sta     f:G_CELLS + 6
        sta     f:G_CELLS + 8
        rts
White:  lda     #GAUGE_WHITE
        sta     f:G_COL
        ldx     #0
Cell:   lda     f:G_W                   ; 0-8 of this cell's pixels
        cmp     #8
        bcc     :+
        lda     #8
:       pha
        clc
        adc     #$0c00 | GAUGE_ID + 2
        sta     f:G_CELLS + 2,x
        lda     f:G_W
        sec
        sbc     1,s
        sta     f:G_W
        pla
        inx2
        cpx     #8
        bne     Cell
        rts

Speed:  .word   1, 2, 4, 6, 8, 11, 11, 11       ; BattleSpeedTbl + 1
Order:  .word   1, 3, 0, 4, 2           ; as CharOrderTbl
Prop:   .word   $2080, $2180, $2000, $2200, $2100
Timer:  .word   $2a07 + 21, $2a07 + 63, $2a07, $2a07 + 84, $2a07 + 42
.endproc
.export BtlGauge

; [ a row drawn since: to the screen, in its three places ] (first in the text's
;   part of the nmi, BtlVwfNmi: a16 i16, any db; a, x lost)

.a16
.i16
.proc GaugeSend
        lda     f:G_SENT
        bne     :+
        rtl
:
        lda     #0
        sta     f:G_SENT
        shorta
        lda     #$80
        sta     f:hVMAINC
        longa
.macro  gauge_to addr
        lda     f:G_ROW
        clc
        adc     #addr
        sta     f:hVMADDL
        .repeat 6, i
        lda     f:G_CELLS + 2 * i
        sta     f:hVMDATAL
        .endrepeat
.endmacro
        gauge_to $7058
        gauge_to $71f8
        gauge_to $79cc
        lda     f:G_ROW                 ; its line: entry 2 + 2 * row
        lsr
        lsr
        lsr
        sta     f:G_ROW                 ; row * 8
        lsr
        lsr
        clc
        adc     f:G_ROW                 ; * 10
        tax
        lda     f:G_COL
        sta     f:G_TBL + 10 + 3,x
        rtl
.endproc
.export GaugeSend

; [ too late to send more in this nmi? ] (BtlVwfNmi, here for want of room)
; carry set from line 246 on: the maps' and the rest still have to go
; (lines 225-261 are the vblank; a16, all kept)
.a16
.i16
.proc NmiLate
        pha
        shorta
        lda     f:hSTAT78               ; (the counter's low byte is read first)
        lda     f:hSLHV
        lda     f:hOPVCT
        xba
        lda     f:hOPVCT
        lsr                             ; line 256 on
        bcs     :+
        xba
        cmp     #246
        bcs     :+
        cmp     #225                    ; not in the vblank at all
        bcc     No
        clc
        longa
        pla
        rtl
No:     sec
:       longa
        pla
        rtl
.endproc

.popseg
