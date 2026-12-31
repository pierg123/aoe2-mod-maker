"""The mod's script as C++ for the stand-in game. python3 conv.py [script] [out]"""

import re, os, sys

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '../mod'))
import data

x = open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, '../mod', data.FILE + '.xs')).read()
pre = open(os.path.join(H, '../ref/constants.xs')).read()
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(H, 'game.inc')
used = set(re.findall(r'\bc[A-Z]\w+', re.sub(r'"[^"]*"', '', x)))
consts = dict(re.findall(r'const int (\w+)\s*=\s*(-?\d+)', pre))
own = set(re.findall(r'\bint (c[A-Z]\w*) = -1;', x))
miss = [u for u in used - own if u not in consts]
assert not miss, miss
x = re.sub(r'"((?:[^"\\]|\\.)*)"', r'S("\1")', x)
x = re.sub(r'rule (\w+)\s+active\s+highFrequency\s*\{', r'void \1() {', x)
assert 'for (' not in x
x = x.replace('&&', '&').replace('||', '|')  # the game may evaluate both sides, so the stand-in always does
x = re.sub(r'\bfloat\b', 'double', x)
x = re.sub(r'\bvector\b', 'vec', x)
x = re.sub(r'\bstring\b', 'Str', x)
open(out, 'w').write(''.join(f'const int {u} = {consts[u]};\n' for u in sorted(used - own)) + x)
