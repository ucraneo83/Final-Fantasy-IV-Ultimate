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

; [ an event starts ] (field/event.asm): the way back ($172c, 3 bytes a floor from $172e:
; what Teleport and the ways out go by) and the map it starts on
WAY9_OFS        = $7f9c74               ; $172c then
WAY9_MAP        = $7f9c75               ; $1702
WAY9_HALF       = $7f9c76               ; $1701; $ff: a world map
WAY9_CUT        = $7f9c77               ; floors the last clean-up took off,
WAY9_CMAP       = $7f9c7e               ; .. on this map ($1702),
WAY9_COFS       = $7f9c7f               ; .. and what was left ($172c)

.a8
.proc EvtBegin9
        jsl     DashOff9                ; advance: events move at their own speed
        pha
        php
        shorta
        lda     f:$00172c
        sta     f:WAY9_OFS
        lda     f:$001702
        sta     f:WAY9_MAP
        jsr     Half9
        sta     f:WAY9_HALF
        plp
        pla
        rtl
.endproc

.proc Half9                             ; -> a: which half of the maps, $ff: a world
        lda     f:$001700
        cmp     #3
        beq     :+
        lda     #$ff
        rts
:       lda     f:$001701
        and     #1
        rts
.endproc

; [ and ends ]: on the map where it began, the way back is as it was. Every map a scene
; shows is put on it; most scenes take them off again (special $1d), the one with Golbez
; in the dwarves' castle did not: Teleport led to the Crystal he had just taken, back in
; its place, and past the whole Sealed Cave. a and the flags are lost
.proc EvtEnd9
        jsr     Half9
        cmp     #$ff
        beq     Done
        cmp     f:WAY9_HALF
        bne     Done
        lda     f:$001702
        cmp     f:WAY9_MAP
        bne     Done
        lda     f:WAY9_OFS
        cmp     f:$00172c
        bcs     Done                    ; (no longer than it was)
        sta     f:WAY9_COFS
        lda     f:$001702
        sta     f:WAY9_CMAP
        lda     #0
        sta     f:WAY9_CUT
:       lda     f:$00172c               ; one by one
        sec
        sbc     #3
        sta     f:$00172c
        lda     f:WAY9_CUT
        inc
        sta     f:WAY9_CUT
        lda     f:WAY9_COFS
        cmp     f:$00172c
        bcc     :-
        sta     f:$00172c
Done:   rtl
.endproc

; [ special $1d: a floor is taken off ]. Two scenes do it for the one before them (the Dark
; Elf's): what EvtEnd9 has already taken off is not taken off again
.proc WayPop9
        lda     f:WAY9_OFS
        cmp     f:$00172c
        bcc     Pop                     ; (this scene's own)
        lda     f:WAY9_CUT
        beq     Pop
        lda     f:$001702
        cmp     f:WAY9_CMAP
        bne     Pop
        lda     f:$00172c
        cmp     f:WAY9_COFS
        bne     Pop
        lda     f:WAY9_CUT
        dec
        sta     f:WAY9_CUT
        rtl
Pop:    lda     f:$00172c
        sec
        sbc     #3
        sta     f:$00172c
        rtl
.endproc

; [ the way back is full ] (64 floors: PushMapStack) -> x = $172c. The SNES began again at
; 0, and the next way out led to a place made of whatever lies before the list. Here the
; second floor is forgotten; the first, the world outside, stays
.a8
.i16
.proc WayFull9
        php
        phb
        longa
        pha
        phy
        ldx     #$1734
        ldy     #$1731
        lda     #$00bd-4                ; $1734-$17ed, one floor down
        mvn     #$7e,#$7e
        ply
        pla
        plb
        plp
        ldx     #$00bd
        rtl
.endproc

.export EvtBegin9, EvtEnd9, WayPop9, WayFull9, Dash9, DashOff9, DashStep9, DASH9_CFG
