# Save RAM extension (FF4 Ultimate)

32 KB of save ram (header $05; ex/sram9.asm), chosen by the user so that
the GBA's party change and later extras can keep their data.

| SRAM | Use |
|---|---|
| $70:0000-$1FFF | the four save slots: $1000-$17FF each, as vanilla |
| $70:2000-$3FFF | each slot's 2 KB extension |
| $70:4000-$47FF | the live extension (EXT9), read and written in place |
| $70:4802-$4803 | CLR9_ANY: $A5 $5A once a cleared game was saved (menu/save9.asm; for the Music Player in Extra) |
| $70:4800-$4801 | LAST9: the last save written (1-4) and its complement (menu/save9.asm: the Load screen opens there) |
| $70:5000-$59FF | the people and scripts of a new map (ex/vm9.asm VM_RAM; nothing to keep in a save) |
| $70:5A00-$5BFF | Cid's trial: the way out, the world's colours in a flash (ex/cid9.asm) |
| $70:5C00-$5DFF | two sets of lines of a waking ripple (ex/vm9.asm Wave) |
| $70:6000-$61FF | every colour while a scene goes white (ex/vm9.asm Whiten) |
| $70:5E00-$5E27 | the party's HP, MP and status before a mock fight (CKeephp) |

Save (menu/save.asm) copies the live extension to the slot's. At game
start (StartExt9, after the load menu; not in the slot preview, which the
save menu shares) a loaded game gets its slot's extension back, or a
clear one when the slot has none (+$7FE = $1BE4 marks one: saves from
older builds); a new game gets a clear one.

Live extension layout:

| Offset | Size | Use |
|---|---|---|
| +$000 | $400 | kept character records (16 x $40, the party record format of $1000), by character id; ids 16-21 have the places of 0-4 and 6 (ex/sram9.asm KeptOfs9), and a record counts only with its own id in it: the Hall of Prayers party change |
| +$400 | $200 | KILL9_LO: the bestiary's kills, u16 per GBA monster id 0-255 (ex/bestiary9.asm) |
| +$600 | 1 | Lunar Ruins: RUIN_SEL, the pool floor the virtual id $1DB shows (ex/field9.asm) |
| +$601 | 1 | RUIN_NEXT: RUIN_SEL once exit 0 is taken |
| +$602 | 2 | RUIN_RNG: the shuffle's random state |
| +$610 | 41 | RUIN_LIST: the run's floors (a new map's index, or $80 + pool floor) |
| +$640 | 12 | RUIN_CLIST: Cecil's trial |
| +$64C | 1 | RUIN_CPOS: the party's place in it |
| +$660 | 32 | RUIN_CHESTS: per-run chest flags of the pool floors |
| +$680 | 64 | RUIN_POOLS: the pools, shuffled |
| +$6C0 | 11 | RUIN_CUR: each pool's next entry |
| +$6E0 | 4 | RUIN_TMP: scratch |
| +$6E4 | 3 | TRIAL_OUT: a bit per character id, left the party for a trial (special $C0+n) |
| +$6E7 | 1 | TRIAL_ADD: the next $E7 is a trial's return (special $BA) |
| +$6E8 | 5 | TWIN_DEST: the other twin's map (low byte, half), x, y, facing |
| +$6ED | 1 | TWIN_PREV: L/R as last seen |
| +$6EE | 1 | TWIN_TMP |
| +$6F0 | 12 | TWIN_EVT: the swap's event (run from here, bank $70) |
| +$6FC | 9 | PATCH_MASK: the current new map's applied patches (GBA op 6E, special $72+k) |
| +$705 | 6 | P9_*: Patch9 scratch |
| +$70B | 3 | T9_SET, T9_X, T9_Y: the cell a trigger left the player on (ex/field9.asm TrigAgain9) |
| +$70E | 1 | DASH9_CFG: bit 0 = B Button Dash OFF (0 = ON, Advance's new-game default; ex/dash9.asm) |
| +$70F | 1 | DASH9_ACT: the party's speed ($ac) is the dash's |
| +$710 | 54 | KILL9_HI: kills of GBA monster ids 256-282 ($100-$13A) |
| +$746 | 4 | ACH_GOT: the achievements unlocked, bit n = the list's n (ex/achieve9.asm) |
| +$74A | 1 | ACH_VER: $A1, else they start anew (another list or order: another number) |
| +$74B | 1 | ACH_EV: things done, bit 0 the party changed at the Hall of Prayers |
| +$74C | 1 | ACH_TURN: AchStep9's next check |
| +$74D | 1 | CLR9_SLOT: after THE END, the party's next place for the doors' messages (ex/clear9.asm) |
| +$74E | 2 | CLR9_SEEN: a bit per door whose message was shown |
| +$750 | 1 | CLR9_NO: the next yes / no box starts at NO |
| +$751 | 11 | CLR9_KEEP: the map while the save page is up |
| +$75C | 1 | CLR9_RES: the page saved |
| +$75D | 1 | CID_ON: Cid's trial goes on (ex/cid9.asm) |
| +$75E | 1 | CID_GO: the town just entered |
| +$780 | 1 | CHILD9: 17 while Rydia is a child in her trial's fog (ex/vm9.asm Become) |
| +$760 | 2 | CID_WAIT: frames |
| +$762 | 29 | CID_KEEP: the vehicles ($170F-$172B) before it |
| +$790 | 14 | PLACE9: by the character's name (menu.asm CharNameTbl), the place in the party (+ 1) he left (ex/sram9.asm) |
| +$77F | $61 | free but for $780 and $790-$79D |
| +$7E0 | 8 | R9_*: roster menu scratch |
| +$7FE | 2 | $1BE4 when saved |

## $70:6800-$7FFF (made anew whenever needed, never saved)

| Address | What |
|---|---|
| $6800-$71FF | the window gradient's colours for hdma: 5 x 16 shades x 8 lines x 4 bytes (ex/grad9.asm GR9_BLK) |
| $7200-$7EFF | the menus' tables: 2 x 4 x $1A0 |
| $7F00-$7FD3 | its variables |
