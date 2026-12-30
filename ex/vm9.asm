; +----------------------------------------------------------------------------+
; | file: ex/vm9.asm                                                           |
; |                                                                            |
; | description: FF4 Ultimate R7: the new maps' own scripts, with their people |
; |                                                                            |
; | tools/gba_actors.py compiles a GBA map script to the byte code run here    |
; | (build/u/vm9.asm: VM_* commands, a record per map). As on Advance, the     |
; | map's script, the talk with someone and each person's own script run side  |
; | by side, a step a frame. Messages, battles, warps and gifts are SNES       |
; | events (EvtPtr9), run as a script reaches them.                            |
; |                                                                            |
; | Time is the SNES's: a walk of speed 4 is a pixel a frame and "wait n" is n |
; | frames (Advance runs both, everywhere, 1.25 times as fast).                |
; |                                                                            |
; | People are drawn here (Vm9Draw), not by the SNES's npc code: $08fe is 0 on |
; | these maps. Their tiles use the npc slots of vram, one per kind of person. |
; +----------------------------------------------------------------------------+

; (GetTopCharPtr, PlayerPalTbl: sprite9.asm)
.import MovePlayer: far, CheckPlayerMoveSub: far, DrawPlayerSub: far, DrawNPCs: far, ResetSprites: far
.import UpdateCaveWaterGfx: far, InitBG1Tilemap: far, InitBG2Tilemap: far
.import WaitVblankLong: far, PlaySfx: far, UpdateScrollSub: far

VM_RAM          = $705000               ; .. $7059ff, save ram: what is in $7f does
                                        ; not outlive the menu and every battle
.define VMA(o)  (VM_RAM & $ffff) + o

V_ON            = VMA $00               ; this map has a script
V_LOCK          = VMA $01               ; the player cannot move ..
V_OWNER         = VMA $38               ; 16: .. until this script lets him, or ends
V_READY         = VMA $02               ; the map is shown
V_GEN           = VMA $03               ; + 1 when a map (script) starts
V_LOOK          = VMA $04               ; the leader's graphic + 1 (0: his own)
V_RES           = VMA $05               ; an event's answer (special $b9)
V_BANK          = VMA $06               ; the script's bank
V_NUM           = VMA $07               ; people placed since the map loaded
V_HDR           = VMA $08               ; 16: the map's record
V_SPR           = VMA $0a               ; 16: its people's graphics
V_CAM           = VMA $0c               ; 16: who the screen follows (0: the leader)
V_CDX           = VMA $0e               ; 16: that one's place on the screen
V_CDY           = VMA $10
V_PEND          = VMA $12               ; 16: an event to run when the script stops
V_FIGHT         = VMA $14               ; it is a battle: the script starts over
V_TURN          = VMA $15               ; who is spoken to has yet to turn round
V_QSRC          = VMA $16               ; 24: tiles on their way to vram (nmi)
V_QDST          = VMA $1a               ; 16
V_QLEN          = VMA $1c               ; 16: 0: none
V_QSLOT         = VMA $1e
V_COUNT         = VMA $1f               ; people drawn this frame
V_SLOT          = VMA $20               ; 12: a slot's graphic + 1
V_FULL          = VMA $2c               ; 12: its tiles are there
V_EV            = VMA $40               ; 16: an event for the main loop, $ffff none
V_FIFTH         = VMA $42               ; 4-0: at 0 Advance's own clock stands still
V_TINT          = VMA $43               ; the background's colours: 0 as they are
V_FADE          = VMA $44               ; steps of a fade left
V_FTIME         = VMA $45               ; frames a step
V_FLEFT         = VMA $46               ; to the next
V_COL           = VMA $48               ; 3 words: red, green, blue, 0-31.99 (8.8)
V_DCOL          = VMA $4e               ; 3 words: what a step adds
V_FRESH         = VMA $54               ; the colours are to be made again
V_GONE          = VMA $55               ; the leader is hidden (op 60)
V_POSED         = VMA $56               ; he is drawn here, in a pose
V_BEGUN         = VMA $57               ; someone's script has yet to have its first turn
V_LOADING       = VMA $58               ; the map is being made ready
V_TMP           = VMA $5a               ; 16: the map's own flags (ops 33-36)
V_BRI           = VMA $5e               ; steps of the picture's own fade left
V_BDIR          = VMA $5f               ; 1: brighter, $ff: darker
V_BTIME         = VMA $60               ; frames a step
V_BLEFT         = VMA $61
V_FLASH         = VMA $62               ; frames of a flicker left
V_FLN           = VMA $63               ; and of this colour
V_FLC           = VMA $64               ; 9: its two colours, the one it ends with
V_FLW           = VMA $6d               ; which
V_RING          = VMA $5c               ; 16: the ring of stars: how wide, * 8
V_VAR           = VMA $80               ; 64 words
VM_VARS         = 64

V_WAVE          = VMA $9e0              ; frames the picture has rippled (+ 1), 0: it does not
V_WBUF          = VMA $9e1              ; the lines ready for the next frame: 0, 1; $ff none
V_WAMP          = VMA $9e2
V_FOG           = VMA $9e8              ; how thick the fog is (of 16), + 1; 0: this map has none
V_WHITE         = VMA $9e9              ; how white it all is (of 16)
V_WTIME         = VMA $9ea              ; frames a step
V_WNEXT         = VMA $9eb              ; .. left
V_THUN          = VMA $9ed              ; frames of lightning left
V_CLR           = VMA $9ee              ; $5a: the scene after THE END (clear9.asm), on the
                                        ; Lunar Ruins' entrance: its script stays quiet
V_BIG           = VMA $9ec              ; the map has a person of 32 x 32: slots 8-11
W_COLS          = $706000               ; 512: every colour, while it is white
V_AT            = VMA $9e4              ; 16: the leader's cell when last looked at
V_SHUT          = VMA $9e6              ; frames the held cells are looked after
W_LINES         = $705c00               ; 2 x 256: 32 lines of each layer's h-scroll
W_KEPT          = $705e00               ; 5 x 8: the party's HP, MP, what ails them
V_PALS          = VMA $900              ; 112 words: the map's own colours 16-127

; the leader (0), the map's script (1), a talk (2), then people: 64 bytes each
R_USED          = VMA $100
R_ID            = R_USED + 1
R_NUM           = R_USED + 2
R_KIND          = R_USED + 3
R_FLAG          = R_USED + 4            ; see RF_*
R_X             = R_USED + 6            ; 16: pixels
R_Y             = R_USED + 8
R_DIR           = R_USED + 10           ; the way it walks (0 up, 1 right ..)
R_FACE          = R_USED + 11           ; the way it looks
R_SPR           = R_USED + 12           ; index in the map's graphics
R_SLOT          = R_USED + 13           ; vram slot, $ff none yet
R_TALK          = R_USED + 14           ; 16: script when spoken to, 0 none
R_SPEED         = R_USED + 16           ; quarters of a pixel a frame
R_CNT           = R_USED + 17           ; steps left
R_PIX           = R_USED + 18           ; pixels left of this one
R_ACC           = R_USED + 19
R_RUN           = R_USED + 20           ; a script of its own runs
R_PC            = R_USED + 21           ; 16
R_WAIT          = R_USED + 23           ; 16
R_SELF          = R_USED + 25           ; 16: whom the script moves
R_TICK          = R_USED + 27           ; frames to the next step picture
R_STEP          = R_USED + 28           ; 0, 1
R_SPIN          = R_USED + 29           ; frames of a turn on the spot left
R_WSPD          = R_USED + 30           ; a walker's speed and pause
R_WPAUSE        = R_USED + 31
R_WLEFT         = R_USED + 32
R_BACK          = R_USED + 33           ; the way it looked before a talk
R_MX            = R_USED + 34           ; the cell it holds
R_MY            = R_USED + 35
R_REST          = R_USED + 39           ; the way it looks once its script ends
R_PIC           = R_USED + 40           ; its picture (RF_POSE),
R_MIRR          = R_USED + 41           ; mirrored
R_WHIRL         = R_USED + 42           ; frames to a quarter of a turn, 0: it does not whirl
R_WLEFT2        = R_USED + 43
VM_REC          = 64
VM_RECS         = 32
RF_SEEN         = $01                   ; drawn
RF_STILL        = $02                   ; does not step on the spot
RF_HOLDS        = $04                   ; its cell is shut
RF_BLINK        = $08
RF_KEEP         = $10                   ; walks without turning
RF_POSE         = $20                   ; shows R_PIC until it turns or walks
RF_HIGH         = $40                   ; upstairs: before the front layer
POSED           = 6                     ; a leader's graphic starts at this picture
K_STAR          = 8                     ; .. V_RING / 8 pixels away
K_ORB           = 7                     ; kind: circles the leader (R_WSPD: where, of
VM_TIMER        = $2e                   ; 256), this variable / 375 pixels away
P_LEADER        = 0
P_MAP           = VM_REC
P_TALK          = 2 * VM_REC
P_FIRST         = 3 * VM_REC
P_END           = VM_RECS * VM_REC
VM_STAND        = 20                    ; frames a picture, standing (as Advance)
VM_QMAX         = $0180                 ; bytes a frame to vram

; direct page (the field's, scratch while this runs)
D_PTR           = $18                   ; 24: the script's bank
D_X             = $1c                   ; 16: the script's record
D_S             = $3d                   ; 16: whom it moves

.pushseg
.segment "ex_vm"
.a8
.i16

; call a routine of bank 0 (rts), and come back
.macro bank0 target
        .local  back
        xba                             ; (b = 0: it does tax with 16-bit x)
        lda     #0
        xba
        phk
        per     back - 1
        pea     $ffbe                   ; (an rtl: InitCharProp_ext's)
        jml     target
back:
.endmacro

; ------------------------------------------------------------------------------

; [ a sub-map is loaded ] (LoadSubMap, after InitNPCs; screen off, no nmi)

.proc Vm9Load
        phb
        php
        shorta
        longi
        lda     #^VM_RAM
        pha
        plb
        stz     a:V_ON
        inc     a:V_GEN
        ldx     #0
        stx     a:V_QLEN
        jsr     Grown
        stz     a:V_FOG
        stz     a:V_WHITE
        stz     a:V_THUN
        lda     f:F9_ON
        cmp     #1                      ; (0, 2: a vanilla map)
        bne     Plain
        lda     f:F9_IDX
        cmp     #FOG_IDX
        bne     :+
        lda     #17
        sta     a:V_FOG
:       lda     f:F9_IDX
        cmp     #CLR_IDX
        bne     :+
        lda     a:V_CLR
        cmp     #$5a
        bne     :+
        lda     f:$7e1706
        cmp     #CLR_X
        bne     No
        lda     f:$7e1707
        cmp     #CLR_Y
        beq     Plain
No:     stz     a:V_CLR                 ; (come in to play)
:       lda     f:F9_IDX
        longa
        and     #$00ff
        sta     D_PTR
        asl
        adc     D_PTR
        tax
        lda     f:Vm9Maps,x
        sta     a:V_HDR
        shorta
        lda     f:Vm9Maps+2,x
        beq     Plain
        sta     a:V_BANK
        inc     a:V_ON
        lda     #0                      ; (his level: from the cell he comes in at)
        sta     f:$7e06d2
        jsr     Start
        bra     Out
Plain:  stz     a:V_LOOK                ; (a scene's leader stays from map to map)
        jsr     Himself
Out:    jsr     CidStop                 ; (cid9.asm)
        plp
        plb
        lda     #0
        xba
        lda     #0
        rtl
.endproc

; [ the leader hidden, or in a pose, as a scene ended: seen again ]
.proc Himself
        lda     f:V_POSED | $700000
        beq     :+
        lda     #0
        sta     f:V_POSED | $700000
        sta     f:V_GONE | $700000
        sta     $d3
:       rts
.endproc

; [ no scene runs ] (the title; a game starts: StartExt9)
.proc Vm9Reset
        lda     #0
        sta     f:V_ON | $700000
        sta     f:V_LOOK | $700000
        sta     f:V_QLEN | $700000
        sta     f:$700000 | (V_QLEN+1)
        sta     f:V_CLR | $700000       ; the scene after THE END is over (until 2026-12-29 it was
        rtl                             ; not, and the Lunar Ruins' voice kept quiet for good)
.endproc

; [ the map's script from its start, up to where the map shows ]

.proc Start
        inc     a:V_GEN
        ldx     #P_END - 1
:       stz     a:R_USED,x
        dex
        bpl     :-
        ldx     #11
:       stz     a:V_SLOT,x
        stz     a:V_FULL,x
        dex
        bpl     :-
        stz     a:V_BIG
        lda     f:F9_IDX
        cmp     #BIG_IDX
        bne     :+
        inc     a:V_BIG
        lda     #BIG_SPR+1
        sta     a:V_SLOT+8
        lda     #BIG_MORE+1
        sta     a:V_SLOT+9
        inc
        sta     a:V_SLOT+10
        inc
        sta     a:V_SLOT+11
:       lda     #$ff
        sta     a:R_SPR
        sta     a:R_SLOT                ; (the leader, for his poses)
        sta     a:R_SLOT+P_MAP
        sta     a:R_SLOT+P_TALK
        stz     a:V_GONE
        stz     a:V_POSED
        stz     a:V_BEGUN
        lda     a:V_LOOK
        beq     :+
        jsr     LookId                  ; (who it is, from the map before)
        sta     a:R_ID
        bra     :++
:       dec
        sta     a:R_ID
:       stz     a:V_LOCK
        stz     a:V_READY
        stz     a:V_NUM
        stz     a:V_RES
        stz     a:V_FIGHT
        stz     a:V_TURN
        ldx     #0
        stx     a:V_CAM
        stx     a:V_QLEN
        dex
        stx     a:V_PEND
        stx     a:V_EV
        lda     #0
        sta     $d3                     ; the leader is drawn
        lda     a:V_BANK
        sta     D_PTR+2
        ldx     a:V_HDR                 ; .addr script, graphics; 4 palettes
        stx     D_PTR
        ldy     #0
        longa
        lda     [D_PTR],y
        sta     a:R_PC+P_MAP
        iny
        iny
        lda     [D_PTR],y
        sta     a:V_SPR
        shorta
        jsr     Pals
        stz     a:V_TINT
        stz     a:V_FADE
        stz     a:V_FRESH
        stz     a:V_BRI
        stz     a:V_FLASH
        stz     a:V_WAVE
        ldx     #0
        stx     a:V_TMP
        stx     a:V_RING
        lda     #1
        sta     a:V_LOADING
        sta     a:R_RUN+P_MAP
        sta     a:R_USED
        sta     a:R_USED+P_MAP
        ldx     #600
Go:     phx
        jsr     RunAll
        plx
        lda     a:V_READY
        bne     Shown
        lda     a:R_RUN+P_MAP
        beq     Shown
        jsr     Blank                   ; a frame (nothing is seen yet)
        dex
        bne     Go
Shown:  inc     a:V_READY
        stz     a:V_LOADING
        jsr     Slots
        ldx     #0                      ; every graphic at once
Next:   lda     a:V_SLOT,x
        beq     :+
        lda     a:V_FULL,x
        bne     :+
        phx
        txa
        jsr     VmQueue
        jsr     Send                    ; (all of it: the screen is off)
        plx
        lda     #1
        sta     a:V_FULL,x
:       inx
        cpx     #12
        bne     Next
        rts
.endproc

; [ the people's palettes ] (D_PTR: the map's record; its byte 4: which; the
; leaders' only while the leader looks like Rosa, whose palette they leave)
.proc Pals
        ldy     #4
        lda     a:V_LOOK
        cmp     #6
        beq     :+
        lda     #$f0
        bra     Some
:       lda     #$ff
Some:   and     [D_PTR],y
        sta     D_X
        iny
        ldx     #0
Next:   lda     #32
        sta     D_X+1
        lsr     D_X
        bcc     Skip
:       lda     [D_PTR],y
        sta     f:$000ddb,x
        iny
        inx
        dec     D_X+1
        bne     :-
        bra     Go
Skip:   iny
        inx
        dec     D_X+1
        bne     Skip
Go:     cpx     #$0100
        bne     Next
        rts
.endproc

; [ the leaders' palettes were loaded ] (LoadPlayerPal9): a map may have others
.proc Vm9Pals
        lda     f:V_ON | $700000
        cmp     #1
        bne     Out
        lda     f:$001700
        cmp     #3                      ; (the world has none)
        bne     Out
        phb
        php
        shorta
        longi
        phx
        phy
        ldx     D_PTR
        phx
        ldx     D_PTR+1
        phx
        ldx     D_X
        phx
        lda     #^VM_RAM
        pha
        plb
        ldx     a:V_HDR
        stx     D_PTR
        lda     a:V_BANK
        sta     D_PTR+2
        jsr     Pals
        plx
        stx     D_X
        plx
        stx     D_PTR+1
        plx
        stx     D_PTR
        ply
        plx
        plp
        plb
Out:    rtl
.endproc

; [ the map's palettes were loaded ] (LoadMapPal9): kept, for the tints

.proc Vm9Colors
        lda     f:V_ON | $700000
        cmp     #1
        beq     :+
        rtl
:       phb
        php
        lda     #^VM_RAM
        pha
        plb
        jsr     FogLoad
        longa
        ldx     #222
:       lda     f:$000cfb,x
        sta     a:V_PALS,x
        dex
        dex
        bpl     :-
        shorta
        lda     a:V_TINT
        beq     :+
        jsr     Tinted
:       lda     a:V_WHITE
        beq     :+
        jsr     Whiten
:       plp
        plb
Out:    rtl
.endproc

; [ the background's colours * V_COL / 31 ] (as Advance: its people stay as they are)

D_CR            = $18                   ; 16: a color's place in TintR and so on
D_CG            = $1a
D_CB            = $3d
D_CC            = $3f

.proc Tinted
        phx
        phy
        ldx     D_X
        phx
        longa
        lda     a:V_COL                 ; (its high byte * 32 words)
        and     #$1f00
        lsr2
        sta     D_CR
        lda     a:V_COL+2
        and     #$1f00
        lsr2
        sta     D_CG
        lda     a:V_COL+4
        and     #$1f00
        lsr2
        sta     D_CB
        ldy     #222
Next:   lda     a:V_PALS,y
        and     #$001f
        asl
        ora     D_CR
        tax
        lda     f:TintR,x
        sta     D_CC
        lda     a:V_PALS,y
        lsr4
        and     #$003e
        ora     D_CG
        tax
        lda     f:TintG,x
        ora     D_CC
        sta     D_CC
        lda     a:V_PALS,y
        xba
        lsr
        and     #$003e
        ora     D_CB
        tax
        lda     f:TintB,x
        ora     D_CC
        tyx
        sta     f:$000cfb,x
        dey
        dey
        bpl     Next
        lda     a:V_FOG                 ; (the fog keeps its own)
        and     #$00ff
        beq     :++
        ldx     #62
:       lda     a:V_PALS + 128,x
        sta     f:$000cdb + 160,x
        dex
        dex
        bpl     :-
:       shorta
        plx
        stx     D_X
        ply
        plx
        stz     a:V_FRESH
        rts
.endproc

TintR:
.repeat 32, F
.repeat 32, C
        .word   C * F / 31
.endrepeat
.endrepeat
TintG:
.repeat 32, F
.repeat 32, C
        .word   (C * F / 31) << 5
.endrepeat
.endrepeat
TintB:
.repeat 32, F
.repeat 32, C
        .word   (C * F / 31) << 10
.endrepeat
.endrepeat

; [ the ripple of who wakes up ] (a sine of 32 lines that climbs a line a
; frame, twice wide and gone again, as Advance's): the next frame's lines.
; nmi: Wave9
.proc CWave
        lda     a:V_WAVE
        beq     New
        cmp     #$ff
        beq     Over
        dey                             ; the script waits for its end
        sec
        rts
New:    phy
        phx
        lda     f:$001706               ; it swings past the columns that are in
        pha                             ; vram: two more to the left, one right
        lda     #4
        jsr     Column
        lda     #6
        jsr     Column
        lda     f:$001706
        dec
        sta     f:$001706
        lda     #4
        jsr     Column
        pla
        sta     f:$001706
        stz     $ab
        plx
        ply
        lda     #$ff
        sta     a:V_WBUF
        lda     #1
        sta     a:V_WAVE
        dey
        sec
        rts
Over:   stz     a:V_WAVE
        clc
        rts
Column: sta     $ab
        phb
        lda     #0
        pha
        plb
        bank0   UpdateScrollSub
        bank0   WaitVblankLong
        plb
        rts
.endproc

.proc Wave
        lda     a:V_WAVE
        beq     :+
        cmp     #$ff
        bne     On
:       rts
On:     inc     a:V_WAVE
        longa
        and     #$00ff
        tax
        shorta
        lda     f:WaveWide-1,x
        bpl     :+
        sta     a:V_WAVE                ; over ($ff)
        rts
:       sta     a:V_WAMP
        txa
        cpx     #86                     ; (the second's start: 4 lines on)
        bcc     :+
        clc
        adc     #4
:       asl
        asl
        asl
        sta     D_S+2                   ; where the top line is in it
        lda     a:V_WBUF                ; the lines not shown now
        inc
        and     #1
        sta     D_S+3
        longa
        and     #$0001
        xba
        tax
        shorta
Line:   phx
        lda     D_S+2
        and     #$7f
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Sine,x
        sta     f:$004202
        lda     a:V_WAMP
        sta     f:$004203
        plx
        lda     #0
        xba
        nop
        lda     f:$004217
        bit     D_S+2
        longa
        bpl     :+
        eor     #$ffff                  ; to the left: rounded down as well
:       sta     D_CR
        clc
        adc     $5a
        sta     f:W_LINES,x             ; the front layer's
        lda     D_CR
        clc
        adc     $5e
        sta     f:W_LINES+64,x          ; and the back one's
        shorta
        lda     D_S+2
        clc
        adc     #8
        sta     D_S+2
        inx
        inx
        txa
        and     #$3f
        bne     Line
        lda     D_S+3
        sta     a:V_WBUF
        rts
.endproc

; [ nmi: the ripple's lines ] (called by HScroll9)
.proc Wave9
        lda     f:$700000 | V_ON
        beq     Out
        lda     f:$700000 | V_WAVE
        cmp     #2
        bcc     Out
        cmp     #$ff
        beq     Out
        lda     f:$700000 | V_WBUF
        bmi     Out
        php
        longa
        and     #$0001
        asl
        asl
        asl
        asl
        asl
        clc
        adc     #.loword(WaveList)
        sta     f:$004362
        clc
        adc     #64
        sta     f:$004372
        shorta
        lda     #$42                    ; a register twice, by way of a list
        sta     f:$004360
        sta     f:$004370
        lda     #<hBG1HOFS
        sta     f:$004361
        lda     #<hBG2HOFS
        sta     f:$004371
        lda     #^WaveList
        sta     f:$004364
        sta     f:$004374
        lda     #^W_LINES
        sta     f:$004367
        sta     f:$004377
        lda     #$c0
        sta     f:hHDMAEN
        plp
Out:    rtl
.endproc
.export Wave9

; [ a frame of a fade ]
.proc Fades
        jsr     Wave
        jsr     Whiter
        lda     a:V_BRI                 ; the picture's
        beq     :+
        dec     a:V_BLEFT
        bne     :+
        lda     a:V_BTIME
        sta     a:V_BLEFT
        dec     a:V_BRI
        lda     $80
        clc
        adc     a:V_BDIR
        bmi     :+
        cmp     #$10
        bcs     :+
        sta     $80
:       lda     a:V_FLASH               ; a flicker: 4 frames a colour
        beq     Fade
        dec     a:V_FLASH
        beq     Last
        dec     a:V_FLN
        bpl     Out
        lda     #3
        sta     a:V_FLN
        lda     a:V_FLW
        eor     #3
        sta     a:V_FLW
        bra     Colour
Last:   lda     #6                      ; the colour it ends with
Colour: longa
        and     #$00ff
        tay
        shorta
        ldx     #0
:       lda     a:V_FLC,y
        stz     a:V_COL,x
        sta     a:V_COL+1,x
        iny
        inx
        inx
        cpx     #6
        bne     :-
        lda     #1
        sta     a:V_TINT
        jmp     Tinted
Out:    rts
Fade:   jmp     Fade1
.endproc

.proc Fade1
        lda     a:V_FADE
        beq     Out
        dec     a:V_FLEFT
        bne     Out
        lda     a:V_FTIME
        sta     a:V_FLEFT
        dec     a:V_FADE
        longa
        ldx     #4
:       lda     a:V_COL,x
        clc
        adc     a:V_DCOL,x
        sta     a:V_COL,x
        dex
        dex
        bpl     :-
        shorta
        jmp     Tinted
Out:    lda     a:V_FRESH
        beq     :+
        jmp     Tinted
:       rts
.endproc

; [ wait for the next vblank ] (nmi off)
.proc Blank
:       lda     f:$004212
        bmi     :-
:       lda     f:$004212
        bpl     :-
        rts
.endproc

; [ the map is drawn again ] (ReloadSubMap: after a menu or a battle; the vram
; is lost). After a scripted battle the script starts over, as on Advance.

.proc Vm9Again
        phb
        php
        shorta
        longi
        lda     #^VM_RAM
        pha
        plb
        lda     a:V_ON
        cmp     #1
        bne     Out
        lda     a:V_READY               ; (LoadSubMap's own: just done)
        beq     Out
        lda     a:V_FIGHT
        beq     :+
        jsl     ResetNPCMap9            ; (whoever stood there: his cell is open)
        jsr     Start
        bra     Out
:       ldx     a:V_HDR
        stx     D_PTR
        lda     a:V_BANK
        sta     D_PTR+2
        jsr     Pals
        jsr     Tiles
Out:    plp
        plb
        lda     #0
        xba                             ; (b = 0 for the caller)
        lda     #0
        rtl
.endproc

; [ every graphic to vram again ] (screen off)
.proc Tiles
        ldx     #11
:       stz     a:V_FULL,x
        dex
        bpl     :-
        ldx     #0
        stx     a:V_QLEN
        jmp     Start::Next
.endproc

; [ the npcs' graphics again ] (ReloadNPCs: after a menu or a battle, screen
; off) -> carry set: they are a script's people, done here

.proc Vm9Tiles
        lda     f:V_ON | $700000
        cmp     #1
        beq     :+
        clc
        rtl
:       phb
        lda     #^VM_RAM
        pha
        plb
        jsr     Tiles
        plb
        lda     #0
        xba
        sec
        rtl
.endproc

; ------------------------------------------------------------------------------

; [ graphic slot a -> the transfer ] (x kept)

.proc VmQueue
        sta     a:V_QSLOT
        phx
        longa
        and     #$00ff
        tax
        inc
        xba
        asl                             ; vram $4000 + (slot + 1) * $200
        clc
        adc     #$4000
        sta     a:V_QDST
        lda     a:V_SLOT,x
        and     #$00ff
        dec
        jsr     Graphic
        lda     [D_PTR],y
        sta     a:V_QSRC
        iny
        iny
        lda     [D_PTR],y
        sta     a:V_QSRC+2              ; (its bank, and the size's low byte)
        iny
        lda     [D_PTR],y
        cmp     #$0401
        bcc     :+
        lda     #$0400
:       sta     a:V_QLEN
        shorta
        plx
        rts
.endproc

; [ graphic a of the map ] -> [D_PTR],y: its record (a16)
.a16
.proc Graphic
        asl
        asl
        asl
        clc
        adc     a:V_SPR
        tay
        lda     #0
        sta     D_PTR
        lda     a:V_BANK
        and     #$00ff
        sta     D_PTR+2
        rts
.endproc
.a8

; [ send the whole transfer ] (screen off)
.proc Send
        ldx     a:V_QLEN
        beq     Out
        lda     #$80
        sta     f:hVMAINC
        longa
        lda     a:V_QDST
        sta     f:hVMADDL
        lda     a:V_QSRC
        sta     f:$004302
        txa
        sta     f:$004305
        shorta
        lda     a:V_QSRC+2
        sta     f:$004304
        lda     #1
        sta     f:$004300
        lda     #<hVMDATAL
        sta     f:$004301
        lda     #1
        sta     f:hMDMAEN
        ldx     #0
        stx     a:V_QLEN
Out:    rts
.endproc

; [ the field's nmi: a part of it ] (db = 0, before the sprites)

.proc Vm9Nmi
        lda     f:V_ON | $700000
        cmp     #1
        bne     Out
        lda     f:$001700
        cmp     #3
        bne     Out
        longa
        lda     f:V_QLEN | $700000
        beq     Out
        cmp     #VM_QMAX
        bcc     :+
        lda     #VM_QMAX
:       sta     $4305
        pha
        lda     f:V_QDST | $700000
        sta     hVMADDL
        lda     f:V_QSRC | $700000
        sta     $4302
        clc
        adc     1,s
        sta     f:V_QSRC | $700000
        lda     1,s
        lsr
        clc
        adc     f:V_QDST | $700000
        sta     f:V_QDST | $700000
        lda     f:V_QLEN | $700000
        sec
        sbc     1,s
        sta     f:V_QLEN | $700000
        pla
        shorta
        lda     f:$700000 | (V_QSRC+2)
        sta     $4304
        lda     #$80
        sta     hVMAINC
        lda     #$01
        sta     $4300
        lda     #<hVMDATAL
        sta     $4301
        lda     #1
        sta     hMDMAEN
Out:    shorta
        rtl
.endproc

; [ a slot for the graphic of each person that is seen ]: those near the
; screen first, in place of others' if none is free; then the others

.proc Slots
        lda     a:R_NF+P_LEADER         ; the leader's poses, from the start: they
        beq     :+                      ; show at once (a portrait that comes then
                                        ; takes a palette no sprite has)
        lda     a:R_SLOT+P_LEADER
        bpl     :+
        ldx     #P_LEADER
        jsr     Find1
        bcs     :+
        jsr     Free
        bcc     :+
        jsr     Take
:       ldx     #P_FIRST
Next:   jsr     Wants
        beq     Skip
        jsr     Near
        bcc     Skip
        jsr     Find1
        bcs     Skip
        jsr     Free                    ; one that nobody near uses
        bcc     Skip                    ; (thirteen graphics: not drawn)
        jsr     Take
Skip:   jsr     NextRec
        bne     Next
        ldx     #P_FIRST
Far:    jsr     Wants
        beq     :+
        jsr     Find1
:       jsr     NextRec
        bne     Far
        rts
.endproc

; -> z clear: person x is seen and has no slot
.proc Wants
        lda     a:R_USED,x
        beq     No
        lda     a:R_FLAG,x
        and     #RF_SEEN
        beq     No
        lda     a:R_SLOT,x
        and     #$80
No:     rts
.endproc

; -> carry set: x has a slot now (one with its graphic, or a free one)
.proc Find1
        lda     a:R_SPR,x
        inc
        ldy     #11
:       cmp     a:V_SLOT,y              ; one has it already
        beq     Have
        dey
        bpl     :-
        ldy     #0                      ; a free one
:       lda     a:V_SLOT,y
        beq     Take
        iny
        cpy     #12
        bne     :-
        clc
        rts
Have:   tya
        sta     a:R_SLOT,x
        sec
        rts
.endproc

.proc Take
        lda     a:R_SPR,x
        inc
        sta     a:V_SLOT,y
        lda     #0
        sta     a:V_FULL,y
        tya
        sta     a:R_SLOT,x
        sec
        rts
.endproc

; -> carry set: x is on the screen or up to 48 pixels off it
.proc Near
        cpx     #P_FIRST                ; (the leader)
        bcs     :+
        sec
        rts
:       longa
        lda     a:R_X,x
        sec
        sbc     $5a
        clc
        adc     #64
        and     #$07ff
        cmp     #256 + 48 + 64
        bcs     No
        lda     a:R_Y,x
        sec
        sbc     $5c
        clc
        adc     #64
        and     #$07ff
        cmp     #224 + 48 + 64
        bcs     No
        shorta
        sec
        rts
No:     shorta
        clc
        rts
.endproc

; -> carry set: y = a slot nobody near uses, nor one on its way (x kept)
.proc Free
        phx
        ldy     #11
Slot:   tya
        cmp     a:V_QSLOT
        beq     Used
        cmp     a:R_SLOT+P_LEADER
        beq     Used
        ldx     #P_FIRST
:       lda     a:R_USED,x
        beq     Other
        tya
        cmp     a:R_SLOT,x
        bne     Other
        jsr     Near
        bcs     Used
Other:  jsr     NextRec
        bne     :-
        ldx     #P_FIRST                ; the far ones lose it
:       tya
        cmp     a:R_SLOT,x
        bne     Keep
        lda     #$ff
        sta     a:R_SLOT,x
Keep:   jsr     NextRec
        bne     :-
        plx
        sec
        rts
Used:   dey
        bpl     Slot
        plx
        clc
        rts
.endproc

; x -> the next record (z: that was the last)
.proc NextRec
        longa
        txa
        clc
        adc     #VM_REC
        tax
        cmp     #P_END
        shorta
        rts
.endproc

; [ tiles for vram: the next slot's ] (once a frame)
.proc Upload
        ldx     a:V_QLEN
        bne     Out
        lda     a:V_QSLOT               ; the last one is there
        bmi     :+
        longa
        and     #$00ff
        tax
        shorta
        lda     #1
        sta     a:V_FULL,x
        lda     #$ff
        sta     a:V_QSLOT
:       ldx     #0
:       lda     a:V_SLOT,x
        beq     Skip
        lda     a:V_FULL,x
        beq     Go
Skip:   inx
        cpx     #12
        bne     :-
Out:    rts
Go:     txa
        jmp     VmQueue
.endproc

; ------------------------------------------------------------------------------

; [ the field's main loop, on a sub-map ] -> carry set: the frame is done, or
; (z clear) b:a is an event to run now (RunExt9)

.proc Vm9Main
        lda     f:V_ON | $700000
        cmp     #1
        beq     :+
        clc
        rtl
:       phb
        lda     #^VM_RAM
        pha
        plb
        jsr     Upload
        jsr     Fades
        jsr     Reshut
        jsr     Talk
        ldx     a:V_EV
        inx
        bne     Fire
        jsr     RunAll
        ldx     a:V_EV
        inx
        bne     Fire
        jsr     Slots
        jsr     Held
        bne     Locked
        jsr     MoveAll
        plb
        lda     #0
        xba
        clc
        rtl
Locked: jsr     Settle                  ; the leader's step to its end
        jsr     MoveAll
        plb                             ; db = 0
        jsr     Drawn
        bank0   UpdateCaveWaterGfx
        stz     $d5                     ; (no menu)
        lda     #0
        xba
        lda     #0                      ; (z: no event)
        sec
        rtl
Fire:   jsr     Settle                  ; (in mid-step: the event waits)
        lda     $ab
        beq     :+
        ldx     a:V_CAM                 ; (a scene walks him, or the screen: to
        jsr     Finish                  ; the end of this cell)
        lda     $ab
        beq     :+
        plb
        bra     Wait
:       lda     a:V_FRESH               ; (colours just set: before its message)
        beq     :+
        jsr     Tinted
:       jsr     Slots
        plb
        jsr     Drawn                   ; as they stand now: a message keeps it
        longa
        lda     f:V_EV | $700000
        pha
        lda     #$ffff
        sta     f:V_EV | $700000
        pla
        shorta
        rep     #$02                    ; z clear: an event
        sec
        rtl
Wait:   jsr     Drawn
        lda     #0
        xba
        lda     #0
        sec
        rtl
.endproc

; [ x's walk to the next cell, not on into the one after ]
.proc Finish
        lda     a:R_SPEED,x
        lsr
        lsr
        bne     :+
        inc
:       pha
        lda     a:R_PIX,x
        beq     There
        jsr     Pixel
        pla
        dec
        bne     :-
        lda     a:R_PIX,x
        beq     Stop
        rts
There:  pla
Stop:   stz     $ab                     ; (the rest of its walk: afterwards)
        stz     $7b
        rts
.endproc

; everyone's sprites (db = 0)
.proc Drawn
        bank0   ResetSprites
        jsl     DrawPlayerSub
        bank0   DrawNPCs
        rts
.endproc

; z clear: a scene has the player
.proc Held
        lda     a:V_LOCK
        ora     a:R_RUN+P_TALK
        ora     a:R_RUN+P_LEADER
        ora     a:R_CNT+P_LEADER
        ora     a:R_PIX+P_LEADER
        ora     a:V_CAM
        ora     a:V_CAM+1
        rts
.endproc

; -> z set: the leader stands on a cell
.proc OnCell
        lda     $5a
        ora     $5c
        and     #$0f
        rts
.endproc

; [ the scene begins in mid-step: the leader ends it ]
.proc Settle
        lda     a:R_CNT+P_LEADER
        ora     a:R_PIX+P_LEADER
        ora     a:V_CAM
        ora     a:V_CAM+1
        bne     Out
        lda     $ab
        beq     Out
        jsr     OnCell
        beq     Stop
        phb
        lda     #0
        pha
        plb
        bank0   MovePlayer
        plb
        rts
Stop:   stz     $ab
        stz     $7b
Out:    rts
.endproc

; [ A: someone in front of the leader? ]

.proc Talk
        lda     $02
        and     #JOY_A
        beq     Out
        lda     $54
        bne     Out
        jsr     Held
        bne     Out
        jsr     OnCell
        bne     Out
        lda     f:$001705
        and     #3
        jsr     Ahead                   ; $0c, $0e: the cell before him
        jsr     Who
        bcs     Got
        lda     f:$001705               ; none: the one behind (over a counter;
        bne     Out                     ; Advance does not look what is between)
        dec     $0e
        jsr     Who
        bcc     Out
Got:    inc     $54
        lda     a:R_ID,x                ; (who: Advance's variable $2D)
        sta     a:V_VAR+2*$2d
        stz     a:V_VAR+2*$2d+1
        ldy     a:R_TALK,x
        beq     Out                     ; (nothing to say)
        sty     a:R_PC+P_TALK
        stx     a:R_SELF+P_TALK
        ldy     #0
        sty     a:R_WAIT+P_TALK
        lda     #1
        sta     a:R_RUN+P_TALK
        sta     a:V_TURN
Out:    rts
.endproc

; [ the cell next to the leader, way a ] -> $0c, $0e
.proc Ahead
        longa
        and     #$0003
        tay
        shorta
        tyx
        lda     f:$001706
        clc
        adc     f:DX,x
        sta     $0c
        lda     f:$001707
        clc
        adc     f:DY,x
        sta     $0e
        rts
.endproc
DX:     .byte   $00,$01,$00,$ff
DY:     .byte   $ff,$00,$01,$00

; [ who stands on cell $0c, $0e ] -> carry set: x
.proc Who
        ldx     #P_FIRST
Next:   lda     a:R_USED,x
        beq     No
        lda     a:R_KIND,x
        cmp     #K_ORB
        bcs     No
        jsr     Cell
        cmp     $0e
        bne     Held9
        xba
        cmp     $0c
        beq     Yes
Held9:  lda     a:R_FLAG,x              ; or walks onto it
        and     #RF_HOLDS
        beq     No
        lda     a:R_MX,x
        cmp     $0c
        bne     No
        lda     a:R_MY,x
        cmp     $0e
        bne     No
Yes:    sec
        rts
No:     jsr     NextRec
        bne     Next
        clc
        rts
.endproc

; [ the cell of x ] -> a = y, b = x
.proc Cell
        longa
        lda     a:R_X,x
        asl4
        and     #$ff00                  ; x / 16 in the high byte
        sta     D_S+2
        lda     a:R_Y,x
        lsr4
        and     #$00ff
        ora     D_S+2
        shorta
        rts
.endproc

; [ x's cell is shut / open ] (the npc map, as SetNPCMap)

.proc Hold
        lda     a:R_KIND,x
        and     #<~2
        cmp     #4                      ; those with a life of their own: never
        beq     Hold9
        lda     a:R_KIND,x
        cmp     #K_ORB
        bcc     Holds
Hold9:  rts
.endproc

.proc Holds
        jsr     Cell
        sta     a:R_MY,x
        xba
        sta     a:R_MX,x
        phx
        jsr     CellPtr
        lda     f:$7f4c00,x
        bne     Taken                   ; (shut by another: it stays his)
        lda     #$8b
        sta     f:$7f4c00,x
        plx
        lda     a:R_FLAG,x
        ora     #RF_HOLDS
        sta     a:R_FLAG,x
Out:    rts
Taken:  plx
        rts
.endproc

.proc Unhold
        lda     a:R_FLAG,x
        bit     #RF_HOLDS
        beq     Out
        and     #<~RF_HOLDS
        sta     a:R_FLAG,x
        phx
        jsr     CellPtr
        lda     #0
        sta     f:$7f4c00,x
        plx
Out:    rts
.endproc

; [ the held cells stay shut ] (the SNES's step opens the cell the leader
; leaves, also if someone has it: he came in where a soldier will stand)
.proc Reshut
        longa
        lda     f:$001706
        cmp     a:V_AT
        sta     a:V_AT
        shorta
        beq     :+
        lda     #18
        sta     a:V_SHUT
:       lda     a:V_SHUT
        beq     Out
        dec     a:V_SHUT
        ldx     #P_FIRST
Next:   lda     a:R_USED,x
        beq     Skip
        lda     a:R_FLAG,x
        and     #RF_HOLDS
        beq     Skip
        lda     a:R_MX,x                ; (not under his feet)
        cmp     f:$001706
        bne     :+
        lda     a:R_MY,x
        cmp     f:$001707
        beq     Skip
:       phx
        jsr     CellPtr
        lda     f:$7f4c00,x
        bne     :+
        lda     #$8b
        sta     f:$7f4c00,x
:       plx
Skip:   jsr     NextRec
        bne     Next
Out:    rts
.endproc

; [ x's shut cell ] -> x: in the npc map
.proc CellPtr
        longa
        lda     a:R_MX,x
        and     #$00ff
        pha
        lda     a:R_MY,x
        and     #$003f
        asl
        tax
        lda     f:F9_ROW,x
        clc
        adc     1,s
        tax
        pla
        shorta
        rts
.endproc

; ------------------------------------------------------------------------------

; [ every script, a turn each ] (one that calls for an event ends the round)

.proc RunAll
        ldx     #P_LEADER
        jsr     Turn
        bcs     Out
        ldx     #P_FIRST
Next:   phx
        jsr     Turn
        plx
        bcs     Out
        jsr     NextRec
        bne     Next
        ldx     #P_MAP                  ; (last: it sees whose script just ended)
        jsr     Turn
        bcs     Out
        lda     a:R_RUN+P_TALK
        beq     Out                     ; (carry clear)
        ldx     a:R_SELF+P_TALK
        lda     a:R_CNT,x               ; first it ends its step
        ora     a:R_PIX,x
        clc
        bne     Out
        lda     a:V_TURN
        beq     :+
        stz     a:V_TURN
        jsr     Turns
:       ldx     #P_TALK
        jsr     Turn
Out:    rts
.endproc

; [ x, spoken to, turns to the leader ]
.proc Turns
        lda     a:R_FACE,x
        sta     a:R_BACK,x
        lda     a:R_FLAG,x
        and     #RF_STILL
        bne     Out
        lda     a:R_NF,x
        cmp     #6                      ; (a thing has no sides)
        bcc     Out
        lda     f:$001705
        eor     #2
        sta     a:R_FACE,x
Out:    rts
.endproc

; [ the script of record x ] -> carry set: V_EV has an event

.proc Turn
        lda     a:R_RUN,x
        bne     :+
        clc
        rts
:       stx     D_X
        jsr     Bank
        ldy     a:R_PC,x
        cpx     #P_FIRST
        bcs     Own
        cpx     #P_LEADER
        beq     Own
        cpx     #P_MAP
        bne     :+
        ldx     #P_LEADER
        bra     Own
:       ldx     a:R_SELF+P_TALK
Own:    stx     D_S
Next:   lda     #0
        xba
        lda     [D_PTR],y
        iny
        asl
        tax
        jsr     (.loword(Cmds),x)
        bcc     Next
        ldx     D_X
        longa
        tya
        sta     a:R_PC,x
        shorta
        ldx     a:V_PEND                ; what waits for the script to stop
        inx
        beq     :+
        dex
        stx     a:V_EV
        ldx     #$ffff
        stx     a:V_PEND
:       ldx     a:V_EV
        inx
        cpx     #1                      ; carry set: an event
        rts
.endproc

; the script's bank -> D_PTR
.proc Bank
        stz     D_PTR
        stz     D_PTR+1
        lda     a:V_BANK
        sta     D_PTR+2
        rts
.endproc

Cmds:   .word   .loword(CEnd), .loword(CYgoto), .loword(CGoto), .loword(CLock), .loword(CUnlock), .loword(CWait), .loword(CIfsw), .loword(CSetsw), .loword(CClrsw), .loword(CEv), .loword(CPend), .loword(CIfres)
        .word   .loword(CMove), .loword(CUnblock), .loword(CStart), .loword(CWaitobj), .loword(CFace), .loword(CDel), .loword(CHide), .loword(CShow), .loword(CPlace), .loword(CTile), .loword(CLeave)
        .word   .loword(CCam), .loword(CSong), .loword(CSfx), .loword(CLook), .loword(CSetv), .loword(CAddv), .loword(CIfv), .loword(CReady), .loword(CBlink), .loword(CBattle), .loword(CSpin), .loword(CRest)
        .word   .loword(CTint), .loword(CFade), .loword(CWaitfade), .loword(CUnblink), .loword(CPose), .loword(CHold), .loword(CTalkis), .loword(CTurn), .loword(CHigh)
        .word   .loword(CIfmp), .loword(CTakemp), .loword(CRestore), .loword(CCure), .loword(CTick)
        .word   .loword(CBase), .loword(COwner), .loword(CPatch), .loword(CIfin), .loword(CIftmp), .loword(CSettmp), .loword(CClrtmp), .loword(CWaittmp), .loword(CAskno), .loword(CStars), .loword(CWaitstars)
        .word   .loword(CWhirl), .loword(CSettalk)
        .word   .loword(CTake), .loword(CCell), .loword(CBright), .loword(CFlash), .loword(CWaitflash), .loword(CHeal), .loword(CStat), .loword(CIfstat), .loword(CRandom), .loword(CWave), .loword(CKeephp), .loword(CBackhp), .loword(CLearn), .loword(CForget), .loword(CForm), .loword(CFog), .loword(CWhite), .loword(CIfnear), .loword(CThunder)

; The commands: y = the next byte of the script, D_X its record, D_S the person
; it moves; a8 i16, db $70. Carry set: its turn is over.

.macro byte_                            ; the next byte
        lda     [D_PTR],y
        iny
.endmacro
.macro word_                            ; the next word -> a (16 bits after)
        longa
        lda     [D_PTR],y
        iny
        iny
.endmacro

.macro whom_                            ; the next word: a person (Find)
        word_
        jsr     Find
        .a8
.endmacro

.proc CEnd
        ldx     D_X
        stz     a:R_RUN,x
        stz     a:R_WHIRL,x
        cpx     a:V_OWNER
        bne     :+
        stz     a:V_LOCK
:       cpx     #P_TALK
        bne     :+
        ldx     D_S                     ; the talk is over: it looks as before
        lda     a:R_USED,x
        beq     Out
        lda     a:R_BACK,x
        sta     a:R_FACE,x
        bra     Out
:       cpx     #P_MAP
        beq     Out
        lda     a:R_USED,x
        beq     Out
        lda     a:R_FLAG,x              ; (op 38: it stays in that pose)
        and     #RF_POSE
        bne     Posed
        lda     a:R_REST,x              ; it looks as before its script,
        jsr     Look                    ; (or as op 4B told it to)
Posed:  cpx     #P_FIRST
        bcc     Out
        jsr     Hold                    ; and its cell is shut again
Out:    sec
        rts
.endproc

.proc CYgoto
        jsr     CGoto
        sec
        rts
.endproc

.proc CGoto
        longa
        lda     [D_PTR],y
        tay
        shorta
        clc
        rts
.endproc

.proc CSkip                             ; (a jump not taken)
        iny
        iny
        clc
        rts
.endproc

.proc CLock
        lda     #1
        sta     a:V_LOCK
        ldx     D_X
        stx     a:V_OWNER
        clc
        rts
.endproc

.proc CUnlock
        stz     a:V_LOCK
        clc
        rts
.endproc

; (as Advance: what the script still does this frame is done as the map shows)
.proc CReady
        lda     #1
        sta     a:V_READY
        clc
        rts
.endproc

; wait n frames: the counter runs in the record, the command stays
.proc CWait
        ldx     D_X
        longa
        lda     a:R_WAIT,x
        inc
        cmp     [D_PTR],y
        bcs     Done
        sta     a:R_WAIT,x
        dey                             ; again next frame
        shorta
        sec
        rts
Done:   stz     a:R_WAIT,x
        iny
        iny
        shorta
        clc
        rts
.endproc

; mode, switch (byte, bit), place: jump if it is set (1) / clear (0)
.proc CIfsw
        byte_
        sta     D_S+2
        jsr     VmSwitch
        beq     Zero
        lda     #1
Zero:   cmp     D_S+2
        beq     Jump
        jmp     CSkip
Jump:   jmp     CGoto
.endproc

; -> a = the switch's bit or 0, x its byte, D_S+3 its mask
.proc VmSwitch
        lda     #0
        xba
        byte_
        tax
        byte_
        sta     D_S+3
        lda     f:$7e1280,x
        and     D_S+3
        rts
.endproc

.proc CSetsw
        jsr     VmSwitch
        lda     f:$7e1280,x
        ora     D_S+3
        sta     f:$7e1280,x
        clc
        rts
.endproc

.proc CClrsw
        jsr     VmSwitch
        lda     D_S+3
        eor     #$ff
        and     f:$7e1280,x
        sta     f:$7e1280,x
        clc
        rts
.endproc

; an event now (none before the map is shown: the script goes on from here)
.proc CEv
        lda     a:V_READY
        bne     :+
        dey
        lda     #1                      ; (shown now)
        sta     a:V_READY
        sec
        rts
:       lda     a:V_BEGUN               ; (a message stops the others: he who has
        beq     :+                      ; just been told to raise his arm does)
        stz     a:V_BEGUN
        dey
        sec
        rts
:       stz     a:V_RES
        word_
        sta     a:V_EV
        shorta
        sec
        rts
.endproc

.proc CPend
        word_
        sta     a:V_PEND
        shorta
        clc
        rts
.endproc

.proc CBattle
        inc     a:V_FIGHT
        bra     CPend
.endproc

.proc CIfres
        byte_
        cmp     a:V_RES
        beq     :+
        jmp     CSkip
:       jmp     CGoto
.endproc

; ---- people

; [ the person a (16 bits) names ] -> carry set: x; y kept
.a16
.proc Find
        cmp     #$ffff
        bne     :+
        ldx     D_S                     ; the one the script moves
        shorta
        sec
        rts
        .a16
:       bit     #$8000
        beq     Id
        and     #$00ff
        beq     Lead
        shorta                          ; the nth placed
        ldx     #P_FIRST
:       cmp     a:R_NUM,x
        beq     Maybe
Nx:     pha
        jsr     NextRec
        beq     None
        pla
        bra     :-
Maybe:  pha
        lda     a:R_USED,x
        bne     Got
        pla
        bra     Nx
Id:     shorta
        ldx     #P_FIRST
:       cmp     a:R_ID,x
        beq     May2
Nx2:    pha
        jsr     NextRec
        beq     Him
        pla
        bra     :-
May2:   pha
        lda     a:R_USED,x
        bne     Got
        pla
        bra     Nx2
Got:    pla
        sec
        rts
Him:    pla                             ; the leader, by whom he looks like
        cmp     a:R_ID+P_LEADER
        bne     :+
        ldx     #P_LEADER
        sec
        rts
:       clc
        rts
None:   pla
        clc
        rts
        .a16
Lead:   ldx     #P_LEADER
        shorta
        sec
        rts
.endproc
.a8

; speed, way (bit 7: without turning), steps: the script waits for the walk
.proc CMove
        ldx     D_X
        lda     a:R_WAIT,x
        bne     Going
        inc     a:R_WAIT,x
        ldx     D_S
        byte_
        sta     a:R_SPEED,x
        byte_
        sta     D_S+2
        and     #$7f
        lsr
        and     #3
        sta     a:R_DIR,x
        lda     a:R_FLAG,x
        and     #<~RF_KEEP
        bit     D_S+2
        bpl     :+
        pha
        phy
        jsr     Looks
        ply
        sta     a:R_REST,x
        pla
        ora     #RF_KEEP
:       sta     a:R_FLAG,x
        bit     D_S+2
        bmi     :+
        lda     a:R_DIR,x
        jsr     Look
:       byte_
        sta     a:R_CNT,x
        stz     a:R_PIX,x
        stz     a:R_ACC,x
        lda     #1
        sta     a:R_TICK,x
        jsr     Unhold
Stay:   dey                             ; again next frame
        dey
        dey
        dey
        sec
        rts
Going:  ldx     D_S
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        beq     Done
        dey
        sec
        rts
Done:   ldx     D_X
        stz     a:R_WAIT,x
        iny
        iny
        iny
        clc
        rts
.endproc

; [ x looks the way a ]
.proc Look
        sta     a:R_FACE,x
        pha
        lda     a:R_FLAG,x
        and     #<~RF_POSE
        sta     a:R_FLAG,x
        pla
        cpx     #P_LEADER
        bne     Out
        pha
        lda     a:V_CAM
        ora     a:V_CAM+1
        bne     :+
        lda     1,s
        sta     f:$001705
:       pla
Out:    rts
.endproc

.proc CUnblock
        whom_
        bcc     :+
        cpx     #P_FIRST
        bcc     :+
        jsr     Unhold
:       clc
        rts
.endproc

; whom, place: a script of its own
.proc CStart
        whom_
        bcc     :+
        longa
        lda     [D_PTR],y
        sta     a:R_PC,x
        stz     a:R_WAIT,x
        shorta
        lda     #1
        sta     a:R_RUN,x
        sta     a:V_BEGUN
        phy
        jsr     Looks
        ply
        sta     a:R_REST,x
        cpx     D_X
        bne     :+
        ldy     a:R_PC,x                ; itself: it goes on there
        sec
        rts
:       jmp     CSkip
.endproc

; -> a: the way x looks now
.proc Looks
        lda     a:R_FACE,x
        cpx     #P_LEADER
        bne     Out
        ldy     a:V_CAM                 ; (the SNES's own leader)
        bne     Out
        lda     f:$001705
        and     #3
Out:    rts
.endproc

.proc CWaitobj
        whom_
        bcc     Go
        lda     a:R_RUN,x
        beq     Go
        dey                             ; again next frame
        dey
        dey
        sec
        rts
Go:     clc
        rts
.endproc

.proc CFace
        whom_
        bcc     :+
        lda     [D_PTR],y
        jsr     Look
:       iny
        clc
        rts
.endproc

.proc CRest
        whom_
        bcc     :+
        lda     [D_PTR],y
        sta     a:R_REST,x
:       iny
        clc
        rts
.endproc

.proc CDel
        whom_
        bcc     Go
        cpx     #P_FIRST
        bcs     :+
        lda     #1                      ; (the leader: only out of sight, as when
        sta     a:V_GONE                ; Edge has fallen)
        stz     a:R_WHIRL,x
        bra     Self
:       jsr     Heir
        cpx     a:V_CAM                 ; (the screen stays with the leader)
        bne     :+
        phx
        phy
        ldx     #P_LEADER
        jsr     Follow
        ply
        plx
:       stz     a:R_USED,x
        stz     a:R_RUN,x
        stz     a:R_CNT,x
        stz     a:R_PIX,x
Self:   dey                             ; (itself, by $ffff: its script is over;
        lda     [D_PTR],y               ; by its number, it goes on to its end)
        iny
        inc
        bne     Go
        jmp     CEnd
Go:     clc
        rts
.endproc

; [ x's cell is open; if another stands on it, it is his ]
.proc Heir
        lda     a:R_FLAG,x
        and     #RF_HOLDS
        beq     Out
        jsr     Unhold
        lda     a:R_MX,x
        sta     $0c
        lda     a:R_MY,x
        sta     $0e
        lda     a:R_USED,x
        stz     a:R_USED,x
        phx
        jsr     Who
        bcc     :+
        lda     a:R_KIND,x
        cmp     #5
        bcs     :+
        jsr     Hold
:       plx
        inc     a:R_USED,x
Out:    rts
.endproc

.proc CHide
        whom_
        bcc     :+
        lda     a:R_FLAG,x
        and     #<~RF_SEEN
        sta     a:R_FLAG,x
        cpx     #P_LEADER
        bne     :+
        inc     a:V_GONE
:       clc
        rts
.endproc

.proc CShow
        whom_
        bcc     :+
        cpx     #P_LEADER
        bne     Seen
        stz     a:V_GONE
Seen:
        lda     a:R_FLAG,x
        ora     #RF_SEEN
        sta     a:R_FLAG,x
:       clc
        rts
.endproc

.proc CBlink
        whom_
        bcc     :+
        lda     a:R_FLAG,x
        ora     #RF_BLINK
        sta     a:R_FLAG,x
:       clc
        rts
.endproc

; a trial's entrance: the switches the trials share are this one's now
.proc COwner
        byte_
        cmp     f:RUN_OWNER
        beq     Same
        sta     f:RUN_OWNER
        ldx     #7
        lda     #0
:       sta     f:$7e1280+$a0/8,x
        dex
        bpl     :-
Same:   clc
        rts
.endproc

; the patch's special, its event (the map not shown yet: at once)
.proc CPatch
        lda     a:V_LOADING
        bne     Now
        lda     a:V_READY               ; (it has to come back: to the command,
        beq     :+                      ; not into it)
        lda     a:V_BEGUN
        bne     :+
        iny
:       jmp     CEv
Now:    byte_
        phy
        sec
        sbc     #$72
        jsl     Patch9
        ply
        jsr     Bank
        iny
        iny
        clc
        rts
.endproc

; 1 / 0, a class, place: jump if one of it is in the party / is not
.proc CIfin
        byte_
        sta     D_S+2
        ldx     #0
:       lda     f:$001000,x             ; (nobody: 0)
        beq     :+
        lda     f:$001001,x
        and     #$1f
        cmp     [D_PTR],y
        beq     In
:       longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     :--
        lda     #0
        bra     Test
In:     lda     #1
Test:   iny
        cmp     D_S+2
        beq     :+
        jmp     CSkip
:       jmp     CGoto
.endproc

; -> a16: the bit of the flag in the next word
.proc TmpBit
        word_
        and     #$000f
        tax
        lda     #1
:       dex
        bmi     :+
        asl
        bra     :-
:       rts
.endproc
.a8

; 1 / 0, a flag of the map's, place: jump if it is set / clear
.proc CIftmp
        jsr     TmpTest
        bne     :+
        jmp     CGoto
:       jmp     CSkip
.endproc

; -> z set: it is as the next byte says
.proc TmpTest
        byte_
        sta     D_S+2
        jsr     TmpBit
        .a16
        and     a:V_TMP
        shorta
        beq     :+
        lda     #1
        bra     :++
:       lda     #0
:       cmp     D_S+2
        rts
.endproc

.proc CWaittmp
        jsr     TmpTest
        beq     :+
        dey                             ; again next frame
        dey
        dey
        dey
        sec
        rts
:       clc
        rts
.endproc

.proc CSettmp
        jsr     TmpBit
        .a16
        ora     a:V_TMP
        sta     a:V_TMP
        shorta
        clc
        rts
.endproc

.proc CClrtmp
        jsr     TmpBit
        .a16
        eor     #$ffff
        and     a:V_TMP
        sta     a:V_TMP
        shorta
        clc
        rts
.endproc

; the next question starts at NO
.proc CAskno
        lda     #1
        sta     f:CLR9_NO
        clc
        rts
.endproc

.proc CStars
        ldx     #1136
        stx     a:V_RING
        clc
        rts
.endproc

.proc CWaitstars
        ldx     a:V_RING
        beq     :+
        dey
        sec
        rts
:       clc
        rts
.endproc

; frames a quarter turn: round and round until its script ends
.proc CWhirl
        ldx     D_S
        byte_
        sta     a:R_WHIRL,x
        sta     a:R_WLEFT2,x
        cmp     #0                      ; (0: it stops as it stands)
        beq     :+
        lda     #2
        jsr     Look
:        clc
        rts
.endproc

; whom, how much further across, down than touching (pixels), place: jump if the
; leader is so near, beside him or above or below (as Advance's: a cross)
.proc CIfnear
        whom_
        bcc     No
        longa
        lda     $5a                     ; (a leader is at the screen's middle)
        clc
        adc     #112
        sec
        sbc     a:R_X,x
        bpl     :+
        eor     #$ffff
        inc
:       sta     D_S+2                   ; across (not D_CR ..: D_PTR is there)
        lda     $5c
        clc
        adc     #112
        sec
        sbc     a:R_Y,x
        bpl     :+
        eor     #$ffff
        inc
:       tax                             ; down
        cpx     #16
        bcs     Down
        lda     [D_PTR],y
        and     #$00ff
        clc
        adc     #15
        cmp     D_S+2
        bcs     Yes
Down:   lda     D_S+2
        cmp     #16
        bcs     No1
        txa
        sta     D_S+2
        iny
        lda     [D_PTR],y
        dey
        and     #$00ff
        clc
        adc     #15
        cmp     D_S+2
        bcc     No1
Yes:    shorta
        iny
        iny
        jmp     CGoto
No1:    shorta
No:     iny
        iny
        jmp     CSkip
.endproc

; whom, place: what he says from now on
.proc CSettalk
        whom_
        bcc     :+
        longa
        lda     [D_PTR],y
        sta     a:R_TALK,x
        shorta
:       iny
        iny
        clc
        rts
.endproc

; an item gone from the bag (its number; from $100 on bit 7 of how many)
.proc CTake
        word_
        sta     D_S+2
        shorta
        ldx     #0
Next:   lda     f:$001440,x
        cmp     D_S+2
        bne     Not
        lda     f:$001441,x
        asl                             ; carry: $100 and up
        lda     #0
        rol
        cmp     D_S+3
        bne     Not
        lda     f:$001441,x
        and     #$7f
        beq     Not
        lda     f:$001441,x
        dec
        sta     f:$001441,x
        and     #$7f
        bne     Out
        sta     f:$001440,x
        sta     f:$001441,x
Out:    clc
        rts
Not:    inx2
        cpx     #96
        bne     Next
        clc
        rts
.endproc

; x, y, 1: nobody steps there / 0: one can again
.proc CCell
        lda     #0
        xba
        byte_
        pha
        byte_
        longa
        and     #$003f
        asl
        tax
        lda     f:F9_ROW,x
        tax
        shorta
        lda     #0
        xba
        pla
        longa
        stx     D_S+2
        clc
        adc     D_S+2
        tax
        shorta
        byte_
        cmp     #0                      ; (z is y's)
        beq     :+
        lda     #$8b
:       sta     f:$7f4c00,x
        clc
        rts
.endproc

; 1 brighter / 0 darker, frames a step
.proc CBright
        lda     #15
        sta     a:V_BRI
        byte_
        cmp     #0
        bne     :+
        lda     #$ff
:       sta     a:V_BDIR
        byte_
        sta     a:V_BTIME
        sta     a:V_BLEFT
        clc
        rts
.endproc

; frames, three colours: the first two flicker, the last stays
.proc CFlash
        byte_
        sta     a:V_FLASH
        ldx     #0
:       byte_
        sta     a:V_FLC,x
        inx
        cpx     #9
        bne     :-
        stz     a:V_FADE
        stz     a:V_FLN
        lda     #3
        sta     a:V_FLW
        clc
        rts
.endproc

.proc CWaitflash
        lda     a:V_FLASH
        beq     :+
        dey
        sec
        rts
:       clc
        rts
.endproc

; the whole party: 1 HP, 2 MP (not of those who are down), 4 what ails them, 8
; 500 MP
.proc CHeal
        byte_
        sta     D_S+2
        ldx     #0
Next:   lda     f:$001000,x
        beq     Skip
        lda     D_S+2
        and     #4
        beq     :+
        lda     #0
        sta     f:$001003,x
        sta     f:$001004,x
:       lda     f:$001003,x
        and     #$c0
        bne     Skip
        lda     D_S+2
        lsr
        bcc     :+
        longa
        lda     f:$001009,x
        sta     f:$001007,x
        shorta
:       lda     D_S+2
        and     #8
        beq     :+
        longa
        lda     f:$00100b,x
        clc
        adc     #500
        cmp     f:$00100d,x
        bcc     Most
        lda     f:$00100d,x
Most:   sta     f:$00100b,x
        shorta
:       lda     D_S+2
        and     #2
        beq     Skip
        longa
        lda     f:$00100d,x
        sta     f:$00100b,x
        shorta
Skip:   longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Next
        lda     #1
        sta     $cc                     ; (the leader may be himself again)
        clc
        rts
.endproc

; [ a fight that leaves no mark (Edward's first): kept before it, back after ]
.proc CKeephp
        phy
        ldx     #0
        txy
Next:   longa
        lda     f:$001003,x
        sta     a:.loword(W_KEPT),y
        lda     f:$001007,x
        sta     a:.loword(W_KEPT)+2,y
        lda     f:$00100b,x
        sta     a:.loword(W_KEPT)+4,y
        tya
        clc
        adc     #8
        tay
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Next
        ply
        clc
        rts
.endproc

.proc CBackhp
        phy
        ldx     #0
        txy
Next:   longa
        lda     a:.loword(W_KEPT),y
        sta     f:$001003,x
        lda     a:.loword(W_KEPT)+2,y
        sta     f:$001007,x
        lda     a:.loword(W_KEPT)+4,y
        sta     f:$00100b,x
        tya
        clc
        adc     #8
        tay
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Next
        lda     #1
        sta     $cc
        ply
        clc
        rts
.endproc

; [ the fog of Rydia's trial ] (tools/gba_fog.py: grey rings, clear round the
; party; BG2, on the subscreen, is added to the map, as Advance does it). The
; map's picture is just loaded, the screen is off
.proc FogLoad
        lda     a:V_FOG
        bne     :+
        rts
:       lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$004300
        lda     #$18
        sta     f:$004301
        lda     #^FogTiles
        sta     f:$004304
        longa
        lda     #FOG_TILE * 16
        sta     f:hVMADDL
        lda     #.loword(FogTiles)
        sta     f:$004302
        lda     #FOG_TILES * 32
        sta     f:$004305
        shorta
        lda     #1
        sta     f:hMDMAEN
        ldx     #30                     ; (the tile round it: nothing)
        longa
        lda     #(FOG_TILE - 1) * 16
        sta     f:hVMADDL
        lda     #0
:       sta     f:hVMDATAL
        dex
        dex
        bpl     :-
        lda     #$0005                  ; round the map its dark ground goes on
        sta     f:$000cdb
        shorta
        jmp     FogTint
.endproc

; [ .. and its picture ] (LoadBGAnimGfx9: once BG2 is cleared; screen off)
.proc FogMap9
        lda     f:$700000 | V_ON
        beq     Out
        lda     f:$700000 | V_FOG
        beq     Out
        phb
        lda     #^VM_RAM
        pha
        plb
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:$004300
        lda     #$18
        sta     f:$004301
        lda     #^FogMap
        sta     f:$004304
        longa
        lda     #$3000
        sta     f:hVMADDL
        lda     #.loword(FogMap)
        sta     f:$004302
        lda     #$0800
        sta     f:$004305
        shorta
        lda     #1
        sta     f:hMDMAEN
        plb
Out:    rtl
.endproc
.export FogMap9

; [ it all goes white at once, then clears, a step of 16 in so many frames ]
.proc CWhite
        byte_
        sta     a:V_WTIME
        sta     a:V_WNEXT
        lda     #17
        sta     a:V_WHITE
        lda     a:V_LOADING             ; (its colours are not there yet:
        bne     :+                      ; Vm9Colors)
        phy
        jsr     Whiten
        jsr     Bank
        ply
:       clc
        rts
.endproc

; [ op 5D: lightning ]: six flashes, one every 10 frames for 4, the map and what
; is behind it grey, yellow, grey, and again (measured on Advance)
.proc CThunder
        lda     #60
        sta     a:V_THUN
        clc
        rts
.endproc

; [ its frame ] (field nmi, after the palettes: field/field.asm) Straight into the picture's colours:
;   the clock goes on while somebody speaks, and the text window's own (1-15) stay, as on Advance.
;   (Until 2026-12-29 the script counted: a box opened in mid-flash left all yellow, its text too.)
.a8
.i16
.proc ThunderNmi9
        lda     f:$700000 | V_ON
        cmp     #1
        bne     Out
        lda     f:$700000 | V_THUN
        beq     Out
        dec
        sta     f:$700000 | V_THUN
        inc
        ldx     #0                      ; which flash (the last one: 0), and how far it is
:       cmp     #11
        bcc     :+
        sbc     #10
        inx
        bra     :-
:       cmp     #7
        bcc     Out
        ldy     #.loword(ThunGrey)
        cpx     #1
        beq     Yellow
        cpx     #4
        bne     :+
Yellow: ldy     #.loword(ThunYellow)
:       stz     hCGADD                  ; colour 0, behind it all
        lda     #<(23 | 23 << 5)
        sta     hCGDATA
        lda     #>(23 | 23 << 5 | 23 << 10)
        cpy     #.loword(ThunGrey)
        beq     :+
        lda     #>(23 | 23 << 5)
:       sta     hCGDATA
        lda     #16                     ; the map's
        sta     hCGADD
        lda     #$02
        sta     hDMAP0
        lda     #<hCGDATA
        sta     hDMAB0
        sty     hDMAAL0
        lda     #^ThunGrey
        sta     hDMAAB0
        ldx     #112 * 2
        stx     hDMADL0
        lda     #1
        sta     hMDMAEN
Out:    rtl
ThunGrey:
        .repeat 112
        .word   23 | 23 << 5 | 23 << 10
        .endrepeat
ThunYellow:
        .repeat 112
        .word   23 | 23 << 5
        .endrepeat
.endproc
.export ThunderNmi9

.proc Whiter
        lda     a:V_WHITE
        beq     Out
        dec     a:V_WNEXT
        bne     Out
        lda     a:V_WTIME
        sta     a:V_WNEXT
        dec     a:V_WHITE
        jmp     Whitened
Out:    rts
.endproc

.proc Whiten                            ; now: the colours it will have again
        ldx     #510
        longa
:       lda     f:$000cdb,x
        sta     f:W_COLS,x
        dex
        dex
        bpl     :-
        shorta
        dec     a:V_WHITE
.endproc                                ; (goes on)

.proc Whitened
        lda     a:V_WHITE
        longa
        and     #$00ff
        tax
        lda     f:Whites,x
        and     #$00ff
        sta     D_CR
        asl5
        sta     D_CG
        asl5
        sta     D_CB
        ldx     #510
Next:   lda     f:W_COLS,x
        and     #$001f
        clc
        adc     D_CR
        cmp     #$0020
        bcc     :+
        lda     #$001f
:       sta     D_CC
        lda     f:W_COLS,x
        and     #$03e0
        clc
        adc     D_CG
        cmp     #$0400
        bcc     :+
        lda     #$03e0
:       ora     D_CC
        sta     D_CC
        lda     f:W_COLS,x
        and     #$7c00
        clc
        adc     D_CB
        cmp     #$8000
        bcc     :+
        lda     #$7c00
:       ora     D_CC
        sta     f:$000cdb,x
        dex
        dex
        bpl     Next
        shorta
        rts
.endproc

Whites: .byte   0,3,6,10,13,16,20,23,26,30,31,31,31,31,31,31,31  ; (measured)

; [ its two palettes, as thick as V_FOG says ]
.proc FogTint
        phx
        phy
        lda     a:V_FOG
        dec
        lsr
        longa
        and     #$000f
        asl6
        tax
        ldy     #0
:       lda     f:FogPals,x
        phx
        tyx
        sta     f:$000cdb + 160,x
        plx
        sta     a:V_PALS + 128,y
        inx
        inx
        iny
        iny
        cpy     #64
        bne     :-
        shorta
        lda     a:V_TINT
        beq     :+
        inc     a:V_FRESH
:       ply
        plx
        rts
.endproc

.proc CFog
        byte_
        inc
        sta     a:V_FOG
        jsr     FogTint
        clc
        rts
.endproc

; [ nmi: BG2 is only added ] (after Wave9; db = 0)
.proc Fog9
        lda     f:$700000 | V_FOG
        beq     Out
        lda     f:$700000 | V_ON
        beq     Out
        lda     $1700
        cmp     #3
        bne     Out
        lda     #$15
        sta     hTM
        lda     #$02
        sta     hTS
        lda     #$a2                    ; (black in the masked margin)
        sta     hCGSWSEL
        lda     #$31                    ; (its people too: palettes 4-7)
        sta     hCGADSUB
Out:    rtl
.endproc

; [ her two forms ]: 0 the child (as Advance: one record, so her level and gear
; stay; other commands, another figure), 1 grown up
.proc CForm
        byte_
        phy
        cmp     #0
        bne     :+
        lda     #17
        ldy     #$0203
        bra     Be
:       lda     #3
        ldy     #$0b11
Be:     jsr     Become
        ply
        clc
        rts
.endproc

; character a is another: y = its class and number
.proc Become
        sty     D_S
        sta     D_S+2
        ldx     #0
Next:   lda     f:$001000,x
        and     #$1f
        cmp     D_S+2
        bne     No
        lda     f:$001000,x
        and     #$e0
        ora     D_S
        sta     f:$001000,x
        lda     f:$001001,x
        and     #$f0
        ora     D_S+1
        sta     f:$001001,x
        lda     D_S+2                   ; (in a trial's fog: Grown looks for it)
        cmp     #17
        beq     :+
        lda     #0
:       sta     f:CHILD9
        lda     #1
        sta     $cc
No:     longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     Next
        rts
.endproc

; [ any other map: she is grown up again ]
.proc Grown
        lda     f:CHILD9
        cmp     #17
        bne     Out
        lda     f:F9_ON
        cmp     #1
        bne     :+
        lda     f:F9_IDX
        cmp     #FOG_IDX
        beq     Out                     ; (the fog itself: its script does it)
:       lda     #3
        ldy     #$0b11
        jsr     Become
        lda     #0
        sta     f:CHILD9
Out:    rts
.endproc

; [ list, spell ] -> x: where it is in the list (carry set), else its first
; free place; D_S: the spell, D_S+2: 16: the list's end
.proc FindSpell
        byte_
        longa                           ; * 24
        and     #$00ff
        asl3
        sta     D_S
        asl
        clc
        adc     D_S
        tax
        clc
        adc     #24
        sta     D_S+2
        shorta
        byte_
        sta     D_S
        phx
:       lda     f:$001560,x
        cmp     D_S
        beq     Has
        inx
        cpx     D_S+2
        bne     :-
        plx
:       lda     f:$001560,x
        beq     Free
        inx
        cpx     D_S+2
        bne     :-
Free:   clc
        rts
Has:    longa
        pla
        shorta
        sec
        rts
.endproc

.proc CLearn
        jsr     FindSpell
        bcs     Out
        cpx     D_S+2
        beq     Out                     ; (no room)
        lda     D_S
        sta     f:$001560,x
Out:    clc
        rts
.endproc

.proc CForget
        jsr     FindSpell
        bcc     Out
Next:   inx                             ; the rest move up
        cpx     D_S+2
        beq     Last
        lda     f:$001560,x
        sta     f:$00155f,x
        bra     Next
Last:   lda     #0
        sta     f:$00155f,x
Out:    clc
        rts
.endproc
.export Fog9

; 1 on / 0 off, who, status (as the SNES's first two bytes)
.proc CStat
        byte_
        sta     D_S+4
        jsr     Member
        bcc     Out
        longa
        lda     [D_PTR],y
        sta     D_S+2
        shorta
        lda     D_S+4
        beq     Off
        lda     f:$001003,x
        ora     D_S+2
        sta     f:$001003,x
        lda     f:$001004,x
        ora     D_S+3
        bra     Set
Off:    lda     D_S+2
        eor     #$ff
        and     f:$001003,x
        sta     f:$001003,x
        lda     D_S+3
        eor     #$ff
        and     f:$001004,x
Set:    sta     f:$001004,x
        lda     #1
        sta     $cc
Out:    iny
        iny
        clc
        rts
.endproc

; who, status, place: jump if he has it
.proc CIfstat
        jsr     Member
        bcc     No
        longa
        lda     f:$001003,x
        and     [D_PTR],y
        shorta
        beq     No
        iny2
        jmp     CGoto
No:     iny2
        jmp     CSkip
.endproc

; n, variable: 0 .. n - 1
.proc CRandom
        byte_
        sta     D_S+2
        lda     $78
        inc     $78
        clc
        adc     $7a                     ; (the frame it is done in)
        longa
        and     #$00ff
        tax
        shorta
        lda     f:RNGTbl,x
:       cmp     D_S+2
        bcc     :+
        sbc     D_S+2
        bra     :-
:       pha
        jsr     VarX
        pla
        longa
        and     #$00ff
        sta     a:V_VAR,x
        shorta
        clc
        rts
.endproc

.proc CUnblink
        whom_
        bcc     :+
        lda     a:R_FLAG,x
        and     #<~RF_BLINK
        sta     a:R_FLAG,x
:       clc
        rts
.endproc

; picture, mirrored
.proc CPose
        ldx     D_S
        byte_
        cpx     #P_LEADER               ; (his pictures: the last ones, POSED)
        bne     :+
        cmp     #POSED
        bcc     Own
        sec
        sbc     #POSED
        inc     a:R_USED+P_LEADER
:       sta     a:R_PIC,x
        byte_
        sta     a:R_MIRR,x
        lda     a:R_FLAG,x
        ora     #RF_POSE
        sta     a:R_FLAG,x
        clc
        rts
Own:    lsr                             ; one of his own six: front, back, side. He stands
        beq     Front                   ; that way (until 2026-12-30 a picture before his
        dec                             ; first was drawn: Kain at the weapon shop)
        beq     Way
        lda     [D_PTR],y               ; mirrored: to the right
        beq     :+
        lda     #1
        bra     Way
:       lda     #3
        bra     Way
Front:  lda     #2
Way:    iny
        jsr     Look
        clc
        rts
.endproc

.proc CHold
        whom_
        bcc     :+
        lda     a:R_FLAG,x
        and     #RF_HOLDS
        bne     :+
        jsr     Holds
:       clc
        rts
.endproc

; place: what this person says from now on; its script is over
.proc CTalkis
        ldx     D_S
        longa
        lda     [D_PTR],y
        sta     a:R_TALK,x
        shorta
        iny
        iny
        jmp     CEnd
.endproc

; whom, 1 / 0: upstairs
.proc CHigh
        whom_
        bcc     Out
        lda     [D_PTR],y
        beq     Low
        lda     a:R_FLAG,x
        ora     #RF_HIGH
        bra     :+
Low:    lda     a:R_FLAG,x
        and     #<~RF_HIGH
:       sta     a:R_FLAG,x
Out:    iny
        clc
        rts
.endproc

; whom, way, frames: it turns there, a quarter at a time
.proc CTurn
        whom_
        bcc     Skip
        stx     D_S+2                   ; (D_S+2, 3)
        ldx     D_X
        lda     a:R_WAIT,x
        beq     Look9
        dec     a:R_WAIT,x
        bne     Again
Look9:  ldx     D_S+2
        phy
        jsr     Looks
        ply
        sta     D_S+4
        cmp     [D_PTR],y
        beq     Skip
        lda     [D_PTR],y               ; now * 4 + there
        pha
        lda     D_S+4
        asl2
        ora     1,s
        sta     1,s
        lda     #0
        xba
        pla
        tax
        lda     f:Ways,x
        clc
        adc     D_S+4
        and     #3
        ldx     D_S+2
        jsr     Look
        iny
        lda     [D_PTR],y
        dey
        ldx     D_X
        sta     a:R_WAIT,x
Again:  dey
        dey
        dey
        sec
        rts
Skip:   iny
        iny
        clc
        rts
Ways:   .byte   0,1,1,$ff, $ff,0,1,1, $ff,$ff,0,1, 1,1,$ff,0
.endproc

; ---- the background's colours

; op 4E: the colours as they are now are the ones that the next ones change
.proc CBase
        stz     a:V_FADE
        lda     a:V_LOADING             ; (the map's own come once it is ready)
        bne     Plain9
        lda     a:V_TINT
        beq     Out
        lda     a:V_FRESH
        beq     :+
        phy
        jsr     Tinted
        jsr     Bank
        ply
:       longa
        ldx     #222
:       lda     f:$000cfb,x
        sta     a:V_PALS,x
        dex
        dex
        bpl     :-
        shorta
Plain9: stz     a:V_TINT
        stz     a:V_FRESH
        longa
        lda     #$1f00
        sta     a:V_COL
        sta     a:V_COL+2
        sta     a:V_COL+4
        shorta
Out:    clc
        rts
.endproc

; red, green, blue (0-31): now
.proc CTint
        stz     a:V_FADE
        jsr     Color
        lda     a:V_COL+1               ; (all of each: as the map has them)
        and     a:V_COL+3
        and     a:V_COL+5
        eor     #$1f
        sta     a:V_TINT
        inc     a:V_FRESH
        clc
        rts
.endproc

.proc Color
        ldx     #0
:       stz     a:V_COL,x
        byte_
        sta     a:V_COL+1,x
        inx
        inx
        cpx     #6
        bne     :-
        rts
.endproc

; frames a step, a color, what each of 16 steps adds (3 words)
.proc CFade
        byte_
        sta     a:V_FTIME
        sta     a:V_FLEFT
        jsr     Color
        longa
        ldx     #0
:       lda     [D_PTR],y
        sta     a:V_DCOL,x
        iny
        iny
        inx
        inx
        cpx     #6
        bne     :-
        shorta
        lda     #16
        sta     a:V_FADE
        sta     a:V_TINT
        inc     a:V_FRESH
        clc
        rts
.endproc

.proc CWaitfade
        lda     a:V_FADE
        ora     a:V_BRI
        ora     a:V_WHITE
        beq     :+
        dey                             ; again next frame
        sec
        rts
:       clc
        rts
.endproc

; ---- the party

; a character's number -> carry set: x = its record, from $7e0000 (b = 0)
.proc Member
        ldx     #0
:       lda     f:$001000,x
        and     #$1f
        cmp     [D_PTR],y
        beq     Got
        longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     :-
        clc
Got:    php
        iny
        plp
        rts
.endproc

; who, MP, place: jump if he has less (or is not there)
.proc CIfmp
        jsr     Member
        bcc     Less
        longa
        lda     f:$00100b,x
        cmp     [D_PTR],y
        shorta
        bcc     Less
        iny
        iny
        jmp     CSkip
Less:   iny
        iny
        jmp     CGoto
.endproc

.proc CTakemp
        jsr     Member
        longa
        bcc     Out
        lda     f:$00100b,x
        sec
        sbc     [D_PTR],y
        bcs     :+
        lda     #0
:       sta     f:$00100b,x
Out:    iny
        iny
        shorta
        clc
        rts
.endproc

; who: HP and MP full, nothing else the matter
.proc CRestore
        jsr     Member
        bcs     :+
        dey                             ; (not in the party now: the one kept, as when
        lda     [D_PTR],y               ; the twins meet again)
        iny
        phy
        jsl     RestoreKept9
        ply
        clc
        rts
:       longa
        lda     f:$001009,x
        sta     f:$001007,x
        lda     f:$00100d,x
        sta     f:$00100b,x
        lda     #0
        sta     f:$001003,x
        sta     f:$001005,x
        shorta
        lda     #1
        sta     $cc                     ; (the leader's tiles again)
Out:    clc
        rts
.endproc

; the party: nobody is a toad, small, a pig .. (who has no HP stays down)
.proc CCure
        ldx     #0
:       lda     f:$001003,x
        and     #$80
        sta     f:$001003,x
        lda     #0
        sta     f:$001004,x
        longa
        txa
        clc
        adc     #$0040
        tax
        shorta
        cpx     #$0140
        bne     :-
        lda     #1
        sta     $cc
        clc
        rts
.endproc

; variable: - 1, at Advance's pace (its scenes run 1.25 times as fast)
.proc CTick
        jsr     VarX
        lda     a:V_FIFTH
        beq     :+
        longa
        dec     a:V_VAR,x
        shorta
:       clc
        rts
.endproc

.proc CSpin
        ldx     D_S
        lda     #SPIN_T
        sta     a:R_SPIN,x
        clc
        rts
.endproc
SPIN_T = 24                            ; (one who is hit: Advance's animations
                                        ; $24, $29: 19 of its frames)

; [ x's graphic a: its pictures and so on ] (y kept)
.proc Sheet
        phy
        phx
        longa
        and     #$00ff
        jsr     Graphic
        shorta
        plx
        iny
        iny
        iny
        iny
        iny
        lda     [D_PTR],y
        sta     a:R_NF,x                ; its pictures,
        iny
        lda     [D_PTR],y
        sta     a:R_PAL,x               ; palette,
        iny
        lda     [D_PTR],y
        sta     a:R_TILES,x             ; and tiles a picture
        ply
        jmp     Bank
.endproc

; kind, id, graphic, x, y, way, still, speed, pause, script
.proc CPlace
        ldx     #P_FIRST
:       lda     a:R_USED,x
        beq     Got
        jsr     NextRec
        bne     :-
        longa                           ; (no room: 29 people)
        tya
        clc
        adc     #11
        tay
        shorta
        clc
        rts
Got:    inc     a:R_USED,x
        inc     a:V_NUM
        lda     a:V_NUM
        sta     a:R_NUM,x
        byte_
        sta     a:R_KIND,x
        byte_
        sta     a:R_ID,x
        byte_
        sta     a:R_SPR,x
        longa
        lda     [D_PTR],y
        and     #$00ff
        asl4
        sta     a:R_X,x
        iny
        lda     [D_PTR],y
        and     #$00ff
        asl4
        sta     a:R_Y,x
        iny
        stz     a:R_RUN,x               ; (and R_PC's low byte)
        stz     a:R_WAIT,x
        stz     a:R_CNT,x               ; and R_PIX
        shorta
        stz     a:R_ACC,x
        stz     a:R_SPIN,x
        lda     [D_PTR],y               ; way * 2 + picture
        and     #1
        sta     a:R_STEP,x
        byte_
        lsr
        and     #3
        sta     a:R_DIR,x
        sta     a:R_FACE,x
        sta     a:R_BACK,x
        lda     #VM_STAND
        sta     a:R_TICK,x
        lda     #$ff
        sta     a:R_SLOT,x
        byte_
        asl                             ; RF_STILL
        ora     #RF_SEEN
        sta     a:R_FLAG,x
        byte_
        sta     a:R_WSPD,x
        byte_
        sta     a:R_WPAUSE,x
        sta     a:R_WLEFT,x
        lda     a:R_SPR,x
        jsr     Sheet
        longa
        lda     [D_PTR],y
        sta     a:R_TALK,x
        shorta
        iny
        iny
        lda     a:R_KIND,x
        cmp     #K_ORB
        bcs     :+
        cmp     #5
        bcc     :+
        lda     a:R_FLAG,x              ; (kinds 5 and 6: nobody sees them)
        and     #<~RF_SEEN
        sta     a:R_FLAG,x
:       lda     a:R_KIND,x              ; kinds 4 and 6 live by their script
        and     #<~2                    ; (6: where the picture goes)
        cmp     #4
        bne     Stands
        longa
        lda     a:R_TALK,x
        beq     :+
        sta     a:R_PC,x
        stz     a:R_TALK,x
        shorta
        lda     #1
        sta     a:R_RUN,x
:       shorta
        clc
        rts
Stands: jsr     Hold
        clc
        rts
.endproc
R_NF            = R_USED + 36
R_PAL           = R_USED + 37
R_TILES         = R_USED + 38

; ---- places

; x, y, w, h, place: jump if the leader stands there / has left
.proc CTile
        jsr     Inside
        bcc     :+
        jmp     CGoto
:       jmp     CSkip
.endproc

.proc CLeave
        jsr     Inside
        bcs     :+
        lda     D_S+2
        bne     :+                      ; (in mid-step: not yet)
        jmp     CGoto
:       jmp     CSkip
.endproc

; -> carry set: he stands in it; D_S+2: 1 if he is between cells
.proc Inside
        lda     #1
        sta     D_S+2
        ldx     a:V_CAM
        beq     Real
        lda     a:R_CNT+P_LEADER
        ora     a:R_PIX+P_LEADER
        bne     No
        ldx     #P_LEADER
        jsr     Cell
        sta     $0e
        xba
        sta     $0c
        bra     Test
Real:   jsr     OnCell
        bne     No
        lda     f:$001706
        sta     $0c
        lda     f:$001707
        sta     $0e
Test:   stz     D_S+2
        lda     $0c
        sec
        sbc     [D_PTR],y
        bcc     No
        iny
        iny
        cmp     [D_PTR],y
        dey
        bcs     No2
        lda     $0e
        sec
        sbc     [D_PTR],y
        bcc     No2
        iny
        iny
        cmp     [D_PTR],y
        iny
        bcs     Out
        sec
        rts
Out:    clc
        rts
No:     iny
No2:    iny
        iny
        iny
        clc
        rts
.endproc

; [ the screen follows ]
.proc CCam
        whom_
        bcc     :+
        phy
        jsr     Follow
        ply
        jsr     Bank
:       clc
        rts
.endproc

; x: from now on the screen follows x. The leader (whom the SNES's scroll is
; tied to) is only the camera then: Vm9Draw shows him where he stood.

.proc Follow
        cpx     a:V_CAM
        bne     :+
        rts
:       ldy     a:V_CAM
        bne     Away
        phx                             ; from the leader: where he stands
        longa
        lda     f:$001706
        and     #$00ff
        asl4
        sta     a:R_X+P_LEADER
        lda     f:$001707
        and     #$00ff
        asl4
        sta     a:R_Y+P_LEADER
        shorta
        lda     f:$001705
        and     #3
        sta     a:R_FACE+P_LEADER
        lda     #1
        sta     $d3                     ; (the SNES does not draw him)
        plx
Away:   stx     a:V_CAM
        jsr     Cell                    ; the screen's middle: x's cell
        sta     $0e
        xba
        sta     $0c
        cpx     #P_LEADER
        bne     :+
        stz     $d3
        lda     a:R_FACE+P_LEADER
        sta     f:$001705
:       lda     $0c
        cmp     f:$001706
        bne     Jump
        lda     $0e
        cmp     f:$001707
        beq     Out
Jump:   lda     $0c                     ; the whole screen is another place
        sta     f:$001706
        lda     $0e
        sta     f:$001707
        phb
        lda     #0
        pha
        plb
        bank0   WaitVblankLong
        stz     hNMITIMEN
        lda     #$80
        sta     hINIDISP
        bank0   InitBG2Tilemap
        bank0   InitBG1Tilemap
        jsr     Blank
        lda     #$81
        sta     hNMITIMEN
        lda     $80
        sta     hINIDISP
        plb
Out:    rts
.endproc

; ---- sounds, variables

.proc CSong
        byte_
        cmp     f:$000fe2               ; the map's song from now on
        beq     Same
        sta     f:$000fe2
        pha
        lda     a:V_LOADING
        bne     Later                   ; (the map starts it as it shows)
        lda     1,s
        sta     f:$001e01
        lda     #1
        sta     f:$001e00
        phy
        jsl     ExecSound_ext
        ply
Later:  pla
Same:   clc
        rts
.endproc

.proc CSfx
        byte_
        phy
        phb
        pha
        lda     #0
        pha
        plb
        pla
        bank0   PlaySfx
        plb
        ply
        clc
        rts
.endproc

.proc CLook
        byte_
        ldx     #0
:       cmp     f:LookIds,x
        beq     :+
        inx
        cpx     #LOOKS
        bne     :-
        bra     Out
:       lda     f:LookGfx,x
        inc
        pha
        lda     f:LookIds,x
        sta     a:R_ID+P_LEADER
        lda     [D_PTR],y               ; his poses' graphic
        cmp     #$ff
        beq     NoPose
        cmp     a:R_SPR+P_LEADER
        beq     NoPose
        sta     a:R_SPR+P_LEADER
        lda     #$ff
        sta     a:R_SLOT+P_LEADER
        ldx     #P_LEADER
        lda     a:R_SPR+P_LEADER
        jsr     Sheet
NoPose: pla
        cmp     a:V_LOOK
        beq     Out
        sta     a:V_LOOK
        lda     #1
        sta     $cc                     ; (his tiles again)
        phy
        ldx     D_X                     ; (Pals counts there: until 2026-12-25 the
        phx                             ; script went on as another's from here)
        ldx     a:V_HDR
        stx     D_PTR
        jsr     Pals
        plx
        stx     D_X
        jsr     Bank
        ply
Out:    iny
        clc
        rts
.endproc

; -> a = the GBA's number of the leader's look (V_LOOK)
.proc LookId
        ldx     #LOOKS - 1
        dec
:       cmp     f:LookGfx,x
        beq     :+
        dex
        bne     :-
:       lda     f:LookIds,x
        rts
.endproc
; GBA people -> the SNES's characters (their graphic is their class)
LookIds:
        .byte   $00,$0c,$01,$02,$03,$04,$05,$06,$07,$08,$09,$0a,$0d
LOOKS   = * - LookIds
LookGfx:
        .byte   $00,$09,$01,$05,$02,$0a,$03,$04,$06,$07,$08,$0c,$0b

.proc VarX                              ; -> x: the next byte's variable
        lda     #0
        xba
        byte_
        asl
        tax
        rts
.endproc

.proc CSetv
        jsr     VarX
        word_
        sta     a:V_VAR,x
        shorta
        clc
        rts
.endproc

.proc CAddv
        jsr     VarX
        word_
        clc
        adc     a:V_VAR,x
        sta     a:V_VAR,x
        shorta
        clc
        rts
.endproc

; how (== != > < >= <=), variable, value, place
.proc CIfv
        lda     #0
        xba
        byte_
        tax
        lda     f:How,x
        sta     D_S+2
        jsr     VarX
        longa
        lda     a:V_VAR,x
        cmp     [D_PTR],y
        shorta                          ; (sep keeps the flags)
        beq     Eq
        bcc     Lt
        lda     #4
        bra     Test
Eq:     lda     #1
        bra     Test
Lt:     lda     #2
Test:   iny
        iny
        and     D_S+2
        bne     :+
        jmp     CSkip
:       jmp     CGoto
How:    .byte   $01,$06,$04,$02,$05,$03
.endproc

; ------------------------------------------------------------------------------

; [ a frame of everyone's walk ]

.proc MoveAll
        dec     a:V_FIFTH
        bpl     :+
        lda     #4
        sta     a:V_FIFTH
:       ldx     a:V_RING
        beq     :+
        jsr     Ring
:       jsr     Whirls
        ldx     #P_LEADER
        jsr     Move
        ldx     #P_FIRST
Next:   lda     a:R_USED,x
        beq     Skip
        lda     a:R_SPIN,x
        beq     :+
        dec     a:R_SPIN,x
:       jsr     Step
        jsr     Move
        lda     a:R_KIND,x
        cmp     #K_ORB
        bcc     :+
        jsr     Orbit
        bra     Skip
:       cmp     #3
        bne     Skip
        jsr     Stroll
Skip:   jsr     NextRec
        bne     Next
        rts
.endproc

; [ the ring of stars closes in: 5 of 1136 a frame of Advance's ]
.proc Ring
        lda     a:V_FIFTH
        beq     Out
        longa
        txa
        sec
        sbc     #5
        bcs     :+
        lda     #0
:       sta     a:V_RING
        shorta
        beq     Gone
Out:    rts
Gone:   ldx     #P_FIRST                ; it is over
:       lda     a:R_KIND,x
        cmp     #K_STAR
        bne     :+
        stz     a:R_USED,x
        stz     a:R_KIND,x
:       jsr     NextRec
        bne     :--
        rts
.endproc

; [ who turns round and round (op 39: $5c, $61, $66) ]
.proc Whirls
        ldx     #P_LEADER
Next:   lda     a:R_WHIRL,x
        beq     Skip
        dec     a:R_WLEFT2,x
        bne     Skip
        sta     a:R_WLEFT2,x
        lda     a:R_FACE,x
        inc
        and     #3
        jsr     Look
        sta     a:R_REST,x
Skip:   jsr     NextRec
        bne     Next
        rts
.endproc

; [ a light on its way round the leader ] (Advance: 2 of 256 a frame)
.proc Orbit
        lda     a:V_FIFTH
        beq     :+
        inc     a:R_WSPD,x
        inc     a:R_WSPD,x
:       lda     a:R_KIND,x
        cmp     #K_ORB
        bne     Star
        lda     a:V_VAR+2*VM_TIMER+1    ; how far: / 375
        sta     f:$004202
        lda     #175
        sta     f:$004203
        nop2
        nop2
        lda     f:$004217
        bra     Far
Star:   longa
        lda     a:V_RING
        lsr3
        shorta
Far:    sta     D_S
        phx
        lda     a:R_WSPD,x
        sta     D_S+2
        lda     D_S+2
        jsr     Arm                     ; to the right: its sine
        .a16
        sta     D_CR
        shorta
        lda     D_S+2
        clc
        adc     #64
        jsr     Arm                     ; and down
        .a16
        sta     D_CG
        shorta
        plx
        lda     a:V_CAM
        ora     a:V_CAM+1
        longa
        bne     Away
        lda     $5a
        clc
        adc     #112
        pha
        lda     $5c
        clc
        adc     #112
        bra     :+
Away:   lda     a:R_X+P_LEADER
        pha
        lda     a:R_Y+P_LEADER
:       sec
        sbc     D_CG
        and     #$07ff
        sta     a:R_Y,x
        pla
        clc
        adc     D_CR
        and     #$07ff
        sta     a:R_X,x
        shorta
        jmp     Bank
.endproc

; [ sine of a (256 a turn) * D_S ] -> a16: signed
.proc Arm
        sta     D_S+3
        and     #$7f
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Sine,x
        sta     f:$004202
        lda     D_S
        sta     f:$004203
        plx
        longa
        nop
        nop
        lda     f:$004216
        clc
        adc     #$0080
        xba
        and     #$00ff
        bit     D_S+2                   ; (its high byte: the turn's second half)
        bpl     :+
        eor     #$ffff
        inc
:       rts
.endproc
.a8

; [ its two pictures in turn ]
.proc Step
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        bne     :+
        lda     a:R_FLAG,x
        and     #RF_STILL
        bne     Out
:       dec     a:R_TICK,x
        bne     Out
        lda     a:R_STEP,x
        eor     #1
        sta     a:R_STEP,x
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        beq     Still
        lda     a:R_SPEED,x             ; walking: half a cell
        cmp     #8
        bcc     :+
        lda     #8
:       phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Ticks,x
        plx
        bra     Set
Still:  lda     #VM_STAND
Set:    sta     a:R_TICK,x
Out:    rts
Ticks:  .byte   32,32,16,11,8,6,5,5,4
.endproc

; [ x's walk: its speed's pixels ]
.proc Move
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        beq     Out
        lda     a:R_ACC,x
        clc
        adc     a:R_SPEED,x
Next:   cmp     #4
        bcc     Rest
        sbc     #4
        pha
        jsr     Pixel
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        beq     End
        pla
        bra     Next
End:    pla
        lda     #0
Rest:   sta     a:R_ACC,x
Out:    rts
.endproc

.proc Pixel
        lda     a:R_PIX,x
        bne     :+
        dec     a:R_CNT,x               ; a new cell
        lda     #16
        sta     a:R_PIX,x
        cpx     a:V_CAM
        bne     :+
        jsr     StepOn
:       dec     a:R_PIX,x
        cpx     a:V_CAM
        beq     Screen
        lda     a:R_DIR,x
        beq     Up
        dec
        beq     Right
        dec
        beq     Down
        longa
        dec     a:R_X,x
        shorta
        rts
Up:     longa
        dec     a:R_Y,x
        shorta
        rts
Right:  longa
        inc     a:R_X,x
        shorta
        rts
Down:   longa
        inc     a:R_Y,x
        shorta
        rts
Screen: phx                             ; the leader, or whom the screen follows
        phb
        lda     #0
        pha
        plb
        bank0   MovePlayer
        plb
        plx
        lda     a:R_CNT,x
        ora     a:R_PIX,x
        bne     :+
        stz     $ab
        stz     $7b
:       cpx     #P_LEADER
        beq     Out
        longa
        lda     $5a
        clc
        adc     #112
        and     #$07ff
        sta     a:R_X,x
        lda     $5c
        clc
        adc     #112
        and     #$07ff
        sta     a:R_Y,x
        shorta
Out:    rts
.endproc

; [ the leader's (the screen's) next cell, way R_DIR ] (as an event's $c0-$c3)
.proc StepOn
        phx
        lda     a:R_DIR,x
        longa
        and     #$0003
        tay
        shorta
        lda     #0
        cpx     #P_LEADER
        bne     Keep
        lda     a:R_FLAG,x
        and     #RF_KEEP
        beq     :+
Keep:   lda     #1
:       sta     $cf                     ; (1: without turning)
        tyx
        lda     f:Joy,x
        sta     $05
        stz     $04
        stz     $7b
        stz     $ac
        stz     $e0
        lda     #1
        sta     $b1
        sta     $d5
        lda     $d2
        pha
        phb
        lda     #0
        pha
        plb
        bank0   CheckPlayerMoveSub
        plb
        lda     $a1                     ; a script takes him over the cells of
        and     #$30                    ; another level (down a waterfall): only a
        beq     :+                      ; stair changes his
        lda     $01,s
        lda     $d2
        sta     $01,s
:       lda     $01,s
        beq     :+                      ; (just come in)
        lda     $a1
        and     #$03
        and     $01,s
        bne     :+
        lda     $01,s
        sta     $d2
:       pla
        stz     $b1
        stz     $cf
        plx
        rts
Joy:    .byte   $08,$01,$04,$02
.endproc

; [ kind 3 walks about ]
.proc Stroll
        lda     a:R_RUN,x
        ora     a:R_CNT,x
        ora     a:R_PIX,x
        bne     Not
        jsr     Held
        bne     Not
        lda     a:R_WPAUSE,x
        beq     Not
        dec     a:R_WLEFT,x
        beq     Go
Not:    rts
Go:     sta     a:R_WLEFT,x
        lda     $78
        inc     $78
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:RNGTbl,x
        and     #3
        plx
        pha
        jsr     Cell                    ; the cell there
        sta     $0e
        xba
        sta     $0c
        jsr     Ground
        sta     $06
        lda     1,s
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:DX,x
        clc
        adc     $0c
        sta     $0c
        lda     f:DY,x
        clc
        adc     $0e
        sta     $0e
        plx
        lda     $0c
        cmp     f:SUB_W
        bcs     No
        lda     $0e
        cmp     f:SUB_H
        bcs     No
        jsr     Ground
        cmp     $06
        bne     No
        lda     $0c
        cmp     f:$001706
        bne     :+
        lda     $0e
        cmp     f:$001707
        beq     No
:       phx                             ; and nobody on it
        longa
        lda     $0e
        and     #$003f
        asl
        tax
        lda     $0c
        and     #$00ff
        clc
        adc     f:F9_ROW,x
        tax
        shorta
        lda     f:$7f4c00,x
        plx
        cmp     #0
        bne     No
        jsr     Unhold                  ; it holds the next one now
        jsr     HoldAt
        pla
        sta     a:R_DIR,x
        sta     a:R_FACE,x
        lda     a:R_WSPD,x
        sta     a:R_SPEED,x
        lda     #1
        sta     a:R_CNT,x
        sta     a:R_TICK,x
        rts
No:     pla
        rts
.endproc

; [ the floor of cell $0c, $0e ] -> a: its level and wall bits
.proc Ground
        phx
        longa
        lda     $0e
        xba
        and     #$ff00
        sta     $18
        lda     $0c
        and     #$00ff
        ora     $18
        tax
        lda     f:$7f5c71,x
        and     #$00ff
        asl
        tax
        shorta
        lda     f:PROP9,x
        and     #$83
        plx
        rts
.endproc

.proc HoldAt
        lda     a:R_FLAG,x
        ora     #RF_HOLDS
        sta     a:R_FLAG,x
        lda     $0c
        sta     a:R_MX,x
        lda     $0e
        sta     a:R_MY,x
        phx
        jsr     CellPtr
        lda     #$8b
        sta     f:$7f4c00,x
        plx
        rts
.endproc

; ------------------------------------------------------------------------------

; [ the people ] (at the head of DrawNPCs)

D_SX            = $18                   ; 16
D_SY            = $1a                   ; 16
D_TILE          = $3d                   ; 16: the picture's first tile, attributes
D_FACE          = $40
D_MASK          = $42                   ; 1: the lower half is hidden
D_FLIP          = $43

.proc Vm9Draw
        lda     f:V_ON | $700000
        cmp     #1
        beq     :+
        rtl
:       phb
        lda     #^VM_RAM
        pha
        plb
        stz     a:V_COUNT
        ldx     #P_LEADER
        lda     a:R_FLAG+P_LEADER
        and     #RF_POSE
        beq     :+
        jsr     Posing
        bra     All
:       lda     a:V_GONE
        beq     :+
        jsr     NoLead
        inc     a:V_POSED
        bra     All
:       ldy     a:V_CAM
        beq     Here
        jsr     NoLead
        jsr     Leader
All:    jmp     People
Here:   lda     a:V_POSED               ; himself again
        beq     :+
        stz     a:V_POSED
        stz     $d3
:       lda     a:V_LOOK                ; his palette
        beq     All
        dec
        longa
        and     #$00ff
        tax
        shorta
        lda     f:PlayerPalTbl,x
        asl
        sta     D_TILE
        ldx     #0
:       lda     f:$000473,x
        and     #$f1
        ora     D_TILE
        sta     f:$000473,x
        lda     f:$0004f3,x
        and     #$f1
        ora     D_TILE
        sta     f:$0004f3,x
        inx
        inx
        inx
        inx
        cpx     #8
        bne     :-
People: ldx     #P_FIRST
Next:   lda     a:R_USED,x
        beq     Skip
        lda     a:R_FLAG,x
        bit     #RF_SEEN
        beq     Skip
        bit     #RF_BLINK
        beq     :+
        lda     $7a
        and     #$08
        bne     Skip
:       lda     a:R_SLOT,x
        bmi     Skip
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     a:V_FULL,x
        plx
        cmp     #0
        beq     Skip
        jsr     Person
Skip:   jsr     NextRec
        bne     Next
        lda     #0
        xba
        plb
        rtl
.endproc

; [ the SNES's own leader is not seen ] (an event puts him back)
.proc NoLead
        lda     #1
        sta     $d3
        lda     #$f8
        sta     f:$000471
        sta     f:$000475
        sta     f:$0004f1
        sta     f:$0004f5
        rts
.endproc

; [ the leader in a pose: one of the people's pictures ]
.proc Posing
        lda     a:R_SLOT+P_LEADER
        bmi     Out
        longa
        and     #$00ff
        tax
        shorta
        lda     a:V_FULL,x
        beq     Out                     ; (its tiles are on their way)
        jsr     NoLead
        inc     a:V_POSED
        ldy     a:V_CAM
        bne     :+
        longa
        lda     $5a
        clc
        adc     #112
        and     #$07ff
        sta     a:R_X+P_LEADER
        lda     $5c
        clc
        adc     #112
        and     #$07ff
        sta     a:R_Y+P_LEADER
        shorta
:       ldx     #P_LEADER
        jmp     Person
Out:    rts
.endproc

; [ the leader, while the screen follows another ]
.proc Leader
        jsr     Place
        phx
        jsl     GetTopCharPtr
        lda     f:$001001,x
        and     #$1f
        plx
        pha
        lda     a:V_LOOK
        beq     :+
        dec
        sta     1,s
:       pla
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:PlayerPalTbl,x
        asl
        ora     #$20
        sta     D_TILE+1
        lda     f:R_FACE | $700000
        longa
        and     #$0003
        tax
        shorta
        lda     f:Pics,x
        sta     D_TILE
        lda     f:Flip,x
        sta     D_FLIP
        plx
        jmp     Put
Pics:   .byte   4,8,0,8
Flip:   .byte   0,$40,0,0
.endproc

; [ x's place on the screen ] -> D_SX, D_SY; D_MASK
.proc Place
        longa
        lda     a:R_X,x
        sec
        sbc     $5a
        and     #$07ff
        sta     D_SX
        lda     a:R_Y,x
        sec
        sbc     $5c
        sec
        sbc     #3
        sta     D_SY
        shorta
        jsr     Cell                    ; tall grass and the like: y in a, x in b
        phx
        xba
        longa
        tax
        lda     f:$7f5c71,x
        and     #$00ff
        asl
        tax
        shorta
        lda     f:PROP9+1,x
        and     #$08
        sta     D_MASK
        plx
        rts
.endproc

.proc Person
        jsr     Place
        longa                           ; off the screen: not one of the 12
        lda     D_SX
        clc
        adc     #31
        and     #$07ff
        cmp     #256 + 31
        bcs     Gone
        lda     D_SY
        adc     #15
        and     #$07ff
        cmp     #224 + 15
        bcc     :+
Gone:   shorta
        rts
:       shorta
        lda     a:R_FACE,x
        sta     D_FACE
        lda     a:R_SPIN,x
        beq     :+
        dec                             ; left, back, right, front
        phx
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Spins,x
        sta     D_FACE
        plx
:       stz     D_FLIP
        lda     a:R_FLAG,x
        and     #RF_POSE
        beq     :+
        stz     D_FACE
        lda     a:R_MIRR,x
        beq     Posed
        lda     #$40
        sta     D_FLIP
Posed:  lda     a:R_PIC,x
        bra     Pic
:
        lda     a:R_NF,x
        cmp     #6
        bcc     Thing
        lda     D_FACE
        cmp     #1
        bne     :+
        ldy     #$0040
        sty     D_FLIP
:       asl
        ora     a:R_STEP,x
        phx
        longa
        and     #$0007
        tax
        shorta
        lda     f:Pics,x
        plx
        bra     Pic
Thing:  lda     a:R_STEP,x
        inc
        cmp     a:R_NF,x
        beq     :+
        bcs     First
:       dec
        bra     Pic
First:  lda     #0
Pic:    pha                             ; tile = (slot + 1) * 32 + picture * tiles
        lda     D_FACE              ; (sideways, the 2nd is a pixel up)
        lsr
        bcc     :+
        lda     a:R_NF,x
        cmp     #6
        bcc     :+
        lda     a:R_STEP,x
        beq     :+
        longa
        dec     D_SY
        shorta
:       lda     a:R_SLOT,x
        longa
        and     #$00ff
        inc
        asl5
        sta     D_TILE
        lda     1,s
        and     #$00ff
        asl
        asl
        shorta
        pha
        lda     a:R_TILES,x
        cmp     #8
        pla
        bcc     :+
        asl
:       longa
        and     #$00ff
        clc
        adc     D_TILE
        sta     D_TILE
        shorta
        pla
        lda     D_TILE+1
        ora     #$20
        ora     a:R_PAL,x
        sta     D_TILE+1
        lda     a:R_FLAG,x
        and     #RF_HIGH
        beq     :+
        lda     D_TILE+1
        ora     #$30
        sta     D_TILE+1
:       jsr     Unseen
        bcs     Out
        lda     a:V_BIG
        beq     :+
        lda     a:R_SLOT,x
        cmp     #8
        beq     Big
:       jsr     Put
        lda     a:R_TILES,x
        cmp     #8
        bne     Out
        longa                           ; its other half
        lda     D_TILE
        clc
        adc     #4
        sta     D_TILE
        lda     D_SX
        clc
        adc     #16
        and     #$07ff
        sta     D_SX
        shorta
        jmp     Put
Out:    rts
; the four quarters of 32 x 32, its cell in the middle
Big:    phx
        stz     D_MASK
        ldx     #0
Part:   phx
        longa
        lda     D_SX
        pha
        lda     D_SY
        pha
        lda     D_TILE
        pha
        shorta
        lda     D_FLIP                  ; (mirrored: the sides change places)
        beq     :+
        lda     #1
:       sta     D_FACE
        txa
        eor     D_FACE
        lsr
        longa
        lda     D_SX
        bcc     :+
        adc     #15                     ; (+ 16)
:       sec
        sbc     #8
        and     #$07ff
        sta     D_SX
        lda     D_SY
        cpx     #2
        bcc     :+
        adc     #15
:       sec
        sbc     #8
        sta     D_SY
        shorta
        jsr     Put
        longa
        pla
        clc
        adc     #$0020                  ; the next slot's
        sta     D_TILE
        pla
        sta     D_SY
        pla
        sta     D_SX
        shorta
        plx
        inx
        cpx     #4
        bne     Part
        plx
        rts
Pics:   .byte   2,3,4,5,0,1,4,5
Spins:  .byte   2,2,2,2,2,2,1,1,1,1,1,1,0,0,0,0,0,0,3,3,3,3,3,3,3
.endproc

; [ is D_SY past Advance's picture, all dark? ] (it is 160 lines high: no one
; stands in the black above and below it) -> carry
.proc Unseen
        lda     a:V_TINT
        beq     No
        lda     a:V_COL+1
        clc
        adc     a:V_COL+3
        adc     a:V_COL+5
        cmp     #24
        bcs     No
        longa
        lda     D_SY
        sec
        sbc     #22
        cmp     #176
        shorta
        rts
No:     clc
        rts
.endproc

; [ a picture of 16 x 16: four sprites ]
.proc Put
        lda     a:V_COUNT
        cmp     #12
        bcc     :+
        rts
:       inc     a:V_COUNT
        phx
        longa
        and     #$00ff
        asl3
        tax
        shorta
        ldy     #0                      ; 0-3: which quarter
Next:   tya                             ; across
        lsr
        longa
        lda     D_SX
        bcc     :+
        adc     #7
        and     #$07ff
:       cmp     #$0100
        bcs     Off
        shorta
        sta     f:$000400,x
        longa
        lda     D_SY
        cpy     #2
        bcc     :+
        adc     #7                      ; (carry set)
:       and     #$07ff
        cmp     #$00e0
        bcc     :+
        cmp     #$07f8
        bcc     Off
:       shorta
        sta     f:$000401,x
        cpy     #2
        bcc     :+
        lda     D_MASK
        bne     Hide
:       tya
        bit     D_FLIP
        eor     D_FLIP                  ; (mirrored: the other side's tile)
        pha
        lda     D_FLIP
        beq     :+
        pla
        and     #$03
        eor     #$01
        pha
:       pla
        and     #$03
        clc
        adc     D_TILE
        sta     f:$000402,x
        lda     D_TILE+1
        ora     D_FLIP
        sta     f:$000403,x
        bra     Step
Off:    shorta
Hide:   lda     #$f8
        sta     f:$000401,x
Step:   inx                             ; two above, then two below ($80 on)
        inx
        inx
        inx
        iny
        cpy     #2
        bne     :+
        longa
        txa
        clc
        adc     #$0078
        tax
        shorta
:       cpy     #4
        beq     :+
        jmp     Next
:       plx
        rts
.endproc

; the list: seven times the same 32 lines
WaveList:
.repeat 4, I
.repeat 7
        .byte   $a0
        .word   .loword(W_LINES + (I & 1) * 256 + (I >> 1) * 64)
.endrep
        .byte   0
        .res    10
.endrep

Sine:                                   ; of half a turn, * 255
        .byte   0,6,13,19,25,31,37,44,50,56,62,68,74,80,86,92
        .byte   98,103,109,115,120,126,131,136,142,147,152,157,162,167,171,176
        .byte   180,185,189,193,197,201,205,208,212,215,219,222,225,228,231,233
        .byte   236,238,240,242,244,246,247,249,250,251,252,253,254,254,255,255
        .byte   255,255,255,254,254,253,252,251,250,249,247,246,244,242,240,238
        .byte   236,233,231,228,225,222,219,215,212,208,205,201,197,193,189,185
        .byte   180,176,171,167,162,157,152,147,142,136,131,126,120,115,109,103
        .byte   98,92,86,80,74,68,62,56,50,44,37,31,25,19,13,6

; [ a battle begins ] (ExecBattle, in place of Clear9): the background Advance
; has here (until 2026-12-25 every new map had the lunar core's)

.proc BattleBg9
        php
        shorta
        longi
        jsl     Clear9                  ; (no mist: mist9.asm)
        longa                           ; some battles have their own, wherever
        lda     f:$001800
        and     #$03ff
        cmp     #724                    ; the shape-shifter: one of four
        bne     :+
        lda     f:$00067a
        and     #$0003
        beq     Is724
        clc
        adc     #750
        sta     f:$001800
        bra     :+
Is724:  lda     #724
:       cmp     #768
        bcs     :+
        tax
        shorta
        lda     f:FormBg9,x
        beq     :+
        and     #$7f
        sta     f:VM_RAM | $9f0
        lda     f:$001802
        and     #$c0
        ora     f:VM_RAM | $9f0
        sta     f:$001802
Far:    jmp     Out
:       shorta
        lda     f:$001700
        cmp     #3
        bne     Far
        lda     f:F9_ON
        cmp     #1
        beq     :+
        jmp     Theirs
:       longa
        lda     f:F9_IDX
        and     #$00ff
        asl2
        tax
        lda     f:BtlBg9+1,x
        beq     Here
        shorta                          ; the cell's bit
        lda     f:$001707
        sta     f:$004202
        lda     f:SUB_W
        sta     f:$004203
        longa
        lda     f:$001706
        and     #$00ff
        clc
        adc     f:$004216
        pha
        lsr3
        clc
        adc     f:BtlBg9+1,x
        phx
        tax
        lda     f:BtlBg9 - .loword(BtlBg9),x
        plx
        sta     f:VM_RAM | $9f0
        pla
        and     #$0007
        tay
        lda     f:VM_RAM | $9f0
:       dey
        bmi     :+
        lsr
        bra     :-
:       lsr
        bcc     Here
        inx3
Here:   shorta
        lda     f:$001802
        and     #$c0
        ora     f:BtlBg9,x
        sta     f:$001802
        jmp     Out
; one of the SNES's maps: a few go by the ground (BtlBgV9)
        .a8
Theirs: lda     f:$001701
        and     #1
        xba
        lda     f:$001702
        longa
        pha                             ; $01,s: the map
        ldx     #0
Seek9:  lda     f:BtlBgV9,x
        cmp     $01,s
        beq     Found
        inc
        beq     None
        txa
        clc
        adc     #6
        tax
        bra     Seek9
None:   pla
        shorta
        bra     Out
        .a16
Found:  pla
        lda     f:BtlBgV9+3,x
        beq     Base
        lda     f:$001707               ; y * 32 + x: its bit
        and     #$001f
        asl5
        pha
        lda     f:$001706
        and     #$001f
        ora     $01,s
        sta     $01,s
        lsr3
        clc
        adc     f:BtlBgV9+3,x
        phx
        tax
        lda     f:BtlBg9 - .loword(BtlBg9),x
        plx
        sta     f:VM_RAM | $9f0
        pla
        and     #$0007
        tay
        lda     f:VM_RAM | $9f0
:       dey
        bmi     :+
        lsr
        bra     :-
:       lsr
        bcc     Base
        inx3
Base:   shorta
        lda     f:$001802
        and     #$c0
        ora     f:BtlBgV9+2,x
        sta     f:$001802
Out:    lda     #0                      ; (b = 0: the field reads the walking speed
        xba                             ; with it after the battle)
        plp
        rtl
.endproc

.popseg
V9_ON           = V_ON | $700000
.export BattleBg9, Vm9Colors, Vm9Pals, Vm9Load, Vm9Again, Vm9Main, Vm9Draw, Vm9Tiles, V9_ON: far
.include "../build/u/vm9.asm"
