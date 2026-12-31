"""Rewrites the finished script in the plainest style the game's parser is known to accept:
one statement per line, braces everywhere, brackets around every mixed expression, and while loops only
(the same constructs as a script that already runs in the live game)."""

import re

TY = {'int', 'float', 'bool', 'string', 'vector', 'void'}
PR = {'||': 1, '&&': 2, '==': 3, '!=': 3, '<': 4, '>': 4, '<=': 4, '>=': 4, '+': 5, '-': 5, '*': 6, '/': 6, '%': 6}
TOK = re.compile(r'"(?:\\.|[^"\\])*"|\d+\.\d+|\d+|[A-Za-z_]\w*|==|!=|<=|>=|&&|\|\||[^\s\w]')


class P:
    def __init__(s, t):
        s.t = t
        s.i = 0
        s.names = []
        s.loops = []

    def pk(s, k=0):
        return s.t[s.i + k] if s.i + k < len(s.t) else ''

    def eat(s, x=None):
        v = s.t[s.i]
        assert x is None or v == x, (x, s.t[max(0, s.i - 12) : s.i + 6])
        s.i += 1
        return v

    def simple(s, b):
        return re.fullmatch(r'\w+(\(.*\))?', b) is not None

    # expressions come back as (text, operator or None)
    def atom(s):
        v = s.eat()
        if v == '(':
            e = s.expr()
            s.eat(')')
            return e
        if v == '-':
            assert re.match(r'\d', s.pk()), ('minus before a name', s.t[s.i - 6 : s.i + 4])
            return '-' + s.eat(), None
        if s.pk() == '(' and re.match(r'[A-Za-z_]', v):
            s.eat('(')
            a = []
            while s.pk() != ')':
                a.append(s.expr()[0])
                if s.pk() == ',':
                    s.eat()
            s.eat(')')
            return f'{v}({", ".join(a)})', None
        return v, None

    def expr(s, p=0):
        a = s.atom()
        while s.pk() in PR and PR[s.pk()] > p:
            o = s.eat()
            b = s.expr(PR[o])
            # a left-hand run of the same + && || needs no brackets; everything else that is itself an operation gets them
            l = a[0] if a[1] is None or (a[1] == o and o in ('+', '&&', '||')) else f'({a[0]})'
            r = b[0] if b[1] is None else f'({b[0]})'
            a = (f'{l} {o} {r}', o)
        return a

    def block(s, d):
        if s.pk() == '{':
            s.eat()
            o = []
            while s.pk() != '}':
                o += s.stmt(d)
            s.eat()
            return o
        return s.stmt(d)

    def stmt(s, d):
        I = '    ' * d
        v = s.pk()
        if v == '{':
            return s.block(d)
        if v == 'if':
            s.eat()
            s.eat('(')
            c = s.expr()[0]
            s.eat(')')
            o = [f'{I}if ({c}) {{'] + s.block(d + 1) + [I + '}']
            while s.pk() == 'else':
                s.eat()
                if s.pk() == 'if':
                    s.eat()
                    s.eat('(')
                    c = s.expr()[0]
                    s.eat(')')
                    o += [f'{I}else if ({c}) {{'] + s.block(d + 1) + [I + '}']
                else:
                    o += [I + 'else {'] + s.block(d + 1) + [I + '}']
                    break
            return o
        if v == 'while':
            s.eat()
            s.eat('(')
            c = s.expr()[0]
            s.eat(')')
            return [f'{I}while ({c}) {{'] + s.block(d + 1) + [I + '}']
        if v == 'for':
            s.eat()
            s.eat('(')
            n = s.eat()
            s.eat('=')
            a = s.expr()[0]
            s.eat(';')
            o = s.eat()
            b = s.expr()[0]
            s.eat(')')
            assert o == '<', o
            if n not in s.names:
                s.names.append(n)
                s.loops.append(n)
            return (
                [f'{I}{n} = {a};', f'{I}while ({n} < {b if s.simple(b) else "(" + b + ")"}) {{']
                + s.block(d + 1)
                + [f'{I}    {n} = {n} + 1;', I + '}']
            )
        if v == 'return':
            s.eat()
            if s.pk() == ';':
                s.eat()
                return [I + 'return;']
            e = s.expr()[0]
            s.eat(';')
            return [f'{I}return ({e});']
        if v in TY:
            s.eat()
            n = s.eat()
            assert n not in s.names, ('declared twice or after a loop used it', n)
            s.names.append(n)
            s.eat('=')
            e = s.expr()[0]
            s.eat(';')
            return [f'{I}{v} {n} = {e};']
        if s.pk(1) == '=':
            n = s.eat()
            s.eat('=')
            e = s.expr()[0]
            s.eat(';')
            return [f'{I}{n} = {e};']
        e = s.expr()
        s.eat(';')
        assert e[1] is None, e
        return [f'{I}{e[0]};']

    def top(s):
        o = []
        while s.i < len(s.t):
            c = ''
            while s.pk() in ('const', 'extern'):
                c += s.eat() + ' '
            if s.pk() == 'rule':  # a block the engine runs by itself
                s.eat()
                o += [f'rule {s.eat()}']
                while s.pk() != '{':
                    o.append('    ' + s.eat())
                s.names = []
                s.loops = []
                body = s.block(1)
                assert not s.loops
                o += ['{'] + body + ['}']
                continue
            ty = s.eat()
            n = s.eat()
            assert ty in TY, (ty, n)
            if s.pk() == '(':
                s.eat()
                a = []
                while s.pk() != ')':
                    t2 = s.eat()
                    n2 = s.eat()
                    s.eat('=')
                    a.append(f'{t2} {n2} = {s.expr()[0]}')
                    if s.pk() == ',':
                        s.eat()
                s.eat(')')
                s.names = [x.split()[1] for x in a]
                s.loops = []
                body = s.block(1)
                o += [f'{ty} {n}({", ".join(a)}) {{'] + [f'    int {x} = 0;' for x in s.loops] + body + ['}']
            else:
                s.eat('=')
                e = s.expr()[0]
                s.eat(';')
                o.append(f'{c}{ty} {n} = {e};')
        return o


def pretty(src):
    out = '\n'.join(P(TOK.findall(src)).top()) + '\n'
    assert 'for (' not in out
    return out
