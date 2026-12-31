# {NAME}: project kit

Everything needed to change, rebuild, test and package the mod. Version 0.1.0, {DATE}.
An Age of Empires II: Definitive Edition scenario mod by {AUTHOR}, made with Claude. In one sentence: (what is it?)

**State: checked in the simulator only. NOT yet seen in the real game.**

**GitHub repository of this mod:** not asked yet (its address, or no. Asked once before the work begins)

**Pass on findings about the game to the skill's GitHub page:** not asked yet (yes or no, asked once before the work begins)

## Start here (for Claude)

    bash setup.sh        # installs the Python packages
    bash mod/go.sh       # script, scenario, checks, mod zip in mod/out; must say "all checks passed"
    bash sim/mk.sh       # the simulator: sim/play
    cd sim; ./play 1     # expect "errs 0"; VERB=1 prints every message

Raise VERSION in mod/data.py for every new build. Then put the scenario into the local mods folder (leave its info.json alone there), make a new kit (python3 kit/make_kit.py) and keep it where the project is kept. If there is a GitHub repository, save the new state there too.

## Where things are

| file | what it holds |
|---|---|
| mod/data.py | every number: version, places, waves |
| mod/engine.xs | the logic in the game's XS language, with @NAMES@ from data.py; arrays are written name[i] |
| mod/gen.py, pretty.py, lint.sh | turn it into plain XS and check it |
| mod/build.py, verify.py, package.py | write the scenario, read it back, pack the mod |
| sim/game.hpp | the simulator, which runs the script without the game |
| sim/play.cpp | plays this mod in it |
| sim/readlog.py | prints the record of a real match |
| view/plan.py | a drawing of the map |

## Decisions to keep

## Rules this mod taught us

(What did the game do that nobody expected?)

## To pass on

(Only after a yes above. One line each, with [game], [files] or [guess] in front.)

## Log
