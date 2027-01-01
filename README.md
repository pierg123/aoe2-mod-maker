# AoE2 Mod Maker Guide

Make mods for Age of Empires II: Definitive Edition by telling Claude what you have in mind. This guide gives Claude what several real mods have taught about the game: what works, what freezes a match, and worked examples to build from.

## What it helps with

- **Maps with rules of their own:** waves, heroes with levels, shops with real buttons, rounds, places to hold, computer opponents.
- **Data mods:** other values and prices, new units, new nations, and abilities such as auras, poison, slowing, healing and plunder.
- **Random maps:** land, woods and towns made anew for every match, for the Random Map mode.
- **Straight answers:** a list of what the game does and does not do, with a mark for everything that was seen in a real match.

It comes with a small complete map (a hero, three waves and a shop), a small complete data mod and a small complete random map. Claude copies them into the folder of your mod and changes them from there.

## Things to ask

- "Make a map where one hero defends a village against waves, with a shop between the waves."
- "Make Skirmishers 10 wood cheaper and give the Huskarl a healing aura."
- "Make a random map with a walled town for everybody and twice the usual gold."
- "Could a mod work where fallen enemies join your army?"
- "Look at this .aoe2scenario file and tell me what its triggers do."

## What you need

- The game on a PC, to play what comes out.
- For data mods the game's own data file, `empires2_x2_p1.dat`. You give it to Claude yourself, it is not part of this plugin.
- A place where Claude can run Python, such as the workspace it has on claude.ai. Claude uses the free packages AoE2ScenarioParser for maps, and genieutils-py and Pillow for data mods.

## What is sent where

- **By the plugin itself, nothing.** It is text and data only. It runs nothing by itself, has no server, needs no account and collects nothing.
- **To GitHub, only after your yes.** Before the first work on a mod Claude asks two things, once: whether to keep the mod in a private GitHub repository of yours, and whether you want to pass on what you find out about the game. Either answer is fine, and a no is final. After a yes to the first, the files of your mod go into that repository, in your own account. Findings are never sent for you: you get a text about the game and a link to a form on GitHub, and what you send there is public.
- **Downloads.** To build a mod Claude gets the packages named above from PyPI, the usual place for Python packages.

[PRIVACY.md](PRIVACY.md) says the same in more detail.

## When something does not work

Tell Claude what you see, best with a screenshot of the first line in the game's chat. The guide has a list of common problems and what they mean. Problems with the plugin itself, questions and ideas: https://github.com/pierg123/aoe2-mod-maker/issues. If it is a security problem, write there only that you have found one, without details, and you get an answer on how to send them privately.

## Good to know

- What Claude builds has only been checked, not played, until you try it. Claude says so and asks for a screenshot of the first line in the game's chat.
- You publish your mods yourself, from inside the game. Microsoft's [rules for shared game content](https://www.xbox.com/en-US/developers/rules) allow free mods, no selling, and nothing that looks official.

## The full version

This is the edition without programs. The [full version on GitHub](https://github.com/pierg123/aoe2-mod-maker) is free as well. It adds a simulator that plays a map without the game, battles with the real values of units, and a drawing kit for units, buildings, spell effects and shots. Problems and ideas are welcome there too.

## License

MIT for everything written for this plugin, see LICENSE. The values of units in `ref/units.json` come from aoe2techtree by SiegeEngineers, also under the MIT license, see `skills/aoe2-mod-maker-guide/LICENSES.txt`.

This is a fan project and not an official product. Age of Empires II: Definitive Edition © Microsoft Corporation. AoE2 Mod Maker Guide was created under Microsoft's "Game Content Usage Rules" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft.
