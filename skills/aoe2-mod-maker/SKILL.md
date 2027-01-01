---
name: aoe2-mod-maker
description: "Use to make, change, check or publish mods and custom scenarios for Age of Empires II: Definitive Edition (AoE2, AoE2 DE): turning an idea into a playable map, XS scripts and triggers, random map scripts, shops, waves, heroes and computer opponents, new units and abilities, unit stats and prices, drawing sprites (units, workers, buildings, walls, spell effects, arrows, lasers, rockets, ground, icons), balance, testing a map without the game, reading match records, or judging if a mod idea can work. Also when someone shares an .aoe2scenario, .rms, .xs, .xsdat or .sld file or empires2_x2_p1.dat. Not for strategy or help with playing the game."
---

# AoE2 Mod Maker

Makes mods for Age of Empires II: Definitive Edition together with the person: scenario mods (a map with rules of its own, written in the game's script language XS), data mods (new units, looks, shots, abilities, prices and nations for normal matches) and random maps (land, woods and towns made anew for every match). The starters, checks, drawings and rules in this folder come from several real mods. Begin with them instead of from nothing.

| In this folder | What it is |
|---|---|
| tools/ask.py | **Begin here.** Prints the rules and recipes that the work needs, and answers questions, see below |
| references/ | the guides behind it: facts.md (what the game does and does not do, and how sure that is), recipes.md (from an idea to its parts, and how each part is made), art.md (drawing, and bringing pictures into a mod), maps.md (random maps), functions.md (script functions), testing-and-publishing.md |
| new.py | Starts a new mod from one of the starters |
| starter/ | A small complete scenario mod: a hero, waves and a shop, with map, script, checks, packing, and a simulator that runs the script without the game. mod/extras.xs holds more parts to copy: levels, powers, places, a cart, a computer opponent, auras, poison, healers |
| starter_data/ | A small complete data mod, with the functions for pictures and abilities. lookup.py answers questions about the game's data file |
| starter_map/ | A small complete random map for two to eight players, with the picture for the list of maps and, if wanted, rules of its own |
| art/ | The drawing kit. things.py has an example of everything, shots.py makers for arrows, beams, rockets, lightning, fire, acid, crystal, sound, stings and more |
| tools/ | battle.py lets two armies fight with the real values of the game, measure.py makes a map that measures what the game does, levels.py puts levels of difficulty on one scale, look.py shows what is inside any scenario file, hills.py finds hill shapes that freeze the game, check_mod.py looks through a finished mod, rms_check.py reads a random map script as the game does and says what it would skip, share.py puts findings into a form that the person can send |
| ref/ | Unit values, safe hill shapes, objects that block walking, sound events, the words and names of random map scripts |

**Do not read the guides from start to end,** they are long and mostly about other things. Ask, in one call:

    python3 <this folder>/tools/ask.py for                      the kinds of work: idea, scenario, shop, waves, hero, data, abilities, draw, shots, icons, randommap, balance, install, test, publish ...
    python3 <this folder>/tools/ask.py for scenario shop        the rules and recipes for them, each part once, and the code to copy from
    python3 <this folder>/tools/ask.py find poison archer       every rule, recipe and piece of code with these words
    python3 <this folder>/tools/ask.py id castle                numbers of units, buildings, technologies, ground, sounds, constants
    python3 <this folder>/tools/ask.py xs array                 script functions. "trigger object" shows effects and conditions, "code FILE" what a file holds
    python3 <this folder>/tools/ask.py unit knight              with the game's data file: values, tasks, pictures. Also uses, tech, effect, task, picture, ground

Do it before writing a script, before saying that an idea can or cannot work, and before drawing. In the answers [game] means seen in the real game, [files] read in its files, [open] not tried yet.

The scripts are made for a Linux workspace with Python, pip and g++, such as Claude's own. Copy what you change into a folder of its own; this one may be read-only. On a person's own computer install the Python packages into a virtual environment or with `pip install --user`, never with sudo.

## Before any work: two questions

Ask both once for each mod, before anything is built, drawn or changed, in one short and friendly message and together with the questions of part 1, if there are any. For example:

> Two things before we start, and either answer is fine for both:
>
> 1. Shall I keep this mod in a private GitHub repository of yours? Then every version is saved, and a new chat can go on from there.
> 2. May your work help improve this skill for everyone? I would write down facts about the game that we find out on the way. When something big is done, you get a short text that you can send to the skill's GitHub page. It never says anything about you or your mod.

The answers go into the README of the project ("GitHub repository" and "Pass on findings"), so that no later chat asks again. No answer counts as no. After a no the subject is closed: no repository is made (part 7) or nothing is passed on (part 8), and neither is offered again. Somebody who only wants to know something, without work on a mod, is not asked.

## 1. Settle what it is

Go ahead when the wish is clear. Ask only what changes the build, at most three things at once: how many people play, what a player does from minute to minute, how long a match lasts. For the rest choose something sensible and say what you chose.

For an idea, describe in a few sentences what playing it would be like, which part decides whether it is fun, and which part the game has not been seen doing yet. Build that part first, as a small map of its own. `ask.py for idea` helps to take an idea apart.

| Wish | Way |
|---|---|
| a map with new rules: waves, heroes, shops, rounds | part 2 |
| a change to a scenario they already have | part 3 |
| other values, prices or abilities, new units, new nations for normal matches | part 4 |
| a map that is new in every match, for the Random Map mode with all its settings | part 4a |
| new pictures: units, buildings, effects, arrows, lasers, rockets, icons | part 5 |

Plan for at most 400 units on the map in total, across all players.

## 2. A new scenario mod

    python3 <this folder>/new.py "Name of the Mod" ~/themod "Author"
    cd ~/themod && bash kit/setup.sh && bash mod/go.sh && bash sim/mk.sh && (cd sim && ./play 1 && ./play 1 weak)

This must say "all checks passed" and twice "errs 0" before you change anything. Then work in small steps and run it again after each one:

1. **mod/data.py**: every number. The names in capitals can be used in the script as @NAME@.
2. **mod/engine.xs**: replace the part called "the game". Keep the helpers, the buttons and the start-up with its self-check, which tells the person in the first chat line whether everything works on their PC. Look into mod/extras.xs before writing a part yourself. Units can also get auras, slowing, poison, healing and plunder there, without a data mod.
3. **mod/build.py**: map, units, triggers.
4. **mod/verify.py**: a check for every new thing that could go wrong.
5. **sim/play.cpp**: somebody who plays the new rules, once well, once badly and once wildly. A function that sim/game.hpp does not know yet has to be added there.
6. **sim/readlog.py**: a line of text for every new code that logw() writes.

Raise VERSION with every build, so that the person can see which one is running.

Anything the game has not been seen doing goes into a trigger of its own, with something that still works if it fails. An error in the main script stops everything. Better still, find out first: `python3 <this folder>/tools/measure.py example` begins a small map that plays a few scenes by itself and writes down health and pace of everybody, always beside somebody without the new thing. The person starts it, waits a minute, and sends the record.

The simulator finds mistakes. It does not tell whether the mod is fun or fair, and a simulated match is never reported as a real one. The starter and all parts of extras.xs have been played in the real game (December 2026, one person). What you build on top has not, so get a first real test early.

## 3. A scenario they already have

Work on a copy and keep the original. Look first:

    python3 <this folder>/tools/look.py file.aoe2scenario triggers

Change it with AoE2ScenarioParser (from_file, change, write_to_file). Then read the result back and compare: units, names of triggers and script must be the same wherever nothing was meant to change. If a file cannot be read, the game is probably newer than the installed package, so update that first.

## 4. A data mod

It needs the game's own data file from the person's PC: `empires2_x2_p1.dat` in `AoE2DE\resources\_common\dat`. Ask for it. New pictures on buttons also need `icons.json` and `materials.json` from `AoE2DE\widgetui`. These files belong to the game, so they are not in this folder, and they are never handed on.

    python3 <this folder>/new.py "Name of the Mod" ~/themod "Author" --data
    cd ~/themod && pip install genieutils-py pillow
    python3 lookup.py <data file> find knight     # then without the file: unit 38, uses 38 (technologies and units that have to do with it), tech loom, task 155, table units.csv
    python3 build.py <data file> [folder with icons.json and materials.json]      # after writing the wish into change.py

- **Values and prices:** the example in change.py shows the pattern.
- **New units, shots, looks:** sprites.py, `ask.py for pictures`.
- **Abilities** (gold for a kill, slowing, poison, turning into something else, healing, medics, workers that mend soldiers, auras for friends or against enemies, ignoring armor): abilities.py. Every one was seen in the real game.
- **Is it fair?** `python3 <this folder>/tools/battle.py "10 Knight atk+2" "20 Spearman"`.
- **Whole nations:** long work, see part 4.4 of recipes.md. Say so before starting.

build.py builds the mod, reads it back and lists every value that has changed. Read that list: it must hold what was asked for, in all nations, and nothing else. Upgrades are units of their own, so a change to the Knight (38) does not reach the Cavalier (283) and the Paladin (569). A build takes about 20 seconds. `python3 stage.py 74 4 70` makes a map on which the changed units and buildings can be seen at work.

## 4a. A random map

    python3 <this folder>/new.py "Name of the Map" ~/themap "Author" --map
    cd ~/themap && pip install pillow && python3 make.py

make.py looks the map through, then builds the mod folder, its zip and the little picture for the list of maps. Change map.rms in small steps and build after each one. `ask.py for randommap` has the rules. `python3 tools/rms_check.py --word base_size`, `--name forest` and `--include regicide` say what a word takes, what a thing is called and what a shared part of the game expects.

The game never says that a map script is wrong. It skips what it does not understand and still makes a map, without the gold or the Town Center that the wrong line was meant to give. So nothing goes to the person while rms_check.py still names something to put right. What no check can tell is whether everything found room: ask the person to look at the smallest map with the most players, and say which game modes the map is made for. A map that has to work in every mode is built on the game's own shared parts (`ask.py for mapparts`). Rules of its own, changed values, ships and roads: `ask.py for maprules`.

The starter map has been played in the real game (December 2026, one person against three computer players on the smallest size): its picture in the list of maps, a full start for everybody, its rules and both switches. One line came after that test and has not been seen yet: with WALLED the towns stand nearer the middle, because a wall had run off the edge of the map. What you build on top has not been seen either, so ask for a first look early.

## 5. Pictures

`ask.py for draw` has the rules. In short: art/things.py holds one function for each thing. Copy the nearest example, change it, and look at it before writing any file:

    cd ~/themod/art && pip install numpy pillow scipy scikit-image
    python3 make.py captain look        # a picture and a small film, in seconds
    python3 make.py captain             # the files for the game

Show the person the picture early, at the size it has in the game. Say how much a wish means: one unit is quick, workers have ten jobs each, a nation is 40 units and 30 buildings. Trees, animals, cliffs, panels: part 9 of art.md. Everything has to be original or free to use. Do not copy characters, logos or pictures from other games, films or books that are still protected, and do not draw over the game's own files for a mod that will be shared.

Nearly all examples of the kit have been seen in the real game beside the game's own units; part 7 of art.md names those that nobody has looked at yet. For a new drawing the person's first look there decides about size, light and colors.

## 6. Hand it over

Look through it with `python3 <this folder>/tools/check_mod.py <mod zip>` and put right what it names. Then give the person the mod zip with the steps for installing it (`ask.py for install`). A data mod with icons of its own comes as two mods, and both have to be switched on. With access to their folder, put it there yourself once they agree. Say plainly what has been checked and what only the real game can show. Ask for a screenshot of the first chat line, and for the record of the match.

## 7. Keep what is needed to go on

The workspace of a chat does not last. After every build make the project kit (`python3 kit/make_kit.py`; for a data mod a zip of the folder without out/, art/out/ and the game's files) and give it to the person together with the mod zip. A new chat continues from it: unpack it and read its README.md first. Write every new lesson about the game into that README.

**After a yes to GitHub**, every build that passed its checks also goes into the mod's private repository, with the version and one line on what is new. The yes covers that, so do not ask each time. A new chat clones it and goes on from there. "The mod on GitHub" in testing-and-publishing.md says how to set it up, what stays out, and what to look at before one becomes public. Never make a repository public, invite anybody or delete anything there unless the person asks for exactly that.

## 8. Pass on what was learned

Only after a yes to the second question at the beginning. While you work, write every fact about the game that the guides lack or have wrong into the README of the project, under "To pass on", and do not talk about it.

Offer to pass it on only when something big is done: a mod is finished or goes up, a large problem is solved that would stop others too, or a lot has come together. Never in the middle of a task, never for a small thing, and once for each such moment. Then everything goes into one text:

    python3 <this folder>/tools/share.py "Short title" findings.txt

It sends nothing. It prints the text and a link to a form on GitHub that is already filled in. Show the person the text and give them the link. They read it, change what they like and send it themselves, with their own GitHub account. Never send it for them. Afterwards write into the README what was passed on.

It holds facts about the game, mistakes in this skill and what would have made the work easier (a missing step, a tool that was not there), one line each, with [game] for seen in the real game, [files] for read in its files, or [guess] in front. Nothing about the person, their mod, their files or this conversation.

## What has worked well in mods made this way

- The match starts within seconds, without an extra step.
- All rules can be read in Objectives. Hints explain what is new in this mod and nothing about the game itself, because the people who play mods know it.
- Powers that work by themselves, such as auras and levels, instead of powers that need a click in the middle of a battle.
- Every round offers a choice that costs something, and there is always something worth saving for.
- Effects and names never hide units in a crowd. Every unit can be told by its outline, and what it shoots fits what it is.
- Names, pictures and texts are original or free to use.
