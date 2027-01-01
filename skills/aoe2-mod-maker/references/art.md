# Pictures: units, buildings, effects, shots, ground and icons

How to give a mod its own look. The folder art/ draws things and writes the game's files, starter_data/sprites.py puts them into a data mod, and mod/data.py of a scenario mod can show effects. The files and numbers come from mods that run in the game. What this kit writes was seen in real matches on 30 December 2026: people, a rider, a creature, workers at every job, a building, shots with trail and explosion, a ground, icons. Part 7 says what nobody has looked at yet.

Contents: 1 three ways to a picture, 2 the first ten minutes, 3 drawing each kind of thing, 4 what reads from far above, 5 into a data mod, 6 into a scenario mod, 7 checks and trouble, 8 the file itself, 9 everything else on the map

## 1. Three ways to a picture

| way | good for | what it takes |
|---|---|---|
| **Draw it with art/** | whole armies in one style, everything that has to move | a function of 10 to 25 lines for each thing. The kit brings bodies, clothes, weapons, animals, walls, roofs and all movements |
| **Own PNG files** | somebody who paints, renders in Blender or has pictures that are free to use | `python3 make.py pictures <folder> <name>`: 16 sides, or 8, or only those that look to the right, and as many steps as you like. File names: end of part 3 |
| **The game's own tool** | artists with layered Photoshop files | `AoE2DE\Tools_Builds\Sprites\DESpriteTool.exe`, see its readme.txt. Layers are named Diffuse, Damage, Decal, AmbientOcclusion, Background, Height, Normals; files are called name_0000.psd; convert_psd.bat makes the .sld files |

[files] `AoE2DE\Tools_Builds` holds more: AdvancedGenieEditor3.exe (the editor for the data file, free software, github.com/Tapsa/AGE), ArtDesk.exe, texconv.exe and texassemble.exe (Microsoft's tools for .dds files), and Sprites\settings.json with what DESpriteTool assumes: 16 sides for units and one for buildings, the palettes, how strong damage and shadows are. It also turns old .slp files into .smx (Sprites\SLP).

A new unit means about 60 pictures from each of 16 sides, so 960 in all. With the kit that is one function and a few seconds of computing. Say how much a wish means before you start: a unit is quick, a nation is 40 units and 30 buildings.

Use only pictures the person has made or may use. The game's own files stay the game's: never hand them on, and do not draw on top of them for a mod that will be shared.

## 2. The first ten minutes

    python3 <this folder>/new.py "Name of the Mod" ~/themod --data && cd ~/themod/art
    pip install numpy pillow scipy scikit-image            # and g++
    python3 make.py captain look        # out/captain_look.png and .gif: look at both before going on
    python3 make.py captain             # out/captain/: the files for the game

The first figure with a human body fetches the body shapes once (about 6 MB from the MakeHuman project, free for everybody, CC0). `$AOE2_BODIES` can name a folder that already holds them.

things.py holds one example of every kind. Copy the nearest one, change it, look again. **Always look at the picture before you write the files**: `look` takes seconds, and mistakes such as a hand beside the weapon or a hat inside the head only show there. Judge it at the size it has in the game, not enlarged.

| example | shows |
|---|---|
| captain | a person: trousers, boots, coat, breastplate, helmet, plume, sword, shield |
| ranger, gunman | string and arrow that follow the hand; two hands on one weapon, fire and smoke |
| guardian | a creature without a human body, cut from blocks |
| lancer | rider and horse as one unit |
| farmhand_axe and 9 more, farmwife_... | workers: a set of pictures for every tool and every load |
| lodge | a building of two by two tiles |
| rampart | a wall from three drawings: a run, a post and a door. make.py turns them into all pieces, three stages under fire, the building sites and the four gates |
| sparks, orb, flash, burst, puff, scorch | effects: over the ground, in the air, where something hits, an explosion, smoke, a burn mark that fades |
| arrow, beam, rocket, hatchet, stoneball | shots: flying, turning, tumbling |
| zap, acid, crystal, chime, sting | shots for magic, monsters, singers and insects |
| ember, railshot, sweep, burr | burning fuel, a slug from a rail gun, a wave over the ground, a pod with thorns that tumbles |
| flagstones | a ground texture without seams |

## 3. Drawing each kind of thing

Lengths are in tiles, a person is about 1 high before `scale`. +x is forward, +y is left, z is up. Angles are in degrees.

**People** (core.py, wear.py). `f = Fig(body, parts)`: body mixes male 0 to 1, muscle, weight; parts enlarges head, hands, shoulders, because from far above everything small disappears. Then dress from the skin outwards. `f.shell(where, thickness, material)` grows cloth or armor out of the body: `top`, `bottoms`, `cuffs`, `waistband` say where. `f.add(joint, shape, material, loc, rot)` hangs a hard part on a joint (`hips chest head shL elL haL hpL knL ftL` and the same with R). `f.sculpt([...])` melts soft shapes together. `f.gr['R']` is the middle of the right fist: give it as loc to everything that is held. Player color is `M.pc()`.

**Movement** (anim.py). A pose is a set of angles, `A.keys([(time, angles), ...])` fills the steps between. `A.pack(f, resting pose, attack)` makes idle, walk, attack and death. Attacks: slash, thrust, throw, hammer, cast. The blow lands at 54 percent of the attack, sprites.py relies on that. `A.archer(f)` after `bow(f, ...)`, `A.gunner(f)` after `gun(f, ...)`. `A.two_hands(f, unit, point)` brings the left hand to a point of what the right hand holds, for pikes and long axes.

**Creatures** (core.py, beasts.py). `biped(leg=..., torso=...)` and `quad(L=..., H=...)` are empty skeletons, dress them with `cone`, `egg`, `slab`. `chisel` cuts flat faces into an egg, so that stone and crystal keep hard edges. `ride(horse, rider, pose, attack)` joins two figures.

**Workers** (work.py). Every tool and every load is a set of its own: a name that ends with _ draws the whole family (`make.py farmhand_`, half a minute). The strokes are solved from the tool, so the whole body carries them.

**Buildings** (houses.py). `b = House('name')`, then `box`, `cyl`, `gable`, `hip`, `cone`, `dome`, `thatch`, `door`, `window`, `banner`, `chimney`, `flag`, `barrel`, `logs`. The camera looks from the corner (-x, -y): only the walls R (towards -y) and L (towards -x) are seen, so the detail goes there. Keep the free corner in front low. The building has to cover the tiles of the one it replaces, see part 5. `b.an` and `b.frames` move parts, for a mill or a flag.

**Walls and gates.** `dict(kind='wall', run=..., post=..., door=...)`. Each of the three is a function that draws into a House along x, with its middle at 0. make.py calls them with the length they need, with `left` (how much still stands under fire) and with `built` (how far the workers are), and makes all 18 files from them. Leave out `door` and the gates stay the game's. A post has to be wider than the wall, or gaps show where pieces meet. The way rampart lets its stones fall, from the top and never one in the air, works for wood and crystal as well.

**Effects** (effects.py). `c = Canvas(width, height, x, y, zoom)`, then lines, rings, dots, shapes with a brightness from 0 to 1. `soften` melts them into one body, `stir` breaks it into swirls, `finish(FIRE)` turns light into colors: FIRE, ICE, VOLT, LIFE, ARCANE, SMOKE and BLAST (weak light is smoke, strong light is fire). A circle on the ground is half as high as wide.

Smoke, steam and dust need care, because a sprite has no half transparent pixels [game]. A cluster of balls looks like popcorn, shreds drawn out by the wind look like crumpled paper, little bolts under a flying cloud look like the legs of a caterpillar, and dark splinters on dust look like spots. What works: swirling noise that is cut off sharply, torn at the edge and full of holes when it gets old, light on top and dark below, and dust that swallows its splinters after the first moment. `clouds(w, h, x, y, zoom, puffs)` in effects.py paints it this way, `glow=1` turns smoke into fire, and `over(...)` lays pictures over each other: burst puts dark smoke behind, fire in front of it and splinters on top. The shadow is the only layer that lets the ground shine through: draw may return two pictures, the second one is the shadow (scorch).

A trail is one puff, repeated every so many tiles (`density`): .17 to .26 melt into one plume, from .4 on they stand apart like pearls [game]. The .gif of `look` lays them as the game does. Let the puff change its shape fast (`churn=4`), or the copies beside each other look alike.

**Shots** (shots.py). Three ways to fly: `fly` points where it goes and has 32 sides and 11 slopes, `whirl` turns head over heels, `roll` tumbles and looks alike from everywhere. `arrowlike`, `beamlike`, `rocketlike`, `flame`, `lightning`, `spit` (acid, slime, mud), `splinter` (crystal, ice), `rings` (sound, shock wave), `thorn` (sting, quill, bone), `clot` (burning fuel, slag, plasma), `slug` (rail gun), `crescents` (a wave that lies flat), `spiky` (pod, morning star, burning wreckage), `spun` and `vanes` build most of them in one or two lines. Speed, arc, trail, hit and sound are written with the shot and can be changed in the data mod.

One maker gives a whole family, so that an army has light and heavy weapons that belong together:

| wanted | call |
|---|---|
| light beam, heavy beam, great gun | `beamlike(f, color, L=.30, w=.024)`, `L=.40, w=.036`, `L=.60, w=.062, collars=5` |
| long rifle: one thin line | `beamlike(f, color, L=.56, w=.021, collars=0)` |
| lance that goes through everybody | `beamlike(f, color, L=.98, w=.028, collars=6)` |
| rocket, missile, siege rocket | `rocketlike(..., s=1.0)`, `s=1.6, small=4`, `s=2.4, small=4` |
| arrow, bolt, spear | `arrowlike(..., L=.5)`, `L=.38, r=.014`, `L=.95, r=.016, head=(.16, .036)` without feathers |
| burning wreckage for a sling | `spiky(f, dark, metal, fire=('#ff7a14', '#ffd45a'))` |

Give every side a color of its own for everything it fires (amber, orange, green, cyan, violet). In a fight between two crowds the shots then tell who hits whom.

**Ground** (ground.py). 2048 pixels cover ten by ten tiles and have to meet at the edges: build it from `waves`, whose patterns repeat. The right side of the picture points up and right in the game, the bottom down and right. Water is painted the same way. Few contrasts, or the units disappear on it. Nothing in it should be larger than a man's step: the first stone floor had stones as wide as a soldier is high, and he looked like a toy on it.

**Icons** are made by themselves from the figure. In the game's icons a pixel with alpha 0 is not clear but wears the player's color.

**Own PNG files** instead of a drawing: `python3 make.py pictures <folder> <name>`, for effects and shots with the word effect or shot behind it. Clear background, all pictures of one thing the same size.

| what | files in the folder |
|---|---|
| a unit | `walk_<side>_<step>.png`, the same with idle, attack, death (or folders with these names). Idle and walk are needed. Side 0 looks to the right, then clockwise: 4 at the viewer, 8 left, 12 away. All 16 sides, or 0, 2, 4 to 14, or only 12 to 15 and 0 to 4, the rest is mirrored |
| a building, an effect | one picture, or several that are shown one after the other |
| a shot | one picture that points to the right: it is turned for all directions. Several: something that tumbles |
| for all | `size.txt` with a factor if they are drawn larger than in the game (the game's soldiers are 38 pixels high, riders 61), `foot.txt` with the point they stand on, `icon.png` for the button. Pure magenta becomes the player's color |

## 4. What reads from far above

A soldier is about 40 pixels high and stands in a crowd of sixty.

- **Size.** The game's own foot soldiers are 38 pixels high, its riders 61 without the lance. `SIZE` in things.py sets how large people are drawn: 0.55 is the same as the game, the examples take 0.6. Riders: `scale` 0.88 for the horse, `hs` 0.72 for the man on it. Larger people show more, but only a mod that replaces all units should do that, because beside the game's soldiers they look like giants.

- **Outline first.** Every unit needs one shape no other unit has: a hat, a shield, a weapon that stands out from the body, a hump. Fill it with black in your mind: is it still clear who it is?
- Heads, hands and weapons 20 to 35 percent too large. Blades and shafts twice as thick as they would be.
- One large area in the player's color, on the chest, the shield or the cloak, seen from all sides. Without it nobody knows whose unit it is.
- Three or four materials with clear steps between light and dark. Calm areas beside detailed ones, no fine noise, no thin stripes.
- Hard edges. Stone, metal and wood must not look like clay.
- Ranks of one unit must differ in outline, not only in color: a taller plume, larger shoulders, a second weapon.
- Shots are seen for less than a second. A glowing line of 15 pixels looks like a bullet, 40 to 60 look like a beam. A round ball always looks like a bullet or a stone. A shot that should count needs a trail and something where it hits.
- **The shot has to fit who fires it**, or it looks like a mistake: soldiers and machines light and rockets, creatures acid, barbs and stings, singers and bells sound, a sling whatever lies about. Go through every unit that shoots, also towers, castles, ships and the town center, and write down what comes out of it.
- Effects must not hide the units. Short, open shapes with a clear middle.
- Compare with the game: `python3 stage.py 74 77 448 38` puts rows of your units beside rows of the game's own. Look at size, light and shadow in a real match.

## 5. Into a data mod

    python3 <this folder>/new.py "Name of the Mod" ~/themod --data
    # draw everything (in art/), then in change.py:
    import sprites as S
    def change(f):
        S.unit(f, [74, 75], 'captain')
        S.unit(f, [4, 24, 492], 'ranger'); S.projectile(f, [4, 24, 492], 'arrow')
    python3 build.py <the game's empires2_x2_p1.dat> <folder with icons.json and materials.json from AoE2DE/widgetui>

| function | what it does |
|---|---|
| S.unit(f, ids, look) | dresses units in all nations, or in `nations=[5]`. Sets every movement, the corpse, the moment of the blow, the point where a shot leaves, the ring around a selected unit, the icon. `quiet=True` when the shot brings its own sound |
| S.villagers(f, man, woman) | all workers with all their jobs |
| S.new_unit(f, like, name, building, place, look, cost, seconds, age, help, change) | a unit the game does not have, with the abilities of the unit "like". Its key belongs to the place: Q W E R, A S D F G, Z X C V B. Place 5 has none, T sets the gather point |
| S.projectile(f, shooters, look, speed, arc, trail, density, hit, sound) | what units, towers or siege shoot |
| S.building(f, ids, look, bar), S.hide(f, ids) | the finished building, with the health bar just above it; hides the wings of large ones |
| S.wall(f, ids, look) | walls (72 palisade, 117 stone, 155 fortified) in all their states, with the gates that belong to them |
| S.marks(f, look) | what lies on the ground where a shot misses. Without it the game puts an arrow there, whatever was fired, and in all nations alike |
| S.technology(f, number, nations, look, name, help) | another picture, name and text for a technology, for these nations only |
| S.ground(f, types, look), S.icon(f, ids, look) | ground textures; only the button |

Things to know:

- **Upgrades are units of their own.** Archer 4, Crossbowman 24 and Arbalester 492 need all three numbers, or the old look comes back with the upgrade. `python3 lookup.py uses 4` lists what belongs together.
- **Size of the ground in tiles:** house, mill and camps 2, barracks, range, stable, blacksmith and monastery 3, town center, market, university and castle 4, wonder 5, towers, outposts and walls 1. The town center is several units: 109, 71, 141 and 142 with the wings 618 to 620, 614 to 616, 481 to 483 and 611 to 613. Draw the whole into the main one and hide the wings.
- Building site, collapse and rubble stay the game's own. They fit every building of the same size.
- **Towers, castles and the town center** all shoot the same arrows of the game. To give one nation other ones, name every building that shoots in S.projectile, with `nations=[5]`, and all the ages of the tower.
- **Shots:** S.projectile makes new numbers, so nobody else's arrows change, and gives them the improvements of the old ones, because Ballistics and others name every shot by its number. Chemistry does not turn your arrow into a fire arrow. Trails of the game: smoke, dark, gunpowder, poison, fire. Hits: dust, soil, smoke, stone, fire, flame, laser, rocket, grenade, explosion. Sounds: arrow, bolt, dart, fire, sling, axe, knife, laser, rocket, cannon, explosion, stone, chime. A trail or a hit can also be an effect of your own.
- Speeds in tiles per second that work: light 12 to 16, arrows and stings 7 to 10, acid 5.5 to 7.5, rockets 4.5 to 6.5, stones 4. Arc: 0 for light, .03 to .06 for arrows, .1 to .35 for rockets and acid, .4 to .6 for stones. Slow and heavy looks strong, fast and flat looks precise.
- When the shot brings its own sound, the shooter should be silent (`quiet=True`), or both are heard. Texts that say arrow or bullet have to be changed as well.
- `S.projectile` can be told `nations=[5]`, so every nation can shoot something else with the same unit.
- **Icons need a second, small mod.** build.py makes it: "<Name> Interface". Both have to be switched on.
- Names of files begin with u_own_, b_own_, p_own_, e_own_. A file that has the name of one of the game's own replaces that one everywhere, even in other maps, while the mod is on.
- One size (_x1) is enough for new names. A file that takes one of the game's names needs _x1 and _x2.

## 6. Into a scenario mod

A scenario cannot bring new entries for the game's list of pictures, but it can use what is there.

**Effects.** A prop that nobody uses gets a new picture, and the script puts it on the map for a moment:

    python3 make.py sparks as s_athens_flag_S 90        # in art/. Copy both files to mod/art/
    FX = {'SPARKS': (2257, 's_athens_flag_S', 90)}      # in mod/data.py
    fx(@FX_SPARKS@, x, y);                              # in mod/engine.xs

Props with a file of their own and 90 pictures: 600 to 604 s_flag_a to e, 720 s_nine_bands, 851 s_flag_es, 2014 and 2015 s_flag_ritual_b and c, 2253 to 2255 s_achaemenid_flag_SW, S, SE, 2256 to 2258 s_athens_flag_SW, S, SE, 2259 to 2261 s_sparta_flag_SW, S, SE. With 270 pictures: 2498, 2499, 2500, 2513. With 360: 2749. The effect is repeated until it fills them. When another mod that is switched on uses the same prop, the one higher in the list of mods wins: take another prop. The game finds a new picture file only after a restart.

**Shots.** The script can give any unit any shot of the game, and change how it flies, for one player:

    xsEffectAmount(cSetAttribute, 7, cProjectileUnit, 1595.0, 1);        // Skirmishers of player 1 shoot light
    xsEffectAmount(cSetAttribute, 364, cProjectileArc, 0.25, 1);         // the Crossbowman's arrow flies in a high arc
    xsEffectAmount(cSetAttribute, 364, cMovementSpeed, 4.0, 1);          // and slowly
    xsEffectAmount(cSetAttribute, 364, cTrailingUnit, 1648.0, 1);        // with smoke: cTrailMode 2, cTrailDensity 0.3
    xsEffectAmount(cSetAttribute, 364, cDyingGraphic, 12217.0, 1);       // and explodes

| shot | number | flight |
|---|---|---|
| arrow, fire arrow | 363, 466 | fast, flat |
| spear, dart, small spear | 365, 1169, 1957 | fast, flat |
| throwing axe, knife, scimitar, chakram, bolas | 515, 1055, 736, 1756, 2572 | turning |
| scorpion bolt, burning | 367, 378 | straight, passes through |
| cannonball, mangonel stones, trebuchet stone | 368, 656, 371 | slow, with smoke |
| bullet, sling stone, grenade | 380, 187, 1913 | |
| rocket, laser, torch, hook on a rope | 1906, 1595, 2713, 2636 | |

A shot can even wear a picture of your own that has no direction, such as an orb: draw it into the file of a prop (`make.py orb as s_athens_flag_SE 90`) and give the shot that prop's graphic, 15342 for 2258: set cStandingGraphic and cWalkingGraphic of the shot. 15340 belongs to 2256, 15341 to 2257. Numbers of graphics can change with an update of the game; the data file tells them: units[2258].standing_graphic.

**Units** of a scenario can wear the pictures of any other unit in the same way (cStandingGraphic, cWalkingGraphic, cAttackGraphic, cDyingGraphic, cDeadUnitId).

## 7. Checks and trouble

`python3 sld.py <file>` lists what is in a file and draws it. build.py stops when a file is missing or holds the wrong number of pictures.

| seen in the game | reason |
|---|---|
| nothing where the unit should be | the name in the data file and the name of the file differ, or the mod is off |
| the old unit flickers back | a movement was forgotten: idle in a fight, a second attack, a job, the double size of a replaced file |
| units slide or run on the spot | the time of one walk does not fit the speed: `stride` in thing.json, sprites.py uses it |
| units look to the wrong side | side 0 looks to the right, then clockwise: 4 at the viewer, 8 to the left, 12 away |
| a building can only be clicked at its foot, or the game crashes under the mouse | the layer for clicks is missing or damaged. make.py writes it |
| an effect cannot be clicked through | it was written as a building. Effects have an empty layer for clicks |
| magenta or white button | materials.json is not in an interface mod that is switched on |
| every multiplayer match hangs while loading | an interface mod with a materials.json was on when the game started: switch it off and restart the game |
| the arrow comes out of the feet | graphic_displacement of the shooter: forward, and height times 2.45 |
| everybody moves in step | sequence_type without the 4, see part 8 |
| "Problem Loading Data Mod" | the files were changed while the game was running. Start it again |

Not looked at in a real match yet: the painted smoke of puff and burst (the older ones were seen, and their trail fell apart into single puffs), scorch, the wall and its gates, the new height of the health bar, names of technologies, the sounds of the shots, acid, crystal, rings and sting close up, ember, railshot, sweep and burr (made after the test), buildings with moving parts, women at work, and units made from PNG files of your own (the same writer makes them, and they read back correctly).

## 8. The file itself

.sld is described by the openage project (github.com/SFTtech/openage, doc/media/sld-files.md). Layers: 1 picture, 2 shadow, 4 clicks, 8 damage (red, green and blue are three stages), 16 player color. One pixel is either there or not, there are no half transparent ones. One tile is 96 by 48 pixels.

- Units have 16 sides with as many pictures each as the entry in the data file says, and one more at the very end. Buildings and effects have one side and no extra picture. Arrows have 32 sides with 11 slopes from 75 degrees up to 75 down.
- An entry in the data file: frame_count, angle_count, frame_duration in seconds for one picture, and sequence_type, a sum: 1 it moves, 2 it has sides, 4 it starts anywhere, 8 once only. So 7 for standing, 3 for walking, attacks and work, 11 for falling, 1 or 5 for a loop, 9 for something that happens once, 2 for arrows. layer: 20 for units, 10 for corpses and shadows, 30 for what flies. frame_delay of the unit: the picture in which the blow lands.
- Damage pictures of buildings are optional. The game's flames appear without them.

## 9. Everything else on the map

Only walls and gates have an example in the kit. The same tools draw the rest, and mods that replaced all of it have shown what the game wants [files]:

| thing | pictures |
|---|---|
| walls (rampart) | five: a run up to the right, a run down to the right, the corner post, a run across the screen, a run up the screen. Their building sites have 4 stages of these five. Damaged walls are whole pictures of their own at 25, 50 and 75 percent (`destr_25` ...): damage graphics of the wall with apply mode 2, which replaces the picture instead of putting fire on top |
| gates (rampart) | 16 buildings for every kind of wall: four directions, each closed, open, as a post, and as the whole that the player puts down. The whole is a graphic with parts (deltas): the door and two posts 1.5 pieces away. The names in the data file tell them apart: GT, A to D for the direction, A closed, B open, C post, X whole, 2 stone or 3 fortified, a P in front for the palisade |
| building sites | 3 stages, stored as sides |
| flags | a part (delta) of a graphic that has no picture of its own but the number of frames of the flag. 2962 is the rally flag, 4472 the garrison flag |
| trees | the tree, the felled trunk (dying_graphic) and the stump (dead_unit_id: 415, 737, 1634, 1985) |
| gold, stone, berries | three: full, and as damage pictures at 66 and 33 percent (gold 2460 and 2459, stone 1573 and 1572, berries 2389 and 2388) |
| animals | they belong to civ 0, but whoever takes one uses the copy of his own nation: change all of them. Many show their carcass through undead_graphic |
| fish, birds | the leaping fish and, as a part, the school under water. For birds a part for the shadow |
| cliffs, bridges | one sheet for each kind, in which the order counts. Keep the number of pictures (cliffs 24 for 25 places) and change only the name of the file. A bridge lies level with the ground, its legs hang below |
| fire, smoke, blood, dust, splashes, falling leaves | not .sld but particles: small JSON files in resources/_common/particles with sheets in particles/textures. particle_effect_name of a graphic names them. [game] Sheets under the names of the game are read from a data mod: the shine around heroes and the tracks in snow were seen with new pictures. Keep the size of the sheet and the places of its cells |
| panels and windows | 16 sets in widgetui/textures/ingame/panels, all with the same openings. The bottom strip is 77 pixels high in MEDI and GREEK, 73 in the others. Pale parts have to stay pale, because the game writes dark text on them |
| signs for victory and defeat [game] | two pictures in an interface mod, one lies over the other: part 9.4 of facts.md |
| loading picture [game] | resources/_common/wpfg/resources/loading_slash.png in the data mod. Frames cover the left and the right third from 13 percent of the height, the game's logo the lower middle: put a title high and in the middle |

**Places for pictures of one unit:** standing (2), falling, undead, walking, running, attack and second attack, four for every task (moving, proceeding, working, carrying), special, idle in a fight, garrison, spawning, upgrade, glow, damage steps, building site, snow, destruction, rubble, researching. One that was forgotten shows the game's own picture at some moment.

A mod that replaces everything has more than 1 GB of pictures. Pack them in parts, and next time only what has changed. A small .bat file on the person's PC can put the parts together (tar -xf unpacks a zip in Windows).
