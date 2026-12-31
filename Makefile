
# exported variables used by module makefiles
export ASM = ca65
export ASMFLAGS =
export VERSION_EXT
# the tools note which of Advance's strings they take (tools/gba_text.py, for `make progress`)
export GBA_STRINGS = build/strings

# the linker
LINK = ld65
LINKFLAGS =

# list of ROM versions
VERSIONS = ff4-jp ff4-jp1 ff4-en ff4-en1 ff4u #ff4-jpez
ROM_DIR = rom
ROMS = $(foreach V, $(VERSIONS), $(ROM_DIR)/$(V).sfc)

# list of modules
MODULES = field menu btlgfx battle sound cutscene
# FF4 Ultimate: the ex module (new code and data) is linked into ff4u only
MODULES_U = $(MODULES) ex

.PHONY: all rip check test progress gba-text gba-fonts gba-dlg gba-names ex encode-jp encode-en clean $(VERSIONS) $(MODULES)

# disable default suffix rules
.SUFFIXES:

# make all versions
all: $(VERSIONS)

# rip data from ROMs
rip:
	node tools/decode-ff4.js

# FF4 Ultimate: the user's FF4 Advance (USA) ROM, never committed
PYTHON := PYTHONHASHSEED=0 python3
GBA_ROM ?= vanilla_gba/ff4a.gba
GBA_BUILD = build/gba

# dump the whole GBA script (copyrighted text: build/ is untracked)
gba-text: $(GBA_BUILD)/text.en.txt
$(GBA_BUILD)/text.en.txt: $(GBA_ROM) tools/gba_text.py
	mkdir -p $(GBA_BUILD)
	$(PYTHON) -I tools/gba_text.py $(GBA_ROM) > $@

# read the three GBA fonts (copyrighted data: build/ is untracked)
GBA_FONTS = $(foreach F, font_dlg font_thin font_bold, \
	$(GBA_BUILD)/$(F).wid $(GBA_BUILD)/$(F).gly)
gba-fonts: $(GBA_FONTS)
$(GBA_FONTS) &: $(GBA_ROM) tools/gba_font.py
	$(PYTHON) -I tools/gba_font.py $(GBA_ROM) $(GBA_BUILD)

# GBA names and the dialogue VWF test text, in GBA codes
GBA_DLG = $(GBA_BUILD)/names.bin $(GBA_BUILD)/vwf_test.bin
gba-dlg: $(GBA_DLG)
$(GBA_DLG) &: $(GBA_ROM) tools/gba_dlg.py tools/gba_text.py test/vwf_test.txt
	$(PYTHON) -I tools/gba_dlg.py $(GBA_ROM) $(GBA_BUILD) test/vwf_test.txt

# the GBA dialogue of the ff4u build (tools/dlg_map.json: reviewed matches)
$(GBA_BUILD)/dlg.asm: $(GBA_ROM) tools/dlg_map.json tools/dlg_extra.txt tools/gba_dlg.py tools/gba_cast.py tools/gba_text.py $(GBA_DLG)
	$(PYTHON) -I tools/gba_dlg.py --import $(GBA_ROM) tools/dlg_map.json $@

# English names, labels and the 8x8 font of the ff4u build (build/u, untracked)
U_NAMES = build/u/item_name.asm build/u/window_gfx.asm build/u/yesno_tiles.inc build/u/long_names.asm \
	build/u/menu_text.inc build/u/menu_glyph.bin build/u/menu_labels.asm build/u/battle_text.asm build/u/map_title.asm build/u/item_desc.asm build/u/item_desc9.asm build/u/item_name9.asm build/u/monster_name9.asm
gba-names: $(U_NAMES)
$(U_NAMES) &: $(GBA_ROM) tools/gba_names.py tools/gba_ai.py tools/gba_text.py tools/text_map.json tools/gba_field.py docs/notes/map_gba_snes.csv | $(GBA_FONTS)
	$(PYTHON) -I tools/gba_names.py $(GBA_ROM) build/u

# event scripts with the movie hooks (tools/movie_hooks.txt)
U_EVENTS = build/u/event_script.asm build/u/movie_hooks.asm build/u/npc_script.asm
$(U_EVENTS) &: field/data/event_script_jp.asm field/data/npc_script_jp.asm tools/event_patch.py tools/movie_hooks.txt
	mkdir -p build/u
	$(PYTHON) -I tools/event_patch.py $(U_EVENTS)
gba-names: $(U_EVENTS)

# treasures where and as Advance has them
U_TREAS = build/u/map_triggers1.asm build/u/map_triggers2.asm
$(U_TREAS) &: field/data/map_triggers1_jp.asm field/data/map_triggers2_jp.asm tools/gba_treasures.py tools/gba_field.py
	mkdir -p build/u
	$(PYTHON) -I tools/gba_treasures.py $(U_TREAS)
gba-names: $(U_TREAS)

# FF4 Advance data changes (tools/gba_data.py, docs/notes/gba_data.md)
U_DATA = build/u/attack_prop.asm build/u/item_price.asm build/u/item_proxy.asm build/u/equip_prop9.asm build/u/item_mask9.asm build/u/element_status.asm build/u/shop9.asm build/u/monster9.asm build/u/battle9.asm build/u/ai9.asm build/u/monster_pos9.asm
$(U_DATA) &: $(GBA_ROM) tools/gba_data.py tools/gba_ai.py battle/data/attack_prop_jp.asm menu/data/item_price_jp.asm battle/data/equip_prop_jp.asm
	$(PYTHON) -I tools/gba_data.py $(GBA_ROM) build/u
# the new monsters' sprites (tools/gba_monsters.py)
U_DATA += build/u/monster_gfx9.asm build/u/monster_gfxv9.asm build/u/monster_picv9.asm
build/u/monster_gfx9.asm build/u/monster_gfxv9.asm build/u/monster_picv9.asm &: $(GBA_ROM) tools/gba_monsters.py tools/gba_data.py tools/gba_ai.py btlgfx/data/monster_gfx_prop.asm btlgfx/data/monster_size.asm battle/data/battle_prop_jp.asm tools/gba_lunar.py
	$(PYTHON) -I tools/gba_monsters.py $(GBA_ROM) build/u

# the Grimoires' summons
U_DATA += build/u/lunar9.asm
build/u/lunar9.asm: $(GBA_ROM) tools/gba_lunar.py tools/gba_monsters.py tools/gba_ai.py btlgfx/data/summon_tilemap.asm btlgfx/data/summon_frame.asm btlgfx/gfx/monster_gfx5.asm
	$(PYTHON) -I tools/gba_lunar.py $(GBA_ROM) build/u
# Advance's battle effects
U_DATA += build/u/eff9.asm
build/u/eff9.asm: $(GBA_ROM) tools/gba_effects.py tools/gba_effects.json tools/gba_effect_sounds.json tools/gba_hit_sounds.json tools/gba_hits.json tools/gba_lz.py
	$(PYTHON) -I tools/gba_effects.py $(GBA_ROM) build/u
# the GBA's new field maps (tools/gba_field.py, P4)
U_DATA += build/u/field9.asm build/u/vm9.asm build/u/field9_map.bin build/u/field9_text.bin
build/u/field9.asm build/u/vm9.asm build/u/field9_map.bin build/u/field9_text.bin &: $(GBA_ROM) tools/gba_field.py tools/gba_actors.py tools/gba_fog.py tools/gba_events.py tools/gba_script.py tools/gba_switches.py tools/gba_switches.json tools/gba_text.py tools/gba_dlg.py tools/gba_tose.py tools/lzss9.py docs/notes/map_gba_snes.csv field/data/map_prop_jp.asm field/data/npc_prop_jp.asm
	$(PYTHON) -I tools/gba_field.py $(GBA_ROM) build/u
# the achievements (tools/gen_achievements.py, P8)
U_DATA += build/u/achieve9.asm build/u/achieve9.inc
build/u/achieve9.asm build/u/achieve9.inc &: $(GBA_ROM) tools/gen_achievements.py tools/achievements.txt tools/gba_sprites.py tools/gba_monsters.py tools/gba_events.py tools/gba_bestiary.py build/u/menu_glyph.bin battle/data/spell_list_init_jp.asm battle/data/spell_list_learned_jp.asm field/data/event_script_jp.asm
	$(PYTHON) -I tools/gen_achievements.py $(GBA_ROM) build/u
# the flight to the moon (tools/gba_flight.py)
U_DATA += build/u/flight9.asm
build/u/flight9.asm: $(GBA_ROM) tools/gba_flight.py tools/gba_lz.py
	$(PYTHON) -I tools/gba_flight.py $(GBA_ROM) build/u
# the dust of the Lunar Ruins (tools/gba_dust.py)
U_DATA += build/u/dust9.asm
build/u/dust9.asm: $(GBA_ROM) tools/gba_dust.py
	$(PYTHON) -I tools/gba_dust.py $(GBA_ROM) build/u
# Advance's opening film (tools/gba_intro.py)
U_DATA += build/u/intro9.asm
build/u/intro9.asm: $(GBA_ROM) tools/gba_intro.py tools/gba_intro.json tools/gba_field.py tools/gba_font.py tools/gba_text.py tools/gba_lz.py
	$(PYTHON) -I tools/gba_intro.py $(GBA_ROM) build/u
# .. two sounds of its own (tools/gba_film_sounds.py)
U_DATA += build/u/filmsnd9.asm
build/u/filmsnd9.asm: $(GBA_ROM) tools/gba_film_sounds.py
	$(PYTHON) -I tools/gba_film_sounds.py $(GBA_ROM) build/u
# the Music Player, and the sound program that tells it the channels' levels
U_DATA += build/u/music9.asm build/u/spc_data9.asm
build/u/music9.asm: $(GBA_ROM) tools/gba_music.py tools/gba_text.py tools/gba_font.py tools/gba_lz.py
	$(PYTHON) -I tools/gba_music.py $(GBA_ROM) build/u
build/u/spc_data9.asm: sound/data/spc_data.asm tools/gba_music.py tools/gba_film_sounds.py
	$(PYTHON) -I tools/gba_music.py --spc sound/data/spc_data.asm $@
# the staff roll in the ending (tools/gba_staff.py)
U_DATA += build/u/staff9.asm
build/u/staff9.asm: $(GBA_ROM) tools/gba_staff.py tools/gba_font.py tools/gba_text.py
	$(PYTHON) -I tools/gba_staff.py $(GBA_ROM) build/u
# the legend in the ending (tools/gba_verse.py)
U_DATA += build/u/verse9.asm
build/u/verse9.asm: $(GBA_ROM) tools/gba_verse.py tools/gba_font.py tools/gba_text.py
	$(PYTHON) -I tools/gba_verse.py $(GBA_ROM) build/u
# .. the sun, Earth and the moons there (tools/gba_sky.py)
U_DATA += build/u/sky9.asm
build/u/sky9.asm: $(GBA_ROM) tools/gba_sky.py tools/gba_lz.py build/u/verse9.asm ex/verse9.asm
	$(PYTHON) -I tools/gba_sky.py $(GBA_ROM) build/u
# the picture of the prologue (tools/gba_prologue.py)
U_DATA += build/u/prologue9.asm
build/u/prologue9.asm: $(GBA_ROM) tools/gba_prologue.py tools/gba_sky.py tools/gba_lz.py
	$(PYTHON) -I tools/gba_prologue.py $(GBA_ROM) build/u
# the world map's vehicles (tools/gba_vehicle.py, P4G G5)
U_DATA += build/u/vehicle9.asm
build/u/vehicle9.asm: $(GBA_ROM) tools/gba_vehicle.py tools/gba_field.py field/gfx/vehicle_gfx.asm
	$(PYTHON) -I tools/gba_vehicle.py $(GBA_ROM) build/u

# the characters' sprites (tools/gba_sprites.py, P4G G5)
U_DATA += build/u/battle_char_pal9.asm build/u/battle_char_gfx9.asm build/u/portrait9.asm build/u/sprite9.asm build/u/misc_battle_gfx9.asm build/u/misc_gfx9.asm
build/u/battle_char_pal9.asm build/u/battle_char_gfx9.asm build/u/portrait9.asm build/u/sprite9.asm build/u/misc_battle_gfx9.asm build/u/misc_gfx9.asm &: $(GBA_ROM) tools/gba_sprites.py tools/gba_lz.py tools/gba_field.py menu/gfx/portrait_gfx.asm menu/gfx/portrait_pal.asm field/gfx/map_sprite_gfx_jp.asm field/gfx/map_sprite_pal.asm btlgfx/gfx/misc_sprite_gfx_jp.asm btlgfx/gfx/battle_char_gfx.asm
	$(PYTHON) -I tools/gba_sprites.py $(GBA_ROM) build/u
# Advance's bestiary (tools/gba_bestiary.py, W3)
U_DATA += build/u/bestiary9.asm
build/u/bestiary9.asm: $(GBA_ROM) tools/gba_bestiary.py
	$(PYTHON) -I tools/gba_bestiary.py $(GBA_ROM) build/u
U_DATA += build/u/bestiary_pic9.asm
build/u/bestiary_pic9.asm: $(GBA_ROM) tools/gba_bestiary_pic.py tools/gba_monsters.py tools/gba_battle_bg.py
	$(PYTHON) -I tools/gba_bestiary_pic.py $(GBA_ROM) build/u

# the battle backgrounds (tools/gba_battle_bg.py, P4G G4)
U_DATA += build/u/battle_bg9.asm
build/u/battle_bg9.asm: $(GBA_ROM) tools/gba_battle_bg.py tools/gba_battle_bg2.py tools/gba_lz.py
	$(PYTHON) -I tools/gba_battle_bg.py $(GBA_ROM) build/u
# the world maps (tools/gba_world.py, P4G G3)
U_DATA += build/u/world9.asm
build/u/world9.asm: $(GBA_ROM) tools/gba_world.py tools/gba_lz.py tools/gba_field.py field/data/world_tileset.asm field/data/overworld_tilemap.asm field/data/underground_tilemap.asm field/data/moon_tilemap.asm $(wildcard field/data/world_triggers*.asm)
	$(PYTHON) -I tools/gba_world.py $(GBA_ROM) build/u
gba-names: $(U_DATA)

# build FF4 1.1 (J), the base of FF4 Ultimate, and check it against the
# original ROM (regression base)
check: ff4-jp1
	$(PYTHON) -I tools/check_rom.py $(FF4_JP1_PATH) caa15e97

# every test with a verdict, in parallel (test/run_all.py): make test, or
# make test T="trial kain" for those whose names contain a word
test: ff4u
	python3 -I test/run_all.py $(T)

# content progress (tools/progress.py): what the generators imported, what
# the tests and play-tests saw; rewrites its block in docs/status.md
progress: ff4u
	$(PYTHON) tools/gba_count.py $(GBA_ROM)
	$(PYTHON) -I tools/progress.py ff4

encode-jp: ff4-jp-data.json
	node tools/encode-ff4.js ff4-jp-data.json

encode-en: ff4-en-data.json
	node tools/encode-ff4.js ff4-en-data.json

# clean module subdirectories
MODULES_CLEAN = $(foreach M, $(MODULES_U), $(M)_clean)

%_clean:
	$(MAKE) -C $* clean

clean: $(MODULES_CLEAN)
	$(RM) -r $(ROM_DIR)

# ROM filenames
FF4_JP_PATH = $(ROM_DIR)/ff4-jp.sfc
FF4_JP1_PATH = $(ROM_DIR)/ff4-jp1.sfc
FF4_EN_PATH = $(ROM_DIR)/ff4-en.sfc
FF4_EN1_PATH = $(ROM_DIR)/ff4-en1.sfc
FF4_JPEZ_PATH = $(ROM_DIR)/ff4-jpez.sfc
FF4U_PATH = $(ROM_DIR)/ff4u.sfc

ff4-jp: $(FF4_JP_PATH)
ff4-jp1: $(FF4_JP1_PATH)
ff4-en: $(FF4_EN_PATH)
ff4-en1: $(FF4_EN1_PATH)
ff4-jpez: $(FF4_JPEZ_PATH)
ff4u: $(FF4U_PATH)

# set up target-specific variables
ff4-jp: VERSION_EXT = jp
ff4-jp: ASMFLAGS += -D ROM_VERSION=0

ff4-jp1: VERSION_EXT = jp1
ff4-jp1: ASMFLAGS += -D BUGFIX_WORLD_BATTLE=1 -D ROM_VERSION=1

ff4-en: VERSION_EXT = en
ff4-en: ASMFLAGS += -D LANG_EN=1 -D ROM_VERSION=0 -D SIMPLE_CONFIG=1 \
	-D BUGFIX_WORLD_BATTLE=1 -D BUGFIX_SYLPH_EFFECT=1

ff4-en1: VERSION_EXT = en1
ff4-en1: ASMFLAGS += -D LANG_EN=1 -D BUGFIX_REV1=1 -D ROM_VERSION=1 \
	-D SIMPLE_CONFIG=1 -D BUGFIX_WORLD_BATTLE=1 -D BUGFIX_SYLPH_EFFECT=1

ff4-jpez: VERSION_EXT = jpez
ff4-jpez: ASMFLAGS += -D ROM_VERSION=0 -D BUGFIX_WORLD_BATTLE=1 \
	-D EASY_VERSION=1 -D BUGFIX_REV1=1

# FF4 Ultimate: 1.1 (J) code and data, 8 MB extended LoROM, with the ex module
ff4u: VERSION_EXT = jpu
ff4u: ASMFLAGS += -D BUGFIX_WORLD_BATTLE=1 -D ROM_VERSION=1 -D ULTIMATE=1 $(EXTRA_ASMFLAGS)

# target-specific object filenames
OBJ_FILES_JP = $(foreach M, $(MODULES), $(M)/obj/$(M)_jp.o)
OBJ_FILES_JP1 = $(foreach M, $(MODULES), $(M)/obj/$(M)_jp1.o)
OBJ_FILES_EN = $(foreach M, $(MODULES), $(M)/obj/$(M)_en.o)
OBJ_FILES_EN1 = $(foreach M, $(MODULES), $(M)/obj/$(M)_en1.o)
OBJ_FILES_JPEZ = $(foreach M, $(MODULES), $(M)/obj/$(M)_jpez.o)
OBJ_FILES_U = $(foreach M, $(MODULES_U), $(M)/obj/$(M)_jpu.o)

# rules for making ROM files
$(FF4_JP_PATH): ff4-jp.lnk encode-jp $(OBJ_FILES_JP)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_JP)
	node tools/calc-checksum.js $@

$(FF4_JP1_PATH): ff4-jp.lnk encode-jp $(OBJ_FILES_JP1)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_JP1)
	node tools/calc-checksum.js $@

$(FF4_EN_PATH): ff4-en.lnk encode-en $(OBJ_FILES_EN)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_EN)
	node tools/calc-checksum.js $@

$(FF4_EN1_PATH): ff4-en.lnk encode-en $(OBJ_FILES_EN1)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_EN1)
	node tools/calc-checksum.js $@

$(FF4_JPEZ_PATH): ff4-jp.lnk encode-jp $(OBJ_FILES_JPEZ)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_JPEZ)
	node tools/calc-checksum.js $@

$(FF4U_PATH): ff4u.lnk encode-jp gba-names $(OBJ_FILES_U)
	@mkdir -p rom
	$(LINK) $(LINKFLAGS) -m $(@:sfc=map) -o $@ -C $< $(OBJ_FILES_U)
	node tools/calc-checksum.js $@

# run sub-make to create object files for each module
$(OBJ_FILES_JP): $(MODULES)
$(OBJ_FILES_JP1): $(MODULES)
$(OBJ_FILES_EN): $(MODULES)
$(OBJ_FILES_EN1): $(MODULES)
$(OBJ_FILES_JPEZ): $(MODULES)
$(OBJ_FILES_U): gba-names $(MODULES_U)
ex: gba-fonts gba-dlg $(GBA_BUILD)/dlg.asm

# rules for making modules in subdirectories
define MAKE_MODULE
$1/obj/$1_%.o:
	$$(MAKE) -C $1
endef

$(foreach M, $(MODULES_U), $(eval $(call MAKE_MODULE,$(M))))
