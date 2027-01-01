"""Answers questions about the game's data file, in a second instead of a script of your own:

    python3 lookup.py <empires2_x2_p1.dat> find archer          first time with the file. It is remembered, later just: python3 lookup.py find archer
    python3 lookup.py unit 74 4 [all]                           values, prices, tasks and pictures of units. all: every single field
    python3 lookup.py task 155                                  every unit that has such a task (155 aura, 157 on a hit, 105 heals ...), with the numbers. Alone: the kinds of tasks
    python3 lookup.py tech 101 loom                             technologies: price, place, what they need and what they do
    python3 lookup.py effect 254                                what an effect does, in words
    python3 lookup.py uses 74                                   everything that points at a unit: technologies, other units, places where it is trained or made
    python3 lookup.py picture 993 u_inf_militia                 pictures: file, frames, sides, seconds, parts, sound
    python3 lookup.py ground grass                              kinds of ground with their files, and who may walk there
    python3 lookup.py table units.csv                           every unit that can be trained, for each nation, with health and prices
    python3 lookup.py nations                                   the numbers of the nations

find takes several words and looks through units, technologies, pictures and ground. Names are the short internal ones of the game (KNGHT). English ones are added where they are known.
Needs: pip install genieutils-py. In a script: from lookup import read; f = read('empires2_x2_p1.dat') reads twice as fast as DatFile.parse.
"""

import collections, csv, dataclasses, gc, hashlib, json, os, pickle, re, signal, stat, sys, tempfile

H = os.path.dirname(os.path.abspath(__file__))


def own_folder(name):
    """A folder for what these scripts keep, which only this user can write to: ~/.cache/<name>, or a folder of this user's own in the temp folder.
    Not the temp folder itself: on a computer with several users somebody else could put a file of theirs there under the name that is looked for."""
    me = os.getuid() if hasattr(os, 'getuid') else None
    temp = os.path.join(tempfile.gettempdir(), f'aoe2_{me}')
    for base in (os.path.join(os.path.expanduser('~'), '.cache'), temp):
        d = os.path.join(base, name)
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            for x in [d, temp] if base == temp else [d]:
                s = os.lstat(x)
                if not stat.S_ISDIR(s.st_mode) or (me is not None and s.st_uid != me):
                    raise OSError(x + ' is not a folder of this user')
                if s.st_mode & 0o022:
                    os.chmod(x, 0o700)
            return d
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=f'aoe2_{name}_')


STORE = own_folder('aoe2_dat')  # what is read from it is trusted like a program, so nobody else may be able to write there


def read(path):
    """the whole data file. Without Python's search for unused memory it takes half the time"""
    from genieutils.datfile import DatFile

    on = gc.isenabled()
    gc.disable()
    try:
        return DatFile.parse(path)
    finally:
        gc.freeze()
        if on:
            gc.enable()


def keep(p, x):
    """writes x into the store. The six newest files stay there"""
    os.makedirs(STORE, exist_ok=True)
    with open(p + '.new', 'wb') as f:
        pickle.dump(x, f, 5)
    os.replace(p + '.new', p)
    L = sorted((os.path.join(STORE, f) for f in os.listdir(STORE) if f.endswith('.pickle')), key=os.path.getmtime)
    for q in L[:-6]:
        os.remove(q)


def small(path):
    """what questions need, kept in a small file: one copy of every unit, and only the nations whose copy differs"""
    raw = open(path, 'rb').read()
    p = os.path.join(STORE, hashlib.md5(raw).hexdigest()[:16] + '.1.pickle')
    gc.disable()
    if os.path.exists(p):
        return pickle.load(open(p, 'rb'))
    f = read(path)
    units, other = {}, {}
    for i in range(max(len(c.units) for c in f.civs[1:])):
        L = [(ci, c.units[i]) for ci, c in enumerate(f.civs) if ci and i < len(c.units) and c.units[i]]
        if L:
            units[i] = L[0][1]
            d = {ci: u for ci, u in L if u != units[i]}
            if d or len(L) < len(f.civs) - 1:
                other[i] = (d, len(L))
    s = dict(units=units, other=other, gaia=f.civs[0].units, techs=f.techs, effects=f.effects, graphics=f.graphics)
    s |= dict(terrains=f.terrain_block.terrains, tables=f.terrain_restrictions, nations=[(c.name, c.tech_tree_id, c.team_bonus_id) for c in f.civs])
    keep(p, s)
    return s


def constants():
    for p in ('ref/constants.xs', '../starter/ref/constants.xs'):
        if os.path.exists(os.path.join(H, p)):
            return re.findall(r'extern const int (c\w+) = (-?\d+);', open(os.path.join(H, p), encoding='utf-8').read())
    return []


CONST = constants()
words = lambda n: re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', n).lower()


def group(start, n=0, end=''):
    d = {}
    for k, v in CONST:
        if k.startswith('c' + start) and k.endswith(end):
            d.setdefault(int(v) - n, words(k[1 + len(start) : len(k) - len(end)]))
    return d


RES = group('Attribute')
KIND = group('TaskType')
DAMAGE = group('DamageClass') | {3: 'pierce', 4: 'melee', 31: 'against Leitis', 33: 'organ gun'}
CLASS = {k: v for k, v in group('', 900, 'Class').items() if 0 <= k < 100}
if CONST:  # the attributes of units stand between these two in the game's own list
    names = [k for k, _ in CONST]
    a, b = names.index('cHitpoints'), names.index('cGatherFlag') + 1
    ATTR = {int(v): words(k[1:]) for k, v in CONST[a:b]}
    a, b = names.index('cAttrSetTime'), names.index('cAttrAddGoldCost') + 1
    TECHATTR = {int(v): words(k[5:]) for k, v in CONST[a:b]}
else:
    ATTR, TECHATTR = {}, {}
num = lambda x: f'{x:.4g}' if isinstance(x, float) else str(x)
HIDE = {'', 'sound', 'padding'}


def english():
    """number -> English name, from what is at hand: our own list of units, and the names in AoE2ScenarioParser"""
    u, t = {}, {}
    for p in ('ref/combat.json', '../ref/combat.json'):
        if os.path.exists(os.path.join(H, p)):
            u = {int(k): v['name'] for k, v in json.load(open(os.path.join(H, p))).items() if 'name' in v}
    try:
        from AoE2ScenarioParser.datasets.buildings import BuildingInfo
        from AoE2ScenarioParser.datasets.heroes import HeroInfo
        from AoE2ScenarioParser.datasets.other import OtherInfo
        from AoE2ScenarioParser.datasets.techs import TechInfo
        from AoE2ScenarioParser.datasets.units import UnitInfo

        for info, d in ((UnitInfo, u), (BuildingInfo, u), (HeroInfo, u), (OtherInfo, u), (TechInfo, t)):
            for x in info:
                d.setdefault(x.ID, x.name.replace('_', ' ').capitalize())
    except ImportError:
        pass
    return u, t


def flat(o, path=''):
    """every number of a thing with its place"""
    if hasattr(o, '__dataclass_fields__'):
        for k in o.__dataclass_fields__:
            yield from flat(getattr(o, k), path + '.' + k)
    elif isinstance(o, (list, tuple)):
        for i, x in enumerate(o):
            yield from flat(x, f'{path}[{i}]')
    else:
        yield path[1:], o


def main(args):
    last = os.path.join(STORE, 'last.txt')
    path = args.pop(0) if args and args[0].lower().endswith('.dat') else os.environ.get('AOE2_DAT')
    if not path and os.path.exists(last):
        path = open(last).read()
    if not args:
        sys.exit(__doc__)
    if not path or not os.path.exists(path):
        sys.exit("Which data file? Give the game's empires2_x2_p1.dat first, for example: python3 lookup.py ~/empires2_x2_p1.dat find archer")
    s = small(path)
    open(last, 'w').write(os.path.abspath(path))
    U, T, E, G = s['units'], s['techs'], s['effects'], s['graphics']
    EU, ET = english()
    un = lambda i: '-' if i < 0 else f'{i} {EU.get(i) or getattr(U.get(i), "name", "?")}'
    tn = lambda i: f'{i} {(ET.get(i) or T[i].name) if 0 <= i < len(T) else "?"}'
    cls = lambda i: f'class {i} {CLASS.get(i, "")}'.strip()
    what, rest = args[0], args[1:]
    full = 'all' in rest
    rest = [x for x in rest if x != 'all']

    def pic(i):
        if i < 0:
            return '-'
        g = G[i] if i < len(G) else None
        return (
            f'{i} (empty)' if not g else f'{i} {g.file_name or g.name}' + (f' {g.frame_count}x{g.angle_count}' if g.file_name else ' (made of parts)')
        )

    def pick(things, name):
        """numbers, or words that stand in the name"""
        for x in rest:
            if re.fullmatch(r'-?\d+', x):
                yield int(x)
            else:
                L = sorted((i for i in things if x.lower() in name(i).lower()), key=lambda i: len(name(i)))
                L = [i for i in L if name(i).lower().split(' ', 1)[-1] == x.lower()] or L  # the very name, if there is one
                if len(L) > 6:
                    print(f'{len(L)} have "{x}" in their name, the first six:')
                yield from L[:6]

    def price(costs):
        return ', '.join(f'{c.amount} {RES.get(c.type, c.type)}' for c in costs if c.type >= 0 and c.flag) or 'nothing'

    def command(c):
        k, a, b, m, d = c.type, c.a, c.b, c.c, c.d
        who = 'team: ' if 10 <= k < 20 else 'enemies: ' if 20 <= k < 30 else 'neutral: ' if 30 <= k < 40 else 'nature: ' if 40 <= k < 50 else ''
        k = k % 10 if k < 100 else k
        if k in (0, 4, 5):
            v = num(d)
            if m in (8, 9):
                x = int(abs(d))
                v = f'{"-" if d < 0 else ""}{x % 256} against {x // 256} {DAMAGE.get(x // 256, "")}'.rstrip() + (' percent' if k == 5 else '')
            of = un(a) if a >= 0 else cls(b)
            return f'{who}{of}: {ATTR.get(m, m)} {"=" if k == 0 else "+" if k == 4 else "x"} {v}'
        if k in (1, 6):
            return f'{who}{RES.get(a, "resource")} ({a}) {"x" if k == 6 else "+" if b else "="} {num(d)}'
        if k == 2:
            return f'{who}{un(a)}: {"can be made" if b else "cannot be made"}'
        if k == 3:
            return f'{who}{un(a)} becomes {un(b)}'
        if k == 7:
            return f'{who}{m} of {un(a)} come out of {un(b)}'
        if k == 8:
            return f'{who}technology {tn(a)}: {TECHATTR.get(b, b)} {num(d)}'
        if k == 101:
            return f'technology {tn(a)}: {RES.get(b, b)} {"+" if m else "="} {num(d)}'
        if k == 102:
            return f'technology {tn(int(d))} is taken away'
        if k == 103:
            return f'technology {tn(a)}: seconds {"+" if m else "="} {num(d)}'
        return f'type {c.type}: {a} {b} {m} {num(d)}'

    def target(t):
        return un(t.unit_id) if t.unit_id >= 0 else cls(t.class_id) if t.class_id >= 0 else 'anybody'

    def task(t):
        L = [f'{t.action_type} {KIND.get(t.action_type, "")}'.strip(), 'on ' + target(t)]
        for k in ('work_value_1', 'work_value_2', 'work_range', 'search_wait_time', 'combat_level_flag', 'work_flag_2', 'carry_check'):
            v = getattr(t, k)
            if v not in (0, -1):
                L.append(f'{k} {num(v)}')
        for k in ('resource_in', 'resource_multiplier', 'resource_out', 'unused_resource'):
            v = getattr(t, k)
            if v >= 0:
                L.append(f'{k} {v} {RES.get(v, "")}'.strip())
        if t.terrain_id >= 0:
            L.append(f'ground {t.terrain_id}')
        L.append(f'target_diplomacy {t.target_diplomacy}')
        for k in ('moving', 'proceeding', 'working', 'carrying'):
            v = getattr(t, k + '_graphic_id')
            if v >= 0:
                L.append(f'{k} {pic(v)}')
        return ', '.join(L)

    if what == 'find':
        W = [w.lower() for w in rest]
        hit = lambda *t: all(any(w in str(x).lower() for x in t) for w in W)
        both = lambda a, b: a if not b or b.lower() in a.lower() else f'{a} ({b})'
        short = lambda L: sorted(L, key=len)  # the plainest name first
        n = 0
        for title, most, L in (
            ('units', 25, short(both(un(i), u.name) for i, u in U.items() if hit(u.name, EU.get(i, '')))),
            ('technologies', 20, short(both(tn(i), t.name) for i, t in enumerate(T) if hit(t.name, ET.get(i, '')))),
            ('pictures', 10, [f'{i} {g.file_name or g.name}' for i, g in enumerate(G) if g and hit(g.name, g.file_name)]),
            ('ground', 15, [both(f'{i} {t.name}', t.name_2) for i, t in enumerate(s['terrains']) if hit(t.name, t.name_2)]),
        ):
            if L:
                n += len(L)
                print(
                    f'{title}: '
                    + '; '.join(L[: 999 if full else most])
                    + (f'; and {len(L) - most} more, add all' if len(L) > most and not full else '')
                )
        if not n:
            print('nothing has all these words in its name. Try fewer or shorter ones, the internal names are short: KNGHT, HCANR')
    elif what == 'unit':
        plain = U.get(74)  # the Militia: what every soldier has is said in a few words
        usual = [dataclasses.replace(t, id=0) for t in plain.bird.tasks] if plain else []
        for i in pick(U, un):
            u = U.get(i) or (s['gaia'][i] if i < len(s['gaia']) else None)
            if not u:
                print(i, 'does not exist')
                continue
            if full:
                print(un(i) + '\n' + '\n'.join(f'  {k} = {num(v) if isinstance(v, float) else v!r}' for k, v in flat(u)))
                continue
            c, w, b = u.creatable, u.type_50, u.bird
            print(f'\n{un(i)} ({u.name}), {cls(u.class_)}, type {u.type}' + ('' if i in U else ', only nature has it'))
            L = [f'health {u.hit_points}', f'speed {num(u.speed)}' if u.speed else '', f'sight {num(u.line_of_sight)}']
            L += [
                f'size {num(u.collision_size_x)} {num(u.collision_size_y)} {num(u.collision_size_z)}',
                f'outline {num(u.outline_size_x)} {num(u.outline_size_z)}',
            ]
            L += [
                f'holds {u.garrison_capacity}' if u.garrison_capacity else '',
                f'enabled {u.enabled}',
                f'icon {u.icon_id}',
                f'name text {u.language_dll_name}',
            ]
            L += [f'leaves {un(u.dead_unit_id)}' if u.dead_unit_id >= 0 else '', f'then {un(u.blood_unit_id)}' if u.blood_unit_id >= 0 else '']
            print('  ' + ', '.join(x for x in L if x))
            if w:

                def k(q):
                    none = ', '.join(f'{DAMAGE.get(x.class_, "class")} ({x.class_})' for x in q if not x.amount)
                    return ', '.join(
                        [f'{x.amount} {DAMAGE.get(x.class_, "class")} ({x.class_})' for x in q if x.amount] + ([f'0 for {none}'] if none else [])
                    )

                print('  attack: ' + (k(w.attacks) or 'none') + '\n  armor: ' + (k(w.armours) or 'none'))
                L = [f'every {num(w.reload_time)} s', f'after {w.frame_delay} pictures', f'range {num(w.min_range)} to {num(w.max_range)}']
                L += [
                    f'hits {w.accuracy_percent} %' if w.max_range > 1 else '',
                    f'blast {num(w.blast_width)} tiles, level {w.blast_attack_level}' if w.blast_width else '',
                ]
                L += [f'shot {un(w.projectile_unit_id)}' if w.projectile_unit_id >= 0 else '']
                L += [f'attack_graphic_2 {pic(w.attack_graphic_2)}' if w.attack_graphic_2 >= 0 else '']
                print('  fights: ' + ', '.join(x for x in L if x))
            if c:
                at = '; '.join(
                    f'{un(t.unit_id)}, place {t.button_id}, {t.train_time} s, key {t.hot_key_id}' for t in c.train_locations if t.unit_id >= 0
                )
                print(f'  price: {price(c.resource_costs)}. Made at: {at or "nowhere"}')
                was = dict(flat(plain.creatable)) if plain else {}
                skip = (
                    'train_locations',
                    'resource_costs',
                    'displayed_',
                    'hero_glow',
                    'spawning_graphic',
                    'upgrade_graphic',
                    'flank_attack',
                    'projectile_spawning',
                )
                L = [(k, v) for k, v in flat(c) if not k.startswith(skip) and v != was.get(k)]
                if L:
                    print(
                        '  other than the Militia: ' + ', '.join(f'{k} {pic(v) if "graphic" in k and isinstance(v, int) else num(v)}' for k, v in L)
                    )
            if u.projectile:
                print('  as a shot: ' + ', '.join(f'{k} {num(v)}' for k, v in flat(u.projectile)))
            if any(r.type >= 0 for r in u.resource_storages) and not (plain and u.resource_storages == plain.resource_storages):
                print(
                    '  carries: '
                    + ', '.join(f'{num(r.amount)} {RES.get(r.type, r.type)} (flag {r.flag})' for r in u.resource_storages if r.type >= 0)
                )
            P = [('standing', u.standing_graphic[0]), ('dying', u.dying_graphic)]
            P += [('walking', u.dead_fish.walking_graphic), ('running', u.dead_fish.running_graphic)] if u.dead_fish else []
            P += [('attack', w.attack_graphic)] if w else []
            print('  pictures: ' + ', '.join(f'{k} {pic(v)}' for k, v in P if v >= 0))
            if u.dead_fish and u.dead_fish.tracking_unit >= 0:
                print(
                    f'  trail: {un(u.dead_fish.tracking_unit)}, mode {u.dead_fish.tracking_unit_mode}, every {num(u.dead_fish.tracking_unit_density)} tiles'
                )
            D = collections.defaultdict(list)
            n = 0
            for t in b.tasks if b else []:
                if i != 74 and dataclasses.replace(t, id=0) in usual:
                    n += 1
                else:
                    D[task(dataclasses.replace(t, unit_id=-1, class_id=-1)).replace(', on anybody', ' on {}', 1)].append(target(t))
            for k, L in D.items():
                print('  task ' + k.replace('{}', ', '.join(dict.fromkeys(L)), 1))
            if n:
                print(f'  and {n} tasks that the Militia has as well: fighting, guarding, going into buildings and ships')
            d, n = s['other'].get(i, ({}, len(s['nations']) - 1))
            D = collections.defaultdict(list)
            base = dict(flat(u))
            for ci, v in d.items():
                x = dict(flat(v))
                D[
                    ', '.join(f'{k} {num(base.get(k))} -> {num(x.get(k))}' for k in sorted(set(base) | set(x)) if base.get(k) != x.get(k))[:400]
                ].append(s['nations'][ci][0])
            print(f'  {n} nations have it' + ('' if D else ', all the same copy'))
            for k, L in D.items():
                print(f'  other in {", ".join(L[:8])}{" ..." if len(L) > 8 else ""}: {k}')
    elif what == 'task':
        N = [int(x) for x in rest if x.isdigit()] + [k for k, v in KIND.items() for x in rest if not x.isdigit() and x.lower() in v]
        if not N:
            n = collections.Counter(t.action_type for u in U.values() if u.bird for t in u.bird.tasks)
            print('; '.join(f'{k} {KIND.get(k, "?")} ({v} times)' for k, v in sorted(n.items())))
        for k in N:
            D = collections.defaultdict(list)
            for i, u in U.items():
                E2 = collections.defaultdict(list)
                for t in u.bird.tasks if u.bird else []:
                    if t.action_type == k:
                        E2[task(dataclasses.replace(t, unit_id=-1, class_id=-1)).replace(', on anybody', ' on {}', 1)].append(target(t))
                for x, L in E2.items():
                    L = list(dict.fromkeys(L))
                    D[x.replace('{}', ', '.join(L[:8]) + (f' and {len(L) - 8} more' if len(L) > 8 else ''), 1)].append(un(i))
            for j, (x, L) in enumerate(D.items()):
                if j < 40 or full:
                    print(f'{", ".join(L[:6])}{f" and {len(L) - 6} more" if len(L) > 6 else ""}: {x}')
            if len(D) > 40 and not full:
                print(len(D) - 40, 'more kinds, add all')
    elif what in ('tech', 'effect'):
        for i in pick(range(len(T if what == 'tech' else E)), tn if what == 'tech' else lambda i: E[i].name):
            e = i
            if what == 'tech':
                t = T[i]
                at = '; '.join(f'{un(x.location_id)}, place {x.button_id}, {x.research_time} s' for x in t.research_locations if x.location_id >= 0)
                need = ', '.join(tn(x) for x in t.required_techs if x >= 0)
                print(f'\ntechnology {tn(i)} ({t.name}): {price(t.resource_costs)}. At: {at or "nowhere, comes by itself"}')
                print(
                    f'  needs {t.required_tech_count} of: {need or "nothing"}'
                    + (f'. Only {s["nations"][t.civ][0]}' if 0 <= t.civ < len(s['nations']) else '')
                )
                L = [tn(j) for j, x in enumerate(T) if i in x.required_techs]
                if L:
                    print(f'  needed by {len(L)}: ' + ', '.join(L[:12]) + (' ...' if len(L) > 12 else ''))
                e = t.effect_id
            if 0 <= e < len(E):
                L = [command(c) for c in E[e].effect_commands]
                print(f'  effect {e} ({E[e].name}), {len(L)} commands' + (': ' if L else ''))
                print(
                    '\n'.join('    ' + x for x in L[: 999 if full else 40])
                    + (f'\n    and {len(L) - 40} more, add all' if len(L) > 40 and not full else '')
                )
    elif what == 'uses':
        by = collections.defaultdict(list)
        for i, t in enumerate(T):
            by[t.effect_id].append('technology ' + tn(i))
        for ci, (n, tree, team) in enumerate(s['nations']):
            by[tree].append(f'the technology tree of {n}')
            by[team].append(f'the team bonus of {n}')
        for i in pick(U, un):
            print('\n' + un(i))
            c0 = U[i].class_
            for e, x in enumerate(E):
                L = [
                    command(c)
                    for c in x.effect_commands
                    if (c.type % 10 in (0, 4, 5) or c.type % 10 in (2, 3, 7)) and c.type < 100 and i in (c.a, c.b if c.type % 10 in (3, 7) else i - 1)
                ]
                if L:
                    print(
                        f'  {", ".join(by[e][:3]) or f"effect {e} {x.name}"}: ' + '; '.join(L[:6]) + (f' and {len(L) - 6} more' if len(L) > 6 else '')
                    )
            L = [
                by[e][0] if by[e] else x.name
                for e, x in enumerate(E)
                if any(c.type % 10 in (0, 4, 5) and c.type < 100 and c.a < 0 and c.b == c0 for c in x.effect_commands)
            ]
            print(f'  through its {cls(c0)}: ' + ', '.join(L[:30]) + (f' and {len(L) - 30} more' if len(L) > 30 else ''))
            for j, u in U.items():
                w = [k for k, v in flat(u) if v == i and (k.endswith('unit_id') or k.endswith('_unit') or 'annex' in k and k.endswith('id'))]
                if w:
                    print(f'  unit {un(j)}: ' + ', '.join(w[:5]))
            L = [tn(j) for j, t in enumerate(T) if any(x.location_id == i for x in t.research_locations)]
            if L:
                print('  is researched there: ' + ', '.join(L))
    elif what == 'picture':
        for i in pick(range(len(G)), lambda i: f'{G[i].name} {G[i].file_name}' if G[i] else ''):
            g = G[i] if 0 <= i < len(G) else None
            if not g:
                print(i, 'is empty')
                continue
            L = [
                f'{g.frame_count} pictures x {g.angle_count} sides, {num(g.frame_duration)} s each',
                f'sequence_type {g.sequence_type}',
                f'layer {g.layer}',
            ]
            L += [f'mirroring_mode {g.mirroring_mode}' if g.mirroring_mode else '', f'waits {num(g.replay_delay)} s' if g.replay_delay else '']
            L += [
                f'speed_multiplier {num(g.speed_multiplier)}' if g.speed_multiplier else '',
                f'sound {g.sound_id} event {g.wwise_sound_id}' if g.sound_id >= 0 or g.wwise_sound_id else '',
            ]
            L += [f'particles {g.particle_effect_name}' if g.particle_effect_name else '']
            print(f'{i} {g.name}: file {g.file_name or "none"}, ' + ', '.join(x for x in L if x))
            for d in g.deltas:
                print(f'  part {pic(d.graphic_id)} at {d.offset_x} {d.offset_y}' + (f', side {d.display_angle}' if d.display_angle >= 0 else ''))
            L = [un(j) for j, u in U.items() if any(v == i and 'graphic' in k and 'displacement' not in k for k, v in flat(u))]
            if L:
                print('  used by ' + ', '.join(L[:10]) + (f' and {len(L) - 10} more' if len(L) > 10 else ''))
    elif what == 'ground':
        for i in pick(range(len(s['terrains'])), lambda i: f'{s["terrains"][i].name} {s["terrains"][i].name_2}'):
            t = s['terrains'][i]
            walk = [
                k for k, r in enumerate(s['tables']) if i < len(r.passable_buildable_dmg_multiplier) and r.passable_buildable_dmg_multiplier[i] > 0
            ]
            print(
                f'{i} {t.name}: file {t.name_2}, '
                + ', '.join(
                    f'{k} {num(v)}' for k, v in flat(t) if k in ('blend_priority', 'blend_type', 'terrain_to_draw', 'minimap_1', 'enabled', 'phantom')
                )
            )
            print(f'  open for the terrain tables {walk} (terrain_restriction of a unit)')
    elif what == 'nations':
        print('; '.join(f'{i} {n}' for i, (n, _, _) in enumerate(s['nations'])))
    elif what == 'table':
        f, n = read(path), 0
        with open(rest[0] if rest else 'units.csv', 'w', newline='', encoding='utf-8') as h:
            w = csv.writer(h)
            w.writerow('nation nation_name unit name english health speed made_at food wood stone gold'.split())
            for ci, c in enumerate(f.civs[1:], 1):
                for u in c.units:
                    at = [t.unit_id for t in u.creatable.train_locations if t.unit_id > 0] if u and u.creatable else []
                    if at:
                        cost = {r.type: r.amount for r in u.creatable.resource_costs if r.flag}
                        row = [ci, c.name, u.id, u.name, EU.get(u.id, ''), u.hit_points, round(u.speed or 0, 3), ' '.join(map(str, at))]
                        w.writerow(row + [cost.get(k, '') for k in range(4)])
                        n += 1
        print(
            n,
            'rows,',
            len(f.civs) - 1,
            'nations. Every nation holds a copy of nearly all units; its technology tree decides which ones it really gets',
        )
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main(sys.argv[1:])
