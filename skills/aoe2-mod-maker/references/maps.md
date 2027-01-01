# Random maps: how the game makes a map from a script

A random map script (.rms) tells the game how to make a new map for every match: where the players stand, land and water, hills, woods, and everything that lies on it. It is a plain text file. This guide says what we know, how sure we are, and how to get a working map quickly.

**[game]** = seen in the real game. **[files]** = read in the game's own 196 maps and 81 shared files (random_map.def of 4 August 2026), or checked with our tools. **[reported]** = told by people who make maps (sources in part 10), not repeated by us yet. **[open]** = not tried. Lines without a mark say how the game's own maps use a word, with the meaning that people who make maps give it.

Contents: 1 where a map lives, 2 how the game reads a script, 3 the seven sections, 4 what every player needs, 5 the game's own shared parts, 6 recipes, 7 names and numbers, 8 checking and testing, 9 publishing, 10 programs and sources.

The quick way to a map:

    python3 new.py "Name of the Map" /home/claude/folder --map
    cd /home/claude/folder && python3 make.py          # looks the map through, builds the mod folder, its zip and the picture

Then change map.rms. `python3 tools/rms_check.py map.rms` finds what the game would skip without a word. `--word`, `--name` and `--include` answer what a word takes, what a thing is called and what a shared part of the game expects.

## 1. Where a map lives

- [game] The script lies in `resources/_common/random-map-scripts/<Name>.rms` of a mod folder and shows up under Map Style: Custom. The maps of a data mod show only while that data mod is chosen.
- [game] A new folder in mods/local was switched on by itself when the game started, and its two maps stood at the front of the list. One click on a picture chooses the map and closes the list.
- [reported] Folders inside random-map-scripts show as groups in the list.
- [files] The game's own maps lie in `AoE2DE/resources/_common/drs/gamedata_x2`: .rms and .rms2 files, the shared parts in `includes/` and at the top (.inc), and random_map.def with 1,400 names. The game's own folder random-map-scripts is empty. Read these maps, they are the best examples. Do not copy them into a mod: they are Microsoft's.
- [reported] In a lobby the game sends the map to everybody, and also the script named with `#includeXS`. It does not send files named with `#include_drs`. The game's own shared parts are fine, because everybody has them. A recorded game does not hold the XS script: who watches it needs the mod.
- The picture in the list of maps [game]: a PNG with the name of the script, beside the script. make.py writes it (420 by 420, corners clear), and the list showed it with the name of the file below, in a game started after the files were copied. [reported] The public preview of November 2026 shows such pictures without a restart and on the loading screen too. [game] Before we knew the place, a picture was tried at nine places of a data mod and none was read.
- [game] Entries in a maps.json appear in the Standard list, but the match then fails to start.
- [reported] A script over 500 KB makes a lobby lag while it is sent, over 1 MB the game stands still for seconds while it reads. The game reads all of it, comments and branches that never run too. [files] The game's own Arena has 936 KB.
- A ready-made scenario as the land of a random map: part 6.6.

## 2. How the game reads a script

The game never says that a script is wrong. It skips what it does not understand and makes a map all the same, without the gold or the Town Center that the wrong line was meant to give. [files] Its own maps prove it: three of them write "set_loose grouping" 457 times, nine hold names like `$heightLow` left over from a template, 57 include a file that does not exist, and all of them start. So let rms_check.py read every script before the game does.

- Words are separated by spaces or new lines. Capital and small letters are different words. [reported]
- Comments: only `/* like this */`, with a space after `/*` and before `*/`. They may stand inside each other. `//` is no comment, the game reads those words as commands. [reported]
- `#const NAME 123` gives a number a name. Any unit, ground or technology of the data file can be named, so a data mod's own units can stand on a map. The first definition stays and a later one does nothing [reported]; random_map.def is read before the map, so its names cannot be changed. [files] 26 of the game's maps write `#const EAGLE_WARRIOR 753` against the 751 of random_map.def.
- `#define NAME` turns a switch on. `if NAME ... elseif OTHER ... else ... endif` asks for it. There is no "not" and no "and": for "not" write `if NAME else ... endif`, for "and" put one `if` into the other. [files] A `#const` also turns its name on: the game's shared parts ask `if RELIC_TERRAIN` for names that only ever get a number.
- The game turns switches on itself before it reads the script [reported, and files: the game's maps ask for them and nothing defines them]: the size (TINY_MAP, SMALL_MAP, MEDIUM_MAP, LARGE_MAP, HUGE_MAP, GIGANTIC_MAP, LUDIKRIS_MAP, and MAPSIZE_MINI to MAPSIZE_LUDICROUS for all fourteen sizes), the players (2_PLAYER_GAME to 8_PLAYER_GAME, 2_TEAM_GAME, TEAM1_SIZE3, PLAYER1_TEAM2, TEAM_GAME), the mode (REGICIDE, DEATH_MATCH, EMPIRE_WARS, BATTLE_ROYALE, CAPTURE_THE_RELIC, DEFEND_WONDER, KING_OT_HILL as it is really spelled, SUDDEN_DEATH, TURBO_RANDOM_MAP), the resources (LOW_RESOURCES to INFINITE_RESOURCES), the age (DARK_AGE_START and so on), and FIXED_POSITIONS, RANKED_MATCH, ANTIQUITY_MODE.
- Chance: `start_random percent_chance 30 ... percent_chance 70 ... end_random`. [files] 2,556 blocks of the game add up to exactly 100. Under 100, sometimes nothing happens: `start_random percent_chance 10 ... end_random` is the game's way to say "one time in ten". [reported] What lies beyond 99 never happens, and a first branch with 0 still happens now and then. [files] No map of the game puts one block into another on purpose.
- `rnd(2,5)` is a number between 2 and 5, both included, written without any space. [reported] It can be kept: `#const HERD rnd(3,5)`. [files]
- Sums since April 2025: `(MAPSIZE_SIDE * 0.20)`. One space on both sides of `+ - * / %`, none at the brackets, no brackets inside brackets, no rnd() inside. It is worked out from left to right without "times before plus" and rounded once at the end; a division by zero gives 0. [reported] Decimals are allowed there and in `#const`. [files]
- A block is a command with `{ }` behind it and its attributes inside. The order of the attributes does not matter; of two that shut each other out, the last one counts. [reported] [files] The brace may come after a condition or a chance: `if A create_object X else create_object Y endif { ... }`. An attribute outside of any block belongs to nothing.
- [files] A command may stand before the first section: the game's scaling.inc sets `override_map_size` there.
- Limits: 100,000 create commands in one section. [reported] A number with scaling above 9,320 overflows on the largest map (480 tiles a side). [files] 2 to the power of 31 divided by 480 times 480 is 9,320.
- `#include_drs file` reads another file as if it stood here, from the game's gamedata folder (`includes/scaling.inc`) or beside the script. `#includeXS file.xs` names rules in the script language (6.5).

## 3. The seven sections

The game works through them in this order, wherever they stand in the file: players, land, hills, cliffs, ground, ways, things. A section may be left out.

**`<PLAYER_SETUP>`**: `random_placement` (a ring around the middle, teams together if the lobby says so), `grouped_by_team`, or `direct_placement` (every player at a place the script names: `create_land` with `land_position` and `assign_to_player`). `ai_info_map_type ARABIA 0 0 0` tells computer players the kind of map (kind, nomad start, woods between all players, whether the kind is shown). `nomad_resources` gives the price of a Town Center, `force_nomad_treaty` peace until it stands. `behavior_version 2` is what the game's newest maps use; [reported] it changes how large lands get, so do not add it to a map that already works. `override_map_size 200` makes the map another size than the lobby asked for (36 to 480). `effect_amount` changes the match itself (6.4). `water_definition`, `set_gaia_civilization` and `color_correction` (in the ground section) change the look.

**`<LAND_GENERATION>`**: `base_terrain` is what the map is made of before anything else. `create_player_lands { }` makes one land for every player, `create_land { }` one land that belongs to nobody, or to one player with `assign_to_player 1` or `assign_to AT_TEAM 1 0 0`. Inside: `terrain_type`, the size (`land_percent` of the whole map, or `number_of_tiles`), `base_size 12` (a square of 25 by 25 tiles that the land has for sure, and its distance from the edge), where it is (`land_position 50 50` in percent, `circle_radius 36 2` for player lands on a ring, or `left_border` and the three others in percent), its shape (`clumping_factor`, `border_fuzziness`, `set_circular_base`), and who it keeps away from (`zone`, `set_zone_by_team`, `other_zone_avoidance_distance`). `land_id 7` gives it a number that things can be placed on. `base_elevation 2` raises it.
[files] The usual player land of the game's maps: `land_percent 100`, `base_size` 10 to 14, `clumping_factor` 15 or 20, `border_fuzziness` 20. With 100 percent the whole map is shared out among the players. [reported] Lands without a zone of their own all share one zone, and things "for every player" look for room on that player's own land, so a player land that is too small loses its far gold.

**`<ELEVATION_GENERATION>`**: `create_elevation 7 { base_terrain ... number_of_clumps ... number_of_tiles ... }` makes hills up to that height (16 at most). Add `enable_balanced_elevation`, or the hills gather at one side [reported], and `set_scale_by_groups` and `set_scale_by_size` so that larger maps get more. Hills appear only on the ground named by `base_terrain`.

**`<CLIFF_GENERATION>`**: `min_number_of_cliffs`, `max_number_of_cliffs`, `min_length_of_cliff`, `max_length_of_cliff`, `cliff_curliness`, `min_distance_cliffs`, `cliff_type CT_GRANITE` (six kinds). The section alone gives cliffs with the usual numbers; leave it out for a map without cliffs. [reported] Cliffs keep away from the middle of every land.

**`<TERRAIN_GENERATION>`**: `create_terrain FOREST { base_terrain GRASS land_percent 9 number_of_clumps 10 ... }` turns part of one ground into another. It only finds the ground that is there at that moment, so the order decides: woods first, then patches on what is left. `spacing_to_other_terrain_types 5` keeps it away from other ground (and makes the ways between woods), `set_avoid_player_start_areas` keeps it off the towns, `set_flat_terrain_only` off slopes, `height_limits 2 5` on certain heights. `terrain_mask 1` lays the new ground over the old one as a pattern instead of replacing it, 2 lays it under. A wood is a ground: trees stand on FOREST by themselves.

**`<CONNECTION_GENERATION>`**: `create_connect_all_players_land { }` cuts a way from every player to every other, `create_connect_teams_lands` only inside a team, `create_connect_all_lands` to lands of nobody too. Inside: `replace_terrain FOREST LEAVES` (what the way turns a ground into), `terrain_cost FOREST 9` (the dearer, the more the way goes around; [reported] 0 or less forbids it), `terrain_size FOREST 1 0` (width and how much it varies). A way that cannot be made is left out without a word. [reported] `create_connect_to_nonplayer_land` stops every connection after it, so it comes last. Roads: 6.3.

**`<OBJECTS_GENERATION>`**: `create_object GOLD { }` places things in the order of the file, one to a tile. What finds no free place is not made. The words that matter:
- how many: `number_of_objects 4` in one group, `number_of_groups 2`, `group_variance 1`, `group_placement_radius 3`, `set_tight_grouping` (touching, for gold) or `set_loose_grouping` (herds). `set_scaling_to_map_size` multiplies the groups by the size of the map, counted from a map of 100 tiles a side.
- for whom: `set_place_for_every_player` once for every player, measured from his Town Center with `min_distance_to_players` and `max_distance_to_players`. With `set_gaia_object_only` it still belongs to nobody (his gold, his sheep). Without `set_place_for_every_player` the same two distances keep a thing away from all players. `place_on_specific_land_id 7` puts it on one land.
- where: `terrain_to_place_on`, `min_distance_group_placement 7` (room around this thing for all later ones), `temp_min_distance_group_placement 20` (room only among the groups of this order), `max_distance_to_other_zones 7` (away from the shore and from ground it cannot stand on), `avoid_forest_zone`, `avoid_cliff_zone`, `min_distance_to_map_edge`, `find_closest` (the nearest free tile instead of a random one).
- [files] The game's newest maps place nearly everything with areas instead of distances: `actor_area 20` and `actor_area_radius 3` leave a numbered circle around a thing, `avoid_actor_area 20` keeps a later thing out of it and `actor_area_to_place_in 20` puts it inside. `avoid_actor_area` is the most used word of all, 28,000 times.
- `second_object TOWN_CENTER` puts another thing on the same tile, so one place can be searched with an unseen marker and then hold the real thing. `resource_delta -200` changes how much a pile holds. `set_gaia_unconvertible`, `make_indestructible`, `set_building_capturable` change gaia things.

## 4. What every player needs

[files] The numbers below are the most common ones in the game's own maps. The starter map uses them.

| thing | how many | tiles from the Town Center |
|---|---|---|
| TOWN_CENTER | 1 | 0 |
| VILLAGER | no number: as many as the nation starts with | 6 |
| SCOUT | 1, the game picks horse, eagle or camel | 7 to 9 |
| trees | 2 and 3 | 4 to 5, 6 to 8 |
| FORAGE (berries) | 6 | 10 to 12 |
| GOLD | 7, then 4 and 4 | 12 to 16, then 18 to 26 and 25 to 35 |
| STONE | 5, then 4 | 14 to 18, then 20 to 26 |
| SHEEP | 4, then twice 2 | 9 to 12, then 14 to 30 |
| BOAR | 1 and 1, two orders | 16 to 22 |
| DEER | 4 | 14 to 30 |
| WOLF | 2 | 30 to 40 |
| RELIC | 5 on the whole map | at least 25 from everybody |

- Regicide: every player needs a KING, under `if REGICIDE`, or he has lost in the first second. The game's maps add a CASTLE at 10 to 12 tiles.
- Death Match and infinite resources: put food under `if DEATH_MATCH else ... endif`, as the game's maps do.
- Nomad: `nomad_resources` in the player section, no Town Center, villagers spread wide. Empire Wars, Battle Royale, Capture the Relic and Defend the Wonder each need things of their own. A map built on the game's shared parts gets all of them for nothing (part 5); a map of its own should say which modes it is for.
- Walls [game]: `create_object WALL` with `set_place_for_every_player` and the same nearest and farthest distance makes a ring of stone wall around every town; the gates come by themselves, several on a side. Place the Town Center first. Where a wood lies on the line the wall is left out, so the wood closes the ring only as long as it stands. The edge of the map cuts the wall off: a town needs as many tiles to the edge as its wall is far. Without `circle_radius` one of four towns stood about 39 percent of the map's width from the middle, some 13 tiles from the edge of the smallest map, and had only two whole sides of its wall at 18 tiles. Since then the switch WALLED of the starter map brings the ring in with `circle_radius 32 0`; that line has not been seen in the game yet. [files] The game's Aftermath does the same by size, `circle_radius 34 0` on the two smallest and up to 40 on the largest; its Fortress puts the wall at 20 tiles. The walls count in the score from the start, well over 100 points for a whole ring.
- Teams: `random_placement` puts team mates side by side when the lobby has Team Together ticked. [game] A map written from nothing lost that and the victory modes for us, a changed copy of the game's map kept them. [open] What exactly was missing.
- Ships: a player gets them only where a land of his own is water (6.2).

## 5. The game's own shared parts

[files] 57 of the game's maps, the newest ones, are not written out in full. They set some numbers and switches and include shared files for everything that is the same on every map: `includes/scaling.inc` (sizes: MAPSIZE_SIDE, MAPSCALE_AREA, PLAYER_COUNT), `themes.inc`, `constants.inc` (names for grounds and things by climate), `preliminaries.inc` (the game modes), `town_centres.inc`, `villagers.inc`, `scouts.inc`, `walls.inc`, `regicide.inc`, `capture_relic.inc`, `starting_resources.inc`, `herdable.inc`, `huntable.inc`, `lureable.inc`, `predators.inc`, `relics.inc`, `forest.inc`, `cliffs.inc`, `empire_*.inc`, `birds.inc` and more. Every player has these files, so a map of ours may include them, and it then works in every game mode.

    python3 tools/rms_check.py --include                  all shared parts
    python3 tools/rms_check.py --include regicide         the numbers it sets unless the map has set them, the switches it asks for, what it gives every player

How such a map is built, in the order of the file:
1. `#const MAPSCALE_MODIFIER 1` and `#include_drs includes/scaling.inc`.
2. Switches for the kind of start (`/* #define NOMAD_MAP */` and so on, off while they stand in a comment), one switch for the climate, and the grounds of the map as numbers: SPAWN_TERRAIN, SPAWN_FOREST, BASE_TERRAIN, BASE_FOREST, BASE_BLEND_A to C, STRAGGLER_SPAWN, BEACH_TERRAIN and their kin.
3. `includes/themes.inc`, `constants.inc`, `decay.inc`.
4. `<PLAYER_SETUP>` with `preliminaries.inc`, `gaia_civilisation.inc`, `water_preset.inc`, then `water_definition WATER_PRESET`, `random_placement`, `ai_info_map_type`.
5. Land, hills, cliffs (`cliffs.inc`, `cliff_type CLIFF_TYPE`), ground (`colour.inc`, `color_correction COLOUR_MOOD`, `forest.inc`) written by hand with those names.
6. `<OBJECTS_GENERATION>`: `object_setup.inc`, then the parts for the town, the modes and the resources in the order of the game's maps, each after the numbers and switches it needs.

The numbers work because the first `#const` stays: a map sets `#const WALL_RADIUS 14` before the include, and the 20 that walls.inc would set does nothing. Switches work the same way with `#define WALL_ENABLE`.

- The shortest map of the game on these parts is Mongolia.rms with 540 lines: read it beside this list.
- A variant of a map of the game in four lines [files]: `#define ESCALATION_MODE`, `ai_info_map_type EM_ARABIA 0 0`, `#include_drs Arabia.rms`. One of several maps by chance: `start_random percent_chance 5 #include_drs Arabia.rms percent_chance 5 #include_drs Baltic.rms ... end_random`.
- [game] Three maps of a data mod were made by taking the game's Arabia.rms at build time, putting one climate in place of its eleven and adding lands, woods, roads and guards of our own. All game modes kept working. The mod then carries a changed copy of the game's map. The cleaner way is a map of our own that includes the shared parts. [open] Not built yet.
- The risk: the shared parts change with updates of the game (Arabia was last changed in December 2025), and the game's maps are changed with them, ours are not. Test such a map again after every large update. [files] The maps already include `includes/defend_wonder.inc`, which the game does not ship.
- rms_check.py reads which names and switches each included part brings, so a name that nothing defines is found in such a map too.

## 6. Recipes

### 6.1 A map that shows things in rows [game]

For a data mod: every new unit and building standing in rows. One small `create_land` for every place, each with its own `land_id`, `land_position` and `number_of_tiles 1`, then `create_object` with `place_on_specific_land_id` and `set_gaia_object_only`. About 140 lands worked. `#const NAME number` names any unit of the data file. Mines, berries and trees are not put on the rock ground 40. stage.py of the data starter makes the same as a scenario.

### 6.2 Ships and docks [game]

A player gets ships only where a land of his own is water. Give everybody a second, small `create_land` with `terrain_type WATER` and `assign_to_player`. Orders with `set_place_for_every_player` then run once for each of his lands, so the orders for the town need `terrain_to_place_on GRASS`, or a Town Center stands in the sea. Keep the second land about 20 tiles away from every beach. Docks can be placed where the sea is WATER, not where it is MED_WATER.

### 6.3 Roads [game]

`create_connect_all_players_land` with `replace_terrain` of every ground the road may cross into the road ground, a cheap `terrain_cost` for open ground (1 or 2) and a dear one for woods (9), `terrain_size` 1 or 2. Without a line for a ground the road stops being drawn there.

### 6.4 Changing the match from the map

`effect_amount` in the player section changes values for everybody before the match starts, like a technology that all have researched. [files] The game's maps use it 5,205 times, mostly on gaia things:

    effect_amount MOD_RESOURCE AMOUNT_STARTING_WOOD ATTR_ADD -30               30 wood less at the start
    effect_amount DISABLE_TECH SPIES ATTR_DISABLE 408                          a technology that cannot be researched; its number stands at the end
    effect_amount ADD_ATTRIBUTE SEA_TOWER ATTR_HITPOINTS 750                   a value of a unit, as in a data mod
    effect_amount ENABLE_OBJECT FISHING_SHIP ATTR_DISABLE 0                    a unit that nobody can train (ATTR_ENABLE: that everybody can)
    effect_amount UPGRADE_UNIT CITY_WALL STONE_WALL 0                          one unit in place of another
    effect_amount GAIA_SET_ATTRIBUTE RUBBLE_YURT_H ATTR_STORAGE_VALUE 30000    the same for what belongs to nobody

All six lines stand like this in maps of the game. The four words are: the kind of change (SET_ATTRIBUTE, ADD_ATTRIBUTE, MUL_ATTRIBUTE, MOD_RESOURCE, MUL_RESOURCE, ENABLE_OBJECT, UPGRADE_UNIT, SPAWN_UNIT, MODIFY_TECH, SET_TECH_COST and more, with GAIA_ in front for gaia), what (a unit, a class from 900 on, a resource, a technology), which value or how, and the amount. `effect_percent` takes hundredths, for values with a point. [reported] Hitpoints above 32,767 destroy the unit, and the tech tree of a nation can undo a change. `python3 tools/rms_check.py --name attr hitpoints` finds the names. A random map can so do much of what a data mod does, and everybody in a lobby gets it without a mod. [game] The switch RICH of the starter map is two such lines with MOD_RESOURCE. With it and the rules of 6.5 the bar showed 600 stone and 420 gold after a minute and a half, 300 more of each than the same map gave without the switch.

### 6.5 Rules in a random map

`#includeXS name.xs` before `<PLAYER_SETUP>` names a script in `resources/_common/xs` of the mod. Its `main()` runs once while the map is made. [reported] The lobby sends it to everybody. With it a random map can have rules of its own, on land that is new every time, with computer players and every setting of a normal match: a scenario cannot do that. [files] The game's own x256tech.xs and x9tech.xs are such scripts: they go through all technologies with `xsGetPlayerNumberOfTechs` and let each be researched many times with `xsEffectAmount(cModifyTech, tech, cAttrSetStacking, 1, player)`.
[game] Both work in a match of one person against computer players. The 100 stone of `main()` were in the bar at the first look, and a `rule` with `minInterval 30` gave its ten gold every 30 seconds for as long as we watched, four and a half minutes. The numbers fit a first run after 30 seconds, not at the start. rules.xs of the starter is that script. [open] The same with several people. Everything in facts.md part 3 and part 6 about scripts holds here too, above all: with several people a rule may not change the game from one PC only.
[reported] Since the public preview of November 2026 a script file may be included more than once.

### 6.6 A ready-made scenario as the land [open]

[files] The game's real world maps and special maps (real_world_amazon.rms) have no land section. A scenario of the same name beside the script holds the land, and the script only adds ground and things. [reported] The public preview of November 2026 opens this to mods: an `.aoe2scenario` in random-map-scripts with the same name as the `.rms`. That would make a drawn map playable in the Random Map mode, with its settings and computer players. Check first whether the game has that update.

### 6.7 A drawn map without a scenario [reported]

Lands with `land_position` for every tile or small square turn a picture into a script; the programs in part 10 do this in the browser. Such scripts get large: mind the 500 KB of part 1.

## 7. Names and numbers

    python3 tools/rms_check.py --name forest          grounds, things, classes, effects and values by a word of the name or by number
    python3 tools/ask.py unit knight                  the numbers of the data file, for #const

- [files] random_map.def names: 81 grounds (GRASS 0, WATER 1, BEACH 2, DIRT3 3, SHALLOW 4, LEAVES 5, DIRT 6, FOREST 10, PALM_DESERT 13, PINE_FOREST 19, DEEP_WATER 22, MED_WATER 23, ROAD 24, SNOW 32, ICE 35, and the newer ones with DLC_ in front), the things of a start (TOWN_CENTER 109, VILLAGER 83, SCOUT 448, KING 434, GOLD 66, STONE 102, FORAGE 59, SHEEP 594, BOAR 48, DEER 65, WOLF 126, RELIC 285, OAKTREE 349), 569 more units by their names in the data file, classes (900 and up), the kinds of map for `ai_info_map_type`, cliff types, colour moods (CC_), water looks (WD_), nations for gaia, and everything `effect_amount` takes.
- The shared parts of part 5 use other names for the same things (HERDABLE_A, HUNTABLE_A, LUREABLE_A, PLACEHOLDER_GENERIC, WATER_SHALLOW). They come from `includes/constants.inc` and change with the climate.
- [game] The grounds called Moddable (84 to 87) turn into plain grass when a map is made. 83, 100, 102 and 129 worked.
- [files] Two words that the game's maps use and nobody has described: `avoidance_distance` in `create_land` (three maps) and `building_architecture 2` in `create_object` (two Battle Royale maps, on gaia buildings). [open] What they do.

## 8. Checking and testing

1. `python3 tools/rms_check.py map.rms`. It knows every command and attribute with the number of values it takes, and every name, from the game's own maps. "PUT RIGHT" is what the game would skip: a word that does not exist, a name without a number, a brace, `if` or `start_random` without its partner, a comment that is not one. "look at" is what is probably not meant: an attribute in the wrong block, two that shut each other out, a slip of the pen in a switch, chances over 100, an included file that a lobby would not send, no king for Regicide. It was run over all 196 maps of the game; what it still says there are the game's own slips. `tools/check_mod.py` runs it on every map of a mod.
2. In the scenario editor of the game: Map, Map Style Random Map or Seed Map, pick the script, Generate. A seed makes the same map again. [reported] Some things do not show there: `set_gaia_civilization`, `resource_delta`, `set_gaia_unconvertible` and most effects. The scenario can be saved and read with `tools/look.py`, which counts what stands on it.
3. In a match alone, with All Visible or the cheats marco and polo (they need Allow Cheats, and the game then counts no achievements). [reported] Restart makes the same map again with the script as it is saved now, so the game need not be started again after a change.
4. What the script cannot show: whether everything found room. Look for missing gold, a shut-in player and a town in a wood on the smallest map with the most players, and on the largest.

Finding a fault [reported]: a huge `number_of_objects` of some flag shows everywhere a thing may stand. A loud ground with `height_limits` shows the heights. Code with chance moves everything after it, so switch it off while searching.

[game] Seen in December 2026 (game version 101.103.57257, one person and three computer players on the smallest size): the starter map plain, with its rules and with the switches RICH and WALLED. All four towns had their Town Center, villagers and scout, and berries, wood, sheep, gold, stone and boars lay around them wherever we looked. The computer players built houses, mills at the berries, lumber camps at the woods and a mining camp, so a map of its own with `ai_info_map_type ARABIA` is enough for them.

Still to see in the real game: a map on the shared parts, a scenario as land, a map with rules among several people, the picture on the loading screen.

## 9. Publishing

A map is a mod like any other: the folder with info.json, thumbnail.png and resources (make.py builds it), published in the game or on ageofempires.com/mods. testing-and-publishing.md and tools/check_mod.py hold for it. [reported] Who joins a lobby gets the map from the host for that match, without the mod. [reported] One person could not publish because the thumbnail was called .JPEG: the names of the files have to be exactly what the site expects. Say in the text which game modes and how many players the map is for.

## 10. Programs and sources

Not tried by us. Nothing here is needed to make a map.

- The guide of the people who make maps: "Definitive Random Map Scripting Guide" by Zetnus and others, a Google document linked from forums.ageofempires.com/t/definitive-random-map-scripting-guide/104902. It describes every word with its limits and has the history of the changes. Most [reported] lines above come from it.
- docs.racket-lang.org/aoe2-rms: the same words as a list, each with its section, what it needs and what it shuts out. A language to write maps as programs.
- forgottenempires.net: "RMS features" and "XS scripting in Age of Empires II Definitive Edition", the makers' own pages on what the Definitive Edition added.
- aoe2rms.com: maps without writing a script, in the browser. Its painter turns a painted map into a script, a tile for a tile.
- AoE2RMSIDE (aoe2control.github.io/aoe2rmside): an editor for Windows that shows the map beside the script without the game, with a maker of maps of its own, tests over many seeds ("has everybody gold, can everybody walk to everybody") and a fairness check. It can put the map into the game as a mod with a picture. It has a connection for AI apps (MCP) that reads and changes scripts, makes maps and returns pictures of them. It is not signed, so Windows warns at the first start. Its preview is not the game: what it shows still has to be seen in the game once. AoE2Control by the same maker is another program, which runs scripts inside the running game; it is not needed for the editor.
- Editors with colours for .rms files: "AoE2 Random Map Scripting" for VS Code (github.com/mangudai/vscode), packages for Sublime Text and Pulsar.
- CaptureAge shows a whole map in one picture.
- With the game: `Docs/All/TC Random Map Scripting Guide.doc`, the makers' guide of 2000. Its basics still hold, the Definitive Edition added most of what this guide is about.
