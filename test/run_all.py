"""make test: every test with a verdict, in parallel, one line each.

  python3 test/run_all.py            # all (needs rom/ff4u.sfc: make ff4u)
  python3 test/run_all.py -j 4 trial # some (names containing 'trial'), 4 at a time

A test passes when its last line ends with '-> ok' or is one of the plain
verdicts below; a test passes alone, so none shares files with another
(each writes its own names in build/test/v3/pool/); `after` marks a test
that needs another's output. Exit status 1 when any test fails. The verdicts
go to build/test/results.json (make progress reads them).
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
import zlib

PY = ['python3', '-I']
# name: (command, verdict check on the last output line(s), after, seconds)
T = {}


def add(name, cmd, ok, after=None, secs=6000):
    T[name] = (cmd, ok, after, secs)


def arrow(out):                                  # "... -> ok"
    return out.rstrip().endswith('-> ok') or '-> ok (' in out.rstrip().splitlines()[-1]


add('make-check', ['make', 'check'], lambda o: 'matches the original ROM' in o)
# ROM room (docs/sequel_readiness.md rule 6): the base game's remaining work
# must leave this much free until the 8 MB layout (W4)
ROM_FLOOR_KB = 256
add('rom-space', PY + ['tools/rom_space.py', '--floor', str(ROM_FLOOR_KB)],
    lambda o: o.rstrip().endswith('-> ok'), secs=60)
add('newgame', PY + ['test/newgame_smoke.py', '18000'], lambda o: '-> ok' in o)
add('map-sweep', PY + ['test/sweep_all.py'], lambda o: '-> ok' in o)
add('face_test', PY + ['test/v3/face_test.py'], lambda o: '-> ok' in o)
add('dash', PY + ['test/v3/dash.py'], lambda o: '-> ok' in o)
add('door', PY + ['test/v3/door.py'], lambda o: '-> ok' in o)
add('rooms', PY + ['test/v3/rooms.py'], lambda o: '-> ok' in o)
add('page_turn', PY + ['test/v3/page_turn.py'], lambda o: '-> ok' in o)
add('sky', PY + ['test/v3/sky.py'], lambda o: '-> ok' in o)
add('npc_pal', PY + ['test/v3/npc_pal.py'], lambda o: '-> ok' in o)
add('layers', PY + ['test/v3/layers.py'], lambda o: '-> ok' in o)
add('cave_water', PY + ['test/v3/cave_water.py'], lambda o: '-> ok' in o)
add('bg2_stream', PY + ['test/v3/bg2_stream.py'], lambda o: '-> ok' in o)
add('world_rows', PY + ['test/v3/world_rows.py'], lambda o: '-> ok' in o)
add('world_places', PY + ['test/v3/world_places.py'], lambda o: '-> ok' in o)
add('dlg_repeats', PY + ['test/v3/dlg_repeats.py'], lambda o: '-> ok' in o)
add('prophecy', PY + ['test/v3/prophecy.py'], lambda o: '-> ok' in o)
add('wander', PY + ['test/v3/wander.py'], lambda o: '-> ok' in o)
add('crush', PY + ['test/v3/crush.py'], lambda o: '-> ok' in o)
add('speakers', PY + ['test/v3/speakers.py'], lambda o: '-> ok' in o)
add('bounds', PY + ['test/v3/bounds.py'], lambda o: '-> ok' in o)
add('doors_out', PY + ['test/v3/doors_out.py'], lambda o: '-> ok' in o)
add('crawl', PY + ['test/v3/crawl.py'], lambda o: '-> ok' in o)
add('margin', PY + ['test/v3/margin.py'], lambda o: 'margin: all ok' in o)
add('anims', PY + ['test/v3/anims.py'], lambda o: 'anims: all ok' in o)
add('shake', PY + ['test/v3/shake.py'], lambda o: 'shake: all ok' in o)
add('map_names', PY + ['test/v3/map_names.py'], lambda o: 'map names: all ok' in o)
add('flight', PY + ['test/v3/flight.py'], lambda o: 'flight: all ok' in o)
add('menu_boss', PY + ['test/v3/menu_boss.py'], lambda o: 'menu_boss: all ok' in o)
add('vehicles', PY + ['test/v3/vehicles.py'], lambda o: 'vehicles: all ok' in o)
add('movie_back', PY + ['test/v3/movie_back.py'], lambda o: 'movie_back: all ok' in o or 'movie_back: skipped' in o)
add('counters', PY + ['test/v3/counters.py'], lambda o: '-> ok' in o)
add('dlg_timing', PY + ['test/v3/dlg_timing.py'], lambda o: '-> ok' in o)
add('achievements', PY + ['test/v3/achievements.py'], lambda o: '-> ok' in o)
add('boss_kills', PY + ['test/v3/boss_kills.py'], lambda o: '-> ok' in o)
# (test/v3/kaipo_play.py's four chapters, each its own test)
for t, u in (('opening_play', None), ('mist_play', 'opening_play'), ('damcyan_play', 'mist_play'), ('antlion_play', 'damcyan_play')):
    add(t, PY + ['test/v3/%s.py' % t], lambda o: '-> ok' in o, after=u)
add('hobs_play', PY + ['test/v3/hobs_play.py'], lambda o: '-> ok' in o, after='antlion_play')
add('fabul_play', PY + ['test/v3/fabul_play.py'], lambda o: '-> ok' in o, after='hobs_play')
add('ship_play', PY + ['test/v3/ship_play.py'], lambda o: '-> ok' in o, after='fabul_play')
add('ordeals_play', PY + ['test/v3/ordeals_play.py'], lambda o: '-> ok' in o, after='ship_play')
add('baron_play', PY + ['test/v3/baron_play.py'], lambda o: '-> ok' in o, after='ordeals_play')
add('troia_play', PY + ['test/v3/troia_play.py'], lambda o: '-> ok' in o, after='baron_play')
add('zot_play', PY + ['test/v3/zot_play.py'], lambda o: '-> ok' in o, after='troia_play')
add('underworld_play', PY + ['test/v3/underworld_play.py'], lambda o: '-> ok' in o, after='zot_play')
add('babil_play', PY + ['test/v3/babil_play.py'], lambda o: '-> ok' in o, after='underworld_play')
add('eblan_play', PY + ['test/v3/eblan_play.py'], lambda o: '-> ok' in o, after='babil_play')
add('upper_play', PY + ['test/v3/upper_play.py'], lambda o: '-> ok' in o, after='eblan_play')
add('sealed_play', PY + ['test/v3/sealed_play.py'], lambda o: '-> ok' in o, after='upper_play')
add('giant_play', PY + ['test/v3/giant_play.py'], lambda o: '-> ok' in o, after='sealed_play')
add('zemus_play', PY + ['test/v3/zemus_play.py'], lambda o: '-> ok' in o, after='giant_play')
# what is not in the story's way: the land of the summons, the Sylphs (before the Giant, and late), the tail
# collector, Odin and Excalibur, Bahamut, the last dungeon's side rooms
for t, a, u in (('feymarch_play', [], 'giant_play'), ('sylph_play', [], 'sealed_play'),
                ('sylph_late', ['late'], 'feymarch_play'), ('grotto_play', [], 'feymarch_play'),
                ('bahamut_play', [], 'grotto_play'), ('depths_play', [], 'zemus_play')):
    add(t, PY + ['test/v3/%s.py' % ('sylph_play' if a else t)] + ['rom/ff4u.sfc'] * bool(a) + a, arrow, after=u)
add('rules', PY + ['test/rules/rules.py'], arrow)                 # (Advance's battle code beside ours)
add('ai_scripts', PY + ['test/rules/ai_scripts.py'], arrow)            # (the original monsters' scripts, Advance's beside ours)
add('places', PY + ['test/rules/places.py'], arrow)                  # (who comes back stands where he stood, as on Advance)
add('scene_sounds', PY + ['test/rules/scene_sounds.py'], arrow)        # (songs and sounds of the scenes, Advance's beside ours)
add('wall_steps', PY + ['test/v3/wall_steps.py'], arrow)
add('quiz_plates', PY + ['test/v3/quiz_plates.py'], arrow)
add('ruin_chest', PY + ['test/v3/ruin_chest.py'], arrow)
add('ruins_play', PY + ['test/v3/ruins_play.py'], arrow, after='zemus_play', secs=12000)
add('doors_play', PY + ['test/v3/doors_play.py'], arrow, after='ruins_play', secs=12000)      # (five trials by their own doors, in one go)
add('trials_play', PY + ['test/v3/trials_play.py'], arrow, after='grotto_play')
for g in 'ab':                                              # (Zeromus beaten by the friends, their trials' doors)
    add('friends_' + g, PY + ['test/v3/friends_play.py', g], lambda o: o.rstrip().endswith('-> ok'), after='grotto_play', secs=15000)
for k in '12345':                                               # (every town, castle and side cave of both worlds)
    add('places_' + k, PY + ['test/v3/places_play.py', 'rom/ff4u.sfc', 'part', k], arrow, after='grotto_play', secs=12000)
add('mesen_play', PY + ['test/v3/mesen_play.py', 'rom/ff4u.sfc', '12000'], arrow)     # (another emulator, where there is one)
add('party_signs', PY + ['test/v3/party_signs.py'], arrow)
add('signs_busy', PY + ['test/v3/signs_busy.py'], arrow)    # (in frames that take too long)
add('dmg_numbers', PY + ['test/v3/dmg_numbers.py'], arrow)
add('telescope', PY + ['test/v3/telescope.py'], arrow)      # (Agart's: the moon as on Advance)
add('dlg_edge', PY + ['test/v3/dlg_edge.py'], arrow)              # (the box's edges on Mesen, where there is one)
add('achieve_play', PY + ['test/v3/achieve_play.py'], arrow, after='bahamut_play')      # (the list, in the played game)
add('left', PY + ['test/v3/left.py'], arrow)                    # (who leaves is put away for the Hall)
add('rest', PY + ['test/v3/rest.py'], arrow)                    # (who rests: the kept too)
add('hot_floor', PY + ['test/v3/hot_floor.py'], arrow)          # (ground that hurts, a poisoned step)
add('people_states', PY + ['test/v3/people_states.py'], arrow)  # (who says what when)
add('effects', PY + ['test/v3/effects.py', '-j', os.environ.get('FF4_JOBS', '2')], lambda o: '-> ok' in o)
add('hits', PY + ['test/v3/hits.py', '-j', '2'], lambda o: '-> ok' in o)
add('summons', PY + ['test/v3/summons.py', '-j', '2'], lambda o: '-> ok' in o)
add('way_back', PY + ['test/v3/way_back.py'], lambda o: '-> ok' in o)
add('reflect_react', PY + ['test/v3/reflect_react.py'], lambda o: '-> ok' in o)
add('prayers', PY + ['test/v3/prayers.py'], lambda o: '-> ok' in o)
add('bg_ground', PY + ['test/v3/bg_ground.py'], lambda o: '-> ok' in o)
add('monster_flash', PY + ['test/v3/monster_flash.py'], arrow)     # (about to act, and dying: Advance's colours)
add('lose', PY + ['test/v3/lose.py'], arrow)                       # (all fall: the title, the saves, a saved game)
add('nmi_stack', PY + ['test/v3/nmi_stack.py'], arrow)             # (crowded moments of a battle: w50 to w78 crashed)
add('foot_fights', PY + ['test/v3/foot_fights.py', '-n', '1'], arrow, secs=12000)     # (random fights on foot, nobody helped)
for k in '1234':                                                # (the same on every map that has random fights: 164)
    add('foot_maps_' + k, PY + ['test/v3/foot_fights.py', 'every', k + '/4'], arrow, secs=14000)
add('fair_bosses', PY + ['test/v3/fair_fights.py', 'bosses'], arrow, secs=14000)      # (every boss to his last form, the same)
for k in range(1, 9):                                           # (every formation once, the same)
    add('fair_%d' % k, PY + ['test/v3/fair_fights.py', 'all', '%d/8' % k], arrow, secs=14000)
add('hub_doors', PY + ['test/v3/hub_doors.py'], arrow)             # (the trials' doors open in the picture)
add('bag_scroll', PY + ['test/v3/bag_scroll.py'], arrow)           # (a full bag, scrolled: no letter lost)
for k in 'ab':
    add('hands_' + k, PY + ['test/v3/hands.py', k], arrow)          # (the pointing hand on every screen, and its blinking)
add('bg_fade', PY + ['test/v3/bg_fade.py'], arrow)                 # (the scenery's colours going to black)
add('new_player', PY + ['test/v3/new_player.py'], lambda o: '-> ok' in o)
add('intro_film', PY + ['test/v3/intro_film.py'], lambda o: '-> ok' in o)
add('treasure_screen', PY + ['test/v3/treasure_screen.py'], lambda o: '-> ok' in o)
add('equip_full', PY + ['test/v3/equip_full.py'], lambda o: '-> ok' in o)
add('gradient', PY + ['test/v3/gradient.py'], lambda o: '-> ok' in o)
add('battle_items', PY + ['test/v3/battle_items.py', '-j', '2'], lambda o: '-> ok' in o)
add('ending_scenes', PY + ['test/v3/ending_scenes.py'], lambda o: '-> ok' in o)
add('yesno', PY + ['test/v3/yesno.py'], lambda o: '-> ok' in o)
add('music_player', PY + ['test/v3/music_player.py', 'screen'], lambda o: '-> ok' in o)
add('music_songs', PY + ['test/v3/music_player.py', 'songs'], lambda o: '-> ok' in o)
add('clear_save', PY + ['test/v3/clear_save.py'], lambda o: '-> ok' in o)
add('magic_lists', PY + ['test/v3/magic_lists.py'], lambda o: '-> ok' in o, after='antlion_play')
add('battle_again', PY + ['test/v3/battle_again.py'], lambda o: '-> ok' in o)
add('turn_time', PY + ['test/v3/turn_time.py'], lambda o: '-> ok' in o)
add('field_cells', PY + ['test/v3/field_cells.py'], lambda o: '-> ok' in o)
add('menu_return', PY + ['test/v3/menu_return.py'], lambda o: '-> ok' in o)
add('face_party', PY + ['test/v3/face_party.py'], lambda o: '-> ok' in o)
add('secret_gate', PY + ['test/v3/secret_gate.py'], lambda o: '-> ok' in o)
add('bbg_deck', PY + ['test/v3/bbg_deck.py'], lambda o: '-> ok' in o)
add('screen_bar', PY + ['test/v3/screen_bar.py'], lambda o: '-> ok' in o)
add('dlg_box', PY + ['test/v3/dlg_box.py'], lambda o: '-> ok' in o)
add('npc_walk', PY + ['test/v3/npc_walk.py'], lambda o: '-> ok' in o)
add('config_menu', PY + ['test/v3/buttons.py', 'config_menu'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('bestiary_kills', PY + ['test/v3/bestiary_kills.py'], lambda o: '-> ok' in o)
add('bestiary_list', PY + ['test/v3/buttons.py', 'bestiary_list'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('menu_borders', PY + ['test/v3/menu_borders.py'], lambda o: '-> ok' in o)
add('bestiary_pic', PY + ['test/v3/buttons.py', 'bestiary_pic'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('status_sprites', PY + ['test/v3/status_sprites.py'], lambda o: '-> ok' in o)
add('prologue', PY + ['test/v3/prologue.py'], lambda o: '-> ok' in o)
add('world_menu', PY + ['test/v3/world_menu.py'], lambda o: '-> ok' in o)
add('menu_trans', PY + ['test/v3/menu_trans.py'], lambda o: '-> ok' in o)
add('leader_flicker', PY + ['test/v3/leader_flicker.py'], lambda o: '-> ok' in o)
add('sprite_frames', PY + ['test/v3/sprite_frames.py'], lambda o: '-> ok' in o)
add('main_blocks', PY + ['test/v3/main_blocks.py'], lambda o: '-> ok' in o)
add('menu_ram', PY + ['test/v3/menu_ram.py'], lambda o: '-> ok' in o)
add('width_lint', ['python3', 'tools/dev/width_lint.py'], lambda o: 'widths: no label' in o)
add('items_screen', PY + ['test/v3/buttons.py', 'items_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('equip_screen', PY + ['test/v3/buttons.py', 'equip_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('status_screen', PY + ['test/v3/buttons.py', 'status_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('opening_npc', PY + ['test/v3/opening_npc.py'], lambda o: '-> ok' in o)
add('order_screen', PY + ['test/v3/order_screen.py'], lambda o: '-> ok' in o)
add('save_screen', PY + ['test/v3/buttons.py', 'save_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('shop_screen', PY + ['test/v3/buttons.py', 'shop_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('fat_name', PY + ['test/v3/buttons.py', 'fat_name'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('magic_screen', PY + ['test/v3/buttons.py', 'magic_screen'], lambda o: '-> ok' in o and '-> buttons ok' in o)
add('menu_tiles', PY + ['test/v3/menu_tiles.py'], arrow)          # (letters, shades, the hand; the pictures: menu_all.py)
add('title_menu', PY + ['test/v3/title_menu.py'], lambda o: '-> ok' in o)
for k in '1234':                                                # (the old monsters, dot by dot as Advance painted them)
    add('monster_art_' + k, PY + ['test/v3/monster_art.py', k + '/4'], arrow)
for t in ('walk_steps', 'face_npcs', 'battle_start'):    # (what the player saw, 2026-12-21)
    add(t, PY + ['test/v3/%s.py' % t], lambda o: '-> ok' in o)
add('over_bridge', PY + ['test/v3/over_bridge.py'], lambda o: '-> ok' in o)     # (seen on a walkway over another way)
add('treasures', PY + ['test/treasures.py'], lambda o: '-> ok' in o)    # (where Advance has them, and to be reached)
add('levels', PY + ['test/levels.py'], lambda o: '-> ok' in o)      # (every map can be walked through)
for t in ('inn_layers', 'mist_fx', 'b_clean', 'far_floor', 'scenes_sky'):                          # (the way to Kaipo, 2026-12-22)
    add(t, PY + ['test/v3/%s.py' % t], lambda o: '-> ok' in o)
add('saveload', PY + ['test/v3/saveload.py'], lambda o: "live ext marker b'ULTIMATE'" in o)
for t in ('gauge', 'kana', 'kept', 'story_sprites'):                 # (2026-12-23)
    add(t, PY + ['test/v3/%s.py' % t], lambda o: '-> ok' in o)
add('ruin_walk', PY + ['test/v3/ruin_walk.py', '41'], lambda o: '-> ok' in o)
for t in ('trial_twins_walk', 'trial_edge_walk'):
    add(t, PY + ['test/v3/%s.py' % t], lambda o: '-> ok' in o)
for t in ('kain', 'edward', 'rydia', 'yang'):            # (played whole, Advance's scripts acting: 2026-12-25)
    add('trial_' + t, PY + ['test/v3/trial_story.py', t, '--no'], lambda o: '-> ok' in o)
add('floors', PY + ['test/v3/floor_story.py', '-j', os.environ.get('FF4_JOBS', '3')], lambda o: '-> ok' in o)      # (the ruins' floors with people)
for t in ('hall', 'ruin_bottom', 'party_lines', 'moon_battles'):
    add(t, PY + ['test/v3/%s.py' % t] + (['-j', '3'] if t == 'party_lines' else []), lambda o: '-> ok' in o)
add('trial_cecil', PY + ['test/v3/trial_cecil.py', '-j', '3'], lambda o: '-> ok' in o)      # (its rooms, acted)
add('trial_rosa', PY + ['test/v3/trial_rosa.py', '-j', '3'], lambda o: '-> ok' in o)
add('trial_cid', PY + ['test/v3/trial_cid.py', '-j', '2'], lambda o: '-> ok' in o)
add('trial_bbg', PY + ['test/v3/trial_bbg.py'], lambda o: '-> ok' in o)          # (battle backgrounds)


def verdict(out):
    """Nothing in it speaks against its `-> ok`: the last arrow with a verdict is ok, no line says BAD. (Until
    2026-12-30 any `-> ok` in the output was enough: trial_twins_walk prints one for each leg, and its last one,
    lost, passed)"""
    said = re.findall(r'-> +(ok|FAIL|\d+ (?:BAD|FAIL))', out)
    return (not said or said[-1] == 'ok') and not re.search(r'^BAD\b', out, re.M)


def run(name):
    cmd, ok, after, secs = T[name]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=secs)
        out = (r.stdout + r.stderr)
    except subprocess.TimeoutExpired as ex:
        os.makedirs('build/test/logs', exist_ok=True)
        with open('build/test/logs/%s.log' % name, 'wb') as f:       # (how far it came)
            f.writelines(t if isinstance(t, bytes) else t.encode() for t in (ex.stdout, ex.stderr) if t)
        return name, False, 'timeout after %d s' % secs, time.time() - t0
    out = '\n'.join(l for l in out.splitlines() if 'Map_LoROM' not in l and 'Map_JumboLoROM' not in l)
    try:
        good = bool(ok(out)) and r.returncode == 0 and verdict(out)
    except Exception as ex:                      # a crashed test fails
        good, out = False, out + '\n(verdict check: %r)' % ex
    last = out.strip().splitlines()[-1][:110] if out.strip() else '(no output)'
    os.makedirs('build/test/logs', exist_ok=True)
    with open('build/test/logs/%s.log' % name, 'w') as f:        # what it said, whole, passed or not
        f.write(out)
    if not good:
        with open('build/test/fail_%s.log' % name, 'w') as f:
            f.write(out)
        what = [l[:200] for l in out.splitlines() if l.startswith('BAD')]
        last += ''.join('\n    ' + l for l in what[:20])     # (each fault, in the run's own output)
    return name, good, last, time.time() - t0


def main():
    args = sys.argv[1:]
    jobs = 6
    if '-j' in args:
        i = args.index('-j')
        jobs = int(args[i + 1])
        del args[i:i + 2]
    rest = '--rest' in args                      # go on with a run that was stopped: not
    args = [a for a in args if a != '--rest']    # what passed on this same ROM
    names = [n for n in T if not args or any(a in n for a in args)]
    crc = '%08X' % zlib.crc32(open('rom/ff4u.sfc', 'rb').read())
    os.makedirs('build/test/v3/pool', exist_ok=True)
    for d in ('world', 'bbg', 'sweepf', 'open', 'sweep', 'audit'):
        os.makedirs('build/test/v3/' + d, exist_ok=True)
    fails, t0 = [], time.time()
    try:                                         # verdicts for make progress
        results = json.load(open('build/test/results.json'))
    except (OSError, ValueError):
        results = {}
    if rest:
        had = [n for n in names if results.get(n, {}).get('ok') and results[n].get('rom') == crc]
        names = [n for n in names if n not in had]
        print('%d passed before on %s' % (len(had), crc), flush=True)
    # the longest first (last run's times), so that none is left running alone
    took = {'opening_play': 200, 'mist_play': 400, 'damcyan_play': 200, 'antlion_play': 300, 'hobs_play': 300, 'fabul_play': 300, 'ship_play': 200, 'ordeals_play': 500, 'baron_play': 700}
    took.update({n: v['secs'] for n, v in results.items() if 'secs' in v})
    names.sort(key=lambda n: -took.get(n, 60))
    # a test starts when the one it goes on from (`after`) is done: chapters of
    # the play-through wait for one another (until 2026-12-22 there were two
    # rounds only, and the later chapters found states left by older runs)
    def tail(n):                                 # the time of all that waits for it
        return took.get(n, 60) + max([tail(m) for m in names if T[m][2] == n] or [0])

    names.sort(key=lambda n: -tail(n))
    done, waiting, running = set(), list(names), {}
    with cf.ThreadPoolExecutor(jobs) as ex:
        while waiting or running:
            for n in [n for n in waiting if T[n][2] not in names or T[n][2] in done]:
                if len(running) >= jobs:
                    break
                waiting.remove(n)
                running[ex.submit(run, n)] = n
            for f in cf.wait(running, return_when=cf.FIRST_COMPLETED).done:
                del running[f]
                name, good, last, secs = f.result()
                done.add(name)
                print('%-18s %-4s %4ds  %s' % (name, 'ok' if good else 'FAIL', secs, last), flush=True)
                try:                             # (another run beside this one saves here too)
                    results = json.load(open('build/test/results.json'))
                except (OSError, ValueError):
                    pass
                results[name] = {'ok': good, 'last': last.splitlines()[0], 'secs': round(secs),
                                 'at': time.strftime('%Y-%m-%d %H:%M'), 'rom': crc}
                json.dump(results, open('build/test/results.json', 'w'), indent=1, sort_keys=True)
                if not good:
                    fails.append(name)
    print('%d tests, %d failed, %d s%s' % (len(names), len(fails), time.time() - t0,
                                           ': ' + ' '.join(fails) if fails else ''))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
