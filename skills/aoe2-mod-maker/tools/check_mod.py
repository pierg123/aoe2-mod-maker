"""Looks through a finished mod before it is handed over or goes up: python3 tools/check_mod.py <folder in mods/local, or the mod zip> [more of them]

Says what has to be put right, what to look at, and what is fine. It changes nothing. For a data mod with icons give both, the mod and its interface mod.
"""

import io, json, os, re, struct, sys, zipfile

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [H, os.path.join(H, 'starter_data')]
SECRET = re.compile(
    rb'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{40,}|\bsk-[A-Za-z0-9_-]{30,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----|765611\d{11}|[A-Za-z]:(?:\\{1,2}|/)Users(?:\\{1,2}|/)\w+|[\w.+-]+@[\w-]+\.(?:com|net|org|de)\b'
)
OTHERS = re.compile(  # names that belong to somebody else and tend to end up in mods
    r'\b(Warhammer|Space Marines?|Star ?Craft|Warcraft|Zerg|Protoss|Star Wars|Jedi|Star Trek|Klingon|Marvel|Disney|Pok[eé]mon|Nintendo|Zelda|Hogwarts|Middle-earth|Hobbit|Mordor|Game of Thrones|Westeros|Dragonborn|Skyrim|Halo|Fallout|Dalek|Terminator|Alien vs|Predator)\b',
    re.I,
)
TEXT = ('.json', '.txt', '.xs', '.rms', '.per', '.ai', '.xml', '.csv')
VERSION = r'(?<![\d.])\d+\.\d+(?:\.\d+)?(?![\d.]*\d)'


def files(path):
    """name in the mod -> bytes, and the folders that a zip names"""
    if os.path.isdir(path):
        return {os.path.relpath(os.path.join(d, f), path).replace(os.sep, '/'): os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs}, None
    z = zipfile.ZipFile(path)
    return {i.filename: (z, i) for i in z.infolist() if not i.is_dir()}, {i.filename.rstrip('/') for i in z.infolist() if i.is_dir()}


def load(x):
    return open(x, 'rb').read() if isinstance(x, str) else x[0].read(x[1])


def size(x):
    return os.path.getsize(x) if isinstance(x, str) else x[1].file_size


def check(path):
    bad, look, fine = [], [], []
    F, folders = files(path)
    tops = {f.split('/')[0] for f in F}
    if 'info.json' not in F:
        deep = [f for f in F if f.endswith('/info.json')]
        bad.append(f'info.json lies one folder too deep ({deep[0]}): the game finds an empty mod then' if deep else 'info.json is missing')
        return bad, look, fine
    try:
        info = json.loads(load(F['info.json']).decode('utf-8-sig'))
    except ValueError as e:
        bad.append(f'info.json cannot be read: {e}')
        info = {}
    about = f'{info.get("Title", "")} {info.get("Description", "")}'
    for k in ('Title', 'Author', 'Description'):
        if not info.get(k):
            bad.append(f'info.json has no {k}')
    if 'Game Content Usage Rules' not in about:
        bad.append("Microsoft's notice is missing in the description of info.json. The starters write it: NOTICE in build.py or package.py")
    if 'thumbnail.png' not in F:
        bad.append('thumbnail.png is missing')
    else:
        b = load(F['thumbnail.png'])
        if b[:8] != b'\x89PNG\r\n\x1a\n':
            bad.append('thumbnail.png is not a PNG, whatever its name says')
        else:
            w, h = struct.unpack('>II', b[16:24])
            (fine if abs(w / h - 16 / 9) < 0.02 and w >= 800 else look).append(
                f'thumbnail {w} by {h}' + ('' if abs(w / h - 16 / 9) < 0.02 else ', should be 16 to 9, for example 1600 by 900')
            )
    if not tops & {'resources', 'widgetui'}:
        bad.append('neither resources nor widgetui: the mod is empty')
    extra = sorted(tops - {'info.json', 'thumbnail.png', 'resources', 'widgetui'})
    if extra:
        bad.append('does not belong into a mod: ' + ', '.join(extra[:8]))
    odd = [
        f
        for f in F
        if f.lower().endswith(
            ('.py', '.md', '.bat', '.sh', '.zip', '.psd', '.blend', '.log', '.xsdat', '.cpp', '.hpp', '.xz', '.pickle', '.tmp', '.bak')
        )
    ]
    if odd:
        bad.append('sources or leftovers: ' + ', '.join(odd[:8]))
    title = re.sub(r'[\W_]', '', str(info.get('Title', ''))).lower()

    def own(f):  # the name without the title of the mod at its start, because the title may hold such a word itself
        name, k, n = os.path.basename(f), 0, 0
        for c in name:
            if c.isalnum():
                if k == len(title) or c.lower() != title[k]:
                    break
                k += 1
            n += 1
        return name[n:] if k > 5 else name

    test = [
        f
        for f in F
        if re.search(
            r'(?<![a-z])(test|stage|measure|probe|debug)(?![a-z])',
            re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', own(f)),
            re.I,
        )
        and f.endswith(('.aoe2scenario', '.rms', '.rms2'))
    ]
    if test:
        bad.append('maps for testing: ' + ', '.join(os.path.basename(f) for f in test))
    if folders is not None:
        gone = {'/'.join(f.split('/')[:k]) for f in F for k in range(1, f.count('/') + 1)} - folders
        if gone:
            look.append(f'the zip has no entries for {len(gone)} of its folders. Pack it with the build script of the starter')
    if 'widgetui/materials.json' in F:
        look.append(
            'an interface mod with materials.json: while it is on, every multiplayer match hangs on the loading screen. Say so where players read it'
        )
    said = set(re.findall(VERSION, about))
    texts = {f: load(x).decode('utf-8', 'replace') for f, x in F.items() if f.lower().endswith(TEXT) and size(x) < 8e6}
    for f in sorted(x for x in F if x.lower().endswith(('.rms', '.rms2'))):  # random maps
        name = os.path.basename(f)
        if not f.startswith('resources/_common/random-map-scripts/'):
            look.append(f'{name} does not lie in resources/_common/random-map-scripts, where the game looks for random maps')
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import rms_check, tempfile

            with tempfile.TemporaryDirectory() as t:
                q = os.path.join(t, 'map.rms')
                open(q, 'wb').write(load(F[f]))
                b, l, _ = rms_check.check(q, rms_check.load())
            bad += [f'{name}' + (f' line {n}' if n else '') + f': {x}' for n, x in b[:8]] + ([f'{name}: {len(b) - 8} more of this kind, see tools/rms_check.py'] if len(b) > 8 else [])
            look += [f'{name}' + (f' line {n}' if n else '') + f': {x}' for n, x in l[:8]] + ([f'{name}: {len(l) - 8} more to look at, see tools/rms_check.py'] if len(l) > 8 else [])
            fine.append(f'{name}: looked through as a random map')
        except (ImportError, SystemExit):
            look.append(f'{name} was not looked through: tools/rms_check.py or ref/rms.json is missing')
        for x in re.findall(r'^\s*#includeXS\s+"?([^"\r\n]+?)"?\s*$', texts.get(f, ''), re.M):
            if 'resources/_common/xs/' + x.strip() not in F:
                bad.append(f'{name} names the script {x.strip()}, which is not in resources/_common/xs of the mod')
        if f.rsplit('.', 1)[0] + '.png' not in F:
            look.append(f'{name} has no picture for the list of maps: a PNG of the same name beside it')
    maps = [f for f in F if f.endswith('.aoe2scenario')]
    if maps:
        try:
            import contextlib, tempfile

            from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
        except ImportError:
            look.append('the maps were not opened. That needs: pip install AoE2ScenarioParser')
            maps = []
    for f in maps:
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'map.aoe2scenario')
            open(p, 'wb').write(load(F[f]))
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    s = AoE2DEScenario.from_file(p)
            except Exception as e:
                bad.append(f'{os.path.basename(f)} cannot be read: {type(e).__name__} {str(e)[:150]}')
                continue
        T = [
            x
            for t in s.trigger_manager.triggers
            for x in [t.name, t.description, t.short_description] + [getattr(e, 'message', '') or '' for e in t.effects]
        ]
        m = s.message_manager
        T += [getattr(m, k, '') or '' for k in ('instructions', 'hints', 'victory', 'loss', 'history', 'scouts')]
        text = '\n'.join(str(x) for x in T)
        texts[f] = text
        n = [len(p) for p in s.unit_manager.units]
        fine.append(f'{os.path.basename(f)}: {len(s.trigger_manager.triggers)} triggers, {sum(n[1:])} units of players, {n[0]} things of nature')
        spoken = '\n'.join(
            ' '.join(re.findall(r'"([^"\n]*)"', x)) if 'void ' in x or 'rule ' in x else x for x in map(str, T)
        )  # of a script only what it says
        v = set(re.findall(VERSION, spoken))
        if said and v and not said & v:
            bad.append(f'{os.path.basename(f)} says version {sorted(v)[:4]}, info.json {sorted(said)}')
        elif said & v:
            fine.append(f'version {", ".join(sorted(said & v))} in the map and in info.json')
        loud = re.findall(r'(?im)^\s*(?:const\s+)?(?:bool|int)\s+\w*(?:TEST|DEBUG)\w*\s*=\s*(?:true|[1-9])', text)
        if loud:
            bad.append(f'{os.path.basename(f)}: a test switch is on: {loud[0].strip()}')
    if not said:
        look.append('no version in the description of info.json')
    for f, t in texts.items():
        for n in sorted({m.group(0) for m in OTHERS.finditer(t)}):
            look.append(f'{f}: "{n}" sounds like a name of somebody else')
    for f, x in F.items():
        if size(x) < 30e6 and not f.endswith(('.sld', '.dds', '.wem', '.bnk')):
            m = SECRET.search(load(x))
            if m:
                bad.append(f'{f} holds something private: {m.group(0)[:40]!r}')
    dat = next((x for f, x in F.items() if f.endswith('empires2_x2_p1.dat')), None)
    if dat:
        try:
            import tempfile

            from lookup import STORE, read

            with tempfile.TemporaryDirectory() as t:
                p = os.path.join(t, 'x.dat')
                open(p, 'wb').write(load(dat))
                d = read(p)
            fine.append(f'data file: {len(d.civs) - 1} nations, {len(d.civs[1].units)} units, {len(d.graphics)} pictures')
            have = {os.path.basename(f)[:-4] for f in F if f.endswith('.sld')}
            own = [g.file_name for g in d.graphics if g and '_own_' in g.file_name and g.file_name not in have]
            if own:
                bad.append(f'{len(own)} pictures are named in the data file and missing in the mod: ' + ', '.join(own[:5]))
        except ImportError:
            look.append('the data file was not opened. That needs: pip install genieutils-py')
        except Exception as e:
            bad.append(f'the data file cannot be read: {type(e).__name__} {str(e)[:150]}')
    try:  # wishes of one's own, for example words that must not appear
        from private_words import wishes

        look += wishes(texts | {'info.json': about})
    except ImportError:
        pass
    total = sum(size(x) for x in F.values())
    fine.append(f'{len(F)} files, {total / 1e6:.1f} MB')
    return bad, look, fine


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    worst = 0
    for path in sys.argv[1:]:
        bad, look, fine = check(path)
        worst += len(bad)
        print(f'\n{path}')
        for title, L in (('PUT RIGHT', bad), ('look at', look), ('fine', fine)):
            for x in L[:30]:
                print(f'  {title}: {x}')
    sys.exit(f'\n{worst} things to put right' if worst else None)
