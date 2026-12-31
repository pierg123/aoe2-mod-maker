"""Puts the levels of difficulty on one scale. Win rates near 0 or 100 percent cannot be compared, so every simulated game gets a random factor, for the size of the waves for instance, and a curve
through all of them says at which factor this player wins half of his games. The higher, the easier the level.

    python3 levels.py 200 WIN "easy=DIFF=0 WAVES={factor} ./play {seed}" "normal=DIFF=1 WAVES={factor} ./play {seed}" "hard=DIFF=2 WAVES={factor} ./play {seed}"

200: games for each level, that gives about 3 percent. WIN: a word that the command prints when the game was won. {factor} and {seed} are filled in; the simulator has to use the factor.
At the end stands where the levels in the middle sit between the first and the last one. In one mod Normal turned out to be only a quarter of the way from Easy to Hard, although its win rate looked right.
"""

import sys, math, random, subprocess, os
from concurrent.futures import ThreadPoolExecutor


def game(job):
    command, word, seed, factor = job
    out = subprocess.run(command.replace('{factor}', f'{factor:.4f}').replace('{seed}', str(seed)), shell=True, capture_output=True, text=True)
    return math.log(factor), word in out.stdout, out.returncode


def curve(D):
    """the logistic curve through the games: chance to win = 1 / (1 + exp(-(a + b * x))), x the logarithm of the factor. Returns a, b, the x of half the wins and its error"""
    a, b = 0.0, -5.0
    for _ in range(80):
        ga = gb = haa = hab = hbb = 0.0
        for x, won, _code in D:
            p = 1 / (1 + math.exp(-max(-30, min(30, a + b * x))))
            w = p * (1 - p) + 1e-9
            ga, gb, haa, hab, hbb = ga + won - p, gb + (won - p) * x, haa + w, hab + w * x, hbb + w * x * x
        gb, hbb = gb - (b + 6) * 0.02, hbb + 0.02  # holds the slope when nearly all games end the same way
        det = haa * hbb - hab * hab
        a += max(-1, min(1, (hbb * ga - hab * gb) / det))
        b += max(-3, min(3, (haa * gb - hab * ga) / det))
    half = -a / b
    return a, b, half, math.sqrt(max(0, (hbb + half * half * haa - 2 * half * hab) / det)) / abs(b)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    n, word = int(sys.argv[1]), sys.argv[2]
    found = []
    for k, level in enumerate(sys.argv[3:]):
        name, _, command = level.partition('=')
        assert '{factor}' in command and '{seed}' in command, f'{name}: the command needs {{factor}} and {{seed}}'
        r = random.Random(k + 1)
        middle, D = 0.0, []
        for part in (n // 4, n - n // 4):  # a few games over a wide range first, then the others around the place that they point to
            wide = 0.9 if not D else 0.4
            jobs = [(command, word, 1000 * (k + 1) + len(D) + i, math.exp(middle + r.uniform(-wide, wide))) for i in range(part)]
            with ThreadPoolExecutor(os.cpu_count()) as pool:
                D += list(pool.map(game, jobs))
            middle = max(-1.5, min(1.5, curve(D)[2]))
        a, b, half, error = curve(D)
        bad = sum(code != 0 for *_, code in D)
        now = 100 / (1 + math.exp(-max(-30, min(30, a))))
        print(
            f'{name}: {now:.0f}% wins as it is, half of the games at {math.exp(half):.2f} times the size (+-{100 * error:.0f}%)'
            + (f', {bad} games ended with an error' if bad else ''),
            flush=True,
        )
        found.append((name, half))
    if len(found) > 2 and found[0][1] != found[-1][1]:
        for name, half in found[1:-1]:
            print(f'{name} sits {100 * (found[0][1] - half) / (found[0][1] - found[-1][1]):.0f}% of the way from {found[0][0]} to {found[-1][0]}')
