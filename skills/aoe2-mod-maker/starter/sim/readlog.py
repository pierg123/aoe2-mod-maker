"""Prints the record that the map wrote in the real game: <profile folder>\\profile\\<name of the scenario>.xsdat. python3 readlog.py <file>
Copy the file only while the game is closed. Give every code of logw() in engine.xs a line in TEXT."""

import struct, sys

TEXT = {
    0: 'a new game, version {a}',
    1: 'start-up: {a} problems, script rate {b}',
    10: 'wave {a} begins with {b} enemies',
    11: 'wave {a} is beaten, {b} enemies so far',
    12: 'the hero falls in wave {a} after {b} enemies',
    13: 'won, {a} enemies beaten, script rate {b}',
    20: 'bought {a} for {b} gold',
}
raw = open(sys.argv[1], 'rb').read()
n = len(raw) // 4
v = struct.unpack(f'<{n}i', raw[: n * 4])
i = 0
while i + 4 < n:
    if v[i] == 777000777:
        t, c, a, b = v[i + 1 : i + 5]
        print(f'{t / 1000:8.1f}s ', TEXT.get(c, 'code {c}: {a} {b}').format(a=a, b=b, c=c))
        i += 5
    else:
        i += 1
