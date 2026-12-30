; +----------------------------------------------------------------------------+
; | file: ex/sram9.asm                                                         |
; |                                                                            |
; | description: FF4 Ultimate: 32 KB save ram with a 2 KB extension per slot   |
; |                                                                            |
; | $70:0000-$1FFF the four slots ($1000-$17FF, as vanilla); $70:2000-$3FFF   |
; | each slot's extension; $70:4000-$47FF the live extension (EXT9), read and |
; | written in place. Save copies the live extension to the slot's, load the |
; | other way (cleared if the slot has none: +$7FE = $1BE4); a new game       |
; | clears it. Layout of the extension: docs/notes/sram9.md.                  |
; +----------------------------------------------------------------------------+

EXT9            = $704000
EXT9_SLOTS      = $702000
EXT9_SIG        = $07fe

.a8
.i16

; [ save: live extension -> slot ] ($45 = (slot - 1) * $800)

.proc SaveExt9
        php
        longa
        longi
        phb
        lda     #$1be4
        sta     f:EXT9+EXT9_SIG
        lda     $45
        clc
        adc     #.loword(EXT9_SLOTS)
        tay
        ldx     #.loword(EXT9)
        lda     #$07ff
        mvn     #^EXT9,#^EXT9
        plb
        plp
        rtl
.endproc

; [ game start (after the load menu): a loaded game gets its slot's
; extension ($17fb: loaded, $1a3c: the slot), a new game a clear one ]

.proc StartExt9
        php
        shorta
        longi
        jsl     Vm9Reset                ; (no scene runs: ex/vm9.asm)
        lda     $17fb
        beq     New
        lda     $1a3c
        beq     New
        dec
        asl3
        xba
        lda     #0
        longa
        sta     f:EXT9+$7f8             ; (scratch: the slot offset)
        plp
        jsl     LoadExt9
        jml     CidLoad9                ; (saved in Cid's trial: ex/cid9.asm)
New:    longa                           ; the scenes' memory too: 0, whatever a new save
        lda     #0                      ; memory holds
        tax
:       sta     f:$705000,x
        inx2
        cpx     #$1000
        bne     :-
        plp
        jmp     ClearExt9
.endproc

; [ the title's bestiary: slot a's extension (1-4) to the live one ]

.proc TitleExt9
        php
        longa
        longi
        and     #$00ff
        dec
        xba
        asl
        asl
        asl
        sta     f:EXT9+$7f8
        plp
        jmp     LoadExt9
.endproc
.export TitleExt9

; [ load: slot -> live extension ] (EXT9+$7f8 = (slot - 1) * $800)

.proc LoadExt9
        php
        longa
        longi
        phb
        lda     f:EXT9+$7f8
        clc
        adc     #.loword(EXT9_SLOTS)+EXT9_SIG
        tax
        lda     f:EXT9_SLOTS & $ff0000,x
        cmp     #$1be4
        bne     None
        txa
        sec
        sbc     #EXT9_SIG
        tax
        ldy     #.loword(EXT9)
        lda     #$07ff
        mvn     #^EXT9,#^EXT9
        plb
        plp
        rtl
None:   plb
        plp
        ; fall through: no extension in this slot
.endproc

; [ new game (or no extension): clear the live extension ]

.proc ClearExt9
        php
        longa
        longi
        lda     #0
        ldx     #0
:       sta     f:EXT9,x
        inx2
        cpx     #$0800
        bne     :-
        plp
        rtl
.endproc

.export SaveExt9, LoadExt9, ClearExt9, StartExt9

; ------------------------------------------------------------------------------

; Hall of Prayers party change (docs/p4_plan.md): EXT9 (KeptOfs9) holds a
; character's party record ($1000 format) while the Hall keeps it; byte 0
; is 0 when empty.

; Who comes back takes the place he had when he left, if it is free, else the first free one:
; Advance's rule (op 72, measured with nine orders of leaving and coming, 2026-12-30). The SNES
; took the first free one, so that Rosa and Rydia changed places in Kain's trial.
PLACE9          = EXT9+$790             ; 14: by the character's name, the place + 1 (0: never left)

; [ x = the PLACE9 index of character a ] (a8 i16; b = 0 after)
.proc Char9
        longa
        and     #$001f
        tax
        lda     #0
        shorta
        lda     f:Num,x
        tax
        rts
Num:    .byte   0,0,1,2,3,4,5,6,7,8,3,0,3,6,9,1     ; (as CharNameTbl, by the id itself)
        .byte   5,2,10,11,1,12,13,0,0,0,0,0,0,0,0,0
.endproc

; [ character a leaves record y ($0000, $0040 ..) ] (x, y kept)
.proc PlaceOut9
        phx
        phy
        jsr     Char9
        longa
        tya
        lsr6
        inc
        shorta
        sta     f:PLACE9,x
        lda     #0
        xba
        ply
        plx
        rts
.endproc

; [ character a comes: y = his record, carry clear: none is free ] (x kept)
.proc PlaceIn9
        phx
        jsr     Char9
        lda     f:PLACE9,x
        beq     First
        dec
        cmp     #5
        bcs     First
        longa
        and     #$00ff
        asl6
        tay
        lda     #0
        shorta
        lda     $1000,y
        beq     Free
First:  ldy     #0
Find:   lda     $1000,y
        beq     Free
        longa
        tya
        clc
        adc     #$0040
        tay
        lda     #0
        shorta
        cpy     #$0140
        bne     Find
        plx
        clc
        rts
Free:   plx
        sec
        rts
.endproc

; [ the same for the SNES's events $e8 and $e7 ] ($3d: the record)
.proc EvOut9
        php
        shorta
        ldy     $3d
        lda     $1000,y
        jsr     PlaceOut9
        plp
        rtl
.endproc
.proc EvIn9                             ; a: who
        jsr     PlaceIn9
        sty     $3d
        rtl
.endproc
.export EvOut9, EvIn9

; [ store character a: its party record -> EXT9, slot freed ] (special $F1)

.proc PartyStore9
        php
        shorta
        longi
        sta     $07
        ldy     #0
Find:   lda     $1000,y
        and     #$1f
        cmp     $07
        beq     Got
        longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Find
        bra     Done                    ; not in the party
Got:    lda     $07
        jsr     PlaceOut9
        lda     $07
        jsr     KeptOfs9
        lda     #$40
        sta     $07
:       lda     $1000,y
        sta     f:EXT9,x
        inx
        iny
        dec     $07
        bne     :-
        longa
        tya
        sec
        sbc     #$40
        tay
        shorta
        lda     #0
        sta     $1000,y                 ; the slot is free (as event $E8)
Done:   lda     #0
        xba
        plp
        rtl
.endproc

; [ event $E7 (add character): restore a record the Hall keeps ]

; x = the event buffer index of $E7 (its argument at $09d5 + x + 1). Carry
; set: done ($b3 moved on); clear: the vanilla $E7.

.proc PartyAdd9
        php
        shorta
        longi
        phx
        inx
        lda     $09d5,x                 ; character id
        sta     $07
        lda     f:TRIAL_ADD
        beq     Kept
        cmp     #2                      ; (special $A8: a full restore)
        bne     :+
        lda     #0
        sta     f:TRIAL_ADD
        jsr     Restore
        bra     Skip
:       lda     #0                      ; a trial's return (special $BA):
        sta     f:TRIAL_ADD             ; only one that left for the trial
        lda     $07
        jsr     TrialBit9
        and     f:TRIAL_OUT,x
        beq     Skip
        eor     f:TRIAL_OUT,x           ; (no longer out)
        sta     f:TRIAL_OUT,x
        jsr     Rec
        beq     Skip                    ; nothing kept
        bra     Free
Kept:   jsr     Rec
        beq     No                      ; not kept: the vanilla $E7
Free:   lda     $07
        jsr     PlaceIn9
        bcc     No                      ; no free slot
        lda     #$40
        sta     $07
:       lda     f:EXT9,x
        sta     $1000,y
        inx
        iny
        dec     $07
        bne     :-
        longa
        txa
        sec
        sbc     #$40
        tax
        shorta
        lda     #0
        sta     f:EXT9,x                ; no longer kept
        plx
        inx
        stx     $b3
        lda     #0
        xba
        plp
        sec
        rtl
No:     plx
        lda     #0
        xba
        plp
        clc
        rtl
Skip:   plx                             ; nothing to do: the command is done
        inx
        stx     $b3
        lda     #0
        xba
        plp
        sec
        rtl

; character $07 fully restored (GBA op 8B: HP and MP to the maximum, no
; status), in the party or kept
Restore:
        lda     $07
        jsr     FindChar9
        bcc     :+
        lda     $1009,y
        sta     $1007,y
        lda     $100a,y
        sta     $1008,y
        lda     $100d,y
        sta     $100b,y
        lda     $100e,y
        sta     $100c,y
        lda     #0
        sta     $1003,y
        sta     $1004,y
        lda     #1                      ; the party's sprites (as $e3/$e4)
        sta     $cc
        rts
:       jsr     Rec
        beq     :+
        lda     f:EXT9+9,x
        sta     f:EXT9+7,x
        lda     f:EXT9+10,x
        sta     f:EXT9+8,x
        lda     f:EXT9+13,x
        sta     f:EXT9+11,x
        lda     f:EXT9+14,x
        sta     f:EXT9+12,x
        lda     #0
        sta     f:EXT9+3,x
        sta     f:EXT9+4,x
:       rts

; x = EXT9 offset of character $07's record, z set: none kept
Rec:    lda     $07
        jmp     KeptOfs9
.endproc

; [ x = EXT9 offset of the kept record of character a, a its first byte, z set
;   if there is none ] (a8 i16; b = 0)

; 16 records of $40 bytes ($000-$3ff), but the Hall and the trials keep ids up
; to 20: until 2026-12-23 those of 16-20 were at $400-$53f, the bestiary's
; kills, so slain monsters counted as a kept Rosa when she came back in the
; Tower of Zot (test/v3/kept.py). They have the places of ids no one can keep
; any more by then (the first Cecil, Rydia the child...); and a record only
; counts with its own character's id in it.
.proc KeptOfs9
        pha
        lda     #0
        xba
        lda     1,s
        tax
        lda     f:Slot,x
        longa
        and     #$00ff
        asl6
        tax
        lda     #0
        shorta
        lda     f:EXT9,x
        and     #$1f
        cmp     1,s
        beq     :+
        pla
        lda     #0
        rts
:       pla
        lda     f:EXT9,x
        rts
Slot:   .byte   0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
        .byte   0,1,2,3,4,6,12,13
.endproc

; [ character a, kept out of the party, is well again ] (ex/vm9.asm, op 8B)
.proc RestoreKept9
        php
        shorta
        longi
        xba
        lda     #0
        xba
        jsr     KeptOfs9
        beq     :+
        longa
        lda     f:EXT9+9,x
        sta     f:EXT9+7,x
        lda     f:EXT9+$0d,x
        sta     f:EXT9+$0b,x
        lda     #0
        sta     f:EXT9+3,x
        sta     f:EXT9+5,x
:       plp
        rtl
.endproc
.export RestoreKept9

; [ everybody kept out of the party has a rest ] (field/event.asm EventCmd_e3) $06: the
;   status that stays: $80 a tent (1000 HP, 100 MP), 0 all is well
.a8
.i16
.proc RestKept9
        phx
        ldx     #0
Next:   lda     f:EXT9,x
        beq     Skip
        lda     f:EXT9+3,x
        and     $06
        sta     f:EXT9+3,x
        longa
        lda     $06
        and     #$00ff
        bne     Tent
        lda     f:EXT9+9,x
        sta     f:EXT9+7,x
        lda     f:EXT9+$0d,x
        sta     f:EXT9+$0b,x
        bra     Done
Tent:   lda     f:EXT9+3,x
        and     #$0080
        bne     Done
        lda     f:EXT9+7,x
        clc
        adc     #1000
        cmp     f:EXT9+9,x
        bcc     :+
        lda     f:EXT9+9,x
:       sta     f:EXT9+7,x
        lda     f:EXT9+$0b,x
        clc
        adc     #100
        cmp     f:EXT9+$0d,x
        bcc     :+
        lda     f:EXT9+$0d,x
:       sta     f:EXT9+$0b,x
Done:   shorta
Skip:   longa
        txa
        clc
        adc     #$40
        tax
        lda     #0                      ; (the high byte: field code's tax)
        shorta
        cpx     #$0400
        bne     Next
        plx
        rtl
.endproc
.export RestKept9

; [ who leaves the party for good is put away as he is ] (field/event.asm EventCmd_e8)
;   $3d: his record. Advance has one record for each, and who comes back is as he was; the
;   SNES forgets them (until 2026-12-29 they stood in the Hall as they first joined: Edward
;   on level 5). In his place of the store, with LEFT9 for his id, which only RosterSeed9
;   knows: what the story does with him goes as before.
LEFT9           = $1f
.a8
.i16
.proc LeftKeep9
        phx
        lda     $09d5,x
        cmp     #13                     ; Yang, the second time
        bne     :+
        lda     #7
:       cmp     #5
        beq     Keep
        cmp     #7
        beq     Keep
        cmp     #8
        beq     Keep
        cmp     #9
        beq     Keep
        cmp     #14
        bne     No
Keep:   longa
        and     #$00ff
        asl6
        tax
        lda     #0
        shorta
        lda     #$40
        sta     $07
        ldy     $3d
        lda     $1000,y
        and     #$e0
        ora     #LEFT9
        bra     :++
:       lda     $1000,y
:       sta     f:EXT9,x
        inx
        iny
        dec     $07
        bne     :--
No:     plx
        rtl
.endproc
.export LeftKeep9

; ------------------------------------------------------------------------------

; The Lunar Ruins' trials take members out of the party and put them back
; (GBA ops 74/72, tools/gba_script.py): out, the Hall's store, marked in
; TRIAL_OUT; back, special $BA then $E7 n (PartyAdd9), only if marked.

TRIAL_OUT       = EXT9+$6e4             ; 3: a bit per character id
TRIAL_ADD       = EXT9+$6e7             ; the next $E7 is a trial's return

; [ special $C0 + n: store character a, marked if it was in the party ]

.proc TrialStore9
        php
        shorta
        longi
        phx
        phy
        pha
        jsr     FindChar9               ; carry: in the party
        bcc     :+
        lda     1,s
        jsr     TrialBit9
        ora     f:TRIAL_OUT,x
        sta     f:TRIAL_OUT,x
:       pla
        ply
        plx
        plp
        jml     PartyStore9
.endproc

; [ special $A8: the next $E7 n fully restores character n (GBA op 8B) ]

.proc TrialRestore9
        lda     #2
        sta     f:TRIAL_ADD
        rtl
.endproc

; [ special $BA: the next $E7 is a trial's return ]

.proc TrialAdd9
        lda     #1
        sta     f:TRIAL_ADD
        rtl
.endproc

; [ character a -> x: its TRIAL_OUT byte, a: its bit ] (y changed)

.proc TrialBit9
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

; ------------------------------------------------------------------------------

; Palom and Porom's trial (GBA maps 398-412): L or R swaps the twins while
; the swap switch (GBA flag 0x95E, TWIN_SW from tools/gba_field.py) is set.
; The one in the party leaves (as special $C0+n), the other comes back
; (special $BA, $E7 n) where it was left, and the cell just left becomes the
; next destination. GBA: script 1031 calls native 0xF7 (0x03EC00); native
; 0xFB (specials $B7/$B8 here) sets the first destination.

TWIN_DEST       = EXT9+$6e8             ; 5: the other twin's map (low byte,
                                        ; half), x, y, facing
TWIN_PREV       = EXT9+$6ed             ; L/R as last seen
TWIN_TMP        = EXT9+$6ee
TWIN_EVT        = EXT9+$6f0             ; 12: the swap's event (built here)

; [ special $B7 + a: the other twin is at TwinPreset9 entry a (0/1) ]

.proc TwinDest9
        php
        shorta
        longi
        phx
        ldx     #0
        cmp     #0
        beq     :+
        ldx     #5
:       lda     f:TwinPreset9,x
        sta     f:TWIN_DEST
        lda     f:TwinPreset9+1,x
        sta     f:TWIN_DEST+1
        lda     f:TwinPreset9+2,x
        sta     f:TWIN_DEST+2
        lda     f:TwinPreset9+3,x
        sta     f:TWIN_DEST+3
        lda     f:TwinPreset9+4,x
        sta     f:TWIN_DEST+4
        plx
        plp
        rtl
.endproc

; [ L/R on the field (EntryTrig9, nothing pending) ] -> carry set: b:a the
; swap's event (EV9_TWIN_SWAP, built at TWIN_EVT)

.proc TwinCheck9
        php
        shorta
        longi
        phx
        phy
        lda     f:hSTDCNTRL1L           ; buttons now (the field's $02 has
        and     #JOY_L|JOY_R            ; no L)
        pha
        lda     f:TWIN_PREV
        eor     #$ff
        and     1,s                     ; newly pressed
        sta     f:TWIN_TMP
        pla
        sta     f:TWIN_PREV
        lda     f:TWIN_TMP
        beq     No1
        lda     f:$7e1280+TWIN_SW/8     ; the swap is on
        and     #1 << (TWIN_SW & 7)
        beq     No1
        lda     #8                      ; Palom in the party: Porom's turn
        jsr     FindChar9
        bcc     :+
        lda     #8
        ldx     #9
        bra     Build
No1:    brl     No
:       lda     #9
        jsr     FindChar9
        bcc     No1
        lda     #9
        ldx     #8
Build:  clc
        adc     #$c0
        sta     f:TWIN_EVT+1            ; FD $C0+n: leaves
        txa
        sta     f:TWIN_EVT+5            ; FD $BA, E7 n: comes back
        sta     f:$705004               ; (V_LOOK, ex/vm9.asm: who leads there, his class
                                        ; + 1, which is 8 or 9 again)
        lda     #$fd
        sta     f:TWIN_EVT
        sta     f:TWIN_EVT+2
        lda     #$ba
        sta     f:TWIN_EVT+3
        lda     #$e7
        sta     f:TWIN_EVT+4
        lda     #$fe                    ; FE map, x | facing << 6, y, half
        sta     f:TWIN_EVT+6
        lda     f:TWIN_DEST
        sta     f:TWIN_EVT+7
        lda     f:TWIN_DEST+4
        asl6
        ora     f:TWIN_DEST+2
        sta     f:TWIN_EVT+8
        lda     f:TWIN_DEST+3
        sta     f:TWIN_EVT+9
        lda     f:TWIN_DEST+1
        beq     :+
        lda     #$80
:       sta     f:TWIN_EVT+10
        lda     #$ff
        sta     f:TWIN_EVT+11
        lda     $1702                   ; here: the next destination
        sta     f:TWIN_DEST
        lda     $1701
        sta     f:TWIN_DEST+1
        lda     $1706
        sta     f:TWIN_DEST+2
        lda     $1707
        sta     f:TWIN_DEST+3
        lda     $1705
        sta     f:TWIN_DEST+4
        ply
        plx
        plp
        longa
        lda     #EV9_TWIN_SWAP
        shorta
        sec
        rtl
No:     ply
        plx
        plp
        clc
        rtl
.endproc

.export PartyStore9, PartyAdd9, TrialStore9, TrialAdd9, TrialRestore9, TwinDest9, TwinCheck9

; ------------------------------------------------------------------------------

; Hall of Prayers roster (menu/roster9.asm): the characters the party change
; offers, by menu row. RosterNew9: CharProp entry for those not in the party
; at the start (built as vanilla $E7 builds them), $FF for the others.

.import CharProp: far, CharInitEquip: far, UpdateEquip_ext

RosterId9:      .byte   20, 16, 17, 18, 14, 7, 5, 8, 9
RosterNew9:     .byte   $ff, $ff, $ff, $ff, 10, 6, 4, 7, 8
; CharProp byte k -> record offset (LoadCharProp)
RosterDst9:     .byte   $00,$01,$02,$03,$04,$05,$06,$07,$08,$09,$0a,$0b,$0c,$0d
                .byte   $0e,$0f,$10,$11,$12,$13,$2d,$2e,$2f,$37,$38,$39,$3a,$3b
                .byte   $3c,$3d,$3e,$3f

R9_K            = EXT9+$7e0             ; scratch (free part of the extension)
R9_SRC          = EXT9+$7e2             ; 2: CharProp offset
R9_DST          = EXT9+$7e4             ; 2: record offset in EXT9
R9_ID           = EXT9+$7e6
R9_ENT          = EXT9+$7e7

; [ party slot offset of character a ] -> y; carry clear: not in the party

.proc FindChar9
        sta     f:R9_ID
        ldy     #0
Find:   lda     $1000,y
        and     #$1f
        cmp     f:R9_ID
        beq     Got
        longa
        tya
        clc
        adc     #$40
        tay
        shorta
        cpy     #$0140
        bne     Find
        clc
        rts
Got:    sec
        rts
.endproc

; [ menu start: roster characters never kept get a record (CharProp) ]

.proc RosterSeed9
        php
        shorta
        longi
        ldx     #0
Row:    phx
        lda     f:RosterNew9,x
        cmp     #$ff
        beq     Next
        sta     f:R9_ENT
        lda     f:RosterId9,x
        jsr     FindChar9
        bcs     Next                    ; in the party
        lda     f:R9_ID
        jsr     KeptOfs9
        bne     Next                    ; kept already
        lda     f:EXT9,x                ; as he was when he left (LeftKeep9)
        and     #$1f
        cmp     #LEFT9
        bne     :+
        lda     f:EXT9,x
        and     #$e0
        ora     f:R9_ID
        sta     f:EXT9,x
        bra     Next
:       longa
        txa
        sta     f:R9_DST
        shorta
        jsr     Build
Next:   plx
        inx
        cpx     #9
        bne     Row
        lda     #0
        xba
        plp
        rtl

; the record at R9_DST from CharProp entry R9_ENT and CharInitEquip (id - 1)
Build:  ldx     #0                      ; clear it
        longa
        lda     f:R9_DST
        tax
        lda     #0
        ldy     #32
:       sta     f:EXT9,x
        inx2
        dey
        bne     :-
        lda     f:R9_ENT
        and     #$00ff
        asl5
        sta     f:R9_SRC
        lda     #0
        sta     f:R9_K
        shorta
Byte:   longa
        lda     f:R9_K
        clc
        adc     f:R9_SRC
        tax
        shorta
        lda     f:CharProp,x
        pha
        longa
        lda     f:R9_K
        tax
        shorta
        lda     f:RosterDst9,x
        longa
        and     #$00ff
        clc
        adc     f:R9_DST
        tax
        shorta
        pla
        sta     f:EXT9,x
        lda     f:R9_K
        inc
        sta     f:R9_K
        cmp     #32
        bne     Byte
        lda     #0                      ; equipment: (id - 1) * 7
        xba
        lda     f:R9_ID
        dec
        sta     f:R9_K
        asl3
        sec
        sbc     f:R9_K
        longa
        and     #$00ff
        sta     f:R9_SRC
        lda     f:R9_DST
        clc
        adc     #$30
        sta     f:R9_DST
        shorta
        ldy     #7
Eq:     longa
        lda     f:R9_SRC
        tax
        inc
        sta     f:R9_SRC
        shorta
        lda     f:CharInitEquip,x
        pha
        longa
        lda     f:R9_DST
        tax
        inc
        sta     f:R9_DST
        shorta
        pla
        sta     f:EXT9,x
        dey
        bne     Eq
        rts
.endproc

; the menu "Replace who?" (menu/roster9.asm). SW_NEW: $1140, the sixth place,
; holds the one who waits; what was there meanwhile in SW_KEEP
SW_NEW          = $1140
SW_KEEP         = $7fcd40               ; 64 (the battle's scenes', ex/pose9.asm)

; [ who was spoken to (variable $2D of the Hall's script: Advance's number) takes
;   the sixth place ] -> carry: he waits
.proc SwapOpen9
        php
        shorta
        longi
        lda     #0
        xba
        lda     f:$7050da               ; ex/vm9.asm V_VAR + 2 * $2d
        cmp     #14
        bcs     None
        tax
        lda     f:Who,x
        beq     None
        jsr     KeptOfs9
        beq     None
        ldy     #0
:       lda     SW_NEW,y
        phx
        tyx
        sta     f:SW_KEEP,x
        plx
        lda     f:EXT9,x
        sta     SW_NEW,y
        inx
        iny
        cpy     #64
        bne     :-
        lda     #0
        xba
        plp
        sec
        rtl
None:   lda     #0
        xba
        plp
        clc
        rtl
Who:    .byte   0,20,16,17,14,0,5,7,8,9,18,0,0,17       ; Advance's number -> id
.endproc

; [ he and the member in slot a change places ]
.proc SwapWith9
        php
        shorta
        longi
        pha
        longa
        and     #$00ff
        asl6
        tax
        shorta
        ldy     #0
:       lda     $1000,x
        pha
        lda     SW_NEW,y
        sta     $1000,x
        pla
        sta     SW_NEW,y
        inx
        iny
        cpy     #64
        bne     :-
        lda     #0
        xba
        pla
        jsl     UpdateEquip_ext         ; the stats from the equipment
        lda     #0
        xba
        plp
        rtl
.endproc

; [ the menu closes: who waits now is kept, nobody in the party is ]
.proc SwapClose9
        php
        shorta
        longi
        ldy     #0                      ; the party's: no longer kept
L:      lda     $1000,y
        and     #$1f
        beq     :+
        jsr     KeptOfs9
        beq     :+
        lda     #0
        sta     f:EXT9,x
        jsl     AchRoster9              ; ("New Faces": a friend called back)
:       longa
        tya
        clc
        adc     #$0040
        tay
        shorta
        cpy     #$0140
        bne     L
        lda     SW_NEW
        and     #$1f
        beq     Back
        jsr     KeptOfs9
        ldy     #0
:       lda     SW_NEW,y
        sta     f:EXT9,x
        inx
        iny
        cpy     #64
        bne     :-
Back:   ldx     #63
:       lda     f:SW_KEEP,x
        sta     SW_NEW,x
        dex
        bpl     :-
        lda     #0
        xba
        plp
        rtl
.endproc

.export SwapOpen9, SwapWith9, SwapClose9, RosterSeed9
