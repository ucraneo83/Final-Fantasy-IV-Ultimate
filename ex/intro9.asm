; +----------------------------------------------------------------------------+
; | file: ex/intro9.asm                                                        |
; |                                                                            |
; | description: Advance's opening film (tools/gba_intro.py)                   |
; |                                                                            |
; | "Square Enix presents", then text over a sea of clouds and scenes on the   |
; | game's maps, by turns: at power-on (the PSP's opening instead, if its      |
; | movie file is there) and each time the title is left alone for half a      |
; | minute. Any button ends it. The lists say what is where at which frame;    |
; | the clock runs in the NMI, so a part whose graphics take a few frames to   |
; | send starts late and catches up, and the song keeps in step.               |
; +----------------------------------------------------------------------------+

I9              = $7f6000               ; the field's map buffer (filled anew by
                                        ; every map): 0 again at the end
I9_SIZE         = $0720
I9_DP           = I9                    ; 16: the caller's dp $00-$0f
I9_NMI          = I9+$10                ; 4: the caller's NMI
I9_TICKS        = I9+$14                ; 2: frames since the film began (NMI)
I9_CLOCK        = I9+$16                ; 2: .. shown
I9_FRAME        = I9+$18                ; 2: in this part
I9_PART         = I9+$1a                ; 2
I9_BANK         = I9+$1c                ; the part's lists
I9_KEYS         = I9+$1e                ; 2: the buttons the frame before
I9_SND          = I9+$20                ; 2: the next sound
I9_LIGHT        = I9+$22
I9_FULLON       = I9+$23                ; 1: colours to send, all of them
I9_FULL         = I9+$24                ; 3: .. from there (kept)
I9_TEXTON       = I9+$27                ; 1: the text's row
I9_TEXT         = I9+$28                ; 2
I9_HAZEON       = I9+$2a                ; 1: the plane's haze: its tables
I9_HAZE         = I9+$2b                ; 3
I9_HEAD         = I9+$30                ; the part's head (Intro9_n)
I9_PAGE         = I9_HEAD               ; 1: a page, 0: a scene
I9_LEN          = I9_HEAD+1             ; 2: frames
I9_AT           = I9_HEAD+3             ; 8: the cameras' first places
I9_PDMA         = I9_HEAD+11            ; 2 each: the lists
I9_PFADE        = I9_HEAD+13
I9_PTRK         = I9_HEAD+15
I9_PCAM         = I9_HEAD+17            ; x 2
I9_PPIC         = I9_HEAD+21
I9_PANM         = I9_HEAD+23
I9_CAM          = I9+$50                ; 2 x 10: x, y, frames left, dx, dy, -, list
I9_ANM          = I9+$70                ; 3 x 8: its list, frames left, picture, 1: send
I9_NTRK         = I9+$8a                ; 2: the tracks' end in I9_TRK
I9_FEED         = I9+$8c                ; 2: the next sample to send (Intro9Feed)
I9_FLEFT        = I9+$8e                ; 2: .. threes of bytes left of this one
I9_FSRC         = I9+$9a                ; 2: .. where they are
I9_PLANE        = I9+$9c                ; 4: a page's plane is up: its colours at the
                                        ;   horizon (0: none)
I9_X            = I9+$90                ; 2 each: drawing
I9_Y            = I9+$92
I9_PX           = I9+$94
I9_ATT          = I9+$96
I9_MASK         = I9+$98
I9_TRK          = I9+$0100              ; 32 x 18: frames left, picture ($ff: not
TRK_SIZE        = 18                    ;   there), x (24 bits), y (24), their steps
                                        ;   (16 each), list, start and camera, attributes
I9_OAM          = I9+$0380              ; 544
I9_HOFS         = I9+$05b0              ; 12: HDMA: scroll above and below the horizon

I9_FADE_OUT     = 16                    ; frames, after a button

.import JmpNMI: absolute

.pushseg
.segment "ex_intro"
.a8
.i16

; [ the opening film; db, dp and the flags are kept; the screen is off after it ]

Intro9:
        php
        phb
        phd
        rep     #$10
        shorta
        sei
        lda     #$80
        sta     f:hINIDISP
        lda     #0
        sta     f:hNMITIMEN
        sta     f:hHDMAEN
        sta     f:hMDMAEN
        pha
        plb
        lda     #1                      ; its song
        sta     $1e00
        lda     #INTRO9_SONG
        sta     $1e01
        jsl     ExecSound_ext
        lda     #^I9
        pha
        plb
        ldx     #I9_SIZE - 2
        longa
:       stz     .loword(I9),x
        dex2
        bpl     :-
        ldx     #14
:       lda     $00,x
        sta     .loword(I9_DP),x
        dex2
        bpl     :-
        lda     f:JmpNMI                ; the clock
        sta     .loword(I9_NMI)
        lda     f:JmpNMI+2
        sta     .loword(I9_NMI)+2
        lda     #$5c | <Intro9Nmi << 8
        sta     f:JmpNMI
        lda     #>Intro9Nmi | ^Intro9Nmi << 8
        sta     f:JmpNMI+2
        lda     #$ffff                  ; (a button held since before counts once
        sta     .loword(I9_KEYS)        ; it was let go)
        lda     #.loword(Intro9Snd)
        sta     .loword(I9_SND)
        shorta
        jsr     I9Setup
        lda     f:hRDNMI
        lda     #$81
        sta     f:hNMITIMEN
@part:  jsr     I9Load
@frame: jsr     I9Step                  ; the frames that went by
        ldx     .loword(I9_FRAME)
        cpx     .loword(I9_LEN)
        bcs     @next
        jsr     I9Draw
        jsr     I9Wait
        jsr     I9Send
        jsr     I9Feed
        jsr     I9Keys
        beq     @frame
        jsr     I9Out                   ; a button
        bra     @end
@next:  lda     .loword(I9_PART)
        inc
        sta     .loword(I9_PART)
        cmp     #INTRO9_PARTS
        bne     @part
        jsr     I9Out
@end:   lda     #$80
        sta     f:hINIDISP
        lda     #0                      ; (an engine)
        jsr     I9Sfx
        lda     #0
        sta     f:hNMITIMEN
        sta     f:hHDMAEN
        longa
        lda     .loword(I9_NMI)
        sta     f:JmpNMI
        lda     .loword(I9_NMI)+2
        sta     f:JmpNMI+2
        ldx     #14
:       lda     .loword(I9_DP),x
        sta     $00,x
        dex2
        bpl     :-
        ldx     #I9_SIZE - 2
:       stz     .loword(I9),x
        dex2
        bpl     :-
        shorta
        lda     #0
        xba
        lda     #0
        pld
        plb
        plp
        rtl

Intro9Nmi:
        longa
        pha
        lda     f:I9_TICKS
        inc
        sta     f:I9_TICKS
        lda     f:hRDNMI
        lda     f:I9_PLANE+2
        beq     @out
        sta     f:$004304               ; the plane's colours as at the horizon, in every
        lda     #32                     ; frame, late ones too (HDMA brought them down to
        sta     f:$004305               ; the last line's); only I9Send and I9Load have
        lda     f:I9_PLANE              ; channel 0 besides: after this, or no plane
        sta     f:$004302
        lda     #$2200
        sta     f:$004300
        shorta
        lda     #112
        sta     f:hCGADD
        lda     #$01
        sta     f:hMDMAEN
        longa
@out:   pla
        rti
        .a8

; [ what stays through the film ]

I9Setup:
        phb
        lda     #0
        pha
        plb
        lda     #$03                    ; sprites at $6000, 8 and 16 pixels
        sta     hOBJSEL
        stz     hMOSAIC
        stz     hM7SEL
        ldx     #0
:       stz     hW12SEL,x               ; no windows, no colour math
        inx
        cpx     #$0f
        bne     :-
        stz     hSETINI
        lda     #$e0
        sta     hCOLDATA
        lda     #$13
        sta     hTM
        stz     hM7B
        stz     hM7B
        stz     hM7C
        stz     hM7C
        lda     #120                    ; Advance's middle
        sta     hM7X
        stz     hM7X
        stz     hBG2HOFS
        stz     hBG2HOFS
        ldx     #0                      ; HDMA 3-6: the mode, the plane's two
:       lda     f:@hdma,x               ; stretchings, the scroll
        sta     $4330,x
        inx
        txa
        and     #$07
        bne     :-
        longa
        txa
        clc
        adc     #8
        tax
        shorta
        cpx     #64
        bne     :-
        plb
        rts
@hdma:  .byte   $00,$05
        .faraddr Intro9Mode
        .byte   0,0,0
        .res    8
        .byte   $02,$1b
        .faraddr Intro9A
        .byte   0,0,0
        .res    8
        .byte   $02,$1e
        .faraddr Intro9D
        .byte   0,0,0
        .res    8
        .byte   $03,$0d
        .faraddr I9_HOFS
        .byte   0,0,0
        .res    8

; [ a part: its graphics (screen off), its lists from their beginning ]

I9Load: lda     #$80
        sta     f:hINIDISP
        lda     #0
        sta     f:hHDMAEN
        longa
        stz     .loword(I9_PLANE)+2
        lda     .loword(I9_PART)
        and     #$00ff
        sta     .loword(I9_X)
        asl
        adc     .loword(I9_X)
        tax
        lda     f:Intro9Parts,x
        sta     $00
        shorta
        lda     f:Intro9Parts+2,x
        sta     $02
        sta     .loword(I9_BANK)
        ldy     #24
:       lda     [$00],y
        sta     .loword(I9_HEAD),y
        dey
        bpl     :-
        phb
        lda     #0
        pha
        plb
        lda     #$80                    ; the maps: empty
        sta     hVMAINC
        ldx     #$4000
        stx     hVMADDL
        ldx     #$1809
        stx     $4300
        ldx     #.loword(@zero)
        stx     $4302
        lda     #^@zero
        sta     $4304
        ldx     #$4000
        stx     $4305
        lda     #$01
        sta     hMDMAEN
        plb
        ldx     .loword(I9_PDMA)
        stx     $00
@dma:   longa
        ldy     #0
        lda     [$00],y
        inc
        beq     @lists
        dec
        sta     f:hVMADDL
        ldy     #2
        lda     [$00],y
        sta     f:$004302
        ldy     #5
        lda     [$00],y
        sta     f:$004305
        lda     #$1801
        sta     f:$004300
        shorta
        ldy     #4
        lda     [$00],y
        sta     f:$004304
        lda     #$01
        sta     f:hMDMAEN
        longa
        lda     $00
        clc
        adc     #7
        sta     $00
        bra     @dma
@zero:  .word   0
        .a16
@lists: stz     .loword(I9_FRAME)
        dec     .loword(I9_FRAME)       ; -1: before the first
        ldx     #0                      ; the cameras
        ldy     #0
:       lda     .loword(I9_AT),y
        sta     .loword(I9_CAM),x
        lda     .loword(I9_AT)+2,y
        sta     .loword(I9_CAM)+2,x
        stz     .loword(I9_CAM)+4,x
        stz     .loword(I9_CAM)+6,x
        phy
        tya
        lsr
        tay
        lda     .loword(I9_PCAM),y
        sta     .loword(I9_CAM)+8,x
        ply
        iny4
        txa
        clc
        adc     #10
        tax
        cpx     #20
        bne     :-
        ldx     #0                      ; the animated tiles
        lda     .loword(I9_PANM)
        sta     $00
@anm:   stz     .loword(I9_ANM),x
        stz     .loword(I9_ANM)+2,x
        stz     .loword(I9_ANM)+4,x
        lda     [$00]
        and     #$00ff
        beq     @trk
        sta     .loword(I9_X)
        ldy     #1
        lda     [$00],y
        and     #$00ff
        sta     .loword(I9_ANM)+2,x
        lda     $00
        sta     .loword(I9_ANM),x
        lda     .loword(I9_X)
        asl
        clc
        adc     .loword(I9_X)
        adc     #6
        adc     $00
        sta     $00
        txa
        clc
        adc     #8
        tax
        cpx     #16
        bne     @anm
        stz     .loword(I9_ANM),x
@trk:   ldx     #0                      ; the tracks
        lda     .loword(I9_PTRK)
        sta     $00
@one:   lda     [$00]
        cmp     #$ffff
        beq     @all
        sta     .loword(I9_TRK)+14,x
        ldy     #2
        lda     [$00],y
        sta     .loword(I9_TRK)+12,x
        ldy     #4
        lda     [$00],y
        and     #$00ff
        sta     .loword(I9_TRK)+16,x
        lda     #$ff00
        sta     .loword(I9_TRK),x
        lda     $00
        clc
        adc     #5
        sta     $00
        txa
        clc
        adc     #TRK_SIZE
        tax
        bra     @one
@all:   stx     .loword(I9_NTRK)
        lda     .loword(I9_PAGE)        ; a scene or a page
        and     #$00ff
        tax
        shorta
        phb
        lda     #0
        pha
        plb
        lda     #$01
        sta     hBGMODE
        cpx     #0
        bne     @page
        lda     #$43
        sta     hBG1SC
        lda     #$53
        sta     hBG2SC
        stz     hBG12NBA
        plb
        rts
@page:  lda     #$49
        sta     hBG1SC
        lda     #$44
        sta     hBG2SC
        lda     #$55
        sta     hBG12NBA
        lda     #$ff
        sta     hBG2VOFS
        sta     hBG2VOFS
        plb
        rts

; [ the lists, up to the clock ]

I9Step: ldx     .loword(I9_FRAME)       ; (from -1)
        inx
        cpx     .loword(I9_LEN)
        bcs     @over                   ; the next part has the rest
        ldx     .loword(I9_CLOCK)
        cpx     .loword(I9_TICKS)
        beq     @now
        inx
        stx     .loword(I9_CLOCK)
        jsr     I9Frame
        bra     I9Step
@now:   ldx     .loword(I9_FRAME)
        inx
        beq     I9Step                  ; a part's first one: wait for it
        rts
@over:  stx     .loword(I9_FRAME)
        rts

I9Frame:
        longa
        inc     .loword(I9_FRAME)
        shorta                          ; (dp $02: the part's bank)
        lda     .loword(I9_BANK)
        sta     $02
; the sounds
        ldx     .loword(I9_SND)
        longa
        lda     f:Intro9Snd - .loword(Intro9Snd),x
        cmp     .loword(I9_CLOCK)
        beq     :+
        bcs     @snd
:       shorta
        lda     f:Intro9Snd - .loword(Intro9Snd) + 2,x
        inx3
        stx     .loword(I9_SND)
        jsr     I9Sfx
@snd:   longa
; the light and the colours
@fade:  ldx     .loword(I9_PFADE)
        stx     $00
        lda     [$00]
        cmp     .loword(I9_FRAME)
        beq     :+
        bcs     @cams
:       txa
        clc
        adc     #10
        sta     .loword(I9_PFADE)
        ldy     #7
        lda     [$00],y
        beq     :+
        iny                             ; the plane's haze
        lda     [$00],y
        sta     .loword(I9_HAZE)+1
        lda     #1
        sta     .loword(I9_HAZEON)      ; (16 bits: before its low byte)
        dey
        lda     [$00],y
        sta     .loword(I9_HAZE)
:       ldy     #4
        lda     [$00],y
        tax
        shorta
        ldy     #2
        lda     [$00],y
        sta     .loword(I9_LIGHT)
        iny
        lda     [$00],y
        beq     @fnext
        dec
        bne     @row
        stx     .loword(I9_FULL)
        ldy     #6
        lda     [$00],y
        sta     .loword(I9_FULL)+2
        lda     #1
        sta     .loword(I9_FULLON)
        bra     @fnext
@row:   stx     .loword(I9_TEXT)
        lda     #1
        sta     .loword(I9_TEXTON)
@fnext: longa
        bra     @fade
; the cameras
@cams:  shorta
        ldx     #0
@cam:   lda     .loword(I9_CAM)+4,x
        bne     @go
        ldy     .loword(I9_CAM)+8,x
        sty     $00
        lda     [$00]
        beq     @cnext
        sta     .loword(I9_CAM)+4,x
        ldy     #1
        lda     [$00],y
        sta     .loword(I9_CAM)+5,x
        iny
        lda     [$00],y
        sta     .loword(I9_CAM)+6,x
        longa
        lda     $00
        clc
        adc     #3
        sta     .loword(I9_CAM)+8,x
        shorta
@go:    dec     .loword(I9_CAM)+4,x
        longa
        lda     .loword(I9_CAM)+5,x
        jsr     @sign
        adc     .loword(I9_CAM),x
        sta     .loword(I9_CAM),x
        lda     .loword(I9_CAM)+6,x
        jsr     @sign
        adc     .loword(I9_CAM)+2,x
        sta     .loword(I9_CAM)+2,x
        shorta
@cnext: longa
        txa
        clc
        adc     #10
        tax
        shorta
        cpx     #20
        bne     @cam
        bra     @anms
        .a16
@sign:  and     #$00ff                  ; -> its 16 bits, carry clear
        cmp     #$0080
        bcc     :+
        ora     #$ff00
:       clc
        rts
; the animated tiles
        .a8
@anms:  ldx     #0
@anm:   ldy     .loword(I9_ANM),x
        beq     @trks
        dec     .loword(I9_ANM)+2,x
        bne     @anext
        sty     $00
        ldy     #1
        lda     [$00],y
        sta     .loword(I9_ANM)+2,x
        lda     .loword(I9_ANM)+3,x
        inc
        cmp     [$00]
        bcc     :+
        lda     #0
:       sta     .loword(I9_ANM)+3,x
        lda     #1
        sta     .loword(I9_ANM)+4,x
@anext: longa
        txa
        clc
        adc     #8
        tax
        shorta
        bra     @anm
; the sprites
@trks:  ldx     #0
@trk:   cpx     .loword(I9_NTRK)
        beq     @end
        lda     .loword(I9_TRK)+1,x
        cmp     #$ff
        bne     @moves
        ldy     .loword(I9_TRK)+12,x
        beq     @tnext                  ; gone for good
        longa
        lda     .loword(I9_TRK)+14,x
        and     #$7fff
        cmp     .loword(I9_FRAME)
        shorta
        beq     @seg
        bra     @tnext
@moves: lda     .loword(I9_TRK),x
        beq     @seg
        dec     .loword(I9_TRK),x
        longa
        lda     .loword(I9_TRK)+2,x
        clc
        adc     .loword(I9_TRK)+8,x
        sta     .loword(I9_TRK)+2,x
        shorta
        lda     .loword(I9_TRK)+9,x     ; (carry kept)
        bmi     :+
        lda     #0
        bra     :++
:       lda     #$ff
:       adc     .loword(I9_TRK)+4,x
        sta     .loword(I9_TRK)+4,x
        longa
        lda     .loword(I9_TRK)+5,x
        clc
        adc     .loword(I9_TRK)+10,x
        sta     .loword(I9_TRK)+5,x
        shorta
        lda     .loword(I9_TRK)+11,x
        bmi     :+
        lda     #0
        bra     :++
:       lda     #$ff
:       adc     .loword(I9_TRK)+7,x
        sta     .loword(I9_TRK)+7,x
@tnext: longa
        txa
        clc
        adc     #TRK_SIZE
        tax
        shorta
        bra     @trk
@end:   rts
@seg:   ldy     .loword(I9_TRK)+12,x    ; the next piece of its way
        sty     $00
        lda     [$00]
        beq     @gone
        dec
        sta     .loword(I9_TRK),x
        longa
        ldy     #1
        lda     [$00],y                 ; picture, x
        sta     .loword(I9_TRK)+1,x
        ldy     #3
        lda     [$00],y
        sta     .loword(I9_TRK)+3,x
        ldy     #5
        lda     [$00],y
        sta     .loword(I9_TRK)+5,x
        ldy     #7
        lda     [$00],y
        sta     .loword(I9_TRK)+7,x     ; (and the first byte of the step)
        ldy     #8
        lda     [$00],y
        sta     .loword(I9_TRK)+8,x
        ldy     #10
        lda     [$00],y
        sta     .loword(I9_TRK)+10,x
        lda     $00
        clc
        adc     #12
        sta     .loword(I9_TRK)+12,x
        shorta
        bra     @tnext
@gone:  lda     #$ff
        sta     .loword(I9_TRK)+1,x
        stz     .loword(I9_TRK)+12,x
        stz     .loword(I9_TRK)+13,x
        bra     @tnext

; [ the sprites of this frame ]

I9Draw: longa
        ldx     #508                    ; none
        lda     #$f000
:       sta     .loword(I9_OAM),x
        dex4
        bpl     :-
        ldx     #30
:       stz     .loword(I9_OAM)+512,x
        dex2
        bpl     :-
        ldy     #0                      ; y: the sprite's place in the list
        ldx     #0
@trk:   cpx     .loword(I9_NTRK)
        bne     :+
        shorta
        rts
        .a16
:       lda     .loword(I9_TRK)+1,x
        and     #$00ff
        cmp     #$00ff
        bne     :+
        jmp     @next
:       asl
        adc     .loword(I9_PPIC)
        sta     $00
        lda     .loword(I9_TRK)+16,x
        sta     .loword(I9_ATT)
        lda     .loword(I9_TRK)+14,x
        bmi     @two
        lda     .loword(I9_TRK)+3,x
        sec
        sbc     .loword(I9_CAM)
        sta     .loword(I9_X)
        lda     .loword(I9_TRK)+6,x
        sec
        sbc     .loword(I9_CAM)+2
        bra     @put
@two:   lda     .loword(I9_TRK)+3,x
        sec
        sbc     .loword(I9_CAM)+10
        sta     .loword(I9_X)
        lda     .loword(I9_TRK)+6,x
        sec
        sbc     .loword(I9_CAM)+12
@put:   clc
        adc     #32
        sta     .loword(I9_Y)
        lda     .loword(I9_X)
        clc
        adc     #8
        sta     .loword(I9_X)
        lda     [$00]
        sta     $00
        phx
@piece: lda     [$00]                   ; dx, dy
        and     #$00ff
        cmp     #$0080
        bne     :+
        jmp     @last
:
        clc
        adc     .loword(I9_X)
        sta     .loword(I9_PX)
        clc
        adc     #16
        cmp     #272
        bcs     @skip
        lda     [$00]
        xba
        and     #$00ff
        clc
        adc     .loword(I9_Y)
        pha
        clc
        adc     #16
        cmp     #240
        pla
        bcs     @skip
        cpy     #512
        bcs     @skip
        shorta
        sta     .loword(I9_OAM)+1,y
        lda     .loword(I9_PX)
        sta     .loword(I9_OAM),y
        phy
        ldy     #2
        lda     [$00],y
        xba
        iny
        lda     [$00],y
        ply
        sta     .loword(I9_MASK)
        and     #$c1
        ora     .loword(I9_ATT)
        sta     .loword(I9_OAM)+3,y
        xba
        sta     .loword(I9_OAM)+2,y
        lda     #0
        xba
        lda     .loword(I9_MASK)        ; the ninth bit of x, the size
        and     #$02
        sta     .loword(I9_MASK)
        lda     .loword(I9_PX)+1
        and     #$01
        ora     .loword(I9_MASK)
        phy
        longa
        pha
        tya
        lsr2
        pha
        and     #$0003
        tax
        pla
        lsr2
        tay
        pla
        shorta
        cpx     #0
        beq     :++
:       asl2
        dex
        bne     :-
:       ora     .loword(I9_OAM)+512,y
        sta     .loword(I9_OAM)+512,y
        longa
        ply
        iny4
@skip:  lda     $00
        clc
        adc     #4
        sta     $00
        jmp     @piece
@last:  plx
@next:  txa
        clc
        adc     #TRK_SIZE
        tax
        jmp     @trk

; [ to the vertical blank ]

        .a8
I9Wait: ldx     .loword(I9_TICKS)
:       cpx     .loword(I9_TICKS)
        beq     :-
        rts

; [ in the vertical blank: sprites, colours, tiles, scroll ]

I9Send: lda     #0
        sta     f:hOAMADDL
        sta     f:hOAMADDH
        longa
        lda     #$0400
        sta     f:$004300
        lda     #.loword(I9_OAM)
        sta     f:$004302
        lda     #544
        sta     f:$004305
        shorta
        lda     #^I9_OAM
        sta     f:$004304
        lda     #$01
        sta     f:hMDMAEN
        lda     .loword(I9_FULLON)
        beq     @text
        stz     .loword(I9_FULLON)
        lda     #0
        sta     f:hCGADD
        longa
        lda     #$2200
        sta     f:$004300
        lda     .loword(I9_FULL)
        sta     f:$004302
        lda     #512
        sta     f:$004305
        shorta
        lda     .loword(I9_FULL)+2
        sta     f:$004304
        lda     #$01
        sta     f:hMDMAEN
@text:  lda     .loword(I9_TEXTON)
        beq     @anms
        stz     .loword(I9_TEXTON)
        lda     #128 + 16 * INTRO9_TEXTROW
        sta     f:hCGADD
        longa
        lda     #$2200
        sta     f:$004300
        lda     .loword(I9_TEXT)
        sta     f:$004302
        lda     #32
        sta     f:$004305
        shorta
        lda     .loword(I9_BANK)
        sta     f:$004304
        lda     #$01
        sta     f:hMDMAEN
@anms:  ldx     #0
@anm:   ldy     .loword(I9_ANM),x
        beq     @scroll
        lda     .loword(I9_ANM)+4,x
        beq     @anext
        stz     .loword(I9_ANM)+4,x
        sty     $00
        lda     .loword(I9_BANK)
        sta     $02
        longa
        ldy     #2
        lda     [$00],y
        sta     f:hVMADDL
        ldy     #4
        lda     [$00],y
        sta     f:$004305
        lda     #$1801
        sta     f:$004300
        lda     .loword(I9_ANM)+3,x     ; its picture: 6 + 3 * n
        and     #$00ff
        sta     .loword(I9_X)
        asl
        adc     .loword(I9_X)
        adc     #6
        tay
        lda     [$00],y
        sta     f:$004302
        shorta
        iny2
        lda     [$00],y
        sta     f:$004304
        lda     #$80
        sta     f:hVMAINC
        lda     #$01
        sta     f:hMDMAEN
@anext: longa
        txa
        clc
        adc     #8
        tax
        shorta
        bra     @anm
@scroll:
        lda     .loword(I9_PAGE)
        bne     @page
        longa
        lda     .loword(I9_CAM)
        sec
        sbc     #8
        shorta
        sta     f:hBG1HOFS
        xba
        sta     f:hBG1HOFS
        longa
        lda     .loword(I9_CAM)+2
        sec
        sbc     #32 + 1
        shorta
        sta     f:hBG1VOFS
        xba
        sta     f:hBG1VOFS
        longa
        lda     .loword(I9_CAM)+10
        sec
        sbc     #8
        shorta
        sta     f:hBG2HOFS
        xba
        sta     f:hBG2HOFS
        longa
        lda     .loword(I9_CAM)+12
        sec
        sbc     #32 + 1
        shorta
        sta     f:hBG2VOFS
        xba
        sta     f:hBG2VOFS
        lda     .loword(I9_LIGHT)
        sta     f:hINIDISP
        rts
@page:  lda     #INTRO9_HORIZON         ; above: the small clouds; below: the plane
        sta     .loword(I9_HOFS)
        lda     #1
        sta     .loword(I9_HOFS)+5
        stz     .loword(I9_HOFS)+10
        longa
        lda     .loword(I9_CAM)
        sta     .loword(I9_HOFS)+1
        lda     #$ffff
        sta     .loword(I9_HOFS)+3
        lda     #.loword(-8)
        sta     .loword(I9_HOFS)+6
        lda     .loword(I9_CLOCK)       ; a pixel a frame towards us
        eor     #$ffff
        clc
        adc     #119                    ; (in step with Advance's)
        and     #$007f
        ora     #$0100
        pha
        sec
        sbc     #INTRO9_MID + 1
        sta     .loword(I9_HOFS)+8
        pla
        shorta
        sta     f:hM7Y
        xba
        sta     f:hM7Y
        longa                           ; the plane's colours as at the horizon: now,
        lda     .loword(I9_FULL)        ; and before each frame (the NMI)
        clc
        adc     #112 * 2
        sta     .loword(I9_PLANE)
        sta     f:$004302
        lda     #$2200
        sta     f:$004300
        lda     #32
        sta     f:$004305
        lda     .loword(I9_FULL)+2
        and     #$00ff
        sta     .loword(I9_PLANE)+2
        shorta
        sta     f:$004304
        lda     #112
        sta     f:hCGADD
        lda     #$01
        sta     f:hMDMAEN
        lda     .loword(I9_HAZEON)
        beq     @hdma
        stz     .loword(I9_HAZEON)
        longa                           ; channels 1, 2 and 7: a colour a line each
        lda     #$2103
        sta     f:$004310
        sta     f:$004320
        sta     f:$004370
        lda     .loword(I9_HAZE)
        sta     f:$004312
        clc
        adc     #INTRO9_HAZE
        sta     f:$004322
        clc
        adc     #INTRO9_HAZE
        sta     f:$004372
        shorta
        lda     .loword(I9_HAZE)+2
        sta     f:$004314
        sta     f:$004324
        sta     f:$004374
@hdma:  lda     #$fe
        sta     f:hHDMAEN
        lda     .loword(I9_LIGHT)
        sta     f:hINIDISP
        rts

; [ z clear: a button went down ]

I9Keys: lda     f:hHVBJOY
        and     #$01
        bne     I9Keys
        longa
        lda     f:hSTDCNTRL1L
        tax
        eor     .loword(I9_KEYS)
        stx     .loword(I9_KEYS)
        and     .loword(I9_KEYS)
        and     #$fff0
        beq     :+
        shorta
        lda     #1
        rts
        .a16
:       shorta
        lda     #0
        rts

; [ sound A ]

        .a8
I9Sfx:  phb
        pha
        lda     #0
        pha
        plb
        lda     #2
        sta     $1e00
        pla
        sta     $1e01
        lda     #$80                    ; in the middle, loud
        sta     $1e02
        lda     #$ff
        sta     $1e03
        jsl     ExecSound_ext
        plb
        rts

; [ the film's own sounds: a few bytes of their samples a frame to the sound
;   memory, behind the song's; commands $93 (where) and $92 (three bytes),
;   tools/gba_music.py ]

FEED_N          = 6                     ; commands a frame, at most
FEED_LINE       = 64                    ; .. begun before this line: the sound program can
                                        ; be busy, the next picture needs its time

        .a8
I9Feed: ldx     .loword(I9_FLEFT)
        bne     @send
        ldx     .loword(I9_FEED)
        longa
        lda     f:Intro9Feed,x
        cmp     .loword(I9_CLOCK)       ; (the last one: $ffff)
        shorta
        bcs     @no
        lda     f:hAPUIO0               ; (the one before is not over: the next frame)
        bne     @no
        phb
        lda     #0
        pha
        plb
        lda     f:Intro9Feed+2,x        ; to there
        sta     $1e01
        lda     f:Intro9Feed+3,x
        sta     $1e02
        lda     #$93
        sta     $1e00
        jsl     ExecSound_ext
        plb
        longa
        lda     f:Intro9Feed+4,x
        sta     .loword(I9_FLEFT)
        lda     f:Intro9Feed+6,x
        sta     .loword(I9_FSRC)
        txa
        clc
        adc     #8
        sta     .loword(I9_FEED)
        shorta
@no:    rts
@send:  ldy     #FEED_N
        ldx     .loword(I9_FSRC)
@three: lda     f:hSLHV                 ; which line
        lda     f:hSTAT78
        lda     f:hOPVCT
        xba
        lda     f:hOPVCT
        and     #$01
        xba
        longa
        cmp     #FEED_LINE
        bcc     :+
        cmp     #225                    ; (the vertical blank)
        bcs     :+
        shorta
        bra     @done                   ; the rest in the next frame
:       shorta
        lda     f:hAPUIO0               ; (the one before is over)
        bne     @three
        phb
        lda     #0
        pha
        plb
        longa
        lda     f:Film9Snd,x
        sta     $1e01
        shorta
        lda     f:Film9Snd+2,x
        sta     $1e03
        lda     #$92
        sta     $1e00
        jsl     ExecSound_ext
        plb
        inx3
        longa
        dec     .loword(I9_FLEFT)
        shorta                          ; (z kept)
        beq     @done
        dey
        bne     @three
@done:  stx     .loword(I9_FSRC)
        rts

; when (the film's clock), to where, threes of bytes, which: the glint for the
; first page and again for the last, the chime for the scene between
; (not at once: the sound program answers nothing for 17 frames after a song starts)
Intro9Feed:
        .word   30, FILM9_AT0, FILM9_N0, FILM9_D0
        .word   700, FILM9_AT1, FILM9_N1, FILM9_D1
        .word   6900, FILM9_AT0, FILM9_N0, FILM9_D0
        .word   $ffff

; [ it goes dark ]

        .a8
I9Out:  lda     .loword(I9_LIGHT)
        and     #$0f
        beq     @done
        ldy     #I9_FADE_OUT
@wait:  lda     .loword(I9_TICKS)
:       cmp     .loword(I9_TICKS)
        beq     :-
        dec     .loword(I9_LIGHT)
        bmi     @done
        lda     .loword(I9_LIGHT)
        sta     f:hINIDISP
        dey
        bne     @wait
@done:  rts

.popseg
.export Intro9: far
