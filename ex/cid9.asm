; +----------------------------------------------------------------------------+
; | file: ex/cid9.asm                                                          |
; |                                                                            |
; | description: FF4 Ultimate R7: Cid's trial on the overworld                 |
; |                                                                            |
; | Advance flies it on a map of its own (GBA 350), a copy of the overworld    |
; | where only five towns have a way in, with a script (66) that counts the    |
; | passenger's time. Here it is the overworld itself: from the hub's door     |
; | (special $b6) to the way back into the ruins (Vm9Load) the vehicles and    |
; | the way out are kept aside, the Enterprise stands on the island, and the   |
; | field's main loop calls CidWorld9. The towns and the deck (GBA 378-383)    |
; | are acted by ex/vm9.asm; his time is its variable $2e.                     |
; +----------------------------------------------------------------------------+

CID_GFX         = 10                    ; his graphic, and class
CHILD9          = $704780               ; 17: Rydia is a child (her trial's fog)
RUN_OWNER       = $70477f               ; whose the per-run switches are (COwner)
CID_ON          = $70475d               ; 1: the trial (in the live extension: a
                                        ; save made on the way keeps it)
CID_GO          = $70475e               ; 1-5: a town was entered, 6: the deck
CID_WAIT        = $704760               ; 16: frames
CID_KEEP        = $704762               ; 29: the vehicles' ($170f-$172b)
CID_STACK       = $705a00               ; 194: the way out ($172c ..)
CID_COLS        = $705b00               ; 256: the world's colours, in a flash
CID_TIME        = $700000 | (V_VAR + 2 * VM_TIMER)
CID_DONE        = $700000 | (V_VAR + 2 * $2f)

.pushseg
.segment "ex_vm"
.a8
.i16

.macro cid_sw sw                        ; z clear: the switch is set
        lda     f:$7e1280 + (sw) / 8
        and     #1 << ((sw) & 7)
.endmacro

; [ special $b6: out of the hub, to the island with the airship ]

.proc CidStart9
        php
        shorta
        longi
        phx
        ldx     #28
:       lda     f:$00170f,x
        sta     f:CID_KEEP,x
        lda     #0
        sta     f:$00170f,x
        dex
        bpl     :-
        ldx     #193
:       lda     f:$00172c,x
        sta     f:CID_STACK,x
        dex
        bpl     :-
        lda     #1
        sta     f:$00171c               ; the Enterprise, alone
        sta     f:CID_ON
        lda     #218
        sta     f:$00171d
        lda     #97
        sta     f:$00171e
        lda     #0
        sta     f:CID_GO
        longa
        lda     #0
        sta     f:CID_WAIT
        sta     f:CID_TIME
        sta     f:CID_DONE
        shorta
        lda     #CID_GFX + 1            ; he leads
        sta     f:V_LOOK | $700000
        plx
        plp
        rtl
.endproc

; [ a game was loaded: he leads again if it was saved here ]
.proc CidLoad9
        lda     f:CID_ON
        beq     :+
        lda     #CID_GFX + 1
        sta     f:V_LOOK | $700000
:       rtl
.endproc

; [ back in the ruins ] (Vm9Load; db = $70, a8 i16)

.proc CidStop
        lda     f:CID_ON
        beq     Out
        lda     a:V_ON                  ; (the towns and the deck are his)
        beq     End
        lda     f:F9_IDX
        cmp     #CID_FIRST
        bcc     End
        cmp     #CID_FIRST + 6
        bcc     Out
End:    lda     #0
        sta     f:CID_ON
        ldx     #28
:       lda     f:CID_KEEP,x
        sta     f:$00170f,x
        dex
        bpl     :-
        ldx     #193
:       lda     f:CID_STACK,x
        sta     f:$00172c,x
        dex
        bpl     :-
Out:    rts
.endproc

; [ a way into a town: a = its map ] -> carry set: not now (RuinGate9)

.proc CidGate9
        pha
        lda     f:CID_ON
        beq     Open
        phx
        ldx     #4
        lda     3,s
:       cmp     f:Towns,x
        beq     Here
        dex
        bpl     :-
        bra     Shut
Here:   txa
        inc
        sta     f:CID_GO
Shut:   plx
        pla
        sec
        rtl
Open:   pla
        clc
        rtl
Towns:  .byte   5,38,2,6,3              ; Troia, Fabul, Kaipo, Agart, Mysidia
.endproc

; [ vehicle 4 over the tunnel ] -> z set: it goes down (not in the trial)
.proc CidShip9
        lda     f:CID_ON
        beq     :+
        lda     #1
        rtl
:       lda     f:$001704
        cmp     #4
        rtl
.endproc

; [ the leader's class, for his palette on the world ] (x: his record)
.proc CidClass9
        lda     f:CID_ON
        beq     :+
        lda     #CID_GFX
        rtl
:       lda     f:$001001,x
        and     #$1f
        rtl
.endproc

; [ a frame on the world map ] (the field's main loop) -> carry set: b:a (z
;   clear) is an event to run now. GBA script 66.

.proc CidWorld9
        lda     f:CID_ON
        bne     :+
No:     clc
        rtl
:       lda     f:$001700
        bne     No
        jsr     Himself                 ; (from a town, his arm up)
        lda     f:CID_GO                ; into a town
        beq     :+
        pha
        lda     #0
        sta     f:CID_GO
        pla
        jmp     Go
:       cid_sw  SW_CID_968
        bne     Flies
        lda     f:$001704               ; the first time aboard: a passenger
        beq     No
        ldx     #210
        jsr     CidWait9
        bcc     No
        bra     Deck
Flies:  cid_sw  SW_CID_96a
        beq     Time
        cid_sw  SW_CID_969
        bne     No
        lda     #0                      ; the last one is home: the storm
        sta     $02                     ; (nobody steers)
        sta     $03
        sta     $d5
        ldx     #300
        jsr     CidAt
        beq     Flash
        ldx     #330
        jsr     CidAt
        beq     Clear
        ldx     #420
        jsr     CidAt
        beq     Flash
        ldx     #450
        jsr     CidAt
        beq     Clear
        ldx     #510
        jsr     CidAt
        beq     Flash
        ldx     #514
        jsr     CidWait9
        bcc     No
        lda     f:$7e1280 + SW_CID_969 / 8
        ora     #1 << (SW_CID_969 & 7)
        sta     f:$7e1280 + SW_CID_969 / 8
Deck:   lda     #6
Go:     dec
        longa
        and     #$00ff
        asl
        tax
        lda     f:CidEvents,x
        shorta
        rep     #$02                    ; z clear
        sec
        rtl
Flash:  jsr     CidGold
        ldx     #$ffff
        jsr     CidWait9
        bra     No2
Clear:  jsr     CidPlain
        ldx     #$ffff
        jsr     CidWait9
No2:    clc
        rtl
; the passenger's time: a new one starts it, then it runs down
Time:   cid_sw  SW_CID_962
        beq     New
        longa
        lda     f:CID_TIME
        beq     :+
        dec
        sta     f:CID_TIME
:       shorta
        lda     #0
        xba
        clc
        rtl
New:    lda     f:$7e1280 + SW_CID_962 / 8
        ora     #1 << (SW_CID_962 & 7)
        sta     f:$7e1280 + SW_CID_962 / 8
        cid_sw  SW_CID_967
        beq     :+
        ldx     #1800                   ; Agart
        bra     Set
:       cid_sw  SW_CID_966
        beq     :+
        ldx     #2100                   ; Kaipo
        bra     Set
:       cid_sw  SW_CID_965
        beq     :+
        ldx     #2400                   ; Fabul
        bra     Set
:       cid_sw  SW_CID_964
        beq     :+
        ldx     #3600                   ; Troia
        bra     Set
:       ldx     #4800                   ; Mysidia
Set:    longa
        txa
        sta     f:CID_TIME
        shorta
        lda     #0
        xba
        clc
        rtl
.endproc

; a frame more -> carry set: x have passed (and it starts again)
.proc CidWait9
        longa
        lda     f:CID_WAIT
        inc
        sta     f:CID_WAIT
        stx     D_S
        cmp     D_S
        lda     #0
        bcc     :+
        sta     f:CID_WAIT
        sec
:       shorta
        rts
.endproc

; -> z set: this is frame x
.proc CidAt
        longa
        txa
        cmp     f:CID_WAIT
        shorta
        rts
.endproc

; [ thunder: the world without its blue, for a moment ]
.proc CidGold
        phx
        lda     #$0e
        bank0   PlaySfx
        longa
        ldx     #254
:       lda     f:$000cdb,x
        sta     f:CID_COLS,x
        and     #$03ff
        sta     f:$000cdb,x
        dex
        dex
        bpl     :-
        shorta
        plx
        rts
.endproc

.proc CidPlain
        phx
        longa
        ldx     #254
:       lda     f:CID_COLS,x
        sta     f:$000cdb,x
        dex
        dex
        bpl     :-
        shorta
        plx
        rts
.endproc

.popseg
.export CidLoad9, CidStart9, CidGate9, CidShip9, CidClass9, CidWorld9
