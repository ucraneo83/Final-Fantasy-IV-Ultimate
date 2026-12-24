; +----------------------------------------------------------------------------+
; | file: menu/roster9.asm                                                     |
; |                                                                            |
; | description: FF4 Ultimate: the Hall of Prayers party change (roster menu)  |
; |                                                                            |
; | Nine rows (Kain ... Porom), each "In party" or "Waiting"; A moves the     |
; | character in or out (ex/sram9.asm RosterToggle9), B leaves. Opened by     |
; | special FD $BE.                                                            |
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

RosterMenu:
        jsr     InitMenu
        lda     #$7e
        pha
        plb
        jsl     RosterSeed9
        jsr     SelectBG4
        jsr     ClearAllBGTiles
        jsr     ResetSprites
        ldy     #.loword(RosterWindow)
        jsr     DrawWindow
        ldy     #.loword(RosterTitleText)
        jsr     DrawPosText
        jsr     RosterDraw
        jsr     TfrBG4Tiles
        jsr     TfrPal
        jsr     FadeIn
        stz     $1b48
@loop:  lda     $1b48                   ; cursor: x 16, y 38 + row * 16
        asl4                            ; (on the text's main row)
        clc
        adc     #$26
        xba
        lda     #$10
        tax
        tdc
        ldy     #$0300
        jsr     DrawCursor
        jsr     TfrSpritesVblank
        jsr     TfrBG4Tiles
        jsr     UpdateCtrlMenu
        lda     $00
        and     #JOY_A
        beq     @no_a
        lda     $1b48
        jsl     RosterToggle9
        jsr     RosterDraw
        bra     @loop
@no_a:  lda     $01
        and     #JOY_B
        beq     @no_b
        jmp     FadeOut
@no_b:  lda     $01
        and     #JOY_DOWN
        beq     @no_d
        lda     $1b48
        inc
        cmp     #9
        bcc     :+
        tdc
:       sta     $1b48
@no_d:  lda     $01
        and     #JOY_UP
        beq     @loop
        lda     $1b48
        dec
        bpl     :+
        lda     #8
:       sta     $1b48
        bra     @loop

; [ draw the names and who is in the party ]

RosterDraw:
        ldx     #0
@row:   phx
        longa
        txa
        asl
        tax
        lda     f:RosterNameTbl,x
        tay
        shorta
        jsr     DrawPosText
        plx
        phx
        txa
        jsl     RosterIn9               ; (carry: in the party)
        longa
        php
        txa
        asl
        tax
        plp
        bcc     :+
        lda     f:RosterInTbl,x
        bra     :++
:       lda     f:RosterOutTbl,x
:       tay
        shorta
        jsr     DrawPosText
        plx
        inx
        cpx     #9
        bne     @row
        rts

RosterWindow:
        def_window 1,1,26,20
RosterTitleText:
        def_ptxt 3,2,{ROSTER_TITLE_STR,0}

RosterNameTbl:
        .addr   RN0, RN1, RN2, RN3, RN4, RN5, RN6, RN7, RN8
RosterInTbl:
        .addr   RI0, RI1, RI2, RI3, RI4, RI5, RI6, RI7, RI8
RosterOutTbl:
        .addr   RO0, RO1, RO2, RO3, RO4, RO5, RO6, RO7, RO8
RN0:    def_ptxt 4,4,{ROSTER_KAIN_STR,0}
RN1:    def_ptxt 4,6,{ROSTER_ROSA_STR,0}
RN2:    def_ptxt 4,8,{ROSTER_RYDIA_STR,0}
RN3:    def_ptxt 4,10,{ROSTER_EDGE_STR,0}
RN4:    def_ptxt 4,12,{ROSTER_CID_STR,0}
RN5:    def_ptxt 4,14,{ROSTER_YANG_STR,0}
RN6:    def_ptxt 4,16,{ROSTER_EDWARD_STR,0}
RN7:    def_ptxt 4,18,{ROSTER_PALOM_STR,0}
RN8:    def_ptxt 4,20,{ROSTER_POROM_STR,0}
.repeat 9, i
.ident(.sprintf("RI%d", i)):
        def_ptxt 14,(4+i*2),{ROSTER_IN_STR,0}
.ident(.sprintf("RO%d", i)):
        def_ptxt 14,(4+i*2),{ROSTER_OUT_STR,0}
.endrep
