# Example: a random map

A small complete random map for two to eight players: open land with woods, hills, cliffs and ponds, the usual start around every Town Center, relics and far gold in the wilds. It has passed the check of the full version of this skill and was played in the real game in December 2026, by one person against three computer players on the smallest size: everybody had a full start, and the computer players built and gathered. What you change has not been seen: say so, and ask the person for a first look early.

maps.md explains every part. ref/rms-words.json lists every command and attribute with the place where it belongs and the number of values it takes, ref/rms-names.json every name that the game knows by itself.

## The mod

A random map is a mod like any other. Write these files into a folder for the mod, with the name of the map in place of Example Map:

    Example Map/
      info.json
      thumbnail.png
      resources/_common/random-map-scripts/Example Map.rms
      resources/_common/random-map-scripts/Example Map.png      the picture for the list of maps, if there is one
      resources/_common/xs/examplemap_rules.xs                  only if the map brings rules along

info.json holds Author, CacheStatus 0, Description and Title, and the description has to carry Microsoft's notice (testing-and-publishing.md has its words). thumbnail.png is any PNG of 16 to 9. The folder goes into mods/local of the game, and the map then stands under Map Style: Custom.

## The map

A switch at the top is on when its line stands without the comment marks.

```text
/* Example Map 1.0, a random map for Age of Empires II: Definitive Edition by Your name.

   Open land for two to eight players: woods, a few hills, cliffs and ponds, the usual start around
   every Town Center, relics and far gold in the wilds. Regicide and Death Match work. Nomad starts,
   Empire Wars and Battle Royale are not built in: for those, build on the game's own parts instead
   (part 5 of the guide).

   How a map is written: the guide to random maps (references/maps.md of
   this skill). Check it by hand before every test, as example-random-map.md says. */

/* ---------- switches. A switch is on when its line stands without the comment marks ---------- */
/* #define WALLED */      /* a stone wall around every town */
/* #define RICH */        /* 300 more gold and stone for everybody at the start */
/* #define NO_PONDS */    /* dry land only */

/* ---------- names of our own. random_map.def names most things already; any unit or ground of the
   data file gets a name like this: #const NAME number ---------- */
#const TOWN_GROUND 0      /* the ground under the towns. 0 is plain grass */
#const WILD_GROUND 0      /* the ground of the rest */
#const WOOD 10            /* the kind of forest. 10 is oak, 19 pine, 13 palms in sand */
#const WOOD_TREE 349      /* single trees of that kind. 349 oak, 350 pine, 351 palm */
#const PATCH_A 6          /* patches for the look: 6 dirt, 9 worn grass */
#const PATCH_B 9
#const WAY_THROUGH_WOOD 5 /* what a forest turns into where a way between two towns crosses it. 5 is leaves */

/* RULES */               /* the line that names the rules goes here */

<PLAYER_SETUP>
	random_placement                  /* everybody on a ring around the middle, teams side by side when Team Together is ticked */
	ai_info_map_type ARABIA 0 0 0     /* tells the computer players what kind of map this is: kind, nomad start, woods between all players, shown or not */

	if RICH
		effect_amount MOD_RESOURCE AMOUNT_STARTING_GOLD ATTR_ADD 300
		effect_amount MOD_RESOURCE AMOUNT_STARTING_STONE ATTR_ADD 300
	endif

<LAND_GENERATION>
	base_terrain WILD_GROUND

	create_player_lands               /* one land for every player. Things "for every player" are placed on these */
	{
		terrain_type TOWN_GROUND
		land_percent 100              /* the whole map is shared out among the players */
		base_size 12                  /* a square of 25 by 25 tiles around the Town Center is always his */
		clumping_factor 15
		border_fuzziness 20
		if WALLED
			circle_radius 32 0        /* the towns stand on a ring, this far from the middle in percent of the map's width. Nearer the edge a wall runs off the map */
		endif
	}

<ELEVATION_GENERATION>
	create_elevation 7                /* hills up to height 7 */
	{
		base_terrain WILD_GROUND
		number_of_clumps 14
		number_of_tiles 2000
		set_scale_by_groups           /* more hills on larger maps */
		set_scale_by_size
		enable_balanced_elevation     /* without it the hills gather at one side of the map */
	}

<CLIFF_GENERATION>
	min_number_of_cliffs 3
	max_number_of_cliffs 6
	min_length_of_cliff 4
	max_length_of_cliff 8
	cliff_curliness 10
	min_distance_cliffs 3

<TERRAIN_GENERATION>
	create_terrain WOOD               /* the woods. They come first, so that everything after them finds them in place */
	{
		base_terrain WILD_GROUND
		land_percent 9
		number_of_clumps 10
		spacing_to_other_terrain_types 5
		set_avoid_player_start_areas  /* no wood on top of a town */
		set_scale_by_groups
	}

	if NO_PONDS
	else
		create_terrain WATER
		{
			base_terrain WILD_GROUND
			land_percent 1
			number_of_clumps 3
			spacing_to_other_terrain_types 4
			set_avoid_player_start_areas
			set_scale_by_groups
			set_flat_terrain_only     /* water on a slope looks broken */
		}
	endif

	create_terrain PATCH_A            /* patches only change the look */
	{
		base_terrain WILD_GROUND
		land_percent 9
		number_of_clumps 24
		spacing_to_other_terrain_types 0
		set_scale_by_size
	}

	create_terrain PATCH_B
	{
		base_terrain WILD_GROUND
		land_percent 8
		number_of_clumps 30
		spacing_to_other_terrain_types 0
		set_scale_by_size
	}

<CONNECTION_GENERATION>
	create_connect_all_players_land   /* a way from every town to every other, so that no wood or pond shuts anybody in */
	{
		replace_terrain WOOD WAY_THROUGH_WOOD
		replace_terrain WATER SHALLOW
		terrain_cost WILD_GROUND 1    /* the dearer a ground, the more the way goes around it */
		terrain_cost PATCH_A 1
		terrain_cost PATCH_B 1
		terrain_cost WOOD 9
		terrain_cost WATER 12
		terrain_size WOOD 1 0         /* how wide the way is cut, and by how much that varies */
		terrain_size WATER 2 1
	}

<OBJECTS_GENERATION>
	/* ---------- the town of every player. Things are placed in the order of this file; what finds no
	   free place is left out without a word ---------- */
	create_object TOWN_CENTER
	{
		set_place_for_every_player
		group_placement_radius 18
		min_distance_to_players 0
		max_distance_to_players 0
	}

	create_object VILLAGER            /* without a number: as many as his nation starts with */
	{
		set_place_for_every_player
		min_distance_to_players 6
		max_distance_to_players 6
	}

	create_object SCOUT               /* the scout of his nation: a horse, an eagle, a camel */
	{
		number_of_objects 1
		set_place_for_every_player
		min_distance_to_players 7
		max_distance_to_players 9
	}

	if REGICIDE                       /* without a king a player has lost in the first second of a Regicide match */
		create_object KING
		{
			set_place_for_every_player
			min_distance_to_players 6
			max_distance_to_players 6
		}

		create_object CASTLE
		{
			set_place_for_every_player
			min_distance_to_players 10
			max_distance_to_players 11
		}
	endif

	if WALLED
		create_object WALL            /* same nearest and farthest distance: a ring of stone wall. The gates come by themselves.
		                                 A wood on the line leaves a gap there, and the edge of the map cuts the wall off */
		{
			set_place_for_every_player
			min_distance_to_players 18
			max_distance_to_players 18
		}
	endif

	/* ---------- what lies around every town. It belongs to nobody (gaia) but is placed for every player ---------- */
	create_object WOOD_TREE
	{
		number_of_objects 2
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 4
		max_distance_to_players 5
		min_distance_group_placement 2
	}

	create_object WOOD_TREE
	{
		number_of_objects 3
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 6
		max_distance_to_players 8
		min_distance_group_placement 2
	}

	create_object GOLD                /* the first gold: seven piles close by */
	{
		number_of_objects 7
		group_placement_radius 3
		set_tight_grouping
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 12
		max_distance_to_players 16
		min_distance_group_placement 7
		max_distance_to_other_zones 7
	}

	create_object GOLD                /* the second and third: four piles each, further out */
	{
		number_of_objects 4
		group_placement_radius 3
		set_tight_grouping
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 18
		max_distance_to_players 26
		min_distance_group_placement 7
		max_distance_to_other_zones 7
	}

	create_object GOLD
	{
		number_of_objects 4
		group_placement_radius 3
		set_tight_grouping
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 25
		max_distance_to_players 35
		min_distance_group_placement 7
		max_distance_to_other_zones 7
	}

	create_object STONE
	{
		number_of_objects 5
		group_placement_radius 2
		set_tight_grouping
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 14
		max_distance_to_players 18
		min_distance_group_placement 7
		max_distance_to_other_zones 7
	}

	create_object STONE
	{
		number_of_objects 4
		group_placement_radius 2
		set_tight_grouping
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 20
		max_distance_to_players 26
		min_distance_group_placement 7
		max_distance_to_other_zones 7
	}

	if DEATH_MATCH                    /* nobody gathers food in a Death Match */
	else
		create_object FORAGE          /* six berry bushes */
		{
			number_of_objects 6
			group_placement_radius 3
			set_tight_grouping
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 10
			max_distance_to_players 12
			min_distance_group_placement 6
			max_distance_to_other_zones 7
		}

		create_object SHEEP           /* four sheep by the town, twice two a little further */
		{
			number_of_objects 4
			set_loose_grouping
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 9
			max_distance_to_players 11
		}

		create_object SHEEP
		{
			number_of_objects 2
			number_of_groups 2
			set_loose_grouping
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 14
			max_distance_to_players 30
		}

		create_object DEER
		{
			number_of_objects 4
			group_variance 1
			set_loose_grouping
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 14
			max_distance_to_players 30
		}

		create_object BOAR            /* two boars, one order each, so that they do not stand together */
		{
			number_of_objects 1
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 16
			max_distance_to_players 22
		}

		create_object BOAR
		{
			number_of_objects 1
			set_gaia_object_only
			set_place_for_every_player
			min_distance_to_players 16
			max_distance_to_players 22
		}
	endif

	create_object WOLF                /* far enough from the town not to eat the first villagers */
	{
		number_of_objects 2
		set_gaia_object_only
		set_place_for_every_player
		min_distance_to_players 30
		max_distance_to_players 40
		min_distance_group_placement 12
	}

	/* ---------- the wilds: what belongs to nobody and lies anywhere ---------- */
	create_object RELIC
	{
		number_of_objects 5
		min_distance_to_players 25
		temp_min_distance_group_placement 20
	}

	create_object GOLD
	{
		number_of_objects 3
		number_of_groups 2
		group_variance 1
		group_placement_radius 2
		set_tight_grouping
		set_gaia_object_only
		set_scaling_to_map_size       /* twice on a map of 100 tiles a side, more on larger ones */
		min_distance_to_players 40
		min_distance_group_placement 9
	}

	create_object STONE
	{
		number_of_objects 4
		number_of_groups 1
		group_variance 1
		group_placement_radius 2
		set_tight_grouping
		set_gaia_object_only
		set_scaling_to_map_size
		min_distance_to_players 40
		min_distance_group_placement 9
	}

	if DEATH_MATCH
	else
		create_object DEER
		{
			number_of_objects 4
			number_of_groups 4
			group_variance 1
			set_loose_grouping
			set_gaia_object_only
			set_scaling_to_map_size
			min_distance_to_players 19
		}
	endif

	create_object WOLF
	{
		number_of_objects 1
		number_of_groups 3
		set_gaia_object_only
		set_scaling_to_map_size
		min_distance_to_players 40
		min_distance_group_placement 12
	}

	create_object WOOD_TREE           /* single trees between the woods */
	{
		number_of_objects 30
		set_gaia_object_only
		set_scaling_to_map_size
		min_distance_to_players 8
	}

	create_object HAWK
	{
		number_of_objects 6
		set_scaling_to_map_size
	}
```

## Rules the map may bring along

Put `#includeXS examplemap_rules.xs` in place of the line `/* RULES */` of the map, and this file into resources/_common/xs of the mod. Both parts were seen working in a match of one person against computer players: the stone of `main()`, and the ten gold of the rule every 30 seconds, by the numbers for the first time after 30 seconds. With several people nobody has tried it.

```c
// Example Map: rules that the map brings along. The map names this file with #includeXS, the game sends it to everybody in a lobby.
// A recorded game does not hold it: who watches a record needs the mod.

// runs once, while the map is made, before anybody sees it
void main() {
    // 100 more stone for everybody: what kind of change, what, how, how much, for whom (-1: all players)
    xsEffectAmount(cModResource, cAttributeStone, cAttributeAdd, 100.0, -1);
}

// runs during the match, every 30 seconds of game time: ten gold for every player who is still in it
rule trickle
    active
    minInterval 30
{
    for (p = 1; < 9) {
        if (xsGetPlayerInGame(p)) xsEffectAmount(cModResource, cAttributeGold, cAttributeAdd, 10.0, p);
    }
}
```

## Before it goes to the person

The game never says that a map script is wrong, it skips what it does not understand. Check by hand, every time:

1. Every `{` has its `}`, every `if` its `endif`, every `start_random` its `end_random`.
2. Every comment begins with `/* ` and ends with ` */`, spaces included. No `//`.
3. Every word of the script stands in ref/rms-words.json, at the place where the script uses it and with that many values. A word that is not there does nothing.
4. Every name in capitals stands in ref/rms-names.json or has a `#const` of its own above its first use.
5. Every player gets a Town Center, villagers and a scout, and a king under `if REGICIDE`.

The full version of this skill has a program that does all of this and more.
