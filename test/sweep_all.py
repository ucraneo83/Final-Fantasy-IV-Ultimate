"""Every vanilla sub-map ($000-$17E) loaded with test/g2_sweep.py (3 at a
time), then read by test/sweep_read.py. Pass: at least 350 of the 383 load
at their start cell (2026-12-15: 351; the others have no walkable cell,
are world ids, or have an exit on the start cell: explained in the audit).
Output in build/test/v3/audit/sweep."""
import os
import subprocess
import sys

OUT = 'build/test/v3/audit/sweep'
JOBS = int(os.environ.get('FF4_JOBS', 3))
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    p = os.path.join(OUT, f)
    if os.path.isfile(p):
        os.remove(p)
ids = ['%x' % i for i in range(0x17F)]
procs = []
for k in range(JOBS):
    d = '%s/%d' % (OUT, k)
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ, SWEEP_OUT=d)
    log = open('%s/log%d.txt' % (OUT, k), 'w')
    procs.append(subprocess.Popen(['python3', '-I', 'test/g2_sweep.py'] + ids[k::JOBS],
                                  stdout=log, stderr=subprocess.STDOUT, env=env))
for p in procs:
    p.wait()
lines = []
for k in range(JOBS):
    lines += [l for l in open('%s/log%d.txt' % (OUT, k)) if 'Map_LoROM' not in l]
open(OUT + '/all.txt', 'w').writelines(sorted(lines))
r = subprocess.run(['python3', 'test/sweep_read.py', OUT + '/all.txt'], capture_output=True, text=True)
print(r.stdout.split('\n')[0])
n = int(r.stdout.split('ok (loaded at the start cell):')[1].split(';')[0])
margin = [l.strip() for l in lines if 'MARGIN' in l]
print('\n'.join(margin[:20]))
good = n >= 350 and not margin
print('->', 'ok' if good else 'FAIL')
sys.exit(0 if good else 1)
