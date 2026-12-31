"""What is inside a scenario: python3 look.py <file.aoe2scenario> [triggers] [script]
Without a second word a summary. triggers: every trigger with its conditions and effects. script: the XS script it carries. Only reads."""

import sys, os, io, contextlib, collections

if len(sys.argv) < 2:
    sys.exit(__doc__)
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario
from AoE2ScenarioParser.datasets.effects import EffectId
from AoE2ScenarioParser.datasets.conditions import ConditionId


def name(e, i):
    try:
        return e(i).name.lower()
    except ValueError:
        return str(i)


def info(o, i):
    from AoE2ScenarioParser.datasets.units import UnitInfo
    from AoE2ScenarioParser.datasets.buildings import BuildingInfo
    from AoE2ScenarioParser.datasets.heroes import HeroInfo
    from AoE2ScenarioParser.datasets.other import OtherInfo

    for d in (UnitInfo, BuildingInfo, HeroInfo, OtherInfo):
        try:
            return d.from_id(o).name.lower().replace('_', ' ')
        except Exception:
            pass
    return f'object {o}'


p = sys.argv[1]
more = sys.argv[2:]
with contextlib.redirect_stdout(io.StringIO()):
    s = AoE2DEScenario.from_file(p)
um, tm, mm, pm = s.unit_manager, s.trigger_manager, s.map_manager, s.player_manager
print(
    f'{os.path.basename(p)}: {os.path.getsize(p)} bytes, scenario version {s.scenario_version}, map {mm.map_size} by {mm.map_size}, {pm.active_players} players'
)
H = collections.Counter(t.elevation for t in mm.terrain)
print('height of the ground:', ', '.join(f'{k}: {v} tiles' for k, v in sorted(H.items())))
for i in range(9):
    U = um.units[i]
    if not U:
        continue
    c = collections.Counter(u.unit_const for u in U)
    P = pm.players[i]
    print(
        f'player {i}'
        + (' (nature)' if not i else f' {P.tribe_name or ""} {getattr(P.civilization, "name", P.civilization)}')
        + f': {len(U)} objects, '
        + ', '.join(f'{n} {info(o, i)}' for o, n in c.most_common(8))
        + (' ...' if len(c) > 8 else '')
    )
T = tm.triggers
X = [e.message for t in T for e in t.effects if e.effect_type == EffectId.SCRIPT_CALL and e.message]
print(
    f'{len(T)} triggers ({sum(bool(t.enabled) for t in T)} on at the start, {sum(bool(t.looping) for t in T)} looping), {sum(len(t.effects) for t in T)} effects, {len(tm.variables)} named variables, {len(X)} script calls with {sum(map(len, X))} letters'
)
f = getattr(s.map_manager, 'script_name', '') or ''
if f:
    print('script file next to the scenario:', f)
if 'triggers' in more:
    for n, t in enumerate(T):
        print(f'[{n}] {t.name!r}' + ('' if t.enabled else ' off') + (' looping' if t.looping else ''))
        print('     if  ' + ', '.join(name(ConditionId, c.condition_type) for c in t.conditions) if t.conditions else '     if  nothing: at once')
        E = collections.Counter(name(EffectId, e.effect_type) for e in t.effects)
        print('     do  ' + (', '.join(f'{k} x{v}' if v > 1 else k for k, v in E.items()) or 'nothing'))
if 'script' in more:
    print('\n'.join(X))
