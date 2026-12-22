# Achievements (P8): draft (2026-12-22)

As FF6 Ultimate's (its src/ex/achieve_ex.asm, src/menu/achieve.asm,
tools/gen_achievements.py): Master first; nothing pops up; checked from the
saved data every 32 field frames and when the list opens; kept per save; the
list is a main menu command where Advance has Quicksave (between Config and
Save): pages of five, each with an icon from the game's art (colour once
unlocked, grey before), its name, and the description of the chosen one.

Every entry is reachable in the GBA's content. The list is ours: the Steam
lists belong to other versions (3D remake, Pixel Remaster).

| # | Name | For | Checked from |
|---|---|---|---|
| 1 | FINAL FANTASY IV Master | all the others | the bits |
| 2 | The Light Within | Cecil became a paladin | his class |
| 3 | Welcome Back, Rydia | Rydia returned, grown up | her class |
| 4 | Prince of Eblan | Edge joined | roster |
| 5 | Lunar Passage | reached the Moon | world 2 |
| 6 | The Lost Lunarian | FuSoYa joined | roster |
| 7 | Four Fiends Fallen | the four Elemental Archfiends beaten | kills |
| 8 | Blue Planet | finished the game | cleared flag (E1) |
| 9 | Friend of the Summons | Rydia knows every summon, the dropped four too | spell list |
| 10 | Mistress of Black | Rydia knows all black magic | spell list |
| 11 | Mistress of White | Rosa knows all white magic | spell list |
| 12 | Way of the Ninja | Edge knows all ninjutsu | spell list |
| 13 | Ghost of Baron | beat Odin | kills |
| 14 | Queen and King | beat Asura and Leviathan | kills |
| 15 | Megaflare Survivor | beat Bahamut | kills |
| 16 | Reforged | got Excalibur | bag and hands |
| 17 | In the Pink | got the Adamant Armor (Pink Tail) | bag and bodies |
| 18 | Treasure Hunter | opened over 80% of the treasures | treasure bits |
| 19 | Millionaire | over 1 million gil | gil |
| 20 | Monster Scholar | every bestiary entry | kills |
| 21 | Peak of Power | a character at level 60 (user: not 99, the grind) | levels |
| 22 | Meet the Makers | visited the Developers' Office | map |
| 23 | New Faces | changed the party at the Tower of Prayers | roster save |
| 24 | Trial by Cave | got a weapon of the Cave of Trials | bag and hands |
| 25 | Giants' Rival | beat Brachioraidos | kills |
| 26 | Lunar Trials | finished every character's trial | trial switches |
| 27 | True Darkness | beat Zeromus EG | kills |

Needed first: E1 (cleared-game save) for 8. Save room: EXT9 +$746 ($9A free):
got 4 bytes, version 1. Main menu: nine commands (menu/menu.asm MainMenuTbl).
Tests: each condition from a made save (locked, unlocked one step short and
done), the order, the master, the list's pages; saves of older ROMs open with
what they already earned.
