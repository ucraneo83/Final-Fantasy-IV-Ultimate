# FF4 Ultimate: play-test checklist (W2)

The goal of this round: play the main story from the opening to the ending
and report what is wrong or missing compared with FF4 Advance. The base
game itself is the SNES game (verified byte for byte), so look at what the
Advance port changed or added.

## Files

- `ff4u_dash.sfc`: the ROM (CRC32 `54FF8D97`: the W2 build plus the dash).
- `ff4u_dash.msu` and `ff4u_dash-<track>.pcm`: the PSP movies for MSU-1. They
  must sit next to the ROM, named like it. Any emulator with MSU-1 works
  (snes9x 1.60+, bsnes, Mesen). Without them the game plays normally, just
  without movies.

## How to report

For each problem: where (town or dungeon, or the battle and its monsters),
what you saw (a screenshot helps most), and what Advance shows there if you
know it. A save state or a save file next to the spot saves a lot of time.

## What to look at

| # | Where | What should happen |
|---|---|---|
| 1 | Power-on | The PSP opening movie plays with sound; Start skips it (release Start first); the title follows. |
| 2 | All dialogue | The Advance English script, in the Advance font, with the Advance names (Cecil, Rosa, Rydia, Edward, Yang, Palom, Porom, Edge, FuSoYa...). Long lines must not run off the window; pages must not cut words. |
| 3 | Menus | Advance item, spell, equipment and class names in full, in the Advance font: items, magic, equipment, status, order, save, shops, Namingway, Fat Chocobo. |
| 4 | Battle | Advance names and messages; monster names in full. Battle backgrounds are the Advance pictures: look for garbage tiles, seams or wrong colours, mostly in boss battles and battles with several kinds of monsters. |
| 5 | Shops | The Advance stock and prices. New Advance items show their full names. Four SNES shops (3, 12, 25, 32) have no equal Advance shop: if a shop's stock looks wrong, say which town. |
| 6 | Maps | Most maps use the Advance art. 67 still use the SNES art (known); report any map whose tiles look broken or mixed. |
| 7 | Movies (MSU-1) | Each scene below plays its PSP movie instead of the SNES cutscene, then the story goes on. Report a movie that plays at the wrong moment, twice, or not at all, and any scene that is skipped. |
| 8 | Mysidia, Hall of Prayers, after the Giant of Babil | Stepping into the altar room opens the party menu (Kain, Rosa, Rydia, Edge, Cid, Yang, Edward, Palom, Porom): A moves a character in or out, B leaves. Characters keep their level and equipment. Returning characters who were never with you come back at the SNES levels (Advance's returning levels: not done). |
| 9 | Towns and dungeons | Dash, on by default as in Advance: the party moves twice as fast without a button (8 frames a tile; Advance 7). Not on the world map, not in scripted moves. The Config row to turn it off is not there yet. |
| 10 | Ending | The ending plays to the end with its two movies (solar system, the moon departs). |

Movies, in story order:

| Scene | Movie |
|---|---|
| Travel to the Tower of Zot | ZOT |
| Leviathan attacks the ship | Leviathan |
| The Magma Rock opens the hole at Agart | Volcano |
| Tanks against the Red Wings, underworld | Crash (placement to confirm) |
| Cid's bomb seals the underworld passage | Cid |
| The Lunar Whale rises (Mysidia) | LunarWhale |
| The Lunar Whale flies to the moon and back | moon / Earth |
| The Falcon drills its way up | Drill |
| The Giant of Babil (three parts) | Bubil 1-3 (placement to confirm) |
| To the moon after the Giant | moon |
| Ending | Misidia (solar system), END (the moon departs) |

## Not done yet (no need to report)

- The Advance Config options (B Button Dash row included), the Advance menu layout, the bestiary,
  the Music Room, the toad / pig / mini sprites, the four Advance bug fixes
  (W3).
- Cave of Trials (Mt. Ordeals) and the Lunar Ruins: the character trials of
  Kain, Edge, Edward, Palom and Porom, Rydia and Yang pass their tests;
  Cecil, Cid and Rosa, the event floors, the Ruins' shops and Zeromus EG are
  not finished (W6-W8).
- World map sprites and vehicles keep the SNES look (W5).
