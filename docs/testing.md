# FF4 Ultimate: play-test checklist (W2)

The goal of this round: play the main story from the opening to the ending
and report what is wrong or missing compared with FF4 Advance. The base
game itself is the SNES game (verified byte for byte), so look at what the
Advance port changed or added.

## Files

- `Final Fantasy IV - Ultimate.sfc`: the ROM, version w79 (CRC32
  `AB3165F2`: the changes below). The name is always this one, so that your
  saves stay with it. It was `ff4-ult.sfc` from w45 to 2026-12-26: rename a
  save made with that ROM the same way (`ff4-ult.srm` -> `Final Fantasy IV - Ultimate.srm`).
  It is an 8 MB ROM: snes9x runs it; tell us if another emulator does not.
- `Final Fantasy IV - Ultimate.msu` and `Final Fantasy IV - Ultimate-<track>.pcm`: the
  PSP movies for MSU-1. They must sit next to the ROM, named like it (rename
  `ff4-ult.msu` and `ff4-ult-<track>.pcm` if you have them). snes9x 1.60+
  plays them (Mesen 2 cannot play this ROM: it has no place for an 8 MB LoROM, black screen;
  bsnes untested). Without them the game plays normally, just without movies.

## Changed since the last ROM (w78, `0974CDE1`)

**A crash in battle** is gone. In a crowded moment (an enemy's attack on all five, most of them nearly down, a large
enemy) the game could hang with a black screen, in every build since w50.

Nothing else. **To look at:** fights with attacks on everybody; the time bars, which are drawn a moment earlier now.

## Changed in w78 (since w77, `20772386`)

**Dr. Lugae's second form** (Tower of Babil) and **the Elemental Lord as Rubicante** (Giant of Babil) have their pictures
again: from w74 to w77 only scraps of them were to be seen. Barbariccia has her own colours in that fight.

**Two encounters of the Lunar Ruins** (the Palace Guard with the Behemoth, and the next one in the list) could not be won:
every blow missed, and Rydia was not there. They can be now.

Nothing else. **To look at:** these fights.

## Changed in w77 (since w75, `99CF783F`)

**An enemy that dies** takes Advance's purples, in all 16 colours; half of them were some magic's blues and white.

**An enemy about to act** keeps its colours and only its outline lights up, twice, as on Advance (it turned into a
black figure).

**The pointing hand** stands on every menu screen as on Advance: 16 dots left of the word, level with the top of its
letters, and by the face where you choose a person. It stood a little too low, too high or too far left.

**The hand that waits** does not blink in shops any more, and blinks a little slower in Config, at the Fat Chocobo and
at Namingway's letters, as on Advance.

**Dash** no longer goes on over the world map when you run out of a town.

**The Lunar Ruins' trial doors** show Advance's open door as the party steps in, with its sound. Until now they stayed
shut in the picture. Kain's does on Advance too: he goes in alone, in a scene of his own.

**The last battle's background** comes and goes without green streaks. That was a slip of the SNES game itself: a wrong
mask in its fading of the scenery. Bright blues no longer drop too far either while a spell darkens the background.

**To look at:** an enemy as it acts and as it dies; the hand in every menu; the way out of a town at a run; Zeromus as the Crystal is used (the scenery goes dark and comes back); a trial door in the Ruins.

## Changed in w75 (since w74, `2A157784`)

**Numbers of damage and healing in battle** are Advance's: its drawing, the first digit at once and the others one
after the other, each in its own small jump, in the middle of the figure; "MISS" comes in one piece.

**The signs over a figure** (blind, mute, asleep, slow, confused, cursed, the counter of doom) are Advance's, in all
their colours, and every figure of the party has its shadow on the ground, also under who floats.

**The ending without the films:** the sun, Earth, the moons and the green planet are Advance's and go round as there,
behind the legend's verse and as the moon departs; the leaving moon comes close and passes, as on Advance.

**The credits:** Advance's stars, which open as a ring and then come 37 at a time, each at its own pace (the SNES's 80
moved in slow motion); "THE END" grows in a second, not in seven; a button there fades the picture out. The top of the
first name stood in the last line of the screen for 8 seconds before its time: gone, also in the legend's verse.

**Mt. Hobs, Mt. Ordeals, Kain in the ending:** no strip of ground over the sky at the top edge of the screen any more;
no black band there on the river before the waterfall, the airship's deck and in some caves.

**The text as Cecil leaves Baron for Mist** has Advance's picture behind it: another sky, mountains, forest, castle.

**The telescope of Agart** shows Advance's moon and stars.

All 127 sounds of the game were laid beside Advance's, one by one: the same effects in the same order. The SNES's own
are kept, as its music is: Advance plays them on other instruments, mostly duller and a little longer. The one that
differs most is `7D`, two short clicks here and a longer tone there, in two scenes.

**To look at:** any battle (numbers, signs, shadows), Cecil's way out of Baron, the telescope in Agart; the ending's
flights only show without the films (the .msu file).

## Changed in w74 (since w73, `C93CFC46`)

**The monsters.** Advance painted the SNES's own monsters and bosses anew, in 16 colours instead of 8; ours still
had the SNES's pictures, only the added monsters were Advance's. Now 217 of the 224 are Advance's (six of the others
are battle figures of people, one is in no battle that can be reached). Where a boss changes its shape (the Mist
Dragon, Octomammoth arm by arm, Mombomb, Asura's faces, the king and the queen of Eblan, Rubicante's cloak), every
shape is Advance's. About 28 are smaller than before, Zeromus and Golbez among them: that is how Advance has them;
they stand on the same ground as before. The Demon Wall is Advance's whole picture too, bricks and face down to the
same corner.

**Rydia's summons** (Chocobo, Shiva, Ifrit, Ramuh, Titan, the dragon, the Sylphs, Odin, Leviathan, Asura, Bahamut and
the four monsters she can call): the figures are Advance's now, not only the shows around them.

**Monsters made small, toads, pigs, and eggs** are Advance's too.

**Rosa, Cecil and Kain in battle:** Rosa's legs with her left arm up and the paladin's as he runs were in wrong
colours, and two tiles of Kain's. The SNES game has that too; Advance put it right.

**On a real SNES (and the emulator Mesen)** a strip of the map showed through at the left edge of every dialogue box,
on two lines. In Snes9x that was not to be seen.

**To look at:** every battle, above all the bosses who change their shape and battles with several bosses.

## Changed in w73 (since w72, `60A1518E`)

**The title:** the ribbon with ULTIMATE is gone. The title is the game's own again; its menu stays.

**Sounds of the added maps.** Advance has more sounds than the SNES; the trials and the Lunar Ruins
asked for five that are not there:

- The long fall (Edge's trial, the storm at the end of Cid's) was silent. So was the whirr in Edge's trial.
- A sound that should stop did not: the trials of Edward, Yang, Rosa, Rydia, Cid, Edge and Kain.
- The rattle of the quiz and of the shut ways in the twins' trial was not a sound at all.

**Sounds of the story.** The songs and sounds of the scenes were laid beside Advance's. The songs are the
same; in nine scenes Advance has other sounds, and now ours has them too: Yang's fight on
Mt. Hobs, the siege of Fabul, the twins and the closing walls in Baron, the Earth Crystal handed over in
Zot, Rubicante, and Zeromus's end, among others.

**The trials, entered through their doors** in one game, one after the other (each was tested by itself before):

- Kain's trial: after he looks at the body before the weapon shop, Kain was a coloured block until the map
  changed. He stands there as he should.
- Whoever comes back into the party has the place he had when he left, if it is free, as on Advance. After Kain's
  trial Rosa and Rydia had changed places. This holds for the whole story, too.

**A YES / NO question after a page with a portrait** (Cecil's trial, the broken vase): two strips of the room
showed through the text, and the YES / NO box had no lower edge and half a hand, for as long as it was open. Text
and box are whole now.

**Every menu screen was looked at again**, with the longest names and the largest numbers:

- Achievements: after some twenty rows down, the title and the first name turned into pieces of a
  description. They stay what they are now.
- Behind grey names the window's shades were a little off, a faint patch around the words. They fit now.
- The bestiary, opened from Config, showed the hand on the wrong row while it came up.
- "Found treasure." with a full bag: the question had a light stripe along its lower edge.
- The bestiary's entries: a long name or item cut small gaps into the right edge of the window.
- Equipment: the portrait of the party's fourth place was black, red and green. It has its own colours now.
- On a real SNES (and the emulator Mesen) the edge of the picture could flash brown for a moment when a menu
  changed, and the last rows of a portrait could be missing: colours and pictures were sent a little too late. In
  Snes9x that was not to be seen; there the menus should feel the same as before.

- Please check: the achievements from first to last; Equipment for every one of the five; Yang's fight on Mt. Hobs, and in the trials that no sound goes on for ever.

## Changed in w72 (since w71, `D3FF00C8`)

**The monsters choose as on Advance.** The scripts of all 224 original monsters were compared with
Advance's; 19 did something else:

- **The Demon Wall** (Sealed Cave) comes a step closer in one turn and strikes in the next. It did both
  in one turn: your gauges have more than three times as long now until it crushes you.
- Black Knight and Warrior, when the last one left, answer a blow with Curse and magic with Absorb (it
  was the other way round). Cockatrice strikes back when magic hits her.
- The last Baron Warrior fights the party, not himself. The Evil Doll answers fire, ice and lightning
  only once her Puppeteer is gone.
- Ice magic no longer costs Spirit and Soul their turn. Zemus's Mind confuses one of the party, not all.
- Grudge Puppet no longer strikes once more as it leaves the fight.
- Lunasaur, Scarmiglione (the second fight) and some confused monsters act as on Advance too.
- Cecil covers against monsters only, not against a friend who is confused, and not while he is
  magnetized. A confused character casts white magic, or black if he has no white, not both.
- Lunar Ruins, the old man's quiz: a number plate stays a plate while you stand on it (it became a
  black and white scrap, in every version).
- Please check: the Demon Wall (16 steps until it crushes you), and Cecil's Cover.

## Changed in w71 (since w70, `376A25E3`)

**The rules of battle are Advance's now.** Its own battle code and ours were run side by side on the
same fighters: every spell, attack, item and blow, and the commands. Most was the same; these were not:

- **Breath attacks and the Bomb summon did 1 damage** as soon as the attacker had 256 HP or more. They
  hit with their full force now, so some monsters (dragons above all) are more dangerous.
- A status from a weapon or a monster's blow comes less often: every blow has to pass its roll.
- Steal: 4 % for each level above the monster's, 5 to 95 %.
- Recall fails half of the time. Odin strikes one time in three, and never with a boss about.
- Esuna takes Berserk away and leaves Haste. Float also works on somebody with another status.
- Drain takes, and gives, no more than its victim has left. Sylph heals once, not twice.
- Comet hits everybody with its full force. Edge's critical hits do more damage.
- Kick does at least 1. Salve gives 12 to 19 HP each. Monsters have twice the MP.
- Please check: a dragon's breath, Steal at several levels, how often your party is put to sleep or
  poisoned by blows, Edge's critical hits.

## Changed in w70 (since w69, `FF7514D1`)

**The Hall of Prayers and the Cave of Trials can be reached.** Until now they could not, in any
version: once the Giant of Babil had fallen, Mysidia's altar led to the SNES's own Hall, where
nobody joins, and so the path on Mt. Ordeals never opened. Our tests had begun inside. Now the
whole way was played from a save: Mysidia, the change of party, the mountain, the eight floors
with every chest, the five guardians, and out again. Put right on the way:

- A friend who comes back is as he was when he left (level, HP, equipment), as on Advance. Edward
  stood there on level 5, the others on level 10. (Who left before you played this version is
  still at his first level: the older ones did not keep it.)
- The portrait of the one who waits had a hole in the face.
- The elder speaks the first time you leave after a change, as on Advance, not the second.
- The lightning at the cave's door could stop while somebody spoke: all yellow, no text to be
  seen until A was pressed. It goes on now, behind the words.
- Please check: all of that, with friends you have played with yourself.

**The Lunar Ruins, from the finished game's save to the last boss.** Walked whole as well: the moon,
the Lunar Whale, 41 floors with their chests, the bottom. Put right on the way:

- The last floor: one arrived below its platform, in the void, and could not get to Zeromus EG.
- The voice at the entrance speaks at the first visit (it never did to who had seen THE END).
- A chest that was not to be seen on one of the floors.
- Please check: the entrance after a finished game, and how far you get.

What happens outside of battle was compared with Advance's own code. Random fights, poison,
ground that hurts, potions, the Tent, level-ups and the inns' prices are the same. Three rules
were still the SNES's:

- Cure on the whole party, from the menu: it is shared by those it can heal (with two alive each
  gets half, with five a fifth). It was a quarter each, few or many.
- Cure and Raise from the menu count the character's own Spirit and Vitality, without what the
  equipment adds.
- An inn, a tent or a cottage: the friends who are not in the party rest too.
- Please check: Cure on everybody; after the Hall of Prayers, a friend left behind hurt, a night
  at an inn, and the friend called back.

## Changed in w69 (since w68, `2F95A251`)

Everything that is not in the story's way was played from its beginning to its end by script,
every step and frame looked at: the land of the summons (Asura, Leviathan), the Sylphs and
Yang, the tail collector, Odin, Excalibur, Bahamut, the Hummingways, and the last dungeon's
side rooms with their guarded weapons. All of it can be done; found on the way:

- Ground that hurts (the lava on the way to the land of the summons, the Sylph Cave's green
  ground): the map goes into blocks for a moment with each step, as on Advance. Until now its
  colours turned negative, as on the SNES. The same for walking with somebody poisoned.
- Four floors of Advance's new dungeons have such ground, and it did nothing here. It costs
  50 HP a step now, as there.
- The Sylphs around Yang: "all better now" only once he has left; until then they go on
  nursing him, as on Advance.
- Four ways back up were walls: on three floors of the last dungeon (in the lower half of
  one of them you could then only walk in a circle, or use Teleport), and from the room
  under Kaipo's inn. If you saved in one of them, load the save with this ROM: the stairs
  are open.
- Two chests in the store of Fabul's castle and one pot in Mist could not be reached: Advance
  has them a step or two away from where the SNES has them, and here they were in the wall.
  All treasures were compared: they stand where Advance has them now (eight had to move).
- Nine chests hold what they hold on Advance (they had the SNES's things): one each in Baron,
  Agart, Mt. Hobs, the Sealed Cave and one of Babil's rooms, two in Eblan's castle and two in
  another of Babil's rooms. A chest that is open already stays open.
- After the story, every town, castle, wood and side cave of both worlds was gone through once
  more by script, every chest one can get to opened. (Baron Castle's three behind the hall: the switch on the
  wall south of them opens the way, as on the SNES.)
- Please check: the lava cave, a walk while poisoned, the four Sylphs before and after the
  Giant of Babil, Fabul's store, the trophy in Baron's river.

## Changed in w68 (since w67, `3CB96BAE`)

- Whoever walks over something he can also walk under is seen now, as on Advance: the
  walkway over Baron's gate hid him (Baron's walls are in front of the people there, on
  the walkway too). All maps were gone through: the same at bridges and walkways of 12
  maps (Baron and its castle, the Underground Waterway, the Antlion's den ...)
  and on some floors of the Lunar Ruins. Under them one is hidden, as before.
- The opening film: a dark line showed at the horizon for a frame, now and then (since w67:
  the crystal's sound is sent while the film runs, a late frame kept the wrong colours).
  And the whole picture was a shade darker for one frame, just before the first text is
  full.
- Please check: walkways and bridges, over and under; the film's horizon.

## Changed in w67 (since w66, `3B12EB27`)

- The title with a new save file: the logo and the crystal were too far left, "FINAL" cut off.
  The game read its save memory before anything had been written there, and took what the
  emulator puts in a new file for a scene's ripple. It showed on a first start only (or
  after the ROM or its save got another name). A save file of any content is all right now,
  and a new game starts with all of that memory clear.
- The opening film: the crystal's glint, at its beginning and at its end, is Advance's own sound
  (it was the nearest one of the SNES's), and so is the falling chime in its middle, which was
  silent.
- The title: a ribbon with ULTIMATE under the logo, as in the other Ultimate games (our own
  drawing). It comes with the rest of the title and stays behind the menu. (Taken off again in w73.)

## Changed in w66 (since w65, `D0202272`)

- New: Advance's blue windows. Every window goes from light blue at its top to dark blue
  at its bottom: menus, dialogue boxes, the names of places, shops, battles. Measured on
  Advance, color by color. The Window Color setting works as there (R, G, B from 0 to 7;
  the first color is Advance's: R 0, G 0, B 5). A save with the old dark blue gets it too.
- New: Advance's opening film at power-on, three minutes: "Square Enix presents", text over
  a sea of clouds, scenes on the maps, with its song. Any button goes to the title. The
  title left alone for half a minute plays it again, as there. With the movie files next
  to the ROM the PSP's opening plays at power-on, as before, and this one only when the
  title waits.
- New: Config as on Advance: A on a row puts the hand on its value and explains it; A keeps
  the value, B does not. Left and right on the row still change it at once.
- New: Advance's treasure screen, when the bag is full: "Found treasure.", Take all / End,
  what each item is, a question if something would be left.
- New: with a full bag, Best Equip. says "Please equip manually." and Remove says
  "Inventory is full.". Before there was only a buzz.
- Battles in the water caves and on the way to the moon's core have the background of the
  ground you stand on: water in the water, rock beside it.
- Zeromus: the friends' prayers follow who is in your party.
- Some people had each other's lines (the pub in Tomra, the dwarves' castle, Agart, Troia's
  frog, Baron's locked shops, Edward in bed ...): as on Advance.
- Fixed: Cid's trial had the overworld's random battles whenever you walked. Advance has
  none there.
- Please check: the windows in every menu and in battle, above all while boxes open and
  close and pages turn; the opening film to its end once; the treasure screen after a
  battle with a full bag.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w65 (since w64, `FFD6C419`)

- Fixed: a spell that your Reflect throws back onto a boss counts as a hit on him: he
  answers it, and changes his form when he should (Milon, Zeromus ...). The SNES's game
  only looked at whom you had aimed at. As on Advance.
- Fixed: after Golbez in the dwarves' castle, Teleport from the throne room led to the
  Crystal he had just taken, back in its place, and past the whole Sealed Cave. This one
  is in every ROM so far, and in the SNES's game.
- Fixed: after 64 stairs and doors on foot without ever leaving, the way out led to a
  place made of rubbish. The list of floors no longer starts over.
- Fixed: in w64 most weapons struck without a sound (swords, spears, katanas, staves,
  hammers, axes): lost with Advance's new slashes. Every weapon's blow was measured on
  Advance and sounds as there; two have a sound of their own (item $29, the axe $3E).
- The sounds of the spells were measured on Advance, one by one: seven attacks have its
  other sound (Flood among them), some come before or after the first picture as there,
  and two of Edge's and the monsters' attacks that had lost their sound have it again.
- Asura on a monster (Grimoire LA): her faces and no more, as on Advance.
- Fixed: in four treasure rooms the chests looked like pots. As on Advance now: chests
  that open, pots that stay as they are.
- Please check: any boss who changes form, with Reflect on your party and spells thrown
  at yourselves; Teleport and Exit deep in a dungeon; the spells' sounds.

## Changed in w64 (since w63, `6E352FF2`)

- New: Rosa's trial, whole. A town at peace, then lights fall on it. She heals the
  wounded by speaking to them: 13 people, for Rosa's own MP (Esuna 20, Cure 3).
  The three lights around her come closer as time runs out: a little more than a
  minute and a half. Five of those who lie or stand about are no townspeople: they
  attack. How many she heals decides the gift.
- New: Cid's trial, whole. He flies people across the world map and each is in a
  hurry (80, 60, 40, 35 and 30 seconds; no clock is shown, as on Advance). Land by
  the town, walk in. Only those five towns have a way in, and there is no way back
  into the ruins before the end. All five in time: the Fiery Hammer.
- Both open as Cecil's does: a cleared game, the hero in the party, the door under
  the portrait in the Lunar Ruins.
- Fights in the Lunar Ruins, the trials and the Cave of Trials have Advance's
  background, by the floor and even the ground you stand on. Before, all of them
  had the same grey cave.
- Please check: in Rosa's trial, whether you can heal all 13 in time, and the menu
  and a fight in the middle; in Cid's, each flight, a wrong town, a save made on the
  way, and that your own airships are where you left them afterwards.
- New: the other six trials (Kain, Edward, Rydia, Yang, Palom and Porom, Edge) are
  whole too, with their people, scenes, puzzles and rewards. Before they were bare
  rooms with a battle at the end.
- New: the Cave of Trials has its village (shops, an inn, shelves of books) and its
  gates. The Lunar Ruins' floors have what Advance has on them: the merchant, the
  chests that fight, the numbers on the floor, the bombs, the dragon and the rest.
- New: the bottom of the Lunar Ruins. Zeromus EG speaks, fights and says farewell;
  before, the floor was there and nothing happened on it. The first time you enter
  the Ruins a voice tells what they are.
- New: the Hall of Prayers as on Advance once all five are together on the moon.
  Those who are not with you wait there; speak to one and choose who gives way.
  A message on the moon tells you that it is open.
- New: people's words follow who is in the party (31 of them: Rosa's mother, the
  Land of Summons, Eblan, Yang's wife ...), and so do the last scenes and the ending
  if Edward, Yang, Palom, Porom or Cid went to the core.
- The 48 new battles were each put beside Advance's: what the monsters do, their
  numbers, pictures, songs and lines. Several acted like another monster before.
- Small: the developers' sign in the dwarves' castle; walls and stairs of the
  two-level maps are Advance's cell by cell (some could be walked through).
- Please check: a trial with its hero from the door to the reward; changing members
  in the Hall, then the ending with some of the five; a full run of the Ruins.
- New: Advance's own drawings of the spells and enemy attacks (fire, ice, the wave,
  Holy, Bio, Flare, Quake's rift ...), with its colours, its light on the scenery and
  the tint on who is hit, at its speed. Reflect as on Advance: the blue wall, then the
  whole spell on the other side.
- New: the summons with Advance's shows: Shiva's icy field, Ifrit running through his
  fire, Ramuh's tree of lightning, Titan's rift, Leviathan's wave, Mega Flare ... The
  field goes black or half dark as there. Odin is the SNES's (the same on both).
- New: weapons in Advance's colours, and its slashes, claw marks, staff stars and
  hammer blows; the thrown axe and the boomerang leave their golden cut. The new
  weapons too.
- Fixed: in battle, names in the item list came out mixed ("KO er Staff") when the
  list was scrolled while other text was being written. That one is old: it was in
  every ROM so far.
- Please check: spells on several targets and on you, every summon, the phone's speed; a long
  item list in battle, scrolled fast up and down; a fight with each kind of weapon.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w63 (since w62, `F4C8A26C`)

- New: Cecil's trial in the Lunar Ruins, whole, with its people. It opens as on
  Advance: in a cleared game, with Cecil in the party, by the door under his
  portrait. A hall, then five of twelve rooms (others each time), then the throne.
  Each room is a small scene; what Cecil does there counts, and the reward at the
  throne depends on it.
- The rooms: a soldier who leaves his post to you, a creature on a bridge, a lost
  apple, a burglar, bullies in a village, a broken vase, a grave, a sleeping man
  with a golden pan, runaway chocobos, a castle under attack, a guard whose wife is
  having a baby, someone in the water.
- People walk, turn, wait and speak as on Advance, and the picture follows whom it
  follows there. They walk at the speed of the SNES's own scenes (Advance runs all
  its scenes a quarter faster).
- Please check: every room you meet, what you did and what happened; the menu and
  a battle in the middle of a room (the people must be there afterwards).

## Changed in w62 (since w61, `7F08A26F`)

- The staff roll in the ending is Advance's: its own names (the original staff
  comes at the end), flat, before the stars, at Advance's speed. It still ends
  with the song; then "THE END". Before, it was the SNES's.
- Eight short lines of Advance's own that the SNES shares between scenes:
  Edward's cries (Fabul, his duel, the Antlion's cave), Cecil in Mysidia's
  square, Cid's snores in the Dwarven Castle, the Baron Key, Yang and the
  dwarves in the ending.
- Please check: the staff roll to "THE END" and the button after it.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w61 (since w60, `EAC71FB5`)

- Advance's Music Player: on the title, Extra, below the Bestiary. As on
  Advance it is there only once you have saved a cleared game (the question
  after "THE END", since w59).
- Up / down choose a title (hold to run through the list), L / R go a page,
  A plays it from its start, B leaves. While it plays, its title goes by at the
  top left, the pattern moves with the music and there is a meter for the left
  and the right of each channel.
- It fills the SNES's larger screen: 18 titles at once where Advance shows 10,
  and the SNES's eight channels where Advance has ten.
- A song can take up to a second to begin (the SNES loads its instruments);
  what you press meanwhile counts.
- Fixed: the title's picture was a pixel off after you looked at Load Game with
  a save made indoors and went back.
- Please check: the 46 titles by ear, going back to the title, then loading a
  game as usual.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w60 (since w59, `E5305346`)

- The YES / NO box is Advance's: under the text's right corner, in capitals,
  with the hand pointer. Before, it was the SNES's small box at the left with a
  little arrow. It appears and goes at once, as on Advance.
- In the inns, the Gil window is at the lower right. "Please come again." and
  the answer when you cannot pay come in the same window, with the Gil still
  shown; before, the window closed and opened again.
- Please check: an inn (YES, NO, and without enough Gil), Namingway, the
  question in Fabul, Asura and Leviathan.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w59 (since w58, `871961F9`)

- After "THE END" the game goes on as on Advance. The first time, the moon
  changes its colours and dust rises where the Lunar Ruins come out. Then a
  message for each member whose door in the ruins opens, "Save cleared game
  data?", the Save page, and the title.
- NO, or B on the Save page, asks once more before the title. Answer YES there
  and the cleared game is lost, as on Advance.
- A cleared save has a star before its number on the Save and Load pages. It
  starts on foot before the Crystal Palace; the Lunar Whale is where you left
  it on the moon. A save you made yourself after the ending in an older ROM
  has the star too.
- Beating Zeromus again with other members: no moon scene, and only the doors
  that were still shut are named.
- The menu's place window was empty on the world maps. It says "Overworld",
  "Underworld" or "Moon" now, as on Advance; the Save and Load pages too.
- In the bonus dungeons, "Warp?" and other questions waited for a button before
  YES / NO appeared. It appears at once now, as on Advance.
- Please check: the ending to the end, the save, and loading it.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w58 (since w57, `9D2F54A0`)

- The ending, without the movie file (`Final Fantasy IV - Ultimate.msu`): the legend that scrolls
  before the sun and the planets was unreadable. It is Advance's text now,
  complete, scrolling as on Advance. The ten seconds of black screen before it
  are gone.
- The staff roll: several letters were damaged (H and N looked the same, U was
  closed, B had no foot). They are whole.
- After "THE END", a button left the screen black until you pressed another
  one. The moon appears now, with the Lunar Whale by the Lunar Ruins.
- From there on, the guards of the coronation stood in every map, and Cecil
  could not be seen. Both fixed.
- When Zeromus sinks, his feet came back at the top of the screen, and his
  spines stayed at the bottom. He goes under completely.
- Played frame by frame: the way to the Crystal Palace, the whole Lunar
  Subterrane with its guarded weapons (White Dragon, Dark Bahamut, Plague,
  Lunasaurs, Ogopogo), Zemus, Zeromus, the ending. With this the story has
  been played from the opening to "THE END".
- Please check: the ending, best without the movie file once, and going on
  after "THE END".
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w57 (since w56, `5FA3C1F0`)

- A boss could be another monster altogether. After looking at a long item
  list, or a long treasure list, with no random fight in between, the next
  boss of the story was replaced: the four Elemental Lords in the Giant were
  Lunar Asura, a boss of the bonus dungeons. The right one comes now. This
  fault is old (2026-12-08) and could hit any boss.
- In a shop, the marks of the bonus items could be damaged after a long
  "Sell" list (wrong item or price). They are kept apart now.
- When the Giant's CPU blows up, red squiggles were left in the floor. The
  dead core stays there, as on Advance.
- Played frame by frame: Mysidia's legend, the Lunar Whale, the moon, FuSoYa,
  the Giant of Babil to the CPU, Kain's return.
- Please check: a boss right after a visit to the item list; the Giant.
- Advance's own slip, left as it is: in the Lunar Whale, Rydia's line "I told
  you before that this was everyone's war!" has Edge's name.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w56 (since w55, `7CA7052C`)

- The Sealed Cave could not be left on foot. The stairs out of its last room
  led back to the crystal room, and round again; only Teleport got you out.
  They lead up now. Every exit of every map has been compared with the SNES
  game's: none else is wrong.
- The Lunar Whale's flight between Earth and the moon was garbage without the
  movie file (`Final Fantasy IV - Ultimate.msu`). It is Advance's now: the globe you leave sinks,
  the one ahead grows, before the stars. With the movie file the movie plays
  as before.
- A spot of plain floor in the pub with the stage (map $1A, lower left corner)
  could start a scene that does not belong there. It is quiet now.
- One of the two scenes of the party falling has the black background Advance
  has.
- Correction: the fall after the crystal room's trap was listed as "black on
  Advance". Advance shows no such screen; its dark grey is the crystal room's
  own. Nothing to fix.
- Played frame by frame: Giott's necklace, Cid and the Falcon, the Sealed
  Cave down and up, the Trap Doors, the Demon Wall, Kain, the drill, the
  surface, Mysidia, the Lunar Whale, the flight to the moon.
- Please check: the Sealed Cave, above all the way back out; the flight to the
  moon and back, best without the movie file once.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w55 (since w54, `BF5CA441`)

- The story was stuck after Rubicante (since w50): past the crystal room's
  trap, the bridge to the Falcon's hangar was a wall. It is open now, and all
  the other maps were checked for the same fault: none has it.
- On the floor where the trap drops you, a plain wall at the left sent you to
  Mysidia. It is a wall again. One on the Moon that led nowhere is, too.
- Rubicante spoke with Edge's portrait beside his words, and so did the queen
  of Eblan when she screams. They have none now, as on Advance.
- The yellow chocobo you ride on the world map is Advance's drawing.
- Played frame by frame: the upper Tower of Babil, Edge's parents, Rubicante,
  the trap, the Falcon.
- Please check: the way from Rubicante to the Falcon.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w54 (since w53, `0FF6ED26`)

- The vehicles on the world map are Advance's: the Enterprise, the Falcon,
  the hovercraft (also on the Enterprise's hook), the Lunar Whale, the ship,
  the dwarves' tanks, the black chocobo, and their shadows. They were still
  the SNES's drawings.
- The Red Wings have their own airship, white with a red hull, as on Advance.
  It was the Enterprise in other colours. In the fight between the tanks and
  the Red Wings, the ship in the middle is now the Enterprise.
- Played frame by frame: Baron for the hook, carrying the hovercraft to
  Eblan, its cave and shops, Rubicante and Edge.
- Please check: any vehicle on the world map, and the opening's Red Wings.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w53 (since w52, `6B5C7C89`)

- Water, waterfalls, lava, torches and machines move at Advance's speed.
  They were wrong on every map since the maps came from Advance: the water
  too slow, most of a waterfall standing still.
- The lights in the Tower of Zot, the Tower of Babil, the Giant and the
  Lunar Whale pulse as on Advance (they stood still).
- Entering a place shows Advance's full name: "Babel Tower - Second Floor",
  "Damcyan Castle - Third Floor", where there was only "2F" or "3F". The
  location in the main menu was wrong in the Tower of Zot (second floor) and
  the Cave of Summons.
- Dr. Lugae's change of form no longer shows a strip of garbage under the
  battlefield; the same could happen with any boss that changes.
- The window to choose an item (the Magma Rock, the key) has its right
  border again (lost in w52).
- The view from the airship's deck in the underworld had a straight cut down
  its right side.
- A dot of the last room at the left edge when the ground shakes.
- Played frame by frame through the Tower of Babil: Dr. Lugae, the cannons
  and Yang, the bridge, the Enterprise, Cid, back at Agart.
- Please check: the speed of water and waterfalls anywhere you know well from
  Advance, and the names on entering places.
- Load a save made in the game: a save state of an older ROM hangs.

## Changed in w52 (since w51, `38DA0E92`)

- Story scenes that were black: with no movie files beside the ROM, the
  tanks against the Red Wings, the ship on its way to Zot, the Giant of
  Babil, the Lunar Whale rising and Cid's bomb played on a black screen. In
  every ROM since the movies came in. They are seen now.
- With the movie files: after most of the movies the next place came up
  scrambled or black, and the flights to the moon and back played their
  movie and went nowhere. All fifteen scenes now go on as they do without
  the movies. The Giant's three movies play at the scenes they show.
- A grey strip lit up at the right edge whenever the screen flashed.
- The world map shows the hole at Agart once the Magma Rock has opened it.
- The ground under the airship in the underworld is the lava Advance shows
  there (it was brown rock).
- Cecil's words at the well are Advance's.
- Played frame by frame to King Giott, the dolls, Golbez and Rydia.
- Please check: the way down at Agart (with the movie files, if you use
  them), and the deck of the airship below.
- Load a save made in the game: a save state of an older ROM can hang.

## Changed in w51 (since w50, `BBB64948`)

- Rosa in the Tower of Zot: in every ROM since the bestiary she came back as
  garbage (no name in battle, wrong values, Cecil with his old portrait).
  Rydia, Edge and FuSoYa would have been hit later on too. A save made after
  her rescue on an older ROM keeps the damage: use one from before it.
- Pictures that were wrong: Cecil and Rosa embracing (an open chest stood
  there), Rosa tied up (a boy in blue), Edward playing his harp (he had none),
  the Fat Chocobo (three quarters of him were noise), Porom in stone, Kain
  without his helmet, the campfires.
- Played frame by frame to the end of the Tower of Zot.
- Please check: the Fat Chocobo, wherever you can call him.
- Load a save made in the game: a save state of an older ROM can hang.

## Changed in w50 (since w49, `5E6B46AB`)

- The warp in Baron's river: stepping on the treasure hidden in the water
  sent you to a wrong place. You now stop in front of it and press A, as in
  the original. One more map had the same fault.
- Eighteen maps, Baron's town among them, had walls of the original that let
  you through and out of the map. They are walls again. Checked on all maps.
- Leaving a building: Advance puts you on the door at most doors, and one
  square below it at others (and the original does not always agree). All
  doors now do what Advance does; 27 changed.
- The text after leaving Baron: as on Advance. The scenery stands alone at
  first, the lines rise from below, centred, with their shadow, and the
  first one stays about 9 seconds (it was 2). The grey strip at the right
  edge of that picture is gone.
- The title menu's texts are centred.
- Golbez has his portrait.
- The A, B, L and R buttons in the menus are Advance's own pictures, in its
  colours: Items, Magic, Equipment, Status, Config, Save, shops, Namingway
  and the Bestiary. Config and the "Select target." pages had plain letters.
- Battles have Advance's time gauges: beside each name, a bar that fills until
  that character can act, then a yellow line until the action is over. As on
  Advance, the window now shows only the HP left, not the most.
- Battle commands could come up as Japanese letters (the last ones of a long
  list) for some seconds. In every ROM until now; fixed.
- A person behind a dialogue box could show through it for one frame when a
  page without a portrait followed one with it.
- Please check: the two treasures in Baron's river, first of all; then the
  gauges in any fight.
- Load a save made in the game: a save state of an older ROM can hang. A save
  made after a wrong warp should not be used.

## Changed in w49 (since w48, `FF34B476`)

- The corridor behind Baron's throne: its walls close in again, step by step,
  before the twins stop them (they stood still, and the doors were holes).
- Townspeople no longer walk where they cannot be seen. One could stand
  behind the wall in the door of Baron's inn and shut you in.
- The Elder's prophecy: a line is not to be seen before its turn (the shadows
  of all seven were).
- Played frame by frame from Mt. Ordeals to the Enterprise.
- Please check: that part, if you get there; towns and inns in general.
- Load a save made in the game: a save state of an older ROM can hang.

## Changed in w48 (since w47, `BA67A6C4`)

An audit of everything since w44 (two independent reviews of the new code,
every line match checked against Advance's scripts, each fix looked at as
played). What it found:

- Fabul's king: w46 put the answer he gives to "No" on the page of his
  question. It is back where it belongs: he asks, and says it only if you
  refuse (Advance's line, in place of our own wording).
- Tower of Babil, the enemy airship: Cecil's "!?" (it showed a line of Cid's
  from Baron).
- A page without a portrait after one with it, in the same box: a character
  standing behind the box's top left corner could show through the text.
- The achievement "New Faces" unlocked when a friend left the party; now
  when one is called back.
- A box right after another, or after a step: safer timing (no change to see).
- Please check: long conversations where the speaker changes.

## Changed in w47 (since w46, `311D21F4`)

- The ship from Fabul: nobody was to be seen on its deck, from the harbour to
  Leviathan. Everybody is there now, as on Advance.
- Played frame by frame from the siege's end to Mysidia.
- Please check: the voyage, if you get there.

## Changed in w46 (since w45, `E676444D`)

- Conversations that repeated themselves: Yang on Mt. Hobs, the voice in
  Mist's cave, the twins after Baigan, Kain at night in Baron. And lines
  that were another's or missing: Edward in Troia, Fabul's king, the monk's
  second shout. Every event was compared with Advance's.
- Played frame by frame from Kaipo over Mt. Hobs to the end of the siege of
  Fabul: nothing else was wrong there.
- Please check: that part of the story, if you get there.

## Changed in w45 (since `ff4u_w44`)

- Achievements: 27, in the main menu between Config and Save, as in FF6
  Ultimate. Nothing is shown when one unlocks; the list has them in colour
  (grey before), up / down, L / R for the pages. Each save keeps its own, and
  a save from an older ROM gets at once what can still be told from it (not
  the bosses beaten before w36, when kills were not yet counted, nor FuSoYa's
  joining once he has left).
- The main menu's commands are one line higher, to make room for it.
- A battle of the Lunar Ruins, eight Flan Princesses, could not be won.
- Talking across a counter works again: inns and shops (lost on every map with
  Advance's look). Battles in a cave's water have their background again.
- Walls that open look open: Baron's inn (the crossed swords) and two more.
- Dialogue as on Advance, frame by frame: a box opens empty, text and portrait
  come and change together, the portrait leaves as the box starts to close.
- Please check: shops and inns; long conversations; the list with your own
  save (does it have what you have done?).

## Changed in `ff4u_w44`

- World maps: every castle is whole again (only the top of its wall was
  drawn, since `w10`), the Tower of Babil stands in both worlds and the
  Lunar Palace on the Moon. All as on Advance, to the pixel. Cave mouths and
  mountain paths are sharper too.
- Battles were up to 12% slower than the original: a turn now comes as fast
  as it should. (The turn fault of Advance's American release was never in
  this ROM: its battles run on the original's timers.)
- Magic in battle: the white and black lists show their own spells, all in
  Advance's font (Rydia's began with "Chocobo", in every ROM so far).
- The Antlion's den and other places (36 maps) have Advance's dark
  rock, green or blue round them; it was black. The Antlion's den had brown
  specks all over its rock.
- Played through and looked at: the hovercraft, the Antlion's den, Rosa's
  cure and the night after.
- Please check: battles with many enemies, magic and long fights; castles
  from the ground and from the air.

## Changed in `ff4u_w43`

- 15 places that still had the original's look have Advance's: the forest
  where Cecil wakes beside Rydia, the camp in the Underground Waterway, the
  drop down its waterfall, the beach, two mountain sides, nine rooms.
- 21 tower rooms have their sky (or pale yellow) outside again; it was black.
- A line of a character no longer shows through the dialogue box beside a
  portrait.
- Please check: those scenes; castle towers.

## Changed in `ff4u_w42`

- Nobody was to be seen on 17 maps: the Underground Waterway's last cave,
  Mt. Hobs, Mt. Ordeals, the Giant, the way to the Land of Summons and its
  town, the Moon's core. The floor, forest or lava far below them is where
  Advance has it, and moves at half your speed.
- The towers, the Big Whale, the Giant and the caves underground (59 maps)
  have Advance's colours: the original's blinking lights were put over them.
- The way to the Land of Summons: its first cave had the original's look, and
  the two after it showed the wrong floor. The far side of Mt. Hobs had the
  original's look too.
- Please check: those places, with people and chests in them.

## Changed in `ff4u_w41`

- A direction held as a message closed could throw the party off the map, to
  a corner of the world map (always at the Underground Waterway's first save
  point; possible after any message, in many earlier ROMs too).
- Please check: walk on at once after talks, signs and chests.

## Changed in `ff4u_w40`

- The way on after Tellah in the Underground Waterway was shut, so the game
  could not be finished (since `w7` or before). Upper paths on Advance's
  two-level maps are open now, and wall tops beside them shut.
- Floors that hurt (three maps underground) and hidden passages (the Moon's
  caves, a few rooms) can be walked again.
- The Land of Summons' town showed another floor; it has its houses now.
- Every map drawn from Advance is checked: each exit and event the original
  reaches is reached.
- Please check: caves with bridges and ledges; the places above.

## Changed in `ff4u_w39`

Found by playing from power-on to Kaipo's inn and looking at every picture:

- Mist was washed out after its cave, and almost black in the fire (new in
  `w38`: the cave's mist stayed on).
- Titan's quake broke the world map into black and coloured rows.
- Kaipo's inn: half the bedroom was missing. Any small map with two layers
  could lose parts far from the way in.
- A page of dialogue turns after three lines, as on Advance (26 dialogues);
  the innkeeper's words were under Cecil's portrait.
- Colours of Mist's bombs and flames, the healing sparkles, the dragon's mist.
- Key items in the treasure screen after a battle are yellow, not green.
- Please check: inns, shops and houses to their far corners; long dialogues.

## Changed in `ff4u_w38`

Found by playing the opening and the way to Mist frame by frame:

- Mist's cave showed no walls or floor, only dark red (since `w4`), and had
  no mist. Both are there now, as on Advance.
- A strip of the map cut through the text when a page without a portrait
  followed one with it (new in `w37`).
- The name of Cecil's room was "'s Chamber".
- Please check: Mist's cave to its end; talks with portraits.

## Changed in `ff4u_w37`

Fixed, from the play-test of `ff4u_w36`:

- Battles: the "/" between a character's HP turned into another letter, and
  after some turns the party's names could turn into bits of other text; the
  picture was garbage for a moment while a battle faded in. The name of the
  character whose turn it is had a green shadow: now it is plain yellow.
- A speaker's portrait made the 9th to 12th character of a map vanish (Baigan
  at the castle door) and could change others' colours.
- The party's characters walk up and down with Advance's own second step.
  Before, their lower half was mirrored (Rosa's hair jumped from side to
  side). Also as toads and minis.
- A stray tile above and left of some rooms (the tower below Cecil's).
- The title's menu always shows its three entries; Load Game and Extra are
  grey while nothing is saved.
- Saves go by the ROM's file name: to keep yours, copy the save file and
  give the copy the new ROM's name.
- Please check: long battles with five characters, magic and items; Rosa's
  scenes; talking in full rooms.

## Changed in `ff4u_w36`

- The title has Advance's menu: press any button for New Game, Load Game and
  Extra. New Game is no longer on
  the Load screen; B there goes back to the title.
- Extra: the Bestiary. Choose a save first, as on Advance. The Music Player
  came with w61.
- After a game over you are back at the title, no longer at the Load screen.
- Please check: your older saves through Load Game, New Game, the bestiary of
  two different saves, a game over.

## Changed in `ff4u_w35`

- The Magic screen as on Advance: what each spell does and its MP, L / R
  for the other characters, grey spells that cannot be used here. The page
  for the target stays open: cast again and again; left chooses everyone,
  right one. A spell that would do nothing costs no MP.
- Please check: healing after a battle, Life and Esuna, Toad / Mini / Pig on
  and off, Teleport and Warp in dungeons, Sight on the world map, Rydia's
  and Edge's lists, changing the order of spells and using them in battle.

## Changed in `ff4u_w34`

- Shops as on Advance: how many you own and wear, and under the list the
  party: = the same, green up better, red down worse for each who can wear
  the item. Choose the number with up / down (10) and right / left (1). Sell
  shows the bag with descriptions, grey what no shop buys.
- Fat Chocobo as on Advance: his face, the party with the same marks, the
  bag or his store in two columns with descriptions.
- Namingway as on Advance: his face, a new keyboard; L capitals, R small
  letters, SELECT the default name, START to finish.
- Please check: buying and selling in several towns and in the Lunar Ruins,
  the marks for bows, arrows, shields and Edge's two weapons; changing a name
  and seeing it in dialogue, menus and battle; the whistle at a place that
  smells of chocobos.

## Changed in `ff4u_w33`

- Save and Load as on Advance: one save fills the screen like the main menu
  (party, place, play time, gil), up / down change the save ("Data 1/4").
  An empty save is written at once, a used one asks first, on NO. Load
  opens at your last save and loads without asking. (New Game was on
  the Load screen; since w36 it is on the title.) Saves from older ROMs work.
- Order as on Advance: the hands that wait blink, B takes back only the
  character you picked, left / right no longer change the row (use Row).
- The Cave of Trials' floor names fit the main menu's window; the bestiary's
  yellow numbers lost their green shadow.
- Please check: saving on the world map, in a save point and in the Lunar
  Ruins; your older saves on the Load screen; Order with fewer than five
  characters.

## Changed in `ff4u_w32`

- The Status screen as on Advance, on two pages: A switches between the
  abilities with the battle values and the equipment; L / R change the
  character and keep the page; B goes back to the main menu.
- The portraits of characters with toad, mini, pig, stone or KO are
  Advance's, in all menus. Before, toads, pigs and minis had wrong colours
  (a purple pig) and stone and KO did not show in the portrait.
- The L, R and A buttons in the menus and the bestiary are easier to read.
- Please check: the numbers after a level up and after changing gear, and
  the portraits when an ailment is healed from the menu.

## Fixed in `ff4u_w31`

- The game froze when armor from a pile of two or more was put on over
  other armor.
- The Gigant Axe is two-handed, as on Advance.
- The L button works in the menus (the bestiary's page back).

## Changed in `ff4u_w31`

- The Equipment screen as on Advance: only the items that fit the slot,
  best first, "Remove" last; each value shows what it would become (green
  better, red worse); L / R change the character; B goes list, slots, bar,
  main menu. **Best Equip.** picks the same as Advance (130 random bags
  compared); with no room in the bag to take everything off it only sounds.
- Please check: Edge and Yang (both hands), Rosa's bows and arrows, the
  Lunar Ruins' gear, the numbers in battle after a change.

## Fixed in `ff4u_w30`

- With many items in the bag, opening Items and leaving the menu could
  break the map: exits not working, or the party in the sea at the map's
  corner. In every ROM since the Advance maps. **Do not go on from a save
  made after such a break.**
- The main menu's location window was empty after leaving Items.

## Changed in `ff4u_w30`

- The Items screen as on Advance: Use / Sort / Trash on top, nine rows, the
  description at the bottom (no longer cut), the target chosen on the
  party's screen, which stays open while you have more. B goes up to the
  bar, B again leaves. Sort now really sorts (Advance's order). Trash: A
  twice throws the item away, without asking, as on Advance; key items are
  refused. The Sort and Trash entries are gone from the bag (two more
  places).
- Please check: tents and cottages, the whistle, summon items, items in the
  Lunar Ruins, selling and equipping with a full bag.

## Changed in `ff4u_w29`

- Main menu: each party member's block is laid out as on Advance: name and
  class, then "Lv" with HP on one line, then MP; the portraits sit 8
  pixels further left. The same block is used when choosing a spell's
  target. Please check: Order and Row (portraits moving), Equipment and
  Magic (the portrait sliding to its window), 4-digit HP, status names in
  place of the class.

## Fixed in `ff4u_w28`

- Rosa walked away facing you (moonwalking) in the castle before meeting
  Cid: her "walking up" frames were front views. The same mix-up is fixed
  for a few other characters and NPCs.

## Changed in `ff4u_w28`

- Config: "B Button Dsh." is now **Auto-Dash** (OFF / ON), working as in
  FF5 Ultimate and FF6: OFF (a new game's setting): hold B to dash; ON:
  always dash, hold B to walk. With a save from an earlier ROM the setting
  shows the other way round: check it once in Config.

## Fixed in `ff4u_w27`

- Cecil (the party leader) flickering now and then on the airship deck in
  the opening: for one frame his sprite was drawn with other colours and
  tiles.

## Fixed in `ff4u_w26`

- Menu: opening and closing Status (and Items) showed stray letters
  ("CeCeCe") and black blocks in the right column while the windows moved.

## Fixed in `ff4u_w25`

- The world map after the menu: tiles near Baron (the desert's edges, the
  snowy peaks) came back black; the menu's text had used their place.
- The prologue ("Cecil was stripped of his command..."): the trees and
  fields over Baron were garbled (the room before kept animating its tiles
  there).
- Rosa (and everyone sharing her colours) green instead of white since
  `ff4u_w23`: the toads' and minis' colours had taken the place of hers.
- The location window: names with a character's name ("Cid's House",
  "Rosa's House") lost the name.

## Changed in `ff4u_w24`

- The main menu's right column, the first step of Advance's menu layout:
  the commands as Advance names them ("Equipment"), a location window with
  Advance's name of the place you are in (two lines, as Advance: "Castle
  Baron - / First Floor"; nothing on the world map), and "Play time" with
  "Gil" in one window. For now the time sits under "Play time" (Advance:
  on the same line); the party window's new layout comes next and makes
  room for it. Report any place whose name looks wrong.

## Fixed in `ff4u_w23`

- A party leader who is a toad, a mini or a pig on the field is drawn as
  Advance draws them: each character's own toad (coloured like them: Cecil
  dark purple, Rosa green...) and own mini (a tiny Cecil, Rosa...), and the
  pig. Before, the toad was a blue blob and the mini a generic figure.

## Changed in `ff4u_w22`

- The bestiary's monster pages show the monster over its battle
  background, as Advance: the same background and the monster at the same
  place on it, pixel for pixel (the SNES picture is 128 x 128, a little
  more of the background than Advance's 120 x 120). L and R sit on the
  picture's top corners. Known: Demon Wall shows only its sprite (Advance
  adds a stone strip and more wall).
- The bestiary list: after L / R in a monster's page, B returns to the
  list's page holding the last monster shown (the cursor could be off the
  list before).

## Fixed in `ff4u_w21`

- The bestiary's window borders: the entry's key window lost a piece of its
  right side under "Cancel", and the list window's top edge had two gaps
  above L and R. L, R, A and B are now drawn as Advance's white buttons
  (L and R on the list window's top corners, A and B next to their
  words), and the entry's numbers are yellow, as on Advance. The other
  menu screens (main, Item, Magic, Equip, Status, Config, Save) were
  checked the same way and have no broken borders.

## Changed in `ff4u_w20`

- The bestiary: A on a monster you have slain opens its entry, as
  Advance: its name on the left; on the right, page 1 shows how many you
  have slain, HP, Strength, Defense, Magic, Magic Def., Gil, EXP, its
  treasure (each item once; the rare one, from the last slot, marked with
  a white dot) and its type; A turns to page 2: weakness, resistance
  (elements and statuses, two columns) and absorb ("None" when empty).
  L / R go to the previous / next monster you have slain, B back to the
  list. Not yet: the monster's picture over a battle background on the
  left.

## Changed in `ff4u_w19`

- The bestiary (Config -> Bestiary): Advance's list of 253 monsters in its
  order, nine a page, each with its number, name (or ???????? until you
  have slain one) and how many you have slain, "Monsters slain N %" on
  top; up / down move, L / R turn the page, B goes back. Every battle won
  now counts the monsters slain (saved with the game; games saved with
  older ROMs start from 0).

## Changed in `ff4u_w18`

- Config, Window Color: A opens Advance's window: R, G and B, each a level
  0-7 with a bar; up / down pick one, left / right change it (the windows
  change colour at once); A keeps the colour, B puts back the one you had.
- Config (fixed): after a setting was changed, buttons could act as other
  buttons (A moving the cursor down, for one) until the screen was left.

## Changed in `ff4u_w17`

- The Config screen is Advance's: Battle Mode, Battle Speed, Battle Msg.,
  B Button Dsh. (ON: dash without B, the default; OFF: dash while B is
  held), Cursor Pos. (Default / Keep), Window Color (R, G, B levels 0-7),
  Bestiary, with the setting in use in white and a help line at the
  bottom. The SNES's Sound and Controller rows are gone (as on Advance).
  Bestiary: see `ff4u_w19` to `ff4u_w22`.

## Fixed in `ff4u_w16`

- Dashing: the party's legs move twice as fast as when walking (a new step
  every 4 frames, as Advance's 3-4), no longer at the walk's pace.

## Fixed in `ff4u_w15`

- Townspeople, soldiers and other NPCs walking up or down: their second
  step is Advance's own picture (Baigan leading Cecil in the opening:
  checked frame by frame against Advance). The SNES mirrored the first
  step's legs instead, which looked slightly off. The party leader and
  party members shown as NPCs are not covered yet.

## Fixed in `ff4u_w14`

- Dialogue boxes (the crewman on the airship deck in the opening): the top
  and bottom borders were 8 pixels right of the rest of the box.
- The stone door in the Baron Castle entrance hall (to the room with the
  three chests) shows open once the story opens it; Cecil had walked
  through it shut. The same fix covers 14 more hidden doors on other maps
  that Advance draws open: if one still looks shut after it opens, report it.

## Changed in `ff4u_w13`

- Towns, dungeons and the world map show Advance's view: 15 cells wide,
  centred on the party, with a black bar on the right edge of the screen
  (the SNES showed 16 cells with the party left of centre, so a room like
  the Baron throne room showed its right wall but not its left one).
  Dialogue boxes, portraits and place names are centred in that view too.

## Fixed in `ff4u_w12`

- Battle backgrounds' colours: the airship deck's rail keeps its shading
  and no longer shows dark squares under it; most other backgrounds gain
  a little too (sky, clouds, edges).

## Fixed in `ff4u_w11`

- The Baron Castle gate (the courtyard's double door, and the outer one on
  the town side) now shows open when the story opens it, with Advance's
  open gate: its open picture had been the closed one again.

## Fixed in `ff4u_w6`-`ff4u_w10`

- The band of sea across the world map during the opening's flight.
- The map after the menu (a black band, half the room repeated).
- Cecil (any party leader) losing his lower half while a portrait is
  shown (the airship deck in the opening).
- The grid of squares on cave floors (the Eblan cave, the Underground
  Waterway, Mt. Hobs: 27 maps): the SNES cave water was being copied over
  Advance's floor tiles every frame.
- Townspeople and guards (the Dwarf Castle's above all) drawn with the
  wrong colours: each NPC now has Advance's own colours, chosen per map.
- A character behind bars, a counter's edge or a doorway's edge now shows
  through the see-through parts, as in Advance, the larger maps (Baron and
  its courtyard among them) and the Cave of Trials and Lunar Ruins
  included.

## Fixed in `ff4u_w5`

- Doors open again, with Advance's own open door: the door changes in the
  frame the party steps in, as in Advance (Advance has no multi-frame door
  animation either: every door there opens with one picture change).
- Maps holding several small rooms of which Advance draws only some (the
  castle rooms of map $8A, the river islands of $74, $100, $101 and 11
  more) no longer show black, impassable rooms: those rooms are drawn in
  Advance's graphics after the SNES layout.
- Dialogue pages turn at once, text and portrait in the same frame, as in
  Advance (the SNES scrolled the old page up).
- The sky behind the ships moves at Advance's speed.

## Fixed in `ff4u_w4` (the opening play-test)

- Baron throne room: pillar tops, door wall and carpet as in Advance
  (Advance's front layer drawn over the back one and over the characters).
- Baigan no longer ends on top of the king (NPC moves after a dialogue).
- The airship deck flies over Advance's sky (the other ship scenes too: sky
  or underworld ground); the opening's clouds move.
- The desert near Baron, the bars at the screen edges and the landing zoom.
- Cecil stays visible on the Baron courtyard's central path.
- Cells outside the rooms can no longer be walked on.

## Known, and meant to be so (no need to report)

- The door of Kain's trial stays shut in the picture as he goes in, as on Advance.
- Battle backgrounds keep a little of the SNES's limits (two palettes of 15 colours, fewer tiles in battles with many
  kinds of monsters): report any that look clearly worse than Advance's.
- Where a room of the SNES's map differs from Advance's, it is drawn after the SNES's layout in Advance's pictures: a
  cell can show the picture of a similar spot (a wall's edge, a corner). Report any that look broken.
- The music and the sounds are the SNES's own. Its battle transition stays, and the monsters' turns keep its pace.
- Not here: Advance's Quicksave. And, as on Advance, no Sound (stereo / mono) and no Controller row in Config.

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
| 5 | Shops | The Advance stock and prices. New Advance items show their full names. If a shop's stock looks wrong, say which town. |
| 6 | Maps | Every map of the story has Advance's pictures (334; the other 49 of the SNES's numbers are no places one can go to). Report any map whose tiles look broken or mixed. |
| 7 | Movies (MSU-1) | Each scene below plays its PSP movie instead of the SNES cutscene, then the story goes on. Report a movie that plays at the wrong moment, twice, or not at all, and any scene that is skipped. |
| 8 | Mysidia, Hall of Prayers, after the Giant of Babil | Who is not in the party waits there and can change places with someone. Everyone comes back with the level and the things he left with. |
| 9 | Towns and dungeons | Auto-Dash in Config. OFF (a new game): hold B to go twice as fast. ON: always fast, hold B to walk. Not on the world map, not in scripted moves. |
| 10 | Ending | The ending plays to the end with its two movies (solar system, the moon departs). |

Movies, in story order:

| Scene | Movie |
|---|---|
| Travel to the Tower of Zot | ZOT |
| Leviathan attacks the ship | Leviathan |
| The Magma Rock opens the hole at Agart | Volcano |
| Tanks against the Red Wings, underworld | Crash |
| Cid's bomb seals the underworld passage | Cid |
| The Lunar Whale rises (Mysidia) | LunarWhale |
| The Lunar Whale flies to the moon and back | moon / Earth |
| The Falcon drills its way up | Drill |
| The Giant of Babil (three parts) | Bubil 1-3 |
| To the moon after the Giant | moon |
| Ending | Misidia (solar system), END (the moon departs) |

## Anything else

All of Advance's content, menus and pictures that belong to this project are in, as far as we know. Apart from the list
"Known, and meant to be so" above, what you find is news to us: please report it.
