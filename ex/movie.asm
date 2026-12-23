; +----------------------------------------------------------------------------+
; |                                                                            |
; |                         FINAL FANTASY IV ULTIMATE                           |
; |                                                                            |
; +----------------------------------------------------------------------------+
; | file: ex/movie.asm                                                         |
; |                                                                            |
; | description: MSU-1 movie player (PSP FMVs), from FF3 Ultimate             |
; +----------------------------------------------------------------------------+

; Made by tools/movie_convert.py from the user's PSP image (docs/movies.md).
; The movie data file (<rom>.msu) holds a table of movies; each frame is
; 28x15 8bpp tiles (224x120 pixels) followed by a 256-color palette. Frames
; are shown for 4 SNES frames each (~15 fps). One quarter of the next frame is
; DMA'd straight from the MSU-1 data port into a hidden VRAM buffer every SNES
; frame, during the black area below the picture (screen forced blank there).
; The buffers swap every 4 frames; the palette is read just before the swap.
; Audio is an MSU-1 PCM track started together with the first frame.
;
; In:  A (8-bit) = movie id. Interrupts must be disabled by the caller.
; Out: screen off (forced blank), nmi/irq off, dma/hdma off. A, D, B, P kept.
; Does nothing when no MSU-1 or no movie data is present.

MSU_STATUS      := $2000
MSU_SEEK        := $2000
MSU_DATA        := $2001
MSU_ID          := $2002
MSU_TRACK       := $2004
MSU_VOLUME      := $2006
MSU_CONTROL     := $2007

MSU_DATA_BUSY   = $80
MSU_AUDIO_BUSY  = $40

MOVIE_TABLE     = $0010                 ; movie table offset in the .msu file
MOVIE_TILES_W   = 28
MOVIE_TILES_H   = 15
MOVIE_TILE_BYTES = MOVIE_TILES_W * MOVIE_TILES_H * 64   ; 26880
MOVIE_CHUNK     = MOVIE_TILE_BYTES / 4                  ; 6720 bytes per snes frame
MOVIE_VRAM_A    = $0000                 ; tile buffers (word addresses)
MOVIE_VRAM_B    = $4000
MOVIE_VRAM_MAP  = $3c00                 ; 32x32 tilemap
MOVIE_BLANK     = MOVIE_TILES_W * MOVIE_TILES_H         ; tile 420 = blank
MOVIE_TOP       = 52                    ; first screen line of the picture
MOVIE_DMA_LINE  = MOVIE_TOP + MOVIE_TILES_H * 8         ; 172: below the picture

; local variables (direct page = stack frame)
.enum MovieVar
        FRAMES = 1                      ; word: frames in this movie
        NEXT = 3                        ; word: frame being loaded
        CHUNK = 5                       ; word: quarter of it (0-3)
        HIDDEN = 7                      ; word: vram address of hidden buffer
        TRACK = 9                       ; word: msu-1 audio track
        TMP = 11                        ; 4 bytes
        SIZE = 16
.endenum
MOVIE_ID = MovieVar::SIZE + 1           ; caller's A (pushed before the frame)

.a8
.i16

.proc PlayMovie_ext
        php
        phb
        phd
        pha                             ; FF4 Ultimate: no movie yet
        lda     #0
        sta     f:MOVIE_PLAYED
        pla
        rep     #$30
        .a16
        pha
        tsc
        sec
        sbc     #MovieVar::SIZE
        tcs
        tcd
        sep     #$20
        .a8
        lda     #$00                    ; data bank 0 (hardware registers)
        pha
        plb

; check for msu-1 ("S-MSU1")
        lda     MSU_ID
        cmp     #'S'
        bne     None
        lda     MSU_ID+1
        cmp     #'-'
        bne     None
        lda     MSU_ID+2
        cmp     #'M'
        bne     None

; read the movie table entry
        rep     #$20
        .a16
        lda     MOVIE_ID
        and     #$00ff
        asl4
        clc
        adc     #MOVIE_TABLE
        jsr     SeekA
        sep     #$20
        .a8
        ldx     #0
:       lda     MSU_DATA                ; data offset (4 bytes)
        sta     MovieVar::TMP,x
        inx
        cpx     #4
        bne     :-
        lda     MSU_DATA
        sta     MovieVar::FRAMES
        lda     MSU_DATA
        sta     MovieVar::FRAMES+1
        lda     MSU_DATA
        sta     MovieVar::TRACK
        lda     MSU_DATA
        sta     MovieVar::TRACK+1
        ldx     MovieVar::FRAMES
        beq     None                    ; no frames: movie not in the file
        ldx     MovieVar::TMP
        stx     MSU_SEEK
        ldx     MovieVar::TMP+2
        stx     MSU_SEEK+2              ; writing $2003 starts the seek
        jsr     WaitData

        jsr     InitScreen
        lda     #1                      ; FF4 Ultimate: a movie played
        sta     f:MOVIE_PLAYED
        jsr     Play

; restore and return
Done:   sep     #$20
        .a8
        lda     #$80
        sta     hINIDISP
        stz     MSU_CONTROL             ; stop audio
        stz     hNMITIMEN
        stz     hMDMAEN
        stz     hHDMAEN
None:   rep     #$30                    ; (no movie: the screen as it was, for
        .a16                            ; the original scene)
        tsc
        clc
        adc     #MovieVar::SIZE
        tcs
        pla
        pld
        plb
        plp
        rtl
.endproc  ; PlayMovie_ext

.a8

; ------------------------------------------------------------------------------

; [ seek msu-1 data to the 16-bit offset in A, wait until ready ]

.a16
.proc SeekA
        sta     MSU_SEEK
        stz     MSU_SEEK+2
        sep     #$20
        .a8
        jsr     WaitData
        rep     #$20
        .a16
        rts
.endproc

.a8
.proc WaitData
:       bit     MSU_STATUS
        bmi     :-
        rts
.endproc

; ------------------------------------------------------------------------------

; [ set up ppu: mode 3, tilemap, blank tile, first frame, audio ]

.proc InitScreen
        lda     #$80
        sta     hINIDISP
        stz     hHDMAEN
        stz     hMDMAEN
        lda     #$01                    ; auto joypad read, no nmi
        sta     hNMITIMEN
        lda     #$ff                    ; allow the software counter latch
        sta     hWRIO
        lda     #$03                    ; mode 3: bg1 is 8bpp
        sta     hBGMODE
        lda     #(MOVIE_VRAM_MAP >> 8) & $fc
        sta     hBG1SC
        stz     hBG12NBA                ; bg1 tiles in buffer a
        stz     hBG1HOFS
        stz     hBG1HOFS
        lda     #<(256 - MOVIE_TOP)
        sta     hBG1VOFS
        stz     hBG1VOFS
        lda     #$01                    ; main screen: bg1 only
        sta     hTM
        stz     hTS
        stz     hW12SEL
        stz     hW34SEL
        stz     hWOBJSEL
        stz     hTMW
        stz     hTSW
        stz     hCGSWSEL
        stz     hCGADSUB
        stz     hSETINI
        stz     hMOSAIC
        lda     #$80                    ; vram increment after high byte
        sta     hVMAINC

; tilemap: picture tiles in rows 0-14, columns 2-29; blank elsewhere
        rep     #$30
        .a16
        lda     #MOVIE_VRAM_MAP
        sta     hVMADDL
        stz     MovieVar::TMP
        ldy     #0
RowLoop:
        ldx     #0
ColLoop:
        cpy     #MOVIE_TILES_H
        bcs     Blank
        cpx     #2
        bcc     Blank
        cpx     #2 + MOVIE_TILES_W
        bcs     Blank
        lda     MovieVar::TMP
        inc     MovieVar::TMP
        bra     Put
Blank:  lda     #MOVIE_BLANK
Put:    sta     hVMDATAL
        inx
        cpx     #32
        bne     ColLoop
        iny
        cpy     #32
        bne     RowLoop

; blank tile in both buffers
        lda     #MOVIE_VRAM_A + MOVIE_BLANK * 32
        jsr     ClearTile
        lda     #MOVIE_VRAM_B + MOVIE_BLANK * 32
        jsr     ClearTile

; first frame straight into buffer a, then its palette
        lda     #MOVIE_VRAM_A
        sta     hVMADDL
        lda     #MOVIE_TILE_BYTES
        jsr     DmaToVram
        jsr     DmaPalette

; init loop state
        lda     #1
        sta     MovieVar::NEXT
        stz     MovieVar::CHUNK
        lda     #MOVIE_VRAM_B
        sta     MovieVar::HIDDEN

; start audio
        lda     MovieVar::TRACK
        beq     NoAudio
        sep     #$20
        .a8
:       bit     MSU_STATUS
        bvs     :-
        ldx     MovieVar::TRACK
        stx     MSU_TRACK
        lda     #$ff
        sta     MSU_VOLUME
:       bit     MSU_STATUS
        bvs     :-
        lda     #$01                    ; play, no repeat
        sta     MSU_CONTROL
NoAudio:
        sep     #$20
        .a8
        lda     #$0f                    ; screen on
        sta     hINIDISP
        rts
.endproc

.a16
.proc ClearTile
        sta     hVMADDL
        ldx     #32
:       stz     hVMDATAL
        dex
        bne     :-
        rts
.endproc

; [ dma A bytes from the msu-1 data port to vram (vram address already set) ]

.a16
.proc DmaToVram
        sta     hDMADL0
        lda     #$1809                  ; a->b, fixed source, 2 regs; b = $2118
        sta     hDMAP0
        lda     #MSU_DATA
        sta     hDMAAL0
        sep     #$20
        .a8
        stz     hDMAAB0
        lda     #$01
        sta     hMDMAEN
        rep     #$20
        .a16
        rts
.endproc

; [ dma 512 bytes from the msu-1 data port to cgram ]

.a16
.proc DmaPalette
        sep     #$20
        .a8
        stz     hCGADD
        rep     #$20
        .a16
        lda     #512
        sta     hDMADL0
        lda     #$2208                  ; a->b, fixed source, 1 reg; b = $2122
        sta     hDMAP0
        lda     #MSU_DATA
        sta     hDMAAL0
        sep     #$20
        .a8
        stz     hDMAAB0
        lda     #$01
        sta     hMDMAEN
        rep     #$20
        .a16
        rts
.endproc

; ------------------------------------------------------------------------------

; [ main loop: one iteration per snes frame ]

.a8
.proc Play
        lda     #$10                    ; start must be released before it skips
        sta     MovieVar::TMP
Loop:   jsr     WaitDmaLine
        lda     #$80                    ; forced blank below the picture
        sta     hINIDISP
        rep     #$20
        .a16

; every 4th frame: load the finished frame's palette and show its buffer
        lda     MovieVar::CHUNK
        bne     Chunk
        lda     MovieVar::NEXT
        cmp     #2
        bcc     Chunk
        jsr     DmaPalette
        lda     MovieVar::HIDDEN        ; bg1 tile base = hidden buffer
        xba
        lsr4
        sep     #$20
        .a8
        sta     hBG12NBA
        rep     #$20
        .a16
        lda     MovieVar::HIDDEN
        eor     #MOVIE_VRAM_A ^ MOVIE_VRAM_B
        sta     MovieVar::HIDDEN

; load one quarter of the next frame into the hidden buffer
Chunk:  lda     MovieVar::NEXT
        cmp     MovieVar::FRAMES
        bcs     NoChunk
        lda     MovieVar::CHUNK
        asl
        tax
        lda     f:ChunkOffset,x
        clc
        adc     MovieVar::HIDDEN
        sta     hVMADDL
        lda     #MOVIE_CHUNK
        jsr     DmaToVram
NoChunk:
:       jsr     GetLine                 ; turn the screen back on in vblank, not
        .a16                            ; mid-line (that leaves a glitch line)
        cmp     #225
        bcc     :-
        sep     #$20
        .a8
        lda     #$0f
        sta     hINIDISP

; a new press of start skips the movie (TMP = start held last frame)
:       lda     hHVBJOY
        lsr
        bcs     :-
        lda     MovieVar::TMP
        eor     #$10
        sta     MovieVar::TMP+1         ; bit 4 set = start was not held
        lda     hSTDCNTRL1H
        and     #$10
        sta     MovieVar::TMP
        and     MovieVar::TMP+1
        bne     Exit

; next quarter / next frame
        rep     #$20
        .a16
        lda     MovieVar::CHUNK
        inc
        and     #3
        sta     MovieVar::CHUNK
        bne     Next
        lda     MovieVar::NEXT
        inc
        sta     MovieVar::NEXT
        dec
        cmp     MovieVar::FRAMES        ; done once the last frame was shown
        bcs     Exit
Next:   sep     #$20
        .a8
        jmp     Loop
Exit:   sep     #$20
        .a8
        rts
.endproc

ChunkOffset:
        .word   0, MOVIE_CHUNK / 2, MOVIE_CHUNK, MOVIE_CHUNK * 3 / 2

; [ wait until the beam reaches the line below the picture ]

.a8
.proc WaitDmaLine
:       jsr     GetLine
        .a16
        cmp     #MOVIE_DMA_LINE
        bcs     :-
:       jsr     GetLine
        .a16
        cmp     #MOVIE_DMA_LINE
        bcc     :-
        sep     #$20
        .a8
        rts
.endproc

; [ get current scanline in A (returns 16-bit A) ]

.proc GetLine
        sep     #$20
        .a8
        lda     hSTAT78                 ; reset the counter read flip-flop
        lda     hSLHV                   ; latch the counters
        lda     hOPVCT
        xba
        lda     hOPVCT
        and     #$01
        xba
        rep     #$20
        .a16
        rts
.endproc

.a8

; ------------------------------------------------------------------------------

; [ event command $fd $60+: movie in place of a cutscene special ]

; (FF4 Ultimate, tools/movie_hooks.txt) In: A = special id ($60 + hook).
; Out: carry set and A = the original special when it is to run; carry
; clear when a movie played (or a follow-up is skipped). Field code: d =
; field_dp, db = 0.

.include "../build/u/movie_hooks.asm"

.a8
.i16
.proc MovieSpecial
        php
        longi
        sec
        sbc     #MOVIE_HOOK0
        sta     f:VWF_RAM+(vwf_tmp0 & $ff)
        asl
        clc
        adc     f:VWF_RAM+(vwf_tmp0 & $ff)
        xba                             ; hook * 3, high byte cleared
        lda     #0
        xba
        tax
        lda     f:MovieHooks+2,x        ; mode
        beq     Movie
        bra     Follow
Follow: lda     f:MOVIE_PLAYED
        bne     Skip
        bra     Special
Movie:  lda     f:MovieHooks,x
        phx
        pha
        sei
        lda     #0
        sta     hNMITIMEN
        pla
        jsl     PlayMovie_ext
        plx
        lda     f:MOVIE_PLAYED
        beq     :+
        jsr     MovieBack
        lda     f:MovieHooks+1,x
        jsr     SceneState
:       lda     #$81                    ; field nmi back on
        sta     hNMITIMEN
        cli
        lda     f:MOVIE_PLAYED
        bne     Skip
Special:
        lda     f:MovieHooks+1,x        ; the original special
        plp
        sec
        rtl
Skip:   plp
        clc
        rtl
.endproc

; [ after a movie: the field's registers, a black screen ] (d = field_dp)
; Until 2026-12-23 nothing did it: the movie's mode, tilemap and tiles stayed,
; and the next map came up scrambled.

.a8
.i16
.proc MovieBack
        phx
        jsl     InitHWRegs
        stz     $76                     ; all of vram: 0
        ldx     #0
        stx     $47
        stx     $45
        jsl     ClearVRAM
        plx
        rts
.endproc

; [ what the scene a movie replaced (special A) left set for the event ]

.proc SceneState
        phx
        cmp     #$0e                    ; the tunnel opens: on Earth, screen out
        beq     Tunnel
        cmp     #$0f                    ; Leviathan: on Earth, in the ship
        beq     Ship
        cmp     #$14                    ; to Zot: screen out
        beq     Dark
        cmp     #$21                    ; the Giant emerges: on foot
        beq     Giant
        cmp     #$29                    ; the Lunar Whale emerges: aboard
        beq     Whale
        cmp     #$40                    ; the Giant destroyed: screen out, and
        bne     Out                     ; no fade as the next map loads
        lda     #$02
        sta     $ca
Dark:   stz     $80
Out:    plx
        rts
Tunnel: stz     $1700
        stz     $1701
        stz     $e3
        bra     Dark
Ship:   ldx     #$90a8
        stx     $1706
        stz     $1700
        stz     $1701
        lda     #$07
        sta     $1704
        lda     #$01
        sta     $1728
        bra     Out
Giant:  stz     $1704
        lda     #$e3                    ; six squares down from where it began
        sta     $1707
        lda     $1288
        and     #$fb
        sta     $1288
        stz     $81
        bra     Out
Whale:  lda     #$06
        sta     $1704
        lda     #$03
        sta     $1705
        bra     Out
.endproc

; [ the flight between Earth and the moon ] (in EarthToMoon and MoonToEarth,
; in place of ldx $1706, stx $1708 / $170c) Out: carry set: a movie played in
; place of the way through space (nmi off, screen off); the arrival follows.

.proc Flight9
        ldx     $1706                   ; where the whale left from
        lda     $1700
        beq     Earth
        stx     $170c
        lda     #13                     ; to Earth
        bra     Play
Earth:  stx     $1708
        lda     #14                     ; to the moon
Play:   sei
        pha
        lda     #0
        sta     hNMITIMEN
        pla
        jsl     PlayMovie_ext
        lda     f:MOVIE_PLAYED
        beq     None
        jsr     MovieBack
        cli
        sec
        rtl
None:   lda     #$81
        sta     hNMITIMEN
        cli
        clc
        rtl
.endproc

.import InitHWRegs: far, ClearVRAM: far
.export MovieSpecial, Flight9
