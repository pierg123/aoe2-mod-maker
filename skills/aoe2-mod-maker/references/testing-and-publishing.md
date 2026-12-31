# Installing, testing and publishing

## Where things are on the PC

| what | where |
|---|---|
| the person's own folder | `C:\Users\<name>\Games\Age of Empires 2 DE\<long number>\`. With several long numbers, the one that changed last |
| installed mods | `mods\local\<Mod>` in it |
| records of matches | `profile\<name of the scenario>.xsdat` in it |
| crash logs | `C:\Users\<name>\Games\Age of Empires 2 DE\logs` |
| the game itself | with Steam usually `C:\Program Files (x86)\Steam\steamapps\common\AoE2DE`. Otherwise in Steam: right-click the game, Manage, Browse local files |

## Installing by hand

1. Close the game.
2. Make a folder with the name of the mod in `mods\local` and unpack the mod zip into it. `info.json` must lie directly in that folder. "Extract All" in Windows likes to add one more folder in between.
3. Start the game and open Mods. The mod must be in the list and ticked. New mods are only found when the game starts.

In an update of a scenario only the .aoe2scenario file changes. Leave info.json alone, because the game writes into it. Restart in the game menu loads the new file, the game need not be closed for it. The files of a data mod are only changed while the game is closed.

## Starting it

- **Scenario mod:** Single Player, Skirmish, Game Mode: Custom Scenario, pick the map, Load, Start. Data Mod stays on Default.
- **Data mod:** Single Player, Skirmish, Data Mod: pick it. The game forgets the choice after every match. A data mod with icons of its own has a second, small mod called "<Name> Interface", which has to be installed and ticked as well; after ticking it the game has to be restarted.
- **Both together:** for a map made with stage.py pick Custom Scenario and the data mod.

## The first real test

1. Read the first chat line. "<Mod> <version> is ready" means that the self-check found no problem. "self-check: ..." names what does not work on this PC. A panel that says the script did not load, or nothing at all: ask for a screenshot of the whole screen.
2. Try the riskiest part first, not a whole match.
3. Afterwards close the game and take the record from the profile folder: `python3 sim/readlog.py <file>` prints what happened. The next match on the same map overwrites it.
4. Where the real match differs from the simulator, correct the simulator first and the balance afterwards.

**A data mod:** make a map with `python3 stage.py <numbers of units and buildings> workers`, put it into resources/_common/scenario of the installed mod for the test, and look at every row: does everybody stand on the ground, look where they walk, hit in the right moment, is the player color visible, do shots leave the weapon and hit something, do buildings cover their tiles, are the buttons there? Compare size, light and shadow with a unit of the game: put its number into the same line, `python3 stage.py 74 77 448 38` shows both beside each other.

## If you can use the person's computer yourself

Ask first and say what you will do and for how long. Check that nobody is playing. The game has to be in front, it can ignore clicks from the background. Take a screenshot after every change of screen; loading takes between 20 and 100 seconds. In a single player match with cheats allowed `aegis` builds at once, `marco` and `polo` show the whole map. Afterwards put the Skirmish settings and the list of mods back as they were and leave the game. Deleting files, running an installer or changing the list of mods needs a yes of its own.

## What was seen, and what it meant

| seen | reason |
|---|---|
| the mod is missing from the list | the game was not restarted, or info.json lies one folder too deep |
| 0.00 MB in the list | only info.json was found, the resources folder is missing or lies too deep |
| an old version in the first chat line | an older or a subscribed copy was loaded. Remove one of them and restart |
| "Problem Loading Data Mod" | files were changed while the game was running. Restart it |
| units with wrong values in a scenario | a data mod was still picked. Set Data Mod to Default |
| the match ends in the first second | a player owns nothing that counts as alive, see facts.md part 1 |
| the game freezes while the match loads | hill shapes the editor never makes, see facts.md part 1 |
| the script did not load | an error that the checker does not know. Move the newest part into a trigger of its own and try again |
| buttons do not change after a click | the panel is drawn only when something is ordered there, see facts.md part 5 |
| units walk past enemies | an attack-move alone is not enough, see facts.md part 2 |
| soldiers of a map are stronger than their numbers | the map starts in a later age and gives them the improvements of all ages before |
| an aura, poison or slowing does nothing | its switch in attribute 63 is missing, see facts.md part 2 |
| nobody can be healed | Change Object HP also set the maximum. Use Damage Object |
| buttons are magenta, white or empty | the second mod, "<Name> Interface", is not ticked, or the game was not restarted since |
| a unit is invisible, or the old one flickers back | see part 7 of art.md |
| the data mod stopped working after an update of the game | build it again from the new data file |

## Publishing

The person publishes from their own account. Prepare everything, but do not upload or post for them.

- In the mod folder: info.json, thumbnail.png and resources (and widgetui, if the mod has icons), nothing else. No test maps.
- A data mod with an interface mod: publish both and name each one on the page of the other.
- The same version in the chat line, in info.json and in the list of changes.
- Thumbnail as PNG, 16 to 9; 1600 by 900 works. Real screenshots say more than painted pictures.
- In the game: Mods, My Mods, Publish Mod. Later always Update Mod, so that everybody who subscribed gets it.
- Afterwards test it like a player: switch the local copy off, subscribe, restart, read the version in the first chat line.
- Microsoft's [rules for shared game content](https://www.xbox.com/en-US/developers/rules) allow free mods, no selling, no name or logo that looks official, and ask for a notice. The starters write that notice into info.json. Put it on the web page of the mod too.
- Say on the page what has not been tested yet, for instance with several people.

## The mod on GitHub

Only after a yes to the question at the beginning. The folder of the mod is the repository.

1. **Make it**, private, with the name of the mod. Claude's access to GitHub usually cannot do this. Give the person a link that fills in the page for them, `https://github.com/new?name=my-mod&visibility=private`. They press Create repository and leave README, .gitignore and license off. Where a GitHub command line is signed in as the person, `gh repo create my-mod --private` does the same.
2. **Claude has to be allowed to write to it.** On claude.ai GitHub has to be connected, and Claude's GitHub app needs access to this repository. If that does not work out, say so and go on with the project kit alone.
3. **The first save**, once all checks have passed:

       cd ~/themod && git init -b main && git add -A && git status --short
       git commit -m "0.1.0: first build" && git remote add origin https://github.com/OWNER/my-mod && git push -u origin main

   Read the list before the commit. The .gitignore from new.py leaves out what the scripts make and the files of the game. For a mod that was not made with new.py, write one first. Files over 50 MB do not belong in there.
4. **After every build that passed its checks** commit, with the version and one line on what is new, and push. A new chat clones the repository, reads the README and goes on from there.

It stays private. If the person wants it public, look through it for folders of their PC, Steam numbers, keys and files of the game. Old versions stay readable, so begin a new repository with only the newest state. Put Microsoft's notice into its README.

## Telling people about it

Short and in the person's own voice: what you do in the mod, how to start it, what is unfinished. Be open about the help of AI. Thank whoever had the idea and the makers of the tools: AoE2ScenarioParser (KSneijders), xs-check (Alian713), genieutils-py and aoe2techtree (SiegeEngineers).
