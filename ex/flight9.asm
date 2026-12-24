; +----------------------------------------------------------------------------+
; | file: ex/flight9.asm                                                       |
; |                                                                            |
; | description: the whale's flight between Earth and the moon, as on Advance  |
; |              (tools/gba_flight.py); a movie plays instead where there is    |
; |              one (movie.asm Flight9)                                       |
; +----------------------------------------------------------------------------+

; Until 2026-12-23 the SNES's flight was here still, drawn with 32 tiles of
; its moon's map, which are Advance's scenery now: garbage.

.segment "ex_movie"

FLIGHT_FADE     = 8                     ; frames to fade in
FLIGHT_SINK     = 112                   ; one line a frame, out of the screen
FLIGHT_REST     = 12
FLIGHT_X        = 120                   ; the growing globe's middle
FLIGHT_Y        = 112
FLIGHT_SINK_Y   = FLIGHT_Y + 80         ; the sinking one's, at first

.enum FlightVar
        PIC = 1                         ; word: 0 Earth is left, $4000 the moon
        N = 3                           ; word: frame
        TMP = 5                         ; 3 bytes
        SIZE = 8
.endenum

; In: $1700: the world left (0 Earth, 2 the moon). Out: as after a movie:
; screen off, nmi and irq off, vram clear. A, X, Y lost.

.a8
.i16
.proc Space9
        php
        phb
        phd
        shorta
        longi
        sei
        lda     #0
        sta     f:hNMITIMEN
        pha
        plb
        jsr     MovieBack               ; registers, vram: 0
        longa
        tsc
        sec
        sbc     #FlightVar::SIZE
        tcs
        tcd
        stz     FlightVar::PIC
        stz     FlightVar::N
        lda     $1700
        and     #$0002
        beq     :+
        lda     #$4000
        sta     FlightVar::PIC
:       shorta
        lda     #7
        sta     hBGMODE
        lda     #$80                    ; nothing outside the map
        sta     hM7SEL
        lda     #$11
        sta     hTM
        stz     hTS
        stz     hCGADSUB
; the globe's 16 x 16 tiles, row by row
        stz     hVMAINC                 ; the map: low bytes
        lda     #0
        xba
        lda     #0
        ldx     #0
@Row:   stx     hVMADDL
        ldy     #16
:       sta     hVMDATAL
        inc
        dey
        bne     :-
        pha
        longa
        txa
        clc
        adc     #$0080
        tax
        shorta
        pla
        bne     @Row
; sprites: the small globe is the one ahead
        lda     #$80
        sta     hVMAINC
        ldx     #$4000
        stx     hVMADDL
        longa
        lda     FlightVar::PIC          ; Earth left ($0000): the moon's 4 tiles
        eor     #$4000
        xba
        asl                             ; $80 a globe
        clc
        adc     #.loword(FlightObj9)
        tax
        ldy     #4 * 32
        lda     #$1801
        jsr     Dma
        ldx     #.loword(FlightStar9)
        ldy     #5 * 32
        lda     #$1801
        jsr     Dma
        shorta
        lda     #$80
        sta     hCGADD
        longa
        lda     FlightVar::PIC
        eor     #$4000
        inc                             ; (the sprite's)
        jsr     Colours
        shorta
        lda     #$80 + 3 * 16
        sta     hCGADD
        longa
        ldx     #.loword(FlightStarPal9)
        ldy     #32
        lda     #$2200
        jsr     Dma
        stz     hOAMADDL
        ldx     #.loword(FlightOam9) + 544
        lda     FlightVar::PIC          ; (the globe's palettes may differ)
        beq     :+
        ldx     #.loword(FlightOam9)
:       ldy     #544
        lda     #$0400
        jsr     Dma
; the globe behind
        shorta
        stz     hCGADD
        longa
        lda     FlightVar::PIC
        jsr     Colours
        lda     #0
:       pha
        ora     FlightVar::PIC
        jsr     Quarter
        pla
        clc
        adc     #$1000
        cmp     #$4000
        bne     :-
; it sinks
        ldx     #0
        lda     FlightVar::PIC
        beq     :+
        inx
        inx
:       lda     f:FlightSink9,x
        jsr     Matrix
@Sink:  jsr     VBlank                  ; (a 16 bits)
        lda     FlightVar::N
        sec
        sbc     #FLIGHT_FADE
        bcs     :+
        lda     #0
:       clc
        adc     #FLIGHT_SINK_Y
        jsr     Place
        shorta
        lda     FlightVar::N
        asl
        inc
        cmp     #$0f
        bcc     :+
        lda     #$0f
:       sta     hINIDISP
        longa
        inc     FlightVar::N
        lda     FlightVar::N
        cmp     #FLIGHT_FADE + FLIGHT_SINK
        bne     @Sink
; the other globe takes its place in vram, a quarter a frame
        lda     FlightVar::PIC
        eor     #$4000
        sta     FlightVar::PIC
        stz     FlightVar::N
@Load:  jsr     VBlank
        shorta
        lda     #$10                    ; (the sprites alone)
        sta     hTM
        longa
        lda     FlightVar::N
        cmp     #4
        bcs     :+
        xba
        asl4
        ora     FlightVar::PIC
        jsr     Quarter
        bra     :++
:       bne     :+
        shorta
        stz     hCGADD
        longa
        lda     FlightVar::PIC
        jsr     Colours
:       inc     FlightVar::N
        lda     FlightVar::N
        cmp     #FLIGHT_REST
        bne     @Load
        stz     FlightVar::N
; it grows
@Grow:  jsr     VBlank
        lda     FlightVar::N
        asl
        tax
        lda     FlightVar::PIC
        beq     :+
        txa
        clc
        adc     #FLIGHT_GROW * 2
        tax
:       lda     f:FlightSize9,x
        jsr     Matrix
        lda     #FLIGHT_Y
        jsr     Place
        shorta
        lda     #$11
        sta     hTM
        lda     #FLIGHT_GROW            ; the last frames: darker
        sec
        sbc     FlightVar::N
        lsr
        cmp     #$0f
        bcc     :+
        lda     #$0f
:       sta     hINIDISP
        longa
        inc     FlightVar::N
        lda     FlightVar::N
        cmp     #FLIGHT_GROW
        bne     @Grow
        jsr     VBlank
        shorta
        lda     #$80
        sta     hINIDISP
        longa
        tsc
        clc
        adc     #FlightVar::SIZE
        tcs
        pld                             ; (the game's own again, for MovieBack)
        shorta
        jsr     MovieBack
        plb
        plp
        rtl

; the next vertical blank's start; a 16 bits
VBlank: php
        shorta
:       lda     hHVBJOY
        bmi     :-
:       lda     hHVBJOY
        bpl     :-
        plp
        rts

; a: the middle's line (16 bits)
Place:  .a16
        sta     FlightVar::TMP
        lda     #64
        sec
        sbc     FlightVar::TMP
        shorta
        sta     hBG1VOFS
        xba
        sta     hBG1VOFS
        lda     #<(64 - FLIGHT_X)
        sta     hBG1HOFS
        lda     #>(64 - FLIGHT_X)
        sta     hBG1HOFS
        lda     #64
        sta     hM7X
        stz     hM7X
        sta     hM7Y
        stz     hM7Y
        longa
        rts

; a: both of the matrix's scales (16 bits)
Matrix: shorta
        sta     hM7A
        xba
        sta     hM7A
        xba
        sta     hM7D
        xba
        sta     hM7D
        stz     hM7B
        stz     hM7B
        stz     hM7C
        stz     hM7C
        longa
        rts

; a: 0 Earth's, $4000 the moon's 48 colours, + 1: its small sprite's; from
; hCGADD on
Colours:
        .a16
        xba                             ; $40, + $100
        tax                             ; (xba's z is the low byte's)
        beq     :+
        cmp     #$0040
        beq     @Moon
        cmp     #$0100
        beq     @Small
        lda     #3 * 96
        bra     :+
@Small: lda     #96
        bra     :+
@Moon:  lda     #2 * 96
:       clc
        adc     #.loword(FlightPal9)
        tax
        ldy     #96
        lda     #$2200
        bra     Dma

; a: a picture's offset + $1000 * its quarter: 64 tiles to vram
Quarter:
        .a16
        pha
        and     #$3fff                  ; (a byte a word)
        sta     hVMADDL
        pla
        clc
        adc     #.loword(FlightPic9)
        sta     $4302
        ldx     #$1000
        stx     $4305
        shorta
        lda     #$80
        sta     hVMAINC
        lda     #^FlightPic9
        sta     $4304
        stz     $4300
        lda     #<hVMDATAH
        sta     $4301
        lda     #1
        sta     hMDMAEN
        longa
        rts

; x: from (this bank), y: size, a: register, mode (16 bits)
Dma:    .a16
        sta     $4300
        stx     $4302
        sty     $4305
        shorta
        phk
        pla
        sta     $4304
        lda     #1
        sta     hMDMAEN
        longa
        rts
.endproc
