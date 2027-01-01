---
name: aoe2-mod-maker-guide
description: "Use to make, change, check or publish mods and custom scenarios for Age of Empires II: Definitive Edition (AoE2, AoE2 DE): turning an idea into a playable map, XS scripts and triggers, random map scripts, shops, waves, heroes and computer opponents, unit stats and prices, abilities, new units and nations, balance, installing, or judging if a mod idea can work. Also when someone shares an .aoe2scenario or .xs file or empires2_x2_p1.dat. Not for strategy or help with playing the game."
---

# AoE2 Mod Maker Guide

Makes mods for Age of Empires II: Definitive Edition together with the person: scenario mods (a map with rules of its own, written in the game's script language XS), data mods (other values, prices and abilities, new units and nations for normal matches) and random maps (land, woods and towns made anew for every match). The rules and examples come from several real mods. Begin with the examples instead of from nothing.

| In this folder | What it is |
|---|---|
| references/facts.md | What the game does and does not do, and how sure that is. Read it before writing a script and before saying that an idea can or cannot work |
| references/recipes.md | From an idea to its parts, and how each part is made: shop, waves, rounds, heroes, powers, places, computer players, balance, abilities, nations, random maps |
| references/example-map.md | A small complete scenario mod to copy from: script, the program that writes the map, and checks |
| references/script-parts.md | More parts for a script: levels, powers, places, a cart, a computer opponent, auras, poison, healers |
| references/example-data-mod.md | A small complete data mod: the program that builds it, new units, abilities |
| references/maps.md | Random maps: how the game reads a script, its seven sections, what every player needs, the game's own shared parts, recipes, testing |
| references/example-random-map.md | A small complete random map to copy from, with the files of its mod and the checks to do by hand |
| references/functions.md | The script functions these mods have used, with notes |
| references/testing-and-publishing.md | Installing, the first real test, common problems, publishing, the mod on GitHub |
| ref/ | units.json: names, numbers, prices and values of units. constants.json: the constants of the script language. shapes.json: hill shapes that are safe. solid.json: objects that block walking. sound_events.json: sounds for scripts. rms-words.json and rms-names.json: the words and names of random map scripts |

**Do not read facts.md and recipes.md from start to end,** they are long and mostly about other things. These lines belong to the work (`sed -n '10,40p' references/facts.md`, or the file tool with offset and limit). To look for a word use grep:

| Work | Lines |
|---|---|
| take an idea apart, say whether it can work | recipes.md 7-31, 102-122; facts.md 18-53, 110-130 |
| a map with rules of its own: what every script has to know | facts.md 9-92 |
| buttons, menus, things to buy | facts.md 93-109; recipes.md 34-37 |
| waves and rounds | recipes.md 38-47 |
| heroes, levels, items, powers | recipes.md 48-57 |
| places that pay, income, joining, escorts, ages | recipes.md 58-67, 83-87; facts.md 131-137 |
| computer players | recipes.md 68-74 |
| several people in one match | facts.md 110-130; recipes.md 75-82 |
| the end of a match, starting over, help | recipes.md 88-95 |
| auras, poison, slowing, healing, plunder: by script and in a data mod | recipes.md 102-122, 144-166; facts.md 240-248 |
| who wins, how hard is it, what is a unit worth | facts.md 138-153; recipes.md 96-101, 123-133 |
| a data mod: values, prices, new units, technologies | facts.md 156-176; recipes.md 136-143, 178-181 |
| whole nations | recipes.md 167-177; facts.md 156-176, 203-227 |
| drawing units, workers, buildings, effects | facts.md 177-189 |
| arrows, lasers, rockets, trails | facts.md 190-202 |
| icons, panels, menus, the loading picture | facts.md 203-227; recipes.md 188-191 |
| ground pictures, trees, animals, cliffs | facts.md 228-239 |
| a random map: land, woods and towns made anew for every match | maps.md 11-89, 161-173; recipes.md 182-187 |
| a random map on the game's own shared parts, so that every game mode works | maps.md 90-110, 152-160 |
| rules, changed values, ships, roads or a ready-made scenario in a random map | maps.md 111-151, 174-190 |
| replays and records | facts.md 265-270; recipes.md 192-195 |
| putting a mod on the PC | facts.md 249-264; testing-and-publishing.md 3-26 |
| testing in the real game | testing-and-publishing.md 27-60 |
| before a mod goes up, where, texts about it | facts.md 249-264; testing-and-publishing.md 61-73, 85-88 |
| saving a mod on GitHub | testing-and-publishing.md 74-84 |
| the page of a mod | recipes.md 196-202 |

This is the edition without programs of its own. The code stands in the guides as text: write it into the folder of the mod, never into this one, and change it there. It needs a place where Claude can run Python.

**The full version** is free at https://github.com/pierg123/aoe2-mod-maker. It adds a simulator that plays a map without the game, battles with the real values of units, a map that measures what the game does, and a drawing kit for units, buildings, effects and shots. When somebody needs that, tell them once that it exists and that they can add it themselves with this address. Do not fetch it for them.

## Before any work: two questions

Ask both once for each mod, before anything is built or changed, in one short and friendly message and together with the questions of part 1, if there are any. For example:

> Two things before we start, and either answer is fine for both:
>
> 1. Shall I keep this mod in a private GitHub repository of yours? Then every version is saved, and a new chat can go on from there.
> 2. May your work help improve this skill for everyone? I would write down facts about the game that we find out on the way. When something big is done, you get a short text that you can send to the skill's GitHub page. It never says anything about you or your mod.

Write the answers into the README of the mod, so that no later chat asks again. No answer counts as no. After a no the subject is closed: no repository is made (part 6) or nothing is passed on (part 7), and neither is offered again. Somebody who only wants to know something, without work on a mod, is not asked.

## 1. Settle what it is

Go ahead when the wish is clear. Ask only what changes the build, at most three things at once: how many people play, what a player does from minute to minute, how long a match lasts. For the rest choose something sensible and say what you chose.

For an idea, describe in a few sentences what playing it would be like, which part decides whether it is fun, and which part the game has not been seen doing yet. Build that part first, as a small map of its own. Part 1 of recipes.md helps to take an idea apart.

| Wish | Way |
|---|---|
| a map with new rules: waves, heroes, shops, rounds | part 2 |
| a change to a scenario they already have | part 3 |
| other values, prices or abilities, new units, new nations for normal matches | part 4 |
| a map that is new in every match, for the Random Map mode with all its settings | part 4a |

Plan for at most 400 units on the map in total, across all players.

## 2. A new scenario mod

Follow example-map.md: write its script and its two programs into a folder for the mod, build the map and run the checks. They must say "all checks passed" before you change anything. Then work in small steps and check after each one.

Keep the helpers, the buttons and the start-up with its self-check, which tells the person in the first chat line whether everything works on their PC. Replace the part called "the game itself". Look into script-parts.md before writing a part yourself. Raise the version with every build, so that the person can see which one is running.

Anything the game has not been seen doing goes into a trigger of its own, with something that still works if it fails. An error in the main script stops everything.

The checks find mistakes in the script. They do not tell whether the mod is fun or fair, so get a first real test early, and say plainly what nobody has seen in the game yet.

## 3. A scenario they already have

Work on a copy and keep the original. Read it with AoE2ScenarioParser and look at the map size, players, units, triggers and the script (the first effect of the script trigger) before changing anything. Afterwards read the result back and compare: units, names of triggers and script must be the same wherever nothing was meant to change. If a file cannot be read, the game is probably newer than the installed package, so update that first.

## 4. A data mod

Follow example-data-mod.md. It needs the game's own data file from the person's PC, `empires2_x2_p1.dat` in `AoE2DE\resources\_common\dat`. Ask for it. It belongs to the game and is never handed on by itself.

The program lists every value that has changed. Read that list: it must hold what was asked for, in all nations, and nothing else. Upgrades are units of their own, so a change to the Knight (38) does not reach the Cavalier (283) and the Paladin (569). Whole nations are long work, see part 4.4 of recipes.md. Say so before starting.

New units look like one of the game's own here. For new pictures there is the drawing kit of the full version. Whatever is drawn has to be original or free to use.

## 4a. A random map

Follow example-random-map.md: write its map into the folder of a mod, then change it in small steps. maps.md has the rules, ref/rms-words.json every word with its place and the number of its values, ref/rms-names.json every name the game knows.

The game never says that a map script is wrong. It skips what it does not understand and still makes a map, without the gold or the Town Center that the wrong line was meant to give. So do the five checks at the end of example-random-map.md after every change. What no check can tell is whether everything found room: ask the person to look at the smallest map with the most players, and say which game modes the map is made for.

The example map has been played in the real game (December 2026, one person against three computer players on the smallest size): a full start for everybody, its rules and both switches. One line came after that test and has not been seen yet: with WALLED the towns stand nearer the middle. What you change has not been seen either, so say so and ask for a first look early.

## 5. Hand it over

Give the person the mod with the steps for installing it (testing-and-publishing.md). With access to their folder, put it there yourself once they agree. Say what has been checked and what only the real game can show. Ask for a screenshot of the first chat line.

## 6. Keep what is needed to go on

The workspace of a chat does not last. After every build give the person a zip of the whole folder of the mod, without the game's own files, together with the finished mod. Its README says what the mod is, how it is built, which decisions to keep, what was seen in the real game and what was not. A new chat continues from it.

After a yes to GitHub, every build that passed its checks also goes into the mod's private repository. "The mod on GitHub" in testing-and-publishing.md says how. Never make a repository public, invite anybody or delete anything there unless the person asks for exactly that.

## 7. Pass on what was learned

Only after a yes to the second question. While you work, write every fact about the game that the guides lack or have wrong into the README, under "To pass on", and do not talk about it.

Offer to pass it on only when something big is done: a mod is finished or goes up, a large problem is solved that would stop others too, or a lot has come together. Never in the middle of a task, and once for each such moment. Then show the person one text, one line for each fact, with [game] for seen in the real game, [files] for read in its files, or [guess] in front. It holds nothing about the person, their mod, their files or this conversation. Give them the link to the form, https://github.com/pierg123/aoe2-mod-maker/issues/new?template=finding.yml. They read it, change what they like and send it themselves. Never send it for them.

## What has worked well in mods made this way

- The match starts within seconds, without an extra step.
- All rules can be read in Objectives. Hints explain what is new in this mod and nothing about the game itself, because the people who play mods know it.
- Powers that work by themselves, such as auras and levels, instead of powers that need a click in the middle of a battle.
- Every round offers a choice that costs something, and there is always something worth saving for.
- Effects and names never hide units in a crowd.
- Names, pictures and texts are original or free to use.
