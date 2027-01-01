"""Builds the map as a mod that the game can load: python3 make.py

out/<NAME>/ is the mod folder, out/<NAME>_mod.zip the same as one file. Change map.rms (the map), rules.xs (rules it may bring
along) and the settings below. The map is looked through first; nothing is built while something has to be put right.
"""

import hashlib, json, math, os, random, re, shutil, sys, zipfile
from PIL import Image, ImageDraw

NAME = 'Starter Map'  # letters, digits and spaces: it becomes the name of the mod, of the file and the name in the list of maps
AUTHOR = 'Your name'
VERSION = '1.0'
ABOUT = 'Open land for two to eight players, with woods, hills and ponds.'
SWITCHES = []  # switches of map.rms that are on: 'WALLED', 'RICH', 'NO_PONDS', and your own
XS = False  # True: the map brings rules.xs along. The game sends it to everybody in a lobby
ICON = dict(ground=(86, 132, 54), wood=(34, 84, 38), water=(52, 104, 168), players=6)  # the little picture in the list of maps

H = os.path.dirname(os.path.abspath(__file__))
NOTICE = f'Age of Empires II: Definitive Edition © Microsoft Corporation. {NAME} was created under Microsoft\'s "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft.'


def icon(path, size=420):
    """the map as a small picture: the shape of the map on the screen, woods, ponds, the towns. Its corners stay clear"""
    r = random.Random(int(hashlib.md5(NAME.encode()).hexdigest(), 16))
    big = size * 2  # drawn twice as large and made smaller, for smooth edges
    flat = Image.new('RGBA', (big, big), ICON['ground'] + (255,))
    d = ImageDraw.Draw(flat)
    for colour, n, a, b in ((ICON['wood'], 26, 0.05, 0.11), (ICON['water'], 0 if 'NO_PONDS' in SWITCHES else 5, 0.03, 0.06)):
        for _ in range(n):
            x, y, w = r.uniform(0.05, 0.95) * big, r.uniform(0.05, 0.95) * big, r.uniform(a, b) * big
            for _ in range(5):  # a few circles side by side make a blob
                q, p = x + r.uniform(-w, w) * 0.6, y + r.uniform(-w, w) * 0.6
                d.ellipse((q - w / 2, p - w / 2, q + w / 2, p + w / 2), fill=colour + (255,))
    n = ICON['players']
    for k in range(n):
        x = big / 2 + math.cos(2 * math.pi * k / n + 0.4) * big * 0.36
        y = big / 2 + math.sin(2 * math.pi * k / n + 0.4) * big * 0.36
        d.ellipse((x - big * 0.07, y - big * 0.07, x + big * 0.07, y + big * 0.07), fill=ICON['ground'] + (255,))  # the clearing of a town
        d.rectangle((x - big * 0.022, y - big * 0.022, x + big * 0.022, y + big * 0.022), fill=(238, 232, 214, 255), outline=(40, 34, 28, 255), width=3)
    # the square map lies on the screen as a flat diamond: turn it by 45 degrees and press it to half its height
    turned = flat.rotate(45, expand=True, resample=Image.BICUBIC)
    turned = turned.resize((big, big // 2), Image.LANCZOS)
    out = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    out.paste(turned, (0, big // 4), turned)
    out.resize((size, size), Image.LANCZOS).save(path, optimize=True)


def checker():
    for p in (os.path.join(H, 'tools'), os.path.join(H, '..', 'tools')):  # in a mod of its own, or inside the toolkit
        if os.path.exists(os.path.join(p, 'rms_check.py')):
            sys.path.insert(0, p)
            import rms_check

            return rms_check
    sys.exit('tools/rms_check.py is missing. It comes with the toolkit')


if __name__ == '__main__':
    if not re.fullmatch(r'[A-Za-z0-9 ]+', NAME):
        sys.exit('NAME: letters, digits and spaces only, it becomes a file name')
    file = re.sub('[^a-z0-9]', '', NAME.lower())
    text = open(os.path.join(H, 'map.rms'), encoding='utf-8').read()
    text = text.replace('NAME_OF_THE_MAP', NAME).replace('VERSION_OF_THE_MAP', VERSION).replace('AUTHOR_OF_THE_MAP', AUTHOR)
    for s in SWITCHES:
        text, n = re.subn(r'/\* #define ' + re.escape(s) + r' \*/', '#define ' + s, text)
        if not n:
            sys.exit(f'map.rms has no switch "/* #define {s} */"')
    rules = f'{file}_rules.xs'
    text = re.sub(r'/\* RULES \*/[^\n]*', f'#includeXS {rules}' if XS else '', text)
    out = os.path.join(H, 'out')
    root = os.path.join(out, NAME)
    shutil.rmtree(root, ignore_errors=True)
    maps = os.path.join(root, 'resources', '_common', 'random-map-scripts')
    os.makedirs(maps)
    path = os.path.join(maps, NAME + '.rms')
    open(path, 'w', encoding='utf-8', newline='\r\n').write(text)
    R = checker()
    bad, look, fine = R.check(path, R.load())
    for title, L in (('PUT RIGHT', bad), ('look at', look)):
        for n, x in L:
            print(f'{title}: ' + (f'line {n} of the finished map: ' if n else '') + x)
    for x in fine:
        print('fine: ' + x)
    if bad:
        shutil.rmtree(root)
        sys.exit(f'{len(bad)} things to put right in map.rms. Nothing was built')
    icon(os.path.join(maps, NAME + '.png'))  # same name as the map, beside it
    if XS:
        os.makedirs(os.path.join(root, 'resources', '_common', 'xs'))
        x = open(os.path.join(H, 'rules.xs'), encoding='utf-8').read().replace('NAME_OF_THE_MAP', NAME)
        open(os.path.join(root, 'resources', '_common', 'xs', rules), 'w', encoding='utf-8').write(x)
    thumb = os.path.join(H, 'thumb_src.png')  # a picture of your own, 1024 by 576, for the page of the mod
    im = Image.open(thumb).convert('RGB') if os.path.exists(thumb) else Image.new('RGB', (1024, 576), ICON['ground'])
    if not os.path.exists(thumb):
        small = Image.open(os.path.join(maps, NAME + '.png')).resize((560, 560))
        im.paste(small, (232, 8), small)
    im.save(os.path.join(root, 'thumbnail.png'), optimize=True)
    json.dump(dict(Author=AUTHOR, CacheStatus=0, Description=f'{NAME} {VERSION}. {ABOUT} {NOTICE}', Title=NAME), open(os.path.join(root, 'info.json'), 'w', encoding='utf-8'), indent=1)
    z = zipfile.ZipFile(os.path.join(out, f'{NAME}_mod.zip'), 'w', zipfile.ZIP_DEFLATED)
    for d, _, files in os.walk(root):
        rel = os.path.relpath(d, root).replace(os.sep, '/')
        if rel != '.':
            z.writestr(zipfile.ZipInfo(rel + '/'), '')
        for f in sorted(files):
            z.write(os.path.join(d, f), f if rel == '.' else f'{rel}/{f}')
    z.close()
    assert zipfile.ZipFile(os.path.join(out, f'{NAME}_mod.zip')).testzip() is None
    if AUTHOR == 'Your name':
        print('AUTHOR in make.py is still "Your name"')
    print(f'\nout/{NAME}/ and out/{NAME}_mod.zip, {os.path.getsize(os.path.join(out, NAME + "_mod.zip"))} bytes.')
    print(f'The folder "{NAME}" goes into mods/local of the game. The map then stands under Map Style: Custom' + (', the rules go along by themselves.' if XS else '.'))
