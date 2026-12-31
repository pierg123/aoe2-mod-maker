"""What this data mod changes. Everything else stays as the game has it."""

NAME = 'Sturdy Militia'
VERSION = '0.1.0'
AUTHOR = 'Your name'
FOOD, WOOD, STONE, GOLD = range(4)  # the numbers of the resources in the data file


def everywhere(f, unit, what):
    """Every nation has a copy of its own of every unit: applies the change to all of them. Civ 0 owns nature."""
    n = 0
    for c in f.civs[1:]:
        if unit < len(c.units) and c.units[unit]:
            what(c.units[unit])
            n += 1
    return n


def change(f):
    """f is the game's data file. An example: the Militia (74) has 45 health and costs 55 food."""

    def militia(u):
        u.hit_points = 45
        for r in u.creatable.resource_costs:
            if r.type == FOOD and r.flag:
                r.amount = 55

    everywhere(f, 74, militia)

    # Pictures and shots (sprites.py) and abilities (abilities.py). Everything drawn has to be made first: cd art && python3 make.py captain
    #   import sprites as S, abilities as A          at the top of this file
    #   S.unit(f, [74, 75], 'captain')
    #   S.unit(f, [4, 24, 492], 'ranger'); S.projectile(f, [4, 24, 492], 'arrow')
    #   S.new_unit(f, 74, 'Stone Guardian', building=12, place=11, look='guardian', cost={FOOD: 60, GOLD: 40}, help='Slow, hard to break.')
    #   A.plunder(f, [74, 75, 77], 5)
