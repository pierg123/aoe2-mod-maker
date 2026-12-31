# {NAME}: project kit

Everything needed to change, rebuild, test and package the mod. Version 0.1.0, {DATE}.
A data mod for Age of Empires II: Definitive Edition by {AUTHOR}, made with Claude. In one sentence: (what is it?)

**State: read back and compared, NOT yet seen in the real game.**

**GitHub repository of this mod:** not asked yet (its address, or no. Asked once before the work begins)

**Pass on findings about the game to the skill's GitHub page:** not asked yet (yes or no, asked once before the work begins)

## Start here (for Claude)

    pip install genieutils-py pillow numpy scipy scikit-image AoE2ScenarioParser          # and g++ for drawing
    cd art && python3 make.py captain && cd ..           # draws one thing. Everything that change.py uses has to be drawn once
    python3 build.py <empires2_x2_p1.dat> <folder>       # the game's own file, and the folder with its icons.json and materials.json (AoE2DE/widgetui)
    python3 stage.py 74 4 70                             # a map that shows these units and buildings at work

The game's own files are not in this kit, they belong to Microsoft. On the PC: `AoE2DE\resources\_common\dat\empires2_x2_p1.dat`, `AoE2DE\widgetui\icons.json` and `materials.json`. Always build from the game's own file, never from the last build, and build again after every update of the game.
Raise VERSION in change.py for every new build. build.py lists every value that has changed: read that list, it must hold what was asked for and nothing else. If there is a GitHub repository, save every build there that passed.

## Where things are

| file | what it holds |
|---|---|
| change.py | everything this mod changes |
| build.py | applies it, reads the result back, packs it. Writes out/{NAME}/ and, with icons of its own, out/{NAME} Interface/. Both have to be installed and switched on. **With the Interface mod on, every multiplayer match hangs on the loading screen** (part 9.4 of facts.md): it is for playing alone |
| sprites.py | puts pictures into the mod: units, workers, buildings, shots, ground, icons |
| abilities.py | abilities without a script, copied from units of the game |
| lookup.py | answers questions about the game's data file at once: `python3 lookup.py <the game's empires2_x2_p1.dat> find archer`, then `unit 74`, `uses 74`, `task 155`, `tech loom`, `picture 993`, `ground grass`, `table units.csv`. Ask it before writing a script of your own |
| stage.py | a map on which the changes can be seen at work |
| art/ | draws the pictures: things.py holds the drawings, make.py turns them into files |

## Decisions to keep

## What this mod taught us about the game

## To pass on

(Only after a yes above. One line each, with [game], [files] or [guess] in front.)

## Log
