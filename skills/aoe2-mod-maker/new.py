"""Starts a new mod from the starters:

python3 new.py "Name of the Mod" <new folder> ["Author"]            a scenario mod: a map with rules of its own
python3 new.py "Name of the Mod" <new folder> ["Author"] --data     a data mod: units, looks, prices, nations for normal matches. Brings the folder art/ for drawing
python3 new.py "Name of the Map" <new folder> ["Author"] --map      a random map: land, woods and towns made anew for every match, with its picture and, if wanted, rules of its own
"""

import datetime
import os
import re
import shutil
import sys

data = '--data' in sys.argv
rmap = '--map' in sys.argv
args = [a for a in sys.argv[1:] if a not in ('--data', '--map')]
if len(args) < 2:
    sys.exit(__doc__)
name, folder = args[0], os.path.abspath(args[1])
here = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(folder):
    sys.exit(folder + ' exists already')
if not re.fullmatch(r'[A-Za-z0-9 ]+', name):
    sys.exit('letters, digits and spaces only: the name becomes a file name')

IGNORE = '''# made by the scripts
out/
__pycache__/
*.pyc
*.inc
sim/play
mod/lint.txt
units.csv
# files of the game. They belong to Microsoft
empires2_x2_p1.dat
icons.json
materials.json
'''
leave = shutil.ignore_patterns('out', '__pycache__', '*.inc', 'play', 'lint.txt', 'starter.xs', 'units.csv')
shutil.copytree(os.path.join(here, 'starter_map' if rmap else 'starter_data' if data else 'starter'), folder, ignore=leave)
if rmap:  # the checker and what it knows go along, so that the map can be built anywhere
    os.makedirs(os.path.join(folder, 'tools'))
    os.makedirs(os.path.join(folder, 'ref'))
    shutil.copy(os.path.join(here, 'tools', 'rms_check.py'), os.path.join(folder, 'tools'))
    shutil.copy(os.path.join(here, 'ref', 'rms.json'), os.path.join(folder, 'ref'))
if data:
    shutil.copytree(os.path.join(here, 'art'), os.path.join(folder, 'art'), ignore=leave)
    os.makedirs(os.path.join(folder, 'ref'))
    for f in ('starter/ref/constants.xs', 'ref/combat.json'):  # names for lookup.py
        shutil.copy(os.path.join(here, f), os.path.join(folder, 'ref'))
for d, _, files in os.walk(folder):  # the starter may lie in a read-only place
    os.chmod(d, 0o755)
    for f in files:
        os.chmod(os.path.join(d, f), 0o644)


def change(path, what):
    path = os.path.join(folder, path)
    text = what(open(path, encoding='utf-8').read())
    open(path, 'w', encoding='utf-8').write(text)
    return text


def settings(text):
    text = re.sub(r"^NAME = '[^']*'", lambda m: f'NAME = {name!r}', text, count=1, flags=re.M)
    text = text.replace("FILE = 'starter'", f"FILE = {re.sub('[^a-z0-9]', '', name.lower())!r}")
    if len(args) > 2:
        text = re.sub(r"\bAUTHOR = '[^']*'", lambda m: f'AUTHOR = {args[2]!r}', text, count=1)
    return text


text = change('make.py' if rmap else 'change.py' if data else 'mod/data.py', settings)
author = re.search(r"\bAUTHOR = '([^']*)'", text).group(1)
today = datetime.date.today().strftime('%d %B %Y').lstrip('0')
open(os.path.join(folder, '.gitignore'), 'w', encoding='utf-8').write(IGNORE)  # for those who want the mod on GitHub
if not data and not rmap:  # the notes lie in kit/, GitHub shows only what lies at the top
    front = (
        f'# {name}\n\nA mod for Age of Empires II: Definitive Edition by {author}. How to change, build and test it: [kit/README.md](kit/README.md)\n'
    )
    open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8').write(front)
change('README.md' if data or rmap else 'kit/README.md', lambda t: t.replace('{NAME}', name).replace('{AUTHOR}', author).replace('{DATE}', today))
if rmap:
    print('made', folder, '- next, in that folder: python3 make.py, then change map.rms. How a map is written: python3 tools/ask.py for randommap')
elif data:
    print(
        'made',
        folder,
        '- next, in that folder: python3 art/make.py captain look, then write change.py and run python3 build.py <the game\'s empires2_x2_p1.dat> <folder with its widgetui files>',
    )
else:
    print('made', folder, '- next, in that folder: bash kit/setup.sh && bash mod/go.sh && bash sim/mk.sh && (cd sim && ./play 1)')
