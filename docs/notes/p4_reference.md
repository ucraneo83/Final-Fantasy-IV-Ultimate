# P4 reference: game facts checked against the decoded GBA data

These facts come from a published GBA walkthrough supplied by the user
(2026-12-08), summarized in our own words. Nothing is copied from it. Each fact
was checked against the GBA ROM data, or is marked as still to check.

## Cave of Trials (GBA maps 423-432)

- **Unlock.** After the Giant of Babel the party can be changed in Mysidia's
  Hall of Prayers (GBA map 110, scripts 471/472). The elder then mentions a
  new path on Mt. Ordeals, which opens the entry on map 423.
- **Chests on B1-B7.** These match the treasure sets decoded from the ROM
  exactly (see `field_formats.md`), which confirms 425 = B1 ... 431 = B7.
- **B8 (432).**
  - Two pads: the left one is a save point, the right one returns to the
    surface (warp to 423).
  - Five gates. Each boss gives its character's weapon, but only if that
    character is in the party:

    | Character | Boss | Weapon |
    |---|---|---|
    | Yang | Storm Dragon | Hand of the Gods |
    | Cid | Death Mech | Thor's Hammer |
    | Palom | Master Flan (with 2 Black Flan + 2 White Mousse) | Triton's Dagger |
    | Porom | T-Rex | Seraphim's Mace |
    | Edward | Gigas Worm | Apollo's Harp |

  - These are formations 719-723 (op 7F in script 1127).
- **Encounters.** Late-game monsters (Evil Dreamer ... Chimera Brain). This
  matches the decoded formations 322-364 plus 715/716/718.

## Lunar Ruins (GBA maps 351-422 and more)

- **Unlock and layout.** Opens after Zeromus. It is a deep dungeon of about 50
  floors with these floor types: plain floors, trial floors, puzzle floors and
  "floors of remembrance" (copies of older areas).
- **Random content.** Brachioraidos (formation with the Hero's Shield drop)
  appears on a random floor.
- **Trial access.** A character's trial opens only if that character was in
  the party when Zeromus was beaten. For the twins, one twin is enough, but
  both must be present for their trial.
- **Trial order:** Monk, Bard, Summoner, Paladin, White Mage, Ninja, Engineer,
  Dragoon, Twin Mages.
- **Correction to the map survey.** GBA has no FuSoYa trial. Hub 418 leads to
  map 419 (35×60, a long corridor), which is Yang's trial: eight waves of
  monks, then Lunar Titan.
- **Trial map ids, by hub:**

  | Hub | Maps | Trial |
  |---|---|---|
  | 351 | 352-360 | Kain |
  | 361 | 362-376 | Cecil |
  | 377 | 378-383 | Cid |
  | 384 | 385-389 | Edge |
  | 390 | 391-396 | Edward |
  | 397 | 398-412 | Palom and Porom |
  | 413 | 414-415 | Rosa |
  | 416 | 417 | Rydia |
  | 418 | 419 | Yang |

- **Trials.** Each trial gives a Grimoire (LT, LS, LD, LO, LA, LI, LR, LB,
  LL), an item, and on some trials a command upgrade. Repeating a trial gives
  a different reward.

  | Character | Trial | Boss | Reward | Command upgrade |
  |---|---|---|---|---|
  | Yang | Monk waves | Lunar Titan | Discipline Armlet | Power becomes Deadly (×3) |
  | Edward | Free the Specters with the Requiem Harp | Lunar Shiva | Harmonious Ring | Sing becomes Chant (Protect + Shell) |
  | Rydia | Child again, loses Ifrit/Shiva/Ramuh/Titan; beat each to win them back | Lunar Dragon | Mist Ring | – |
  | Cecil | 5 of 11 random virtue tests | Lunar Odin | Chest scales with tests passed: Scrap Metal, Dark Sword, Shadow Blade, Caliburn, Flandango, Lightbringer | – |
  | Rosa | Timed: cure 13 villagers, 4 of them monsters | Lunar Asura | Prize by count, up to the White Ring | Pray becomes Miracle |
  | Edge | Castle with keys from Palace Guards, switches, cracked floors | Lunar Ifrit | Hanzo Gloves | Steal becomes Plunder |
  | Kain | Solo; a night investigation in Baron | Lunar Bahamut | Dragoon Gloves, Abel's Lance | – |
  | Cid | Timed airship ferry: Mysidia 1:30, Troia 0:60, Fabul 0:45, Kaipo 0:35, Agart 0:30 | Lunar Ramuh | Fiery Hammer if all arrive in time | – |
  | Palom and Porom | Split paths, swapped with L/R; Mini/Toad/Pig/Float panels | Lunar Leviathan | 2 Twin Stars (Double Meteor) | – |

- **End.** Zeromus EG sits at the bottom, with a save point before it.
- **Shops.** The ruins have shops not found elsewhere: GBA shop ids 36-42, step A5.

## Still to check in the ROM

- The flags for "beat Zeromus with character X" and the per-trial flags.
- The random floor order (how the ruins pick floors).
- The command upgrades (Deadly, Chant, Miracle, Plunder): these are battle
  mechanics, a step to add to the plan after A4.
- The walkthrough says the GBA graphics come from the WonderSwan Color
  version. That bears on the sprite question: character and field sprites may
  differ from the SNES ones. Compare once they are located in the ROM.
