"""A map on which everything the data mod changes can be seen at work, without playing a match. After build.py:

    python3 stage.py 74 4 448 280 70 109          the numbers of units and buildings you want to see
    python3 stage.py 74 4 workers                 also man and woman at every kind of work

Each kind of unit stands in a row of its own: three that stand, three that walk to and fro, and three that fight. Shooters aim at a red house that cannot fall, each row in another direction.
A wall (72, 117, 155) comes as a corner of a fortress: both directions with a gate each, a post, the two diagonals, and pieces that lose health step by step.
Writes out/<NAME> Stage.aoe2scenario. Put it into resources/_common/scenario of the mod for the test, and take it out again before publishing. Start it with Skirmish, Custom Scenario, and pick the mod under Data Mod.
"""

import os, sys

if len(sys.argv) < 2:
    sys.exit(__doc__)
from genieutils.datfile import DatFile
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
from AoE2ScenarioParser.datasets.players import ColorId
from AoE2ScenarioParser.datasets.object_support import Civilization, StartingAge
from AoE2ScenarioParser.datasets.trigger_lists import VictoryCondition, Operation
from change import NAME

H = os.path.dirname(os.path.abspath(__file__))
dat = os.path.join(H, 'out', NAME, 'resources/_common/dat/empires2_x2_p1.dat')
if not os.path.exists(dat):
    sys.exit('build the mod first: python3 build.py ...')
f = DatFile.parse(dat)
unit = lambda i: next((c.units[i] for c in f.civs[1:] if i < len(c.units) and c.units[i]), None)
workers = 'workers' in sys.argv
ids = [int(a) for a in sys.argv[1:] if a != 'workers']
gone = [i for i in ids if not unit(i)]
if gone:
    sys.exit(f'these units do not exist: {gone}')
men = [i for i in ids if unit(i).type != 80]
houses = [i for i in ids if unit(i).type == 80 and unit(i).class_ != 27]
walls = [i for i in ids if unit(i).class_ == 27]
N = min(240, max(80, 24 + 7 * len(men), 30 + 7 * len(houses) + 18 * len(walls)))
s = AoE2DEScenario.from_default()
mm, um, tm, pm = s.map_manager, s.unit_manager, s.trigger_manager, s.player_manager
mm.map_size = N
for t in mm.terrain:
    t.terrain_id = 0
    t.elevation = 0  # flat, hills of a wrong shape can freeze the game
pm.active_players = 2
for i, color, name in ((1, ColorId.BLUE, 'Blue'), (2, ColorId.RED, 'Red')):
    P = pm.players[i]
    P.civilization = Civilization.BYZANTINES
    P.lock_civ = True
    P.starting_age = StartingAge.DARK_AGE  # a later start has the upgrades of all ages before: a Militia would stand there as a Long Swordsman
    P.color = color
    P.tribe_name = name
    P.food = P.wood = P.gold = P.stone = 5000
    P.population_cap = 500
    P.initial_player_view_x = P.initial_camera_x = 24
    P.initial_player_view_y = P.initial_camera_y = 16
pm.players[2].set_none_ai()
pm.players[2].lock_personality = True  # or the Skirmish screen puts its own computer player there
s.option_manager.victory_condition = VictoryCondition.CUSTOM
add = lambda p, i, x, y, turn=0: um.add_unit(player=p, unit_const=i, x=x, y=y, rotation=turn).reference_id
add(1, 109, N - 6, N - 6)
add(2, 109, 6, N - 6)
add(2, 49, 12, N - 6)  # who owns nothing is defeated at once
start = tm.add_trigger('Start')
firm = []
walk = []
WAYS = [(6, 0), (4, 4), (0, 6), (-4, 4), (-6, 0), (-4, -4), (0, -6), (4, -4)]
for k, i in enumerate(men):
    u = unit(i)
    y = 10.5 + 7 * k
    [add(1, i, 8.5 + 1.2 * m, y) for m in range(3)]
    walk.append(([add(1, i, 15.5 + 1.2 * m, y) for m in range(3)], y))
    if u.type_50 and u.type_50.projectile_unit_id >= 0:
        dx, dy = WAYS[k % 8]
        x0, y0 = 38, y
        house = add(2, 70, x0 + dx, y0 + dy)
        firm.append(house)
        start.new_effect.task_object(
            selected_object_ids=[add(1, i, x0 + (0.9 * m if dx == 0 else 0), y0 + (0.9 * m if dx else 0)) for m in range(3)],
            source_player=1,
            location_object_reference=house,
        )
    else:
        for m in range(3):
            add(1, i, 36.5, y - 1 + m)
            add(2, i, 38.5, y - 1 + m)
        for p, x in ((1, 34), (2, 41)):  # somebody new comes only when one side has fewer than three left
            again = tm.add_trigger(f'Fight {i} of {p}', looping=True)
            again.new_condition.timer(8)
            again.new_condition.objects_in_area(
                quantity=3, object_list=i, source_player=p, area_x1=31, area_y1=int(y) - 3, area_x2=44, area_y2=int(y) + 3, inverted=True
            )
            again.new_effect.create_object(object_list_unit_id=i, source_player=p, location_x=x, location_y=int(y))
ways = [tm.add_trigger(n, enabled=n == 'There') for n in ('There', 'Back')]
for t, other, x in zip(ways, ways[::-1], (28, 15)):
    t.new_condition.timer(8)
    for group, y in walk:
        t.new_effect.task_object(selected_object_ids=group, source_player=1, location_x=x, location_y=int(y))
    t.new_effect.activate_trigger(trigger_id=other.trigger_id)
for k, i in enumerate(houses):
    add(1, i, 52 + 7 * (k % 3), 10 + 7 * (k // 3))
GATES = {72: (792, 796), 117: (487, 490), 155: (488, 491)}  # put down along x and along y
for k, i in enumerate(walls):  # x runs up to the right on the screen, y down to the right
    x, y = 52, 14 + 7 * ((len(houses) + 2) // 3) + 18 * k
    row = [add(1, i, x + m + 0.5, y + 0.5, 0) for m in range(4)] + [add(1, i, x + 8.5, y + 0.5, 0)]
    add(1, i, x + 9.5, y + 0.5, 2)  # the post in the corner
    side = [add(1, i, x + 9.5, y + 1.5 + m, 1) for m in range(4)] + [add(1, i, x + 9.5, y + 9.5, 1)]
    if i in GATES:
        add(1, GATES[i][0], x + 6, y + 0.5)
        add(1, GATES[i][1], x + 9.5, y + 7.5)
    [add(1, i, x + m + 0.5, y + 5.5 + m, 3) for m in range(4)]
    [add(1, i, x + m + 0.5, y + 14.5 - m, 4) for m in range(4)]
    for m, part in enumerate((0.35, 0.6, 0.85)):
        t = tm.add_trigger(f'Wall {i} under fire {m}')
        t.new_condition.timer(4 + 4 * m)
        t.new_effect.damage_object(quantity=int(unit(i).hit_points * part), selected_object_ids=[row[m], side[m]], source_player=1)
if workers:

    def job(place, x, y, owner=0):
        o = add(owner, place, x, y)
        start.new_effect.task_object(
            selected_object_ids=[add(1, 83, x - 1.5, y - 1.0), add(1, 293, x - 1.5, y + 1.0)], source_player=1, location_object_reference=o
        )

    y = N - 24
    add(1, 562, 30, y + 5)
    add(1, 584, 42, y + 5)
    add(1, 68, 54, y + 5)
    [add(0, 411, 24.5 + m, y + 3.5) for m in range(4)]
    job(411, 26.5, y + 0.5)
    job(66, 38.5, y + 0.5)
    job(102, 44.5, y + 0.5)
    job(59, 52.5, y + 0.5)
    job(50, 60.5, y + 0.5, 1)
    job(594, 66.5, y + 0.5)  # tree, gold, stone, bushes, farm, sheep
for h in firm:
    start.new_effect.change_object_hp(quantity=30000, selected_object_ids=[h], source_player=2, operation=Operation.SET)
start.new_effect.modify_resource(quantity=500, tribute_list=4, source_player=1, operation=Operation.ADD)  # room for everything you train
start.new_effect.change_view(source_player=1, location_x=26, location_y=16)
out = os.path.join(H, 'out', NAME + ' Stage.aoe2scenario')
s.write_to_file(out)
back = AoE2DEScenario.from_file(out)
print(
    out,
    os.path.getsize(out),
    'bytes,',
    sum(len(back.unit_manager.get_player_units(p)) for p in (0, 1, 2)),
    'units,',
    len(back.trigger_manager.triggers),
    'triggers',
)
