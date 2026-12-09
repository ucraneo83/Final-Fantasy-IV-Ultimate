import re, subprocess, sys
sys.path.insert(0, 'tools')
import gba_data
g = open('vanilla_gba/ff4a.gba', 'rb').read()
own = [int(x) for x in re.findall(r'\d', open('build/u/monster9.asm').read().split('MonsterAI9Own:')[1].split('\n')[1])]
res = {}
for k, o in enumerate(own):
    if not o: continue
    m = 224 + k
    forms = [n for n in range(512, 751) if any(mid == m for _, mid, _, _ in gba_data.gba_formation(g, n))]
    if not forms:
        res[m] = 'no formation'; print(m, res[m], flush=True); continue
    n = forms[0]
    out = subprocess.run(['timeout', '600', 'python3', 'build/test/v3/form9.py', str(n), '3'], capture_output=True, text=True).stdout
    lines = [l for l in out.splitlines() if l.startswith('formation') or l.startswith('after')]
    ok = len(lines) == 2 and lines[0].split('hp')[1] != lines[1].split('monsters')[1] or ('cecil 9999' not in lines[-1] if lines else False)
    res[m] = ('OK ' if ok else 'STUCK ') + str(n) + ' | ' + ' / '.join(lines)
    print(m, res[m], flush=True)
