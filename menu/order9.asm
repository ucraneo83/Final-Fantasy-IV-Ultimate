; +----------------------------------------------------------------------------+
; | file: menu/order9.asm                                                      |
; |                                                                            |
; | description: FF4 Ultimate W3 L6: the waiting hands of Advance's main menu  |
; |                                                                            |
; | While a character is chosen (Magic, Equipment, Status, Order) the hand at  |
; | the command keeps blinking, 2 frames on, 2 off; in Order the first pick's  |
; | hand blinks with it. They go on while the two characters change places,    |
; | behind the characters. docs/w3_extras_menus_plan.md L6.                    |
; +----------------------------------------------------------------------------+

.pushseg
.segment "ex_menu2"

W9_ON           = $7fae68               ; 1: the command hand's y (0: none)
W9_T            = $7fae69               ; 1: frame counter (bit 1: shown)
W9_PICK         = $7fae6a               ; 1: Order's first pick: y (0: none)
W9_SLOT         = $7fae6b               ; 1: and its cursor position ($e7)
W9_BACK         = $7fae6c               ; 1: the characters walk (the pick's and
                                        ;    the cursor's hands behind them)
W9_CMD          = $000304               ; sprites (0-15: 32x32): the command's,
W9_HAND1        = $000300               ; the cursor (DrawCursor1),
W9_HAND2        = $000310               ; the first pick (DrawCursor2)
W9_BHAND1       = $000490               ; 100, 101: after the characters' ones,
W9_BHAND2       = $000494               ; made 32x32 for the walk
W9_BSIZE        = $000519               ; (their byte of the high table)

; [ a command starts: a = command (0-8) ]

.a8
.i16
W9Start:
        pha
        lda     #0
        sta     f:W9_T
        sta     f:W9_PICK
        sta     f:W9_BACK
        sta     f:W9_ON
        pla
        beq     :+                      ; Items: a screen of its own
        cmp     #5
        bcs     :+                      ; Row, Config, Achievements, Save: no character
        asl4
        adc     #$08
        sta     f:W9_ON
:       rtl

; [ a command ended ]

W9End:
        lda     #0
        sta     f:W9_ON
        sta     f:W9_PICK
W9Hide:
        lda     #$e0                    ; (32x32: $f0 would wrap to the top)
        sta     f:W9_CMD+1
        rtl

; [ once a frame, before the sprites are sent (x, y kept) ]

W9Blink:
        lda     f:W9_T
        inc
        sta     f:W9_T
        lda     f:W9_ON
        beq     @pick
        jsr     @y
        sta     f:W9_CMD+1
        lda     #$a8                    ; (MainMenuMain's x)
        sta     f:W9_CMD
        lda     #$0a
        sta     f:W9_CMD+2
        lda     $3f
        sta     f:W9_CMD+3
@pick:  lda     f:W9_PICK
        beq     @x
        jsr     @y
        xba
        lda     f:W9_BACK
        bne     @b
        xba
        sta     f:W9_HAND2+1
        lda     #$04
        sta     f:W9_HAND2
        lda     #$0a
        sta     f:W9_HAND2+2
        lda     $3f
        sta     f:W9_HAND2+3
        rtl
@b:     xba
        sta     f:W9_BHAND2+1
@x:     rtl
@y:     pha                             ; a = y, or off the screen
        lda     f:W9_T
        and     #$02
        bne     :+
        pla
        lda     #$e0                    ; (32x32: $f0 would wrap to the top)
        rts
:       pla
        rts

; [ the characters start to walk: the two hands behind them ]

W9Behind:
        lda     #1
        sta     f:W9_BACK
        longa
        lda     f:W9_HAND1
        sta     f:W9_BHAND1
        lda     f:W9_HAND1+2
        sta     f:W9_BHAND1+2
        lda     f:W9_HAND2
        sta     f:W9_BHAND2
        lda     f:W9_HAND2+2
        sta     f:W9_BHAND2+2
        shorta
        lda     f:W9_BSIZE
        ora     #$0a                    ; both 32x32
        sta     f:W9_BSIZE
        lda     #$e0                    ; (32x32: $f0 would wrap to the top)
        sta     f:W9_HAND1+1
        sta     f:W9_HAND2+1
        rtl

; [ they arrived: no hand but the command's ]

W9Front:
        lda     #0
        sta     f:W9_BACK
        sta     f:W9_PICK
        lda     #$e0                    ; (32x32: $f0 would wrap to the top)
        sta     f:W9_BHAND1+1
        sta     f:W9_BHAND2+1
        lda     f:W9_BSIZE
        and     #<~$0a
        sta     f:W9_BSIZE
        rtl

.popseg
