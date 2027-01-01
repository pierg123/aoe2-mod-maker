"""Looks through a random map script (.rms) before it goes into the game: python3 tools/rms_check.py <file.rms> [more files]

The game says nothing when a script is wrong: it skips what it does not understand and makes a map all the same, without the wood,
the gold or the Town Center that the wrong line was meant to give. This program finds such lines. It knows every command and attribute
with the number of values it takes and every name with its number, because it learned them from the game's own 277 map files (ref/rms.json).

    python3 tools/rms_check.py map.rms              what has to be put right, what to look at, what the map holds
    python3 tools/rms_check.py --word base_size     where a word may stand, how many values it takes, how often the game's own maps use it
    python3 tools/rms_check.py --name FOREST        names with their numbers: ground, objects, classes, effects, attributes
    python3 tools/rms_check.py --include scouts     the shared parts of the game's own maps: which numbers and switches each one takes, what it places
    python3 tools/rms_check.py --learn <folder>     after an update of the game: learns everything again from AoE2DE/resources/_common/drs/gamedata_x2

It changes nothing and needs only Python. What it cannot know: whether everything finds room on the map. Only the game shows that (the guide to random maps, part 8).
"""

import bisect, collections, difflib, json, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(H, 'ref', 'rms.json')
SECTIONS = ['<PLAYER_SETUP>', '<LAND_GENERATION>', '<ELEVATION_GENERATION>', '<CLIFF_GENERATION>', '<TERRAIN_GENERATION>', '<CONNECTION_GENERATION>', '<OBJECTS_GENERATION>']
CONTROL = {'if', 'elseif', 'else', 'endif', 'start_random', 'percent_chance', 'end_random'}
HASH = {'#define', '#undefine', '#const', '#include_drs', '#include', '#includeXS'}
# what the game itself sets before it reads a script
LABELS = set(
    """DEATH_MATCH REGICIDE CAPTURE_THE_RELIC RANDOM_MAP TURBO_RANDOM_MAP KING_OT_HILL WONDER_RACE DEFEND_WONDER EMPIRE_WARS BATTLE_ROYALE SUDDEN_DEATH
    TINY_MAP SMALL_MAP MEDIUM_MAP LARGE_MAP HUGE_MAP GIGANTIC_MAP LUDIKRIS_MAP MAPSIZE_MINI MAPSIZE_TINY MAPSIZE_SMALL MAPSIZE_MEDIUM MAPSIZE_NORMAL MAPSIZE_LARGE
    MAPSIZE_HUGE MAPSIZE_GIANT MAPSIZE_MASSIVE MAPSIZE_ENORMOUS MAPSIZE_COLOSSAL MAPSIZE_INCREDIBLE MAPSIZE_MONSTROUS MAPSIZE_LUDICROUS
    HIGH_RESOURCES MEDIUM_RESOURCES LOW_RESOURCES DEFAULT_RESOURCES INFINITE_RESOURCES RANDOM_RESOURCES
    DARK_AGE_START FEUDAL_AGE_START CASTLE_AGE_START IMPERIAL_AGE_START POST_IMPERIAL_AGE_START
    FIXED_POSITIONS TURBO_MODE TEAM_POSITIONS FULL_TECH_TREE AI_PLAYERS SOLID_FARMS ANTIQUITY_MODE RANKED_MATCH TEAM_GAME
    UP_AVAILABLE UP_EXTENSION DE_AVAILABLE DE_GAME_ROME DE_GAME_AGE2""".split()
)
LABEL = re.compile(r'\d+_PLAYER_GAME|\d_TEAM_GAME|PLAYER\d_TEAM\d|TEAM\d_SIZE\d')
MISTAKES = {'set_loose', 'grouping'}  # three of the game's own maps write "set_loose grouping", which the game skips
CONNECTS = ('create_connect_all_players_land', 'create_connect_teams_lands', 'create_connect_all_lands', 'create_connect_land_zones', 'create_connect_to_nonplayer_land')
# words that people who make maps have documented and the game's own maps never use: where they belong, how many values they take
EXTRA = dict(
    create_actor_area=(('<OBJECTS_GENERATION>',), 4, 4),
    create_connect_same_land_zones=(('<CONNECTION_GENERATION>',), 0, 0),
    guard_state=(('<PLAYER_SETUP>',), 2, 4),
    base_layer=(('<LAND_GENERATION>', 'create_land', 'create_player_lands', 'create_terrain', 'create_elevation'), 1, 1),
    min_terrain_distance=(('<CLIFF_GENERATION>',), 1, 1),
    default_terrain_replacement=(CONNECTS, 1, 1),
    min_connected_tiles=(('create_object',), 1, 1),
    avoid_all_actor_areas=(('create_object',), 0, 0),
)
OLD = {'terrain_state', 'weather_type'}  # only the UserPatch of the old game knows these
EITHER = [  # of each row only one works in a block
    ('land_percent', 'number_of_tiles'),
    ('set_tight_grouping', 'set_loose_grouping'),
    ('set_scaling_to_map_size', 'set_scaling_to_player_number'),
    ('set_place_for_every_player', 'place_on_specific_land_id'),
    ('assign_to', 'assign_to_player'),
    ('zone', 'set_zone_by_team'),
    ('zone', 'set_zone_randomly'),
    ('place_on_forest_zone', 'avoid_forest_zone'),
    ('set_gaia_unconvertible', 'set_building_capturable'),
]
NEEDS = dict(  # a word that does nothing without one of the others in the same block
    find_closest=('set_place_for_every_player', 'place_on_specific_land_id'),
    require_path=('set_place_for_every_player', 'place_on_specific_land_id'),
    avoid_other_land_zones=('set_place_for_every_player', 'place_on_specific_land_id'),
    generate_for_first_land_only=('set_place_for_every_player', 'place_on_specific_land_id'),
    actor_area_radius=('actor_area',),
    set_gaia_unconvertible=('set_gaia_object_only',),
)
SCALED = {'number_of_objects', 'number_of_groups', 'number_of_clumps', 'number_of_tiles'}


def lines_of(text):
    """a function that says in which line a place of the text lies"""
    starts = [m.start() for m in re.finditer('\n', text)]
    return lambda k: bisect.bisect_left(starts, k) + 1


def blank(text):
    """the text without its comments, every sign at its old place. Comments may stand inside comments"""
    line, wrong, out, depth, last, start = lines_of(text), [], [], 0, 0, 0
    for m in re.finditer(r'/\*|\*/', text):
        i = m.start()
        if m.group(0) == '/*':
            if text[i + 2 : i + 3] not in ('', ' ', '\t', '\n', '\r', '*'):
                wrong.append((line(i), f'a comment begins with "{text[i : i + 9].strip()}": after /* comes a space, or the game does not see a comment'))
            if depth == 0:
                out.append(text[last:i])
                start = i
            depth += 1
        elif depth:
            if text[i - 1 : i] not in ('', ' ', '\t', '\n', '\r', '*'):
                wrong.append((line(i), f'a comment ends with "{text[max(0, i - 7) : i + 2].strip()}": before */ comes a space'))
            depth -= 1
            if depth == 0:
                out.append(re.sub(r'[^\n]', ' ', text[start : i + 2]))
                last = i + 2
    if depth:
        wrong.append((line(start), 'this comment is never closed: everything after it is lost'))
        out.append(re.sub(r'[^\n]', ' ', text[start:]))
    else:
        out.append(text[last:])
    return ''.join(out), wrong


def tokens(text):
    """(word, line), with rnd(1,2) and (A * 2) as one word each"""
    line = lines_of(text)
    raw = [(m.group(0), line(m.start())) for m in re.finditer(r'\{|\}|[^\s{}]+', text)]
    out, i = [], 0
    while i < len(raw):
        t, n = raw[i]
        while (t.startswith('(') or t.startswith('rnd(')) and t.count('(') > t.count(')') and i + 1 < len(raw):
            i += 1
            t += ' ' + raw[i][0]
        out.append((t, n))
        i += 1
    return out


def slip(a, b):
    """is a likely a slip of the pen for b: one sign wrong, missing, too many, or two swapped. Names of one family (X_A, X_B) are not"""
    if a == b or abs(len(a) - len(b)) > 1 or a[:-1] == b[:-1] or re.sub(r'\d+', '', a) == re.sub(r'\d+', '', b):
        return False
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 1 or (len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]])
    short, long = sorted((a, b), key=len)
    return any(long[:i] + long[i + 1 :] == short for i in range(len(long) - 1))  # not the last sign: REGICIDE and REGICIDES are a family


def number(t):
    return bool(re.fullmatch(r'-?\d+(\.\d+)?', t))


def learn(folder):
    """reads the game's own maps and writes ref/rms.json: the grammar, the names, the files that everybody has"""
    files = sorted(
        os.path.join(d, f) for d, _, fs in os.walk(folder) for f in fs if f.lower().endswith(('.rms', '.rms2', '.inc'))
    )
    if not files or not os.path.exists(os.path.join(folder, 'random_map.def')):
        sys.exit(f'{folder} does not hold the game\'s maps and random_map.def. They lie in AoE2DE/resources/_common/drs/gamedata_x2')
    names, group = {}, ''
    raw = open(os.path.join(folder, 'random_map.def'), encoding='utf-8', errors='replace').read()
    for line in raw.split('\n'):
        m = re.match(r'\s*#const\s+(\S+)\s+(-?\d+)', line)
        c = re.match(r'\s*/\*[\s-]*([A-Za-z][A-Za-z :]+?)[\s-]*\*/\s*$', line)
        if c and not m:
            group = c.group(1).strip().lower()
        elif m:
            names.setdefault(m.group(1), [int(m.group(2)), group])
    said = re.search(r'Updated on ([^*]+?)\s*\*/', raw)
    consts = set(names)
    for f in files:
        consts |= set(re.findall(r'#(?:const|define)\s+(\S+)', blank(open(f, encoding='utf-8', errors='replace').read())[0]))
    top = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    blocks = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    opens = collections.Counter()
    for f in files:
        T = [t for t, _ in tokens(blank(open(f, encoding='utf-8', errors='replace').read())[0])]
        section, owner, waits, i = None, None, None, 0
        while i < len(T):
            t = T[i]
            if t in ('#define', '#undefine', 'if', 'elseif', 'percent_chance', '#include', '#includeXS'):
                i += 2
            elif t == '#const':
                i += 3
            elif t == '#include_drs':
                i += 3 if i + 2 < len(T) and number(T[i + 2]) else 2
            elif t in SECTIONS:
                section, owner, waits, i = t, None, None, i + 1
            elif t == '{':  # if A create_object X else create_object Y endif { ... }
                if owner is None and waits:
                    owner = waits
                    opens[waits] += 1
                waits, i = None, i + 1
            elif t in CONTROL:
                i += 1
            elif t == '}':
                owner, i = None, i + 1
            elif not re.fullmatch(r'[a-z][a-z_0-9]*', t) or t in consts:
                i += 1
            else:
                j = i + 1
                while j < len(T) and T[j] not in ('{', '}') and T[j] not in CONTROL and not T[j].startswith(('#', '<')) and (not re.fullmatch(r'[a-z][a-z_0-9]*', T[j]) or T[j] in consts):
                    j += 1
                if owner is None and section:
                    top[section][t][j - i - 1] += 1
                elif owner:
                    blocks[owner][t][j - i - 1] += 1
                if j < len(T) and T[j] == '{':
                    opens[t] += 1
                    owner = t
                    j += 1
                elif owner is None:
                    waits = t if t.startswith('create_') else None
                i = j
    shared = {}
    for f in files + [os.path.join(folder, 'random_map.def')]:
        if not f.lower().endswith(('.inc', '.def')):
            continue
        text = blank(open(f, encoding='utf-8', errors='replace').read())[0]
        T = [t for t, _ in tokens(text)]
        const, define, include, tests = {}, [], [], []
        for i, t in enumerate(T[:-1]):
            if t == '#const' and i + 2 < len(T):
                L = const.setdefault(T[i + 1], [])
                if number(T[i + 2]) and T[i + 2] not in L and len(L) < 4:  # the first one that is reached counts
                    L.append(T[i + 2])
            elif t == '#define' and T[i + 1] not in define:
                define.append(T[i + 1])
            elif t == '#include_drs' and T[i + 1] not in include:
                include.append(T[i + 1])
            elif t in ('if', 'elseif') and T[i + 1] not in tests:
                tests.append(T[i + 1])
        every = []
        for m in re.finditer(r'\{([^{}]*)\}', text):
            if 'set_place_for_every_player' in m.group(1):
                for x in re.findall(r'second_object\s+(\S+)', m.group(1)) + re.findall(r'create_object\s+(\S+)', text[max(0, m.start() - 160) : m.start()]):
                    if x not in every and not x.startswith('PLACEHOLDER'):
                        every.append(x)
        name = os.path.relpath(f, folder).replace(os.sep, '/')
        if name != 'random_map.def':
            shared[name] = dict(
                const=' '.join(f'{k}={"/".join(v)}' if v else k for k, v in const.items()),
                define=' '.join(define),
                include=' '.join(include),
                tests=' '.join(x for x in tests if x not in define),
                every=' '.join(every),
            )
    often = lambda c: [min(k for k, v in c.items() if v * 50 >= sum(c.values()) or v > 20), max(k for k, v in c.items() if v * 50 >= sum(c.values()) or v > 20), sum(c.values())]
    ref = dict(
        learned_from=f'{len(files)} files of the game' + (f', random_map.def updated on {said.group(1)}' if said else ''),
        opens=sorted(k for k, v in opens.items() if v > 2),
        top={s: {w: often(c) for w, c in sorted(d.items()) if sum(c.values()) > 1} for s, d in top.items()},
        blocks={b: {w: often(c) for w, c in sorted(d.items()) if sum(c.values()) > 1} for b, d in blocks.items() if opens[b] > 2},
        names=names,
        shared=shared,
        files=sorted(os.path.relpath(f, folder).replace(os.sep, '/') for f in files) + ['random_map.def'],
    )
    for d in list(ref['top'].values()) + list(ref['blocks'].values()):
        for w in MISTAKES & set(d):
            del d[w]
    for b in ref['blocks'].values():  # what stands in a block outside its braces by mistake does not belong to the top
        for w in [w for w in b if w in ref['opens']]:
            del b[w]
    json.dump(ref, open(REF, 'w', encoding='utf-8'), separators=(',', ':'), sort_keys=True)
    print(f'{REF}: {ref["learned_from"]}, {len(names)} names, {sum(len(v) for v in ref["blocks"].values())} attributes in {len(ref["blocks"])} kinds of block')


def load():
    if not os.path.exists(REF):
        sys.exit('ref/rms.json is missing. Make it with --learn <AoE2DE/resources/_common/drs/gamedata_x2>')
    ref = json.load(open(REF, encoding='utf-8'))
    for w, (places, a, b) in EXTRA.items():
        for place in places:
            (ref['top'] if place.startswith('<') else ref['blocks']).setdefault(place, {}).setdefault(w, [a, b, 0])
    if 'create_connect_same_land_zones' not in ref['opens']:
        ref['opens'].append('create_connect_same_land_zones')
    return ref


def where(ref, w):
    L = [s[1:-1].split('_')[0].lower() + ' section' for s, d in ref['top'].items() if w in d and w not in ref['opens']]
    L += [f'in {b} {{ }}' for b, d in ref['blocks'].items() if w in d]
    if w in ref['opens']:
        L.append('opens a block of its own')
    return L


def check(path, ref):
    bad, look, fine = [], [], []
    raw = open(path, 'rb').read()
    if raw[:3] == b'\xef\xbb\xbf':
        look.append((1, 'the file begins with a byte order mark. Save it as plain UTF-8 or ANSI'))
    text = raw.decode('utf-8', errors='replace')
    if len(raw) > 1_000_000:
        look.append((0, f'{len(raw) // 1000} KB: the game reads all of it, comments and unused branches too, and seems frozen for seconds. A lobby sends it slowly'))
    elif len(raw) > 500_000:
        look.append((0, f'{len(raw) // 1000} KB: over 500 KB a multiplayer lobby begins to lag while it sends the map'))
    clean, wrong = blank(text)
    bad += wrong
    for n, line in enumerate(clean.split('\n'), 1):
        if re.match(r'\s*//', line):
            look.append((n, 'a line that begins with //: only /* ... */ is a comment, the game reads these words as commands'))
        if '$' in line:
            look.append((n, f'"{line.strip()[:60]}": a name with $ is left over from a template, the game cannot fill it in'))
    T = tokens(clean)
    names = dict(ref['names'])
    own, defined, tested = {}, set(), collections.defaultdict(list)
    for i, (t, n) in enumerate(T):
        if t == '#const' and i + 2 < len(T):
            name, value = T[i + 1][0], T[i + 2][0]
            if name in names and number(value) and int(float(value)) != names[name][0]:
                look.append((n, f'#const {name} {value}: the game knows {name} as {names[name][0]} already and keeps its own number'))
            own.setdefault(name, value)
        if t == '#define' and i + 1 < len(T):
            defined.add(T[i + 1][0])
    known = set(names) | set(own)
    defined |= set(own)  # the game's shared files ask "if RELIC_TERRAIN" for names that only ever get a #const
    includes = [(T[i + 1][0].strip('"'), n) for i, (t, n) in enumerate(T) if t in ('#include_drs', '#include') and i + 1 < len(T)]
    lower = {x.lower(): x for x in ref['files']}
    theirs = [lower[f.lower()] for f, _ in includes if f.lower() in lower]
    for f, n in includes:
        if f.lower() not in lower:
            look.append((n, f'#include_drs {f}: not one of the game\'s own files. A lobby does not send included files, so every player needs it from a mod'))
    whole = [f for f in theirs if not f.endswith('.inc')]  # a whole map of the game is included: everything comes from there
    brought, todo, placed = set(), list(theirs), []
    while todo:  # the shared files and what they include themselves
        f = todo.pop()
        if f in brought or f not in ref.get('shared', {}):
            continue
        brought.add(f)
        d = ref['shared'][f]
        known.update(x.split('=')[0] for x in d['const'].split())
        defined.update(d['define'].split())
        placed += d['every'].split()
        todo += [lower[x.lower()] for x in d['include'].split() if x.lower() in lower]
    for i, (t, n) in enumerate(T):
        if t == '#includeXS' and i + 1 < len(T):
            fine.append(f'line {n}: the script {T[i + 1][0]} runs its main() when the map is made. It has to lie in resources/_common/xs of the mod. A lobby sends it, a recorded game does not hold it')
    sections, seen, stack, randoms = [], collections.Counter(), [], []
    section, owner, opened, i = None, None, 0, 0
    blocks = []  # (command, value, line, {word: [values, inside an if]})
    here = None
    waits = None  # commands whose brace comes after a condition or a random choice: if A create_object X else create_object Y endif {
    quiet = True  # nothing but conditions and chances since the last of them
    unknown = collections.Counter()

    def dropped():
        nonlocal waits
        for w in waits or ():
            look.append((w[2], f'{w[0]} {w[1]} without {{ }}: it makes nothing'.replace('  ', ' ')))
        waits = None

    def values(j):
        L = []
        while j < len(T) and T[j][0] not in ('{', '}') and T[j][0] not in CONTROL and not T[j][0].startswith(('#', '<')):
            v = T[j][0]
            if re.fullmatch(r'[a-z][a-z_0-9]*', v) and v not in known:
                break
            L.append(v)
            j += 1
        return L, j

    def value(v, n):
        if number(v) or v in known:
            return
        if v.startswith('rnd('):
            m = re.fullmatch(r'rnd\((-?\d+),(-?\d+)\)', v)
            if not m:
                bad.append((n, f'{v}: rnd(min,max) takes two whole numbers and no space anywhere'))
            elif int(m.group(1)) > int(m.group(2)):
                bad.append((n, f'{v}: the smaller number comes first'))
            return
        if v.startswith('('):
            inner = v[1:-1] if v.endswith(')') else v[1:]
            if not v.endswith(')'):
                bad.append((n, f'{v}: the bracket is never closed'))
            elif '(' in inner or ')' in inner:
                bad.append((n, f'{v}: no brackets inside brackets, and no rnd() in a sum. Put the inner part into a #const of its own'))
            elif inner != inner.strip():
                bad.append((n, f'{v}: no space after ( and before )'))
            else:
                parts = inner.split(' ')
                if len(parts) % 2 == 0 or any(p not in ('+', '-', '*', '/', '%') for p in parts[1::2]):
                    bad.append((n, f'{v}: a sum is written (A + B) with one space on both sides of + - * / %'))
                for p in parts[0::2]:
                    if not number(p) and p not in known and p not in ('inf', '-inf'):
                        missing(p, n)
            return
        if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', v):
            missing(v, n)

    asked = {T[k + 1][0] for k, (t, _) in enumerate(T[:-1]) if t in ('if', 'elseif')}

    def missing(v, n):
        if v in asked:  # if NAME ... NAME ... endif: used only where somebody has given it a number
            return
        if whole:
            unknown[v] += 1
        else:
            close = difflib.get_close_matches(v, known, 1, 0.8)
            bad.append((n, f'{v} has no number: ' + (f'did you mean {close[0]}? Otherwise write' if close else 'write') + f' #const {v} <number> before it is used'))
            known.add(v)

    while i < len(T):
        t, n = T[i]
        if t in ('#define', '#undefine'):
            i += 2
        elif t == '#const':
            if i + 2 < len(T):
                value(T[i + 2][0], n)
            i += 3
        elif t in ('#include_drs', '#include', '#includeXS'):
            i += 3 if t == '#include_drs' and i + 2 < len(T) and number(T[i + 2][0]) else 2
        elif t.startswith('#'):
            bad.append((n, f'{t}: not a command. There are #define, #undefine, #const, #include_drs and #includeXS'))
            i += 1
        elif t.startswith('<'):
            if t not in SECTIONS:
                close = difflib.get_close_matches(t, SECTIONS, 1, 0.6)
                bad.append((n, f'{t} is not a section' + (f', did you mean {close[0]}?' if close else '')))
            if owner:
                bad.append((n, f'{t} begins inside the block of {owner} that line {opened} opened: a }} is missing'))
                owner = None
            dropped()
            section = t
            seen[t] += 1
            i += 1
        elif t in ('if', 'elseif'):
            if t == 'if':
                stack.append(n)
            elif not stack:
                bad.append((n, 'elseif without an if before it'))
            if i + 1 < len(T):
                tested[T[i + 1][0]].append(n)
            i += 2
        elif t == 'else':
            if not stack:
                bad.append((n, 'else without an if before it'))
            i += 1
        elif t == 'endif':
            if stack:
                stack.pop()
            else:
                bad.append((n, 'endif without an if before it'))
            i += 1
        elif t == 'start_random':
            if randoms:
                look.append((n, f'start_random inside the start_random of line {randoms[-1][0]}: none of the game\'s own maps does that on purpose. Is an end_random missing?'))
            randoms.append([n, 0, 0, len(stack)])
            i += 1
        elif t == 'percent_chance':
            if not randoms:
                bad.append((n, 'percent_chance outside start_random ... end_random'))
            elif i + 1 < len(T) and number(T[i + 1][0]):
                p = float(T[i + 1][0])
                if p == 0 and randoms[-1][2] == 0:
                    look.append((n, 'the first percent_chance is 0: the game still takes this branch now and then'))
                if len(stack) > randoms[-1][3]:  # chances inside a condition: only one of them counts, which one is not known here
                    randoms[-1][1] = float('-inf')
                randoms[-1][1] += p
                randoms[-1][2] += 1
            i += 2
        elif t == 'end_random':
            if not randoms:
                bad.append((n, 'end_random without start_random'))
            else:
                first, total, _, _ = randoms.pop()
                if total > 100:
                    look.append((first, f'the chances of this block add up to {total:g}: what lies beyond 100 never happens'))
            i += 1
        elif t == '{':
            if waits and not owner:
                owner, opened = waits[-1][0], waits[-1][2]
                here = {'#if': len(stack)}
                for w in waits:  # one of them is made, which one the conditions decide
                    blocks.append((w[0], w[1], w[2], here))
                waits = None
            else:
                bad.append((n, 'a { without a command in front of it'))
            i += 1
        elif t == '}':
            if not owner:
                bad.append((n, 'a } that closes nothing'))
            owner, here = None, None
            i += 1
        elif not re.fullmatch(r'[a-z][a-z_0-9]*', t) or (t in known and not where(ref, t)):
            if t == '*/':
                look.append((n, 'a */ that closes no comment: the game reads it as a word and skips it'))
            elif section and not whole:
                look.append((n, f'{t} stands alone: the game skips it. A value without its command, or a command written wrong'))
            if not owner:
                dropped()
            i += 1
        else:
            vals, j = values(i + 1)
            brace = j < len(T) and T[j][0] == '{'
            places = where(ref, t)
            if t in OLD:
                look.append((n, f'{t} belongs to the UserPatch of the old game. The Definitive Edition skips it'))
            elif not places:
                close = difflib.get_close_matches(t, set(w for d in ref['top'].values() for w in d) | set(w for d in ref['blocks'].values() for w in d), 1, 0.75)
                bad.append((n, f'{t}: the game has no such word and skips it without a sound' + (f'. Did you mean {close[0]}?' if close else '')))
            elif owner:
                spec = ref['blocks'].get(owner, {}).get(t)
                if not spec:
                    look.append((n, f'{t} inside a {owner} block: the game\'s own maps never write it there. It belongs: ' + ', '.join(places)))
                elif not spec[0] <= len(vals) <= spec[1]:
                    look.append((n, f'{t} takes {spec[0] if spec[0] == spec[1] else f"{spec[0]} to {spec[1]}"} values here, this line gives {len(vals)}'))
                if here is not None:
                    here.setdefault(t, []).append((vals, len(stack) > here['#if'], n))
            elif section:
                spec = ref['top'].get(section, {}).get(t)
                if not spec and t not in ref['opens']:
                    if any(t in d for d in ref['blocks'].values()):
                        look.append((n, f'{t} stands outside of any block, so it belongs to nothing. It belongs: ' + ', '.join(places)))
                    else:
                        look.append((n, f'{t} in {section}: the game\'s own maps never write it there. It belongs: ' + ', '.join(places)))
                elif t in ref['opens'] and not spec:
                    look.append((n, f'{t} in {section}: it belongs into ' + ', '.join(s for s, d in ref['top'].items() if t in d)))
                elif spec and not spec[0] <= len(vals) <= spec[1]:
                    look.append((n, f'{t} takes {spec[0] if spec[0] == spec[1] else f"{spec[0]} to {spec[1]}"} values, this line gives {len(vals)}'))
            elif t in ref['opens'] or any(t in d for d in ref['blocks'].values()) and not any(t in d for d in ref['top'].values()):
                look.append((n, f'{t} stands before the first section. It belongs: ' + ', '.join(places)))
            for v in vals:
                value(v, n)
            if not owner:
                if t in ref['opens'] and not brace and waits and quiet:
                    waits.append((t, vals[0] if vals else '', n))
                else:
                    dropped()
                    if t in ref['opens'] and not brace:
                        waits = [(t, vals[0] if vals else '', n)]
                quiet = bool(waits)
            if brace:
                if owner:
                    bad.append((n, f'{t} opens a block inside the block of {owner} from line {opened}: a }} is missing'))
                owner, opened = t, n
                here = {'#if': len(stack)}
                blocks.append((t, vals[0] if vals else '', n, here))
                j += 1
            i = j
    dropped()
    if owner:
        bad.append((opened, f'the block of {owner} is never closed'))
    for n in stack:
        bad.append((n, 'this if has no endif'))
    for first, _, _, _ in randoms:
        bad.append((first, 'this start_random has no end_random'))
    never = []
    for name, L in tested.items():
        if name not in defined and name not in LABELS and not LABEL.fullmatch(name) and not whole:
            close = [c for c in LABELS | defined if slip(name, c)]
            if close:
                look.append((L[0], f'if {name}: nothing defines {name}, so this branch never runs. Did you mean {close[0]}?'))
            else:
                never.append(name)
    # what belongs together inside one block
    for cmd, val, n, d in blocks:
        plain = {w for w, L in d.items() if w != '#if' and any(not inside for _, inside, _ in L)}
        for a, b in EITHER:
            if a in plain and b in plain:
                look.append((n, f'{cmd} {val}: {a} and {b} in one block. Only the last one counts'.replace('  ', ' ')))
        for w, need in NEEDS.items():
            if w in plain and not any(x in d for x in need):
                look.append((n, f'{cmd} {val}: {w} does nothing without {" or ".join(need)}'.replace('  ', ' ')))
        if {'set_scaling_to_map_size', 'set_scale_by_groups', 'set_scale_by_size'} & set(d):
            for w in SCALED & set(d):
                for vals, _, m in d[w]:
                    if vals and number(vals[0]) and float(vals[0]) > 9320:
                        look.append((m, f'{w} {vals[0]} with scaling: above 9320 the number overflows on the largest map size (480 tiles a side)'))
    # the whole
    if '<PLAYER_SETUP>' not in seen and not whole:
        bad.append((0, '<PLAYER_SETUP> is missing'))
    if '<LAND_GENERATION>' not in seen and not whole:
        look.append((0, '<LAND_GENERATION> is missing. The game\'s own maps without it are those that come with a ready-made scenario of the same name (real_world_amazon.rms and .scx)'))
    if '<OBJECTS_GENERATION>' not in seen and not whole:
        look.append((0, '<OBJECTS_GENERATION> is missing: nobody gets a Town Center, a villager or any gold'))
    words = collections.Counter(t for t, _ in T)
    if '<PLAYER_SETUP>' in seen and '<LAND_GENERATION>' in seen and not whole and not (words['random_placement'] or words['grouped_by_team'] or words['direct_placement']):
        look.append((0, '<PLAYER_SETUP> names no placement. Write random_placement, grouped_by_team or direct_placement'))
    lands = [b for b in blocks if b[0] in ('create_land', 'create_player_lands')]
    if '<LAND_GENERATION>' in seen and not whole and not any(b[0] == 'create_player_lands' or 'assign_to' in b[3] or 'assign_to_player' in b[3] for b in lands):
        look.append((0, 'no land for the players (create_player_lands, or create_land with assign_to): they start anywhere, with a Town Center and nothing else'))
    objects = [b for b in blocks if b[0] == 'create_object']
    every = collections.Counter()
    for cmd, val, n, d in objects:
        if 'set_place_for_every_player' in d or ('place_on_specific_land_id' in d and 'set_gaia_object_only' not in d):
            every[val] += 1
            for x in d.get('second_object', []):
                if x[0]:
                    every[x[0][0]] += 1
    for x in placed:
        every[x] += 1
    num = lambda v: own.get(v, str(names.get(v, [v])[0]))
    has = lambda *ids: any(num(v) in ids or v in ids for v in every)
    if (objects or placed) and not whole:
        nomad = words['nomad_resources'] > 0
        if not has('109', 'TOWN_CENTER') and not nomad:
            look.append((0, 'no TOWN_CENTER with set_place_for_every_player, and no nomad_resources to pay for one'))
        if not has('83', 'VILLAGER', '293'):
            look.append((0, 'no VILLAGER with set_place_for_every_player'))
        if not has('434', 'KING') or not ('REGICIDE' in tested or 'KING' in placed):
            look.append((0, 'Regicide: every player needs a KING, placed under "if REGICIDE", or he is defeated in the first second'))
    if unknown:
        L = [f'{k} ({v})' if v > 1 else k for k, v in unknown.most_common(12)]
        look.append((0, f'{len(unknown)} names have to get their number from the included map of the game: ' + ', '.join(L) + (' ...' if len(unknown) > 12 else '')))
    if never:
        fine.append(f'{len(never)} switches that nothing in the file turns on (their branches never run): ' + ', '.join(sorted(never)[:10]) + (' ...' if len(never) > 10 else ''))
    fine.append(f'{len(raw) // 1000 or 1} KB, sections: ' + ', '.join(s[1:-1].split('_')[0].lower() + (f' x{c}' if c > 1 else '') for s, c in seen.items()))
    kinds = collections.Counter(b[0] for b in blocks)
    fine.append(', '.join(f'{c} {k}' for k, c in kinds.most_common()) or 'no blocks')
    if every:
        fine.append('for every player: ' + ', '.join(f'{k}' + (f' x{c}' if c > 1 else '') for k, c in every.most_common(24)))
    if theirs:
        fine.append(f'{len(brought | set(whole))} files of the game included, which everybody has: ' + ', '.join(sorted(set(theirs))[:6]) + (' ...' if len(set(theirs)) > 6 else ''))
    return sorted(set(bad)), sorted(set(look)), fine


def word(ref, w):
    found = False
    for s, d in ref['top'].items():
        if w in d:
            a, b, n = d[w]
            found = True
            print(f'{w} in {s}: {a if a == b else f"{a} to {b}"} values, ' + (f'{n} times in the game\'s own maps' if n else 'never used by the game\'s own maps, known from people who make maps') + (', opens a block { }' if w in ref['opens'] else ''))
    for blk, d in ref['blocks'].items():
        if w in d:
            a, b, n = d[w]
            found = True
            print(f'{w} inside {blk} {{ }}: {a if a == b else f"{a} to {b}"} values, ' + (f'{n} times in the game\'s own maps' if n else 'never used by the game\'s own maps, known from people who make maps'))
        if w == blk:
            print(f'{blk} {{ }} takes: ' + ', '.join(f'{k} ({v[0] if v[0] == v[1] else f"{v[0]}-{v[1]}"})' for k, v in sorted(d.items(), key=lambda x: -x[1][2])))
    if not found:
        every = sorted(set(k for d in ref['top'].values() for k in d) | set(k for d in ref['blocks'].values() for k in d))
        L = [k for k in every if w in k] or difflib.get_close_matches(w, every, 6, 0.6)
        print(f'The game\'s own maps never use "{w}".' + (' Close to it: ' + ', '.join(L) if L else ''))


def shared(ref, want):
    S = ref.get('shared', {})
    L = [f for f in S if want.lower() in f.lower()]
    if not want or not L:
        print('The shared parts of the game\'s own maps, in resources/_common/drs/gamedata_x2. Every player has them, so a map may include them:')
        print(', '.join(sorted(S)))
        return
    for f in L[:4]:
        d = S[f]
        print(f'\n#include_drs {f}')
        if d['const']:
            print('  numbers it sets, unless the map has set them before the include (a/b: it depends on the match): ' + ', '.join(x.replace('=', ' ') for x in d['const'].split()))
        if d['tests']:
            print('  switches it looks at (#define NAME before the include turns one on; the game sets those of the match itself): ' + ', '.join(d['tests'].split()))
        if d['define']:
            print('  switches it turns on: ' + ', '.join(d['define'].split()))
        if d['every']:
            print('  gives every player: ' + ', '.join(d['every'].split()))
        if d['include']:
            print('  includes: ' + ', '.join(d['include'].split()))
    if len(L) > 4:
        print('\nalso: ' + ', '.join(L[4:]))


def name(ref, words):
    W = [w.lower() for w in words]
    L = [(k, v) for k, v in ref['names'].items() if all(w in k.lower() or w == str(v[0]) or w in v[1] for w in W)]
    by = collections.defaultdict(list)
    for k, (n, g) in L:
        by[g].append(f'{k} {n}')
    for g, x in by.items():
        print(f'{g or "names"}: ' + ', '.join(x[:60]) + (f', and {len(x) - 60} more' if len(x) > 60 else ''))
    if not L:
        print('No such name in random_map.def. Any unit or ground of the data file can be named in the script itself: #const MY_NAME 1234')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == '--learn' and len(a) == 2:
        learn(a[1])
    elif a[0] == '--word' and len(a) == 2:
        word(load(), a[1])
    elif a[0] == '--name' and len(a) > 1:
        name(load(), a[1:])
    elif a[0] == '--include':
        shared(load(), a[1] if len(a) > 1 else '')
    else:
        ref, worst = load(), 0
        for path in a:
            bad, look, fine = check(path, ref)
            worst += len(bad)
            print(f'\n{path}')
            for title, L in (('PUT RIGHT', bad), ('look at', look)):
                for n, x in L[:40]:
                    print(f'  {title}: ' + (f'line {n}: ' if n else '') + x)
                if len(L) > 40:
                    print(f'  and {len(L) - 40} more of this kind')
            for x in fine:
                print(f'  fine: {x}')
        sys.exit(f'\n{worst} things to put right' if worst else None)
