"""Find out what the game really does. Makes a map that plays small scenes by itself and writes down, once a second, health and place of everybody you want to watch.

    python3 measure.py example > scenes.py                 scenes to start from
    python3 measure.py make "Slow Test" scenes.py          writes "Slow Test.aoe2scenario" and "Slow Test.names.json" into this folder
    python3 measure.py read "Slow Test.xsdat"              prints what was measured. The game puts the record into the profile folder, the names have to lie beside it

Start the map with Skirmish, Custom Scenario, and wait a minute. For a data mod pick it under Data Mod. Nobody has to do anything.
A scene needs somebody to compare with: the same unit without the ability. Leave 15 tiles between scenes with auras. Red stands still and does not hit back unless told to.

What scenes.py can use:
    put(player, unit, x, y, name=None, health=None, hurt=None)     places a unit and gives it back. With a name it is watched. health: gives it so much, also as its maximum. hurt: takes so much away, so that it can be healed
    at(second).hit(a, b)  .walk(a, x, y)  .gone(a)  .falls(a)      orders: a attacks or heals b, walks, is taken away, dies
    at(second).make(player, unit, x, y)  .angry(a)                 a new unit; a unit that fights back
    at(second).script('...')                                       a line of XS, in a trigger of its own, so that an error there stops nothing else
    SCRIPT = '''...'''                                             functions of your own for it
    note('gold', 'xsPlayerAttribute(1, 3)')                        a number to watch. Ready for it: count(player, unit)
"""

import json, runpy, signal, struct, sys

if hasattr(signal, 'SIGPIPE'):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)

EXAMPLE = '''# does the poison of an archer work, and does it add up?
SCRIPT = """
void poisons(int unit = 0, int p = 1, float perMinute = 300.0, float secs = 10.0) {
    xsResetTaskAmount(); xsTaskAmount(0, 0.0 - perMinute); xsTaskAmount(1, secs); xsTaskAmount(2, 1.0); xsTaskAmount(4, 109.0); xsTask(unit, 157, 0 - 1, p);
    xsEffectAmount(cSetAttribute, unit, 63, 144.0, p);
}
"""
at(3).script('poisons(4);')
archer = put(1, 4, 6, 8)
target = put(2, 74, 10, 8, 'poisoned', health=3000)
at(5).hit(archer, target)
at(14).gone(archer)

other = put(1, 7, 6, 24)                              # a Skirmisher, who has no poison, to compare with
target = put(2, 74, 10, 24, 'only hit', health=3000)
at(5).hit(other, target)
at(14).gone(other)
note('gold', 'xsPlayerAttribute(1, 3)')
'''


def make(name, source):
    from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
    from AoE2ScenarioParser.datasets.object_support import Civilization, StartingAge
    from AoE2ScenarioParser.datasets.players import ColorId
    from AoE2ScenarioParser.datasets.trigger_lists import AttackStance, Operation, VictoryCondition

    s = AoE2DEScenario.from_default()
    um, tm, pm = s.unit_manager, s.trigger_manager, s.player_manager
    names, ids, notes, whose, places, when, lines = [], [], [], {}, [], {}, []
    first = tm.add_trigger('Before')
    first.new_condition.timer(1)

    def put(player, unit, x, y, name=None, health=None, hurt=None):
        r = um.add_unit(player=player, unit_const=unit, x=x + 0.5, y=y + 0.5).reference_id
        whose[r] = player
        places.append((x, y))
        me = dict(selected_object_ids=[r], source_player=player)
        if health:
            first.new_effect.change_object_hp(quantity=health, operation=Operation.SET, **me)
        if hurt:
            first.new_effect.damage_object(quantity=hurt, **me)
        if player == 2:
            first.new_effect.change_object_stance(attack_stance=AttackStance.NO_ATTACK_STANCE, **me)
        if name:
            names.append(name)
            ids.append(r)
            first.new_effect.change_object_name(message=name, **me)
            first.new_effect.change_object_caption(message=name[:14], **me)
        return r

    class at:
        def __init__(self, second):
            self.second = second

        @property
        def e(self):
            if self.second not in when:
                when[self.second] = tm.add_trigger(f'Second {self.second}')
                when[self.second].new_condition.timer(self.second)
            return when[self.second]

        def hit(self, a, b):
            self.e.new_effect.task_object(selected_object_ids=[a], source_player=whose[a], location_object_reference=b)

        def walk(self, a, x, y):
            places.append((x, y))
            self.e.new_effect.task_object(selected_object_ids=[a], source_player=whose[a], location_x=x, location_y=y)

        def gone(self, a):
            self.e.new_effect.remove_object(selected_object_ids=[a], source_player=whose[a])

        def falls(self, a):
            self.e.new_effect.kill_object(selected_object_ids=[a], source_player=whose[a])

        def angry(self, a):
            self.e.new_effect.change_object_stance(selected_object_ids=[a], source_player=whose[a], attack_stance=AttackStance.AGGRESSIVE_STANCE)

        def make(self, player, unit, x, y):
            places.append((x, y))
            self.e.new_effect.create_object(object_list_unit_id=unit, source_player=player, location_x=x, location_y=y)

        def script(self, line):
            t = tm.add_trigger(f'Script {len(lines)}')
            t.new_condition.timer(self.second)
            t.new_effect.script_call(message=f'line{len(lines)}();')
            lines.append(line)

    scene = runpy.run_path(source, dict(put=put, at=at, note=lambda name, value: notes.append((name, value)), SCRIPT=''))
    assert names, 'nobody is watched: give somebody a name'
    size = max(60, max(max(p) for p in places) + 20)
    s.map_manager.map_size = size
    for t in s.map_manager.terrain:
        t.terrain_id, t.elevation = 11, 0
    [put(p, 109, size - 6, y) for p, y in ((1, size - 6), (2, 6))]  # who owns nothing is defeated at once
    pm.active_players = 2
    for i, color, title in ((1, ColorId.BLUE, 'Blue'), (2, ColorId.RED, 'Red')):
        P = pm.players[i]
        P.civilization, P.lock_civ, P.color, P.tribe_name = Civilization.FRANKS, True, color, title
        P.starting_age = StartingAge.DARK_AGE  # a later start brings the improvements of all ages before
        P.food = P.wood = P.gold = P.stone = 1000 if i == 1 else 0
        P.population_cap = 200
        P.initial_player_view_x = P.initial_camera_x = places[0][0] + 10
        P.initial_player_view_y = P.initial_camera_y = places[0][1] + 6
    pm.players[2].set_none_ai()
    pm.players[2].lock_personality = True  # or the Skirmish screen puts its own computer player there
    s.option_manager.victory_condition = VictoryCondition.CUSTOM
    first.new_effect.modify_resource(quantity=100, tribute_list=4, source_player=1, operation=Operation.ADD)  # room to train
    xs = (
        f"""int who = -1; int buf = -1; int nT = 0;
int count(int p = 1, int unit = 0) {{ int a = xsGetPlayerUnitIds(p, unit, buf); return (xsArrayGetSize(a)); }}
{scene['SCRIPT'].strip()}
"""
        + '\n'.join(f'void line{i}() {{ {l} }}' for i, l in enumerate(lines))
        + f"""
void put(int k = 0, int f = 0, float v = 0.0) {{ xsWriteInt(777000777); xsWriteInt(xsGetWorldTime()); xsWriteInt(k); xsWriteInt(f); xsWriteInt(0 + v * 1000.0); }}
void measure() {{
    if (who < 0) {{
        who = xsArrayCreateInt({len(ids)}, -1, "who"); buf = xsArrayCreateInt(1, -1, "buf");
"""
        + '\n'.join(f'        xsArraySetInt(who, {k}, {r});' for k, r in enumerate(ids))
        + f"""
    }}
    bool ok = xsCreateFile(nT > 0); if (ok == false) return;
    for (k = 0; < {len(ids)}) {{
        int id = xsArrayGetInt(who, k);
        if (xsDoesUnitExist(id)) {{ vector p = xsGetUnitPosition(id); put(k, 0, xsGetUnitHitpoints(id)); put(k, 1, xsVectorGetX(p)); put(k, 2, xsVectorGetY(p)); }}
    }}
"""
        + '\n'.join(f'    put(1000, {i}, 0.0 + {v});' for i, (_, v) in enumerate(notes))
        + """
    xsCloseFile(); nT = nT + 1;
}
"""
    )
    s.xs_manager.initialise_xs_trigger(insert_index=0)
    s.xs_manager.xs_trigger.effects[0].message = xs
    t = tm.add_trigger('Measure', looping=True)
    t.new_condition.timer(1)
    t.new_effect.script_call(message='measure();')
    s.write_to_file(name + '.aoe2scenario')
    json.dump(dict(names=names, notes=[n for n, _ in notes]), open(name + '.names.json', 'w'))
    print(f'{name}.aoe2scenario: {len(names)} watched, map of {size} by {size} tiles. Look above for errors of the script checker')


def read(path):
    base = path[:-6] if path.endswith('.xsdat') else path
    info = json.load(open(base + '.names.json'))
    b = open(path, 'rb').read()
    v = struct.unpack(f'<{len(b) // 4}i', b[: len(b) // 4 * 4])
    seen = {}
    for i in range(0, len(v) - 4, 5):
        assert v[i] == 777000777, 'this is not a record of such a map'
        seen.setdefault(v[i + 2], {}).setdefault(v[i + 1] / 1000, {})[v[i + 3]] = v[i + 4] / 1000
    for k, name in enumerate(info['names']):
        t = sorted(seen.get(k, {}))
        print(f'\n{name}' + ('' if t else ': never there'))
        last = None
        for a, c in zip(t, t[1:]):
            r, n = seen[k][a], seen[k][c]
            pace = ((r[1] - n[1]) ** 2 + (r[2] - n[2]) ** 2) ** 0.5 / (c - a)
            row = (n[0], round(pace, 1))
            if row != last:
                print(f'  second {c:5.1f}: health {n[0]:7.1f} ({n[0] - r[0]:+.1f}), {pace:.2f} tiles a second, at {n[1]:.1f}, {n[2]:.1f}')
            last = row
        if t and t[-1] < max(max(x) for x in seen.values()) - 2:
            print(f'  gone after second {t[-1]:.0f}')
    if info['notes']:
        print('\nnumbers: ' + ', '.join(info['notes']))
        last = None
        for t in sorted(seen.get(1000, {})):
            row = [seen[1000][t].get(i) for i in range(len(info['notes']))]
            if row != last:
                print(f'  second {t:5.1f}: ' + ', '.join(f'{x:g}' for x in row))
            last = row


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['example']:
        print(EXAMPLE, end='')
    elif a[:1] == ['make'] and len(a) == 3:
        make(a[1], a[2])
    elif a[:1] == ['read'] and len(a) == 2:
        read(a[1])
    else:
        sys.exit(__doc__)
