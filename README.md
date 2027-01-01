# AoE2 Mod Maker

Make mods for Age of Empires II: Definitive Edition by telling Claude what you have in mind. It turns an idea into a map you can play, or changes the units, prices, looks and abilities of normal matches. It starts from small mods that already work, and from what several real mods have taught about the game.

![A corner of a stone fortress with towers and a gate. Red soldiers fire at it, a rocket with a trail of smoke flies in, and an explosion tears the wall open](pictures/fortress.jpg)

Everything in this picture was drawn by the plugin's own kit. It is put together from the finished files, it is not a screenshot.

## What it can do

- **Maps with rules of their own:** waves, heroes with levels, shops, rounds, places to hold, computer opponents.
- **Data mods:** new units, other values and prices, new nations, and abilities such as auras, poison, slowing, healing and plunder.
- **Random maps:** land, woods and towns made anew for every match, for the Random Map mode. A check reads the script as the game does and names every line the game would skip without a word.
- **Pictures:** a drawing kit for units, workers, buildings, spell effects, arrows, lasers, rockets, ground and icons. It writes the kinds of files the game reads.
- **Checks before you play:** a simulator runs the script of a map without the game and reports known mistakes. Two armies can fight with the real values of the game, to see whether something is fair.
- **Straight answers:** a list of what the game does and does not do, with a mark for everything that was seen in a real match. With the game's data file also what is in it: "which technologies touch the Knight", "which units have an aura, and how strong is it".
- **A last look before you publish:** missing notices, wrong versions, leftover test maps, a picture of the wrong kind, private folders.

## Examples from the drawing kit

These come with it, to be used as they are or changed.

![Pixel figures in blue: a captain, a stone guardian, a ranger, a gunman, a lancer on a horse, three workers, a timbered lodge, spell effects and the steps of an explosion](pictures/figures.jpg)

![Fourteen kinds of shots in flight: arrow, beam, rocket with smoke, hatchet, lightning, acid, crystal, sound, sting, stone, burning fuel, rail shot, a flat wave and a thorny pod](pictures/shots.jpg)

## Things to ask

- "Make a map where one hero defends a village against waves, with a shop between the waves."
- "Make Skirmishers 10 wood cheaper and give the Huskarl a healing aura."
- "Make a random map with a walled town for everybody and twice the usual gold."
- "Draw an archer with a green hood who shoots burning arrows."
- "Look at this .aoe2scenario file and tell me what its triggers do."

## What you need

- The game on a PC, to play what comes out.
- For data mods the game's own data file, `empires2_x2_p1.dat`. You give it to Claude yourself, it is not part of this plugin.
- A place where Claude can run code: Linux with Python 3, pip and g++, such as the workspace Claude has on claude.ai.

## Install

On claude.ai: Plugins, Add, Add marketplace, and enter https://github.com/pierg123/aoe2-mod-maker. In Claude Code:

    /plugin install aoe2-mod-maker --marketplace pierg123/aoe2-mod-maker

## What it runs, installs and downloads

Everything happens in the place where Claude runs code.

- **Runs:** the Python and Bash scripts in this plugin, all as readable source. g++ builds a few small programs from the C++ source in this plugin: the simulator, the battle calculator and the renderer.
- **Installs from PyPI, when a step needs them:** AoE2ScenarioParser (which brings the script checker xs-check), genieutils-py, NumPy, Pillow, SciPy and scikit-image. On a Python that the system manages they go into your own user packages, not into the system's.
- **Downloads once, when the first human figure is drawn:** the body shapes of the MakeHuman project (CC0, free of rights), about 6 MB from raw.githubusercontent.com at one fixed version. They are lists of points, nothing in them is run. They are kept in `~/.cache/aoe2_bodies`.
- **Keeps:** what it has read from the game's data file you gave it, about 150 MB in `~/.cache/aoe2_dat`, so that the next question takes a second instead of ten, and the small programs it has built, in `~/.cache/aoe2_build`. Both can be deleted at any time.
- **Sends:** nothing by itself. It has no server, asks for no account or key, and collects nothing. Only if you say yes to a GitHub repository for your mod, Claude saves the mod there, in your own account. If you want to help the plugin grow, you send a form on GitHub yourself. Both are explained below, and in [PRIVACY.md](PRIVACY.md).

The pictures are drawn by code, no image model is involved. The plugin reads the files you give it and writes into the folder of your mod. It brings no pictures, sounds or data file of the game, only lists of names and numbers.

## Good to know

- What Claude builds has only been simulated until you play it. Claude says so, and asks for the first line of the chat and the record of your match to go on from there.
- The maps have not been played by several people over the network yet.
- If something does not work, send Claude a screenshot of the first line in the game's chat. It says which version is running and what the map's own check has found. Most problems that turned up so far, and what they meant, are listed in `skills/aoe2-mod-maker/references/testing-and-publishing.md`.
- Something does not work, or you have a question: https://github.com/pierg123/aoe2-mod-maker/issues. If it is a security problem, write there only that you have found one, without details, and you get an answer on how to send them privately.
- You publish your mods yourself, from inside the game. Microsoft's [rules for shared game content](https://www.xbox.com/en-US/developers/rules) allow free mods, no selling, and nothing that looks official.

## Your mod on GitHub, if you like

Before the first work on a mod, Claude asks once whether to keep it in a private GitHub repository of yours. If you say yes, every version that passed its checks is saved there, and any new chat can go on from it. If you say no, none is made and Claude does not ask again.

## Help it grow

Claude also asks once whether your work may help to improve this plugin for everyone. If you say yes, it writes down facts about the game on the way. When something big is done, you get one short text and a link to a form on GitHub that is already filled in. You read it and send it yourself. It never says anything about you or your mod, and after a no the subject does not come up again.

You can also write without Claude, or change something directly: [CONTRIBUTING.md](CONTRIBUTING.md) says how.

## License

MIT for everything written for this plugin, see LICENSE. The parts by others and their licenses are listed in `skills/aoe2-mod-maker/LICENSES.txt`.

This is a fan project and not an official product. Age of Empires II: Definitive Edition © Microsoft Corporation. AoE2 Mod Maker was created under Microsoft's "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft.
