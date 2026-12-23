; +----------------------------------------------------------------------------+
; |                                                                            |
; |                          FINAL FANTASY IV ULTIMATE                         |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/dash9.asm                                                         |
; |                                                                            |
; | description: dash in towns and dungeons (Auto-Dash, as FF5 / FF6 Ultimate) |
; +----------------------------------------------------------------------------+

; As FF5 Ultimate and FF6 (user 2026-12-19: "renamed auto dash and work
; exactly like ff5 ult and ff6"), in place of Advance's B Button Dash (GBA
; 2745, 2782-2784: ON always dashes and B changes nothing):
;   Auto-Dash OFF (a new game's default): walk faster while B is held;
;   Auto-Dash ON: always walk faster; holding B walks.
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

DASH9_CFG       = EXT9+$70e             ; bit 0: Auto-Dash on (0: off)
DASH9_ACT       = EXT9+$70f             ; 1 while $ac is the dash's

; [ the party is on a tile with player control (sub-map) ]
; field: d = $0600, db = 0

.proc Dash9
        jsl     AchStep9                ; the achievements (ex/achieve9.asm; here,
        pha                             ; as bank $00 is full)
        php
        shorta
        lda     $b1
        bne     Off                     ; an event
        lda     $1704
        bne     Off                     ; a vehicle
        lda     f:DASH9_CFG
        lsr                             ; c: Auto-Dash
        lda     $03
        and     #JOY_B                  ; (and keeps c)
        bcc     NoAuto
        bne     Off                     ; Auto-Dash on: B held walks
        bra     Want
NoAuto: beq     Off                     ; off: only while B is held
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

; [ the party's step frame ] (DrawPlayerSub, in place of lda $7b / and #8;
; field d = $0600) -> a = 8 or 0: a new step every 8 frames walking (half
; a tile), every 4 dashing (half a tile at the dash's 8 frames a tile;
; Advance: every 3-4 frames, its dash being 7 frames a tile). Not for an
; event's speed (command $D7: as the SNES).

.a8
.proc DashStep9
        lda     f:DASH9_ACT
        beq     Walk
        lda     $7b
        asl
        and     #$08
        rtl
Walk:   lda     $7b
        and     #$08
        rtl
.endproc

.export Dash9, DashOff9, DashStep9, DASH9_CFG
