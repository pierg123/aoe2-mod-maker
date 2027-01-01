# What Age of Empires II: DE does and does not do

Lessons from several real mods, December 2026 (game version 101.103). The game changes with updates, so trust what you see in it more than this list.

**[game]** = seen in the real game. **[files]** = worked out from the game's files, tests or the simulator. **[open]** = not proven yet. **[reported]** = sent in on GitHub by somebody else who uses the skill, not repeated by us yet. Lines without a mark are working rules.

Contents: 1 what ends or freezes a match, 2 units, 3 script language, 4 text and screen, 5 a menu of buttons, 6 several people, 7 technologies and prices, 8 simulating and balance, 9 data mods (data file, sprites, shots, interface, ground and maps, abilities without a script), 10 installing and publishing, 11 replays.

## 1. What ends or freezes a match

- [game] Some hill shapes that the game's own editor never makes, above all valleys one tile wide, freeze the game for good. Use flat ground, or only the shapes in ref/shapes.json and let verify.py refuse all others. tools/hills.py checks any map.
- [game] A player who owns nothing that counts as alive is defeated in the first second. A Donjon, an editor Castle or a House does not count. Give every player a Town Center and a Siege Workshop for the whole match, hidden in the woods if need be. Removing them after the start-up ends the match too.
- [game] The record a script writes stops at 1 MiB. Do not copy it while the game runs: that can block the file. A new match on the same map starts the file anew, so save a record worth keeping right after the match: Play Again turned a record of 6,300 bytes into one of 700.
- [game] A trigger with Destroy Object and Declare Victory, or the Sudden Death mode, ends a match the moment the Town Center dies. The script still gets one more pass, but in it the dying building still exists (xsDoesUnitExist is true), xsGetPlayerInGame is false for both players, the winner too, and a technology that was being researched can read as researched. Check the result first in every pass, count a unit without health as lost (lives()), and stop all other checks once the match is over.
- [game] A scenario file needs sixteen diplomacy entries for every player. A seat that the script leads needs both set_none_ai() and lock_personality = True. Without the lock the Skirmish screen puts its standard computer player there, and he walks off with the units. If that happens in a map that only shows something, repeat the orders every few seconds with a trigger.
- [game] Changing any file in the folder of a data mod while the game runs, even a scenario or a map script, gives "Problem Loading Data Mod" until the game is started again. Choosing the mod anew does not help.

## 2. Units

- [game] **Never give a single unit a name (xsSetUnitName) if its values may change later.** From that moment it is cut off from its type: attack, armor, speed and maximum health stay as they are, whatever xsEffectAmount or a technology does afterwards. Measured on 30 December 2026: type raised from 100 health and 10 attack to 300 and 40, plain units and units with a caption followed, named ones did not. In one mod no hero had ever grown because of it. The panel shows it (610 of 250 health). To name a whole type use xsEffectAmount(cSetAttribute, unit, cNameId, number of a text of the game, player): 5726 Monument, 5075 Grey Wolf, 21316 Dire Wolf, 5170 Tiger, 13090 Undead. xsSetUnitCaption is harmless. The trigger effect Change Object Name has not been measured.
- [game] 400 units at once ran at full speed on one PC. Plan for no more than 400 in total. 300 that all hunt the same unit are the hard case: the fast rule fell from 57 to about 10 runs a second for moments.
- [game] A scenario that starts in a later age has the improvements of all ages before it. With an Imperial start a Militia made by the script is a Long Swordsman with 60 health and 9+2 attack. For plain units start in the Dark Age.
- [game] The effect Change Object HP with "Set" also sets the maximum: 40 of 40, nothing to heal. For a wounded unit use Damage Object.
- [game] A speed of 0.9 means 0.9 tiles in a second of game time. The panel shows what an aura adds; xsGetUnitAttribute gives the plain value, and slowing shows in neither. To check either, let the unit walk and compare places.
- [game] A Donjon trains Spearmen by itself and shoots. As a shop it needs unit 93 in the list of disabled units, range 0 and attack 0.
- [game] A unit older than about a second is not removed by xsRemoveUnit. Move it to a hidden corner where a looping trigger removes it.
- [game] An attack-move alone is not enough: units walk to the end of the order and pass enemies outside their sight. Every second, give whoever has no target a new order.
- [game] Ages change buildings. In the Imperial Age the Town Center 109 has become 142 and the Siege Workshop 49 has become 150 before the script runs, so set values for every form.
- [game] cAttributeCurrentAge changes only what is shown: the age in the top bar and in the list of players. Buildings stay as they are.
- [game] A standing building disappears from view with the game's own empty picture, graphic 1751. Set it for every form and part of the building. It still lights its surroundings and can show a ring for its range, so keep it in the woods with range 0.
- [game] Real buildings that belong to nobody go to the first player with a unit nearby. Use plain decoration, or give them an owner.
- [game] The stones of Mangonels hurt their own side, whatever attribute 119 says.
- [game] xsEffectAmount takes 900 to 961 as a whole class of units, never as one unit. Saladin is 929; his twin 1296 works.
- [files] xsGetPlayerUnitIds takes a class (900 and more) and finds all soldiers of a player when it is asked for each of them: 900 archers, 906 infantry, 912 riders, 913 siege, 923 Conquistadors, 935 Petards, 936 mounted archers, 944 Hand Cannoneers, 947 scouts, 955 Scorpions. Others: 904 villagers, 918 monks, 903 buildings, 925 heroes, 959 kings.
- [game] The game cuts fractional population of a unit (attributes 21 and 26) down to whole numbers.
- [game] The code aegis works for computer players as well: their base stands within minutes.
- [game] A computer player with an AI trains units in its first seconds. Count what stands on the map, not what was planned.
- [files] New units made by triggers or scripts need numbers above everything on the map: set um.reference_id_generator in build.py.
- [game] A living unit changes sides with xsSetUnitOwner in the middle of a fight. With xsStopUnit and a stance right after it, eight of eight fought for the new side and nobody hit his own. The same in a LAN match and in both directions, also back to the old owner after the battle.
- [game] A unit without a projectile strikes from a distance when only its range is raised: a swordsman with range 5 hurt somebody 5.4 tiles away, directly and without a shot. With the pictures, the name and the icon of a monk (all of them values a script can set) it makes a caster without a data mod.
- [game] Trees: a trigger with Remove Object for player 0 and an area takes a block of nine at once. xsRemoveUnit does nothing to them, moving them away works. xsGetUnitTargetUnitId does not say which tree a villager cuts.
- [game] **A script can give units abilities, without a data mod**: riding damage, auras, slowing, poison, healing, plunder. recipes.md 2.12 and extras.xs.
- [game] Attribute 63, "combat ability", is a sum of switches: 1 ignores armor, 2 as buildings have it, 4 every hit strips a point of armor, 8 shoots at the ground, 16 as archers have it, 32 the auras of the unit work, 64 [files] grows with the number of its kind, 128 what acts on a hit works. Without 32 or 128 the ability sleeps and no error tells you.
- [game] Attributes 109 (heals itself, health a minute) and 66 (who stands up where it falls) only count for units made after the change.
- [game] A script can create the units of every nation for any player, Unique Units included. The nations of expansions that the player does not own show a padlock in the lobby, but chosen from a list of the mod they work all the same.
- [game] A match that starts in the Dark Age brings no improvement of the nation chosen in the lobby, so a script that sets every number itself knows them all. A hidden Town Center and Siege Workshop work there too.
- [game] Arrows at somebody who comes straight towards the shooter hit, also without Ballistics. Only movement to the side lets them miss. Slow infantry therefore loses clearly more on its way to archers than a rule "moving targets are missed" would say.
- [game] The extra arrows of units that fire several at once scatter and do much less than the first one. The bullets of an Organ Gun nearly all find somebody.
- [game] The blades of Chakram Throwers hurt everybody on their way at least as much as the target: against crowds they are worth a third more than their numbers say.
- [game] Areas reach fewer units than their radius says, because soldiers do not stand as close as they could: the stones of Mangonels act as if with two thirds of it, trampling elephants with half.
- [game] The wind-up before a blow costs riders and infantry nothing that shows in a battle. For shooters it does.
- [game] xsCreateUnit with foundation false also makes a finished building: a Castle created for a player in the first second stood complete at its place and served as his Castle for the match.

## 3. The script language (XS)

- Every parameter needs a default. Functions come before their use. Write `return (x);` with brackets. At most 12 arguments.
- No `!x`, no comparing of strings, no minus in front of a name (write 0 - x). In a text no `%` and no line break. Global texts do not work, keep them in an array.
- [game] `%` between whole numbers works: with it the starter rolls its dice, looks after the shop in every sixth pass and pays for places every fifth second.
- The first operand decides the type of a sum: write the decimal first (0.0 + n).
- [files] xs-check warns about every conversion from a decimal to a whole number (NumDownCast) and about a whole number written first in a sum with a decimal (FirstOprArith). The starter's rnd() has neither: xsCeilToInt(x - 0.5) rounds, and rnd(floor(x)) cuts off.
- `&&` and `||` evaluate both sides, so `i >= 0 && a[i]` still reads a[i].
- Loops are `for (i = 0; < n)`. pretty.py allows no local declared twice in one function.
- Whole numbers up to 999,999,999. No loose { } blocks.
- Names of your own must not exist in the game's files Constants.xs and Effects.xs (resources/_common/xs).
- No array exists before it has been created. The simulator reports "used before it is made".
- [game] The script gets through about 20,000 array reads in one second without a visible hitch.
- [game] `rule ... active highFrequency` ran 69 to 72 times a second on one day, 55 to 60 on another. A trigger that loops runs once a second, whether it has a condition or not.
- Put anything that has never been tried into a trigger of its own, so that an error there cannot stop the main script. Write the game's constants as numbers (gen.py does).
- [files] The numbers of constants change with updates of the game. The list in starter/ref/constants.xs is the game's own of December 2026. In it cAttributeResearch is 3, cNumCivs 62 and cSentinelEndClass 968; another list had 2, 63 and 965.
- [game] xsGetPlayerCivilization(player) says which nation was chosen in the lobby of a scenario, for people and computers, as long as the scenario leaves the nations open (lock_civ False).
- [game] A script can play a computer seat on its own: xsGetDifficulty reads the lobby's AI Difficulty, xsCreateUnit puts bought units at a spawn point, xsCreateUnit with foundation true lays a foundation that villagers sent onto it with xsTaskUnits build, and an age paid by script is finished with xsResearchTechnology after a timer.
- [reported] The update after the public preview of 9 November 2026 brings script functions for a panel that lets one player choose between two answers (xsCreateDecision, xsGetDecisionChoice, xsClearDecision), for who stands on a tile (xsGetUnitsOnTile and two more) and for the name of a kind of unit (xsSetObjectName). They are listed in part 12 of the functions. Not seen in a game yet. (preview notes, November 2026)
- [files] The game's own Effects.xs is read into every match and holds what its technologies call: the llama of the Incas, handicaps, the auras of the newest nations. It is the makers' own example of xsEffectAmount with whole classes, and its loops end with `<=` as well as `<`. (the game's files, December 2026)

## 4. Text and screen

- [game] A chat line takes one color tag, at its very start. Every further tag is printed as text, so xsGetPlayerColorTag may only stand at the beginning.
- [game] Several chat lines in one second get lost. Show important things in a panel as well (xsDisplayInstructions), and send every line through a queue that lets one out per second: say() and sayTick() of the starter.
- A chat text must not begin with the digit 0 or 1. Keep texts under 250 characters.
- The Objectives window shows only the long text of an objective, so put the heading into the text.
- [game] With an objective on the screen, the Objectives panel in the match has only two tabs, Objectives and Hints. The instructions of the scenario appear nowhere in the match, so put the rules into Hints as well. The panel pauses a match for one person while it is open.
- The text boxes lie in the upper half of the screen: point the camera about 4 tiles higher than what it shows.
- [game] xsSetColorMood had hardly any effect where it was tried. Nothing may depend on the light.
- Effects and names above heads must not hide units in a crowd: small badges, one for each group.
- Every text about an item, a power or an upgrade says who will get it. Players asked exactly that.
- [game] The timers of the game did not show on the PC where they were tried: neither xsDisplayTimer in eight variants nor the trigger effect Display Timer, with and without an objective on the screen. Three interface mods were switched on, which was not ruled out as the cause. Show a countdown as a variable in an objective on the screen instead.
- [game] **Free text that stays on the screen: the score box.** xsSetPlayerName(player, text) changes a row at any time, 105 letters fit, the box grows to the left. Silent seats (no AI, locked personality, neutral, a hidden Town Center and Siege Workshop) give rows of their own. Behind the text the score stays visible. Rows with the same score stand with the highest player number on top. Pointing at a row shows nothing.
- [files] Icons to point at exist only as buttons of a selected building. The queue at the top of the screen has one fixed text for everything in it.
- [files] xsUnsyncGetPlayerSelectedUnitIds tells what is selected, so selecting a unit can bring up a text about it. For the screen only.
- [game] The warning "... is attacking you" shows the name of the player and comes several times in a longer battle. With a long text put there by xsSetPlayerName it fills the chat with that text, so write such rows only between battles.
- [files] The game names ten colour tags for the start of a chat line: cColorBlue, cColorRed, cColorGreen, cColorYellow, cColorAqua, cColorPurple, cColorGray, cColorOrange, cColorWhite, cColorBlack, which stand for "<BLUE>" and so on. (the game's files, December 2026)

## 5. A menu of buttons in a building

How a script lets people choose something, although the game has no way to add commands. Seen working in the real game with one person.

1. Every button is a unit type that nothing else on the map uses. With xsEffectAmount(cSetAttribute, unit, ...) give it the building (cTrainLocation), its place from 1 to 15 (cTrainButton), a name (cNameId), a key (cHotkeyId), and set cTrainTime, cPopulation and all four costs to 0.
2. Show or hide it with xsEffectAmount(cEnableObject, unit, cAttributeEnable or cAttributeDisable, 0.0, player). Its text is xsSetObjectDescription. For its picture copy cIconId from a unit that looks right. Pictures must come from units, never from buildings.
3. A click trains the unit. The script finds it (xsGetPlayerUnitIds; numbers of units only ever go up, so remember the highest one seen), moves it to the hidden corner and does what the button says.
4. [game] The game draws this panel only when a building is selected or something is ordered there. Changing buttons, prices, resources or a technology does not redraw it. So after every change the script orders one button unit itself (xsTrainObject), one at a time, once more if it has not come after three seconds, and does not count it as a click. There must always be one button to order: keep an information button in the last row.
5. Give every place two units that take turns. A click then always tells which content it was meant for.
6. [game] A button keeps the key of the unit behind it, so without step 1 several buttons share one key. T cannot be used, it belongs to the gather point. cHotkeyAction changed nothing.
7. Never list a button unit among the disabled units of the scenario.
8. [game] In the starter's shop the new buttons, prices and texts stand there right after a click, without selecting the building again. Every order of a button unit writes "--Menu Created--" into the chat, that is the name the button unit has.
9. [files] A second menu behind a button needs the same guard against double clicks as a new phase, and its way back must not lie where the first menu has a button that cannot be undone. In a test, selling the last item also bought housing.

Working code: btnReady(), btn(), echo() and clicks() in starter/mod/engine.xs. The shop of the starter uses them.
- [game] A place in the last column of the panel is never empty: without a button of ours the game shows its own "Set Gather Point" there. Fill it, if only with a hint.

## 6. Several people

- [open] Whether the highFrequency rule runs in step on every PC is not known. With several people it may only read, write its own variables and call xsSendNetData; everything that changes the game happens when the message arrives. Let the simulator check this.
- [game] **The multiplayer side can be tested alone:** a private lobby with one person and AI in all other seats starts a real multiplayer match, online or with Host Game, Server, "Use Local Lan Server" (the last entry in the list). Buttons that train units, xsSendNetData, a selected hero, rows in the score box, countdowns in an objective and a whole run of an hour worked there.
- [game] **A multiplayer match that hangs on the loading screen:** look at the interface mods first, see part 9.4. It is not the map.
- [game] **Seats in the lobby.** The lobby fills the computer seats of a scenario by itself: they say AI without an arrow, and nobody can change them. A seat for people says Open with an arrow (Open, Closed, AI) and shows its number, color and nation only once somebody has it.
- [game] **Leave the nations of people's seats open** (lock_civ False). One locked nation on a seat that nobody takes keeps the match from starting: "Please select a player index for yourself as there are unclaimed slots with locked civilizations". With open nations the match starts with empty seats, and nobody has to set anything to AI.
- [game] With open nations everybody brings the one he picked last, and most of the 62 change health, attack, speed or prices of units. A script takes that back in a second: it reads every value from a computer seat, whose nation nobody can change (xsGetObjectAttribute with four arguments, xsPlayerAttribute), and writes it for the others (xsEffectAmount). 143 values for the Hindustanis, afterwards all units were equal. Which values can differ stands in the data file.
- [game] Empty seats are left out when the game numbers the players: with only the seats 1, 5, 6 and 7 taken, the script knows players 1 to 4, while triggers still use the numbers of the scenario. The place of a hidden starting building tells who sits where.
- [game] **Teams from the lobby:** the Team boxes can only be clicked when the scenario allows it (allow_players_choose_teams; lock_teams may stay on). In the first second xsGetDiplomacy shows them: ally with the same number, enemy with another one, enemy too between a player with a number and a seat without. Without any numbers the stances of the scenario stay.
- [game] People get the numbers in the order they join. A click on the number in front of a name changes it, also for an AI. Two traps: people with the same number share one player, as the note in the lobby says, and an AI that the host adds gets the number of its line even if somebody has it already.
- [game] The list of maps in the lobby shows for every seat HU or AI, the name the scenario gives the player (about 16 letters, longer ones are cut on both sides) and the nation. It is the best place to say who is who: Defender 1, Attacker (alone), Computer.
- [game] The number under Players in Create Lobby does not limit a scenario: with 2, a map of seven seats showed all of them. [open] Whether a third person could then join. Tell people to choose 8.
- [open] Nobody has played these maps on several PCs yet.
- [files] A player's number in the scenario and his place in the lobby need not be the same. Translate it once at the start (xsGetWorldPlayerId) and check it against the units that stand on the map.
- Functions with Unsync in their name answer differently on every PC. Use the answer for nothing but the screen, or send it on with xsSendNetData.
- [game] A seat set to no AI with its personality locked (AoE2ScenarioParser set_none_ai and lock_personality) still shows Open in a multiplayer lobby, so a person can take it.
- [files] The lobby sends a scenario to everybody, but not the pictures that lie beside it in the mod folder. Whoever has not subscribed sees the game's own picture of that name, for example a flag where the mod has a portal. The match itself is the same.
- [game] A 2v2 map ran with an empty seat in a local lobby: the script finds everybody by the place of his tower, gives the empty seat a number that nobody has and sets nothing for it. Battle, clock, warnings and the list of players were right.
- [reported] A scenario with only 23 triggers ran well alone and lagged badly with two people. The effect that sets a chronometer back was the suspect, which nobody proved. Keep countdowns in the script and leave only areas to triggers. (forum, October 2026)

## 7. Technologies and prices

- Guard every forced research with xsGetTechState(t, p) != 3.
- [game] Switching a technology off and on again broke the building requirement of the Castle Age. Lock it with a price (9999 food) instead.
- [game] [open] The computer's Castle Age took longer than the 60 s set with xsEffectAmount(8, 102, -1, 60.0, p) for both players: paid at 6:01, still not reached at 7:21 (the statistics Timeline shows no marker), while the person's took exactly 60 s. Cause unknown.
- Effects of xsEffectAmount: 0 sets, 5 multiplies, 1 changes a resource, 2 switches a unit on (1) or off (0), 8 changes a technology (mode 0 food, 3 gold, -1 time), 102 switches a technology off. Cost slots: multiply by -2 to drop a slot, by -1 to add one.

## 8. Simulating and balance

- The shared simulator (sim/game.hpp) finds mistakes. It does not judge balance. For balance let armies fight with the real values of the game: `python3 tools/battle.py "10 Knight" "20 Spearman"`.
- Let it press everything at random as well. That finds what no planned run would try.
- [game] Let percent bonuses add up, never multiply. With multiplying, four harmless upgrades on one unit type took 9 attack to 50, and a top player found it at once. Test one-unit armies with every matching upgrade, not only mixed ones.
- A published map can write a small record of every run (about 30 KB) that players send in. A recording (.aoe2record) holds the clicks, not what the script offered.
- A win rate needs 300 simulated games or more. With 150 it can be off by 8 points.
- Win rates near 0 or 100 cannot be compared. Give every game a random factor for the size of the waves and fit at which factor a player wins half of them: that puts all levels on one scale and shows whether Normal is really the middle. 200 games a level give about 3 percent. tools/levels.py does it with any simulator.
- [game] In one map the real defenders died two to three times as fast as in the simulator. The reason was a mistake the simulator did not know: units with a name of their own stop following their type (see part 2), so no hero had ever grown. When game and simulator disagree that much, measure single values in the real game first, then put what was found into the simulator, and only then change the balance.
- A hidden test mode that plays by itself, switched on by one trigger, gives real matches without anybody clicking. Leave test maps out before publishing.
- [game] The game's own computer player does not understand an economy where units are bought at once: at Standard it bought no army in 7 minutes, it only aged up and took the center with its starting units. Script the opponent instead.
- [game] Powers and items that answer to a death add up over everybody who stands near: six heroes with "enemies that die near this hero often rise for you" made about 200 fighters out of one wave of 100. Let every fallen unit rise once at most, and let only the strongest of several auras count.
- [files] Is it as hard for a team as for one player? Give every simulated run a random factor on the size of the waves and fit at which factor half the runs are won, once alone and once for each size of team. Then set the extra waves for a team so that both figures agree, for every level by itself. 100 to 160 runs give 3 to 5 percent. A wave that only grows with the sum of the armies is too easy for a team.
- [game] The battle simulator against the real game: in 879 small duels (5 to 60 units, 110 kinds of units against the usual ones) the same winner in 91 of 100, correlation 0.95; in twelve battles of 40 to 210 mixed units the same winner in 10 of 12, with real battles about 12 percent longer.
- [files] When an army has a price and also a size limit, let the size follow the price exactly. With coarse sizes some squads took half the room for their gold, and late in a match nothing but masses of these could win. Look for such holes with a search for the best army within gold and room, not only with fair duels.

## 9. Data mods

### 9.1 The data file

- genieutils-py reads and writes empires2_x2_p1.dat. Always start from the game's own file, never from the last build. After a game update build again: an old data file can stop working.
- Every nation has its own copy of every unit, and civ 0 is the owner of nature with a list of its own. A change has to reach every copy that is used.
- Do not loop over bare number ranges: 293, the female worker, lies between the relic carriers.
- Resources: 0 food, 1 wood, 2 stone, 3 gold.
- New things get numbers behind the game's own: units from 2750, graphics from 21001, texts from 420000 (December 2026).
- What can be trained and built also depends on resources/_common/dat/CivTechTrees/<NATION>.json.
- [game] A computer player gets along with a nation whose units are all changed: on Arena it herded, hunted, mined, built houses, stores, fields and a barracks and moved up an age. [open] It will probably never train a unit with a new number, because its scripts only name the game's own units.
- [files] No land unit of the game has a collision size above 0.5. Keep that for giants as well and enlarge only their outline. [game] Giants made that way walk, fight and carry infantry without getting stuck.
- [game] The game itself plants an arrow wherever a shot lands beside its target, whatever the shot looks like: graphic 3155, 11 pictures for 45 seconds. Spear 2512, hook 9531, dart 12164 and burning arrow 12831 are its relatives. Nothing in the data file refers to them, so a mod without arrows has to give these five graphics a picture of its own, for example a burn mark. S.marks in sprites.py does it, [open] in the game.
- [game] The health bar over a building floats 24 x half its width in tiles, rounded up to whole tiles, + 48 x outline_size_z + 2 pixels above its middle, counted in x1 pictures. So the part before outline_size_z is 26 for 1 by 1 and 2 by 2 tiles and 50 for a Town Center. Measured by laying the sprites over screenshots, good to one pixel (collision_size_x and outline_size_z): a mast (0.5 and 3.0) 170, a beam tower and a wall (0.5 and 5.0) 266, a house (1.0 and 2.0) 121, a Donjon (1.0 and 5.0) 267, a Town Center (2.0 and 3.5) 217. New buildings that are lower than the old ones need a smaller outline_size_z, or the bar hangs far above them; S.building and S.wall set it. Over units another rule holds that is not known: 43 pixels for a cart (2.0), 73 for a mech (3.0), 101 for a giant (5.0).
- [open] That rule does not hold for the barracks (3 by 3 tiles, 1.5 and 2.0): its bar floats at 180 pixels, where the rule says 146. [game] The 180 is certain: the sprite was laid over the screenshot, and nothing in the picture or the technologies explains it. The barracks is the only measured building of 3 by 3 tiles and also the only one with hill_mode 3, so either could be the reason. hill_mode 3 is on barracks, range, stable, siege workshop, smithy, monastery, university, market, castle, dock, mill, camps and wonder; the measured ones above have 0, the Town Center 2. Do not trust the rule for any of these before one more of them has been measured.
- [game] An effect command of type 8 changes a technology for one nation: attribute 6 its picture (a = technology, b = 6, c = -1, d = number of the picture), 7 its name, 8 its text; the long text has the number of the short one plus 20000. The picture was seen, [open] for name and text. [files] The game itself uses 7 and 8 that way, and also 4 for the building, 5 for the button and 11 for the key. S.technology writes such commands.
- [game] The tips on the loading screen are the texts IDS_CIVTIPS_<number of the nation>_0 to _3. Texts with names go into the same file as those with numbers.
- [game] civilizations.json may name a new nation (internal_name). futuravailableunits.json must then list exactly the same nations, and the game looks for the pictures <Name>Icon, CivEmblem<Name> and IconsMenuTechtree<Name>.
- [game] The tooltip of a unit is the text with its creation or description number + 20000, the help text + 79000. The screen for picking a nation splits its description at fixed headings, so copy those from the game's own texts.
- [game] Keep the names of ages no wider than "Imperial Age", or the technology tree cuts them off. A tile there has room for two short lines. The title of the panel at the bottom holds about 14.3 times the height of its letters (Liberation Serif Bold measures it well); a longer name loses its first letter.
- [reported] New in the data file with the update after the public preview of November 2026: flag 64 on the task Stingers (157) lets a unit act when it is hit instead of when it attacks, the Phantom Var of a ground says what it is (2 forest, 4 farm, 8 shallows to build on, 16 pasture), and walls, gates and farms are unconvertible by the hero flag "cannot convert" instead of by their class. (preview notes, November 2026)
- [reported] Sounds are packed in Wwise files whose numbers are not the numbers of the sound events, so a sound cannot be swapped by the name of a file alone. In autumn 2026 replacing one with a .wav worked for interface sounds only. The update after the preview of November 2026 ships wwise/AudioDefinitions.zip, the list of all sound events. (forum and preview notes, 2026)

### 9.2 Sprites (.sld)

- Layer 0 picture, 1 shadow, 2 click mask, 3 damage, 4 player color. Without a click mask that covers the picture, things are hard to click.
- 16 sides: the first looks to the right, then clockwise, so 4 looks at the viewer, 8 to the left and 12 away. Frames are stored side by side; their number must fit frame_count and angle_count in the data file, which can be changed to fit.
- sequence_type of a graphic is a sum: 1 it moves, 2 it has sides, 4 it starts anywhere (or a group moves in step), 8 once only. So 7 for standing, 3 for walking, attacks and work, 11 for falling, 1 or 5 for a loop, 9 for something that happens once, 2 for arrows.
- Names of new files need a sign of their own (the art kit takes u_own_, b_own_, p_own_, e_own_). `p_arrow_x1` would replace the game's arrow for everybody, in every match, while the mod is on.
- A layer that says it is there but has no data can crash the game, the click layer the moment the mouse is over the picture. art/sld.py writes all layers whole.
- The art kit (art/, art.md) draws units, workers, buildings, effects, shots, ground and icons and writes these files.
- A file that takes the name of one of the game's own is needed as _x1 and as exactly doubled _x2, or the old art flickers back when zooming. [game] New names worked with _x1 alone.
- Replace every animation of a unit, also idleB, idleC and all worker jobs, or the old art flickers back.
- Easily missed pictures: dead_fish.walking_graphic (a shot in flight), type_50.attack_graphic_2 (a second attack), creatable.special_graphic, and the four graphics of every work task. Part 9 of art.md lists all places for pictures, and what walls, gates, trees, ore, animals, cliffs and flames want.
- One tile is 96 by 48 pixels at x1. The game's foot soldiers are about 38 pixels high there, riders about 61 without their lance.

### 9.3 Shots (what a unit fires)

- [files] The game's arrow has 32 directions with 11 tilts each: the first direction points right, then clockwise, and the tilt goes from 75 degrees up to 75 degrees down. sequence_type 2, mirroring_mode 24. What tumbles has one direction and many frames, as the stone of the Mangonel.
- [files] The sound of a shot in flight sits on its graphic, its trail in dead_fish.tracking_unit, its impact in dying_graphic. The game has a laser sound of its own (656, Wwise 1794920366) and one for rockets (671, Wwise -922017041).
- [files] Many units share one shot number. If one of them gets a shot of its own, repeat every technology command of the old number for the new one, above all Ballistics and Chemistry, and do it for every nation.
- [files] A thrown axe has 32 sides with 10 steps (sequence_type 3, .03 seconds each), a stone one side with 30 steps (sequence_type 1). The shadow on the ground is a delta of the graphic: 3379 arrow, 3392 bolt, 3381 axe, 3383 ball, 3395 stone.
- [game] A script can do it without a data mod: cProjectileUnit gives any unit any shot of the game, and speed, arc, trail and hit of a shot are attributes too. Seen: laser with its impact, thrown chakram, rocket, a slow orb that wears the picture of a prop, a trail of smoke, an explosion at the end. art.md part 6 has the numbers.
- [files] type_50.graphic_displacement is the place where a shot starts: sideways and forward in tiles, height in steps of 24 pixels (a tile of height is 2.45 of them in the art kit).
- [files] Only the first shot of a unit hits with the attack of the unit. All others, also the extra arrows of towers, castles and town centers, hit with the attack list of the shot itself, and technologies raise that by the number of the shot (Fletching, tower upgrades, Chemistry). A copy under a new number without those lines stays as weak as on the first day. S.projectile copies them. For buildings it is simpler to leave the game's shots under their own numbers and to change only their picture, nation by nation: 504, 505, 54 and 746, and 517, 518, 328 and 747 after Chemistry.
- [files] Towers and castles make their only shooting sound through the picture of the shot.
- [game] A trail is a row of copies of one effect. dead_fish.tracking_unit_density is the distance between them in tiles: at .45 the puffs stand apart like pearls, .17 to .26 make one plume, the game itself takes .025 for gunpowder smoke, .12 for a fire ship, .2 for stones and .4 for burning arrows. Give the effect sequence_type 9, so that every puff begins with its first picture, and short pictures (.045 seconds), so that no two in a row look alike.
- [game] Drawn shots with 32 sides and 11 tilts, thrown and rolling ones, a trail and an explosion of one's own: all seen, all right. Nobody has listened to the sounds yet.

### 9.4 Portraits, icons and panels (widgetui)

- [game] **An interface mod with a widgetui/materials.json of its own makes every multiplayer match hang on the loading screen,** on any map, online and in a LAN, if it was on when the game started. Found on 31 December 2026 with single matches: a mod with nothing but this one file was enough, without it the same matches began within 25 seconds. Switching it off helps only after a restart of the game. So such a mod is for playing alone. Say so in its description and on the page of the mod it belongs to. [open] Whether the file can be made in a way that does not do this.
- [game] The game reads widgetui/materials.json once, when it starts, and only from an interface mod that is switched on. The data mod's own materials.json is ignored, its icons.json is read. So pictures of your own need a second, small mod that only names them; the picture files may lie in the data mod.
- [game] New names work only in materials.json, not in morematerials.json. Take single files ("Type": "Texture"). A sheet works too if it has a name of its own, an entry in AtlasTextures, and its three sizes as .dds in the interface mod: widgetui/textures/atlas/UHD, HD and SD, the last one half as large.
- [game] Two places draw only what was loaded when the game started, so their pictures have to lie in the interface mod itself: the panel with the scores, for which single files marked "Cached": "precached" are enough, and the drop-down list of the technology tree, which needs a sheet.
- [game] The pictures for victory and defeat (resources/_common/wpfg/resources/dialog/dialog_victory2.png and dialog_defeat2.png, 1032 by 441) are read when the game starts. In a data mod they do nothing, in an interface mod they work, but then in every match. After a defeat the game draws the victory picture too and lays the other one over it, so the defeat has to cover everything the victory shows: use one outline for both. The two _blurmask2 files belong to them: red for the dark field, green for what shines.
- [game] How these two are stretched over the screen: between x 129 and 903, above y 258 and below y 309 every pixel keeps its shape. The columns outside are drawn out sideways and the rows between upwards. So keep ornaments out of there and make the outer columns all alike.
- [game] Pictures the game already has a name for (food, wood, gold, stone) are replaced under that name. The game keeps whichever it loaded first until it is closed.
- [files] Sheets that materials.json marks "Cached": "none" (panels of the nations, chat, objectives) are loaded only when needed. By then the data mod is active, so single files in it are enough. All others need names in the interface mod.
- [game] The interface mod may also point the game's own names at single files under the game's own path: emblems, buttons, resource pictures and menus of a data mod all show that way. With the data mod off, the same path leads to the game's own picture. But the game keeps what it loaded first, so after a match with the mod its emblems stay in the lobby until the game is closed.
- [files] The emblem at the top right of a match is textures/ingame/icons/civ_techtree_buttons/menu_techtree_<nation>.png with _hover and _pressed, not the one in textures/menu/civs. The age badges on the technology tree page are textures/menu/techtree/techtree_<dark, feudal, castle or imperial> age.png.
- [game] A resourcepanel.json in a data mod makes the whole resource bar disappear.
- [game] The loading picture is resources/_common/wpfg/resources/loading_slash.png in the data mod.
- [game] On the page of the technology tree the small signs of the resources in tooltips stay blank until a match with the mod was loaded once.
- The interface mod holds a copy of the game's list of pictures. After an update of the game it can be out of date: if ordinary icons go missing, switch it off and build again.
- [game] When two mods replace the same file, the one higher in the list of mods wins. An interface mod with icons of new units still worked at the very bottom of the list, beside three others.
- With several interface mods switched on, let the uppermost materials.json hold the names of all of them, so that nothing depends on their order.
- [game] A new unit gets its key from hot_key and the hot_key_id of its training place, the number that belongs to the place on the panel (HOTKEY in sprites.py). Place 5 has no key, T belongs to the gather point.
- Never let two units share an icon: one portrait file of the game doubles as the icon of a building. [game] Number 94 of the building icons is a command picture (paper lanterns) and shows that whatever a data mod brings, so leave it out: a picture that keeps the game's name shows the game's picture.
- [game] resources/_common/wpfg (emblems, menu art) does load from a data mod.
- The pale parts of panels must stay pale, because the game writes dark text on them.
- Four panel styles, CivPersian, CivThracian, CivGreek and CivMacedonian, name their age badges Archaic, Civic, Classical and PaphosImperial. The game asks for Dark, Feudal, Castle and Imperial, so add those names.
- [reported] The update after the public preview of November 2026 reads a moddedmaterials.json, in which a mod names only its new or changed materials instead of carrying the whole materials.json. Try it as the cure for the hanging multiplayer matches above as soon as a game has it. Screens, panels and materials are then also read again when a mod is switched on or off, without starting the game again. (preview notes, November 2026)

### 9.5 Ground and random maps

Random maps have a guide of their own, maps.md, with a starter and a checker. Below is what our mods saw.

- Ground: resources/_common/terrain/textures/2x/<name>.dds, DXT1, 3 mip levels. The same name replaces the game's.
- [game] All 73 ground pictures that a map can show were replaced that way, sea, snow and ice included. terrain_block.terrains[i].name_2 in the data file says which ground uses which file. The formats differ (DXT1 with or without smaller copies, DXT5, BC7), so keep the header of the game's own file: 128 bytes, 148 for BC7. On top of the water the game adds its own glitter and the foam at the shore.
- [game] A ground picture covers ten by ten tiles. Its right side points up and right on the screen, its bottom down and right, and everything is flattened by half. So lines that shall run level on the screen go down to the right at 45 degrees in the picture, and a drawing has to be stretched to double height before it is turned.
- [game] The ground types called Moddable (84 to 87) turn into plain grass when a map is made. 83, 100, 102 and 129 worked.
- [game] Random maps go into random-map-scripts and show up under Map Style: Custom, those of a data mod only while it is chosen. Their picture is a question mark; one was tried at nine places of the data mod and none was read. Its place is beside the script, under the script's name: a PNG there showed in the list, with a map outside a data mod. Entries in a maps.json appear in the Standard list, but the match then fails to start.
- [game] A map that only shows things in rows: one small create_land for every place, each with its own land_id, then create_object with place_on_specific_land_id and set_gaia_object_only. About 140 lands worked. `#const NAME number` names any unit or ground. Mines, berries and trees are not put on the rock ground 40.
- [game] A player gets ships only where a land of his own is water. Give everybody a second, small create_land with terrain_type WATER. Orders with set_place_for_every_player then run once for each of his lands, so the orders for the town need `terrain_to_place_on GRASS`, or a town center stands in the sea. Keep the second land about 20 tiles away from every beach. Docks can be placed where the sea is WATER, not where it is MED_WATER.

### 9.6 Abilities without a script

- [game] Copy them from a unit of the game that has them: task 155 changes units nearby, 157 whoever is hit, 154 brings resources for a kill, 158 turns a unit into another one at a share of its health, 105 heals. 155 and 157 also need their switch in attribute 63 (type_50.break_off_combat in the file: 32 and 128). starter_data/abilities.py does all of it, every ability in it was seen in a match.
- [game] A slowing lasts exactly as long as the task says, counted from the first hit, and hits in that time do not prolong it. Losing health adds up with every hit. For shooters and engines the task belongs to the unit, on its shot it does nothing.
- [game] Of two auras for the same kind of unit and the same attribute only one counts.
- [game] blood_unit_id with storage flag 32 leaves a second unit behind, as the Konnik does.
- [files] The Guecha Warrior does the same with storage flag 2. Infantry can ride in any unit of class 13 that has trait 1 and a garrison capacity. friendly_fire_damage in the data file is a factor, the game itself uses 1, 0.5 and 0. [open] for units of our own.
- [game] Workers can mend soldiers: the healing task (105) of the Warrior Priest 1811, once for every class of soldiers, placed before their own repair task. A bear went from 10 to 104 health. The repair task (106) itself does nothing for soldiers. Everybody heals from 4 tiles away, because technology 407 sets resource 90 for all; for a hammer it has to be set back after that technology. mends() in abilities.py does all of it. With 0.3 he walks right up to the bear.

## 10. Installing and publishing

- Local mods: Games\Age of Empires 2 DE\<profile>\mods\local\<Mod>, with only info.json, thumbnail.png and resources. The thumbnail must be a PNG. The game rewrites info.json: leave it alone in an update. The Mod Manager shows a black picture for every local mod, that is normal.
- Inside resources: _common/scenario for maps, _common/dat for the data file, _common/drs/graphics for sprites, en/strings/key-value/key-value-modded-strings-utf8.txt for texts.
- [game] The game finds new mods only when it starts. Restart and Play Again load a scenario file anew, so a new build of a scenario needs no restart. A new picture or data file does.
- [game] A scenario starts from Single Player, Skirmish, Game Mode: Custom Scenario. A data mod is picked in the same place under Data Mod, and the game forgets that choice after every match.
- [game] A data mod can bring its own scenarios in resources/_common/scenario. The list of scenarios shows them only while that data mod is chosen, together with all others.
- Mods that replace the game's units change every scenario too. Leave Data Mod on Default when testing one.
- [game] An old or a subscribed copy can load instead of the new one. Print the version in the first chat line. The game has also switched a subscribed copy on by itself.
- Publish from mods\local while signed in to the Mod Manager.
- [game] In Update Mod, File Details counts only the files under resources: a mod with one scenario showed 0 MB (1 files) with info.json and thumbnail.png beside it.
- [game] The Update Mod form shows the published description as one paragraph without its line breaks, so text added at its end follows after a space.
- [game] Check For Update on the subscribed copy fetches a new version at once; the list of scenarios then shows the time of the upload in UTC.
- [reported] From the update after the public preview of November 2026 a changed data file no longer breaks a running game: the change counts when the next single match or scenario test starts. Until a game has it, close the game before copying a data file. (preview notes, November 2026)
- [reported] Publishing failed for one person because the thumbnail was called .JPEG, and for everybody for some hours on 18 October 2026. When Submit shows a circle for a second and then nothing, check the names of the files first, then try again later. (forum, October 2026)

## 11. Replays

- A replay does not load script mods. Its header holds the script already compiled. Reading the game's memory gets players thrown out.
- Attribute 250, idle time, moves only every 5 real minutes.
- The game lists a building only once it is finished. When and where it was placed stands in the commands of the replay.
