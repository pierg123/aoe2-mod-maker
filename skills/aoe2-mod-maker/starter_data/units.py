"""A table of every unit that has a place where it is trained, for each nation: python3 units.py <empires2_x2_p1.dat> [units.csv]
Names are the short internal ones of the game. Every nation holds a copy of nearly all units; its technology tree decides which ones it really gets.
"""

import sys, csv

if len(sys.argv) < 2:
    sys.exit(__doc__)
from genieutils.datfile import DatFile

f = DatFile.parse(sys.argv[1])
RES = {0: 'food', 1: 'wood', 2: 'stone', 3: 'gold'}
n = 0
with open(sys.argv[2] if len(sys.argv) > 2 else 'units.csv', 'w', newline='', encoding='utf-8') as h:
    w = csv.writer(h)
    w.writerow('nation nation_name unit name health speed made_at food wood stone gold'.split())
    for ci, c in enumerate(f.civs[1:], 1):
        for u in c.units:
            at = [t.unit_id for t in u.creatable.train_locations if t.unit_id > 0] if u and u.creatable else []
            if not at:
                continue
            cost = {RES[r.type]: r.amount for r in u.creatable.resource_costs if r.type in RES and r.flag}
            w.writerow(
                [ci, c.name, u.id, u.name, u.hit_points, round(u.speed or 0, 3), ' '.join(map(str, at)), *[cost.get(k, '') for k in RES.values()]]
            )
            n += 1
print(n, 'rows,', len(f.civs) - 1, 'nations')
