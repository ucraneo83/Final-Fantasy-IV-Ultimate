# Achievements (P8): done 2026-12-22 (w45)

As FF6 Ultimate's (its src/ex/achieve_ex.asm, src/menu/achieve.asm): Master
first; nothing pops up; kept per save (docs/notes/sram9.md); listed from the
main menu where Advance has Quicksave (between Config and Save), five a page,
each with an icon from the game's art (colour once unlocked, grey before), the
chosen one's description below.

- `tools/achievements.txt`: the list (name, description, check, icon): edit it
  to change them (another order or meaning: another ACH_VERSION).
- `tools/gen_achievements.py`: texts, what each check needs (monster ids by
  name, the spells learned by level and by the story, 80% of the 403
  treasures and of the 253 bestiary entries), the icons.
- `ex/achieve9.asm`: the checks. All when the list opens; what may pass
  before that (a place, gil, an item, who is in the party) at each tile
  (Dash9) and one world frame in 16 (DrawPlayerWorld), one a time.
- `menu/achieve9.asm`: the screen, the icons in the portraits' place.
- Left out for the grind (user: not level 99): the four summons monsters drop,
  the Adamant Armor, the whole bestiary, level 99 (60).
- Tests: achievements.py (each one step short of it and with it, all of them,
  older saves), boss_kills.py (each boss fought: its kill counts).

The list is ours: the Steam lists belong to other versions (3D remake, Pixel
Remaster).

| # | Name | For | Checked from |
|---|---|---|---|
| 1 | FINAL FANTASY IV Master | You unlocked all achievements. | none |
| 2 | The Light Within | Cecil cast off the darkness and became a paladin. | class 9 |
| 3 | Welcome Back, Rydia | Rydia came back from the Land of Summons, grown up. | class 11 |
| 4 | Prince of Eblan | Edge joined your party. | class 12 |
| 5 | Fly Me to the Moon | You set foot on the Moon. | world 2 |
| 6 | The Last Lunarian | FuSoYa joined your party. | class 13 |
| 7 | Four Fiends Fallen | You defeated the four Elemental Archfiends. | kills Scarmiglione@166,Cagnazzo,Barbariccia,Rubicante |
| 8 | Light Over Darkness | You defeated Zeromus and finished the game. | switches cleared |
| 9 | Friend of the Summons | Rydia learned every summon but those that monsters drop. | spells summons |
| 10 | Master of Black Magic | Rydia learned all black magic. | spells black |
| 11 | Master of White Magic | Rosa learned all white magic. | spells white |
| 12 | Way of the Ninja | Edge learned all ninjutsu. | spells ninjutsu |
| 13 | Ghost of Baron | You defeated Odin under Baron Castle. | kills Odin |
| 14 | The King and Queen | You passed the tests of Asura and Leviathan. | kills Asura,Leviathan |
| 15 | Mega Flare Survivor | You passed the test of Bahamut. | kills Bahamut |
| 16 | Reforged | You obtained the holy sword Excalibur. | item Excalibur |
| 17 | Tickled Pink | You defeated a Flan Princess. | kills Flan Princess |
| 18 | Treasure Hunter | You opened more than 80% of all treasure chests. | treasures |
| 19 | Millionaire | You held 1 million gil. | gil 1000000 |
| 20 | Monster Scholar | You filled more than 80% of the bestiary. | bestiary |
| 21 | Peak of Power | One of your party reached level 60. | level 60 |
| 22 | Meet the Makers | You found the developers' room in the Dwarf Castle. | map 0x129 |
| 23 | New Faces | You called old friends back to your party. | event 1 |
| 24 | Trial by Cave | You won a weapon in the Cave of Trials. | anyswitch cot |
| 25 | Giant Slayer | You defeated Brachioraidos in the Lunar Ruins. | kills Brachioraidos |
| 26 | Lunar Trials | All your friends finished their trials in the Lunar Ruins. | switches trials |
| 27 | True Darkness | You defeated the true Zeromus of the Lunar Ruins. | kills Zeromus EG |
