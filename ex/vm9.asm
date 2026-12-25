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
.import WaitVblankLong: far, PlaySfx: far

VM_RAM          = $705000               ; .. $7058ff, save ram: what is in $7f does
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
V_VAR           = VMA $80               ; 64 words
VM_VARS         = 64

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
VM_REC          = 64
VM_RECS         = 32
RF_SEEN         = $01                   ; drawn
RF_STILL        = $02                   ; does not step on the spot
RF_HOLDS        = $04                   ; its cell is shut
RF_BLINK        = $08
RF_KEEP         = $10                   ; walks without turning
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
        lda     f:F9_ON
        cmp     #1                      ; (0, 2: a vanilla map)
        bne     Plain
        lda     f:F9_IDX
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
        jsr     Start
        bra     Out
Plain:  stz     a:V_LOOK                ; (a scene's leader stays from map to map)
Out:    plp
        plb
        lda     #0
        xba
        lda     #0
        rtl
.endproc

; [ a game starts ] (StartExt9): nothing here yet
.proc Vm9Reset
        lda     #0
        sta     f:V_ON | $700000
        sta     f:V_LOOK | $700000
        sta     f:V_QLEN | $700000
        sta     f:$700000 | (V_QLEN+1)
        rtl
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
        stz     a:V_LOCK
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
        ldx     #0
        ldy     #4
:       lda     [D_PTR],y               ; OBJ palettes 4-7
        sta     f:$000e5b,x
        iny
        inx
        cpx     #$0080
        bne     :-
        lda     #1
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
        jsr     Start
        bra     Out
:       ldx     a:V_HDR
        stx     D_PTR
        lda     a:V_BANK
        sta     D_PTR+2
        ldx     #0
        ldy     #4
:       lda     [D_PTR],y
        sta     f:$000e5b,x
        iny
        inx
        cpx     #$0080
        bne     :-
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

; [ a slot for the graphic of each person that is seen ]

.proc Slots
        ldx     #P_FIRST
Next:   lda     a:R_USED,x
        beq     Skip
        lda     a:R_FLAG,x
        and     #RF_SEEN
        beq     Skip
        lda     a:R_SLOT,x
        bpl     Skip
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
        jsr     Free                    ; or one nobody uses now
        bcc     Skip                    ; (thirteen graphics: not drawn)
Take:   lda     a:R_SPR,x
        inc
        sta     a:V_SLOT,y
        lda     #0
        sta     a:V_FULL,y
Have:   tya
        sta     a:R_SLOT,x
Skip:   jsr     NextRec
        bne     Next
        rts
.endproc

; -> carry set: y = a slot nobody uses (x kept)
.proc Free
        phx
        ldy     #11
Slot:   ldx     #P_FIRST
:       lda     a:R_USED,x
        beq     Other
        tya
        cmp     a:R_SLOT,x
        beq     Used
Other:  jsr     NextRec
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
        plb
        bra     Wait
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
        lda     f:$001705               ; none: over a counter
        bne     Out
        lda     $a4                     ; (as CheckNPCs)
        and     #$20
        beq     Out
        dec     $0e
        jsr     Who
        bcc     Out
Got:    inc     $54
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
        beq     Out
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
        lda     a:R_REST,x              ; it looks as before its script,
        jsr     Look                    ; (or as op 4B told it to)
        cpx     #P_FIRST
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

.proc CReady
        lda     a:V_READY
        bne     :+
        inc     a:V_READY
        sec
        rts
:       clc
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
        beq     None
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
        bcc     Go
        jsr     Unhold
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
        dey                             ; (itself, by $ffff: its script is over;
        lda     [D_PTR],y               ; by its number, it goes on to its end)
        iny
        inc
        bne     Go
        jmp     CEnd
Go:     clc
        rts
.endproc

.proc CHide
        whom_
        bcc     :+
        lda     a:R_FLAG,x
        and     #<~RF_SEEN
        sta     a:R_FLAG,x
:       clc
        rts
.endproc

.proc CShow
        whom_
        bcc     :+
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

.proc CSpin
        ldx     D_S
        lda     #SPIN_T
        sta     a:R_SPIN,x
        clc
        rts
.endproc
SPIN_T = 24                            ; (one who is hit: Advance's animations
                                        ; $24, $29: 19 of its frames)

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
        jsr     Bank
        longa
        lda     [D_PTR],y
        sta     a:R_TALK,x
        shorta
        iny
        iny
        lda     a:R_KIND,x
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
        lda     a:V_READY
        beq     Later                   ; (the map starts it as it shows)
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
        cmp     a:V_LOOK
        beq     Out
        sta     a:V_LOOK
        lda     #1
        sta     $cc                     ; (his tiles again)
Out:    clc
        rts
.endproc
; GBA people -> the SNES's characters (their graphic is their class)
LookIds:
        .byte   $00,$0c,$01,$02,$03,$04,$05,$06,$07,$08,$09,$0a,$0d
LOOKS   = * - LookIds
LookGfx:
        .byte   $00,$09,$01,$05,$02,$03,$0a,$04,$06,$07,$08,$0c,$0b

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
        cmp     #3
        bne     Skip
        jsr     Stroll
Skip:   jsr     NextRec
        bne     Next
        rts
.endproc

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
        phb
        lda     #0
        pha
        plb
        bank0   CheckPlayerMoveSub
        plb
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
        ldy     a:V_CAM
        beq     Here
        lda     #1                      ; (an event puts the SNES's leader back)
        sta     $d3
        lda     #$f8
        sta     f:$000471
        sta     f:$000475
        sta     f:$0004f1
        sta     f:$0004f5
        jsr     Leader
        bra     All
Here:   lda     a:V_LOOK                ; his palette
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
All:    ldx     #P_FIRST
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
        jsr     Put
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
Pics:   .byte   2,3,4,5,0,1,4,5
Spins:  .byte   2,2,2,2,2,2,1,1,1,1,1,1,0,0,0,0,0,0,3,3,3,3,3,3,3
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

.popseg
V9_ON           = V_ON | $700000
.export Vm9Load, Vm9Again, Vm9Main, Vm9Draw, Vm9Tiles, V9_ON: far
.include "../build/u/vm9.asm"
