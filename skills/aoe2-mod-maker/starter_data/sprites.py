"""Puts pictures made with art/make.py into the data mod. Used in change(f) of change.py, after python3 art/make.py <name>:

    import sprites as S
    S.unit(f, [74, 75, 77], 'captain')               these units look like art/out/captain, in all nations (or nations=[5])
    S.villagers(f, 'farmhand', 'farmwife')           all workers with all their jobs, after make.py farmhand_ and make.py farmwife_
    S.building(f, [70, 463, 464, 465], 'lodge')      houses of all ages. The picture has to cover as many tiles as the building
    S.wall(f, [117], 'rampart')                      a wall in all its states, with the gates that belong to it: 72 palisade, 117 stone, 155 fortified
    S.new_unit(f, 74, 'Stone Guardian', building=12, place=11, look='guardian', cost={0: 60, 3: 40}, help='Slow, hard to break.')
    S.projectile(f, [4, 24, 492], 'arrow')           what archers shoot, with its flight, trail, hit and sound. Also for towers and siege
    S.marks(f, 'scorch')                             what lies on the ground where a shot misses, instead of the game's arrows
    S.ground(f, [0, 9, 12], 'flagstones')            these types of ground show the new texture
    S.icon(f, [74], 'captain')                       the picture on the button. unit() and building() do it by themselves
    S.technology(f, 67, [5], look='captain', name='Star Metal', help='Infantry hits harder.')      picture and words of a technology, for these nations only

Icons need two more files of the game beside its data file: icons.json and materials.json from AoE2DE/widgetui. Without them the old icons stay.
build.py copies everything that was used into the mod."""

import copy, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, 'art', 'out')
FILES = {}  # place in the mod -> file to copy
ICONS = []  # [kind of button, name of the picture, functions that get its number]
TEXTS = {}  # number of the text -> text
DAY = dict(idle=2.1, death=1.15, decay=22.0)  # seconds for one round
ORDER = dict(
    idle=7, walk=3, attack=3, work=3, death=11, decay=11
)  # how the game plays it, a sum: 1 it moves, 2 it has sides, 4 it starts somewhere (so that a group is not in step), 8 once only


def thing(name):
    p = os.path.join(ART, name, 'thing.json')
    assert os.path.exists(p), f'{name} has not been made yet: cd art && python3 make.py {name}'
    return json.load(open(p))


def use(name, file):
    p = os.path.join(ART, name, file)
    assert os.path.exists(p), 'missing: ' + p
    FILES['resources/_common/drs/graphics/' + file] = p
    return file[:-4]


def graphic(f, name, file, frames, sides, seconds, order, like, layer=20, speed=0.0, player=1, mirror=6, sounds=False):
    """a new entry in the game's list of pictures, with the sounds of the entry it takes the place of"""
    old = f.graphics[like]
    g = copy.deepcopy(old)
    n = old.frame_count or 1
    g.id = len(f.graphics)
    g.name = name[:60]
    g.file_name = file
    g.particle_effect_name = ''
    g.slp = -1
    g.frame_count = frames
    g.angle_count = sides
    g.frame_duration = seconds / frames if frames > 1 else 0.0
    g.replay_delay = 0.0
    g.sequence_type = order
    g.mirroring_mode = mirror
    g.layer = layer
    g.speed_multiplier = speed
    g.old_color_flag = player
    g.transparent_selection = 1
    g.player_color = -1
    g.coordinates = (0, 0, 0, 0)
    g.deltas = []
    q = []
    if sounds and old.angle_sounds_used and old.angle_sounds:
        for a in (list(old.angle_sounds) * 16)[:16]:  # steps and blows move to the matching frame
            a = copy.deepcopy(a)
            q.append(a)
            for k in ('frame_num', 'frame_num_2', 'frame_num_3'):
                v = getattr(a, k)
                setattr(a, k, min(frames - 1, round(v * frames / n)) if v >= 0 else v)
    else:
        g.sound_id, g.wwise_sound_id = (g.sound_id, g.wwise_sound_id) if sounds else (-1, 0)
    g.angle_sounds = q
    g.angle_sounds_used = 1 if q else 0
    f.graphics.append(g)
    return g.id


def copies(f, ids, nations=None):
    """every nation has a copy of its own of every unit"""
    for c in range(1, len(f.civs)) if nations is None else nations:
        for i in ids:
            if i < len(f.civs[c].units) and f.civs[c].units[i]:
                yield c, f.civs[c].units[i]


def add(f, like, name, change=lambda u: None):
    """a new number behind all others, a copy of the unit "like", in all nations so that the numbers stay the same everywhere"""
    n = len(f.civs[0].units)
    src = next(c.units[like] for c in f.civs[1:] if like < len(c.units) and c.units[like])
    for c in f.civs:
        u = copy.deepcopy((c.units[like] if like < len(c.units) else None) or src)
        u.id = u.copy_id = u.base_id = n
        u.name = name[:20]
        change(u)
        assert len(c.units) == n, 'the nations have lists of different length'
        c.units.append(u)
    return n


def tune(x, lo, hi):
    return max(lo, min(hi, x))


def total(f, g):
    return f.graphics[g].frame_count * f.graphics[g].frame_duration if 0 <= g < len(f.graphics) and f.graphics[g] else 0.0


_made = {}


def unit(f, ids, look, nations=None, hit=0.54, icon_=True, quiet=False):
    """hit: at which part of the attack the blow lands or the arrow leaves, .54 for all attacks in art/anim.py. quiet: the attack itself makes no sound, for units whose shot brings its own"""
    t = thing(look)
    A = t['anims']
    assert t['kind'] == 'unit', look + ' is no unit'
    done = 0

    def pic(an, seconds, like, **k):
        key = (look, an, round(seconds, 2), like)
        if key not in _made:
            _made[key] = graphic(f, f'{look} ({an})', use(look, t['prefix'] + f'_{an}A_x1.sld'), A[an], 16, seconds, ORDER[an], like, **k)
        for z in ('x2',):  # the double size only if it has been drawn
            if os.path.exists(os.path.join(ART, look, t['prefix'] + f'_{an}A_{z}.sld')):
                use(look, t['prefix'] + f'_{an}A_{z}.sld')
        return _made[key]

    for c, u in copies(f, ids, nations):
        w, e, d = u.dead_fish, u.type_50, u.standing_graphic[0]
        assert u.creatable, f'{u.id} {u.name} is no unit that can be trained'
        idle = pic('idle', DAY['idle'], d)
        walk = pic(
            'walk',
            tune(t['stride'] / max(0.1, u.speed), 0.5, 1.45) if t.get('stride') else total(f, w.walking_graphic) or 0.85,
            w.walking_graphic,
            speed=1.0,
            sounds=True,
        )
        strike = -1
        if 'attack' in A and e.attack_graphic >= 0:
            old, n = e.attack_graphic, A['attack']
            sec = tune(total(f, old) or 1.0, 0.55, 2.0)
            if e.frame_delay > 0:
                sec = tune(e.frame_delay * f.graphics[old].frame_duration / hit, 0.55, 1.9)
                e.frame_delay = round(n * hit)  # archers and the like: the shot leaves after as much time as before
            strike = pic('attack', sec, old, sounds=not quiet)
            e.attack_graphic = strike
            e.attack_graphic_2 = -1
        u.standing_graphic = (idle, -1)
        w.walking_graphic = walk
        w.running_graphic = -1
        u.undead_graphic = -1
        u.damage_graphics = []
        u.creatable.idle_attack_graphic = idle if strike >= 0 else -1
        u.creatable.special_graphic = -1
        u.creatable.garrison_graphic = -1
        if 'death' in A:
            body = ('body', look)
            if body not in _made:
                g = pic('decay', DAY['decay'], f.civs[c].units[u.dead_unit_id].standing_graphic[0] if u.dead_unit_id >= 0 else d, layer=10)
                _made[body] = add(
                    f,
                    u.dead_unit_id if u.dead_unit_id >= 0 else 152,
                    'DEAD ' + look,
                    lambda x: (setattr(x, 'standing_graphic', (g, -1)), setattr(x, 'dying_graphic', -1), setattr(x, 'hide_in_editor', 1)),
                )
            u.dying_graphic = pic('death', DAY['death'], u.dying_graphic if u.dying_graphic >= 0 else d, sounds=True)
            u.dead_unit_id = _made[body]
        for k in u.bird.tasks:  # carrying, working and so on have pictures of their own
            for part, g in (
                ('moving_graphic_id', walk),
                ('carrying_graphic_id', walk),
                ('proceeding_graphic_id', strike if strike >= 0 else walk),
                ('working_graphic_id', strike if strike >= 0 else idle),
            ):
                if getattr(k, part) >= 0:
                    setattr(k, part, g)
        if t.get('muzzle') and e.projectile_unit_id >= 0:
            x, z = t['muzzle']
            e.graphic_displacement = type(e.graphic_displacement)(
                (0.0, max(0.05, x), z * 2.45)
            )  # the shot leaves where the bow or the muzzle is. Heights count in steps of a hill: 2.45 to a tile
        if t.get('high'):
            u.outline_size_z = tune(t['high'] * 2.15, 1.7, 4.2)
            u.outline_size_x = u.outline_size_y = tune(max(t['wide'], t['long'] * 0.62) * 0.52, 0.2, 0.62)  # the ring around a selected unit
        done += 1
    if icon_:
        icon(f, ids, look, nations)
    print(look, 'dresses', done, 'copies of the units', ids)
    return done


TOOL = dict(
    villager='none',
    builder='hammer',
    forager='none',
    hunter='sling',
    lumberjack='axe',
    miner_gold='pick',
    miner_stone='pick',
    farmer='hoe',
    shepherd='none',
    fisherman='none',
)
FIGHT = dict(
    hunter=('sling', 'attack'),
    lumberjack=('axe', 'work'),
    builder=('hammer', 'work'),
    farmer=('hoe', 'work'),
    miner_gold=('pick', 'work'),
    miner_stone=('pick', 'work'),
    shepherd=('none', 'work'),
)  # trees are felled with the lumberjack's picture for fighting
STROKE = dict(
    axe=(1.5, 0.74), hoe=(2.1, 0.46), hammer=(1.35, 0.70), pick=(1.7, 0.74), none=(2.4, 0.30)
)  # seconds for one stroke, and where in it the blow lands


def villagers(f, man, woman, nations=None):
    """all workers. man, woman: families of pictures, for instance 'farmhand' and 'farmwife', made with python3 art/make.py farmhand_ and farmwife_. The game has a unit for every job and several pictures for each"""
    import re

    rule = re.compile(r'u_vil_(female|male)_(%s)_(idle|walk|attack|death|decay|task|seed|carrywalk)' % '|'.join(TOOL))
    M = {}
    bodies = {}
    done = 0
    n0 = len(f.graphics)

    def new(g, speed=0.8):
        if not 0 <= g < n0 or not f.graphics[g]:
            return g
        m = rule.match(f.graphics[g].file_name or '')
        if not m:
            return g
        k = (g, round(speed, 2))
        if k in M:
            return M[k]
        sex, job, an = m.groups()
        fam = woman if sex == 'female' else man
        tool = 'hoe' if an == 'seed' else TOOL[job]
        what = an
        hit = None
        if an == 'carrywalk':
            tool, what = 'carry_' + dict(miner_gold='gold', miner_stone='stone', lumberjack='wood').get(job, 'food'), 'walk'
        elif an in ('death', 'decay'):
            tool = 'pick'
        elif an == 'attack':
            tool, what = FIGHT.get(job, ('pick', 'attack'))
        elif an in ('task', 'seed'):
            tool = 'none' if tool == 'sling' else tool
            what = 'work'
        elif an == 'idle':
            tool = 'none' if tool == 'sling' else tool
        look = f'{fam}_{tool}'
        t = thing(look)
        n = t['anims'][what]
        sec = DAY.get(what)
        if what == 'walk':
            sec = tune(t['stride'] / max(0.1, speed), 0.5, 1.45)
        if what == 'attack':
            sec = max(0.8, total(f, g))
        if what == 'work':
            sec, hit = STROKE[tool]
        i = graphic(
            f,
            f'{look} ({what})',
            use(look, t['prefix'] + f'_{what}A_x1.sld'),
            n,
            16,
            sec,
            ORDER[what],
            g,
            layer=10 if what == 'decay' else 20,
            speed=1.0 if what == 'walk' else 0.0,
            sounds=what in ('walk', 'work', 'attack', 'death'),
        )
        M[k] = i
        for a in f.graphics[i].angle_sounds if hit else []:
            a.frame_num = round(hit * n) % n
            a.frame_num_2 = a.frame_num_3 = -1
            a.sound_id_2 = a.sound_id_3 = -1
        return i

    for c in range(1, len(f.civs)) if nations is None else nations:
        for u in list(f.civs[c].units):
            if (
                not u
                or u.class_ != 4
                or u.type != 70
                or not (0 <= u.standing_graphic[0] < n0)
                or not rule.match(f.graphics[u.standing_graphic[0]].file_name or '')
            ):
                continue
            u.standing_graphic = (new(u.standing_graphic[0]), -1)
            u.dead_fish.walking_graphic = new(u.dead_fish.walking_graphic, u.speed)
            u.dead_fish.running_graphic = -1
            u.dying_graphic = new(u.dying_graphic)
            u.undead_graphic = -1
            e = u.type_50
            e.attack_graphic = new(e.attack_graphic)
            e.attack_graphic_2 = -1
            k = u.creatable
            k.special_graphic = -1
            k.garrison_graphic = -1
            if k.idle_attack_graphic >= 0:
                k.idle_attack_graphic = u.standing_graphic[0]
            for t in u.bird.tasks:
                for p in ('moving_graphic_id', 'proceeding_graphic_id', 'working_graphic_id', 'carrying_graphic_id'):
                    setattr(t, p, new(getattr(t, p), u.speed))
            d = u.dead_unit_id
            if d >= 0:
                if d not in bodies:
                    g = new(f.civs[c].units[d].standing_graphic[0])
                    bodies[d] = add(
                        f,
                        d,
                        'DEAD WORKER',
                        lambda x: (setattr(x, 'standing_graphic', (g, -1)), setattr(x, 'dying_graphic', -1), setattr(x, 'hide_in_editor', 1)),
                    )
                u.dead_unit_id = bodies[d]
            done += 1
    for i, fam in ((83, man), (293, woman)):
        icon(f, [i], fam + '_none', nations)
    print(man, 'and', woman, 'dress', done, 'copies of workers with', len(f.graphics) - n0, 'pictures')
    return done


def hide(f, ids, nations=None):
    """parts of a large building that has several pictures, such as the wings of a town center: draw the whole into one picture and hide the rest"""
    for c, u in copies(f, ids, nations):
        u.standing_graphic = (-1, -1)
        u.dying_graphic = -1
        u.damage_graphics = []
        if u.building:
            b = u.building
            b.construction_graphic_id = b.snow_graphic_id = b.destruction_graphic_id = b.destruction_rubble_graphic_id = -1


def bar_at(u, high):
    """outline_size_z that lets the health bar float so many pixels above the middle of a building. Measured in the game to one pixel over a mast, a wall, a house, a Donjon and a Town Center.
    A barracks (3 by 3 tiles, hill_mode 3) had its bar 34 pixels higher than that rule says. Nobody knows yet for which others this is true, so it is counted in for buildings of that size only
    """
    more = 34 if u.hill_mode == 3 and 1 < u.collision_size_x <= 1.5 else 0
    return round(tune((high - 2 - 24 * math.ceil(u.collision_size_x) - more) / 48, 0.3, 12.0), 2)


def building(f, ids, look, nations=None, icon_=True, bar=None):
    """the finished building. Building site, collapse and rubble stay the game's own, they fit every building of the same size. Flames on a damaged one stay as well.
    The health bar moves to just above the new picture. bar: how high instead, in pixels above the middle of the building"""
    t = thing(look)
    done = 0
    assert t['kind'] == 'building', look + ' is no building'
    for c, u in copies(f, ids, nations):
        assert u.class_ not in (27, 39), f'{u.id} {u.name} is a wall or a gate, take S.wall for it'
        if look not in _made:
            n = t['frames']
            _made[look] = graphic(
                f, look, use(look, t['prefix'] + '_x1.sld'), n, 1, 0.09 * n, 1 if n > 1 else 0, u.standing_graphic[0], player=0, mirror=0
            )
        u.standing_graphic = (_made[look], -1)
        b = u.building
        b.snow_graphic_id = -1
        b.researching_graphic = -1
        b.research_completed_graphic = -1
        if u.outline_size_z and (bar or t.get('height')):  # 0 is no bar at all, as over a farm
            u.outline_size_z = bar_at(u, bar or t['height'] + 12)
        done += 1
    if os.path.exists(os.path.join(ART, look, t['prefix'] + '_x2.sld')):
        use(look, t['prefix'] + '_x2.sld')
    if icon_:
        icon(f, ids, look, nations)
    print(look, 'stands for', done, 'copies of the buildings', ids)
    return done


def wall(f, ids, look, nations=None, icon_=True):
    """walls: whole, in three stages under fire and in four while they are built. Gates of the same kind follow if the drawing has a door. The collapse and the rubble stay the game's own.
    The five pieces are sides to the game: up to the right, down to the right, post, across the screen, up the screen. The gates are buildings of their own, one for each of the four directions, closed, open, as a post,
    and a fourth one that is put down by the player and turns into the others"""
    t = thing(look)
    assert t['kind'] == 'wall', look + ' is no wall'

    def part(end, sides=1, frames=1, like=2024, deltas=None):
        key = ('wall', look, end, str(deltas))
        if key not in _made:
            file = use(look, f"{t['prefix']}{end}_x1.sld") if deltas is None or '_site' in end else ''
            if file and os.path.exists(os.path.join(ART, look, f"{t['prefix']}{end}_x2.sld")):
                use(look, f"{t['prefix']}{end}_x2.sld")
            _made[key] = graphic(f, look + end, file, frames, sides, 0.0, 2 if sides > 1 else 0, like, player=0, mirror=0)
            f.graphics[_made[key]].deltas = deltas or []
        return _made[key]

    def dress(u, standing, site):
        u.standing_graphic = (standing, -1)
        b = u.building
        b.construction_graphic_id = site
        b.snow_graphic_id = b.researching_graphic = b.research_completed_graphic = -1
        u.outline_size_z = bar_at(u, t['height'] + 12)

    done, kinds, gates = 0, set(), set()
    site = lambda like: copy.deepcopy(f.graphics[like].deltas)
    for c, u in copies(f, ids, nations):
        assert u.class_ == 27, f'{u.id} {u.name} is no wall'
        dress(u, part('', 5), part('_site', 5, 4, 3321, site(3321)))
        u.damage_graphics = copy.deepcopy(f.civs[c].units[117].damage_graphics)  # the palisade of the game has flames there instead of pictures
        for d, k in zip(sorted(u.damage_graphics, key=lambda d: d.damage_percent), (25, 50, 75)):
            d.graphic_id, d.apply_mode = part(f'_{k}', 5), 2
        kinds.add((c, {117: 'stone', 155: 'fortified'}.get(u.id, 'palisade')))
        done += 1
    for c, kind in kinds if t['gate'] else ():
        # the names of the game: GT for a gate, A to D the direction, A closed, B open, C a post, X the whole, 2 stone, 3 fortified. A P in front: palisade
        for u in f.civs[c].units:
            m = u and u.class_ == 39 and re.fullmatch(r'(P?)GT([ABCD])([ABCX])([23]?)', u.name.strip())
            if not m or kind != ('palisade' if m[1] else {'2': 'stone', '3': 'fortified'}.get(m[4])):
                continue
            way, state = dict(A='ne', B='se', C='e', D='n')[m[2]], m[3]
            old = u.building.construction_graphic_id
            g = f.graphics[u.standing_graphic[0]]
            if state in 'AB':
                dress(u, part(f"_{way}_{'closed' if state == 'A' else 'open'}"), old)
            elif state == 'C' and g.deltas:
                dress(u, part('_post'), old)
            elif state == 'X':  # two posts and the closed door between them, in the places where the game has them
                three = [copy.deepcopy(d) for d in g.deltas if d.graphic_id >= 0 and '_flag' not in (f.graphics[d.graphic_id].file_name or '')]
                for d in three:
                    d.graphic_id = part(f'_{way}_closed' if (d.offset_x, d.offset_y) == (0, 0) else '_post')
                dress(u, part(f'_{way}_whole', deltas=three), part(f'_{way}_site', 3, 1, 3289, site(3289)))
            else:
                continue
            gates.add(u.id)
    if icon_:
        icon(f, ids, look, nations)
        gates and icon(f, sorted(gates), look + '_gate', sorted({c for c, _ in kinds}))
    print(look, 'stands for', done, 'copies of the walls', ids, *(['and the gates', sorted(gates)] if gates else []))
    return done


# ---- shots. Numbers of the game's own sounds, shadows, trails and hits
SOUND = dict(
    arrow=(672, -366639598),
    fire=(671, 1756982826),
    axe=(661, -1090815881),
    knife=(405, -321198264),
    laser=(656, 1794920366),
    rocket=(671, -922017041),
    cannon=(411, 1775735096),
    explosion=(675, -1928351420),
    stone=(679, 2041198656),
    dart=(660, 750597862),
    bolt=(652, 266669704),
    sling=(654, 606164644),
    chime=(418, -446294533),
    none=(-1, 0),
)
SHADOW = dict(arrow=3379, bolt=3392, axe=3381, ball=3383, rock=3395)
TRAIL = dict(smoke=247, dark=654, gunpowder=1648, poison=2610, fire=677)
HIT = dict(dust=1744, soil=4203, smoke=5463, stone=4210, fire=4151, flame=1743, laser=1947, rocket=12931, grenade=12726, explosion=12217)
FLY = dict(
    fly=(2, 0.0, 24), whirl=(3, 0.30, 6), roll=(1, 0.465, 0)
)  # order, seconds for one turn, mirroring: the values of the game's arrows, axes and stones
LOOKS = {57, 71, 72, 73, 74, 75, 76, 145, 146, 147}  # what a technology can change about the look of a shot


def _effect(look, order, seconds, layer, f):
    key = ('effect', look, order)
    if key not in _made:
        t = thing(look)
        assert t['kind'] == 'effect', look + ' is no effect'
        n = t['sides']
        order += 2 if n > 1 else 0
        seconds = seconds or t.get('seconds') or t['frames'] / 24
        g = graphic(f, look, use(look, t['prefix'] + '_x1.sld'), t['frames'], n, seconds, order, 3402, layer=layer, mirror=24 if n > 1 else 0)
        f.graphics[g].sound_id, f.graphics[g].wwise_sound_id = SOUND[t.get('sound', 'none')]
        _made[key] = g
    return _made[key]


def projectile(f, shooters, look, speed=None, arc=None, trail=None, density=None, hit=None, sound=None, nations=None):
    """units, towers or siege shoot this from now on. All other values (damage, blast, what it does on the way) stay those of the shot they had, and technologies that improve the old one improve the new one.
    speed in tiles per second. arc: 0 straight, .06 arrow, .4 catapult. trail: one of TRAIL, an effect of your own or 'none', density: how much of it. hit: one of HIT, an effect of your own or 'none'. sound: one of SOUND
    What is left out comes from the drawing (shot(...) in things.py), and what is not said there either stays as it was"""
    t = thing(look)
    assert t['kind'] == 'shot', look + ' is no shot'
    v = {k: t.get(k) if x is None else x for k, x in dict(speed=speed, arc=arc, trail=trail, density=density, hit=hit, sound=sound).items()}
    for k, known in (('trail', TRAIL), ('hit', HIT), ('sound', SOUND)):
        ok = v[k] in (None, 'none') or v[k] in known or k != 'sound' and os.path.exists(os.path.join(ART, v[k], 'thing.json'))
        assert ok, f'{k} of {look}: {v[k]!r} is not one of the game ({", ".join(known)})' + (
            f' and has not been drawn: cd art && python3 make.py {v[k]}' if k != 'sound' else ''
        )
    done = 0
    new = []

    def dress(u, old):
        order, sec, mir = FLY[t['how']]
        key = ('shot', look, old, v['sound'])
        if key not in _made:
            g = graphic(f, look, use(look, t['prefix'] + '_x1.sld'), t['frames'], t['sides'], sec, order, old, layer=30, mirror=mir, sounds=True)
            q = f.graphics[g]
            q.angle_sounds = []
            q.angle_sounds_used = 0
            if v['sound'] is not None:
                q.sound_id, q.wwise_sound_id = SOUND[v['sound']]
            q.deltas = copy.deepcopy(f.graphics[3402].deltas) if t.get('shadow') else []  # the shadow runs along on the ground
            if q.deltas:
                q.deltas[1].graphic_id = SHADOW[t['shadow']]
            _made[key] = g
        u.standing_graphic = (_made[key], -1)
        d = u.dead_fish
        d.walking_graphic = _made[key]
        d.running_graphic = -1
        u.undead_graphic = -1
        u.hide_in_editor = 1
        if v['speed'] is not None:
            u.speed = float(v['speed'])
        if v['arc'] is not None:
            u.projectile.projectile_arc = float(v['arc'])
        if v['hit'] is not None:
            u.dying_graphic = -1 if v['hit'] == 'none' else HIT[v['hit']] if v['hit'] in HIT else _effect(v['hit'], 9, None, 30, f)
        if v['trail'] == 'none':
            d.tracking_unit = -1
            d.tracking_unit_mode = 0
            d.tracking_unit_density = 0.0
        elif v['trail'] is not None:
            d.tracking_unit = TRAIL[v['trail']] if v['trail'] in TRAIL else cloud(v['trail'])
            d.tracking_unit_mode = 2
            d.tracking_unit_density = float(v['density'] or 0.4)

    def cloud(name):
        key = ('cloud', name)
        if key not in _made:
            g = _effect(name, 9, None, 20, f)
            _made[key] = add(f, 247, 'TRAIL ' + name, lambda x: (setattr(x, 'standing_graphic', (g, -1)), setattr(x, 'dying_graphic', g)))
        return _made[key]

    def number(old):
        key = ('shot number', look, old, str(v))
        if key not in _made:
            if v['trail'] and v['trail'] != 'none' and v['trail'] not in TRAIL:
                cloud(v['trail'])  # before the shot, so that every number is taken once
            stand = next(c.units[old] for c in f.civs[1:] if c.units[old]).standing_graphic[0]
            n = _made[key] = add(f, old, 'SHOT ' + look, lambda u: dress(u, stand))
            new.append(n)
            for e in f.effects:
                e.effect_commands += [
                    (lambda q: (setattr(q, 'a', n), q)[1])(copy.deepcopy(q))
                    for q in e.effect_commands
                    if q.type in (0, 4, 5) and q.a == old and q.c not in LOOKS
                ]  # Ballistics and others name every shot by its number
        return _made[key]

    for c, u in copies(f, shooters, nations):
        e, k = u.type_50, u.creatable
        first, more = e and e.projectile_unit_id >= 0, k and k.secondary_projectile_unit >= 0
        if first:
            e.projectile_unit_id = number(e.projectile_unit_id)
        if more:
            k.secondary_projectile_unit = number(
                k.secondary_projectile_unit
            )  # the other stones of a catapult, the extra arrows of a tower. A town center has only these
        if not first and not more:
            continue
        done += 1
    assert done, f'none of {shooters} shoots anything'
    if os.path.exists(os.path.join(ART, look, t['prefix'] + '_x2.sld')):
        use(look, t['prefix'] + '_x2.sld')
    print(look, 'is what', done, 'copies of the units', shooters, 'shoot, new numbers', new)
    return done


MARKS = dict(arrow=3155, burning_arrow=12831, spear=2512, hook=9531, dart=12164)


def marks(f, look, kinds=MARKS):
    """Where a shot misses, the game puts an arrow into the ground, whatever the shot looks like. No unit refers to these pictures, they are changed right in the list, so for all nations.
    look: an effect that fades, as scorch in things.py. kinds: some of MARKS, if only those shall change"""
    t = thing(look)
    assert t['kind'] == 'effect', look + ' is no effect'
    for k in kinds:
        g = f.graphics[MARKS[k]]
        g.name, g.file_name, g.slp, g.particle_effect_name = 'Mark ' + look, use(look, t['prefix'] + '_x1.sld'), -1, ''
        g.frame_count, g.angle_count, g.mirroring_mode = t['frames'], t['sides'], 24 if t['sides'] > 1 else 0
        g.frame_duration = t.get('seconds', 28) / t['frames']
        g.sequence_type = 3 if t['sides'] > 1 else 1  # from the first picture on, so that it does not begin half faded
        g.layer, g.deltas, g.angle_sounds, g.angle_sounds_used = 10, [], [], 0
        g.sound_id, g.wwise_sound_id = -1, 0
    print(look, 'lies where these miss:', ', '.join(kinds))


def text(s):
    n = 420001 + len(TEXTS)
    TEXTS[n] = s
    return n


HOTKEY = [
    16344,
    16157,
    16487,
    16464,
    16179,
    16149,
    16131,
    16161,
    16138,
    16176,
    16164,
    16182,
    16142,
    16445,
    416016,
]  # the game's numbers for the keys of the places 1 to 15


def new_unit(f, like, name, building, place, look=None, cost=None, seconds=None, age=0, help='', change=lambda u: None):
    """a unit the game does not have, with the abilities of the unit "like". building: the number of the building that trains it, place: button 1 to 15 there. cost: {0 food, 1 wood, 2 stone, 3 gold}.
    age: 0 from the start, 1 Feudal, 2 Castle, 3 Imperial. change(u) sets everything else, for instance u.hit_points=90. Returns its number"""
    n = text(name)
    text(f'Create {name}')
    h = text(f'Create <b>{name}<b> (<cost>)\n{help}\n<hp> <attack> <armor> <piercearmor> <range>')
    TEXTS[n + 1 + 20000] = TEXTS[h]

    def set_(u):
        u.language_dll_name = n
        u.language_dll_creation = n + 1
        u.language_dll_help = h + 79000
        u.enabled = 1 if age == 0 else 0
        u.disabled = 0
        k = u.creatable
        p = copy.deepcopy(list(k.train_locations)[:1])
        p[0].unit_id = building
        p[0].button_id = place
        p[0].train_time = seconds or p[0].train_time
        if building >= 0:
            u.hot_key = p[0].hot_key_id = HOTKEY[place - 1]
        k.train_locations = type(k.train_locations)(p)
        if cost:
            r = [copy.deepcopy(x) for x in k.resource_costs if x.type == 4][:1]
            pay = [copy.deepcopy(k.resource_costs[0]) for _ in cost]
            [(setattr(x, 'type', a), setattr(x, 'amount', b), setattr(x, 'flag', 1)) for x, (a, b) in zip(pay, cost.items())]
            q = (pay + [copy.deepcopy(k.resource_costs[0]) for _ in range(2 - len(pay))])[:2]
            [(setattr(x, 'type', -1), setattr(x, 'amount', 0), setattr(x, 'flag', 0)) for x in q[len(pay) :]]
            k.resource_costs = type(k.resource_costs)(q + r)
        change(u)

    i = add(f, like, name, set_)
    if age:
        e = f.effects[f.techs[100 + age].effect_id].effect_commands
        x = copy.deepcopy(e[0])
        x.type, x.a, x.b, x.c, x.d = 2, i, 1, -1, 0.0
        e.append(x)  # the step into the age switches it on
    print(f'{name}: new unit {i}, ' + (f'button {place} in building {building}' if building >= 0 else 'nobody trains it'))
    look and unit(f, [i], look)
    return i


def ground(f, numbers, look, file=None):
    n = file or 'own_' + look
    p = os.path.join(ART, look, n + '.dds')
    assert os.path.exists(p), f'{look} has not been made yet: cd art && python3 make.py {look}'
    FILES[f'resources/_common/terrain/textures/2x/{n}.dds'] = p
    for i in numbers:
        f.terrain_block.terrains[i].name_2 = n
    print(look, 'covers the ground types', numbers)


def icon(f, ids, look, nations=None):
    """gives the units or buildings a number of their own in the game's list of icons"""
    p = os.path.join(ART, look, 'icon.png')
    if not os.path.exists(p):
        return
    kind = 'Units' if thing(look)['kind'] == 'unit' else 'Buildings'
    _button(kind, look, [lambda n, u=u: setattr(u, 'icon_id', n) for _, u in copies(f, ids, nations)])


def _button(kind, look, jobs):
    """notes a picture for finish_icons, which knows its number. jobs: functions that get the number"""
    k = next((k for k in ICONS if k[:2] == [kind, look]), None)
    if not k:
        ICONS.append(k := [kind, look, []])
    k[2] += jobs


def technology(f, number, nations, look=None, name=None, help=''):
    """another picture or another name and text for a technology, only for these nations. look: anything drawn that has an icon.png. help: what it does, for the tooltip"""
    from genieutils.effect import EffectCommand

    def say(field, value):
        for c in nations:
            f.effects[f.civs[c].tech_tree_id].effect_commands.append(EffectCommand(type=8, a=number, b=field, c=-1, d=float(value)))

    if look:
        assert os.path.exists(os.path.join(ART, look, 'icon.png')), f'{look} has no icon.png: cd art && python3 make.py {look}'
        _button('Techs', look, [lambda n: say(6, n)])
    if name:
        say(7, text(name))
        n = text(f'Research {name}')
        say(8, n)
        TEXTS[n + 20000] = f'Research <b>{name}<b> (<cost>)\n{help}'  # the game looks for the long text here
    print(f'technology {number}:', ' and '.join(k for k, v in dict(picture=look, name=name).items() if v), 'for the nations', list(nations))


def finish_icons(f, widgetui, name):
    """called by build.py. widgetui: folder with the game's icons.json and materials.json. Returns both lists with the new names in them: icons.json goes into the data mod, materials.json into the interface mod"""
    if not ICONS:
        return None
    if not widgetui or not all(os.path.exists(os.path.join(widgetui, x)) for x in ('icons.json', 'materials.json')):
        print('the old icons stay: give build.py a folder with icons.json and materials.json from AoE2DE/widgetui as well')
        return None
    I, M = (json.load(open(os.path.join(widgetui, x), encoding='utf-8-sig')) for x in ('icons.json', 'materials.json'))
    have = {m['MaterialDef']['Name'] for m in M['Materials'] if 'MaterialDef' in m}
    tag = ''.join(c for c in name if c.isalnum())
    import sys

    sys.path.insert(0, os.path.join(HERE, 'art'))
    import dds, numpy as np
    from PIL import Image

    worn = {(('Buildings' if u.type == 80 else 'Units'), u.icon_id) for c in f.civs for u in c.units if u}
    for kind, look, jobs in ICONS:
        L = I[kind]
        n = next((int(k) for k in sorted(L) if int(k) > 0 and L[k] not in have and (kind, int(k)) not in worn), None) if kind == 'Units' else None
        n = max(map(int, L)) + 1 if n is None else n  # a number whose picture does not exist, or a new one
        ref = f'{tag}{kind}{look}'
        file = f'textures/{tag.lower()}/{look}.dds'
        a = np.asarray(Image.open(os.path.join(ART, look, 'icon.png')).convert('RGBA'), np.float32)
        p = os.path.join(ART, look, 'icon.dds')
        dds.save_bc3(p, a[..., :3], a[..., 3], 1)
        FILES['widgetui/' + file] = p
        M['GlobalTextures'].append(dict(TextureDef=dict(Name=ref, FileName=file, Cached='none')))
        M['Materials'].append(dict(MaterialDef=dict(Name=ref, Type='Texture', Blend='AlphaPlayerColor', TextureRef=ref)))
        L[f'{n:03d}'] = ref
        have.add(ref)
        for job in jobs:
            job(n)
        print(f'icon {n} of {kind}: {look}, {len(jobs)} times')
    return I, M
