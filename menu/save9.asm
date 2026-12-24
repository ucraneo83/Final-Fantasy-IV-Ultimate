; +----------------------------------------------------------------------------+
; | file: menu/save9.asm                                                       |
; |                                                                            |
; | description: FF4 Ultimate W3 L6: Advance's Save and Load screens           |
; |                                                                            |
; | One save at a time, drawn as the main menu: the party, "Save game" (or    |
; | "Load game"), "Data n/4" with (A) Confirm and (B) Cancel, the place, the  |
; | play time and gil; an unused one only says "Empty". Up / down: the other  |
; | saves. Saving over a save asks first (NO by default); an empty one is     |
; | saved to at once. The SNES's four saves are kept (Advance has three). B   |
; | on the Load screen goes back to the title (ex/title9.asm).                |
; | docs/w3_extras_menus_plan.md L6.                                          |
; +----------------------------------------------------------------------------+

; $1a3c: the save (1-4; 0: none yet), $1b47: 0 load, 1 save
SV_MODE         = $7fae6d               ; 1: SV_PAGE, SV_ASK, SV_DONE
SV_NO           = $7fae6e               ; 1: the question's cursor: 0 YES, 1 NO
SV_KTITLE       = $7fae6f               ; 1: $0fe6 (the map's title), kept
SV_KMAP         = $7fae70               ; 2: main9.asm's $7fad8a-8b, kept
SV_OVER         = $7fae72               ; 1: saved over a save
SV_FADE         = $7fae73               ; 1: the first page: fade in
SV_USED         = $7fae74               ; 1: the page's save is in use
SV_PORT         = $7fae75               ; 1: whose portraits are in vram: a save
                                        ;    (1-4), 0 the game, $ff none
SV_SAME         = $7fae76               ; 1: the save with the game as it is
LAST9           = $704800               ; 2 (save ram): the last save written,
                                        ;    and its complement
SV_CLEARED      = $60                   ; the event switch (ex/field9.asm)
SV_STAR         = $b5                   ; its tile (tools/gba_names.py STAR)
CLR9_ANY        = $704802               ; 2 (save ram): $a5, $5a: the Music Player
                                        ; is in Extra (never cleared, as on Advance)
SV_PAGE         = 0
SV_ASK          = 1
SV_DONE         = 2

.pushseg
.segment "ex_menu2"

.a8
.i16

; [ the Save screen (from the main menu, where saving is allowed) ]

SaveMenu9:
        jsr     SvSave
        rtl

SvSave:
        jsr01   SavePal1
        lda     f:$000fe6
        sta     f:SV_KTITLE
        longa
        lda     f:$7fad8a
        sta     f:SV_KMAP
        shorta
        lda     #0                      ; the game as it is, to $f600
        jsr01   CalcChecksum
        stx     $17fc
        jsr01   _01cc38
        lda     #0
        sta     f:SV_FADE
        sta     f:SV_PORT
        jsr     SvRun
        lda     f:SV_KTITLE
        sta     f:$000fe6
        longa
        lda     f:SV_KMAP
        sta     f:$7fad8a
        shorta
        lda     #0
        jsr     SvPortraits
        jsr01   RestorePal1             ; (sent by MainMenuMain)
        jsr01   UpdateWindowColor_far
        jmp     I9Leave

; [ the cleared game's (ex/clear9.asm): carry set: saved ]

SaveClear9:
        lda     #0
        jsr01   CalcChecksum
        stx     $17fc
        jsr01   _01cc38
        lda     #1
        sta     f:SV_FADE
        lda     #$ff
        sta     f:SV_PORT
        jsr     SvRun
        rtl

; [ choose a save; carry set: saved. The game is in $1000 again after ]

SvRun:
        lda     #0
        sta     f:SV_SAME
        lda     #1
        sta     $1b47
        lda     $1a3c
        beq     :+
        cmp     #5
        bcc     @page
:       lda     #1
        sta     $1a3c
@page:  lda     #SV_PAGE
        jsr     SvShow
@loop:  jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        bne     @a
        jsr     SvStep
        bcs     @page
        lda     $01
        and     #JOY_B
        beq     @loop
        jsr01   _01cc4e                 ; the game's own data again
        clc
        rts
@a:     lda     f:SV_USED
        sta     f:SV_OVER
        beq     @save
        lda     #1                      ; "Game data will overwrite ..."
        sta     f:SV_NO
        lda     #SV_ASK
        jsr     SvShow
        jsr     SvAsk
        bcc     @page
@save:  jsr     SvWrite
        lda     #SV_DONE
        jsr     SvShow
:       jsr01   TfrSpritesVblank        ; (only A goes on)
        jsr01   UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        beq     :-
        jsr01   _01cc4e                 ; the game's own data again
        sec
        rts

; [ the portraits of save a (0: the game) to vram, unless they are there: the
;   screen stays on, without them meanwhile ]

SvPortraits:
        cmp     f:SV_PORT
        beq     @x
        pha
        lda     f:SV_SAME               ; the game's own save: the same as 0
        beq     @load
        cmp     1,s
        bne     :+
        lda     f:SV_PORT
        beq     @same
        bra     @load
:       cmp     f:SV_PORT
        bne     @load
        lda     1,s
        beq     @same
@load:  lda     1,s
        sta     f:SV_PORT
        jsr01   ResetSprites
        jsr01   TfrSpritesVblank
        jsr01   LoadPortraits
@same:  pla
@x:     rts

; [ the Load screen; carry clear: B, set: save $1a3c is in $1000 ]

LoadMenu9:
        jsr     SvLoad
        rtl

SvLoad:
        lda     #1
        sta     f:SV_FADE
        lda     #$ff
        sta     f:SV_PORT
        lda     #0
        sta     f:SV_SAME
        stz     $1b47
        lda     $1a3c                   ; none yet: the last save written,
        bne     @page                   ; or the first one there is
        lda     f:LAST9
        eor     #$ff
        cmp     f:LAST9+1
        bne     @first
        eor     #$ff
        beq     @first
        cmp     #5
        bcs     @first
        sta     $1a3c
        jsr     SvInUse
        bcs     @page
@first: stz     $1a3c
:       inc     $1a3c
        lda     $1a3c
        cmp     #5
        beq     @none
        jsr     SvInUse
        bcc     :-
        bra     @page
@none:  lda     #1
        sta     $1a3c
@page:  lda     #SV_PAGE
        jsr     SvShow
@loop:  jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        bne     @a
        jsr     SvStep
        bcs     @page
        lda     $01
        and     #JOY_B
        beq     @loop
        clc                             ; the title
        rts
@a:     lda     f:SV_USED
        bne     :+
        jsr01   ErrorSfx
        bra     @loop
:       sec
        rts

; [ up / down: the save before / after; carry set: another page ]

SvStep:
        lda     $01
        and     #JOY_UP
        beq     @down
        lda     $1a3c
        dec
        bne     @set
        lda     #4
        bra     @set
@down:  lda     $01
        and     #JOY_DOWN
        beq     @no
        lda     $1a3c
        inc
        cmp     #5
        bcc     @set
        lda     #1
@set:   sta     $1a3c
        sec
        rts
@no:    clc
        rts

; [ carry set: save $1a3c is in use ]

SvInUse:
        lda     $1a3c
        dec
        jsr01   _019950
        rts

; [ the question: carry set: YES ]

SvAsk:
        lda     f:SV_NO                 ; the hand
        asl4
        clc
        adc     #$68
        sta     $46
        lda     #$b8
        sta     $45
        jsr01   DrawCursor1
        jsr01   TfrSpritesVblank
        jsr01   UpdateCtrlMenu
        lda     $01
        and     #JOY_UP|JOY_DOWN
        beq     :+
        lda     f:SV_NO
        eor     #1
        sta     f:SV_NO
:       lda     $00
        and     #JOY_A
        bne     @a
        lda     $01
        and     #JOY_B
        beq     SvAsk
        clc
        rts
@a:     lda     f:SV_NO                 ; (0 -> carry set)
        eor     #1
        lsr
        rts

; [ write the game ($f600) to save $1a3c ]

SvWrite:
        lda     $1a3c
        dec
        asl3
        sta     $46
        stz     $45
        ldy     $45
        ldx     #$f600
        phb
        longa
        lda     #$07ff
        mvn     #$7e,#$70
        shorta
        plb
        jsl     SaveExt9                ; the slot's 2 KB extension ($45)
        lda     $1a3c
        sta     f:SV_SAME
        cmp     f:SV_PORT
        bne     :+
        lda     #$ff                    ; (the old save's portraits)
        sta     f:SV_PORT
        lda     $1a3c
:       sta     f:LAST9
        eor     #$ff
        sta     f:LAST9+1
        lda     $f600 + $280 + SV_CLEARED / 8
        and     #1 << (SV_CLEARED & 7)
        beq     :+
        lda     #$a5                    ; a cleared game was saved once
        sta     f:CLR9_ANY
        lda     #$5a
        sta     f:CLR9_ANY+1
:       jsr01   CureSfx
        rts

; [ draw page a (SV_PAGE, SV_ASK, SV_DONE) and show it ]

SvShow:
        sta     f:SV_MODE
        lda     #0
        sta     f:SV_USED
        lda     $1a3c
        beq     @none
        jsr     SvInUse
        bcc     @none
        lda     #1
        sta     f:SV_USED
        lda     $1a3c
        jsr01   _01977f                 ; the save to $1000: the party
        jsl     SlotTitle9              ; its place's title (ex/field9.asm)
        lda     $1a3c
        jsr     SvPortraits
        bra     @draw
@none:  ldx     #$3000                  ; the window colour: the game's, or
        lda     $1b47                   ; the default
        beq     :+
        ldx     $f600 + $6aa
:       stx     $16aa
@draw:  jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        jsr01   UpdateWindowColor_far
        jsr     SvWindows
        jsr01   SelectBG3
        ldy     #.loword(MainCharWindow)
        jsr01   DrawWindow
        lda     f:SV_USED
        beq     :+
        jsr01   DrawAllCharBlocks
:       jsr01   SelectBG3
        ldy     #.loword(MainTimeWindow)
        jsr01   DrawWindow
        ldy     #.loword(MainGilWindow)
        jsr01   DrawWindow
        lda     f:SV_USED
        beq     @send
        lda     f:SV_MODE
        cmp     #SV_ASK
        beq     @send                   ; (Advance: both empty meanwhile)
        jsr01   DrawTimeGil
@send:  jsr     I9Off
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        lda     f:SV_USED
        beq     :+
        jsr01   DrawAllPortraits
:       jsr01   TfrPal
        lda     f:SV_FADE
        bne     @fade
        lda     #$1f
        jmp     I9On
@fade:  lda     #0
        sta     f:SV_FADE
        lda     #$1f
        sta     f:hTM
        jsr01   UpdateScrollRegs_far
        jsr01   TfrSprites
        jsr01   FadeIn
        rts

; [ the right column's upper windows and the page's texts (BG1) ]

SvWindows:
        jsr     B9BtnOff
        longa                           ; palette 5: yellow, white's shadow
        lda     $a002
        sta     $a02a
        lda     $a004
        sta     $a02c
        lda     #B9_YELLOW
        sta     $a02e
        shorta
        lda     f:SV_MODE
        cmp     #SV_ASK
        bne     @two
; the question: one window
        ldy     #.loword(SvAskWindow)
        jsr01   DrawWindow
        ldx     #bg_pos 0,2
        jsr     SvData
        ldx     #SvTAsk - S9Texts
        jsr     S9Labels
        ldx     #bg_pos 22,5            ; yellow
        jsr     SvYellow
        ldx     #bg_pos 22,6
        jsr     SvYellow
        ldx     #bg_pos 22,7
        jmp     SvYellow
; the title window ("Data n/4" after saving over a save) and the other
@two:   ldy     #.loword(SvTitleWindow)
        jsr01   DrawWindow
        ldy     #.loword(SvDataWindow)
        jsr01   DrawWindow
        lda     f:SV_MODE
        beq     @page
; "Data saved.", an (A)
        lda     #17
        sta     B9_LINE
        lda     #29
        ldy     #.loword(B9L_A)
        jsr     B9Button
        ldx     #SvTDone - S9Texts
        jsr     S9Labels
        ldx     #bg_pos 22,7
        jsr     SvYellow
        lda     f:SV_OVER
        beq     @title
        ldx     #bg_pos 0,2
        jmp     SvData
; a save's page
@page:  lda     #10
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_A)
        jsr     B9Button
        lda     #13
        sta     B9_LINE
        lda     #23
        ldy     #.loword(B9L_B)
        jsr     B9Button
        ldx     #SvTPage - S9Texts
        jsr     S9Labels
        ldx     #bg_pos 0,7
        jsr     SvData
        lda     f:SV_USED
        bne     @title
        ldx     #SvTEmpty - S9Texts
@t:     jsr     S9Labels
@title: ldx     #SvTSave - S9Texts
        lda     $1b47
        bne     :+
        ldx     #SvTLoad - S9Texts
:       jmp     S9Labels

; [ "Data n/4" in the row x (bg_pos 0,y); a star before n: a cleared game ]

SvData:
        phx
        longa
        txa
        clc
        adc     #bg_pos 22,0
        tax
        shorta
        ldy     #.loword(SvSData)
        jsr     E9Str
        plx
        lda     $1a3c
        ora     #$80
        sta     $b600 + bg_pos 26,0,x
        lda     #$c7                    ; "/"
        sta     $b600 + bg_pos 27,0,x
        lda     #$84
        sta     $b600 + bg_pos 28,0,x
        lda     f:SV_USED
        beq     :+
        lda     $1280 + SV_CLEARED / 8  ; (that save's, in $1000-$17ff)
        and     #1 << (SV_CLEARED & 7)
        beq     :+
        lda     #SV_STAR
        sta     $b600 + bg_pos 25,0,x
:       rts

; [ the eight cells at x (bg_pos): Advance's yellow ]

SvYellow:
        lda     #8
        sta     B9_TCNT
        lda     #B9_PAL_YELLOW5
        jmp     B9Tint

SvTPage:
        .word   bg_pos 24,10, .loword(SvSConfirm)
        .word   bg_pos 24,13, .loword(SvSCancel)
        .word   $ffff
SvTEmpty:
        .word   bg_pos 8,13, .loword(SvSEmpty)
        .word   $ffff
SvTSave:
        .word   bg_pos 23,2, .loword(SvSSave)
        .word   $ffff
SvTLoad:
        .word   bg_pos 23,2, .loword(SvSLoad)
        .word   $ffff
SvTAsk:
        .word   bg_pos 22,5, .loword(SvSOver1)
        .word   bg_pos 22,6, .loword(SvSOver2)
        .word   bg_pos 22,7, .loword(SvSOver3)
        .word   bg_pos 25,13, .loword(SvSYes)
        .word   bg_pos 25,15, .loword(SvSNo)
        .word   $ffff
SvTDone:
        .word   bg_pos 22,7, .loword(SvSDone)
        .word   $ffff

SvSConfirm:     .byte   SV9_CONFIRM_STR,0
SvSCancel:      .byte   SV9_CANCEL_STR,0
SvSEmpty:       .byte   EMPTY_STR,0
SvSSave:        .byte   SV9_SAVE_STR,0
SvSLoad:        .byte   SV9_LOAD_STR,0
SvSData:        .byte   SV9_DATA_STR,0
SvSDone:        .byte   SV9_DONE_STR,0
SvSOver1:       .byte   SV9_OVER1_STR,0
SvSOver2:       .byte   SV9_OVER2_STR,0
SvSOver3:       .byte   SV9_OVER3_STR,0
SvSYes:         .byte   SV9_YES_STR,0
SvSNo:          .byte   SV9_NO_STR,0
.popseg

; bank $01: the windows
SvTitleWindow:  def_window 21,0,8,3
SvDataWindow:   def_window 21,5,8,12
SvAskWindow:    def_window 21,0,8,17
