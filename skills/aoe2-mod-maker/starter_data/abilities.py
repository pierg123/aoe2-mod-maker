"""Abilities without a script. Each one is copied from a unit of the game that has it already, so the game knows how to do it. All of them were seen in the real game, the numbers behind them were measured there (30 December 2026). Used in change(f) of change.py:

    import abilities as A
    A.plunder(f, [74, 75, 77], 5)                               5 gold for every enemy they defeat
    A.heals(f, [38], 30)                                        30 health a minute. A minus loses health, for things that fade away
    ghost = A.child(f, 75, 'Ghost', look='captain')             a unit nobody can train, it only comes from something else
    A.leaves(f, [74], ghost)                                    when one falls, the other stands up in his place (as the Konnik's rider)
    A.becomes(f, [38], 283, below=30)                           turns into the other one below 30 health, or above=... (as the Jian Swordsman)
    A.slow(f, [93], percent=40, seconds=6)                      whoever they hit walks 40 percent slower. Lasts as long as you say, counted from the first hit; hits in that time do not prolong it
    A.poison(f, [7], per_minute=300, seconds=10)                whoever they hit loses 5 health a second for 10 seconds. Every hit adds its own: a fast unit poisons many times over
    A.on_hit(f, [77], A.ATTACK, -3, seconds=5)                  the same with any other attribute (only speed and healing were tried)
    A.aura(f, [1790], [74, 75], A.SPEED, 1.5, tiles=6)          friends of these kinds are faster near him. The game draws the circle by itself
    A.aura(f, [125], [93], A.HEALING, plus=120, tiles=6)        they heal 2 health a second near him
    A.aura(f, [434], [74], A.SPEED, 0.5, tiles=6, enemies=True) enemies of these kinds crawl near him
    A.medic(f, [753])                                           heals wounded friends as the Monk does, told or by itself, 2 health a second
    A.mends(f)                                                  workers make wounded soldiers whole again with the hammer. Their own repair task does nothing for soldiers
    A.switch(f, [75], A.IGNORES_ARMOR)                          every hit counts in full (as the Leitis)
    A.switch(f, [473], A.STRIPS_ARMOR)                          every hit takes a point of armor away (as the Obuch)

on_hit, slow and poison work for melee units and for shooters; for shooters they belong to the unit, not to its shot. The panel shows what an aura does, but not that somebody is slowed.

python3 abilities.py <empires2_x2_p1.dat> 1790 2579            shows what units of the game can do. Find one that does what you want and copy its task with give().
"""

import copy, sys

SPEED, ATTACK, RELOAD, HEALING = 5, 9, 10, 109  # attributes, the same numbers as in Constants.xs
FOOD, WOOD, STONE, GOLD = range(4)
IGNORES_ARMOR, STRIPS_ARMOR, AURA, ON_HIT = (
    1,
    4,
    32,
    128,
)  # the switches of attribute 63, "combat ability". An aura, or an ability that acts on a hit, sleeps until its switch is set
KIND = {
    3: 'gets into a building or ship',
    7: 'fights',
    101: 'builds',
    104: 'converts',
    105: 'heals',
    106: 'repairs',
    107: 'goes over to whoever finds it',
    110: 'gathers',
    111: 'trades',
    121: 'is no longer selected when it gets work',
    125: 'unpacks and attacks',
    132: 'picks up relics',
    133: 'charges at the enemy',
    135: 'takes somebody along',
    136: 'brings what it carries',
    150: 'attacks and pulls back',
    151: 'brings in resources by itself',
    152: 'hurts what it rides over',
    153: 'takes in resources wherever it stands',
    154: 'gets something for a kill',
    155: 'aura: changes units near it',
    156: 'brings an extra unit when it is trained',
    157: 'whoever is hit is changed for a while',
    158: 'turns into another unit at a share of its health',
    159: 'walks on land and water',
    160: 'changes with its health',
    161: 'gives back what it cost',
    164: 'brings something more when it gathers',
}  # after the names in the game's own Constants.xs, cTaskType...


def units(f, ids, nations=None):
    for c in range(1, len(f.civs)) if nations is None else nations:
        for i in ids:
            if i < len(f.civs[c].units) and f.civs[c].units[i]:
                yield c, f.civs[c].units[i]


def tasks(f, unit, kind):
    """the tasks of one kind that a unit of the game has"""
    for c in f.civs[1:]:
        if unit < len(c.units) and c.units[unit] and c.units[unit].bird:
            found = [t for t in c.units[unit].bird.tasks if t.action_type == kind]
            if found:
                return copy.deepcopy(found)
    raise SystemExit(f'unit {unit} has no task of kind {kind}. An update of the game may have changed it: python3 abilities.py <dat> {unit}')


def give(u, task, **change):
    """hangs a copy of a task on a unit. change: the fields that should differ"""
    t = copy.deepcopy(task)
    t.id = max([k.id for k in u.bird.tasks] or [-1]) + 1
    for k, v in change.items():
        assert hasattr(t, k), k
        setattr(t, k, v)
    u.bird.tasks.append(t)
    return t


def switch(f, ids, bit, nations=None):
    """sets a switch of attribute 63. IGNORES_ARMOR: every hit counts in full (as the Leitis). STRIPS_ARMOR: every hit takes a point of armor away (as the Obuch)"""
    for _, u in units(f, ids, nations):
        u.type_50.break_off_combat |= bit


def bonus(f, commands, nations=None):
    """effects that a nation has from the start, the same thing as its civilization bonus. commands: (type, a, b, c, d), for instance (4, 38, -1, 109, 30.0) adds 30 to attribute 109 of unit 38"""
    shape = next(e for x in f.effects for e in x.effect_commands)
    done = set()
    for c in range(1, len(f.civs)) if nations is None else nations:
        tree = f.civs[c].tech_tree_id
        if tree in done:
            continue
        done.add(tree)
        for kind, a, b, k, d in commands:
            e = copy.deepcopy(shape)
            e.type, e.a, e.b, e.c, e.d = kind, a, b, k, float(d)
            f.effects[tree].effect_commands.append(e)


def after(f, tech, commands, nations=None):
    """effects that come by themselves, free of charge, as soon as a technology is there. Needed where the game itself sets a value at the start, which would undo a bonus(). commands as in bonus()"""
    shape = next(e for e in f.effects if e.effect_commands)
    e = copy.deepcopy(shape)
    e.name = f'After {tech}'
    e.effect_commands = []
    for kind, a, b, k, d in commands:
        q = copy.deepcopy(shape.effect_commands[0])
        q.type, q.a, q.b, q.c, q.d = kind, a, b, k, float(d)
        e.effect_commands.append(q)
    f.effects.append(e)
    for c in (-1,) if nations is None else nations:
        t = copy.deepcopy(f.techs[407])  # a technology that nobody has to research
        t.name = f'After {tech}'
        t.civ = c
        t.effect_id = len(f.effects) - 1
        t.required_techs = (tech, -1, -1, -1, -1, -1)
        t.required_tech_count = 1
        f.techs.append(t)


def child(f, like, name, look=None, change=lambda u: None, help=''):
    """a unit nobody can train, with the values of the unit "like". Returns its number"""
    import sprites as S

    i = S.new_unit(
        f, like, name, -1, 0, look=look, help=help, change=lambda u: (setattr(u, 'enabled', 0), setattr(u, 'blood_unit_id', -1), change(u))
    )
    return i


def leaves(f, ids, other, nations=None):
    """other stands up where one of them falls. The place in the population is handed over"""
    for _, u in units(f, ids, nations):
        u.blood_unit_id = other
        for s in u.resource_storages:
            if s.type in (4, 11):
                s.flag = 32


def becomes(f, ids, other, below=None, above=None, nations=None):
    """turns into the unit "other" as soon as its health is below or above a number"""
    assert (below is None) != (above is None), 'below or above'
    t = tasks(f, 1974, 158)[0]
    for _, u in units(f, ids, nations):
        give(u, t, work_value_1=float(other), work_value_2=float(-below if above is None else above))


def heals(f, ids, per_minute, nations=None):
    bonus(f, [(4, i, -1, HEALING, per_minute) for i in ids], nations)


def plunder(f, ids, amount=5, resource=GOLD, nations=None):
    """something for every enemy defeated, of every kind"""
    for t in tasks(f, 2703, 154):
        for _, u in units(f, ids, nations):
            give(u, t, work_value_1=float(amount), resource_out=resource)
    bonus(f, [(1, 551, 0, -1, 1.0)], nations)  # the switch the Varangian Guard has for it


def on_hit(f, ids, attribute, change, seconds, share=False, nations=None):
    """whoever they hit has the attribute changed for a while. share=True: change is a part of the value, -0.4 takes 40 percent away; otherwise it is added. Works for melee units and for shooters"""
    t = tasks(f, 1959 if share else 1920, 157)[0]
    for c, u in units(f, ids, nations):
        give(u, t, search_wait_time=float(attribute), work_value_1=float(change), work_value_2=float(seconds))
        u.type_50.break_off_combat |= ON_HIT


def slow(f, ids, percent=15, seconds=10, nations=None):
    """whoever they hit walks slower for a while"""
    on_hit(f, ids, SPEED, -percent / 100, seconds, True, nations)


def poison(f, ids, per_minute=180, seconds=5, nations=None):
    """whoever they hit loses health for a while"""
    on_hit(f, ids, HEALING, -per_minute, seconds, False, nations)


def aura(f, ids, targets, attribute, factor=None, plus=None, tiles=10, enemies=False, nations=None):
    """units of these kinds within so many tiles have the attribute times factor, or so much more of it (plus). enemies=True: it works on enemies instead, for instance factor 0.8 on their speed.
    Of two auras for the same kind and attribute only one counts, so an old one is replaced. The game draws the circle around the carrier by itself"""
    assert (factor is None) != (plus is None), 'factor or plus'
    t = tasks(f, 1790, 155)[0] if plus is None else tasks(f, 1966, 155)[1]
    for _, u in units(f, ids, nations):
        u.bird.tasks[:] = [x for x in u.bird.tasks if not (x.action_type == 155 and x.unit_id in targets and x.search_wait_time == attribute)]
        for k in targets:
            give(
                u,
                t,
                class_id=-1,
                unit_id=k,
                search_wait_time=float(attribute),
                work_value_1=float(factor if plus is None else plus),
                work_range=float(tiles),
                target_diplomacy=2 if enemies else 1,
            )
        u.type_50.break_off_combat |= AURA


def medic(f, ids, nations=None):
    """heals wounded friends as the Monk does, 2 health a second at a work rate of 1 (twice that for Byzantines)"""
    t = tasks(f, 125, 105)[0]
    for _, u in units(f, ids, nations):
        give(u, t)


# classes: archers, infantry, riders, monks, Conquistadors, Petards, mounted archers, monks with a relic, Hand Cannoneers, scouts, kings. Siege (13) can be repaired anyway
SOLDIERS = (0, 6, 12, 18, 23, 35, 36, 43, 44, 47, 59)


def mends(f, per_second=2.0, classes=SOLDIERS, workers=(156, 222), nations=None):
    """workers make wounded soldiers whole again, with the hammer, as they do with buildings. It is the healing of the Warrior Priest (1811), put before their own repair task: the repair task itself does nothing for soldiers.
    The game lets everybody heal from 4 tiles away (technology 407). A hammer has to come close, so that is set back here, and for the monks of these nations too
    """
    t = tasks(f, 1811, 105)[0]
    for _, u in units(f, workers, nations):
        L = u.bird.tasks
        hammer = next(k.proceeding_graphic_id for k in L if k.action_type == 106)
        new = []
        for c in classes:
            k = copy.deepcopy(t)
            k.class_id = c
            k.work_value_1 = per_second / u.bird.work_rate
            k.proceeding_graphic_id = hammer
            k.auto_search_targets = 1
            k.search_wait_time = 3.0
            new.append(k)
        L[:0] = new
        for i, k in enumerate(L):
            k.id = i
    after(f, 407, [(1, 90, 0, -1, 0.3)], nations)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    from genieutils.datfile import DatFile

    f = DatFile.parse(sys.argv[1])
    for i in map(int, sys.argv[2:]):
        u = next((c.units[i] for c in f.civs[1:] if i < len(c.units) and c.units[i]), None)
        if not u:
            print(i, 'does not exist')
            continue
        print(
            f'{i} {u.name}: health {u.hit_points}, speed {u.speed:.2f}, class {u.class_}'
            + (f', leaves unit {u.blood_unit_id}' if u.blood_unit_id >= 0 else '')
            + (f', shoots {u.type_50.projectile_unit_id}' if u.type_50 and u.type_50.projectile_unit_id >= 0 else '')
        )
        for t in (u.bird.tasks if u.bird else []):
            print(
                '   ',
                t.action_type,
                KIND.get(t.action_type, ''),
                {
                    k: round(v, 3) if isinstance(v, float) else v
                    for k in t.__dataclass_fields__
                    if (v := getattr(t, k)) not in (-1, 0, None) and k not in ('task_type', 'id', 'action_type')
                },
            )
