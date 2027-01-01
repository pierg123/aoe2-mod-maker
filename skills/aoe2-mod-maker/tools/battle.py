"""Lets two armies fight with the real values of the game, many times, and says who wins. For balance: what is a unit worth, is a price fair, does an upgrade pay.

  python3 battle.py "10 Knight" "20 Spearman"                     200 fights on flat ground
  python3 battle.py "10 Knight + 8 Archer" "30 Militia" 500       mixed armies, 500 fights
  python3 battle.py "10 Knight atk+4 arm+2 parm+1 hp+20" "12 Camel Rider"      with upgrades. Also rng+1, spd*1.1, rl*0.9 (reload), acc=100, x=93 to take the number instead of a name
  python3 battle.py names knight                                  how the units are called

Nobody retreats, there are no healers and nobody plays well or badly: it compares units, not players. Hills, walls and formations are left out. Values: ref/units.json (aoe2techtree) and ref/combat.json (sizes, shots,
population, read from the game's data in December 2026). battle.hpp does the fighting: attack and armor classes, reload, wind-up, arrows in flight, misses, bolts that pass through, blasts, bodies that block each other.
ref/traits.json holds what makes the Unique Units special: volleys, charged first blows, dodging and blocking, bleeding, slowing, auras, armor that is ignored or torn off, units that go on fighting on foot. plain at the
end of the call leaves all of that out, to see what a trait is worth.
"""

import json, os, re, stat, subprocess, sys, tempfile, hashlib


def own_folder(name):
    """A folder for what these scripts keep, which only this user can write to: ~/.cache/<name>, or a folder of this user's own in the temp folder.
    Not the temp folder itself: on a computer with several users somebody else could put a file of theirs there under the name that is looked for."""
    me = os.getuid() if hasattr(os, 'getuid') else None
    temp = os.path.join(tempfile.gettempdir(), f'aoe2_{me}')
    for base in (os.path.join(os.path.expanduser('~'), '.cache'), temp):
        d = os.path.join(base, name)
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            for x in [d, temp] if base == temp else [d]:
                s = os.lstat(x)
                if not stat.S_ISDIR(s.st_mode) or (me is not None and s.st_uid != me):
                    raise OSError(x + ' is not a folder of this user')
                if s.st_mode & 0o022:
                    os.chmod(x, 0o700)
            return d
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=f'aoe2_{name}_')


H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, '..', 'ref')
U = json.load(open(os.path.join(R, 'units.json')))
C = json.load(open(os.path.join(R, 'combat.json')))
TRAIT = json.load(open(os.path.join(R, 'traits.json')))
PLAIN = False
NAME = {v['name'].lower(): k for k, v in C.items() if 'name' in v}
MAIN = r'''
#include "battle.hpp"
static void trait(vector<Spec>& S, Spec& s, const string& k) {
    auto num = [] { double x; cin >> x; return x; }; auto list = [&](CL& c) { int n; cin >> n; c.clear(); while (n--) { int a; double b; cin >> a >> b; c.push_back({a, b}); } };
#define N(x) if (k == #x) { s.x = num(); return; }
#define L(x) if (k == #x) { list(s.x); return; }
    N(shots) N(spread) N(friendly) N(ignore) N(strip) N(bleed) N(bleedT) N(slow) N(slowT) N(dodge) N(dodgeR) N(block) N(blockR) N(charge) N(chargeR) N(chargeBlast) N(vol) N(volR) N(volRng) N(volSlow) N(ramp) N(wound)
    N(killHp) N(killAtk) N(regen) N(line2) N(lineS) N(cone) N(aura) N(sword) N(knight) N(cover) N(medic) L(atk2) L(vol1) L(vol2)
    if (k == "short") { s.rng -= num(); return; } if (k == "next") { int i = num(); s.nextAt = num(); s.next = &S[i]; return; } fprintf(stderr, "unknown trait %s\n", k.c_str()); exit(2); }
int main() { int ns; cin >> ns; vector<Spec> S(ns); vector<string> nm(ns); for (int i = 0; i < ns; i++) { Spec& s = S[i]; int na, nr, np; cin >> s.hp >> s.sp >> s.rng >> s.rl >> s.rad >> s.los >> s.mn >> s.dly >> s.ps >> s.acc >> s.blast >> s.share >> na >> nr >> np; s.id = i; s.name = ""; s.line = i; s.lv = 0; s.smart = 0; s.pop = 1; auto rd = [&](CL& c, int n) { while (n--) { int a; double b; cin >> a >> b; c.push_back({a, b}); } }; rd(s.atk, na); rd(s.arm, nr); rd(s.pas, np); int nt; cin >> nt; while (nt--) { string k; cin >> k; trait(S, s, k); } }
    vector<vector<pair<int, int>>> A(2); for (auto& a : A) { int n; cin >> n; while (n--) { int c, k; cin >> c >> k; a.push_back({c, k}); } } int games; cin >> games; int w[2] = {0, 0}; double left[2] = {0, 0}, secs = 0;
    for (int g = 0; g < games; g++) { Battle b; b.rng.seed(g * 7919 + 1); for (auto& s : S) if (s.aura) b.auras = true; for (int s = 0; s < 2; s++) { double back = 0; for (int far = 0; far < 2; far++) { int n = 0, tot = 0; for (auto& p : A[s]) if ((S[p.second].rng > 1) == far) tot += p.first; if (!tot) continue; int row = max(1, min(tot, (int)ceil(sqrt(tot * 3.0)))); double gap = .75; for (auto& p : A[s]) if ((S[p.second].rng > 1) == far) for (int k = 0; k < p.first; k++, n++) { Fighter f; f.id = b.u.size(); f.side = s; f.s = &S[p.second]; f.hp = f.s->hp; double d = 7 + back + (n / row) * gap; f.x = s ? d : -d; f.y = ((n % row) - (min(row, tot - n / row * row) - 1) / 2.0) * gap + b.rnd() * .1; f.gx = -f.x; f.gy = f.y; b.u.push_back(f); } back += (tot / row + 1) * gap + .5; } }
        while (b.count(0) && b.count(1) && b.T < 300) { b.step(.1); for (auto& f : b.u) if (!f.dead && f.tgt < 0 && !f.go) { int n = b.nearest(f, 1e9); if (n >= 0) { f.gx = b.u[n].x; f.gy = b.u[n].y; f.go = true; } } } int a = b.count(0), c = b.count(1); if (a && !c) w[0]++; if (c && !a) w[1]++; left[0] += b.hpShare(0); left[1] += b.hpShare(1); secs += b.T; }
    printf("%d %d %g %g %g\n", w[0], w[1], left[0] / games, left[1] / games, secs / games); }
'''


def spec(text):
    """'Knight atk+4' -> the line for the simulator, the price, the name"""
    t = text.split()
    mods = [x for x in t if re.fullmatch(r'(hp|atk|arm|parm|rng|spd|rl|acc)[-+*=][\d.]+', x)]
    name = ' '.join(x for x in t if x not in mods)
    k = (
        name[2:]
        if name.startswith('x=')
        else name if name.isdigit() else NAME.get(name.lower()) or next((NAME[n] for n in sorted(NAME, key=len) if name.lower() in n), None)
    )
    if k not in U:
        sys.exit(f'no unit called {name!r}. python3 battle.py names <part of a name>')
    u, c = U[k], C[k]
    far = u['Range'] > 0 and c['shot'] > 0
    hit = 3 if far else 4
    v = dict(hp=u['HP'], atk=0.0, arm=0.0, parm=0.0, rng=u['Range'], spd=u['Speed'], rl=u['ReloadTime'], acc=u['AccuracyPercent'])
    for m in mods:
        a, op, b = re.fullmatch(r'([a-z]+)([-+*=])([\d.]+)', m).groups()
        b = float(b)
        v[a] = {'+': v[a] + b, '-': v[a] - b, '*': v[a] * b, '=': b}[op]
    t = {} if PLAIN else {a: b for a, b in TRAIT.get(k, {}).items() if a != 'name'}
    n = 1 if t.get('shots', 1) > 1 else c['shots'] if far else 1
    atk = [
        (q['Class'], (q['Amount'] + (v['atk'] if q['Class'] == hit else 0)) * (n if q['Class'] in (3, 4) else 1))
        for q in u['Attacks']
        if q['Amount'] or q['Class'] == hit
    ]
    arm = [(q['Class'], q['Amount'] + (v['arm'] if q['Class'] == 4 else v['parm'] if q['Class'] == 3 else 0)) for q in u['Armours']]
    pas = [(a, b / 2) for a, b in atk] if c['through'] else []
    share = c['share'] if 0 < c['share'] <= 1 else 1
    L = [
        v['hp'],
        v['spd'],
        v['rng'] if far else 0,
        max(0.2, v['rl']),
        c['radius'],
        u['LineOfSight'],
        u['MinRange'],
        u['AttackDelaySeconds'],
        c['shot'] if far else 0,
        int(v['acc']) if far else 100,
        c['blast'],
        share,
        len(atk),
        len(arm),
        len(pas),
    ]
    after = t.pop('next', None)
    words = [str(len(t) + (after is not None))]
    for a, b in t.items():
        words += [a, str(len(b))] + [f'{x} {y:g}' for x, y in b.items()] if isinstance(b, dict) else [a, f'{b:g}']
    line = ' '.join(f'{x:g}' for x in L + [y for q in atk + arm + pas for y in q]) + ' ' + ' '.join(words)
    return line, u['Cost'], c.get('name', k) + ''.join(' ' + m for m in mods), after, mods


def fight(a, b, games=200):
    """(share won by a, share won by b, health left of a and b, seconds)"""
    specs, armies, info = [], [], []
    for text in (a, b):
        L = []
        cost = {}
        names = []
        for part in text.split(' + '):
            n, rest = part.strip().split(None, 1)
            line, c, name, after, mods = spec(rest)
            L.append((int(n), len(specs)))
            if after:  # what it turns into when it falls is a unit of its own, with the same upgrades
                specs.append(line + f' next {len(specs) + 1} {after[1]:g}')
                specs.append(spec(' '.join([f'x={after[0]}'] + mods))[0])
            else:
                specs.append(line)
            names.append(f'{n} {name}')
            for r, x in c.items():
                cost[r] = cost.get(r, 0) + int(n) * x
        armies.append(L)
        info.append((' + '.join(names), cost))
    d = os.path.join(own_folder('aoe2_build'), 'battle_' + hashlib.md5((MAIN + open(os.path.join(H, 'battle.hpp')).read()).encode()).hexdigest()[:10])
    exe = os.path.join(d, 'battle')
    if not os.path.exists(exe):
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'main.cpp'), 'w').write(MAIN)
        subprocess.run(['g++', '-std=c++17', '-O2', '-w', '-I', H, '-o', f'{exe}.{os.getpid()}', os.path.join(d, 'main.cpp')], check=True)
        os.replace(f'{exe}.{os.getpid()}', exe)  # whole or not there, also when two of these run at once
    q = f'{len(specs)}\n' + '\n'.join(specs) + '\n' + '\n'.join(f'{len(L)} ' + ' '.join(f'{n} {k}' for n, k in L) for L in armies) + f'\n{games}\n'
    r = [float(x) for x in subprocess.run([exe], input=q, capture_output=True, text=True, check=True).stdout.split()]
    return r[0] / games, r[1] / games, r[2], r[3], r[4], info


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == 'names':
        sys.exit('\n'.join(f'{C[k]["name"]} ({k})' for n, k in sorted(NAME.items()) if sys.argv[2].lower() in n))
    PLAIN = 'plain' in sys.argv
    games = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 200
    wa, wb, ha, hb, t, info = fight(sys.argv[1], sys.argv[2], games)
    for (n, c), w, h in zip(info, (wa, wb), (ha, hb)):
        print(f'{n}: wins {w:.0%}, {h:.0%} of its health is left on average. Price: ' + ', '.join(f'{x} {r.lower()}' for r, x in c.items()))
    print(f'{games} fights of {t:.0f} seconds on average')
