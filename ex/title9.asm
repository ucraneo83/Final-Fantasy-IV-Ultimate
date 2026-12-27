; +----------------------------------------------------------------------------+
; | file: ex/title9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate W3 E2: Advance's title menu                      |
; |                                                                            |
; | Any button on the title: New Game, Load Game and Extra in place of the    |
; | copyright line; while nothing is saved the last two are grey and the hand |
; | stays off them (as FF6 Ultimate; Advance hides them). Extra: Bestiary,    |
; | of the save chosen on the Load screen, and once a cleared game was saved  |
; | the Music Player (ex/music9.asm). Leaving them comes back to the title.   |
; | The picture stays the SNES's.                                             |
; | field/title_jp.asm calls this; menu/load.asm GameLoadMenu does what was   |
; | chosen.                                                                   |
; | docs/w3_extras_menus_plan.md E2.                                          |
; +----------------------------------------------------------------------------+

; bank $7f, free in the menus and on the title (menu/shop9.asm, mag9.asm use
; what is before)
TT9_ACT         = $7faeb8               ; chosen: 0 Load Game, 1 New Game,
                                        ;   2 Bestiary, 3 Music Player (also
                                        ;   menu/load.asm)
TT9_BACK        = $7faeb9               ; 1: back on the title from a menu
TT9_SUB         = $7faeba               ; 0 the menu, 1 Extra
TT9_CUR         = $7faebb               ; the cursor
TT9_HAS         = $7faebc               ; 1: something is saved
TT9_PREV        = $7faebd               ; 2: the buttons the frame before
TT9_TILES       = $140                  ; OBJ tiles: 5 texts x 8, the hand's 4
TT9_N           = 5
TT9_PAL         = $0cdb                 ; the palettes sent each frame

.import TitlePal: far, TitleSpritePal: far, MiscBattleGfx: far, MapSpritePal: far
.import _15c23d: far
.import sprite_ram: absolute

.pushseg
.segment "ex_menu2"

; (field code: db 0, dp field_dp)
.a8
.i16

; [ with the screen off, before the title is shown: the tiles, the palettes;
;   carry set: back from a menu (no long fade) ]

Title9Init:
        jsl     Vm9Reset                ; no scene of a map: a save memory never used holds
                                        ; anything (snes9x: $60), and Wave9 took it for a
                                        ; ripple 96 pixels wide (until 2026-12-26)
        jsl     GradNone9               ; nor the windows' shades: made again by a game
        lda     #0                      ; no map's layer A: BG2 is the title's (it
        sta     f:F9_GFX                ; sat a pixel off after a save indoors was
        lda     #$80                    ; looked at, or the Music Player)
        sta     hVMAINC
        jsr     Rib9Vram
        ldx     #$4000 + TT9_TILES * 16
        stx     hVMADDL
        ldx     #0                      ; the texts (tools/gba_names.py)
:       lda     f:Title9Gfx,x
        sta     hVMDATAL
        lda     f:Title9Gfx+1,x
        sta     hVMDATAH
        inx2
        cpx     #TT9_N * 8 * 32
        bne     :-
        ldx     #$0a * 24               ; the menu's hand: 3bpp tiles $0a, $0b,
        jsr     @two                    ; $1a, $1b
        ldx     #$1a * 24
        jsr     @two
        longa                           ; OBJ palettes 1 (texts), 3 (grey
        lda     #$4a52                  ; ones) and 2 (hand)
        sta     a:TT9_PAL + 2 * (128 + 49)
        lda     #$1084
        sta     a:TT9_PAL + 2 * (128 + 50)
        lda     #$7fff
        sta     a:TT9_PAL + 2 * (128 + 17)
        lda     #$39ce
        sta     a:TT9_PAL + 2 * (128 + 18)
        ldx     #14
:       lda     f:MapSpritePal + 12 * 16,x
        sta     a:TT9_PAL + 2 * (128 + 32),x
        dex2
        bpl     :-
        shorta
        lda     f:TT9_BACK
        cmp     #1
        bcc     :+
        jsr     T9Pal
        sec
:       rtl
@two:   ldy     #2
@t:     phy
        ldy     #8
:       lda     f:MiscBattleGfx,x
        sta     hVMDATAL
        lda     f:MiscBattleGfx+1,x
        sta     hVMDATAH
        inx2
        dey
        bne     :-
        ldy     #8
:       lda     f:MiscBattleGfx,x
        sta     hVMDATAL
        stz     hVMDATAH
        inx
        dey
        bne     :-
        ply
        dey
        bne     @t
        rts

; [ z clear: a button is down (any, as on Advance; raw, as the buttons' map
;   has nothing for START) ]

TitleKey9:
        lda     a:$0104
        and     #$f0
        ora     a:$0105
        rtl

; [ the ribbon ULTIMATE between the logo and the crystal: tiles $140 on, lines
;   84-107 ] (tools/ribbon9.py)

RIB9_ROW        = 10
RIB9_CG         = TT9_PAL + 2 * 64      ; BG palettes 4 and 5

Rib9Vram:
        ldx     #$1400
        stx     hVMADDL
        longa
        ldx     #0
:       lda     f:Rib9Tiles,x
        sta     hVMDATAL
        inx2
        cpx     #RIB9_N * 32
        bne     :-
        lda     #$3000 + RIB9_ROW * 32  ; BG2: nothing there
        sta     hVMADDL
        lda     #$0140
        ldy     #4 * 32
:       sta     hVMDATAL
        dey
        bne     :-
        ldx     #0
        lda     #$1800 + RIB9_ROW * 32 + (32 - RIB9_W) / 2
@row:   sta     hVMADDL
        pha
        ldy     #RIB9_W
:       lda     f:Rib9Map,x
        sta     hVMDATAL
        inx2
        dey
        bne     :-
        pla
        clc
        adc     #32
        cpx     #4 * RIB9_W * 2
        bne     @row
        shorta
        rts

; [ its colours in the title's fade ] ($0a73: 72 and down to 2, the copyright
;   line's; seen from 32 on)

Rib9Fade:
        longa
        lda     a:$0a73
        cmp     #32
        bcs     :++
        lsr
        and     #$000e
        asl5
        tax
        ldy     #0
:       lda     f:Rib9Pal,x
        sta     a:RIB9_CG,y
        inx2
        iny2
        cpy     #64
        bne     :-
:       lda     #0
        shorta
        rtl

; [ the title's colours as after its fade ]

T9Pal:  longa
        ldx     #30
:       lda     f:TitlePal+$60,x
        sta     a:$0cfb,x
        lda     f:TitlePal+$80,x
        sta     a:$0d1b,x
        lda     f:TitlePal+$a0,x
        sta     a:$0d3b,x
        dex2
        bne     :-
        lda     f:TitleSpritePal
        sta     a:$0ddd
        and     #$001f
        sta     a:$0ddf
        ldx     #62
:       lda     f:Rib9Pal,x
        sta     a:RIB9_CG,x
        dex2
        bpl     :-
        shorta
        rts

; [ the menu: TT9_ACT ]

TitleMenu9:
        lda     #0
        sta     f:TT9_HAS
        ldx     #0
@s:     longa
        lda     f:$7007fe,x
        cmp     #$1be4
        shorta
        bne     :+
        lda     #1
        sta     f:TT9_HAS
:       longa
        txa
        clc
        adc     #$0800
        tax
        shorta
        cpx     #$2000
        bne     @s
        lda     f:TT9_HAS                ; at Load Game, or New Game
        sta     f:TT9_CUR
        lda     #0
        sta     f:TT9_SUB
        sta     f:TT9_BACK
        lda     #$ff                    ; (what is held does not count)
        sta     f:TT9_PREV
        sta     f:TT9_PREV+1
@loop:  jsr     T9Draw
        lda     #1                      ; (WaitVblankShort, field.asm)
        sta     $7e
:       lda     $7e
        bne     :-
        jsl     _15c23d
        inc     $7d
        jsr     T9Pal
        lda     $7a                     ; the crystal sparkles
        lsr
        and     #$7e
        cmp     #$16
        bcs     :+
        longa
        and     #$00ff
        tay
        lda     #$ffff
        sta     a:$0d3d,y
        sta     a:$0cfd,y
        shorta
:       longa                           ; the buttons just pressed
        lda     f:TT9_PREV
        eor     #$ffff
        and     $02
        tax
        lda     $02
        sta     f:TT9_PREV
        txa
        shorta
        cpx     #0
        beq     @loop
        bit     #JOY_A
        bne     @a
        lda     f:TT9_SUB               ; nothing saved: New Game only
        ora     f:TT9_HAS
        beq     @loop
        xba
        bit     #JOY_UP
        bne     @up
        bit     #JOY_DOWN
        bne     @down
        bit     #JOY_B
        beq     @loop
        lda     f:TT9_SUB                ; B: out of Extra
        beq     @loop
        lda     #0
        sta     f:TT9_SUB
        lda     #2
        bra     @cur
@up:    jsr     T9Count
        lda     f:TT9_CUR
        dec
        bpl     @cur
        lda     $07
        dec
        bra     @cur
@down:  jsr     T9Count
        lda     f:TT9_CUR
        inc
        cmp     $07
        bcc     @cur
        lda     #0
@cur:   sta     f:TT9_CUR
        jsr     T9Sfx
        jmp     @loop
@a:     jsr     T9Sfx
        lda     f:TT9_SUB
        bne     @best
        lda     f:TT9_CUR
        beq     @new
        dec
        beq     @act
        lda     #0                      ; Extra
        sta     f:TT9_CUR
        lda     #1
        sta     f:TT9_SUB
        jmp     @loop
@new:   lda     #1
        bra     @act
@best:  lda     f:TT9_CUR                ; Bestiary, Music Player
        inc2
@act:   sta     f:TT9_ACT
        rtl

T9Sfx:  lda     #$11                    ; (the menu's cursor sound)
        sta     a:$1e00
        jsl     ExecSound_ext
        rts

; $07 = entries shown
T9Count:
        lda     f:TT9_SUB
        bne     @extra
        lda     #3
        sta     $07
        rts
@extra: lda     #1                      ; the Music Player: a cleared game was
        sta     $07                     ; saved once (menu/save9.asm CLR9_ANY)
        longa
        lda     f:$704802
        cmp     #$5aa5
        shorta
        bne     :+
        inc     $07
:       rts

; [ the texts and the hand: sprites 0-31; the copyright's are among them ]

T9Draw:
        ldx     #0
        lda     #$f0
:       sta     sprite_ram+1,x
        inx4
        cpx     #32 * 4
        bne     :-
        jsr     T9Count
        stz     $06                     ; entry
        ldx     #0
@e:     lda     $07                     ; its line: 194, 202, 210; 202, 210
        lda     f:TT9_SUB
        beq     :+
        lda     #8
:       clc
        adc     #194
        sta     $08
        lda     $06                     ; (8 lines apart, as Advance's)
        asl3
        adc     $08
        sta     $08
        lda     f:TT9_SUB                ; its text: 0-2, 3 Bestiary
        beq     :+
        lda     #3
:       clc
        adc     $06
        sta     $0b
        stz     $0c
        phx                             ; its place: centred under the crystal
        ldx     $0b                     ; (tools/gba_names.py; until 2026-12-22
        lda     f:Title9X,x             ; one left edge for all, as Advance's)
        plx
        sta     $0d
        lda     $0b
        asl3
        clc
        adc     #<TT9_TILES
        sta     $09
        lda     $06                     ; grey: Load Game, Extra with nothing
        beq     :+                      ; saved
        lda     f:TT9_HAS
        bne     :+
        lda     #$37
        bra     :++
:       lda     #$33
:       sta     $0a
        ldy     #8
        lda     $0d
@c:     sta     sprite_ram,x
        pha
        lda     $08
        sta     sprite_ram+1,x
        lda     $09
        sta     sprite_ram+2,x
        inc     $09
        lda     $0a                     ; tiles $1xx, palette 1 or 3, in front
        sta     sprite_ram+3,x
        inx4
        pla
        clc
        adc     #8
        dey
        bne     @c
        lda     f:TT9_CUR                ; the hand at the cursor's
        cmp     $06
        bne     :+
        jsr     @hand
:       inc     $06
        lda     $06
        cmp     $07
        beq     :+
        jmp     @e
:       rts
@hand:  lda     $08                     ; four 8 x 8 sprites: 28-31
        dec2
        sta     sprite_ram + 28 * 4 + 1
        sta     sprite_ram + 29 * 4 + 1
        clc
        adc     #8
        sta     sprite_ram + 30 * 4 + 1
        sta     sprite_ram + 31 * 4 + 1
        lda     $0d                     ; left of its line
        sec
        sbc     #18
        sta     sprite_ram + 28 * 4
        sta     sprite_ram + 30 * 4
        clc
        adc     #8
        sta     sprite_ram + 29 * 4
        sta     sprite_ram + 31 * 4
        lda     #<(TT9_TILES + 8 * TT9_N)
        sta     sprite_ram + 28 * 4 + 2
        inc
        sta     sprite_ram + 29 * 4 + 2
        inc
        sta     sprite_ram + 30 * 4 + 2
        inc
        sta     sprite_ram + 31 * 4 + 2
        lda     #$35                    ; palette 2
        sta     sprite_ram + 28 * 4 + 3
        sta     sprite_ram + 29 * 4 + 3
        sta     sprite_ram + 30 * 4 + 3
        sta     sprite_ram + 31 * 4 + 3
        rts

.popseg
.export Rib9Fade, Title9Init, TitleMenu9, TitleKey9
