# {NAME}

A random map for Age of Empires II: Definitive Edition by {AUTHOR}, begun on {DATE} from the map starter.

## Build

    python3 make.py

It looks the map through first and builds nothing while something has to be put right. Then `out/{NAME}/` is the mod folder and `out/{NAME}_mod.zip` the same as one file.

| file | what it is |
|---|---|
| map.rms | the map: players, land, hills, cliffs, ground, ways, things. The switches at its top turn parts on |
| rules.xs | rules the map may bring along. Off until `XS = True` in make.py |
| make.py | name, author, version, the switches that are on, the colours of the little picture. Builds the mod |
| tools/rms_check.py, ref/rms.json | reads a script as the game does and says what it would skip. Also answers `--word base_size`, `--name forest`, `--include regicide` |

How a map is written, what every player needs and what is still unproven: the guide to random maps (references/maps.md of this skill; `python3 tools/ask.py for randommap` prints the parts that matter).

## Try it in the game

1. Copy the folder `out/{NAME}` into `mods/local` of the game's folder for mods. The game finds a new mod only when it starts.
2. Single Player, Skirmish, Map Style: Custom, pick the map. A data mod has to be chosen first if the map belongs to one.
3. Look at the smallest map with the most players and at the largest: has everybody gold, stone, berries, sheep and boars, is nobody shut in, does no town stand in a wood, is every wall whole? The cheats `marco` and `polo` show the whole map.
4. After a change of map.rms: build, copy the .rms over the old one, and Restart in the running match makes a new map from it.

Seen in the real game in December 2026, one person against three computer players on the smallest size: the picture in the list of maps, a full start for everybody, computer players that build and gather, `main()` and the rule of rules.xs, the switches RICH and WALLED. Not seen yet (say so when you have): the map with several people, NO_PONDS, Regicide and Death Match, and the line that WALLED adds to the player lands. It was added after that test, because a town near the edge had lost two sides of its wall.

## Saving

Keep this folder as it is, without `out/`. Raise VERSION in make.py with every build that goes to somebody.
