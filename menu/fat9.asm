; +----------------------------------------------------------------------------+
; | file: menu/fat9.asm                                                        |
; |                                                                            |
; | description: FF4 Ultimate W3 L6: Advance's Fat Chocobo and Namingway       |
; |                                                                            |
; | Both: the face and what it says, a small window (Deposit / Withdraw; the  |
; | name), the party in its own order. Fat Chocobo: the bag or his store in   |
; | two columns with the shop's marks and the description; whole piles. An    |
; | error stays in his words until B. Namingway: whose name (left / right),    |
; | then the letters (L upper, R lower), SELECT the default name, START ends.  |
; | Lists, marks and party from shop9.asm. In place of fat_choco.asm's and     |
; | namingway.asm / name.asm's screens. docs/w3_extras_menus_plan.md L6.       |
; +----------------------------------------------------------------------------+

FT_LIST         = $1b7c                 ; 0 the bar, 1 the list
FT_MSG          = $1b7d                 ; what he says (FtMsgs)
NM_MODE         = $1b7c                 ; 0 whose, 1 the letters, 2 goodbye
NM_WHO          = $1b7d                 ; place in the party
NM_COL          = $1b7e
NM_ROW          = $1b7f                 ; 0-5
NM_TOP          = $1b00                 ; 1: rows 1-5 shown
NM_LOW          = $1b01                 ; 1: lower case
NM_LEN          = $1b02
NM_KEYS         = $1b03                 ; 1: the letters were shown once
NM_NAME         = $1b0a                 ; 6
FACE_TILE       = $30                   ; OBJ tiles $30-$63, 32 x 32

.pushseg
.segment "ex_menu2"

.a8
.i16

; [ the face a (0 Fat Chocobo, 1 Namingway) to vram and OBJ palette 2; the
;   marks, the arrows, the party ] (screen off)

StStart:
        pha
        stz     SH_T
        stz     SH_POS
        stz     SH_TOP
        stz     SH_BAR
        jsr01   LoadCharGfx
        jsr01   TfrCharPal
        jsr     I9Off
        jsr     ShTiles
        pla
        longa                           ; its record: palette, 16 tiles
        and     #$00ff
        beq     :+
        lda     #544
:       tax
        ldy     #0
:       lda     f:Faces9,x
        sta     $a140,y
        inx2
        iny2
        cpy     #32
        bne     :-
        txa
        clc
        adc     #.loword(Faces9)
        sta     $1f
        lda     #$4000 + FACE_TILE * 16
@row:   sta     $1d
        pha
        lda     #128
        sta     $22
        shorta
        lda     #^Faces9
        sta     $21
        jsr01   TfrVRAM
        longa
        lda     $1f
        clc
        adc     #128
        sta     $1f
        pla
        clc
        adc     #$0100
        cmp     #$4000 + FACE_TILE * 16 + $0400
        bne     @row
        shorta
        rts

; [ the windows both have ]

StWindows:
        jsr     I9Free
        jsr01   SelectClearBG2
        jsr01   SelectClearBG1
        jsr     B9BtnOff
        ldy     #.loword(StFaceWindow)
        jsr01   DrawWindow
        ldy     #.loword(StBarWindow)
        jsr01   DrawWindow
        ldy     #.loword(StPartyWindow)
        jsr01   DrawWindow
        rts

; [ the first page: sent with the screen off, then fade in ]

StFadeIn:
        jsr     I9SendFree
        jsr     E9SendBG1
        jsr01   TfrBG2Tiles
        stz     E9_DIRTY
        jsr01   TfrPal
        jsr01   ResetSprites
        jsr01   ResetBGScroll
        jsr01   UpdateScrollRegs_far
        jsr     ShAnySprites
        jsr01   TfrSprites
        lda     #$13
        sta     f:hTM
        stz     $88
        jsr01   FadeIn
        rts

; [ the face and the party (SH_MARK: 1-3 a mark, 4 only the step) ]

StSprites:
        lda     #$30
        sta     $3f
        ldx     #0                      ; the face: 2 x 2 large sprites (16 x 16)
:       lda     f:StFaceOam,x
        sta     a:$0310,x               ; (sprites 0-7 are large)
        inx
        cpx     #16
        bne     :-
        lda     #$20
        sta     $c1
        stz     SH_K
@c:     lda     SH_K
        sta     $1d
        asl                             ; x = 106 + 26 * k
        sta     $1f
        asl2
        adc     $1f
        sta     $1f                     ; 10 k
        lda     SH_K
        asl4
        adc     $1f
        adc     #106
        sta     $1f
        lda     #67
        sta     $20
        jsr     ShMember
        inc     SH_K
        lda     SH_K
        cmp     #5
        bne     @c
        rts

StFaceOam:
        .byte   14,12,FACE_TILE,$34, 30,12,FACE_TILE+2,$34
        .byte   14,28,FACE_TILE+$20,$34, 30,28,FACE_TILE+$22,$34

; ------------------------------------------------------------------------------

; [ Fat Chocobo: from fat_choco.asm FatChocoMain ]

FatMenu9:
        jsr     FtRun
        rtl

FtRun:
        lda     #1
        sta     SH_FAT
        stz     FT_LIST
        lda     #SHM_SELL
        sta     SH_MODE
        lda     #14
        sta     SH_LINE
        lda     #0
        jsr     StStart
        jsr     ShNow
        jsr     FtHello
        jsr     FtDraw
        jsr     StFadeIn
@loop:  jsr     ShFrame
        lda     FT_LIST
        bne     @list
        jsr     FtBar
        bcc     @loop
        stz     SH_FAT
        rts
@list:  jsr     FtList
        jsr     ShMarkNext
        bra     @loop

; his first words: the whistle where he cannot be called, or hello
FtHello:
        stz     FT_MSG
        lda     $1a88
        beq     :+
        lda     $1a02
        bne     :+
        inc     FT_MSG
:       rts

; [ the page ]

FtDraw:
        jsr     StWindows
        ldy     #.loword(FtListWindow)
        jsr01   DrawWindow
        ldy     #.loword(ShDescWindow)
        jsr01   DrawWindow
        ldx     #FtTexts - S9Texts
        jsr     S9Labels
        jsr     FtSay
        lda     #3
        sta     E9_DIRTY
        lda     FT_LIST
        beq     :+
        lda     #SH_ROWS
        jsr     ShBagRows
        jmp     ShLook
:       rts

FtShow: jsr     FtDraw
        jsr01   ResetSprites
        jsr     FtSprites
        jmp     ShSend

; [ what he says ]

FtSay:
        ldx     #bg_pos 7,4
        lda     #22
        jsr     E9Blank
        lda     FT_MSG
        phx
        jsr     I9SlotX
        lda     #1
        tsb     E9_DIRTY
        longa
        lda     f:FtMsgs,x
        tay
        plx
        shorta
        jmp     E9Str

; [ the rows of the list again ]

FtRows:
        ldx     #bg_pos 2,14
@r:     lda     #28
        jsr     E9Blank
        longa
        txa
        clc
        adc     #64
        tax
        shorta
        cpx     #bg_pos 2,22
        bne     @r
        lda     #SH_ROWS
        jsr     ShBagRows
        jmp     ShLook

; [ Deposit / Withdraw; carry set to leave ]

FtBar:
        lda     $01
        and     #JOY_UP|JOY_DOWN
        beq     :+
        lda     SH_BAR
        eor     #1
        sta     SH_BAR
:       lda     $01
        and     #JOY_B
        beq     :+
        sec
        rts
:       lda     $00
        and     #JOY_A
        beq     @x
        ldx     #$1340                  ; (his store in order, as the SNES)
        jsr01   SortItems
        stz     SH_POS
        stz     SH_TOP
        inc     FT_LIST
        lda     SH_BAR
        clc
        adc     #2
        sta     FT_MSG
        ldx     #$1440
        lda     SH_BAR
        bne     :+
        lda     #48
        bra     :++
:       ldx     #$1340
        lda     #126
:       stx     SH_BASE
        sta     SH_CNT
        ldx     #$ffff
        stx     SH_LAST
        jsr     FtShow
@x:     clc
        rts

; [ the list ]

FtList:
        jsr     ShMove
        beq     @a
        lda     #SH_ROWS
        jsr     ShFollow
        bcs     :+
        jmp     ShLook
:       jmp     FtRows
@a:     lda     $00
        and     #JOY_A
        beq     @b
        ldx     SH_ID
        beq     @no
        lda     SH_BAR
        beq     @give
        jmp     FtTake
@give:  jsr     ShSells                 ; what shops refuse, he does too
        bcs     FtGive
@no:    jsr01   ErrorSfx
        rts
@b:     lda     $01
        and     #JOY_B
        beq     :+
        stz     FT_LIST
        ldx     #0
        stx     SH_ID
        jsr     ShMarks
        jsr     FtHello
        jmp     FtShow
:       rts

; [ the cursor's pile to his store: to one of its kind that has room, or a
;   free place ]

FtGive:
        lda     SH_POS
        jsr     I9SlotX                 ; the bag's pair
        ldy     #0
@s:     lda     a:$1340,y
        beq     @put
        jsl     FatSame
        bcs     @put
        iny2
        cpy     #126 * 2
        bne     @s
        lda     #5
        bra     FtError
@put:   lda     a:$1440,x
        sta     a:$1340,y
        jsl     FatPut
        sta     a:$1341,y
        stz     a:$1440,x
        stz     a:$1441,x
        jmp     FtRows

FtTake:
        ldy     #0                      ; a free place in the bag
:       lda     a:$1440,y
        beq     FtTook
        iny2
        cpy     #96
        bne     :-
        lda     #4
FtError:
        sta     FT_MSG
        jsr     FtSay
        jsr01   ErrorSfx
        rts
FtTook: lda     SH_POS
        jsr     I9SlotX
        longa
        lda     a:$1340,x
        sta     a:$1440,y
        stz     a:$1340,x
        shorta
        jmp     FtRows

; [ hands, arrows ]

FtSprites:
        jsr     StSprites
        lda     SH_BAR
        asl4                            ; lines 8, 10
        clc
        adc     #63
        xba
        lda     #8
        tax
        ldy     #$0300
        lda     FT_LIST
        beq     :+
        ldy     #$0304
        jsr     ShBlink3
        beq     @list
:       jsr01   DrawCursor
@list:  lda     FT_LIST
        bne     :+
        rts
:       jsr     ShRow
        sec
        sbc     SH_TOP
        asl4
        clc
        adc     #14 * 8 - 1
        xba
        lda     SH_POS
        lsr
        lda     #8
        bcc     :+
        lda     #120
:       tax
        ldy     #$0300
        jsr01   DrawCursor
        lda     SH_TOP
        beq     :+
        lda     #100
        ldx     #$b100
        ldy     #$0480
        jsr     ShArrow
:       lda     SH_CNT
        lsr
        sec
        sbc     #SH_ROWS + 1
        cmp     SH_TOP
        bcc     :+
        lda     #176
        ldx     #$3100
        ldy     #$0484
        jsr     ShArrow
:       rts

FtTexts:
        .word   bg_pos 7,2, .loword(FtSName)
        .word   bg_pos 3,8, .loword(FtSDeposit)
        .word   bg_pos 3,10, .loword(FtSWithdraw)
        .word   $ffff
FtMsgs: .word   .loword(FtS1), .loword(FtS2), .loword(FtS3), .loword(FtS4)
        .word   .loword(FtS6), .loword(FtS5)
FtSName:        .byte   FT9_NAME_STR,0
FtS1:           .byte   FAT_CHOCO_MSG1_STR,0
FtS2:           .byte   FAT_CHOCO_MSG2_STR,0
FtS3:           .byte   FAT_CHOCO_MSG3_STR,0
FtS4:           .byte   FAT_CHOCO_MSG4_STR,0
FtS5:           .byte   FAT_CHOCO_MSG5_STR,0
FtS6:           .byte   FAT_CHOCO_MSG6_STR,0
FtSDeposit:     .byte   FT9_DEPOSIT_STR,0
FtSWithdraw:    .byte   FT9_WITHDRAW_STR,0

; ------------------------------------------------------------------------------

; [ Namingway: from namingway.asm ]

NameMenu9:
        jsr     NmRun
        rtl

NmRun:
        lda     #2
        sta     SH_FAT
        stz     NM_MODE
        stz     NM_KEYS
        stz     NM_LOW
        stz     NM_WHO
        lda     #1
        jsr     StStart
        lda     #4                      ; (the first one there is)
        sta     NM_WHO
        jsr     NmNext
        jsr     NmDraw
        jsr     StFadeIn
@loop:  jsr     ShFrame
        lda     NM_MODE
        beq     @who
        dec
        beq     @keys
        lda     $00                     ; goodbye: A
        and     #JOY_A
        beq     @loop
        stz     SH_FAT
        rts
@who:   jsr     NmWho
        bra     @loop
@keys:  jsr     NmKeys
        bra     @loop

; [ the next / previous character; its name to NM_NAME ]

NmNext: lda     NM_WHO
        inc
        cmp     #5
        bcc     :+
        lda     #0
:       sta     NM_WHO
        jsr     NmThere
        beq     NmNext
        bra     NmGet
NmPrev: lda     NM_WHO
        dec
        bpl     :+
        lda     #4
:       sta     NM_WHO
        jsr     NmThere
        beq     NmPrev
        ; fall through

; [ NM_NAME, NM_LEN = the character's name; who steps ]

NmGet:
        jsr     NmAt
        ldy     #0
:       lda     a:$1500,x
        sta     NM_NAME,y
        inx
        iny
        cpy     #6
        bne     :-
; the length: up to the last letter
NmCount:
        ldx     #6
:       lda     NM_NAME-1,x
        cmp     #$ff
        bne     :+
        dex
        bne     :-
:       txa
        sta     NM_LEN
        ldx     #4
:       stz     SH_MARK,x
        dex
        bpl     :-
        lda     NM_WHO
        longa
        and     #$00ff
        tax
        shorta
        lda     #4
        sta     SH_MARK,x
        rts

NmThere:
        lda     NM_WHO
        jsr01   GetCharID
        rts

; x = the place of the character's name: 6 * name number
NmAt:
        jsr     NmThere
        dec
        longa
        and     #$003f
        tax
        lda     f:CharNameTbl,x
        and     #$00ff
        asl
        sta     E9_TMP
        asl
        adc     E9_TMP
        tax
        shorta
        rts

; [ whose name ]

NmWho:
        lda     $01
        and     #JOY_LEFT
        beq     :+
        jsr     NmPrev
        jmp     NmShowName
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        jsr     NmNext
        jmp     NmShowName
:       lda     $00
        and     #JOY_A
        beq     :+
        lda     #1
        sta     NM_KEYS
        stz     NM_COL
        stz     NM_ROW
        stz     NM_TOP
        stz     NM_LOW
        bra     NmGo
:       lda     $05                     ; (as pressed: not in the menu's map)
        and     #JOY_START
        beq     :+
        lda     #2
NmGo:   sta     NM_MODE
        jsr     NmDraw
        jsr01   ResetSprites
        jsr     NmSprites
        jmp     ShSend
:       rts

; [ the letters ]

NmKeys:
        lda     $05                     ; (as pressed: the menu's map makes B of
        and     #JOY_SELECT             ; SELECT and nothing of START)
        beq     :+
        jmp     @s
:       lda     $05
        and     #JOY_START
        beq     :+
        jmp     @e
:       lda     $01
        and     #JOY_UP
        beq     :+
        lda     NM_ROW
        beq     :+
        dec     NM_ROW
        bne     :+
        stz     NM_TOP
        jsr     NmLetters
:       lda     $01
        and     #JOY_DOWN
        beq     :+
        lda     NM_ROW
        cmp     #5
        beq     :+
        inc     NM_ROW
        cmp     #4
        bne     :+
        lda     #1
        sta     NM_TOP
        jsr     NmLetters
:       lda     $01
        and     #JOY_LEFT
        beq     :+
        lda     NM_COL
        beq     :+
        dec     NM_COL
:       lda     $01
        and     #JOY_RIGHT
        beq     :+
        lda     NM_COL
        cmp     #9
        beq     :+
        inc     NM_COL
:       lda     $00
        and     #JOY_L
        beq     :+
        stz     NM_LOW
        jsr     NmLetters
:       lda     $00
        and     #JOY_R
        beq     :+
        lda     #1
        sta     NM_LOW
        jsr     NmLetters
:       lda     $00
        and     #JOY_A
        beq     @b
        lda     NM_ROW
        jsr     NmLetter
        cmp     #$ff
        bne     :+
        jsr01   ErrorSfx
        rts
:       pha
        lda     NM_LEN                  ; (full: the last one changes)
        cmp     #6
        bcs     :+
        inc     NM_LEN
:       lda     NM_LEN
        longa
        and     #$00ff
        tax
        shorta
        pla
        sta     NM_NAME-1,x
        bra     NmShowName
@b:     lda     $01
        and     #JOY_B
        beq     @x
        lda     NM_LEN
        beq     @x
        longa
        and     #$00ff
        tax
        shorta
        dec     NM_LEN
        lda     #$ff
        sta     NM_NAME-1,x
        bra     NmShowName
@s:     jsr     NmAt                    ; the default name
        ldy     #0
:       lda     f:CharName,x
        sta     NM_NAME,y
        inx
        iny
        cpy     #6
        bne     :-
        jsr     NmCount
        bra     NmShowName
@e:     lda     NM_LEN                  ; (a name needs a letter)
        beq     @x
        jsr     NmAt
        ldy     #0
:       lda     NM_NAME,y
        sta     a:$1500,x
        inx
        iny
        cpy     #6
        bne     :-
        lda     #0
        jmp     NmGo
@x:     rts

; [ the name in its window ]

NmShowName:
        ldx     #0
        ldy     #0
:       lda     NM_NAME,x
        sta     $b600 + bg_pos 3,9,y
        inx
        iny2
        cpx     #6
        bne     :-
        lda     #1
        tsb     E9_DIRTY
        rts

; [ the letter of row a, column NM_COL ]

NmLetter:
        sta     E9_TMP                  ; row * 10 + column
        asl2
        clc
        adc     E9_TMP
        asl
        adc     NM_COL
        longa
        and     #$00ff
        tax
        shorta
        lda     f:NmAlpha,x
        pha
        lda     NM_LOW
        beq     :+
        pla
        cmp     #$42
        bcc     @r
        cmp     #$5c
        bcs     @r
        adc     #$5c - $42              ; (c clear)
@r:     rts
:       pla
        rts

; [ the five rows shown ]

NmLetters:
        lda     NM_COL
        pha
        stz     SH_K
        ldx     #bg_pos 3,15
@r:     stz     NM_COL
@c:     phx
        lda     SH_K
        clc
        adc     NM_TOP
        jsr     NmLetter
        plx
        sta     $b600,x
        inx4
        inc     NM_COL
        lda     NM_COL
        cmp     #10
        bne     @c
        longa
        txa
        clc
        adc     #128 - 40
        tax
        shorta
        inc     SH_K
        lda     SH_K
        cmp     #5
        bne     @r
        pla
        sta     NM_COL
        lda     #1
        tsb     E9_DIRTY
        rts

; [ the page ]

NmDraw:
        jsr     StWindows
        ldy     #.loword(NmKeysWindow)
        jsr01   DrawWindow
        ldy     #.loword(NmHelpWindow)
        jsr01   DrawWindow
        lda     NM_KEYS
        beq     :+
        jsr     NmLetters
        ldx     #NmTShift - S9Texts
        jsr     S9Labels
:       ldx     #NmTBye - S9Texts
        lda     NM_MODE
        beq     @who
        dec
        bne     @t
        ldx     #NmTKeys - S9Texts
        bra     @t
@who:   ldx     #NmTWho - S9Texts
@t:     jsr     S9Labels
        jsr     NmShowName
        lda     #3
        sta     E9_DIRTY
        rts

; [ the buttons (each frame, as all the sprites here) ]

NmButtons:
        ldx     #117 << 8 | 192
        ldy     #.loword(B9L_A)
        jsr     B9BtnXY
        lda     NM_MODE
        dec
        bne     :+
        ldx     #133 << 8 | 192
        ldy     #.loword(B9L_B)
        jsr     B9BtnXY
        ldx     #$6708                  ; the letters' window's top corners
        ldy     #.loword(B9L_L)
        jsr     B9BtnXY
        ldx     #$67a8
        ldy     #.loword(B9L_R)
        jsr     B9BtnXY
:       jmp     B9BtnForget

; [ hands, the line under the next letter ]

NmSprites:
        jsr     StSprites
        jsr     NmButtons
        lda     NM_WHO                  ; the hand at the character
        asl
        sta     E9_TMP
        asl2
        adc     E9_TMP
        sta     E9_TMP
        lda     #72
        xba
        lda     NM_WHO
        asl4
        adc     E9_TMP
        adc     #106 - 17
        tax
        lda     NM_MODE
        dec
        beq     @keys
        ldy     #$0300
        jsr01   DrawCursor
        rts
@keys:  ldy     #$0304
        jsr     ShBlink3
        beq     :+
        jsr01   DrawCursor
:       lda     NM_ROW                  ; at the letter
        sec
        sbc     NM_TOP
        asl4
        clc
        adc     #15 * 8 - 1
        xba
        lda     NM_COL
        asl4
        clc
        adc     #3 * 8 - 16
        tax
        ldy     #$0300
        jsr01   DrawCursor
        lda     SH_T                    ; the line: 16 frames on, 16 off
        and     #$10
        beq     :+
        lda     NM_LEN
        cmp     #6
        bcc     *+4
        lda     #5
        asl3
        clc
        adc     #3 * 8
        sta     $0488
        lda     #9 * 8 + 1
        sta     $0489
        lda     #$78
        sta     $048a
        lda     #$33
        sta     $048b
:       lda     NM_TOP                  ; more letters
        beq     :+
        lda     #100
        ldx     #$b100
        ldy     #$0480
        jmp     ShArrow
:       lda     #216
        ldx     #$3100
        ldy     #$0484
        jmp     ShArrow

; the letters: ten a row, $ff none
NmAlpha:
        .byte   $42,$43,$44,$45,$46,$80,$81,$82,$83,$84
        .byte   $47,$48,$49,$4a,$4b,$85,$86,$87,$88,$89
        .byte   $4c,$4d,$4e,$4f,$50,$ff,$ff,$ff,$ff,$ff
        .byte   $51,$52,$53,$54,$55,$c4,$c5,$c2,$c7,$8a
        .byte   $56,$57,$58,$59,$5a,$c6,$c1,$c8,$ff,$ff
        .byte   $5b,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff,$ff

NmTWho: .word   bg_pos 7,2, .loword(NmSWho1)
        .word   bg_pos 7,4, .loword(NmSWho2)
        .word   bg_pos 25,15, .loword(NmSConfirm)
        .word   bg_pos 24,21, .loword(NmSStart)
        .word   bg_pos 24,23, .loword(NmSCancel)
        .word   $ffff
NmTKeys:
        .word   bg_pos 25,15, .loword(NmSConfirm)
        .word   bg_pos 25,17, .loword(NmSDelete)
        .word   bg_pos 24,19, .loword(NmSSelect)
        .word   bg_pos 24,20, .loword(NmSDefault)
        .word   bg_pos 24,22, .loword(NmSStart)
        .word   bg_pos 24,23, .loword(NmSEnd)
        .word   $ffff
NmTBye: .word   bg_pos 7,2, .loword(NmSBye)
        .word   bg_pos 25,15, .loword(NmSConfirm)
        .word   $ffff
NmTShift:
        .word   bg_pos 6,25, .loword(NmSShift)
        .word   $ffff

NmSWho1:        .byte   NM9_WHO1_STR,0
NmSWho2:        .byte   NM9_WHO2_STR,0
NmSBye:         .byte   NM9_BYE_STR,0
NmSConfirm:     .byte   NM9_CONFIRM_STR,0
NmSCancel:      .byte   SV9_CANCEL_STR,0
NmSDelete:      .byte   NM9_DELETE_STR,0
NmSDefault:     .byte   NM9_DEFAULT_STR,0
NmSEnd:         .byte   NM9_END_STR,0
NmSShift:       .byte   NM9_SHIFT_STR,0
NmSSelect:      .byte   NM9_SELECT_STR,0
NmSStart:       .byte   NM9_START_STR,0
.popseg

; bank $01: the windows
StFaceWindow:   def_window 1,0,28,5
StBarWindow:    def_window 1,7,9,4
StPartyWindow:  def_window 12,7,17,4
FtListWindow:   def_window 1,13,28,8
NmKeysWindow:   def_window 1,13,20,13
NmHelpWindow:   def_window 23,13,6,13
