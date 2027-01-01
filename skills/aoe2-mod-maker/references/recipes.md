# Recipes: how the parts of a mod are made

Every part below was built for a real mod. **[game]** = seen working in the real game, **[files]** = checked in the simulator or in the files, **[open]** = not tried yet. facts.md holds the rules behind them, art.md everything about pictures.

Contents: 1 from an idea to its parts, 2 a scenario mod: menu and shop, waves, rounds, heroes, powers, places, computer players, several people, ages, end and restart, testing itself, abilities by script, 3 balance, 4 a data mod: values, new units, abilities, nations, technologies and texts, random maps, panels, 5 replays, 6 the page of a mod

## 1. From an idea to its parts

First decide which kind of mod it is. **Scenario mod**: new rules on a map of its own, everybody can join a lobby with it, the script does the work. **Data mod**: new units, nations and looks for normal matches, everyone who plays needs the mod. Both together are possible, but then the data mod has to be picked by hand every time.

| the idea needs | part | where |
|---|---|---|
| choices without new keys: shop, upgrades, cards, spells | buttons in a building | starter, 2.1 |
| enemies that come in waves, survival | waves | starter, 2.2 |
| buy, watch a battle, buy again (auto battler) | rounds | 2.3 |
| one strong character who grows | hero, levels, items | starter and extras.xs, 2.4 |
| things that happen by themselves around him | powers | extras.xs, 2.5 |
| territory, income without villagers | places | extras.xs, 2.6 |
| an army that grows by winning | fallen enemies join | extras.xs, 2.6 |
| carry something out, escort, steal | cart | extras.xs, 2.6 |
| one against hundreds | a horde | 2.2 |
| dig tunnels, open the map piece by piece | blocks of trees | 2.6 |
| auras, poison, slowing, healers, plunder on a map of your own | tasks given by the script | extras.xs, 2.12 |
| an opponent who is always there | computer player by script | extras.xs, 2.7 |
| two or more people | clicks as messages | 2.8 |
| the same for every normal match | a task copied from a unit of the game | starter_data/abilities.py, 4.3 |

What the game does not give: no own windows or bars on the screen (only text panels, timers, buttons), no aiming of spells with the mouse, no camera that turns, no more than about 400 units at full speed, no saving between matches. An idea that hangs on one of these needs another form or should be dropped. Say so before building.

Work in this order, it saves the most time: the smallest version that is fun for two minutes, played by a person; then more units, prices and looks. Test the one thing nobody has tried yet first, on a map that does nothing else.

## 2. A scenario mod

### 2.1 Menu and shop [game]

The starter has a working shop: `GOODS` in data.py holds place, picture, price and text, `menu()` says what is offered now, `press()` what a click does. More pages: a variable for the page, one button that changes it, and another number for `sig` in `btn()` so that the button knows it has changed. Cards ("take one of three") are the same thing with a page that closes after one click. Prices that grow with every purchase keep one good thing from being the only answer.

### 2.2 Waves [game]

In the starter: `wave()` makes them, `play()` notices when all have fallen. What makes waves good: a pause of 20 to 30 seconds with something to buy, a button that calls the next one early, a new kind of enemy every few waves, a boss every fifth. Counts and health grow by a table, never by a formula nobody can read. Enemies need an attack-move and every second a new order for whoever has nothing to do, or they stand about. Large waves come in several seconds, 50 to 70 units each, so that the game does not stutter.

**A horde around one hero** [game]: 300 enemies that all hunt one rider work and look good. With their normal size she gets through 43 percent of the way she could have gone, with a footprint of 0.08 (collision size) 58 percent, with the riding damage of the game (`tramples()`, 2.12) 70 percent. Played by hand she felled 1725 in 90 seconds with blades by script. Give a new order only to those who have lost her, 70 a second at most. While all 300 look for their way at once, the fast rule falls from 57 to about 10 runs a second for moments, so nothing important may depend on its pace.

### 2.3 Rounds [game]

A small machine with one number for the phase: planning (buy, place), battle, result. Each phase has a time when it ends (`gT0`), nothing else changes it. How a battle runs: both armies are made by the script from what was bought, attack-move straight ahead, are looked after every second, and are cleared away afterwards. The loser loses life by what is left of the winner, for example 2 + 2.5 times the round times that share. A battle needs a time limit, and after it everybody loses health slowly until one side is gone, or two armies stand facing each other for ever.

### 2.4 A hero with levels and items [game]

`gain()` and `grow()` in extras.xs. Values belong to the kind of unit, not to the single one, so every hero needs a unit number of his own that nobody else on the map uses. **Always work out his values from the beginning** (basis + level + every item), never add to what is there: after a respawn or a sold item it would be wrong. Items are a table (name, what it does, how much, price) and six places. A hero who falls comes back at the camp after some seconds, with his level.
Health changed with cHitpoints is given to living units as well. Show the level with xsSetUnitCaption, a few letters only.

### 2.5 Powers that work by themselves [game]

`powers()` in extras.xs: every power has a level from which it works, seconds between two uses, reach, strength, and an effect. Damage is done by taking health away. The usual kinds: around the hero, the nearest enemy, a chain from enemy to enemy, a burning ground for some seconds, slower enemies (walk speed belongs to the kind of unit, so give them an order to stop now and then instead), healing friends, a chance with every blow (chance per second = chance times blows per second).
Search for units near a place once a second and spread many searches over the second. 20,000 array reads in a second are fine.

### 2.6 Places, income, joining, escorts

- **Places to hold** [game]: `places()`. Whoever stands there alone for some seconds gets it. Income goes to the resource bar with xsSetPlayerAttribute. Pay often and little (every five seconds), people see it better. A place that belongs to nobody must be marked with plain decoration.
- **Income without villagers** [game]: pay for every base that stands, and half for one that is below half its health. Take away the villagers with `disabled_units` in build.py.
- **Who falls joins the winner** [game]: `seen()` and `joins()`. The place of every living unit has to be written down each second, because a fallen one tells nothing any more. Limit the army, or the winner of the first fight has won the match.
- **Changing the owner of a living unit** [game]: xsSetUnitOwner(u, p, true), then xsStopUnit(u) and a stance, because it still has its old order. Also stop those of your own who were just hitting it. Eight of eight changed sides in the middle of a fight, nobody hit his own side, and they followed orders at once.
- **Cart** [game]: `cart()`. It goes to whoever is alone beside it and follows the nearest, so one man left behind holds it there. Name or color the places it can be brought to: two flags that look alike get mixed up.
- **Digging through a forest** [game]: every block of three by three trees has its own trigger (Remove Object, player 0, that area), the script switches it by a variable. xsRemoveUnit does nothing to trees. 34 blocks opened without one tree left, about three seconds each, and 60 of 60 enemies found their way through the tunnels. xsGetUnitTargetUnitId does not say which tree a villager cuts: take the nearest tree within two tiles once he has stood still for a second. The trees keep 200 health until the block goes.


### 2.7 Computer players

- [game] A computer player with an AI does what it wants. Set the AI to None (`set_none_ai()`) and let the script play for him: he "buys" through the same functions as a person, without buttons.
- `choice()` in extras.xs: every second or once a round it gives each thing it can afford a value and takes the best. What goes into the value: how good it is against what the enemy fielded last time (a table made with battle.py), how many it has already, how much is missing in the front row, and a little luck. Then fixed plans for the big steps ("next age in round 4 or 5").
- Easy, Normal and Hard differ in how well it reads the enemy, how much luck is mixed in, and when it takes the big steps. Extra gold is the last thing to use, people notice.
- [files] An opponent that pays like a person in a real-time map: units by xsCreateUnit at its own building with the price taken by xsSetPlayerAttribute, a base as a foundation (xsCreateUnit with foundation true [open]) that its workers build after a default order on it (xsTaskUnits), an age-up as a timer and then xsResearchTechnology. Counters from a table of digits per line against ten kinds, made from the battle model's equal-money fights. xsGetDifficulty() gives AI Difficulty from the lobby, 4 Easiest to -1 Extreme [open]. Its seat needs no AI and a lock, as in 2.8.

### 2.8 Several people

- [game] One source for all maps: what a person owns is an array with one place for each player, what a side owns an array with one place for each side. Start this way even for one player.
- [files] `findSeats`: at the start find out which places are played by a person, a computer or nobody, by xsGetPlayerType and by looking whose units stand on the map. Empty places get the script as player, somebody who leaves too.
- [files] Everything a person does travels as a message, see the end of extras.xs. The fast rule must not change anything itself.
- Chat, panels, timers and views have a player number: use it, or everybody sees everything.
- [open] The maps made this way have not been played on several PCs yet.

### 2.9 Ages

- [game] **Real ages**: keep the Town Center's own research and set price and time by script. Give all improvements of the age for free the moment it is reached: xsResearchTechnology for each, only if xsGetTechState is not 3. Hold an age back with a price nobody can pay, never by switching the technology off.
- [game] **Ages of your own**: everybody starts in the Imperial Age, the script decides what can be bought, and cAttributeCurrentAge shows the age on the screen.

### 2.10 End, restart, help

- [game] The end: `xsDeclareVictory(player, true)`, for a duel also false for the other. Say what happened in a panel first. Victory conditions of the scenario: VictoryCondition.CUSTOM, or the game ends it by itself.
- [game] Several matches in a row count through the resource bar: a win is 1 wood, a loss 1 food.
- Rules belong into Objectives and Hints, made from data.py so that the numbers always agree. People read three lines at the start of the match and nothing else: say what to do now.
- Countdowns and other numbers that change: trigger variables in an objective that is shown on the screen. The game's own timers (xsDisplayTimer, Display Timer) did not show at all on the PC where they were tried.
- [game] Lines that stay on the screen, for heroes, levels or goals: rows of the score box, changed at any time with xsSetPlayerName(player, text), up to 105 letters. More rows come from silent seats: no AI, neutral to everybody, a hidden building so that they stay alive.

### 2.11 A map that tests itself [game]

One trigger, switched off for players, sets a variable at the start. With it the script makes all choices (`choice()` for the person as well), the match begins by itself, and `logw()` writes everything that counts: army, gold, losses and length of every fight. Start it, leave the PC alone, and read the record with `sim/readlog.py`. This is how the difference between simulator and game was found. Names of such maps end with _TEST and never get published.
For a single question (does this ability work, how fast, how long) take tools/measure.py: a list of small scenes becomes a map that plays them and writes down health and pace of everybody once a second. Always put somebody without the new thing beside it. The numbers in 2.12 and 4.3 come from such maps.
- [game] Hundreds of small battles at once: 36 places on one map of 280 tiles, squads made by xsCreateUnit and sent with an attack-move, the health that is left as five whole numbers for each battle in the record. 879 battles with 25,000 units took eleven minutes and corrected the simulator in one go. Compare first, then change the rules one at a time and keep what lowers the error.

### 2.12 Abilities by script [game]

Units on a map of your own can get abilities without a data mod, also units that already stand there. The functions are in extras.xs, and all of them were measured in a real match:

| ability | function | what was seen |
|---|---|---|
| friends near it are faster (attack 9 or reload 10 should work the same way) | `auraTimes` | 1.0 became 1.5 within 6 tiles, the game draws the circle |
| enemies near it crawl | `auraTimes(..., 2)` | 0.90 became 0.45 |
| friends near it heal | `auraHeals` | 120 a minute = 2 a second |
| whoever it hits walks slower | `slows` | 0.90 became 0.54 at 40 percent |
| whoever it hits loses health for a while | `poisons` | melee and shooters. Every hit adds its own dose |
| heals wounded friends like a Monk | `medic` | 2 a second, told or by itself |
| gold for every enemy it defeats | `plunders` | 5 each |
| hurts what it rides over | `tramples` | 87 of 300 hurt in 18 seconds |
| ignores armor, strips armor | `wake(unit, 1)`, `wake(unit, 4)` | full damage; one point less with every hit |
| heals itself, or another stands up where it falls | attributes 109 and 66 | only for units made after the change |

Auras need `wake(unit, 32, p)` and everything that acts on a hit `wake(unit, 128, p)`, or they sleep without a word. The values belong to the kind of unit of one player, never to a single man: take a kind nobody else uses. The panel shows what an aura does, xsGetUnitAttribute does not.
Some units of the game carry an aura that only has to be woken: Town Center (109, 71, 141, 142: 34 as the sum, heals 15 health a minute within 10 tiles), and heroes such as Richard the Lionheart 160, the Black Prince 161, Roland 166, Cusi Yupanqui 749, Kotyan 1267, Dmitry Donskoy 1730, Subotai 698, Zawisza 1078 (32: 10 percent faster within 8 tiles; seen with Richard and the Town Center).
Did not work by script: turning into another unit at some health (158), an extra unit with every trained one (156), growing with lost health (160), the Samurai's dash (133).

## 3. Balance

1. **What is a unit worth?** `python3 tools/battle.py "10 Knight" "20 Spearman"` lets them fight 200 times with the real values of the game: attack and armor classes, reload, arrows that miss, bodies that block. Upgrades are written behind the name: `"10 Knight atk+4 hp+20"`. It knows the special traits of the Unique Units (ref/traits.json; plain at the end leaves them out), but no healers, no retreat, no hills. Its rules for arrows, volleys, stones and wind-ups are fitted to 879 small battles fought in the real game: the same winner in 91 of 100, correlation 0.95.
2. **Prices**: let everything fight everything for the same gold. Nothing should be off by more than a quarter, and nothing should beat all others.
3. **Counters**: a counter should win clearly for the same price, not for half of it, or it decides everything.
   **Many squads or nations** need four measurements, because each finds what the others miss. Worth: some thousand battles between mixed armies of random nations with the same gold, a regression says what one soldier is worth, and three or four rounds with the new prices settle it. Masses: armies that are mostly one squad; what wins too much there gets dearer. Whole matches: computers play each other, and a regression of how every battle ended on the gold in every squad shows what is off in real use (siege weapons were a tenth too dear, although the first measurement called them fair). Somebody in love with one squad: a player who buys it whenever he can, once for every nation; that finds upgrades that pay too well or too badly.
   **Upgrades** that turn every squad of a kind into the next unit: a price of two and a half times what one squad gains makes them pay from the third squad on. Cap it at what 400 gold of squads gain (a tenth of a late army), or nobody can afford the upgrade of an expensive unit, of which a player has only two or three.
4. **Whole matches**: the simulator plays with bots of different skill. Take 300 matches or more for a win rate. Aim: somebody who plays decently beats Easy nine times out of ten, Normal every second time, Hard now and then. Whether Normal really lies in the middle does not show in win rates: `python3 tools/levels.py` gives every game a random size of the waves and says at which size the player wins half of them, for each level.
5. **Is there always something to decide?** Print gold, army and age for every round. If the best choice is always the same, change the prices.
6. The real game decides. Compare the record of a real match with the simulator before changing numbers. Real defenders died two to three times as fast as ours in long fights.

## 4. A data mod

### 4.1 Values [game]

`change.py` of the data starter shows the pattern: change every nation's copy, build, read the report. `lookup.py` answers questions about the game's data file: `find archer`, `unit 74`, `uses 74` (every technology and unit that has to do with it), `task 155`, `tech loom`, `table units.csv`. `stage.py` makes a map on which everything that has changed can be seen at work.

### 4.2 New units [game]

`S.new_unit(f, like, name, building, place, ...)`. Take the unit "like" from one that already does what the new one should do: a thrower from the Throwing Axeman 281, a healer from the Monk 125, a rider who gets off from the Konnik 1225. A unit nobody can train, which only comes out of something else: `A.child(...)`.

### 4.3 Abilities without a script [game]

abilities.py copies them from units of the game. All of them were seen in a real match:

| ability | call | what was seen |
|---|---|---|
| gold or another resource for every kill | `plunder` | 15 gold after three kills |
| another unit stands up where one falls | `leaves`, with `child` | yes |
| turns into another unit below or above some health | `becomes` | Knight to Cavalier, keeps its health |
| heals or fades by itself | `heals` | 120 a minute are 2 health a second |
| slows whoever it hits | `slow` | 0.90 becomes 0.54 at 40 percent. Lasts exactly as long as you say, from the first hit. Hits in that time do not prolong it |
| poisons whoever it hits | `poison` | every hit adds its own dose |
| changes something else on a hit | `on_hit` | speed and health were tried |
| makes friends near it faster, stronger, healing | `aura` | the game draws the circle by itself |
| weakens enemies near it | `aura(..., enemies=True)` | yes |
| heals wounded friends like a Monk | `medic` | told or by itself |
| ignores armor, strips armor | `switch` | full damage; one point less armor with every hit |
| workers mend soldiers with the hammer | `mends` | yes, with exactly these tasks in another mod: 2 health a second |

These work for melee units and shooters alike. **Auras and everything that acts on a hit need a switch besides the task:** attribute 63, "combat ability" (type_50.break_off_combat in the file). 32 wakes auras, 128 wakes what acts on a hit, 1 ignores armor, 4 strips it, 8 shoots at the ground. abilities.py sets them. A copied task without its switch does nothing, and no error tells you.

`python3 abilities.py <dat> <numbers>` shows what a unit of the game can do. For another ability find a unit that has it, look at its tasks and copy them with `give()`. In the tasks 155 and 157 the field search_wait_time holds the number of the attribute (5 speed, 9 attack, 10 reload, 109 healing a minute), work_value_1 how much, work_value_2 how many seconds (157), work_range how far (155), target_diplomacy 1 own, 2 enemies, 4 allies as well.

### 4.4 New nations [game]

Replacing one of the game's nations is safest: new name, units, bonuses, buildings and emblem in its place. For each nation:

1. **Units**: every trainable unit gets name, look, values and icon in that nation's copy only (`nations=[number]`).
2. **Bonuses**: effects of the nation's own technology tree, `A.bonus(f, [(4, unit, class, attribute, amount), ...], [number])`. Type 4 adds, 5 multiplies, 0 sets, 1 changes a resource, 3 turns one unit into another, 102 takes a technology away. What a nation lacks is written in the same place.
3. **What can be built and trained**: resources/_common/dat/CivTechTrees/<NATION>.json, for the screen as well as for the game. Start from BRITONS.json, which has nearly everything.
4. **Names**: civilizations.json (internal_name, the unique unit and its texts), futuravailableunits.json with exactly the same nations.
5. **Emblem and panel**: pictures and their names, see part 9.4 of facts.md.
6. **Computer players** use the nation like the one it replaces. Let two of them play a match and look at what they build.

### 4.5 Technologies and texts [game]

A technology is an entry in f.techs (price, building, button, seconds, required technologies) with the number of an effect in f.effects. Copy one that sits in the same building and age, then change it. `S.technology(f, 67, [5], look='captain', name='Star Metal', help='...')` gives one of the game's own another face for some nations only. Texts go into key-value-modded-strings-utf8.txt, numbers from 420000: name n, "Create ..." n+1, help n+2, the tooltip once more under n+1+20000. In the data file the help number is the text's number + 79000. To change one of the game's own texts write its number again.

### 4.6 Random maps [game]

Random maps have a guide of their own, maps.md: `python3 tools/ask.py for randommap`. A new map: `python3 new.py "Name of the Map" <folder> --map`, then `python3 make.py` there. `python3 tools/rms_check.py <file.rms>` reads a script as the game does and says what it would skip without a word.

The maps of a data mod that have to work in every game mode: start from one of the game's own scripts (resources/_common/drs/gamedata_x2/Arabia.rms), or victory modes and team placement stop working. Change the climate to one, add lands before `create_player_lands`, woods and fields before `<OBJECTS_GENERATION>`, roads with `create_connect_all_players_land` (cheap terrain_cost for the road itself). The file goes into resources/_common/random-map-scripts and appears under Map Style: Custom.

### 4.7 Panels, icons, menus, loading picture [game]

Pictures on buttons and panels need the second, small interface mod, see part 9.4 of facts.md. It makes multiplayer matches hang, so a mod for several people has to do without. sprites.py does it for the icons of units. The loading picture does not: it lies in the data mod, see part 9 of art.md.

## 5. Replays [game]

A replay (.aoe2record) holds the commands, not the units. Two ways to look into it: read header and commands from the file (players, nations, map, when a building was ordered), or let a script write down the match while it is played (`xsCreateFile`), which gives the place and health of every unit but works only in a match that was started with it. The game writes its format down nowhere and changes it with updates; the open project mgz (pip install mgz) follows it. Never read the memory of the running game.

## 6. The page of a mod

- Pictures: 1600 by 900, one idea each, what the player does in it, five words of text at most. Real screenshots beat drawings.
- First line: what kind of game it is and for how many people. Then three things that make it different, how to start it, and the version.
- Microsoft's notice has to be on the page. No names or pictures of other games.
- Answer the question everybody asks: does everyone in the lobby need the mod? For a scenario mod the host sends the map, for a data mod everybody has to subscribe. A scenario mod with pictures of its own is in between: the map arrives, the pictures do not, so whoever has not subscribed sees what the game itself has under those names.
