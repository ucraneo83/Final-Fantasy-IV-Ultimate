"""The trial doors of the Lunar Ruins' hubs, entered by who beat Zeromus: as the party steps in, the door has
Advance's open picture (ex/field9.asm DOOR9_OPEN, and the door's place on the screen changes), and behind it is the
trial. The five whose trials trial_story.py plays; the other four doors are seen in doors_play.py and friends_play.py
on the way in. Until w75 they stayed shut in the picture. Kain's does on Advance too (KNOWN): his scene sends him in alone.
Run from the repo root: python3 -I test/v3/hub_doors.py [who ..] [-sheet]
"""
import sys
sys.path[:0] = ['test', 'test/v3', 'tools']
ARGS, sys.argv[1:] = sys.argv[1:], []
import trial_story as ts  # noqa: E402

bad, pics = [], []
KNOWN = {'kain'}
for who in [a for a in ARGS if a in ts.WHO] or ts.WHO:
    r = ts.Story(who)
    e, hub = r.e, r.here()
    r.idle()
    r.w.go(12 - r.crop[0], 35 - r.crop[1])
    e.poke(0x1CBA5, b'\0')
    w, h, d = e.rgb()
    box = [bytes(d)[3 * (y * w + 112):3 * (y * w + 128)] for y in range(90, 106)]
    seen, changed = 0, False
    for f in range(40):
        if f < 24:
            e.press('up', 1)
        else:
            e.run()
        seen = seen or e.wram()[0x1CBA5]
        if f == 3:
            w, h, d = e.rgb()
            changed = [bytes(d)[3 * (y * w + 112):3 * (y * w + 128)] for y in range(90, 106)] != box
            pics.append((w, h, bytes(d)))
    e.run(500)
    ok = hub == ts.WHO[who]['hub'] and 0x6C <= seen <= 0x6F and changed and r.here() not in (None, hub)
    print('%s: hub %s, the door %02x, then map %s %s' % (who, hub, seen, r.here(), 'ok' if ok else 'shut, as on Advance' if who in KNOWN else 'BAD'), flush=True)
    if not ok and who not in KNOWN:
        bad.append(who)
if '-sheet' in ARGS:
    from PIL import Image
    s = Image.new('RGB', (len(pics) * 258, 224))
    for k, (w, h, d) in enumerate(pics):
        s.paste(Image.frombytes('RGB', (w, h), d), (k * 258, 0))
    s.save('build/test/v3/pool/hub_doors.png')
print('-> %s' % ('ok' if not bad else 'FAIL'))
sys.exit(bool(bad))
