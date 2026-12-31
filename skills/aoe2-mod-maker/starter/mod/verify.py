"""Reads the finished scenario back and checks it. Add your own checks at the end."""

import sys, os, re
from data import *
from gen import generate
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

bad = []
ok = lambda c, m: None if c else bad.append(m)
s = AoE2DEScenario.from_file(os.path.join(HERE, 'out', NAME + '.aoe2scenario'))
um, tm, mm = s.unit_manager, s.trigger_manager, s.map_manager
U = {u.reference_id: (p, u) for p in range(9) for u in um.units[p]}
ok(len(U) == sum(len(u) for u in um.units), 'two units have the same number')
for i, p, o in ((RUNNER, 1, 448), (TC1, 1, 109), (TC2, 2, 109), (SW1, 1, 49), (SW2, 2, 49), (SHOP, 1, SHOPID)):
    ok(i in U and U[i][0] == p and U[i][1].unit_const == o, f'unit {i}')
ok(mm.map_size == MAP, 'size')
ok(all(t.elevation == 0 for t in mm.terrain), 'hills: allow only the shapes in ref/shapes.json, see facts.md')
xs = tm.triggers[0].effects[0].message
ok(xs.strip() == generate()[0].strip(), 'the script in the scenario is not the generated one')
texts = re.findall(r'"([^"]*)"', xs)
ok(max(map(len, texts)) <= 250, 'a text in the script is too long')
ok(not [t for t in texts if '%' in t], 'percent sign in a text')
ok({t.name for t in tm.triggers} >= {'Tick', 'Bin 0', 'Bin 1', 'Bin 2'} and len({t.name for t in tm.triggers}) == len(tm.triggers), 'triggers')
wood = {(int(u.x), int(u.y)) for p, u in U.values() if p == 0 and u.unit_const in (411, 349, 350)}


def area(x, y):
    seen = {(x, y)}
    q = [(x, y)]
    while q:
        a, b = q.pop()
        for n in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if 0 <= n[0] < MAP and 0 <= n[1] < MAP and n not in seen and n not in wood:
                seen.add(n)
                q.append(n)
    return seen


for u in TOK:
    ok(
        u not in s.player_manager.players[1].disabled_units and u not in {q.unit_const for _, q in U.values()},
        f'the button unit {u} is switched off or stands on the map',
    )
A = area(*CAMP)
for g in GATES:
    ok(g in A, f'no way from the gate {g} to the camp')
ok(BIN not in A, 'the bin can be reached on foot')
for o, f, n in FX.values():
    for z in ('x1', 'x2'):
        p = os.path.join(HERE, 'art', f'{f}_{z}.sld')
        ok(os.path.exists(p), f'mod/art/{f}_{z}.sld is missing')
        if os.path.exists(p):
            m = int.from_bytes(open(p, 'rb').read(8)[6:8], 'little')
            ok(m == n, f'{f}_{z}.sld holds {m} pictures, the game wants {n}')
    ok(o not in {u.unit_const for _, u in U.values()}, f'the prop {o} stands on the map, it would look like the effect and vanish with it')
ok(
    max(WAVES) <= int(re.search(r'^@int eU (\d+)', open(os.path.join(HERE, 'engine.xs')).read(), re.M).group(1)),
    'a wave is larger than the list eU in engine.xs',
)
print('all checks passed' if not bad else 'PROBLEMS:\n' + '\n'.join(bad[:30]))
sys.exit(bool(bad))
