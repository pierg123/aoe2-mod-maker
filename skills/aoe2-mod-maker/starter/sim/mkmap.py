"""The units of the finished scenario for the stand-in game."""

import os, sys, io, contextlib

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '../mod'))
from data import *
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

with contextlib.redirect_stdout(io.StringIO()):
    s = AoE2DEScenario.from_file(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', NAME + '.aoe2scenario'))
L = [(u.reference_id, u.unit_const, p, u.x, u.y) for p in range(9) for u in s.unit_manager.units[p]]
open(os.path.join(H, 'map.inc'), 'w').write(
    f'static const int MAPSIZE = {MAP}; static const double BINAT[2] = {{{BIN[0]}, {BIN[1]}}};\nstruct MU {{ int id, obj, own; double x, y; }};\nnamespace N {{ static const int {', '.join(f'{k} = {v}' for k, v in sorted(globals().items()) if k.isupper() and type(v) is int and abs(v) < 2 ** 31 and k != 'L')}; }}          // the numbers from data.py: N::SHOP\nstatic const vector<int> FXPROPS = {{{', '.join(str(v[0]) for v in FX.values())}}};\nstatic const MU UNITS[] = {{'
    + ','.join('{%d,%d,%d,%g,%g}' % q for q in L)
    + '};\n'
)
