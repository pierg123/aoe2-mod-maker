"""The mod folder and its zip, as the game wants them: info.json, thumbnail.png (must be a PNG) and resources."""

import json, os, zipfile, shutil
from PIL import Image, ImageDraw
from data import NAME, VERSION, AUTHOR

if not NAME.strip('. ') or set('/\\') & set(NAME):  # NAME becomes a folder in out/ that is emptied and filled again. With '..' that would be the folder above
    raise SystemExit(f'NAME is {NAME!r}. It becomes the name of a folder: no slash, and not only dots or spaces. Nothing was changed')

NOTICE = f'Age of Empires II: Definitive Edition © Microsoft Corporation. {NAME} was created under Microsoft\'s "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft. https://www.xbox.com/en-US/developers/rules'  # Microsoft asks for this wherever a mod is shared
H = os.path.dirname(os.path.abspath(__file__))
os.chdir(H)
os.makedirs('out', exist_ok=True)
P = '../view/thumb_src.png'
if os.path.exists(P):
    im = Image.open(P).convert('RGB')
else:
    im = Image.new('RGB', (1024, 576), (70, 98, 48))
    ImageDraw.Draw(im).text((40, 40), NAME, fill='white', font_size=90)  # put a picture of your own at view/thumb_src.png, 1024 by 576
im.save('out/thumbnail.png', optimize=True)
json.dump(
    dict(Author=AUTHOR, CacheStatus=0, Description=f'{NAME} {VERSION}. {NOTICE}', Title=NAME), open('out/info.json', 'w', encoding='utf-8'), indent=1
)
f = NAME + '.aoe2scenario'
root = 'out/' + NAME
shutil.rmtree(root, ignore_errors=True)
os.makedirs(root + '/resources/_common/scenario')
shutil.copy('out/info.json', root)
shutil.copy('out/thumbnail.png', root)
shutil.copy('out/' + f, root + '/resources/_common/scenario/')
z = zipfile.ZipFile(f'out/{NAME}_mod.zip', 'w', zipfile.ZIP_DEFLATED)
for a in ('resources/', 'resources/_common/', 'resources/_common/scenario/'):
    z.writestr(zipfile.ZipInfo(a), '')
art = (
    sorted(x for x in os.listdir('art') if x.endswith('.sld')) if os.path.isdir('art') else []
)  # pictures of your own take the place of the game's files of the same name
if art:
    d = 'resources/_common/drs/graphics/'
    os.makedirs(root + '/' + d)
    for a in ('resources/_common/drs/', d):
        z.writestr(zipfile.ZipInfo(a), '')
    for a in art:
        shutil.copy('art/' + a, root + '/' + d)
        z.write('art/' + a, d + a)
z.write('out/info.json', 'info.json')
z.write('out/thumbnail.png', 'thumbnail.png')
z.write('out/' + f, 'resources/_common/scenario/' + f)
z.close()
assert zipfile.ZipFile(f'out/{NAME}_mod.zip').testzip() is None
if AUTHOR == 'Your name':
    print('AUTHOR in data.py is still "Your name"')
print(f'{NAME}_mod.zip', os.path.getsize(f'out/{NAME}_mod.zip'), 'bytes')
