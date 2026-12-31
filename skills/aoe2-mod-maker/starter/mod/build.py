"""Builds the scenario file: map, units, triggers and the generated script."""

import random, math, os
from data import *
from gen import generate
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
from AoE2ScenarioParser.datasets.terrains import TerrainId as T
from AoE2ScenarioParser.datasets.players import ColorId
from AoE2ScenarioParser.datasets.object_support import Civilization, StartingAge
from AoE2ScenarioParser.datasets.trigger_lists import Comparison, PanelLocation, VictoryCondition


def clear(x, y):
    """How many tiles away the next open ground is; 0 or less is open ground."""
    d = [math.hypot(x - CAMP[0] - 0.5, y - CAMP[1] - 0.5) - CAMPR, math.hypot(x - BIN[0] - 0.5, y - BIN[1] - 0.5) - 4.5] + [
        math.hypot(x - a, y - b) - 3.6 for a, b in (TC1AT, TC2AT, SW1AT, SW2AT)
    ]
    d += [math.hypot(x - a - 0.5, y - b - 0.5) - 4.5 for a, b in GATES]
    for gx, gy in GATES:
        dx, dy = CAMP[0] - gx, CAMP[1] - gy
        L = math.hypot(dx, dy)
        t = max(0, min(1, ((x - 0.5 - gx) * dx + (y - 0.5 - gy) * dy) / L**2))
        d.append(math.hypot(x - 0.5 - gx - t * dx, y - 0.5 - gy - t * dy) - PATHW - 0.5)
    return min(d)


def build(path=None):
    R = random.Random(5)
    s = AoE2DEScenario.from_default()
    mm, um, tm, pm = s.map_manager, s.unit_manager, s.trigger_manager, s.player_manager
    mm.map_size = MAP
    for x in range(MAP):
        for y in range(MAP):  # flat on purpose: odd hill shapes freeze the game, see facts.md
            t = mm.get_tile(x, y)
            d = clear(x + 0.5, y + 0.5)
            t.elevation = 0
            t.terrain_id = int(R.choice([T.GRASS_1, T.GRASS_2, T.GRASS_2]) if d <= 0 else T.FOREST_OAK)
    num = iter(range(3000, 100000))
    add = lambda p, o, x, y, i=None: um.add_unit(p, o, x, y, reference_id=i or next(num))
    add(1, 448, 62, 4, RUNNER)
    add(1, 109, *TC1AT, TC1)
    add(2, 109, *TC2AT, TC2)
    add(1, 49, *SW1AT, SW1)
    add(2, 49, *SW2AT, SW2)
    add(1, SHOPID, SHOPAT[0] + 0.5, SHOPAT[1] + 0.5, SHOP)
    for p in (1, 2):
        for dx, dy in ((0, 0), (-12, 0), (12, 0), (0, -12), (0, 12)):
            add(p, 1775, CAMP[0] + dx + 0.5, CAMP[1] + dy + 0.5)  # map revealers
    n = 0
    for x in range(1, MAP - 1):
        for y in range(1, MAP - 1):
            if clear(x + 0.5, y + 0.5) > 0:
                add(0, R.choice([411, 349, 350]), x + 0.5, y + 0.5)
                n += 1
    pm.active_players = 2
    for i, (name, col) in enumerate([('You', ColorId.BLUE), ('Enemies', ColorId.RED)], 1):
        P = pm.players[i]
        P.civilization = Civilization.BYZANTINES
        P.lock_civ = True
        P.starting_age = (
            StartingAge.DARK_AGE
        )  # whoever starts later has the upgrades of all ages before: a Militia would stand there as a Long Swordsman
        P.color = col
        P.tribe_name = name
        P.food = P.wood = P.gold = P.stone = 0
        P.population_cap = 500
        P.human = i == 1
        P.disabled_units = OFFU
        P.disabled_techs = OFFT  # never list a button unit here: it would not come back
        P.initial_player_view_x = P.initial_camera_x = CAMP[0]
        P.initial_player_view_y = P.initial_camera_y = CAMP[1]
    pm.players[2].set_none_ai()
    pm.players[2].lock_personality = True
    s.option_manager.victory_condition = VictoryCondition.CUSTOM
    s.option_manager.lock_teams = True
    xs, left = generate()
    assert '//' not in xs and not left, left
    for i, v in VARS.items():
        tm.add_variable(v, i)
    s.xs_manager.initialise_xs_trigger(insert_index=0)
    s.xs_manager.xs_trigger.effects[0].message = xs
    t = tm.add_trigger('Tick', looping=True, enabled=True)
    t.new_effect.script_call(message='tick();')
    for p in (0, 1, 2):
        t = tm.add_trigger(f'Bin {p}', looping=True, enabled=True)
        t.new_effect.remove_object(source_player=p, area_x1=BIN[0] - 3, area_y1=BIN[1] - 3, area_x2=BIN[0] + 3, area_y2=BIN[1] + 3)
    for i, (o, _, _) in enumerate(FX.values()):  # clears one kind of effect of one owner when the script says so
        for j, p in enumerate((2, 1)):
            t = tm.add_trigger(f'Clear {o} of {p}', looping=True, enabled=True)
            t.new_condition.variable_value(quantity=1, variable=20 + 2 * i + j, comparison=Comparison.EQUAL)
            t.new_effect.remove_object(object_list_unit_id=o, source_player=p, area_x1=0, area_y1=0, area_x2=MAP - 1, area_y2=MAP - 1)

    def alarm(name, secs, conds, text):
        t = tm.add_trigger(name)
        t.new_condition.timer(timer=secs)
        for c, q in conds:
            t.new_condition.variable_value(quantity=q, variable=19, comparison=c)
        t.new_effect.display_instructions(
            object_list_unit_id=448,
            source_player=1,
            display_time=600,
            instruction_panel_position=PanelLocation.BOTTOM,
            message=f'{NAME.upper()} {VERSION}: {text} Please screenshot this screen, including any error text.',
        )

    alarm('Script did not load', 8, [(Comparison.EQUAL, 0)], 'the script did not load.')
    alarm('Script stopped', 30, [(Comparison.LARGER, 0), (Comparison.LESS, 99)], 'start-up stopped at step <Startup>.')
    t = tm.add_trigger('Protect')
    t.new_effect.disable_object_deletion(selected_object_ids=[RUNNER, TC1, SW1, SHOP], source_player=1)
    t.new_effect.change_object_name(selected_object_ids=[SHOP], source_player=1, message='Shop')
    for i, p in ((TC1, 1), (TC2, 2), (SW1, 1), (SW2, 2), (SHOP, 1)):
        t.new_effect.disable_unit_attackable(selected_object_ids=[i], source_player=p)
        t.new_effect.disable_unit_targeting(selected_object_ids=[i], source_player=p)
    t = tm.add_trigger(
        'Status',
        display_on_screen=True,
        display_as_objective=True,
        mute_objectives=True,
        description_order=99,
        short_description='Wave <Wave>\nEnemies left <Enemies left>\nFallen <Fallen>',
        description='Fight off all waves.',
    )
    t.new_condition.player_defeated(source_player=0)
    s.message_manager.instructions = (
        f'{NAME.upper()} {VERSION}\n\nFight off {NWAVES} waves with your hero. Every enemy brings {KILLGOLD} gold. Click the Donjon to spend it.'
    )
    um.reference_id_generator = iter(range(next(num), 10**6))  # what triggers and scripts make needs numbers above everything on the map
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    path = path or os.path.join(HERE, 'out', NAME + '.aoe2scenario')
    s.write_to_file(path)
    print(
        os.path.basename(path),
        'units',
        sum(len(u) for u in um.units),
        'trees',
        n,
        'triggers',
        len(tm.triggers),
        'script',
        len(xs),
        'file',
        os.path.getsize(path),
    )
    return path


if __name__ == '__main__':
    build()
