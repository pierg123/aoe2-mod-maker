"""Packs the whole project into one zip, the project kit. With it a new chat can go on."""

import os, sys, zipfile

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.chdir(R)
sys.path.insert(0, 'mod')
from data import NAME

L = [('kit/README.md', 'README.md'), ('kit/setup.sh', 'setup.sh')] + [('kit/' + f, 'kit/' + f) for f in ('README.md', 'setup.sh', 'make_kit.py')]
for d, ext in (
    ('mod', ('.py', '.xs', '.sh', '.json')),
    ('sim', ('.py', '.sh', '.cpp', '.hpp')),
    ('view', ('.py', '.png')),
    ('ref', ('.xs', '.txt', '.json')),
):
    L += [(f'{d}/{f}', f'{d}/{f}') for f in sorted(os.listdir(d)) if f.endswith(ext)]
os.makedirs('mod/out', exist_ok=True)
out = sys.argv[1] if len(sys.argv) > 1 else f'mod/out/{NAME.replace(" ", "_")}_kit.zip'
z = zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9)
for a, b in L:
    z.write(a, b)
z.close()
n = os.path.getsize(out)
print(out, n, 'bytes', len(L), 'files')
assert n < 4e6, 'over 4 MB: Claude cannot read a bigger file back from an artifact page. Split it'
