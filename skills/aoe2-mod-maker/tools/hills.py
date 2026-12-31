"""Finds hill shapes that can freeze the game: python3 hills.py <file.aoe2scenario>
Every tile is compared with its eight neighbours (+ higher, 0 level, - lower). ref/shapes.json holds all shapes found on the maps of the game's own campaigns; anything else is reported.
In build.py: from hills import shape, SHAPES     and allow a height map H[x][y] only if shape(H, x, y) is in SHAPES or '00000000' for every tile."""

import sys, os, json, io, contextlib

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ref', 'shapes.json')
SHAPES = set(json.load(open(R)))
AROUND = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


def shape(H, x, y):
    n = len(H) - 1
    c = H[x][y]
    return ''.join('-0+'[max(-1, min(1, H[min(n, max(0, x + a))][min(n, max(0, y + b))] - c)) + 1] for a, b in AROUND)


def odd(H):
    return [(x, y) for x in range(len(H)) for y in range(len(H)) if shape(H, x, y) not in SHAPES and shape(H, x, y) != '00000000']


def steep(H):
    n = len(H)
    return [
        (x, y)
        for x in range(n)
        for y in range(n)
        for a, b in ((1, 0), (0, 1), (1, 1), (1, -1))
        if 0 <= x + a < n and 0 <= y + b < n and abs(H[x][y] - H[x + a][y + b]) > 1
    ]


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

    with contextlib.redirect_stdout(io.StringIO()):
        s = AoE2DEScenario.from_file(sys.argv[1])
    n = s.map_manager.map_size
    H = [[0] * n for _ in range(n)]
    for t in s.map_manager.terrain:
        H[t.x][t.y] = t.elevation
    o, j = odd(H), steep(H)
    print(f'{n} by {n} tiles, {sum(h > 0 for r in H for h in r)} raised')
    print('hill shapes the game never uses:', len(o), o[:20])
    print('steps higher than one:', len(j), j[:20])
    sys.exit(bool(o or j))
