// Ready-made parts for engine.xs. This file is not read by the build: copy what you need.
//   1. The settings below go into data.py, their tables into TABLES there.
//   2. The lines with @int and @float go to the top of engine.xs, the functions above buy().
//   3. Every part says where it is called from. Names such as exp, min or round are taken by the game's own functions; the check of the script says so.
// All parts were seen at work in the real game (30 December 2026), and all but the abilities were played in the simulator as well.
//
// data.py:
//   FIGHT = [900, 906, 912, 913, 923, 935, 936, 944, 947, 955]; NFIGHT = len(FIGHT)                       # the classes that count as soldiers: archers, infantry, riders, siege, Conquistadors, Petards, mounted archers, Hand Cannoneers, scouts, Scorpions
//   LVLHP = 60; LVLHIT = 3                                                                                # what a level adds to the hero
//   POWERS = [(1, 3, 2.5, 8, 0), (2, 4, 9.0, 25, 1), (3, 5, 6.0, 15, 2)]; NPOWERS = len(POWERS)           # from this level on, every so many seconds, reach in tiles, strength, kind: 0 all around the hero, 1 the nearest enemy and who stands beside it, 2 heals friends
//   PLACES = [(31, 40), (40, 30), (48, 48)]; NPLACES = len(PLACES); PLACEMARK = 720                       # places to take and hold (on open ground), and the prop that marks them
//   PLACER = 5.0; PLACESECS = 6; PLACEPAY = 5                                                             # how near, how long alone, gold every five seconds
//   TABLES: fightC=('int', FIGHT), pwLv=('int', [p[0] for p in POWERS]), pwEv=('int', [p[1] for p in POWERS]), pwR=('float', [p[2] for p in POWERS]), pwD=('int', [p[3] for p in POWERS]), pwHow=('int', [p[4] for p in POWERS]),
//           plX=('float', [p[0] + .5 for p in PLACES]), plY=('float', [p[1] + .5 for p in PLACES])

// ===== who is near a place. The base of nearly everything below. Seen in the real game
@int ar 400 -1
// puts the soldiers of player p within r tiles into ar[] and gives their number
int around(int p = 2, float x = 0.0, float y = 0.0, float r = 5.0) {
    int n = 0; int u = -1; int a = -1;
    for (c = 0; < @NFIGHT@) {
        a = xsGetPlayerUnitIds(p, fightC[c], buf);
        for (m = 0; < xsArrayGetSize(a)) {
            u = xsArrayGetInt(a, m);
            if (n < 400 && lives(u)) { if (dist2(ux(u), uy(u), x, y) <= r * r) { ar[n] = u; n = n + 1; } }
        }
    }
    return (n);
}
int nearest(int p = 2, float x = 0.0, float y = 0.0, float r = 8.0) {      // the soldier of player p that stands nearest, or -1
    int n = around(p, x, y, r); int best = -1; float bd = 99999.0; float d = 0.0;
    for (q = 0; < n) { d = dist2(ux(ar[q]), uy(ar[q]), x, y); if (d < bd) { bd = d; best = ar[q]; } }
    return (best);
}
// ===== damage and healing by the script. Seen in the real game. Nobody earns a kill for it, so count for yourself who has fallen
void hurt(int u = -1, float d = 1.0) {
    float h = 0.0;
    if (lives(u) == false) return;
    h = xsGetUnitHitpoints(u) - d;
    if (h > 0.5) xsSetUnitHitpoints(u, h);
    else killU(u);
}
// gives the number of those it reached
int areaHurt(int p = 2, float x = 0.0, float y = 0.0, float r = 2.0, float d = 10.0) {
    int n = around(p, x, y, r);
    for (q = 0; < n) hurt(ar[q], d);
    return (n);
}
void heal(int u = -1, float d = 1.0, float most = 100.0) {
    float h = 0.0;
    if (lives(u) == false) return;
    h = xsGetUnitHitpoints(u) + d;
    if (h > most) h = most;
    xsSetUnitHitpoints(u, h);
}
// ===== levels. Call gain(1) for every enemy that falls (in play(), beside gold(@KILLGOLD@)), and set gLvl = 1; gExp = 0; grow(); in restart(). Seen in the real game
int gLvl = 1; int gExp = 0;
int need() { return (3 + 3 * gLvl); }
float heroMax() { return (0.0 + @HEROHP@ + @LVLHP@ * (gLvl - 1)); }
void grow() {      // attack is class 4, melee: the number of the class times 256, plus the value
    xsEffectAmount(cSetAttribute, @HERO@, cHitpoints, heroMax(), 1);
    xsEffectAmount(cSetAttribute, @HERO@, cAttack, 256.0 * 4 + @HEROHIT@ + 4 * gdN[0] + @LVLHIT@ * (gLvl - 1), 1);
    if (lives(gHero)) xsSetUnitCaption(gHero, "Level " + gLvl);
}
void gain(int n = 1) {
    int was = gLvl;
    gExp = gExp + n;
    while (gExp >= need()) { gExp = gExp - need(); gLvl = gLvl + 1; }
    if (gLvl != was) { grow(); heal(gHero, 200.0, heroMax()); logw(30, gLvl, gKills); top("<GREEN>Level " + gLvl + ".", 4); }
}
// ===== powers that work by themselves, from play() once a second while the fight is on. Seen in the real game. Nobody has to click, which suits a game that has no buttons for spells
void powers() {
    float x = 0.0; float y = 0.0; int u = -1; int n = 0; if (lives(gHero) == false) return; x = ux(gHero); y = uy(gHero);
    for (k = 0; < @NPOWERS@) {
        if (gLvl >= pwLv[k] && (gNow % pwEv[k]) == 0) {
            if (pwHow[k] == 0) { if (areaHurt(2, x, y, pwR[k], 0.0 + pwD[k]) > 0) fx(0, x, y); }
            else if (pwHow[k] == 1) {
                u = nearest(2, x, y, pwR[k]);
                if (u >= 0) { fx(0, ux(u), uy(u)); n = areaHurt(2, ux(u), uy(u), 1.5, 0.0 + pwD[k]); }
            }
            else {
                n = around(1, x, y, pwR[k]);
                for (q = 0; < n) {
                    if (ar[q] != gHero) heal(ar[q], 0.0 + pwD[k], xsGetObjectAttribute(1, xsGetUnitObjectId(ar[q]), cHitpoints));
                }
            }
        }
    }
}
// ===== places that pay whoever holds them, from play() once a second. Seen in the real game. A marker that belongs to nobody has to be plain decoration: real buildings go to the first player who comes near
@int plU @NPLACES@ -1
@int plOwn @NPLACES@ 0
@int plBy @NPLACES@ 0
@int plT @NPLACES@ 0
int placesOf(int p = 1) { int n = 0; for (k = 0; < @NPLACES@) { if (plOwn[k] == p) n = n + 1; } return (n); }
void places() {
    int a = 0; int b = 0; int by = 0;
    for (k = 0; < @NPLACES@) {
        if (plU[k] < 0) plU[k] = xsCreateUnit(@PLACEMARK@, 0, at(plX[k], plY[k]), false, false, false);
        a = around(1, plX[k], plY[k], @PLACER@); b = around(2, plX[k], plY[k], @PLACER@); by = 0;
        if (a > 0 && b == 0) by = 1;
        if (b > 0 && a == 0) by = 2;
        if (by == 0 || by == plOwn[k]) plT[k] = 0;
        else {
            if (by != plBy[k]) plT[k] = 0;
            plBy[k] = by; plT[k] = plT[k] + 1;
            if (plT[k] >= @PLACESECS@) {
                plOwn[k] = by; plT[k] = 0; xsSetUnitOwner(plU[k], by, false); logw(31, k, by);
                if (by == 1) say("<GREEN>You took a place and hold " + placesOf(1) + " now.");
                else say("<RED>The enemy has taken a place.");
            }
        }
    }
    if ((gNow % 5) == 0 && placesOf(1) > 0) gold(@PLACEPAY@ * placesOf(1));
}
// ===== who falls joins the other side. Places of the living have to be known, because a fallen unit tells nothing any more: call seen() in play() for everyone alive, joins() for everyone who fell. Seen in the real game
@float eX 200 0.0
@float eY 200 0.0
void seen(int k = 0) { eX[k] = ux(eU[k]); eY[k] = uy(eU[k]); }
void joins(int k = 0) {
    int u = -1;
    if (gHN >= 60) return;
    u = xsCreateUnit(75, 1, at(eX[k], eY[k]), false, false, false);
    if (u < 0) return;
    xsSetUnitHitpoints(u, 20.0); hpU[gHN] = u; gHN = gHN + 1;
}
// ===== something that follows whoever is alone beside it: a cart, a prisoner, a relic. From play() once a second. Seen in the real game. Whoever is left behind beside it holds it there
int gCart = -1; int gCartOf = 0;
void cart(float x = 0.0, float y = 0.0) {      // x, y: where it starts
    int a = 0; int b = 0; int u = -1; float cx = 0.0; float cy = 0.0;
    if (gCart < 0) {
        gCart = xsCreateUnit(204, 2, at(x, y), false, false, false);
        if (gCart >= 0) {
            gCartOf = 2; xsSetUnitProperty(gCart, cUnitSelectable, 0.0); xsSetUnitProperty(gCart, cUnitAttackable, 0.0);
            xsSetUnitProperty(gCart, cUnitTargetable, 0.0);
        }
        return;
    }
    if (xsDoesUnitExist(gCart) == false) { gCart = -1; return; }
    cx = ux(gCart); cy = uy(gCart); a = around(1, cx, cy, 4.0); b = around(2, cx, cy, 4.0);
    if (a > 0 && b == 0) gCartOf = 1; if (b > 0 && a == 0) gCartOf = 2;
    if (xsGetUnitOwner(gCart) != gCartOf) xsSetUnitOwner(gCart, gCartOf, false);
    u = nearest(gCartOf, cx, cy, 6.0); if (u < 0) return;
    if (dist2(ux(u), uy(u), cx, cy) > 2.0) { one[0] = gCart; xsTaskUnits(one, cActionTypeMove, xsGetUnitPosition(u), -1); }
}
// ===== abilities for units, without a data mod: auras, slowing, poison, healing, plunder. Call them once at the start for every player p who has such units. They work at once, also for units that already stand on the map.
// All of them were measured in the real game with exactly these values. The simulator does not play them. The checker calls xsTask old and names xsModifyObjectTasks instead: that one needs every field filled in, or it does nothing and says nothing
// The switches of a unit are one sum (attribute 63): 1 ignores armor, 4 every hit strips a point of armor, 16 archers have it, 32 wakes auras, 128 wakes what acts on a hit. Most melee units start with 0, foot archers with 16. An archer that poisons needs 144
void wake(int unit = 0, int sum = 32, int p = 1) { xsEffectAmount(cSetAttribute, unit, 63, 0.0 + sum, p); }
// units of the kind "to" within so many tiles have an attribute times as much: 5 speed, 9 attack, 10 seconds between two hits. whom: 1 your own, 2 enemies. The game draws the circle. Needs wake(unit, 32, p)
void auraTimes(int unit = 0, int to = 0, int p = 1, int att = 5, float times = 1.5, float tiles = 6.0, int whom = 1) {
    xsResetTaskAmount(); xsTaskAmount(0, times); xsTaskAmount(1, 1.0); xsTaskAmount(2, tiles); xsTaskAmount(4, 0.0 + att);
    xsTaskAmount(5, 3.0); xsTaskAmount(6, 0.0 + whom); xsTaskAmount(25, 23.0); xsTask(unit, 155, to, p);
}
void auraHeals(int unit = 0, int to = 0, int p = 1, float perMinute = 120.0, float tiles = 6.0) {
    xsResetTaskAmount(); xsTaskAmount(0, perMinute); xsTaskAmount(1, 1.0); xsTaskAmount(2, tiles); xsTaskAmount(4, 109.0);
    xsTaskAmount(5, 6.0); xsTaskAmount(6, 1.0); xsTaskAmount(25, 21.0); xsTask(unit, 155, to, p);
}
// whoever this unit hits walks slower, part 0.4 = 40 percent. Counts from the first hit, more hits do not prolong it. Needs wake(unit, 128, p)
void slows(int unit = 0, int p = 1, float part = 0.4, float secs = 6.0) {
    xsResetTaskAmount(); xsTaskAmount(0, 0.0 - part); xsTaskAmount(1, secs); xsTaskAmount(2, 1.0); xsTaskAmount(4, 5.0);
    xsTaskAmount(5, 3.0); xsTaskAmount(6, 2.0);
    xsTask(unit, 157, 0 - 1, p);
}
// whoever this unit hits loses health for a while. Every hit adds its own. Needs wake(unit, 128, p), for archers 144
void poisons(int unit = 0, int p = 1, float perMinute = 300.0, float secs = 10.0) {
    xsResetTaskAmount(); xsTaskAmount(0, 0.0 - perMinute); xsTaskAmount(1, secs); xsTaskAmount(2, 1.0); xsTaskAmount(4, 109.0);
    xsTask(unit, 157, 0 - 1, p);
}
// heals wounded friends as a Monk does, 2 health a second
void medic(int unit = 0, int p = 1) { xsResetTaskAmount(); xsTaskAmount(0, 2.0); xsTask(unit, 105, 0 - 1, p); }
// something for every enemy it defeats: 0 food, 1 wood, 2 stone, 3 gold
void plunders(int unit = 0, int p = 1, int what = 3, float much = 5.0) {
    xsResetTaskAmount(); xsTaskAmount(0, much); xsTaskAmount(6, 1.0); xsTaskAmount(9, 551.0); xsTaskAmount(10, 0.0 + what);
    xsTask(unit, 154, 0 - 1, p);
    xsSetPlayerAttribute(p, 551, 1.0);
}
// hurts the enemies it rides over
void tramples(int unit = 0, int p = 1) {
    xsResetTaskAmount(); xsTaskAmount(0, 6.0); xsTaskAmount(1, 0.25); xsTaskAmount(2, 1.0); xsTask(unit, 152, 0 - 1, p);
}
// These two work only for units that are made afterwards, not for those that already stand there:
// xsEffectAmount(cSetAttribute, unit, 109, 60.0, p);      it heals itself, 60 health a minute
// xsEffectAmount(cSetAttribute, unit, 66, 75.0, p);       a Man-at-Arms (75) stands up where it falls
// Some heroes and the Town Center carry an aura that sleeps: wake(160, 32, p) makes Pikemen and others faster near Richard, wake(109, 34, p) lets the Town Center heal 15 health a minute
// ===== what a computer player buys: the best of all things it can afford. worth() is the place for its plan. A little luck keeps two matches from being the same. Seen in the real game, there with a table of which unit beats which
float worth(int g = 0) { return (1.0 + 0.01 * gdMax[g] - 0.3 * gdN[g] + 0.01 * dice(50)); }
int choice() {
    int best = -1; float bv = 0.0 - 99.0; float v = 0.0;
    for (g = 0; < @NGOODS@) { if (gGold >= price(g) && gdN[g] < gdMax[g]) { v = worth(g); if (v > bv) { bv = v; best = g; } } }
    return (best);
}
// ===== several people. On each PC the fast rule may run at another pace, so it changes nothing: it only sees that its own player has clicked and sends word. The game then calls onClick() on all PCs at the same moment.
// Its own variables begin with l. In data.py every player needs his own buttons (the functions above know only player 1). In the real game the call worked with one person, nobody has tried it on several PCs yet
// int lSeen = -1; int lSent = 0;
// void onClick(int from = 0) { if (gBoot == 0) shopOf(from); }
// void sendClick() { int t = xsGetWorldTime(); int w = xsUnsyncGetLocalPlayerId(); int top = -1; if (t - lSent < 300) return;          // the game carries at most four messages a second for each player
//     ... top = the newest button unit of player w, as in clicks(), but with a list of its own instead of buf, and without taking anything away ...
//     if (top <= lSeen) return; lSeen = top; lSent = t; xsResetNetData(); xsSendNetData("onClick"); }
