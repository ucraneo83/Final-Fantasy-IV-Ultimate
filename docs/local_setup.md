# Working on FF4 Ultimate on your own computer, and from the phone

Until now the project was developed in a cloud session: a container that is
reclaimed after a while, that cannot see your computer, and whose ROM copies
and build output live only inside it. This page moves the work to your
computer (like FF3 Ultimate), from where the Claude app on the phone can
follow and drive it.

## 1. What is in the repository and what is not

In GitHub (`ucraneo83/Final-Fantasy-IV-Ultimate`, branch
`ccr-ea545933-k4vapy` until it is merged): all source, tools, docs and the
test scripts (`test/`, `test/v3/`).

Never committed (CLAUDE.md), so you must provide them locally:

| Where | What |
|---|---|
| `vanilla/` | Final Fantasy IV 1.1 (J) ROM, CRC32 `CAA15E97`, any file name |
| `vanilla_gba/ff4a.gba` | FF4 Advance (USA), CRC32 `FEEEBDE4` |
| `vanilla_gba/gba_bios.bin` | GBA BIOS (optional: GBA reference runs only) |
| `vanilla_psp/` | FF4 Complete Collection image (movies; P8 extras) |

Everything else (`rom/`, `build/`, the ripped `*/data`, `*/gfx`, `*/text`) is
made from those by `make`.

## 2. Setup on your computer

Linux, or Windows with **WSL2 (Ubuntu)** (recommended: the toolchain and the
test emulator are Linux; keep the repository inside the WSL file system, not
under `/mnt/c`). macOS works too (set the two core variables below).

    sudo apt-get install git make cc65 python3 python3-numpy python3-pil \
         nodejs npm libretro-snes9x libretro-mgba
    git clone https://github.com/ucraneo83/Final-Fantasy-IV-Ultimate
    cd Final-Fantasy-IV-Ultimate
    git checkout ccr-ea545933-k4vapy
    # copy your ROMs as in the table above, then:
    npm install
    make rip            # data from the J ROM (untracked)
    make check          # must say: matches the original ROM (CAA15E97)
    make ff4u           # the Ultimate ROM: rom/ff4u.sfc (about 1-2 minutes)

Tests (from the repository root; they write screenshots under
`build/test/`, create the folders first):

    mkdir -p build/test/v3/{world,pool,bbg,sweepf,open}
    python3 test/v3/saveload.py          # save / reload round trip
    python3 test/v3/ruin_walk.py 41      # a whole Lunar Ruins run
    python3 test/form_sweep.py 512 750   # every GBA formation

macOS or a libretro build in another place: set `FF4U_SNES_CORE` and
`FF4U_GBA_CORE` to the cores' paths (`test/retro.py`).

## 3. Claude on your computer and on the phone

1. Install the Claude desktop app (Windows/macOS) and open a **Code** session
   in the repository folder (for WSL: the terminal with `claude` run inside
   the repository, or `claude remote-control` there).
2. The session then appears in the **Claude app on your phone** (Code tab):
   you can read it, answer its questions and send it new instructions from
   there while the work runs on your computer.
3. CLAUDE.md in the repository is read automatically (rules: no copyrighted
   data committed, `make check` stays green, model/effort suggestion as the
   last line of each reply).
4. Commit and push from your computer as usual (`git push`). Branches:
   keep `ccr-ea545933-k4vapy` or merge it into `main` first; no PR was opened.

The cloud session's chat history stays in the cloud; the project's memory is
in the docs (`docs/p4_plan.md`, `docs/gba_graphics_plan.md`, `docs/notes/`).

## 4. Where the work stands (2026-12-09)

Done and tested: GBA graphics (maps, worlds, battle backgrounds with borrowed
tiles, sprites, portraits), the 32 KB save with the roster/party store, GBA
formations placed without clipping, flying monsters' shadows, the Lunar
Ruins' floors (all 47 random floors, the shuffled 41-floor run, cleared game
and moon entrance, the nine hubs with doors, save points and warp pads).

| Next | Model · effort | ETA |
|---|---|---|
| R5 trials: 16-bit trigger-script index (323 scripts, 1 byte now), then each trial to its reward (Rosa's path budget, Edge's traps, party changes, Cid's world) | Opus · high | ~60 min |
| R6 floor events, shops 36-42, Zeromus EG | Opus · high | ~60 min |
| G6 menu windows, then the full screenshot regression (G7) | Sonnet · high | ~45 min |
| P8 PSP extras, then P9/P10 Interlude and After Years | Opus · high | later |
