"""Builds the data mod: python3 build.py <the game's own empires2_x2_p1.dat> [folder with the game's icons.json and materials.json from AoE2DE/widgetui]
The folder is only needed for icons of your own.
Always start from the game's own file (AoE2DE/resources/_common/dat), never from the last build. After an update of the game build again.
Writes out/<NAME>/ for mods/local and out/<NAME>_mod.zip, reads the result back and says what has changed."""

import sys, os, json, zipfile, zlib, shutil, collections, hashlib, pickle, subprocess

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
if len(sys.argv) < 2:
    sys.exit(__doc__)
from lookup import read, flat, keep, STORE

if sys.argv[1] == '--read-back':  # started by itself at the end, on a second processor: is the new file whole?
    f, want = read(sys.argv[2]), sys.argv[3]
    sys.exit(0 if hashlib.md5(f.to_bytes()).hexdigest() == want else 'the file does not read back the same')
from genieutils.common import ByteHandler
from genieutils.unit import Unit
from genieutils.versions import Version
from PIL import Image, ImageDraw
from change import NAME, VERSION, AUTHOR, change
import sprites

if not NAME.strip('. ') or set('/\\') & set(NAME):  # NAME becomes a folder in out/ that is emptied and filled again. With '..' that would be the folder above
    raise SystemExit(f'NAME is {NAME!r}. It becomes the name of a folder: no slash, and not only dots or spaces. Nothing was changed')

NOTICE = f'Age of Empires II: Definitive Edition © Microsoft Corporation. {NAME} was created under Microsoft\'s "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft. https://www.xbox.com/en-US/developers/rules'  # Microsoft asks for this wherever a mod is shared


def parts(f):
    """every unit, technology, effect, picture and sound as it stands in the file, to see afterwards what has changed"""
    v = Version(f.version)
    p = {k: [x and x.to_bytes(v) for x in getattr(f, k)] for k in ('techs', 'effects', 'graphics', 'sounds')}
    return p | {'units': [[u and u.to_bytes(v) for u in c.units] for c in f.civs]}


src = sys.argv[1]
new = read(src)
kept = os.path.join(
    STORE, hashlib.md5(open(src, 'rb').read()).hexdigest()[:16] + '.parts.pickle'
)  # the game's own file stays the same from build to build
if os.path.exists(kept):
    old = pickle.load(open(kept, 'rb'))
else:
    old = parts(new)
    keep(kept, old)
change(new)
LISTS = sprites.finish_icons(new, sys.argv[2] if len(sys.argv) > 2 else None, NAME)
root = os.path.join(H, 'out', NAME)
shutil.rmtree(root, ignore_errors=True)
d = os.path.join(root, 'resources/_common/dat')
os.makedirs(d)
out = os.path.join(d, 'empires2_x2_p1.dat')
whole = new.to_bytes()
pack_ = zlib.compressobj(6, zlib.DEFLATED, -15)
open(out, 'wb').write(pack_.compress(whole) + pack_.flush())
check = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--read-back', out, hashlib.md5(whole).hexdigest()])
now = parts(new)


def unit(b):
    h = ByteHandler(memoryview(b))
    h.version = Version(new.version)
    return Unit.from_bytes(h)


D = collections.defaultdict(list)
LOOKS = ('_graphic', 'graphics', 'graphic_id', 'outline_size', 'dead_unit_id', 'icon_id')
fresh = len(now['units'][1]) - len(old['units'][1])
for ci, (a, b) in enumerate(zip(old['units'], now['units'])):
    for i, (u, v) in enumerate(zip(a, b)):
        if u == v:
            continue
        if not u or not v:
            D[(i, unit(u or v).name, 'the whole unit', bool(u), bool(v))].append(ci)
            continue
        u, v = unit(u), unit(v)
        x, y = dict(flat(u)), dict(flat(v))
        for k in sorted(set(x) | set(y)):
            if k.startswith('bird.tasks[') and k not in x:
                if k.endswith('.action_type'):
                    D[(i, v.name, f'new ability, task {y[k]}', '', '')].append(ci)
            elif x.get(k) != y.get(k):
                D[(i, v.name, 'other pictures', '', '') if any(w in k for w in LOOKS) else (i, v.name, k, x.get(k), y.get(k))].append(ci)
for (i, n, k, x, y), c in sorted(D.items(), key=str):
    m = len(set(c))
    print(f'unit {i} {n}: {k}' + (f' {x} -> {y}' if (x, y) != ('', '') else '') + f' in {m} nations' + ('' if m > 5 else f' {sorted(set(c))}'))
if fresh:
    print('new units:', ', '.join(f'{u.id} {u.name}' for u in new.civs[1].units[-fresh:]))
for part in ('techs', 'effects', 'graphics', 'sounds'):
    a, b = old[part], now[part]
    if a != b:
        print(part + ':', sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b)), 'changed')
if not D and not fresh:
    print('no unit has changed')
P = os.path.join(H, 'thumb_src.png')
im = (
    Image.open(P).convert('RGB') if os.path.exists(P) else Image.new('RGB', (1600, 900), (70, 98, 48))
)  # put a picture of your own at thumb_src.png, 1600 by 900
if not os.path.exists(P):
    ImageDraw.Draw(im).text((60, 60), NAME, fill='white', font_size=130)
im.save(os.path.join(root, 'thumbnail.png'), optimize=True)
json.dump(
    dict(Author=AUTHOR, CacheStatus=0, Description=f'{NAME} {VERSION}. {NOTICE}', Title=NAME),
    open(os.path.join(root, 'info.json'), 'w', encoding='utf-8'),
    indent=1,
)
if sprites.TEXTS:  # texts lie in a folder for every language. Only English is written here, copied for all the others
    for lang in ('br', 'de', 'en', 'es', 'fr', 'hi', 'it', 'jp', 'ko', 'ms', 'mx', 'pl', 'ru', 'tr', 'tw', 'vi', 'zh'):
        p = os.path.join(root, 'resources', lang, 'strings/key-value/key-value-modded-strings-utf8.txt')
        os.makedirs(os.path.dirname(p))
        open(p, 'w', encoding='utf-8').write('\n'.join(f'{n} "{t}"'.replace('\n', '\\n') for n, t in sorted(sprites.TEXTS.items())) + '\n')


def put(place, src):
    p = os.path.join(root, place)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copyfile(src, p)


for place, src in sprites.FILES.items():
    put(place, src)
G = new.graphics
have = {os.path.basename(p)[:-4] for p in sprites.FILES if p.endswith('.sld')}
for g in G[len(old['graphics']) :]:  # every new entry needs its file, with the right number of pictures in it
    if not g.file_name and any(d.graphic_id >= 0 for d in g.deltas):
        continue  # made of others, as a gate is of posts and a door
    assert g.file_name in have, f'{g.name}: no file {g.file_name}'
    n = int.from_bytes(open(os.path.join(root, 'resources/_common/drs/graphics', g.file_name + '.sld'), 'rb').read(8)[6:8], 'little')
    w = g.frame_count * g.angle_count
    assert n == w + (g.file_name[:2] in ('u_', 'p_')), f'{g.file_name}: {n} pictures, wanted {w}'  # units and shots have one more at the end


def pack(folder):
    """a zip the way the game wants it, with an entry for every folder"""
    z = zipfile.ZipFile(folder + '_mod.zip', 'w', zipfile.ZIP_DEFLATED)
    fs = sorted(os.path.relpath(os.path.join(d, f), folder).replace(os.sep, '/') for d, _, L in os.walk(folder) for f in L)
    for a in sorted({'/'.join(f.split('/')[:k]) + '/' for f in fs for k in range(1, f.count('/') + 1)}):
        z.writestr(zipfile.ZipInfo(a), '')
    for a in fs:
        z.write(os.path.join(folder, a), a)
    z.close()
    print(os.path.basename(folder) + '_mod.zip', len(fs), 'files', os.path.getsize(folder + '_mod.zip'), 'bytes')


if LISTS:  # the game reads names of pictures only from an interface mod that is switched on, so there is a second, small one
    os.makedirs(os.path.join(root, 'widgetui'), exist_ok=True)
    json.dump(LISTS[0], open(os.path.join(root, 'widgetui/icons.json'), 'w'), indent=1)
    u = root + ' Interface'
    shutil.rmtree(u, ignore_errors=True)
    os.makedirs(u + '/widgetui')
    json.dump(LISTS[1], open(u + '/widgetui/materials.json', 'w'), indent=1)
    shutil.copyfile(os.path.join(root, 'thumbnail.png'), u + '/thumbnail.png')
    json.dump(
        dict(
            Author=AUTHOR,
            CacheStatus=0,
            Description=f'The icons of {NAME} {VERSION}. Has to be switched on together with it. For playing alone: switch it off and restart the game before a multiplayer match, or the match hangs while loading. {NOTICE}',
            Title=NAME + ' Interface',
        ),
        open(u + '/info.json', 'w', encoding='utf-8'),
        indent=1,
    )
    pack(u)
pack(root)
if AUTHOR == 'Your name':
    print('AUTHOR in change.py is still "Your name"')
if check.wait():
    sys.exit('The new data file cannot be used')
print('All read back correctly')
