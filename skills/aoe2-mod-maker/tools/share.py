"""Prepares what was learned about the game at a big milestone, so that the person can pass it on to everybody who uses this skill. Only for people who said yes to that at the beginning, see SKILL.md.

    python3 share.py "Short title" findings.txt [--version 101.103]

findings.txt has one finding in each line, with a mark in front that says how sure it is, and with a few words on how it was seen:

    [game] A unit named with xsSetUnitName keeps its old attack when its type gets a new one. Two riders side by side, one of them named.
    [files] ...        read in the files of the game, not seen in a match
    [guess] ...

It sends nothing. It prints the text and a link to a form on GitHub that is already filled in. The person reads it, changes what they like and sends it themselves. The form is public.
It stops when the text holds something that belongs to the person: a folder of their PC, a Steam number, an e-mail address, a link into a chat."""

import re
import sys
import urllib.parse

REPO = 'pierg123/aoe2-mod-maker'
MARKS = ('[game]', '[files]', '[guess]')
PRIVATE = (
    (r'[A-Za-z]:\\|/home/|/Users/|\\Users\\', 'a folder of a PC'),
    (r'\b7656\d{13}\b', 'a Steam number'),
    (r'[\w.+-]+@[\w-]+\.\w{2,}', 'an e-mail address'),
    (r'claude\.ai/', 'a link into a chat'),
)
args = sys.argv[1:]
version = ''
if '--version' in args:
    k = args.index('--version')
    version = args[k + 1]
    del args[k : k + 2]
if len(args) != 2:
    sys.exit(__doc__)
title = args[0].strip()
lines = [l.strip().lstrip('-* ').strip() for l in open(args[1], encoding='utf-8') if l.strip()]
wrong = [l for l in lines if not l.startswith(MARKS)]
if wrong or not lines:
    sys.exit('Every line needs one of the marks ' + ', '.join(MARKS) + ' in front:\n' + '\n'.join(wrong[:5]))
for l in [title, version] + lines:
    for pattern, thing in PRIVATE:
        if re.search(pattern, l):
            sys.exit(f'This holds {thing}: {l[:120]}\nLeave out everything that belongs to the person. Only what the game does is of use to others.')
text = '\n'.join('- ' + l for l in lines)
form = f'https://github.com/{REPO}/issues/new?template=finding.yml'
fill = lambda **k: form + ''.join(f'&{n}={urllib.parse.quote(v)}' for n, v in k.items() if v)
link = fill(title=title, findings=text, version=version)
print(f'This is what would be sent, {len(lines)} findings. Everybody could read it:\n\n{title}\n\n{text}\n')
if len(link) < 6000:
    print('The form, filled in. Nothing is sent before the person presses the button there:\n' + link)
else:
    print('Too long for a link. The person opens the form, puts the lines above into it and sends it:\n' + fill(title=title, version=version))
