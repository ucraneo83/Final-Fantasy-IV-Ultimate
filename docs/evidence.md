# FF4 Ultimate: the evidence for every picture and every sound (2026-12-31)

How each kind was laid beside Advance's, and the test that holds it. "Dot by dot": colours and places
compared by number. Details, causes and addresses: docs/audit_2026-12-21.md.

## Pictures

| Kind | How it was compared | Result | Test |
|---|---|---|---|
| Maps of the story (334 in use) | the build draws each from Advance's layers; every cell of the finished maps | Advance's; the other 49 are no places | rooms, layers, field_cells, over_bridge, world_places |
| Added maps (142) | the same | Advance's | trials_play, ruins_play, doors_play, floors |
| World maps | cell by cell | Advance's drawing, the SNES's colours nowhere | world_rows, world_places, world_menu |
| Animated ground | frame by frame | Advance's | cave_water, bg2_stream, sky |
| People, party on the map | every graphic's outline matched, every frame of the walk on screen | Advance's | sprite_frames, npc_walk, npc_pal, walk checks in every *_play |
| Vehicles, explosions, scenes with them | tiles and palettes in video memory | Advance's | vehicles, scenes in movie_back |
| Portraits | all, each form | Advance's | speakers, face_npcs, face_party |
| Battle backgrounds (21 in use) | dot by dot | Advance's, colours of some reduced to what a layer can hold | bg_ground, bbg_deck, trial_bbg |
| Party in battle | every tile against Advance's ROM (tools of 2026-12-30) | Advance's; its shadow too | party_signs, sprite_frames |
| Monsters (224 + 59) | each in a battle, tiles in video memory | 217 of the SNES's from Advance, the added ones all; 6 are people, 1 in no battle | monster_art |
| Summons, effects, weapons | filmed on Advance, frame by frame | Advance's | summons, effects, hits |
| Numbers, MISS, signs of a status | filmed, place by place | Advance's | dmg_numbers, party_signs, signs_busy |
| Windows, letters, buttons, icons, hand | tiles; every screen looked at with the longest names | Advance's; the SNES's order of the screens | menu_tiles, gradient; menu_all makes the pictures to look at (by hand, not in the suite; last looked at on w78, 2027-01-01: all of its sheets, the hand in its places of w77) |
| Title and opening film | filmed | Advance's (no ribbon) | intro_film, title_menu |
| The text as Cecil leaves Baron | dot by dot | Advance's picture | prologue, crawl |
| The telescope of Agart | dot by dot | Advance's | telescope |
| Flights to the moon and back | filmed | Advance's | flight |
| The ending: planets, staff roll, "THE END" | filmed, measured | Advance's; the credits' stars by its own rule, every star on its dot (their drawings were the same already); "THE END" by its pace | ending_scenes |
| The films (MSU-1) | - | the PSP's, in place of the scenes | movie_back |

Kept the SNES's on purpose (the maintainer's decisions): the battle transition, the size and shape of the
picture (256 x 224), and the films' places. A little larger than Advance's: the telescope's circle.

## Sounds

| Kind | How it was compared | Result | Test |
|---|---|---|---|
| Songs | which song plays where, both games' scripts | the same; the SNES's own playing of them stays | music_songs, scene_sounds |
| The 127 sounds | each recorded in both games, spectra side by side | the same effects, other instruments there | (docs/audit, "The 127 sounds") |
| Sounds of the scenes | both games' scripts, in order | Advance's in all scenes; 25 places differ for a reason named in the test | scene_sounds |
| Sounds of attacks | heard on Advance; its table 0x0F5E67 | Advance's | effects, summons, tools/dev/effect_sounds.py |
| Sounds the SNES lacks (128-149) | recorded | the nearest, or recorded anew | scene_sounds |
