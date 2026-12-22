"""Hooks that may come back with a dirty high byte of A. The SNES code keeps b
= 0 in 8-bit mode and uses tax / tay on it (FF4: MovePlayer's size mask: a
page of dialogue left b = the text's address, and a direction held as the box
closed put the party at row 0, off the map; 2026-12-22). For each routine the
original's code calls with jsl: every way out (rtl) after 16-bit work must
clear b (lda #0 / xba) or have saved it (xba / pha, or a 16-bit pha / pla).
A list to read, not a proof: python3 -I tools/dev/bhigh_lint.py [-v]"""
import glob
import re
import sys

calls = {}
for f in sum((glob.glob(d + '/*.asm') for d in ('field', 'menu', 'btlgfx', 'battle', 'cutscene')), []):
    if re.search(r'9\.asm$', f):
        continue                                             # (new screens: their own rules)
    for i, l in enumerate(open(f, encoding='latin-1')):
        m = re.match(r'\s*(?:@?\w*:\s*)?(?::\s*)?js[l]\s+(?:f:)?(\w+)', l)
        if m:
            calls.setdefault(m.group(1), []).append('%s:%d' % (f, i + 1))
n = 0
for f in sorted(glob.glob('ex/*.asm')):
    L = open(f).read().split('\n')
    for i, l in enumerate(L):
        m = re.match(r'(?:\.proc\s+(\w+)|(\w+):)', l)
        name = m and (m.group(1) or m.group(2))
        if not name or name not in calls:
            continue
        body = []
        for k in range(i, min(len(L), i + 400)):
            body.append(re.sub(r';.*', '', L[k]))
            if re.match(r'\.endproc', L[k]) or (m.group(2) and re.match(r'\s*(rtl|jml)', L[k])):
                break
        t = '\n'.join(body)
        if not re.search(r'\blonga\b|rep\s+#\$[23]0', t):
            continue
        outs = [k for k, b in enumerate(body) if re.search(r'\brtl\b', b)]
        clean = all('xba' in '\n'.join(body[max(0, k - 14):k]) for k in outs)
        if not clean:
            n += 1
            print('%-18s %s:%d  from %s' % (name, f, i + 1, ' '.join(calls[name][:3])))
print(n, 'to read')
