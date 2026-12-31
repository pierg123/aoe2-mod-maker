"""Turns engine.xs into one plain XS script without comments. The game's constants go in as numbers, so no name it might not know can stop the script."""

import re, os, sys
import data
from data import *
from pretty import pretty

CON = dict(re.findall(r'const int (\w+)\s*=\s*(-?\d+)', open(os.path.join(HERE, '../ref/constants.xs')).read()))
CAP = {'int': 'Int', 'float': 'Float', 'string': 'String'}
f = lambda v: repr(round(float(v), 4))
SUB = dict(VERNUM=int(''.join(c for c in VERSION if c.isdigit())))
for k, v in vars(data).items():
    if not k.isupper():
        continue
    if isinstance(v, bool):
        SUB[k] = str(v).lower()
    elif isinstance(v, (int, str)):
        SUB[k] = v
    elif isinstance(v, float):
        SUB[k] = f(v)
    elif isinstance(v, tuple) and len(v) == 2 and all(isinstance(a, (int, float)) for a in v):
        SUB[k + 'X'] = f(v[0] + 0.5 * isinstance(v[0], int))
        SUB[k + 'Y'] = f(v[1] + 0.5 * isinstance(v[1], int))  # whole numbers mean the middle of the tile
SUB.update({'FX_' + k: i for i, k in enumerate(FX)}, NFX2=max(2, 2 * NFX))


def lit(t, v):
    if t == 'string':
        assert '%' not in v and '"' not in v and '\n' not in v, v
        return '"' + v + '"'
    return f(v) if t == 'float' else str(int(v))


def expand(src, types):
    """NAME[expr] reads and NAME[expr] = value; writes become engine array calls."""
    out = []
    i = 0
    n = len(src)
    instr = False
    ident = re.compile(r'[A-Za-z_]\w*')

    def match(s, p):
        d = 0
        q = False
        for j in range(p, len(s)):
            c = s[j]
            if c == '"':
                q = not q
            if q:
                continue
            if c == '[':
                d += 1
            if c == ']':
                d -= 1
                if d == 0:
                    return j
        raise SyntaxError(s[p : p + 80])

    while i < n:
        c = src[i]
        if c == '"':
            instr = not instr
        if not instr:
            m = ident.match(src, i) if (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == '_')) else None
            if m:
                name = m.group(0)
                e = m.end()
                if e < n and src[e] == '[':
                    if name not in types:
                        raise SyntaxError('unknown array ' + name + ': ' + src[i : i + 60])
                    j = match(src, e)
                    ix = expand(src[e + 1 : j], types)
                    K = CAP[types[name]]
                    k = j + 1
                    while k < n and src[k] == ' ':
                        k += 1
                    if k < n and src[k] == '=' and src[k + 1] != '=':
                        prev = ''.join(out).rstrip()[-4:]
                        assert prev[-1:] in ';{})' or prev == 'else', src[i - 40 : i + 60]
                        q = False
                        z = k + 1
                        while src[z] != ';' or q:
                            if src[z] == '"':
                                q = not q
                            z += 1
                        out.append(f'xsArraySet{K}({name}, {ix}, {expand(src[k + 1:z].strip(), types)})')
                        i = z
                        continue
                    out.append(f'xsArrayGet{K}({name}, {ix})')
                    i = j + 1
                    continue
                out.append(name)
                i = e
                continue
        out.append(c)
        i += 1
    return ''.join(out)


def generate():
    src = open(os.path.join(HERE, 'engine.xs')).read()
    src = re.sub(r'^@(int|float|string) ', r'\\\1 ', src, flags=re.M)
    src = re.sub(r'@([A-Z][A-Z0-9_]*)@', lambda m: str(SUB[m.group(1)]), src)
    arrs = re.findall(r'^\\(int|float|string) (\w+) (\S+) (.+)$', src, re.M)
    src = re.sub(r'^\\.*\n', '', src, flags=re.M)
    types = {n: t for n, (t, _) in TABLES.items()}
    types.update({n: t for t, n, _, _ in arrs})
    assert len(types) == len(TABLES) + len(arrs), 'an array name is used twice'
    body = [f'{n} = xsArrayCreate{CAP[t]}({size}, {d}, "{FILE}_{n}");' for t, n, size, d in arrs] + [
        f'{n} = xsArrayCreate{CAP[t]}({len(v)}, {dict(int="0", float="0.0", string=chr(34) * 2)[t]}, "{FILE}_{n}");' for n, (t, v) in TABLES.items()
    ]
    body += [f'xsArraySet{CAP[t]}({n}, {i}, {lit(t, x)});' for n, (t, v) in TABLES.items() for i, x in enumerate(v) if x not in ('', 0)]
    ch = [body[i : i + 70] for i in range(0, len(body), 70)]
    fn = [f'void init{i}() {{\n' + '\n'.join(c) + '\n}' for i, c in enumerate(ch)] + [
        'void initTables() {\n' + '\n'.join(f'init{i}();' for i in range(len(ch))) + '\n}'
    ]
    code = expand(re.sub(r'//[^\n]*', '', src), types)
    code = re.sub(r'\bc[A-Z]\w+', lambda m: CON[m.group(0)] if m.group(0) in CON else m.group(0), code)
    left = [x for x in set(re.findall(r'\bc[A-Z]\w+', re.sub(r'"[^"]*"', '', code))) if x not in types]
    code = '\n'.join(l.strip() for l in code.split('\n') if l.strip())
    return pretty(''.join(f'int {n} = -1;\n' for n in types) + '\n'.join(fn) + '\n' + code + '\n'), left


if __name__ == '__main__':
    x, left = generate()
    open(os.path.join(HERE, FILE + '.xs'), 'w').write(x)
    print(len(x), 'bytes', x.count('\n'), 'lines', 'names left:', left)
