# Save RAM extension (FF4 Ultimate)

32 KB of save ram (header $05; ex/sram9.asm), chosen by the user so that
the GBA's party change and later extras can keep their data.

| SRAM | Use |
|---|---|
| $70:0000-$1FFF | the four save slots: $1000-$17FF each, as vanilla |
| $70:2000-$3FFF | each slot's 2 KB extension |
| $70:4000-$47FF | the live extension (EXT9), read and written in place |

Save (menu/save.asm) copies the live extension to the slot's; loading a
slot (menu/load.asm `_01977f`) copies it back, or clears it when the slot
has none (+$7FE = $1BE4 marks one: saves from older builds); a new game
clears it.

Live extension layout:

| Offset | Size | Use |
|---|---|---|
| +$000 | $400 | reserve character records by character id (16 x $40, the party record format of $1000): the Hall of Prayers party change |
| +$400 | $3FE | free (bestiary, trial records, music player, ...) |
| +$7FE | 2 | $1BE4 when saved |
