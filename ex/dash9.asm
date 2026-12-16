; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/dash9.asm                                                         |
; |                                                                            |
; | description: dash in towns and dungeons (Advance's B Button Dash)          |
; +----------------------------------------------------------------------------+

; FF4 Advance (GBA script 2745, 2782-2784, Config "B Button Dsh."):
;   ON  (a new game's default): walk faster in towns and dungeons without
;       pressing B; B changes nothing;
;   OFF: walk faster while B is held.
; Not on the world map (Advance has a world map dash only in its debug menu)
; and not while an event moves the party.
;
; Speed: Advance moves a dashing party 16 pixels in 7 frames (steps 3,2,3,2,
; 3,2,1; measured from a new game in Baron Castle). The SNES finds the end
; of a tile with $7b & TriggerRateTbl (a power of two), so the dash uses the
; SNES's own speed 1 (2 pixels a frame, 8 frames a tile: the speed event
; command $D7 sets), one frame per tile slower than Advance.
;
; The dash sets the party's speed ($ac) only when the party stands on a
; tile with player control (CheckTriggerSub) and $ac is 0, and puts 0 back
; when it is no longer wanted; $7b restarts at each change so the tile
; timing stays aligned. Before an event runs the dash's speed is taken back
; (DashOff9), so scripted moves and event command $D7 work as on the SNES.

DASH9_CFG       = EXT9+$70e             ; bit 0: B Button Dash OFF (0: ON)
DASH9_ACT       = EXT9+$70f             ; 1 while $ac is the dash's

; [ the party is on a tile with player control (sub-map) ]
; field: d = $0600, db = 0

.proc Dash9
        pha
        php
        shorta
        lda     $b1
        bne     Off                     ; an event
        lda     $1704
        bne     Off                     ; a vehicle
        lda     f:DASH9_CFG
        lsr
        bcc     Want                    ; ON: always
        lda     $03
        and     #JOY_B
        beq     Off                     ; OFF: only while B is held
Want:   lda     $ac
        bne     Done                    ; the dash's, or an event's speed
        lda     #1
        sta     $ac
        sta     f:DASH9_ACT
        stz     $7b
        bra     Done
Off:    jsr     DashTake9
Done:   plp
        pla
        rtl
.endproc

; [ take the dash's speed back ] (before every event: ExecEvent)

.proc DashOff9
        pha
        php
        shorta
        jsr     DashTake9
        plp
        pla
        rtl
.endproc

; a8
.proc DashTake9
        lda     f:DASH9_ACT
        beq     Done
        lda     #0
        sta     f:DASH9_ACT
        lda     $ac
        cmp     #1
        bne     Done                    ; not the dash's any more
        stz     $ac
        stz     $7b
Done:   rts
.endproc

.export Dash9, DashOff9
