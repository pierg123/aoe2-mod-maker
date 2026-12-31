// The logic. Lines that begin with @int, @float or @string make an array: type, name, size, first value. name[i] reads and writes it. @NAME@ is a value from data.py.
@int one 1 -1
@int eU 200 -1
@int bnU 400 -1
@int bnT 400 0
@int tvV 260 -9999
@string gS 2 ""
@string sayT 24 ""
@int fxB @NFX2@ -1
@int buf 400 -1
@int bOn 15 0
@int bBk 15 0
@int bSig 15 -1
@int gdN @NGOODS@ 0
@int hpU 60 -1
int gNow = 0; int gStep = 0; int gBoot = 1; int gT0 = 0; int gBnN = 0; int gSeed = 7; int gProblems = 0; int gLogNew = 1;
int gFastN = 0; int gFastQ = 0; int gRate = 0;
int gHero = -1; int gEN = 0; int gWave = 0; int gPh = 0; int gKills = 0; int gA = -1; int gB = -1; int gC = -1; int gGold = 0;
int gHN = 0; int gSayN = 0; int gSayH = 0;
int gSeen = 0; int gEcho = -1; int gEchoT = 0; int gEchoBad = 0; int gEchoGo = 0; int gMenu = 0;      // the buttons
// ===== small helpers, the same in every mod
int rnd(float x = 0.0) { return (xsCeilToInt(x - 0.5)); }
int imin(int a = 0, int b = 0) { if (a < b) return (a); return (b); }
vector at(float x = 0.0, float y = 0.0) { return (xsVectorSet(x, y, 0.0)); }
int dice(int n = 2) {
    if (n < 2) return (0);
    gSeed = (gSeed * 3877 + 29573) % 139968;
    float r = 0.0 + gSeed;
    r = r * n / 139968.0;
    int k = rnd(floor(r));
    return (imin(n - 1, k));
}
float dist2(float ax = 0.0, float ay = 0.0, float bx = 0.0, float by = 0.0) {
    return ((ax - bx) * (ax - bx) + (ay - by) * (ay - by));
}
bool lives(int u = -1) {
    if (u < 0) return (false);
    if (xsDoesUnitExist(u) == false) return (false);
    return (xsGetUnitHitpoints(u) > 0.0);
}
float ux(int u = -1) { return (xsVectorGetX(xsGetUnitPosition(u))); }
float uy(int u = -1) { return (xsVectorGetY(xsGetUnitPosition(u))); }
// chat lines of the same second get lost in the game, so they wait in a queue and one goes out every second
void say(string m = "") {
    if (gSayN >= 24) { gSayH = (gSayH + 1) % 24; gSayN = gSayN - 1; }
    sayT[(gSayH + gSayN) % 24] = m; gSayN = gSayN + 1;
}
void sayTick() {
    if (gSayN < 1) return;
    xsChatData(sayT[gSayH]); gSayH = (gSayH + 1) % 24; gSayN = gSayN - 1;
}
void top(string m = "", int secs = 20) { xsDisplayInstructions(m, secs, 1, -1, cPanelTop); }
void look(float x = 0.0, float y = 0.0) { xsSetViewPosition(1, at(x, y)); }
void varTo(int x = 0, int v = 0) { if (tvV[x] != v) { tvV[x] = v; xsSetTriggerVariable(x, v); } }
void prob(string m = "") {
    gProblems = gProblems + 1;
    if (gProblems <= 6) { if (gProblems > 1) gS[1] = gS[1] + "; "; gS[1] = gS[1] + m; }
}
// The record: five numbers per entry, a marker, the time in thousandths of a second, a code and two values. File: <name of the scenario>.xsdat in the profile folder.
// 0 start (version), 1 start-up (problems, self-check), 20 something was bought (which, price), 10 a wave begins (number, enemies), 11 a wave ends (number, enemies beaten so far), 12 the hero has fallen (wave, enemies beaten), 13 won (enemies beaten, script rate)
void logw(int code = 0, int a = 0, int b = 0) {
    bool add = true; if (gLogNew == 1) add = false;
    if (xsCreateFile(add) == false) return;
    if (gLogNew == 1) {
        gLogNew = 0; xsWriteInt(777000777); xsWriteInt(xsGetWorldTime()); xsWriteInt(0); xsWriteInt(@VERNUM@); xsWriteInt(0);
    }
    xsWriteInt(777000777); xsWriteInt(xsGetWorldTime()); xsWriteInt(code); xsWriteInt(a); xsWriteInt(b); xsCloseFile();
}
// ===== taking things off the map: to a hidden corner, where a trigger removes them. What still stands there after three seconds is killed
void killU(int u = -1) { xsSetUnitHitpoints(u, 0.0); one[0] = u; xsTaskUnits(one, cActionTypeKill); }
void binU(int u = -1) {
    if (u < 0) return;
    if (xsDoesUnitExist(u) == false) return;
    xsSetUnitPosition(u, at(@BINX@, @BINY@), false);
    if (gBnN < 400) { bnU[gBnN] = u; bnT[gBnN] = gNow + 3; gBnN = gBnN + 1; }
}
void binTick() {
    int keep = 0;
    for (i = 0; < gBnN) {
        if (xsDoesUnitExist(bnU[i])) {
            if (gNow >= bnT[i]) killU(bnU[i]);
            else { bnU[keep] = bnU[i]; bnT[keep] = bnT[i]; keep = keep + 1; }
        }
    }
    gBnN = keep;
}
void attackTo(int u = -1, float x = 0.0, float y = 0.0) { one[0] = u; xsTaskUnits(one, cActionTypeAttackMove, at(x, y), -1); }
void orderAt(int u = -1, int target = -1) { one[0] = u; xsTaskUnits(one, cActionTypeDefault, xsGetUnitPosition(target), target); }
// ===== effects: a prop whose picture was replaced (data.py, FX) stands on the map for some seconds. A trigger takes all props of one kind and owner away at once, so every kind has two rounds: owner 2, and owner 1 while the first one is being cleared
void fx(int k = 0, float x = 0.0, float y = 0.0) {
    int b = 2 * k; int p = 2; if (k < 0 || k >= @NFX@) return;
    // both rounds are busy: this one is left out
    if (fxB[b] >= 0 && fxB[b] != gNow) { b = b + 1; p = 1; if (fxB[b] >= 0 && fxB[b] != gNow) return; }
    if (xsCreateUnit(fxP[k], p, at(x, y), false, false, false) >= 0) fxB[b] = gNow;
}
void fxTick() {
    for (b = 0; < 2 * @NFX@) {
        if (fxB[b] >= 0) {
            if (gNow == fxB[b] + @FXSECS@) varTo(20 + b, 1);
            if (gNow >= fxB[b] + @FXSECS@ + 2) { varTo(20 + b, 0); fxB[b] = -1; }
        }
    }
}
// nobody walks into them, no ring around them
void fxPlain() {
    for (k = 0; < @NFX@) {
        for (p = 1; < 3) {
            xsEffectAmount(cSetAttribute, fxP[k], cUnitSizeX, 0.0, p); xsEffectAmount(cSetAttribute, fxP[k], cUnitSizeY, 0.0, p);
            xsEffectAmount(cSetAttribute, fxP[k], cObstructionType, 4.0, p);
        }
    }
}
// ===== buttons in a building. The game draws its panel when the building is selected and when something is ordered there, at no other time. So after every change the script orders one button unit itself (echo).
// Every place has two units that take turns, so that a click always tells which content it was meant for. sig is a number for the content: another number means the button has changed
void btnReady() {
    int id = 0;
    for (b = 0; < 30) {
        id = tok[b]; xsEffectAmount(cSetAttribute, id, cTrainLocation, 0.0 + @SHOPID@, 1);
        xsEffectAmount(cSetAttribute, id, cTrainButton, 1.0 + b % 15, 1);
        xsEffectAmount(cSetAttribute, id, cHotkeyId, 0.0 + hkey[b % 15], 1);
        xsEffectAmount(cSetAttribute, id, cNameId, 0.0 + @BTNNAME@, 1);
        xsEffectAmount(cSetAttribute, id, cTrainTime, 0.0, 1); xsEffectAmount(cSetAttribute, id, cTrainSound, 0.0 - 1.0, 1);
        xsEffectAmount(cSetAttribute, id, cTrainSoundEvent, 0.0, 1); xsEffectAmount(cSetAttribute, id, cPopulation, 0.0, 1);
        xsEffectAmount(cSetAttribute, id, cFoodCost, 0.0, 1); xsEffectAmount(cSetAttribute, id, cWoodCost, 0.0, 1);
        xsEffectAmount(cSetAttribute, id, cGoldCost, 0.0, 1); xsEffectAmount(cSetAttribute, id, cStoneCost, 0.0, 1);
        xsEffectAmount(cEnableObject, id, cAttributeDisable, 0.0, 1);
    }
}
void btn(int b = 0, int sig = -1, int pic = -1, string text = "") {      // sig -1: nothing at this place
    int id = 0; float ic = 0.0; if (bOn[b] == 1 && bSig[b] == sig) return; if (bOn[b] == 0 && sig < 0) return;
    if (bOn[b] == 1) { xsEffectAmount(cEnableObject, tok[b + bBk[b]], cAttributeDisable, 0.0, 1); bOn[b] = 0; }
    gEchoGo = 1; if (sig < 0) return;
    bBk[b] = 15 - bBk[b]; id = tok[b + bBk[b]]; ic = xsGetObjectAttribute(1, pic, cIconId);
    if (ic >= 0.0) xsEffectAmount(cSetAttribute, id, cIconId, ic, 1);
    xsSetObjectDescription(1, id, text); xsEffectAmount(cEnableObject, id, cAttributeEnable, 0.0, 1); bOn[b] = 1; bSig[b] = sig;
}
// one order at a time; again if it has not come after three seconds, and after five times without an answer never more
void echo() {
    if (gEcho >= 0 && xsGetWorldTime() > gEchoT) {
        gEcho = -1; gEchoBad = gEchoBad + 1; gEchoGo = 1;
        if (gEchoBad == 5) top("<YELLOW>The buttons have changed. Click the shop again to see them.", 6);
    }
    if (gEchoGo == 0 || gEcho >= 0 || gEchoBad > 4) return; if (bOn[@LAST@] == 0) return;
    if (xsTrainObject(@SHOP@, tok[@LAST@ + bBk[@LAST@]], 1)) {
        gEchoGo = 0; gEcho = tok[@LAST@ + bBk[@LAST@]]; gEchoT = xsGetWorldTime() + 3000;
    }
}
int clicks() {      // looks for new button units, takes them away, and gives the place that was clicked, or -1
    int a = -1; int u = -1; int id = -1; int hit = -1; int was = gSeen;
    for (c = 0; < @NTOKC@) {
        a = xsGetPlayerUnitIds(1, tokC[c], buf);
        for (m = 0; < xsArrayGetSize(a)) {
            u = xsArrayGetInt(a, m);
            if (u > was) {
                id = xsGetUnitObjectId(u);
                for (b = 0; < 30) {
                    if (tok[b] == id) {
                        if (u > gSeen) gSeen = u;
                        binU(u);
                        if (id == gEcho) { gEcho = -1; gEchoBad = 0; }
                        else if (bOn[b % 15] == 1 && bBk[b % 15] == b - (b % 15)) hit = b % 15;
                    }
                }
            }
        }
    }
    return (hit);
}
// ===== the game: replace everything from here to the start-up with your own
void newHero() {
    gHero = xsCreateUnit(@HERO@, 1, at(@CAMPX@, @CAMPY@), false, false, false);
    if (gHero >= 0) xsSetUnitCaption(gHero, "You");
}
void gold(int n = 0) { gGold = gGold + n; xsSetPlayerAttribute(1, cAttributeGold, 0.0 + gGold); }
// class 4 is melee: the number of the class times 256, plus the value
void strong() {
    xsEffectAmount(cSetAttribute, @HERO@, cAttack, 256.0 * 4 + @HEROHIT@ + 4 * gdN[0], 1);
    xsEffectAmount(cSetAttribute, @HERO@, cArmor, 256.0 * 4 + @HEROARM@ + 2 * gdN[1], 1);
}
int price(int g = 0) { return (gdCost[g] + gdMore[g] * gdN[g]); }
// what the shop offers now. Called after everything that could change it; btn() does nothing where nothing has changed
void menu() {
    int b = 0; bool on = false;
    for (g = 0; < @NGOODS@) {
        // shown even without enough gold, so that everybody sees what there is to save for
        b = gdAt[g]; on = gdN[g] < gdMax[g] && gPh != 2;
        if (on) btn(b, price(g) * 10 + g, gdPic[g], gdA[g] + price(g) + gdB[g]);
        else btn(b);
    }
    if (gPh == 0) btn(@LAST@, 1000 + gWave, 448, "Next wave: starts at once.");
    else btn(@LAST@, 2000 + gWave, 448, "Wave " + gWave + " of @NWAVES@. Blade " + gdN[0] + ", armor " + gdN[1] + ".");
}
void buy(int g = 0) {
    int p = price(g); if (gdN[g] >= gdMax[g] || gPh == 2) return;
    if (gGold < p) { top("<RED>That costs " + p + " gold. You have " + gGold + ".", 4); return; }
    gold(0 - p); gdN[g] = gdN[g] + 1; strong(); logw(20, g, p);
    if (g == 2) {
        if (lives(gHero)) xsSetUnitHitpoints(gHero, 0.0 + @HEROHP@);
        for (k = 0; < gHN) { if (lives(hpU[k])) xsSetUnitHitpoints(hpU[k], xsGetObjectAttribute(1, 75, cHitpoints)); }
    }
    if (g == 3 && gHN < 60) {
        hpU[gHN] = xsCreateUnit(75, 1, at(@CAMPX@ + 1.5, @CAMPY@ + 1.0 * (gHN % 7) - 3.0), false, false, false);
        if (hpU[gHN] >= 0) gHN = gHN + 1;
    }
}
void press(int b = 0) {
    if (b == @LAST@) { if (gPh == 0) gT0 = gNow; return; }
    for (g = 0; < @NGOODS@) { if (gdAt[g] == b) buy(g); }
}
void shop() { int b = clicks(); if (b >= 0 && gBoot == 0) press(b); if (gBoot == 0) { menu(); echo(); } }
void wave() {
    // seven by seven around a gate, the open ground there has room for no more. Whoever is left over comes from the next gate
    int g = 0; int q = 0; int u = -1; gEN = 0; g = dice(4);
    for (k = 0; < waveN[gWave]) {
        q = (g + k / 49) % 4;
        u = xsCreateUnit(@FOE@, 2, at(gateX[q] + 0.9 * ((k % 7) - 3), gateY[q] + 0.9 * (((k / 7) % 7) - 3)), false, false, false);
        if (u >= 0) { eU[gEN] = u; gEN = gEN + 1; attackTo(u, @CAMPX@, @CAMPY@); }
    }
    for (k = 0; < 4) fx(0, gateX[k], gateY[k]);
    gWave = gWave + 1; gPh = 1; varTo(1, gWave); logw(10, gWave, gEN);
    top("<YELLOW>Wave " + gWave + " of @NWAVES@: " + gEN + " enemies.", 8);
}
void restart() {
    for (k = 0; < gEN) { if (lives(eU[k])) binU(eU[k]); eU[k] = -1; }
    gEN = 0; gWave = 0; gKills = 0; gPh = 0; gT0 = gNow + 6; varTo(3, 0);
    if (lives(gHero)) binU(gHero);
    for (k = 0; < gHN) { if (lives(hpU[k])) binU(hpU[k]); }
    gHN = 0;
    for (k = 0; < @NGOODS@) gdN[k] = 0;
    gold(0 - gGold); strong(); newHero();
}
void play() {
    int left = 0;
    if (gPh == 0) { if (gNow >= gT0) wave(); return; }
    if (gPh == 2) return;
    // an attack-move alone is not enough: whoever has nothing to do gets a new order
    for (k = 0; < gEN) {
        if (eU[k] >= 0) {
            if (lives(eU[k])) { left = left + 1; if (xsGetUnitTargetUnitId(eU[k]) < 0 && lives(gHero)) orderAt(eU[k], gHero); }
            else { eU[k] = -1; gKills = gKills + 1; gold(@KILLGOLD@); }
        }
    }
    varTo(2, left); varTo(3, gKills);
    if (lives(gHero) == false) {
        logw(12, gWave, gKills); top("<RED>You fell in wave " + gWave + ". It starts over in a moment.", 6); restart();
        return;
    }
    if (left > 0) return;
    logw(11, gWave, gKills); xsSetUnitHitpoints(gHero, 0.0 + @HEROHP@);
    if (gWave < @NWAVES@) {
        gPh = 0; gT0 = gNow + @PAUSE@;
        top("<GREEN>Wave " + gWave + " beaten. Click the Donjon to spend your gold. The next wave comes in @PAUSE@ seconds.", @PAUSE@);
        return;
    }
    gPh = 2; logw(13, gKills, gRate); top("<GREEN>All waves beaten. " + gKills + " enemies fell.", 60);
}
// ===== start-up: one step a second, with a self-check that says what does not work on this PC
void boot() {
    if (gStep == 0) {      // no array exists before initTables()
        xsSetTriggerVariable(19, 1); initTables(); gS[1] = ""; look(@CAMPX@, @CAMPY@); fxPlain(); btnReady();
        xsEffectAmount(cSetAttribute, @HERO@, cHitpoints, 0.0 + @HEROHP@, 1); strong();
        xsEffectAmount(cSetAttribute, 75, cPopulation, 0.0, 1);
        // the shop does not shoot, and no ring shows its range
        xsEffectAmount(cSetAttribute, @SHOPID@, cMaxRange, 0.0, 1); xsEffectAmount(cSetAttribute, @SHOPID@, cAttack, 256.0 * 3, 1);
        gC = xsCreateUnit(tok[0], 1, at(@BINX@, @BINY@), false, false, false);
        gA = xsCreateUnit(@FOE@, 2, at(@CAMPX@ - 6.0, @CAMPY@), false, false, false);
        gB = xsCreateUnit(448, 1, at(@CAMPX@, @CAMPY@ + 6.0), false, false, false);
        gStep = 1; gT0 = gNow + 1; return;
    }
    varTo(19, 1 + gStep);
    if (gStep == 1) {
        if (gNow < gT0) return;
        if (lives(gA) == false || lives(gB) == false) prob("creating units");
        if (xsDoesUnitExist(@SHOP@) == false) prob("the shop has another number");
        if (rnd(xsGetObjectAttribute(1, tok[1], cTrainLocation)) != @SHOPID@) prob("buttons");
        attackTo(gB, @CAMPX@ + 8.0, @CAMPY@ + 6.0); xsSetUnitOwner(gA, 1, false);
        if (lives(@RUNNER@) == false) prob("the scout has another number");
        gStep = 2; gT0 = gNow + 3; return;
    }
    if (gNow < gT0) return;
    if (ux(gB) < @CAMPX@ + 1.0) prob("walking orders"); if (xsGetUnitOwner(gA) != 1) prob("changing owner");
    binU(gA); binU(gB); gSeen = gB; if (gC > gSeen) gSeen = gC; gBoot = 0; varTo(19, 99); logw(1, gProblems, gRate);
    if (gProblems == 0) say("@NAME@ @VERSION@ is ready. Script rate " + gRate + ".");
    else say("<RED>@NAME@ self-check: " + gProblems + " problems. Please screenshot. " + gS[1]);
    newHero(); gT0 = gNow + 5;
    top("Fight off @NWAVES@ waves. Every enemy brings gold for the shop, the Donjon beside your hero.", 10);
}
// once a second, from a trigger
void tick() { gNow = xsGetGameTime(); gRate = gFastN; gFastN = 0; sayTick(); if (gBoot == 1) { boot(); return; } binTick(); fxTick(); play(); }
// about 72 times a second: for clicks and things that must feel quick. With several people it may change nothing in the game, see facts.md part 6
rule fastRule active highFrequency { gFastN = gFastN + 1; if (gBoot == 0 && gFastN % 6 == 0) shop(); }
