# PSP movies (MSU-1)

The movies of the PSP *Final Fantasy IV: The Complete Collection* play on the
SNES through MSU-1, with FF3 Ultimate's player (`ex/movie.asm`) and a
converter for the PSP's movie format (`tools/psp_movie.py`,
`tools/movie_convert.py`). No video or audio is in this repository: you make
the files from your own UMD image.

| Id | File | Length | Audio | Plays |
|---|---|---|---|---|
| 0 | FF4_DEMO | 3:00 | track 101 | at power-on, before the title (**hooked**) |
| 1 | END | 0:50 | none (game music) | ending: in place of special $38 (moon departs), event 231 |
| 2 | Misidia | 1:15 | none | ending: in place of special $37 (solar system), event 231 |
| 3 | LunarWhale | 0:12 | 104 | Mysidia: in place of the Lunar Whale specials $29/$1F/$2A, event 158 |
| 4 | Leviathan | 0:10 | 105 | Leviathan attacks the ship: specials $0F/$10, event 131 |
| 5 | Bubil_1 | 0:40 | 106 | the Giant of Babil comes out and fires: special $21, event 157 |
| 6 | Bubil_2 | 0:15 | 107 | tanks and airships against it: special $24, event 157 |
| 7 | Bubil_3 | 0:16 | 108 | the Giant falls: special $40, event 230 |
| 8 | Cid | 0:10 | 109 | Cid's bomb: special $3A, event 150 |
| 9 | Crash | 0:17 | 110 | tanks vs. Red Wings, underworld: specials $16/$0C, event 139 |
| 10 | Drill | 0:08 | 111 | Falcon drill: special $0E, event 198 |
| 11 | Volcano | 0:12 | 112 | Magma Rock at Agart: special $0E, event 132 |
| 12 | ZOT | 0:04 | none | travel to the Tower of Zot: special $14, event 102 |
| 13 | Earth | 0:05 | none | any flight to Earth: in place of the way through space (Flight9) |
| 14 | moon | 0:05 | none | any flight to the moon: the same |
| 15 | FF4TA_DEMO | 2:32 | 116 | *The After Years* opening (P10, after the base game) |

The scene movies replace SNES cutscene specials (tools/movie_hooks.txt): the
build turns those event commands into `FD $60+n`, and `MovieSpecial`
(ex/movie.asm) plays the movie, or the original special when there is no
MSU-1 or no .msu file. Follow-up specials of the same scene are skipped when
the movie played. After a movie MovieBack sets the field's registers again and
SceneState what the special would have left (place, vehicle, fade);
test/v3/movie_back.py compares each scene with and without its movie.

Movies without an audio stream (the PSP plays the game's music under them)
play with no MSU-1 track: the SNES music goes on underneath.

Start skips a movie (it must be released first). Without MSU-1, or without
the .msu file, the game plays normally.

## Making the files

1. Extract the movies from the UMD image (ISO, 2048-byte sectors):

       python3 -I tools/psp_iso.py vanilla_psp/ff4cc.iso       # lists the files
       python3 -I tools/psp_iso.py vanilla_psp/ff4cc.iso vanilla_psp \
           $(python3 -I tools/psp_iso.py vanilla_psp/ff4cc.iso | grep -o '/PSP_GAME/USRDIR/movie/[^[:space:]]*')

2. Convert them (needs ffmpeg with the H.264 and ATRAC3plus decoders, numpy,
   Pillow; about 1.5 minutes):

       python3 -I tools/movie_convert.py vanilla_psp/PSP_GAME/USRDIR/movie build/msu ff4u

   This writes build/msu/ff4u.msu (about 250 MB) and build/msu/ff4u-<track>.pcm.

3. Put the .msu and .pcm files next to the ROM, named like the ROM
   (ff4u.sfc -> ff4u.msu, ff4u-101.pcm, ...). The play-test ROM is
   "Final Fantasy IV - Ultimate.sfc": its movies are "Final Fantasy IV - Ultimate.msu",
   "Final Fantasy IV - Ultimate-101.pcm", ...

## Format

PSP movies are PSMF: H.264 video (480x272, 29.97 fps) and ATRAC3plus audio
(44.1 kHz stereo) in private stream 1. ffmpeg's mpeg demuxer drops video
packets in some of them (Cid, Crash), so `tools/psp_movie.py` demuxes both
streams itself (raw H.264, and the audio frames wrapped in an OMA header).

On the SNES: 224x120 pixels (28x15 8bpp tiles; 7 lines cropped top and
bottom keep the aspect), 255 colours per frame, 15 fps (4 SNES frames per
frame). The audio is sped up by 60.0988/60 so it stays in sync with the NTSC
frame rate. See tools/movie_convert.py and ex/movie.asm.

## Tested (2026-12-08, snes9x with MSU-1)

- Power-on: the opening plays with its audio, Start skips it, the title
  follows. Without the .msu file the title comes up as before.
- All 16 movies convert; video and audio lengths agree within 0.1 s.
