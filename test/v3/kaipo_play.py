"""From power-on to Edward's joining in Damcyan, every frame checked:
opening_play.py, mist_play.py (to Kaipo's inn), damcyan_play.py and
antlion_play.py, each from the last's state (one emulator a process).
  python3 -I test/v3/kaipo_play.py [rom]"""
import subprocess
import sys

bad = 0
for t in ('opening_play', 'mist_play', 'damcyan_play', 'antlion_play'):
    o = subprocess.run(['python3', '-I', 'test/v3/%s.py' % t] + sys.argv[1:2], capture_output=True, text=True)
    good = o.returncode == 0 and '-> ok' in o.stdout
    bad += not good
    print(t, 'ok' if good else 'BAD\n' + o.stdout[-1500:] + o.stderr[-800:], flush=True)
print('->', '%d BAD' % bad if bad else 'ok')
sys.exit(bool(bad))
