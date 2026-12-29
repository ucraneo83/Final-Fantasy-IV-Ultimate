; +----------------------------------------------------------------------------+
; | file: menu/roster9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate: the Hall of Prayers party change (roster menu)  |
; |                                                                            |
; | Advance's: the party as in the main menu, and who was spoken to in a       |
; | window of his own: "Replace who?" A: the two change places at once (again: |
; | back), B leaves. ex/sram9.asm SwapWith9. Opened by special FD $BE (op 9B   |
; | of Advance's script 472). (Until 2026-12-25 a list of nine names.)         |
; +----------------------------------------------------------------------------+

RosterMenu_ext:
        phb                             ; (as NamingwayMenu)
        phd
        jsr     SaveDlgGfx_far
        jsr     RosterMenu
        jsr     RestoreDlgGfx_far
        tdc
        sta     f:$001b49
        xba
        pld
        plb
        rtl

; [ the cleared game's save page (ex/clear9.asm), CLR9_RES: saved ]

ClearSaveMenu_ext:
        phb
        phd
        jsr     SaveDlgGfx_far
        jsr     InitMenu
        lda     #$7e
        pha
        plb
        lda     #$30                    ; (as GameLoadMenu_main)
        sta     $c1
        jsr     SelectBG1
        jsl     SaveClear9
        lda     #0
        rol
        sta     f:$70475c               ; CLR9_RES
        jsr     FadeOut
        jsr     RestoreDlgGfx_far
        tdc
        xba
        pld
        plb
        rtl

; the one who waits has the place of a sixth member while the menu is open: his
; record at $1140 (what is there is kept in RM_KEEP), so the menu's own routines
; draw him; portrait: tiles $80-$8f, palette 2
RM_REC          = $1140
RM_SLOT         = 5
RM_CHANGED      = $1b48

RosterMenu:
        jsr     InitMenu
        lda     #$7e
        pha
        plb
        jsl     RosterSeed9
        jsl     SwapOpen9
        bcc     @quit                   ; (nobody by that number waits)
        stz     RM_CHANGED
        stz     $e7
        stz     $1b27                   ; (left, right: nothing)
        lda     #1
        sta     $1bb8                   ; (an empty place can be chosen)
        jsr     ResetScrollRegs
        jsr     UpdateScrollRegs_far
        lda     #0                      ; no hand waits (SelectChar's W9Blink: without the main
        sta     f:W9_ON                 ; menu before it these hold anything, and a hand's sprite
        sta     f:W9_PICK               ; took a piece out of the portrait until 2026-12-29)
        sta     f:W9_BACK
        jsr     LoadPortraits
        jsr     RosterDraw
        jsr     FadeIn
@loop:  jsr     SelectChar
        lda     $e8
        bmi     @out
        jsr     GetCharPtr
        lda     a:$0000,x
        and     #$1f
        cmp     #11                     ; Cecil stays
        bne     :+
        jsr     ErrorSfx
        bra     @loop
:       lda     $e8
        jsl     SwapWith9
        inc     RM_CHANGED
        lda     $e8
        jsr     WaitVblank
        jsr     TfrPortraitGfx
        jsr     LoadPortraitPal
        jsr     RosterDraw
        lda     RM_REC                  ; into an empty place: nobody waits now
        and     #$3f
        bne     @loop
@out:   jsr     FadeOut
        jsl     SwapClose9
@quit:  rts

; [ the page: the party as in the main menu; who waits; the question; the buttons ]

RosterDraw:
        jsr     ClearAllBGTiles
        jsr     ResetSprites
        jsr     DrawCharsMainMenu
        jsr     SelectBG4
        ldy     #.loword(RosterWindow1)
        jsr     DrawWindow
        ldy     #.loword(RosterWindow2)
        jsr     DrawWindow
        ldy     #.loword(RosterWindow3)
        jsr     DrawWindow
        ldy     #.loword(RosterWhoText)
        jsr     DrawPosText
        ldy     #.loword(RosterYesText)
        jsr     DrawPosText
        ldy     #.loword(RosterNoText)
        jsr     DrawPosText
        jsl     Btn9Roster
        lda     RM_REC
        and     #$3f
        bne     :+
        jmp     @sent
:
        ldy     #$01ac + $0000          ; his name: (22,6)
        jsr     DrawCharName
        ldy     #.loword(RosterLvText)
        jsr     DrawPosText
        ldy     #.loword(RosterHPText)
        jsr     DrawPosText
        ldy     #.loword(RosterMPText)
        jsr     DrawPosText
        ldx     #RM_REC
        stx     $48
        longa
        lda     $29
        clc
        adc     #22*2+9*64              ; from (22,9): the level's line
        tax
        shorta
        lda     RM_REC+2
        jsr     HexToDec2
        sta     a:$0004,x
        xba
        sta     a:$0006,x
        lda     #$c7                    ; "/"
        sta     a:3*64+8,x
        sta     a:6*64+8,x
        longa
        lda     #3*64
        ldy     #$0007
        jsr     DrawHPMP
        lda     #3*64+10
        ldy     #$0009
        jsr     DrawHPMP
        lda     #6*64
        ldy     #$000b
        jsr     DrawHPMP
        lda     #6*64+10
        ldy     #$000d
        jsr     DrawHPMP
        shorta
        lda     #RM_SLOT                ; his portrait
        jsr     WaitVblank
        jsr     TfrPortraitGfx
        jsr     GetCharPtr
        jsr     PortForm9
        longa
        txa
        asl3
        adc     #.loword(PortFormPal9)
        tax
        ldy     #$a140
        lda     #31
        phb
        mvn     #^PortFormPal9,#$7e
        plb
        shorta
        lda     #RM_SLOT
        ldy     #$10b4                  ; (x 180, y 16)
        jsr     DrawPortrait
        ldx     #0
:       lda     $0482,x
        clc
        adc     #$10
        sta     $0482,x
        lda     #$24                    ; palette 2, over the window
        sta     $0483,x
        inx4
        cpx     #64
        bne     :-
@sent:  jsr     TfrBG3TilesVblank
        jsr     TfrBG4TilesVblank
        jsr     TfrSpritesVblank
        jmp     TfrPal

RosterWindow1:
        def_window 21,0,9,15
RosterWindow2:
        def_window 21,17,9,2
RosterWindow3:
        def_window 21,21,9,5
RosterLvText:
        def_ptxt 22,8,{MAIN_LV_STR,0}
RosterHPText:
        def_ptxt 22,10,{HP_STR,0}
RosterMPText:
        def_ptxt 22,13,{MP_STR,0}
RosterWhoText:
        def_ptxt 22,18,{ROSTER_WHO_STR,0}
RosterYesText:
        def_ptxt 24,22,{CFG9_CONFIRM_STR,0}
RosterNoText:
        def_ptxt 24,25,{CFG9_CANCEL_STR,0}
