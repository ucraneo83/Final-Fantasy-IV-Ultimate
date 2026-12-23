"""Labels reached with another accumulator width than the assembler assumes.

ca65 follows the source from top to bottom: after "longa / rts" the next
label is assembled a16 even if the branch that comes to it is a8, and an
immediate there gets 3 bytes (a BRK at run time). For each branch or jump to
a local label (@x, named, unnamed; since 2026-12-22 also each call of a
routine of the same file) in ex/*.asm and menu/*9.asm: its width
against the width at the label; shown when the label's code has an
accumulator immediate before the next width change.
  python3 tools/dev/width_lint.py [files]"""
import glob
import re
import sys

SET = {'shorta': 8, 'longa': 16, 'longai': 16, 'shortai': 8, 'shorta0': 8, '.a8': 8, '.a16': 16}
IMM = re.compile(r'^(lda|cmp|and|ora|eor|adc|sbc|bit)$')
BR = {'beq', 'bne', 'bcc', 'bcs', 'bmi', 'bpl', 'bvc', 'bvs', 'bra', 'brl', 'jmp', 'jsr', 'jsl'}


def scan(path):
    lines = open(path, errors='replace').read().split('\n')
    w, items, scope, proc = None, [], '', ''
    skip = []
    for n, raw in enumerate(lines, 1):
        s = raw.split(';')[0].rstrip()
        t = s.strip()
        low = t.lower()
        if low.startswith('.if'):                       # the ULTIMATE side only
            skip.append(re.match(r'\.if\s+!\s*ultimate', low) is not None or
                        (skip[-1] if skip else False))
            continue
        if low.startswith('.else') and skip:
            skip[-1] = not skip[-1] or (skip[-2] if len(skip) > 1 else False)
            if not re.search('x', 'x'):
                pass
            continue
        if low.startswith('.endif') and skip:
            skip.pop()
            continue
        if skip and skip[-1]:
            continue
        if low.startswith('.proc'):
            proc = t.split()[1]
            items.append(['L', n, proc, proc, proc, w])
        m = re.match(r'^(@?\w*):(?!=)\s*(.*)$', t)
        lab = None
        if m and not t.startswith('.'):
            lab, t = m.group(1), m.group(2)
            if lab and not lab.startswith('@'):
                scope = lab
        if lab is not None:
            items.append(['L', n, lab, scope, proc, w])
        if not t:
            continue
        op = t.split()[0].lower()
        arg = t[len(op):].strip()
        if op in SET:
            w = SET[op]
        items.append(['I', n, op, arg, scope, w])
        if op == 'plp':
            items.append(['P', n])
    return items


def lint(path):
    it = scan(path)
    out = []
    unnamed = [k for k, x in enumerate(it) if x[0] == 'L' and x[2] == '']
    for k, x in enumerate(it):
        if x[0] != 'I' or x[2] not in BR or x[5] is None:
            continue
        a = x[3]
        tgt = None
        if re.match(r'^:[+]+$', a):
            c = [u for u in unnamed if u > k]
            tgt = c[len(a) - 2] if len(c) > len(a) - 2 else None
        elif re.match(r'^:[-]+$', a):
            c = [u for u in unnamed if u < k]
            tgt = c[-(len(a) - 1)] if len(c) >= len(a) - 1 else None
        elif a.startswith('@'):
            tgt = next((j for j, y in enumerate(it) if y[0] == 'L' and y[2] == a and y[3] == x[4]), None)
        elif re.match(r'^\w+$', a):
            c = [j for j, y in enumerate(it) if y[0] == 'L' and y[2] == a]
            tgt = min(c, key=lambda j: abs(j - k)) if c else None
        if tgt is None:
            continue
        lw = it[tgt][5]
        if lw is None or lw == x[5]:
            continue
        for y in it[tgt + 1:tgt + 40]:                  # a width set first: fine
            if y[0] == 'P' or y[0] == 'I' and y[2] in SET:
                break
            if y[0] == 'I' and IMM.match(y[2]) and y[3].startswith('#'):
                out.append('%s:%d: %s %s (a%d) -> line %d assembled a%d: %s %s at line %d' % (
                    path, x[1], x[2], a, x[5], it[tgt][1], lw, y[2], y[3], y[1]))
                break
            if y[0] == 'I' and y[2] in ('rts', 'rtl', 'bra', 'jmp', 'jml', 'brl'):
                break
    return out


files = sys.argv[1:] or sorted(glob.glob('ex/*.asm') + glob.glob('menu/*9.asm'))
bad = [m for f in files for m in lint(f)]
print('\n'.join(bad) if bad else 'widths: no label reached with the other width')
sys.exit(1 if bad else 0)
