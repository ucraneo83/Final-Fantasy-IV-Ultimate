; FF4 Ultimate: where one stands after leaving a room
; (Land9, from Advance's exits: tools/gba_field.py landings)

.segment "ex_portail"

.export LandRec9, LandPush9

; [ leaving a room: the square one comes out on, as on Advance (Land9) ]

; LandRec9: an exit record's (y in the record; x = the record, kept);
; LandPush9: a door's, for the way back (x = the map stack's place, + 3).
; a8, i16; the map $1701/$1702, x $1706, y $1707

.a8
.i16
.proc LandRec9
        lda     f:TRIG_RAM+4,x
        sta     $1707
        phx
        jsr     LandAt9
        bcc     :+
        lda     f:Land9+4,x
        sta     $1706
        lda     f:Land9+5,x
        sta     $1707
:       plx
        rtl
.endproc

.proc LandPush9
        lda     $1707
        sta     $1730,x
        lda     $1700
        cmp     #3
        bne     Done                    ; (a world)
        phx
        jsr     LandAt9
        bcc     No
        lda     f:Land9+5,x
        xba                             ; (y in b)
        lda     f:Land9+4,x
        sec
        sbc     $1706
        plx
        phx
        clc                             ; (x beside the facing, bits 6-7)
        adc     $172f,x
        sta     $172f,x
        xba
        sta     $1730,x
        lda     #0
        xba                             ; (b = 0 for the caller)
No:     plx
Done:   inx3
        rtl
.endproc

; [ x = this place's entry in Land9 (carry set), or none (clear) ]

.proc LandAt9
        ldx     #0
Next:   cpx     #.loword(Land9End - Land9)
        bcs     None
        lda     f:Land9,x
        cmp     $1702
        bne     Skip
        lda     f:Land9+1,x
        cmp     $1701
        bne     Skip
        lda     f:Land9+2,x
        cmp     $1706
        bne     Skip
        lda     f:Land9+3,x
        cmp     $1707
        bne     Skip
        sec
        rts
Skip:   inx6
        bra     Next
None:   clc
        rts
.endproc
