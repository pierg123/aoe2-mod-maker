# A small complete data mod, to copy from

A data mod changes units, prices, abilities and nations for normal matches. Everybody who plays needs it. All of it hangs on one file of the game, `empires2_x2_p1.dat`.

Contents: 1 what is needed, 2 the program that builds the mod, 3 abilities, 4 what else can be changed.

## 1. What is needed

- The person's own `empires2_x2_p1.dat` from `AoE2DE\resources\_common\dat`. It belongs to the game: ask for it, never look for it on the web, and never hand it on by itself. The finished mod contains a changed copy, as every data mod does.
- Python with the packages genieutils-py (https://pypi.org/project/genieutils-py/) and Pillow (https://pypi.org/project/pillow/). Their pages say how to get them.

Always start from the game's own file and never from the last build. After an update of the game build again, because an old data file can stop working.

## 2. The program that builds the mod

Save it as `build_data.py` in the folder of the mod, beside the data file. Reading the file takes a minute or two.

```python
import collections
import copy
import dataclasses
import gc
import json
import os
import shutil
import zipfile

from genieutils.datfile import DatFile
from PIL import Image, ImageDraw

gc.disable()  # the big file is read twice as fast without Python's search for unused memory

NAME, VERSION, AUTHOR = 'Sturdy Militia', '0.1.0', 'Your name'
FOOD, WOOD, STONE, GOLD = range(4)
LANGUAGES = 'br de en es fr hi it jp ko ms mx pl ru tr tw vi zh'.split()
KEYS = [16344, 16157, 16487, 16464, 16179, 16149, 16131, 16161, 16138, 16176, 16164, 16182, 16142, 16445, 416016]  # of the 15 places on a panel
TEXTS = {}  # number -> text. Numbers of your own begin at 420000


def everywhere(f, unit, what):
    """Every nation has a copy of its own of every unit: applies the change to all of them. Civ 0 owns nature"""
    for c in f.civs[1:]:
        if unit < len(c.units) and c.units[unit]:
            what(c.units[unit])


def new_unit(f, like, name, building, place, cost, help='', seconds=None, age=0, change=lambda u: None):
    """a unit the game does not have, with the looks and abilities of the unit "like". building: the number of the building that trains it, place: button 1 to 15 there.
    cost: at most two resources. age: 0 from the start, 1 Feudal, 2 Castle, 3 Imperial. change(u) sets everything else. Returns its number"""
    n = 420001 + 10 * len([t for t in TEXTS if t % 10 == 1])
    TEXTS[n], TEXTS[n + 1] = name, f'Create {name}'
    TEXTS[n + 2] = TEXTS[n + 1 + 20000] = f'Create <b>{name}<b> (<cost>)\n{help}\n<hp> <attack> <armor> <piercearmor> <range>'
    number = len(f.civs[0].units)
    source = next(c.units[like] for c in f.civs[1:] if like < len(c.units) and c.units[like])
    for c in f.civs:  # in all nations, civ 0 as well, so that the numbers stay the same everywhere
        assert len(c.units) == number, 'the nations have lists of different length'
        u = copy.deepcopy((c.units[like] if like < len(c.units) else None) or source)
        u.id = u.copy_id = u.base_id = number
        u.name = name[:20]
        u.language_dll_name, u.language_dll_creation, u.language_dll_help = n, n + 1, n + 2 + 79000
        u.enabled, u.disabled = int(age == 0), 0
        k = u.creatable
        train = copy.deepcopy(list(k.train_locations)[:1])
        train[0].unit_id, train[0].button_id = building, place
        train[0].train_time = seconds or train[0].train_time
        u.hot_key = train[0].hot_key_id = KEYS[place - 1]
        k.train_locations = type(k.train_locations)(train)
        room = [copy.deepcopy(r) for r in k.resource_costs if r.type == 4][:1]  # the place in the population
        pay = [copy.deepcopy(k.resource_costs[0]) for _ in range(2)]
        for r, (what, amount, on) in zip(pay, [(a, b, 1) for a, b in cost.items()] + [(-1, 0, 0)] * 2):
            r.type, r.amount, r.flag = what, amount, on
        k.resource_costs = type(k.resource_costs)(pay + room)
        change(u)
        c.units.append(u)
    if age:  # the step into the age switches it on
        effects = f.effects[f.techs[100 + age].effect_id].effect_commands
        e = copy.deepcopy(effects[0])
        e.type, e.a, e.b, e.c, e.d = 2, number, 1, -1, 0.0
        effects.append(e)
    return number


def change(f):
    """Everything this mod does. f is the game's data file"""

    def militia(u):  # 45 health, 55 food
        u.hit_points = 45
        for r in u.creatable.resource_costs:
            if r.type == FOOD and r.flag:
                r.amount = 55

    everywhere(f, 74, militia)
    new_unit(
        f,
        75,
        'Gate Guard',
        building=12,
        place=11,
        cost={FOOD: 60, GOLD: 30},
        help='Slow, hard to break.',
        change=lambda u: setattr(u, 'hit_points', 90),
    )


def numbers(o, path=''):
    """every number of a unit with its place, so that two units can be compared"""
    if dataclasses.is_dataclass(o):
        for k in dataclasses.fields(o):
            yield from numbers(getattr(o, k.name), path + '.' + k.name)
    elif isinstance(o, (list, tuple)):
        for i, x in enumerate(o):
            yield from numbers(x, f'{path}[{i}]')
    else:
        yield path[1:], o


old, new = DatFile.parse('empires2_x2_p1.dat'), DatFile.parse('empires2_x2_p1.dat')
change(new)
root = os.path.join('out', NAME)
shutil.rmtree(root, ignore_errors=True)
os.makedirs(root + '/resources/_common/dat')
new.save(root + '/resources/_common/dat/empires2_x2_p1.dat')
back = DatFile.parse(root + '/resources/_common/dat/empires2_x2_p1.dat')
assert back.to_bytes() == new.to_bytes(), 'the file does not read back the same'

# what has changed, in how many nations. Read this list: it must hold what was asked for and nothing else
changes = collections.Counter()
for a, b in zip(old.civs, back.civs):
    for i, (u, v) in enumerate(zip(a.units, b.units)):
        if u != v:
            x, y = dict(numbers(u)), dict(numbers(v))
            changes.update((i, v.name, k, x.get(k), y.get(k)) for k in {**x, **y} if x.get(k) != y.get(k))
for (i, name, k, x, y), n in sorted(changes.items(), key=str):
    print(f'unit {i} {name}: {k} {x} -> {y} in {n} nations')
for u in back.civs[1].units[len(old.civs[1].units) :]:
    print(f'new unit {u.id} {u.name}')

# the texts, the same ones for every language
if TEXTS:
    lines = '\n'.join(f'{n} "{t}"'.replace('\n', '\\n') for n, t in sorted(TEXTS.items())) + '\n'
    for language in LANGUAGES:
        d = f'{root}/resources/{language}/strings/key-value'
        os.makedirs(d)
        open(d + '/key-value-modded-strings-utf8.txt', 'w', encoding='utf-8').write(lines)

# the list of mods shows this. Microsoft asks for the notice wherever a mod is shared
notice = f'Age of Empires II: Definitive Edition © Microsoft Corporation. {NAME} was created under Microsoft\'s "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft. https://www.xbox.com/en-US/developers/rules'
picture = Image.new('RGB', (1600, 900), (70, 98, 48))
ImageDraw.Draw(picture).text((60, 60), NAME, fill='white', font_size=130)
picture.save(root + '/thumbnail.png')  # has to be a PNG
info = dict(Author=AUTHOR, CacheStatus=0, Description=f'{NAME} {VERSION}. {notice}', Title=NAME)
json.dump(info, open(root + '/info.json', 'w', encoding='utf-8'), indent=1)

# the zip needs an entry for every folder
with zipfile.ZipFile(root + '.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for d, folders, files in sorted(os.walk(root)):
        for x in sorted(folders):
            z.writestr(zipfile.ZipInfo(os.path.relpath(os.path.join(d, x), root).replace(os.sep, '/') + '/'), '')
        for x in sorted(files):
            z.write(os.path.join(d, x), os.path.relpath(os.path.join(d, x), root))
print(root + '.zip', os.path.getsize(root + '.zip'), 'bytes')
```

It makes a folder and a zip for `mods\local`, see testing-and-publishing.md. What to keep in mind:

- **Every nation has a copy of its own of every unit.** `everywhere()` reaches all of them. For one nation only change `f.civs[number].units[unit]`: 1 Britons, 2 Franks, 3 Goths and so on, in the order of the file (`f.civs[n].name`).
- **Upgrades are units of their own.** A change to the Knight (38) does not reach the Cavalier (283) and the Paladin (569). ref/units.json holds names, numbers and values.
- **The list of changes** has to hold what was asked for, in all nations, and nothing else.
- A tooltip is found under the number of the "Create ..." text plus 20000, the help under the number of its text plus 79000.
- What a nation can train is also written down in `resources/_common/dat/CivTechTrees/<NATION>.json`. Units with a new number appear in the match without it, but not on the screen with the technology tree.

## 3. Abilities

Most abilities in the game are tasks that hang on a unit. Copy one from a unit that has it, and the game knows what to do. Every ability below was seen in the real game (December 2026). Save this as `abilities.py` beside the first program, then write `import abilities as A` at its top and use it inside `change(f)`.

```python
"""Abilities without a script. Each one is copied from a unit of the game that has it already, so the game knows how to do it. All of them were seen in the real game, the numbers behind them were measured there (30 December 2026). Used inside change(f):

    import abilities as A
    A.plunder(f, [74, 75, 77], 5)                               5 gold for every enemy they defeat
    A.heals(f, [38], 30)                                        30 health a minute. A minus loses health, for things that fade away
    A.leaves(f, [74], 75)                                       when one falls, the other stands up in his place (as the Konnik's rider)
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
```

Two things go wrong most often: an aura or an ability that acts on a hit sleeps until its switch in attribute 63 is set (`type_50.break_off_combat`, the functions do it), and a new ability has to reach every form of a unit, for instance Militia, Man-at-Arms and Long Swordsman.

## 4. What else can be changed

| wish | where |
|---|---|
| speed, sight, armor, attack | `speed`, `line_of_sight`, `type_50.armours` and `type_50.attacks` (pairs of a class and an amount: 4 is melee, 3 is arrows) |
| range, time between two hits, what it shoots | `type_50.max_range`, `type_50.reload_time`, `type_50.projectile_unit_id` |
| the look of another unit | copy `standing_graphic`, `dying_graphic`, `dead_fish.walking_graphic`, `type_50.attack_graphic` and `icon_id` from it. Take all of them, or the old look flickers back |
| price and time of a technology | `f.techs[number].resource_costs`, `research_time` |
| what a nation gets for free | `bonus()` in the abilities above |
| whole nations, new pictures, panels, random maps | recipes.md part 4 and facts.md part 9 |
