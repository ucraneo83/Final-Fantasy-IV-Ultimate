; +----------------------------------------------------------------------------+
; | file: ex/bestiary9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate W3: Advance's bestiary, the kills it counts      |
; |                                                                            |
; | Advance counts each monster slain, 16 bits per monster (GBA monster ids   |
; | 0-282: the SNES ids 0-223, then $100-$13A as 224-282). The counts live in |
; | the save ram extension (docs/notes/sram9.md): ids 0-255 at EXT9+$400,     |
; | 256-282 at EXT9+$710; at most 9999. docs/bestiary_plan.md.                |
; +----------------------------------------------------------------------------+

KILL9_LO        = EXT9+$400             ; ids 0-255: 2 bytes each
KILL9_HI        = EXT9+$710             ; ids 256-282
KILL9_MAX       = 9999

; [ one more kill of the monster of type slot x (WinUpdate: once per
;   monster slain) ] (battle: a8 i16, any db)

.a8
.i16
.proc KillCount9
        php
        phx
        longa
        lda     #0
        shorta
        lda     f:TYPE_HI,x             ; bit 8 of the id
        xba
        lda     a:$358b,x               ; (battle: db 0? the low id)
        longa
        cmp     #$0100
        bcc     :+
        sec
        sbc     #$0100 - 224            ; $100-$13A -> 224-282
:       cmp     #283
        bcs     Done
        asl
        tax
        cpx     #256 * 2
        bcs     Hi
        lda     f:KILL9_LO,x
        cmp     #KILL9_MAX
        bcs     Done
        inc
        sta     f:KILL9_LO,x
        bra     Done
Hi:     lda     f:KILL9_HI - 256 * 2,x
        cmp     #KILL9_MAX
        bcs     Done
        inc
        sta     f:KILL9_HI - 256 * 2,x
Done:   plx
        plp
        rtl
.endproc

.export KillCount9

; [ the kills of bestiary entry a (0-252) ] (a16 in and out; any db)

.a16
.i16
.proc Best9Kills
        php
        longai
        phx
        asl
        tax
        lda     f:Best9Mon,x            ; the SNES id
        cmp     #$0100
        bcc     :+
        sec
        sbc     #$0100 - 224
:       asl
        tax
        cpx     #256 * 2
        bcs     Hi
        lda     f:KILL9_LO,x
        bra     Done
Hi:     lda     f:KILL9_HI - 256 * 2,x
Done:   plx
        plp
        rtl
.endproc

; [ "Monsters slain": the entries with a kill, in percent (rounded down) ]
; -> a16

.a16
.i16
.proc Best9Percent
        php
        longai
        phx
        phy
        ldy     #0                      ; entries slain
        ldx     #0
@e:     txa
        jsl     Best9Kills
        cmp     #0                      ; (plp gave back the caller's flags)
        beq     :+
        iny
:       inx
        cpx     #BEST9_COUNT
        bne     @e
        tya                             ; * 100 / BEST9_COUNT
        sta     f:B9_TMP
        asl
        asl
        clc
        adc     f:B9_TMP                ; * 5
        sta     f:B9_TMP
        asl
        asl
        clc
        adc     f:B9_TMP                ; * 25
        asl
        asl                             ; * 100
        ldx     #0
@d:     cmp     #BEST9_COUNT
        bcc     :+
        sec
        sbc     #BEST9_COUNT
        inx
        bra     @d
:       txa
        ply
        plx
        plp
        rtl
.endproc

; [ the name of bestiary entry a ] -> B9_PTR (3 bytes): its LongMonsterName
; string (a16 in; any db)

.a16
.i16
.proc Best9Name
        php
        longai
        phx
        asl
        tax
        lda     f:Best9Mon,x
        sta     f:B9_TMP
        asl
        clc
        adc     f:B9_TMP                ; * 3
        tax
        lda     f:LongMonsterName,x
        sta     f:B9_PTR
        lda     f:LongMonsterName+1,x
        sta     f:B9_PTR+1
        plx
        plp
        rtl
.endproc

B9_TMP          = $7e1b9e               ; 2: scratch (the menu's free part)
B9_PTR          = $7e1b9b               ; 3: Best9Name's result

.export Best9Kills, Best9Percent, Best9Name

.include "../build/u/bestiary9.asm"     ; the entries (tools/gba_bestiary.py)

; the pictures (tools/gba_bestiary_pic.py): segments ex_bpic0-22, banks $89-$9f
.export B9PicEntry, B9PicBg, B9PicZero, B9PicEmptyMap
.include "../build/u/bestiary_pic9.asm"
