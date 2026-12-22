"""From power-on to Kaipo's inn, every frame checked: opening_play.py, then
mist_play.py from its last state (one emulator a process).
  python3 -I test/v3/kaipo_play.py [rom]"""
import subprocess
import sys

bad = 0
for t in ('opening_play', 'mist_play'):
    o = subprocess.run(['python3', '-I', 'test/v3/%s.py' % t] + sys.argv[1:2], capture_output=True, text=True)
    good = o.returncode == 0 and '-> ok' in o.stdout
    bad += not good
    print(t, 'ok' if good else 'BAD\n' + o.stdout[-1500:] + o.stderr[-800:], flush=True)
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
