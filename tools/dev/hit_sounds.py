"""Advance's sound of every weapon's blow: from the log of its sound engine (build/eff/blows.txt, a line a
weapon: "GBA right,left [(frame, 'number'), ..]"; as effect_sounds.py) to tools/gba_hit_sounds.json:
weapon (Advance's id) -> the numbers heard when it strikes. 81, 84, 10, 9f are the menu's and the battle's.

  python3 tools/dev/hit_sounds.py
"""
import json
import re

if __name__ == '__main__':
    out = {}
    for line in open('build/eff/blows.txt'):
        m = re.match(r"GBA (\w+),(\w+) (\[.*\])", line)
        if m:
            right, left = int(m[1], 16), int(m[2], 16)
            seen = [int(s, 16) for n, s in eval(m[3]) if n > 165 and s not in ('81', '84', '10', '9f')]
            if seen:
                out['%03x' % (left if right == 0x4D and left != 0x54 else right)] = list(dict.fromkeys(seen))
    out.setdefault('04d', out['04e'])
    del out['139']                              # Scrap Metal: only thrown, nobody can hold it
    with open('tools/gba_hit_sounds.json', 'w') as f:
        f.write('{' + ',\n'.join(', '.join('"%s": %s' % kv for kv in sorted(out.items())[i:i + 8]) for i in range(0, len(out), 8)) + '}\n')
    print(len(out), 'weapons')
