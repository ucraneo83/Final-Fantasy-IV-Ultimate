"""Raw GBA script ops of map k from offset a to b (hex).
python3 build/r5_disrange.py 355 4cc 530"""
import sys
sys.path.insert(0, 'tools')
import gba_script as gs
g = open('vanilla_gba/ff4a.gba', 'rb').read()
k, a, b = int(sys.argv[1]), int(sys.argv[2], 16), int(sys.argv[3], 16)
s = gs.Script(g, gs.map_script_id(g, k))
for p in sorted(s.ops):
    if a <= p <= b:
        op, arg, n = s.ops[p]
        print('%04x: %02x %s' % (p, op, arg.hex()))
