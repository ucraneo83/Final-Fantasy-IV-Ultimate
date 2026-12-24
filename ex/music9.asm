; +----------------------------------------------------------------------------+
; | file: ex/music9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate W3 E3: Advance's Music Player                    |
; |                                                                            |
; | Extra, on the title, once a cleared game was saved. As on Advance: its     |
; | picture, its 46 titles; up / down a title (held: again after 36 frames,    |
; | then every 6), L / R a page less one, no way round at the ends; A plays    |
; | the title from its start, B leaves. While a song plays: its title goes by  |
; | (after 49 frames, a pixel in 3), a meter for the left and the right of     |
; | each channel, and the pattern: two values, that run outwards from the      |
; | middle, each column 4/5 of the way to its neighbour's a frame.             |
; |                                                                            |
; | The channels' levels come from the sound program (its command $91, added   |
; | by tools/gba_music.py --spc): envelope x volume. The two values of the     |
; | pattern are the loudest of channels 0-3 and of 4-7.                        |
; |                                                                            |
; | The screen is made by tools/gba_music.py. menu/load.asm calls this, when   |
; | ex/title9.asm chose it, with the screen off.                               |
; +----------------------------------------------------------------------------+

; bank $7f: the map's buffer, that every map fills again; cleared on leaving
MP_BUF          = $7f6000
MP_OAM          = $7f6000               ; 544
MP_PAT          = $7f6240               ; 480: the pattern's quarter
MP_MTR          = $7f6440               ; 1024: BG1's rows 11-26
MP_TTL          = $7f6840               ; 544: the playing title's tiles
MP_H1           = $7f6a80               ; 40: the pattern's values, middle first
MP_H2           = $7f6aa8               ; 40
MP_DP           = $7f6ad0               ; 2: the direct page, for the interrupt
MP_END          = $7f6ad2

MP_ROWS         = 18                    ; titles shown
MP_LEVEL        = $91                   ; the sound program's command

; vram (words)
MP_BG1          = $0000
MP_BG3          = $2000
MP_BG2          = $4000
MP_MAP1         = $5000
MP_MAP2         = $5400
MP_MAP3         = $5c00
MP_OBJ          = $6000

.pushseg
.segment "ex_music"

.export MusicPlayer9
.import InitHWRegs: far
.import JmpNMI: absolute

.scope Mus9

; the direct page: on the stack
MP_STACK        = 66
.struct MpDp
        src     .faraddr
        pad     .byte
        dst     .word
        size    .word
        cur     .word                   ; the title at the cursor
        top     .word                   ; the first one shown
        keys    .word                   ; held the frame before
        rep     .word                   ; frames until a held key counts again
        list    .byte                   ; 1: the list moved
        ttl     .byte                   ; 1: the title's tiles are new
        play    .byte                   ; 1: play the cursor's title
        on      .byte                   ; 1: something plays
        chan    .byte                   ; the channel asked for
        bright  .byte
        wait    .word                   ; frames until the title moves on
        scroll  .word
        lev     .res 16                 ; per channel: left, right
        a0      .word
        b0      .word
        c0      .word
        d0      .word
        e0      .word
        f0      .word
        leave   .byte                   ; 1: B while a song was loaded
.endstruct

.a8
.i16

::MusicPlayer9:
        phb
        phd
        php
        longa
        longi
        tsc
        sec
        sbc     #MP_STACK
        tcs
        inc
        tcd
        ldx     #MP_STACK - 2                   ; (a stack address: direct,x)
:       stz     $00,x
        dex2
        bpl     :-
        shorta
        sei
        lda     #$80
        sta     f:hINIDISP
        lda     #0
        sta     f:hNMITIMEN
        pha
        plb
        sta     a:hMDMAEN
        sta     a:hHDMAEN
        lda     #$86                    ; the title's song fades out
        jsr     Sound
        jsl     InitHWRegs
        jsr     Screen
        lda     #$01                    ; the buttons only
        sta     a:hNMITIMEN
        lda     #$7f
        pha
        plb

@frame:
:       lda     f:hHVBJOY
        bmi     :-
:       lda     f:hHVBJOY
        bpl     :-
        jsr     Send
:       lda     f:hHVBJOY               ; the buttons are read
        lsr
        bcs     :-
        lda     MpDp::play
        beq     :+
        jsr     Play
        lda     MpDp::leave
        bne     @leave
        bra     @frame
:       jsr     Keys
        bcs     @leave
        jsr     Scroll
        jsr     Levels
        jsr     Meters
        jsr     Pattern
        lda     MpDp::bright
        cmp     #$0f
        beq     @frame
        inc     MpDp::bright
        bra     @frame

@leave: jsr     Quiet
        lda     #$86
        jsr     Sound
@fade:
:       lda     f:hHVBJOY
        bmi     :-
:       lda     f:hHVBJOY
        bpl     :-
        lda     MpDp::bright
        sec
        sbc     #2
        bcc     @off
        sta     MpDp::bright
        sta     f:hINIDISP
        bra     @fade
@off:   lda     #$80
        sta     f:hINIDISP
        lda     #$15                    ; the title's song, from its start
        jsr     Song
        longa                           ; the buffer as a new game expects it
        ldx     #MP_END - MP_BUF - 2
:       stz     a:.loword(MP_BUF),x
        dex2
        bpl     :-
        lda     #0
        sta     f:hTMW                  ; (and hTSW)
        tsc
        clc
        adc     #MP_STACK
        tcs
        plp
        pld
        plb
        rtl

.a8

; [ sound command A ]

Sound:  sta     f:$001e00
        jsl     ExecSound_ext
        rts

; [ play song A, from its start also when it plays already ]

Song:   sta     f:$001e01
        lda     #$ff                    ; (the song that plays: sound.asm)
        sta     f:$001e05
        lda     #1
        bra     Sound

; [ end the sound program's level command, before another ]

Quiet:  lda     #0
        sta     f:hAPUIO0
:       lda     f:hAPUIO0
        bne     :-
        rts

; [ the screen: tiles, maps, colours, registers; it stays off ]

Screen:
        lda     #$03                    ; OBJ 8 x 8, tiles at $6000
        sta     a:hOBJSEL
        lda     #$09                    ; mode 1, BG3 in front
        sta     a:hBGMODE
        stz     a:hMOSAIC
        lda     #>MP_MAP1
        sta     a:hBG1SC
        lda     #>MP_MAP2 | 1           ; 64 wide: the title twice, 21 cells apart
        sta     a:hBG2SC
        lda     #>MP_MAP3
        sta     a:hBG3SC
        lda     #(MP_BG2 >> 8) | (MP_BG1 >> 12)
        sta     a:hBG12NBA
        lda     #MP_BG3 >> 12
        sta     a:hBG34NBA
        ldx     #4                      ; no scroll across; the first line at the top
:       stz     a:hBG1HOFS,x
        stz     a:hBG1HOFS,x
        lda     #$ff
        sta     a:hBG1VOFS,x
        sta     a:hBG1VOFS,x
        dex2
        bpl     :-
        lda     #$17
        sta     a:hTM
        stz     a:hTS
        lda     #$30                    ; BG2 (the playing title) only in its box
        sta     a:hW12SEL
        stz     a:hW34SEL
        stz     a:hWOBJSEL
        lda     #16
        sta     a:hWH0
        lda     #95
        sta     a:hWH1
        lda     #$02
        sta     a:hTMW
        stz     a:hTSW
        stz     a:hCGSWSEL
        stz     a:hCGADSUB
        lda     #$80
        sta     a:hVMAINC
        ldy     #0
@copy:  longa                           ; what is copied to the vram
        tyx
        lda     f:Copies,x
        beq     @clear
        sta     MpDp::src
        lda     f:Copies+2,x
        sta     MpDp::dst
        lda     f:Copies+4,x
        sta     MpDp::size
        shorta
        lda     #^Mus9Tiles
        sta     MpDp::src+2
        jsr     Dma
        longa
        tya
        clc
        adc     #6
        tay
        shorta
        bra     @copy
@clear: shorta
        ldx     #MP_MAP2                ; BG2's and BG3's maps, the blank tile
        ldy     #$0c00
        jsr     Clear
        ldx     #MP_BG2
        ldy     #18 * 16
        jsr     Clear
        ldx     #MP_MAP2 + 2 * 32 + 2
        jsr     @title
        ldx     #MP_MAP2 + 2 * 32 + 23
        jsr     @title
        stz     a:hCGADD
        lda     #<(hCGDATA)
        sta     a:$4301
        stz     a:$4300
        ldx     #.loword(Mus9Pal)
        stx     a:$4302
        lda     #^Mus9Pal
        sta     a:$4304
        ldx     #96 * 2
        stx     a:$4305
        lda     #1
        sta     a:hMDMAEN
        lda     #129                    ; the cursor's colour
        sta     a:hCGADD
        lda     #$29
        sta     a:hCGDATA
        lda     #$7c
        sta     a:hCGDATA
        phb
        longa
        ldx     #0                      ; the sprites: 17 of the cursor
:       lda     #$f000
        sta     f:MP_OAM,x
        lda     #$0000
        sta     f:MP_OAM+2,x
        inx4
        cpx     #512
        bne     :-
:       lda     #0
        sta     f:MP_OAM,x
        inx2
        cpx     #544
        bne     :-
        ldx     #0                      ; the meters' rows of the map
:       lda     f:Mus9Map + 11 * 64,x
        sta     f:MP_MTR,x
        inx2
        cpx     #16 * 64
        bne     :-
        ldx     #478                    ; nothing in the pattern
        lda     #0
:       sta     f:MP_PAT,x
        dex2
        bpl     :-
        ldx     #MP_END - MP_H1 - 2
:       sta     f:MP_H1,x
        dex2
        bpl     :-
        ldx     #542
:       sta     f:MP_TTL,x
        dex2
        bpl     :-
        shorta
        ldx     #0
        lda     #104                    ; from the list's left edge
@bar:   sta     f:MP_OAM,x
        clc
        adc     #8
        pha
        lda     #1                      ; its middle; the ends
        cpx     #0
        bne     :+
        dec
:       cpx     #16 * 4
        bne     :+
        inc
:       sta     f:MP_OAM+2,x
        lda     #$20                    ; before BG1, behind the titles
        sta     f:MP_OAM+3,x
        pla
        inx4
        cpx     #17 * 4
        bne     @bar
        plb
        lda     #1
        sta     MpDp::list
        jsr     Cursor
        rts
@title: stx     a:hVMADDL               ; its 17 cells
        ldx     #$3401                  ; palette 5, before BG1
:       stx     a:hVMDATAL
        inx
        cpx     #$3412
        bne     :-
        rts

Copies: .word   .loword(Mus9Tiles), MP_BG1, MUS9_TILES * 32
        .word   .loword(Mus9Map), MP_MAP1, 32 * 28 * 2
        .word   .loword(Mus9Text), MP_BG3, MUS9_TEXT * 16
        .word   .loword(Mus9Cursor), MP_OBJ, 3 * 32
        .word   0

; [ copy to the vram ]

Dma:    ldx     MpDp::dst
        stx     a:hVMADDL
        lda     #<hVMDATAL
        sta     a:$4301
        lda     #$01
        sta     a:$4300
        ldx     MpDp::src
        stx     a:$4302
        lda     MpDp::src+2
        sta     a:$4304
        ldx     MpDp::size
        stx     a:$4305
        lda     #1
        sta     a:hMDMAEN
        rts

; [ clear Y words at X ]

Clear:  stx     a:hVMADDL
        ldx     #0
:       stx     a:hVMDATAL
        dey
        bne     :-
        rts

; [ in the vertical blank: what changed ]

Send:
        phb
        lda     #0
        pha
        plb
        ldx     #0
        stx     a:hOAMADDL
        stx     a:$4300                 ; (one byte to one register)
        lda     #<hOAMDATA
        sta     a:$4301
        ldx     #.loword(MP_OAM)
        stx     a:$4302
        lda     #^MP_OAM
        sta     a:$4304
        ldx     #544
        stx     a:$4305
        lda     #1
        sta     a:hMDMAEN
        lda     #$80
        sta     a:hVMAINC
        ldx     #0
        jsr     @buf                    ; the pattern
        ldx     #6
        jsr     @buf                    ; the meters
        lda     MpDp::ttl
        beq     :+
        stz     MpDp::ttl
        ldx     #12
        jsr     @buf                    ; the playing title
:       lda     MpDp::list
        beq     :+
        stz     MpDp::list
        longa                           ; the list from its first title
        lda     MpDp::top
        asl6
        adc     #.loword(Mus9List)
        sta     MpDp::src
        lda     #MP_MAP3 + 9 * 32
        sta     MpDp::dst
        lda     #MP_ROWS * 64
        sta     MpDp::size
        shorta
        lda     #^Mus9List
        sta     MpDp::src+2
        jsr     Dma
:       lda     MpDp::scroll
        sta     a:hBG2HOFS
        stz     a:hBG2HOFS
        lda     MpDp::bright
        sta     a:hINIDISP
        plb
        rts
@buf:   longa
        lda     f:Buffers,x
        sta     MpDp::src
        lda     f:Buffers+2,x
        sta     MpDp::dst
        lda     f:Buffers+4,x
        sta     MpDp::size
        shorta
        lda     #^MP_BUF
        sta     MpDp::src+2
        jmp     Dma

Buffers:
        .word   .loword(MP_PAT), MP_BG1 + MUS9_PAT * 16, 480
        .word   .loword(MP_MTR), MP_MAP1 + 11 * 32, 16 * 64
        .word   .loword(MP_TTL), MP_BG2 + 16, 544

; (from here: db $7f)

; [ the title at the cursor plays ]

; the game's loader takes up to a second: meanwhile an interrupt of our own
; keeps the buttons, the list and the title going (a title chosen then is
; loaded next)

Play:   stz     MpDp::play
        stz     MpDp::chan
        lda     #1
        sta     MpDp::on
        jsr     Quiet
        longa
        tdc
        sta     f:MP_DP
        lda     f:JmpNMI
        pha
        lda     f:JmpNMI+2
        pha
        lda     #$5c | <Nmi << 8        ; jml
        sta     f:JmpNMI
        lda     #>Nmi | ^Mus9Tiles << 8
        sta     f:JmpNMI+2
        ldx     MpDp::cur
        shorta
        lda     f:hRDNMI
        lda     #$81
        sta     f:hNMITIMEN
        lda     f:Mus9Song,x
        jsr     Song
        lda     #$01
        sta     f:hNMITIMEN
        longa
        pla
        sta     f:JmpNMI+2
        pla
        sta     f:JmpNMI
        shorta
        rts

Nmi:    longa
        longi
        pha
        phx
        phy
        phb
        phd
        lda     f:MP_DP
        tcd
        shorta
        lda     #$7f
        pha
        plb
        lda     f:hRDNMI
        jsr     Send
:       lda     f:hHVBJOY
        lsr
        bcs     :-
        jsr     Keys
        bcc     :+
        lda     #1
        sta     MpDp::leave
:       jsr     Scroll
        longa
        pld
        plb
        ply
        plx
        pla
        rti
.a8

; [ the buttons; carry: B ]

Keys:
        longa
        lda     f:hSTDCNTRL1L
        tay
        eor     MpDp::keys
        and     f:hSTDCNTRL1L           ; just pressed
        sty     MpDp::keys
        tax
        bit     #JOY_B << 8 | 0
        bne     @b
        bit     #MP_A
        bne     @a
        and     #MP_MOVE
        bne     @first
        lda     MpDp::keys              ; held
        and     #MP_MOVE
        beq     @none
        dec     MpDp::rep
        bne     @none
        ldx     #6
        bra     @move
@first: ldx     #36
@move:  stx     MpDp::rep
        bit     #MP_UP
        bne     @up
        bit     #MP_DOWN
        bne     @down
        bit     #MP_L
        bne     @l
        lda     MpDp::cur               ; R: a page less one
        clc
        adc     #MP_ROWS - 1
        bra     @end
@down:  lda     MpDp::cur
        inc
@end:   cmp     #MUS9_COUNT
        bcc     @set
        lda     #MUS9_COUNT - 1
        bra     @set
@l:     lda     MpDp::cur
        sec
        sbc     #MP_ROWS - 1
        bra     :+
@up:    lda     MpDp::cur
        dec
:       bpl     @set
        lda     #0
@set:   sta     MpDp::cur
        cmp     MpDp::top               ; the list moves only as far as it must
        bcc     @top
        sbc     #MP_ROWS - 1
        bcc     @see
        cmp     MpDp::top
        bcc     @see
        beq     @see
@top:   sta     MpDp::top
        shorta
        lda     #1
        sta     MpDp::list
@see:   shorta
        jsr     Cursor
@none:  shorta
        clc
        rts
@b:     shorta
        sec
        rts
.a16
@a:     lda     MpDp::cur               ; A: its title, in 4 colours of BG2
        asl6
        tax                             ; (its row of the list)
        lda     #17
        sta     MpDp::a0
        ldy     #0
@cell:  phx
        lda     f:Mus9List + 13 * 2,x
        and     #$03ff
        asl4
        tax
        lda     #8
        sta     MpDp::b0
@line:  lda     f:Mus9Text,x
        sta     a:.loword(MP_TTL),y
        lda     #0
        sta     a:.loword(MP_TTL)+16,y
        inx2
        iny2
        dec     MpDp::b0
        bne     @line
        tya
        clc
        adc     #16
        tay
        plx
        inx2
        dec     MpDp::a0
        bne     @cell
        stz     MpDp::scroll
        lda     #49
        sta     MpDp::wait
        shorta
        lda     #1
        sta     MpDp::ttl
        sta     MpDp::play
        clc
        rts

MP_A            = $0080
MP_UP           = $0800
MP_DOWN         = $0400
MP_L            = $0020
MP_R            = $0010
MP_MOVE         = MP_UP | MP_DOWN | MP_L | MP_R

.a8

; [ the cursor's line ]

Cursor: lda     MpDp::cur
        sec
        sbc     MpDp::top
        asl3
        adc     #72 - 1
        ldx     #16 * 4
:       sta     f:MP_OAM+1,x
        dex4
        bpl     :-
        rts

; [ the playing title goes by ]

Scroll: lda     MpDp::on
        beq     @none
        longa
        dec     MpDp::wait
        bne     :+
        lda     #3
        sta     MpDp::wait
        lda     MpDp::scroll
        inc
        cmp     #21 * 8
        bcc     @s
        lda     #0
@s:     sta     MpDp::scroll
:       shorta
@none:  rts

; [ the channels' levels, as many as answer in time ]

Levels:
        lda     MpDp::on
        bne     :+
        rts
:       ldy     #400                    ; (about 5000 cycles in all)
        lda     #8
        sta     MpDp::b0
@chan:  lda     MpDp::chan
        asl4
        sta     f:hAPUIO1
        inc                             ; what its answer is marked with
        sta     MpDp::a0
        lda     #MP_LEVEL
        sta     f:hAPUIO0
:       lda     f:hAPUIO3
        cmp     MpDp::a0
        beq     :+
        dey
        bne     :-
        rts                             ; the same channel again, a frame later
:       lda     MpDp::chan
        longa
        and     #7
        asl
        tax
        lda     f:hAPUIO1
        sta     MpDp::lev,x
        shorta
        lda     MpDp::chan
        inc
        and     #7
        sta     MpDp::chan
        dec     MpDp::b0
        bne     @chan
        rts

; [ the meters: 8 cells of 4 bars ]

Meters:
        ldx     #0                      ; side of a channel
        ldy     #4 * 2                  ; its cells in the map
@side:  stz     MpDp::a0+1
        lda     MpDp::lev,x
        jsr     Bars
        sta     MpDp::a0
        lda     #8
        sta     MpDp::b0
@cell:  lda     MpDp::a0
        cmp     #5
        bcc     :+
        lda     #4
:       pha
        clc
        adc     #<MUS9_METER
        sta     a:.loword(MP_MTR),y
        lda     MpDp::a0
        sec
        sbc     1,s
        sta     MpDp::a0
        pla
        iny2
        dec     MpDp::b0
        bne     @cell
        longa
        tya
        clc
        adc     #64 - 16
        tay
        shorta
        inx
        cpx     #16
        bne     @side
        rts

; level -> bars (0-32)

Bars:   cmp     #32
        bcc     :+
        lda     #32
:       rts

; [ the pattern: its two values, then its quarter ]

Pattern:
        ldx     #0
        jsr     Loudest
        ldy     #.loword(MP_H1)
        jsr     Run
        ldx     #8
        jsr     Loudest
        ldy     #.loword(MP_H2)
        jsr     Run
        longa
        ldx     #480 - 16
:       stz     a:.loword(MP_PAT),x
        stz     a:.loword(MP_PAT)+2,x
        stz     a:.loword(MP_PAT)+4,x
        stz     a:.loword(MP_PAT)+6,x
        stz     a:.loword(MP_PAT)+8,x
        stz     a:.loword(MP_PAT)+10,x
        stz     a:.loword(MP_PAT)+12,x
        stz     a:.loword(MP_PAT)+14,x
        txa
        sec
        sbc     #16
        tax
        bpl     :-
        ldy     #39                     ; the columns
@col:   tya
        and     #$fff8
        asl2
        sta     MpDp::a0                ; the column's tiles
        tya
        asl3
        tax
        lda     f:Mus9Shade,x
        sta     MpDp::b0
        lda     f:Mus9Shade+2,x
        sta     MpDp::c0
        lda     f:Mus9Shade+4,x
        sta     MpDp::d0
        lda     f:Mus9Shade+6,x
        sta     MpDp::e0
        lda     a:.loword(MP_H1),y
        jsr     Dots
        lda     a:.loword(MP_H2),y
        jsr     Dots
        dey
        bpl     @col
        shorta
        rts

.a16
Dots:   and     #$00ff
        asl
        tax
        lda     f:Mus9Row1,x
        bmi     :+
        phx
        adc     MpDp::a0                ; (carry: clear, from asl)
        tax
        lda     a:.loword(MP_PAT),x
        ora     MpDp::b0
        sta     a:.loword(MP_PAT),x
        lda     a:.loword(MP_PAT)+16,x
        ora     MpDp::c0
        sta     a:.loword(MP_PAT)+16,x
        plx
:       lda     f:Mus9Row2,x
        bmi     :+
        clc
        adc     MpDp::a0
        tax
        lda     a:.loword(MP_PAT),x
        ora     MpDp::d0
        sta     a:.loword(MP_PAT),x
        lda     a:.loword(MP_PAT)+16,x
        ora     MpDp::e0
        sta     a:.loword(MP_PAT)+16,x
:       rts
.a8

; A: the loudest of the four channels at X, as a value of the pattern (0, or
; from 94, where the curve leaves the middle)

Loudest:
        stz     MpDp::a0
        lda     #4
        sta     MpDp::b0
@c:     lda     MpDp::lev,x
        clc
        adc     MpDp::lev+1,x
        cmp     MpDp::a0
        bcc     :+
        sta     MpDp::a0
:       inx2
        dec     MpDp::b0
        bne     @c
        lda     MpDp::a0
        beq     :+
        cmp     #35                     ; x 4 1/2 + 94: Advance's 140-253
        bcc     @l
        lda     #35
@l:     sta     MpDp::a0
        asl3
        adc     MpDp::a0
        ror                             ; (the carry: 315 at most)
        adc     #94
:       rts

; Y: 40 values; A: what the middle one goes to. Each other one goes to its
; neighbour's before this, less 3

Run:    sta     MpDp::a0
        sty     MpDp::e0
        longa
        tya
        clc
        adc     #39
        tay
        shorta
@v:     dey
        lda     a:$0000,y
        iny
        sec
        sbc     #3
        bcs     :+
        lda     #0
:       jsr     Fall
        dey
        cpy     MpDp::e0
        beq     @mid
        bra     @v
@mid:   lda     MpDp::a0
        jsr     Fall
        lda     a:$0000,y               ; two columns in the middle
        sta     a:$0001,y
        rts

; the value at Y goes 4/5 of the way to A

Fall:   sec
        sbc     a:$0000,y
        bcc     :+
        longa
        and     #$00ff
        tax
        shorta
        lda     f:Mus9Fall,x
        clc
        adc     a:$0000,y
        sta     a:$0000,y
        rts
:       eor     #$ff
        inc
        longa
        and     #$00ff
        tax
        shorta
        lda     a:$0000,y
        sec
        sbc     f:Mus9Fall,x
        sta     a:$0000,y
        rts

.endscope
.popseg
