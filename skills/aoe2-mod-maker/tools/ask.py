"""What do we know about it? Prints only what the work in hand needs, instead of whole guides. Ask here before reading a guide from start to end and before writing a script to look something up.

    python3 tools/ask.py for                       the kinds of work, with the length of what belongs to each
    python3 tools/ask.py for scenario shop         the rules and recipes for that work, each part once
    python3 tools/ask.py part facts 9.3 art 5      single parts of a guide, by number or by a word of the heading
    python3 tools/ask.py find poison archer        every rule, recipe and piece of code that has all these words
    python3 tools/ask.py id castle archer          numbers of units, buildings, heroes, technologies, ground, sounds and constants by name
    python3 tools/ask.py xs array                  functions and constants of the script language
    python3 tools/ask.py trigger object            effects and conditions of a scenario, with their arguments
    python3 tools/ask.py code art/shots.py         the functions of a file and what each is for. Or a word: where something like that is written already

About the game's own data file (give the .dat file the first time, it is remembered):

    python3 tools/ask.py unit knight               values, prices, tasks and pictures. Then also: uses 38, tech loom, task 155, effect 254, picture 993, ground grass, nations, table units.csv
"""

import ast, glob, json, os, re, signal, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ME = sys.argv[0] if os.path.basename(sys.argv[0]) == 'ask.py' else os.path.join(H, 'tools/ask.py')  # as it was called, for the hints
FILES = dict(
    facts=('FACTS.md', 'references/facts.md'),
    recipes=('RECIPES.md', 'references/recipes.md'),
    art=('ART.md', 'references/art.md'),
    functions=('FUNCTIONS.md', 'references/functions.md'),
    maps=('MAPS.md', 'references/maps.md'),
    pc=('PC.md',),
    publishing=('PUBLISHING.md',),
    testing=('references/testing-and-publishing.md',),
)
FULL = 28000  # signs in one answer. The tools that Claude works with cut longer ones off in the middle

# kind of work: what it is, and the parts that belong to it. A part that this edition does not have is left out
JOBS = dict(
    idea=('take an idea apart, say whether it can work', 'recipes 1, facts 2, recipes 2.12, facts 6'),
    scenario=('a map with rules of its own: what every script has to know', 'facts 1, facts 2, facts 3, facts 4'),
    shop=('buttons, menus, things to buy', 'facts 5, recipes 2.1'),
    waves=('waves and rounds', 'recipes 2.2, recipes 2.3'),
    hero=('heroes, levels, items, powers', 'recipes 2.4, recipes 2.5'),
    places=('places that pay, income, joining, escorts, ages', 'recipes 2.6, recipes 2.9, facts 7'),
    bots=('computer players', 'recipes 2.7'),
    coop=('several people in one match', 'facts 6, recipes 2.8'),
    finish=('the end of a match, starting over, help', 'recipes 2.10'),
    abilities=('auras, poison, slowing, healing, plunder: by script and in a data mod', 'recipes 2.12, facts 9.6, recipes 4.3'),
    balance=('who wins, how hard is it, what is a unit worth', 'facts 8, recipes 3, recipes 2.11'),
    data=('a data mod: values, prices, new units, technologies', 'facts 9.1, recipes 4.1, recipes 4.2, recipes 4.5'),
    nation=('whole nations', 'recipes 4.4, facts 9.1, facts 9.4'),
    draw=('drawing units, workers, buildings, effects', 'art 2, art 3, art 4, facts 9.2'),
    pictures=('bringing pictures into a data mod or a scenario mod, and what goes wrong', 'art 1, art 5, art 6, art 7'),
    shots=('arrows, lasers, rockets, trails', 'facts 9.3, art 5'),
    icons=('icons, panels, menus, the loading picture', 'facts 9.4, recipes 4.7'),
    ground=('ground pictures, trees, animals, cliffs', 'facts 9.5, art 9'),
    randommap=('a random map: land, woods and towns made anew for every match', 'maps 1, maps 2, maps 3, maps 4, maps 8, recipes 4.6'),
    mapparts=('a random map on the game\'s own shared parts, so that every game mode works', 'maps 5, maps 7'),
    maprules=('rules, changed values, ships, roads or a ready-made scenario in a random map', 'maps 6, maps 9, maps 10'),
    replay=('replays and records', 'facts 11, recipes 5, pc Reading, testing record'),
    install=('putting a mod on the PC', 'facts 10, pc Folders, pc Copying, testing Where, testing Installing, testing Starting'),
    test=('testing in the real game', 'pc Folders, pc Testing in, pc Positions, pc Reading, testing first real, testing yourself, testing seen'),
    publish=(
        'before a mod goes up, where, texts about it',
        'publishing Before, publishing Putting, publishing Texts, facts 10, testing Publishing, testing Telling',
    ),
    github=('saving a mod on GitHub', 'publishing private GitHub, testing on GitHub'),
    page=('the page of a mod', 'recipes 6'),
    skill=('changing the skills themselves', 'publishing skill for other'),
)


CODE = dict(  # what to copy from, for each kind of work: look with "code FILE" before opening it
    scenario='starter/mod/engine.xs, starter/mod/extras.xs',
    shop='starter/mod/engine.xs',
    hero='starter/mod/extras.xs',
    places='starter/mod/extras.xs',
    bots='starter/mod/extras.xs',
    abilities='starter/mod/extras.xs, starter_data/abilities.py',
    balance='tools/battle.py, tools/levels.py, tools/measure.py',
    data='starter_data/change.py, starter_data/sprites.py, starter_data/abilities.py',
    draw='art/things.py (an example of everything), art/wear.py, art/houses.py, art/beasts.py, art/effects.py',
    pictures='starter_data/sprites.py',
    shots='art/shots.py, starter_data/sprites.py',
    icons='starter_data/sprites.py',
    ground='art/ground.py',
    randommap='starter_map/map.rms, starter_map/make.py, tools/rms_check.py',
    maprules='starter_map/rules.xs',
    test='tools/record.py, starter/sim/readlog.py',
    publish='tools/check_mod.py',
)


def guide(name):
    return next((os.path.join(H, p) for p in FILES[name] if os.path.exists(os.path.join(H, p))), None)


def parts(name):
    """[(level, heading, text)] of a guide. The text of a part ends where the next heading begins, whatever its level"""
    p = guide(name)
    if not p:
        return []
    L, code = [[1, '', []]], False
    for line in open(p, encoding='utf-8').read().split('\n'):
        code ^= line.startswith('```')
        m = None if code else re.match(r'(#{1,4}) (.*)', line)
        if m:
            L.append([len(m.group(1)), m.group(2), []])
        else:
            L[-1][2].append(line)
    return [(a, b, '\n'.join(c).strip('\n')) for a, b, c in L]


def choose(name, want):
    """the numbers of the parts that belong to "9", "9.3" or a word of the heading, with everything below them"""
    P, out = parts(name), []
    number = re.fullmatch(r'\d+(\.\d+)?', want)
    for i, (level, head, _) in enumerate(P):
        if level > 1 and (re.match(re.escape(want) + r'(\.? |$)', head) if number else want.lower() in head.lower()):
            out.append(i)
            for j in range(i + 1, len(P)):
                if P[j][0] <= level:
                    break
                out.append(j)
            break
    return out


def collect(wishes):
    L, seen = [], set()
    for name, want in wishes:
        P = parts(name)
        for i in choose(name, want):
            if (name, i) not in seen and (P[i][2] or P[i][0] < 3):
                seen.add((name, i))
                L.append((name, P[i][1], P[i][2]))
    return L


def show(L):
    size = 0
    for k, (name, head, text) in enumerate(L):
        t = f'\n## {name}: {head}\n\n{text}' if text else f'\n## {name}: {head}'
        if size and size + len(t) > FULL:
            rest = ' '.join(f'{n} {h.split(" ")[0].rstrip(".")}' if h[:1].isdigit() else f'{n} "{h}"' for n, h, _ in L[k:])
            print(f'\nThe answer is full. The rest: python3 {ME} part {rest}')
            return
        size += len(t)
        print(t)


def wishes(text):
    return [tuple(x.split(' ', 1)) for x in text.split(', ')]


def table():
    print('python3 ' + ME + ' for <work> [more work]\n')
    for k, (what, text) in JOBS.items():
        n = sum(len(t) for _, _, t in collect(wishes(text)))
        if n:
            print(f'{k:10} {what} ({max(100, int(round(n / 4, -2)))} tokens)')


def words(args):
    """without their endings, so that "beams" finds "beam" and "hanging" finds "hang" """
    L = []
    for w in ' '.join(a for a in args if a != 'all').lower().split():
        L.append(next((w[: -len(e)] for e in ('ing', 'ies', 'ed', 'es', 's') if w.endswith(e) and len(w) - len(e) > 2), w))
    return L


def fits(text, W):
    text = text.lower()
    return all(w in text for w in W)


def functions(path):
    """(name with its arguments, what it is for) of everything a file of code holds"""
    text = open(path, encoding='utf-8', errors='replace').read()
    if path.endswith('.py'):
        for n in ast.walk(ast.parse(text)):
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                doc = (ast.get_docstring(n) or '').split('\n')[0]
                yield (f'{n.name}({ast.unparse(n.args)})' if isinstance(n, ast.FunctionDef) else f'class {n.name}'), doc, n.lineno
        return
    lines = text.split('\n')
    for i, line in enumerate(lines):
        m = re.match(
            r'(?:inline |static |extern "C" )*((?:void|int|float|bool|string|vector|double|auto|rule|struct)\b[^;={]*?\w+\s*(?:\([^{;]*\))?)\s*(?:\{|$|active|inactive|minInterval)',
            line,
        )
        if m and not line.startswith((' ', '\t')) and len(m.group(1)) > 5:
            doc, j = [], i - 1
            while j >= 0 and lines[j].startswith('//'):
                doc.insert(0, lines[j].lstrip('/ '))
                j -= 1
            more = re.search(r'//\s*(.*)', line)
            yield m.group(1).strip(), ' '.join(doc) or (more.group(1) if more else ''), i + 1


def sources():
    L = [p for q in ('*.py', 'art/*', 'tools/*', 'starter/*/*', 'starter_data/*') for p in glob.glob(os.path.join(H, q))]
    leave = ('constants.xs', 'make_public.py', 'make_directory.py', 'push_public.py', 'pack.py', 'ask.py', 'learn.py', 'save_to_github.py')
    return sorted({p for p in L if p.endswith(('.py', '.xs', '.hpp', '.cpp')) and os.path.basename(p) not in leave})


def constants():
    p = os.path.join(H, 'starter/ref/constants.xs')
    return re.findall(r'extern const \w+ (c\w+) = ([^;]+);', open(p, encoding='utf-8').read()) if os.path.exists(p) else []


def some(L, n, all_):
    for x in L if all_ else L[:n]:
        print(x)
    if len(L) > n and not all_:
        print(f'and {len(L) - n} more: another word makes the list shorter, "all" shows everything')


def near(line, W):
    """a long passage only around the first word that was looked for. The place in front of it says where the rest stands"""
    line = line.strip()
    if len(line) < 700:
        return line
    i = min((k for k in (line.lower().find(w) for w in W) if k >= 0), default=0)
    a, b = max(0, i - 220), min(len(line), i + 420)
    return (
        ('... ' if a else '')
        + line[line.find(' ', a) + 1 if a else 0 : line.rfind(' ', a, b) if b < len(line) else b]
        + (' ...' if b < len(line) else '')
    )


def place(name, head):
    return f'{name} {head.split(" ")[0].rstrip(".") if head[:1].isdigit() else head}'


def find(args):
    W, all_ = words(args), 'all' in args
    L = []
    for name in FILES:
        for level, head, text in parts(name):
            if W and fits(head, W):
                L.append((0, f'[{name}] a whole part: {head}'))
            for line in text.split('\n'):
                if line.strip() and fits(line, W):
                    n = sum(bool(re.search(r'\b' + re.escape(w), line.lower())) for w in W)
                    L.append((len(W) - n + 1, f'[{place(name, head)}] {near(line, W)}'))
    L = [x for _, x in sorted(L, key=lambda x: x[0])]
    if not L and len(W) > 1:  # no line has all the words: those that have the most of them
        A = [
            (sum(w in x.lower() for w in W), f'[{place(name, head)}] {near(x, W)}')
            for name in FILES
            for _, head, text in parts(name)
            for x in text.split('\n')
        ]
        most = max(n for n, _ in A)
        if most:
            print(f'No line has all these words. With {most} of them:')
            L = [x for n, x in A if n == most]
    C = [
        f'{os.path.relpath(p, H)}:{n} {name[:150]}' + (f'  # {doc[:200]}' if doc else '')
        for p in sources()
        for name, doc, n in functions(p)
        if fits(name + ' ' + doc, W)
    ]
    if L:
        some(L, 12, all_)
    if C:
        print('\nIn the code:')
        some(C, 8, all_)
    if not L and not C:
        print('Nobody has written anything about that yet. Try fewer or other words')


def inside(W):
    """lines of code with all the words, and the function they stand in"""
    for p in sources():
        F = sorted((n, name) for name, _, n in functions(p))
        for i, line in enumerate(open(p, encoding='utf-8', errors='replace'), 1):
            if fits(line, W):
                name = next((name.split('(')[0].split(' ')[-1] for n, name in reversed(F) if n <= i), '')
                yield f'{os.path.relpath(p, H)}:{i}' + (f' in {name}' if name else '') + f': {line.strip()[:220]}'


def code(args):
    if args and os.path.exists(os.path.join(H, args[0])):
        for name, doc, n in functions(os.path.join(H, args[0])):
            print(f'{n:5} {name[:170]}' + (f'\n        {doc[:260]}' if doc else ''))
        return
    W = words(args)
    L = [
        f'{os.path.relpath(p, H)}:{n} {name[:170]}' + (f'  # {doc[:220]}' if doc else '')
        for p in sources()
        for name, doc, n in functions(p)
        if fits(name + ' ' + doc, W)
    ]
    some(L or list(inside(W)) or ['No code has these words'], 25, 'all' in args)


def xs(args):
    W, all_, L = words(args), 'all' in args, []
    p = os.path.join(H, 'ref/functions.txt')
    if os.path.exists(p):
        L = [x for x in open(p, encoding='utf-8').read().split('\n') if '(' in x and fits(x, W)]
    notes = [x.strip('| ') for _, _, t in parts('functions') for x in t.split('\n') if x.startswith('| ') and '(' in x and fits(x, W)]
    some(sorted(L, key=lambda x: not fits(x.split('(')[0], W)), 15, all_)
    if notes:
        print('\nUsed in mods, with what we learned:')
        some(notes, 12, all_)
    C = [f'{k} = {v}' for k, v in constants() if fits(k, W)]
    if C:
        print('\nConstants: ' + ', '.join(C if all_ else C[:40]) + (f', and {len(C) - 40} more, add "all"' if len(C) > 40 and not all_ else ''))
    if not L and not notes and not C:
        print('No function and no constant has these words')


def trigger(args):
    import inspect

    try:
        from AoE2ScenarioParser.objects.support.new_condition import NewConditionSupport
        from AoE2ScenarioParser.objects.support.new_effect import NewEffectSupport
    except ImportError:
        sys.exit('needs: pip install AoE2ScenarioParser')
    W = words(args)
    for what, C in (('effects: trigger.new_effect.', NewEffectSupport), ('conditions: trigger.new_condition.', NewConditionSupport)):
        L = [m for m in dir(C) if not m.startswith('_') and m != 'none']
        hit = [m for m in L if fits(m.replace('_', ' '), W)] if W else []
        if not W:
            print(what + ' ' + ', '.join(L) + '\n')
        for m in hit:
            print(f'{what[:-1].split(": ")[1]}.{m}({", ".join(k for k in inspect.signature(getattr(C, m)).parameters if k != "self")})')
    if not W:
        print(f'With a word it shows the arguments: python3 {ME} trigger modify attribute')


def ids(args):
    all_ = 'all' in args
    names = {}
    try:
        from AoE2ScenarioParser.datasets.buildings import BuildingInfo
        from AoE2ScenarioParser.datasets.heroes import HeroInfo
        from AoE2ScenarioParser.datasets.other import OtherInfo
        from AoE2ScenarioParser.datasets.techs import TechInfo
        from AoE2ScenarioParser.datasets.terrains import TerrainId
        from AoE2ScenarioParser.datasets.units import UnitInfo

        for title, info in (
            ('units', UnitInfo),
            ('buildings', BuildingInfo),
            ('heroes', HeroInfo),
            ('other things', OtherInfo),
            ('technologies', TechInfo),
        ):
            names[title] = {x.name.replace('_', ' ').lower(): x.ID for x in info}
        names['ground'] = {x.name.replace('_', ' ').lower(): x.value for x in TerrainId}
    except ImportError:
        C = json.load(open(os.path.join(H, 'ref/combat.json')))
        names['units'] = {v['name'].lower(): int(k) for k, v in C.items() if 'name' in v}
        print('(only the units of the technology tree. pip install AoE2ScenarioParser brings heroes, buildings, things and technologies)')
    sounds = sorted(set(json.load(open(os.path.join(H, 'ref/sound_events.json')))))

    def look(W):
        n = 0
        for title, d in names.items():
            L = sorted((k for k in d if fits(k, W)), key=len)
            n += len(L)
            if L:
                more = f', and {len(L) - 20} more, add "all"' if len(L) > 20 and not all_ else ''
                print(f'{title}: ' + ', '.join(f'{d[k]} {k}' for k in (L if all_ else L[:20])) + more)
        S = [x for x in sounds if fits(x.replace('_', ' '), W)]
        C = [f'{k} = {v}' for k, v in constants() if fits(re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', k), W)]
        if S:
            print('sounds: ' + ', '.join(S))
        if C:
            print('constants: ' + ', '.join(C if all_ else C[:20]))
        return n + len(S) + len(C)

    W = words(args)
    found = look(W) or (len(W) > 1 and sum(look([w]) for w in W))  # nothing has all the words: then one after the other
    if not found:
        print('No such name. "python3 ' + ME + ' unit WORD" also knows the short internal names of the data file')


def data(args):
    sys.path.insert(0, os.path.join(H, 'starter_data'))
    import lookup

    dat = [a for a in args if a.lower().endswith('.dat')]
    last = os.path.join(lookup.STORE, 'last.txt')
    if dat or os.environ.get('AOE2_DAT') or os.path.exists(last) and os.path.exists(open(last).read()):
        return lookup.main(dat + [a for a in args if a not in dat])
    print(
        "(The game's data file is not here, so this comes from our own table of the units that can be trained. For everything else give the file once:"
    )
    print(f' python3 {ME} <empires2_x2_p1.dat> unit 38. On the PC it lies in AoE2DE/resources/_common/dat)')
    U, C = (json.load(open(os.path.join(H, 'ref', f))) for f in ('units.json', 'combat.json'))
    if args[0] != 'unit':
        return
    for x in args[1:]:
        L = [x] if x in U else sorted((k for k, v in C.items() if x.lower() in v['name'].lower()), key=lambda k: len(C[k]['name']))
        L = [k for k in L if C[k]['name'].lower() == x.lower()] or L[:6]
        for k in L:
            u, c = U[k], C[k]
            name = lookup.DAMAGE.get
            hits = lambda q: ', '.join(f'{a["Amount"]} {name(a["Class"], "class")} ({a["Class"]})' for a in q if a['Amount']) or '0'
            print(
                f'\n{k} {c["name"]} ({u["internal_name"]}), class {c["cls"]} {lookup.CLASS.get(c["cls"], "")}: health {u["HP"]}, speed {u["Speed"]}, sight {u["LineOfSight"]}, radius {c["radius"]}, population {c["pop"]}'
            )
            print(f'  attack: {hits(u["Attacks"])}. armor: {hits(u["Armours"])}')
            print(
                f'  every {u["ReloadTime"]} s, range {u["MinRange"]} to {u["Range"]}, hits {u["AccuracyPercent"]} %, blast {u["BlastWidth"]}. '
                + 'price: '
                + ', '.join(f'{v} {k}' for k, v in u['Cost'].items())
                + f', {u["TrainTime"]} s'
            )


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    what, rest = args[0], args[1:]
    if what == 'for':
        gone = [a for a in rest if a not in JOBS]
        if not rest or gone:
            if gone:
                print(f'not a kind of work: {", ".join(gone)}\n')
            table()
            return
        show(collect([x for a in rest for x in wishes(JOBS[a][1])]))
        L = dict.fromkeys(x for a in rest for x in CODE.get(a, '').split(', ') if x and os.path.exists(os.path.join(H, x.split(' ')[0])))
        if L:
            print('\nCode to copy from: ' + ', '.join(L) + f'. python3 {ME} code FILE lists what a file holds')
    elif what == 'part':
        L, k = [], 0
        while k < len(rest):
            if rest[k] not in FILES:
                sys.exit(f'{rest[k]} is not a guide. There are: ' + ', '.join(f for f in FILES if guide(f)))
            if k + 1 >= len(rest) or rest[k + 1] in FILES:
                print(f'{rest[k]}: ' + '; '.join(h for _, h, _ in parts(rest[k])[1:]))
                k += 1
                continue
            got = collect([(rest[k], rest[k + 1])])
            if not got:
                print(f'{rest[k]} has no part {rest[k + 1]}. It has: ' + '; '.join(h for _, h, _ in parts(rest[k])[1:]))
            L += got
            k += 2
        show(L)
    elif what in ('find', 'code', 'xs', 'trigger', 'id'):
        if what in ('find', 'id') and not words(rest):
            sys.exit(__doc__)
        dict(find=find, code=code, xs=xs, trigger=trigger, id=ids)[what](rest)
    elif what in ('unit', 'uses', 'task', 'tech', 'effect', 'picture', 'ground', 'nations', 'table'):
        data(args)
    elif what.lower().endswith('.dat') and rest:
        data(args)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
