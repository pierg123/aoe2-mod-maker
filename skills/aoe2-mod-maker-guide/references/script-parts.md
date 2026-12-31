# More parts for the script of a map

They fit into the script of example-map.md and use its helpers. All of them were seen at work in the real game (December 2026).

Contents: 1 who is near a place, 2 damage and healing, 3 levels, 4 powers that work by themselves, 5 places that pay, 6 who falls joins the other side, 7 something that follows, 8 abilities for units, 9 what a computer player buys.

How to put one in:

1. The lines that make a table go to the others: the declaration to the top of the script, the rest into one of the functions that `initTables()` calls. Such a function takes about 70 lines, then begin another one.
2. The functions go above the first function that uses them, and below the ones they use. Above `buy()` is a good place.
3. Every part says where it is called from. Names such as exp, min or round belong to the game's own functions, so the checker refuses them.

The numbers in the examples are those of the example map: 629 is the hero, 74 the enemy, 75 a helper, 40.5 the middle of the camp, 10 gold for every enemy.

## 1. Who is near a place

Nearly everything below needs this. `around()` puts the soldiers of a player within r tiles into the list `ar` and gives their number. `nearest()` gives the soldier that stands nearest, or -1. The table holds the classes that count as soldiers: archers, infantry, riders, siege, Conquistadors, Petards, mounted archers, Hand Cannoneers, scouts, Scorpions.

```c
int ar = -1;
int fightC = -1;
ar = xsArrayCreateInt(400, -1, "example_ar");
fightC = xsArrayCreateInt(10, 0, "example_fightC");
xsArraySetInt(fightC, 0, 900);
xsArraySetInt(fightC, 1, 906);
xsArraySetInt(fightC, 2, 912);
xsArraySetInt(fightC, 3, 913);
xsArraySetInt(fightC, 4, 923);
xsArraySetInt(fightC, 5, 935);
xsArraySetInt(fightC, 6, 936);
xsArraySetInt(fightC, 7, 944);
xsArraySetInt(fightC, 8, 947);
xsArraySetInt(fightC, 9, 955);
```

```c
int around(int p = 2, float x = 0.0, float y = 0.0, float r = 5.0) {
    int c = 0;
    int m = 0;
    int n = 0;
    int u = -1;
    int a = -1;
    c = 0;
    while (c < 10) {
        a = xsGetPlayerUnitIds(p, xsArrayGetInt(fightC, c), buf);
        m = 0;
        while (m < xsArrayGetSize(a)) {
            u = xsArrayGetInt(a, m);
            if ((n < 400) && lives(u)) {
                if (dist2(ux(u), uy(u), x, y) <= (r * r)) {
                    xsArraySetInt(ar, n, u);
                    n = n + 1;
                }
            }
            m = m + 1;
        }
        c = c + 1;
    }
    return (n);
}
int nearest(int p = 2, float x = 0.0, float y = 0.0, float r = 8.0) {
    int q = 0;
    int n = around(p, x, y, r);
    int best = -1;
    float bd = 99999.0;
    float d = 0.0;
    q = 0;
    while (q < n) {
        d = dist2(ux(xsArrayGetInt(ar, q)), uy(xsArrayGetInt(ar, q)), x, y);
        if (d < bd) {
            bd = d;
            best = xsArrayGetInt(ar, q);
        }
        q = q + 1;
    }
    return (best);
}
```

## 2. Damage and healing

Nobody earns a kill for this kind of damage, so count for yourself who has fallen. `areaHurt()` gives the number of those it reached.

```c
void hurt(int u = -1, float d = 1.0) {
    float h = 0.0;
    if (lives(u) == false) {
        return;
    }
    h = xsGetUnitHitpoints(u) - d;
    if (h > 0.5) {
        xsSetUnitHitpoints(u, h);
    }
    else {
        killU(u);
    }
}
int areaHurt(int p = 2, float x = 0.0, float y = 0.0, float r = 2.0, float d = 10.0) {
    int q = 0;
    int n = around(p, x, y, r);
    q = 0;
    while (q < n) {
        hurt(xsArrayGetInt(ar, q), d);
        q = q + 1;
    }
    return (n);
}
void heal(int u = -1, float d = 1.0, float most = 100.0) {
    float h = 0.0;
    if (lives(u) == false) {
        return;
    }
    h = xsGetUnitHitpoints(u) + d;
    if (h > most) {
        h = most;
    }
    xsSetUnitHitpoints(u, h);
}
```

## 3. Levels

Call `gain(1)` for every enemy that falls, in `play()` where the gold is given. In `restart()` set gLvl = 1, gExp = 0 and call `grow()`. A level adds 60 health and 3 attack here. Attack is class 4, melee: the number of the class times 256, plus the value.

```c
int gLvl = 1;
int gExp = 0;
int need() {
    return (3 + (3 * gLvl));
}
float heroMax() {
    return (0.0 + 800 + (60 * (gLvl - 1)));
}
void grow() {
    xsEffectAmount(0, 629, 0, heroMax(), 1);
    xsEffectAmount(0, 629, 9, (256.0 * 4) + 12 + (4 * xsArrayGetInt(gdN, 0)) + (3 * (gLvl - 1)), 1);
    if (lives(gHero)) {
        xsSetUnitCaption(gHero, "Level " + gLvl);
    }
}
void gain(int n = 1) {
    int was = gLvl;
    gExp = gExp + n;
    while (gExp >= need()) {
        gExp = gExp - need();
        gLvl = gLvl + 1;
    }
    if (gLvl != was) {
        grow();
        heal(gHero, 200.0, heroMax());
        logw(30, gLvl, gKills);
        top("<GREEN>Level " + gLvl + ".", 4);
    }
}
```

## 4. Powers that work by themselves

From `play()` once a second while the fight is on. Nobody has to click, which suits a game that has no buttons for spells. The table: from which level on, every how many seconds, reach in tiles, strength, and the kind: 0 all around the hero, 1 the nearest enemy and who stands beside it, 2 heals friends.

```c
int pwLv = -1;
int pwEv = -1;
int pwR = -1;
int pwD = -1;
int pwHow = -1;
pwLv = xsArrayCreateInt(3, 0, "example_pwLv");
pwEv = xsArrayCreateInt(3, 0, "example_pwEv");
pwR = xsArrayCreateFloat(3, 0.0, "example_pwR");
pwD = xsArrayCreateInt(3, 0, "example_pwD");
pwHow = xsArrayCreateInt(3, 0, "example_pwHow");
xsArraySetInt(pwLv, 0, 1);
xsArraySetInt(pwLv, 1, 2);
xsArraySetInt(pwLv, 2, 3);
xsArraySetInt(pwEv, 0, 3);
xsArraySetInt(pwEv, 1, 4);
xsArraySetInt(pwEv, 2, 5);
xsArraySetFloat(pwR, 0, 2.5);
xsArraySetFloat(pwR, 1, 9.0);
xsArraySetFloat(pwR, 2, 6.0);
xsArraySetInt(pwD, 0, 8);
xsArraySetInt(pwD, 1, 25);
xsArraySetInt(pwD, 2, 15);
xsArraySetInt(pwHow, 1, 1);
xsArraySetInt(pwHow, 2, 2);
```

```c
void powers() {
    int k = 0;
    int q = 0;
    float x = 0.0;
    float y = 0.0;
    int u = -1;
    int n = 0;
    if (lives(gHero) == false) {
        return;
    }
    x = ux(gHero);
    y = uy(gHero);
    k = 0;
    while (k < 3) {
        if ((gLvl >= xsArrayGetInt(pwLv, k)) && ((gNow % xsArrayGetInt(pwEv, k)) == 0)) {
            if (xsArrayGetInt(pwHow, k) == 0) {
                n = areaHurt(2, x, y, xsArrayGetFloat(pwR, k), 0.0 + xsArrayGetInt(pwD, k));
            }
            else if (xsArrayGetInt(pwHow, k) == 1) {
                u = nearest(2, x, y, xsArrayGetFloat(pwR, k));
                if (u >= 0) {
                    n = areaHurt(2, ux(u), uy(u), 1.5, 0.0 + xsArrayGetInt(pwD, k));
                }
            }
            else {
                n = around(1, x, y, xsArrayGetFloat(pwR, k));
                q = 0;
                while (q < n) {
                    if (xsArrayGetInt(ar, q) != gHero) {
                        heal(xsArrayGetInt(ar, q), 0.0 + xsArrayGetInt(pwD, k), xsGetObjectAttribute(1, xsGetUnitObjectId(xsArrayGetInt(ar, q)), 0));
                    }
                    q = q + 1;
                }
            }
        }
        k = k + 1;
    }
}
```

## 5. Places that pay whoever holds them

From `play()` once a second. Whoever stands there alone for six seconds gets the place, and every place brings 5 gold every five seconds. A marker that belongs to nobody has to be plain decoration (720 here), because real buildings go to the first player who comes near.

```c
int plU = -1;
int plOwn = -1;
int plBy = -1;
int plT = -1;
int plX = -1;
int plY = -1;
plU = xsArrayCreateInt(3, -1, "example_plU");
plOwn = xsArrayCreateInt(3, 0, "example_plOwn");
plBy = xsArrayCreateInt(3, 0, "example_plBy");
plT = xsArrayCreateInt(3, 0, "example_plT");
plX = xsArrayCreateFloat(3, 0.0, "example_plX");
plY = xsArrayCreateFloat(3, 0.0, "example_plY");
xsArraySetFloat(plX, 0, 31.5);
xsArraySetFloat(plX, 1, 40.5);
xsArraySetFloat(plX, 2, 48.5);
xsArraySetFloat(plY, 0, 40.5);
xsArraySetFloat(plY, 1, 30.5);
xsArraySetFloat(plY, 2, 48.5);
```

```c
int placesOf(int p = 1) {
    int k = 0;
    int n = 0;
    k = 0;
    while (k < 3) {
        if (xsArrayGetInt(plOwn, k) == p) {
            n = n + 1;
        }
        k = k + 1;
    }
    return (n);
}
void places() {
    int k = 0;
    int a = 0;
    int b = 0;
    int by = 0;
    k = 0;
    while (k < 3) {
        if (xsArrayGetInt(plU, k) < 0) {
            xsArraySetInt(plU, k, xsCreateUnit(720, 0, at(xsArrayGetFloat(plX, k), xsArrayGetFloat(plY, k)), false, false, false));
        }
        a = around(1, xsArrayGetFloat(plX, k), xsArrayGetFloat(plY, k), 5.0);
        b = around(2, xsArrayGetFloat(plX, k), xsArrayGetFloat(plY, k), 5.0);
        by = 0;
        if ((a > 0) && (b == 0)) {
            by = 1;
        }
        if ((b > 0) && (a == 0)) {
            by = 2;
        }
        if ((by == 0) || (by == xsArrayGetInt(plOwn, k))) {
            xsArraySetInt(plT, k, 0);
        }
        else {
            if (by != xsArrayGetInt(plBy, k)) {
                xsArraySetInt(plT, k, 0);
            }
            xsArraySetInt(plBy, k, by);
            xsArraySetInt(plT, k, xsArrayGetInt(plT, k) + 1);
            if (xsArrayGetInt(plT, k) >= 6) {
                xsArraySetInt(plOwn, k, by);
                xsArraySetInt(plT, k, 0);
                xsSetUnitOwner(xsArrayGetInt(plU, k), by, false);
                logw(31, k, by);
                if (by == 1) {
                    say("<GREEN>You took a place and hold " + placesOf(1) + " now.");
                }
                else {
                    say("<RED>The enemy has taken a place.");
                }
            }
        }
        k = k + 1;
    }
    if (((gNow % 5) == 0) && (placesOf(1) > 0)) {
        gold(5 * placesOf(1));
    }
}
```

## 6. Who falls joins the other side

A fallen unit tells nothing any more, so the place of every living one has to be written down before: call `seen(k)` in `play()` for everyone alive and `joins(k)` for everyone who fell. Limit the army, or the winner of the first fight has won the match.

```c
int eX = -1;
int eY = -1;
eX = xsArrayCreateFloat(200, 0.0, "example_eX");
eY = xsArrayCreateFloat(200, 0.0, "example_eY");
```

```c
void seen(int k = 0) {
    xsArraySetFloat(eX, k, ux(xsArrayGetInt(eU, k)));
    xsArraySetFloat(eY, k, uy(xsArrayGetInt(eU, k)));
}
void joins(int k = 0) {
    int u = -1;
    if (gHN >= 60) {
        return;
    }
    u = xsCreateUnit(75, 1, at(xsArrayGetFloat(eX, k), xsArrayGetFloat(eY, k)), false, false, false);
    if (u < 0) {
        return;
    }
    xsSetUnitHitpoints(u, 20.0);
    xsArraySetInt(hpU, gHN, u);
    gHN = gHN + 1;
}
```

## 7. Something that follows whoever is alone beside it

A cart, a prisoner, a relic. From `play()` once a second, with the place where it starts. Whoever is left behind beside it holds it there.

```c
int gCart = -1;
int gCartOf = 0;
void cart(float x = 0.0, float y = 0.0) {
    int a = 0;
    int b = 0;
    int u = -1;
    float cx = 0.0;
    float cy = 0.0;
    if (gCart < 0) {
        gCart = xsCreateUnit(204, 2, at(x, y), false, false, false);
        if (gCart >= 0) {
            gCartOf = 2;
            xsSetUnitProperty(gCart, 10, 0.0);
            xsSetUnitProperty(gCart, 9, 0.0);
            xsSetUnitProperty(gCart, 8, 0.0);
        }
        return;
    }
    if (xsDoesUnitExist(gCart) == false) {
        gCart = -1;
        return;
    }
    cx = ux(gCart);
    cy = uy(gCart);
    a = around(1, cx, cy, 4.0);
    b = around(2, cx, cy, 4.0);
    if ((a > 0) && (b == 0)) {
        gCartOf = 1;
    }
    if ((b > 0) && (a == 0)) {
        gCartOf = 2;
    }
    if (xsGetUnitOwner(gCart) != gCartOf) {
        xsSetUnitOwner(gCart, gCartOf, false);
    }
    u = nearest(gCartOf, cx, cy, 6.0);
    if (u < 0) {
        return;
    }
    if (dist2(ux(u), uy(u), cx, cy) > 2.0) {
        xsArraySetInt(one, 0, gCart);
        xsTaskUnits(one, 1, xsGetUnitPosition(u), -1);
    }
}
```

## 8. Abilities for units, without a data mod

Auras, slowing, poison, healing, plunder. Call them once at the start for every player who has such units, for instance `wake(125, 32, 1); auraHeals(125, 93, 1);`. They work at once, also for units that already stand on the map, and all were measured in the real game with exactly these values.

The switches of a unit are one sum, attribute 63: 1 ignores armor, 4 every hit strips a point of armor, 16 archers have it, 32 wakes auras, 128 wakes what acts on a hit. Most melee units start with 0, foot archers with 16, so an archer that poisons needs 144. Without its switch an ability sleeps, and no error tells you.

| function | what it does | needs |
|---|---|---|
| auraTimes(unit, to, p, attribute, times, tiles, whom) | units of the kind "to" near it have an attribute times as much: 5 speed, 9 attack, 10 seconds between two hits. whom: 1 your own, 2 enemies. The game draws the circle | wake 32 |
| auraHeals(unit, to, p, perMinute, tiles) | units of the kind "to" near it heal | wake 32 |
| slows(unit, p, part, seconds) | whoever it hits walks slower, 0.4 is 40 percent. Counts from the first hit, more hits do not prolong it | wake 128 |
| poisons(unit, p, perMinute, seconds) | whoever it hits loses health for a while. Every hit adds its own | wake 128, archers 144 |
| medic(unit, p) | heals wounded friends as a Monk does, 2 health a second | |
| plunders(unit, p, what, much) | something for every enemy it defeats: 0 food, 1 wood, 2 stone, 3 gold | |
| tramples(unit, p) | hurts the enemies it rides over | |

```c
void wake(int unit = 0, int sum = 32, int p = 1) {
    xsEffectAmount(0, unit, 63, 0.0 + sum, p);
}
void auraTimes(int unit = 0, int to = 0, int p = 1, int att = 5, float times = 1.5, float tiles = 6.0, int whom = 1) {
    xsResetTaskAmount();
    xsTaskAmount(0, times);
    xsTaskAmount(1, 1.0);
    xsTaskAmount(2, tiles);
    xsTaskAmount(4, 0.0 + att);
    xsTaskAmount(5, 3.0);
    xsTaskAmount(6, 0.0 + whom);
    xsTaskAmount(25, 23.0);
    xsTask(unit, 155, to, p);
}
void auraHeals(int unit = 0, int to = 0, int p = 1, float perMinute = 120.0, float tiles = 6.0) {
    xsResetTaskAmount();
    xsTaskAmount(0, perMinute);
    xsTaskAmount(1, 1.0);
    xsTaskAmount(2, tiles);
    xsTaskAmount(4, 109.0);
    xsTaskAmount(5, 6.0);
    xsTaskAmount(6, 1.0);
    xsTaskAmount(25, 21.0);
    xsTask(unit, 155, to, p);
}
void slows(int unit = 0, int p = 1, float part = 0.4, float secs = 6.0) {
    xsResetTaskAmount();
    xsTaskAmount(0, 0.0 - part);
    xsTaskAmount(1, secs);
    xsTaskAmount(2, 1.0);
    xsTaskAmount(4, 5.0);
    xsTaskAmount(5, 3.0);
    xsTaskAmount(6, 2.0);
    xsTask(unit, 157, 0 - 1, p);
}
void poisons(int unit = 0, int p = 1, float perMinute = 300.0, float secs = 10.0) {
    xsResetTaskAmount();
    xsTaskAmount(0, 0.0 - perMinute);
    xsTaskAmount(1, secs);
    xsTaskAmount(2, 1.0);
    xsTaskAmount(4, 109.0);
    xsTask(unit, 157, 0 - 1, p);
}
void medic(int unit = 0, int p = 1) {
    xsResetTaskAmount();
    xsTaskAmount(0, 2.0);
    xsTask(unit, 105, 0 - 1, p);
}
void plunders(int unit = 0, int p = 1, int what = 3, float much = 5.0) {
    xsResetTaskAmount();
    xsTaskAmount(0, much);
    xsTaskAmount(6, 1.0);
    xsTaskAmount(9, 551.0);
    xsTaskAmount(10, 0.0 + what);
    xsTask(unit, 154, 0 - 1, p);
    xsSetPlayerAttribute(p, 551, 1.0);
}
void tramples(int unit = 0, int p = 1) {
    xsResetTaskAmount();
    xsTaskAmount(0, 6.0);
    xsTaskAmount(1, 0.25);
    xsTaskAmount(2, 1.0);
    xsTask(unit, 152, 0 - 1, p);
}
```

The checker calls xsTask old and names xsModifyObjectTasks instead. That one needs every field filled in, or it does nothing and says nothing.

Two more work only for units that are made afterwards: attribute 109 heals the unit itself (health a minute), and attribute 66 is the unit that stands up where it falls:

```c
xsEffectAmount(0, unit, 109, 60.0, p);
xsEffectAmount(0, unit, 66, 75.0, p);
```

Some heroes and the Town Center carry an aura that sleeps: wake(160, 32, p) makes Pikemen and others faster near Richard, wake(109, 34, p) lets the Town Center heal 15 health a minute.

## 9. What a computer player buys

The best of all things it can afford. `worth()` is the place for its plan: how good a thing is against what the enemy has, how many it has already. A little luck keeps two matches from being the same.

```c
float worth(int g = 0) {
    return (((1.0 + (0.01 * xsArrayGetInt(gdMax, g))) - (0.3 * xsArrayGetInt(gdN, g))) + (0.01 * dice(50)));
}
int choice() {
    int g = 0;
    int best = -1;
    float bv = 0.0 - 99.0;
    float v = 0.0;
    g = 0;
    while (g < 4) {
        if ((gGold >= price(g)) && (xsArrayGetInt(gdN, g) < xsArrayGetInt(gdMax, g))) {
            v = worth(g);
            if (v > bv) {
                bv = v;
                best = g;
            }
        }
        g = g + 1;
    }
    return (best);
}
```
