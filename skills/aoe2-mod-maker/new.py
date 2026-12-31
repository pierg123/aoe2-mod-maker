"""Starts a new mod from the starters:

python3 new.py "Name of the Mod" <new folder> ["Author"]            a scenario mod: a map with rules of its own
python3 new.py "Name of the Mod" <new folder> ["Author"] --data     a data mod: units, looks, prices, nations for normal matches. Brings the folder art/ for drawing
"""

import datetime
import os
import re
import shutil
import sys

data = '--data' in sys.argv
args = [a for a in sys.argv[1:] if a != '--data']
if len(args) < 2:
    sys.exit(__doc__)
name, folder = args[0], os.path.abspath(args[1])
here = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(folder):
    sys.exit(folder + ' exists already')
if not re.fullmatch(r'[A-Za-z0-9 ]+', name):
    sys.exit('letters, digits and spaces only: the name becomes a file name')

leave = shutil.ignore_patterns('out', '__pycache__', '*.inc', 'play', 'lint.txt', 'starter.xs', 'units.csv')
shutil.copytree(os.path.join(here, 'starter_data' if data else 'starter'), folder, ignore=leave)
if data:
    shutil.copytree(os.path.join(here, 'art'), os.path.join(folder, 'art'), ignore=leave)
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


text = change('change.py' if data else 'mod/data.py', settings)
author = re.search(r"\bAUTHOR = '([^']*)'", text).group(1)
today = datetime.date.today().strftime('%d %B %Y').lstrip('0')
change('README.md' if data else 'kit/README.md', lambda t: t.replace('{NAME}', name).replace('{AUTHOR}', author).replace('{DATE}', today))
if data:
    print(
        'made',
        folder,
        '- next, in that folder: python3 art/make.py captain look, then write change.py and run python3 build.py <the game\'s empires2_x2_p1.dat> <folder with its widgetui files>',
    )
else:
    print('made', folder, '- next, in that folder: bash kit/setup.sh && bash mod/go.sh && bash sim/mk.sh && (cd sim && ./play 1)')
