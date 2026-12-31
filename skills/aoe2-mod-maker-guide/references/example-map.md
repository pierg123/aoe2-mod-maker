# A small complete map, to copy from

One hero against three waves of enemies, with a shop that has real buttons. It shows how a script, triggers and a map work together, and most of it is worth keeping for any other idea. The map it was made from has been played to the end in the real game (December 2026, one person). Newer than that, and not seen in the game yet, is only the queue that lets out one chat line a second.

Contents: 1 how it fits together, 2 the script in seven parts, 3 the program that writes the map, 4 checks, 5 making it into something else.

## 1. How it fits together

- The whole script stands as text in the first trigger of the scenario, in an effect of the kind "Script Call". The package AoE2ScenarioParser puts it there (`xs_manager`).
- A second trigger loops once a second and calls `tick()`. Everything slow happens there: start-up, waves, clearing up.
- The rule `fastRule` runs about 70 times a second. It only looks after the shop, so that a click is answered at once.
- What the script throws away walks to a hidden corner, where a trigger removes it.
- Numbers get from the script onto the screen through trigger variables and an objective. Variable 19 is the step of the start-up. Two more triggers look at it and say so on the screen when the script did not load or has stopped, which is the only way to notice that.
- Units that the script has to find carry fixed numbers: 11 scout, 12 and 13 Town Centers, 14 and 15 Siege Workshops, 16 the shop. Everything else on the map gets numbers from 3000.

## 2. The script

Write the blocks one after the other into one file, `script.xs`. The language is close to C, with rules of its own that facts.md lists in part 3: every parameter needs a default, functions stand above their use, no `!x`, no minus in front of a name. Arrays are used through functions, xsArrayGetInt(name, place) and xsArraySetInt(name, place, value).

**Tables.** Everything that is a list: what the waves hold, what the shop sells, the units that serve as buttons, and empty lists for the script to work with. No array exists before `initTables()` has run. Every array needs a name of its own in the whole match, here with "example_" in front.

```c
int waveN = -1;
int tok = -1;
int tokC = -1;
int hkey = -1;
int gdAt = -1;
int gdPic = -1;
int gdCost = -1;
int gdMore = -1;
int gdMax = -1;
int gdA = -1;
int gdB = -1;
int gateX = -1;
int gateY = -1;
int one = -1;
int eU = -1;
int bnU = -1;
int bnT = -1;
int tvV = -1;
int gS = -1;
int sayT = -1;
int buf = -1;
int bOn = -1;
int bBk = -1;
int bSig = -1;
int gdN = -1;
int hpU = -1;
void init0() {
    one = xsArrayCreateInt(1, -1, "example_one");
    eU = xsArrayCreateInt(200, -1, "example_eU");
    bnU = xsArrayCreateInt(400, -1, "example_bnU");
    bnT = xsArrayCreateInt(400, 0, "example_bnT");
    tvV = xsArrayCreateInt(260, -9999, "example_tvV");
    gS = xsArrayCreateString(2, "", "example_gS");
    sayT = xsArrayCreateString(24, "", "example_sayT");
    buf = xsArrayCreateInt(400, -1, "example_buf");
    bOn = xsArrayCreateInt(15, 0, "example_bOn");
    bBk = xsArrayCreateInt(15, 0, "example_bBk");
    bSig = xsArrayCreateInt(15, -1, "example_bSig");
    gdN = xsArrayCreateInt(4, 0, "example_gdN");
    hpU = xsArrayCreateInt(60, -1, "example_hpU");
    waveN = xsArrayCreateInt(3, 0, "example_waveN");
    tok = xsArrayCreateInt(30, 0, "example_tok");
    tokC = xsArrayCreateInt(7, 0, "example_tokC");
    hkey = xsArrayCreateInt(15, 0, "example_hkey");
    gdAt = xsArrayCreateInt(4, 0, "example_gdAt");
    gdPic = xsArrayCreateInt(4, 0, "example_gdPic");
    gdCost = xsArrayCreateInt(4, 0, "example_gdCost");
    gdMore = xsArrayCreateInt(4, 0, "example_gdMore");
    gdMax = xsArrayCreateInt(4, 0, "example_gdMax");
    gdA = xsArrayCreateString(4, "", "example_gdA");
    gdB = xsArrayCreateString(4, "", "example_gdB");
    gateX = xsArrayCreateFloat(4, 0.0, "example_gateX");
    gateY = xsArrayCreateFloat(4, 0.0, "example_gateY");
    xsArraySetInt(waveN, 0, 4);
    xsArraySetInt(waveN, 1, 8);
    xsArraySetInt(waveN, 2, 14);
    xsArraySetInt(tok, 0, 11);
    xsArraySetInt(tok, 1, 1007);
    xsArraySetInt(tok, 2, 873);
    xsArraySetInt(tok, 3, 879);
    xsArraySetInt(tok, 4, 882);
    xsArraySetInt(tok, 5, 1010);
    xsArraySetInt(tok, 6, 36);
    xsArraySetInt(tok, 7, 1370);
    xsArraySetInt(tok, 8, 41);
    xsArraySetInt(tok, 9, 73);
    xsArraySetInt(tok, 10, 275);
    xsArraySetInt(tok, 11, 493);
    xsArraySetInt(tok, 12, 771);
    xsArraySetInt(tok, 13, 827);
    xsArraySetInt(tok, 14, 866);
    xsArraySetInt(tok, 15, 869);
    xsArraySetInt(tok, 16, 1013);
    xsArraySetInt(tok, 17, 1234);
    xsArraySetInt(tok, 18, 1374);
    xsArraySetInt(tok, 19, 1570);
    xsArraySetInt(tok, 20, 1655);
    xsArraySetInt(tok, 21, 1701);
    xsArraySetInt(tok, 22, 1735);
    xsArraySetInt(tok, 23, 1751);
    xsArraySetInt(tok, 24, 1800);
    xsArraySetInt(tok, 25, 1817);
    xsArraySetInt(tok, 26, 361);
    xsArraySetInt(tok, 27, 894);
    xsArraySetInt(tok, 28, 1258);
    xsArraySetInt(tok, 29, 440);
    xsArraySetInt(tokC, 0, 900);
    xsArraySetInt(tokC, 1, 906);
    xsArraySetInt(tokC, 2, 912);
    xsArraySetInt(tokC, 3, 913);
    xsArraySetInt(tokC, 4, 923);
    xsArraySetInt(tokC, 5, 935);
    xsArraySetInt(tokC, 6, 936);
    xsArraySetInt(hkey, 0, 16344);
    xsArraySetInt(hkey, 1, 16157);
    xsArraySetInt(hkey, 2, 16487);
    xsArraySetInt(hkey, 3, 16464);
}
void init1() {
    xsArraySetInt(hkey, 4, 16179);
    xsArraySetInt(hkey, 5, 16149);
    xsArraySetInt(hkey, 6, 16131);
    xsArraySetInt(hkey, 7, 16161);
    xsArraySetInt(hkey, 8, 16138);
    xsArraySetInt(hkey, 9, 16176);
    xsArraySetInt(hkey, 10, 16164);
    xsArraySetInt(hkey, 11, 16182);
    xsArraySetInt(hkey, 12, 16142);
    xsArraySetInt(hkey, 13, 16445);
    xsArraySetInt(hkey, 14, 416016);
    xsArraySetInt(gdAt, 1, 1);
    xsArraySetInt(gdAt, 2, 2);
    xsArraySetInt(gdAt, 3, 5);
    xsArraySetInt(gdPic, 0, 567);
    xsArraySetInt(gdPic, 1, 93);
    xsArraySetInt(gdPic, 2, 125);
    xsArraySetInt(gdPic, 3, 75);
    xsArraySetInt(gdCost, 0, 60);
    xsArraySetInt(gdCost, 1, 60);
    xsArraySetInt(gdCost, 2, 30);
    xsArraySetInt(gdCost, 3, 50);
    xsArraySetInt(gdMore, 0, 40);
    xsArraySetInt(gdMore, 1, 40);
    xsArraySetInt(gdMore, 3, 10);
    xsArraySetInt(gdMax, 0, 5);
    xsArraySetInt(gdMax, 1, 5);
    xsArraySetInt(gdMax, 2, 99);
    xsArraySetInt(gdMax, 3, 20);
    xsArraySetString(gdA, 0, "Sharper blade: ");
    xsArraySetString(gdA, 1, "Better armor: ");
    xsArraySetString(gdA, 2, "Rest: ");
    xsArraySetString(gdA, 3, "Helper: ");
    xsArraySetString(gdB, 0, " gold. Your hero hits harder by 4.");
    xsArraySetString(gdB, 1, " gold. Your hero takes 2 less from every blow.");
    xsArraySetString(gdB, 2, " gold. Heals your hero and his helpers.");
    xsArraySetString(gdB, 3, " gold. A Man-at-Arms fights beside you.");
    xsArraySetFloat(gateX, 0, 40.5);
    xsArraySetFloat(gateX, 1, 66.5);
    xsArraySetFloat(gateX, 2, 40.5);
    xsArraySetFloat(gateX, 3, 14.5);
    xsArraySetFloat(gateY, 0, 14.5);
    xsArraySetFloat(gateY, 1, 40.5);
    xsArraySetFloat(gateY, 2, 66.5);
    xsArraySetFloat(gateY, 3, 40.5);
}
void initTables() {
    init0();
    init1();
}
```

`tok` holds 30 kinds of units that nothing on the map uses: two for each of the 15 places on the panel. `tokC` holds the classes these kinds belong to. `hkey` holds the numbers of the game's texts for the keys Q W E R, A S D F G, Z X C V B. The goods: `gdAt` place on the panel, `gdPic` the unit whose picture the button wears, `gdCost` price, `gdMore` how much it grows, `gdMax` how often it can be bought, `gdA` and `gdB` the text before and after the price. `gateX` and `gateY` are the places where enemies appear.

**Numbers.**

```c
int gNow = 0;
int gStep = 0;
int gBoot = 1;
int gT0 = 0;
int gBnN = 0;
int gSeed = 7;
int gProblems = 0;
int gLogNew = 1;
int gFastN = 0;
int gRate = 0;
int gHero = -1;
int gEN = 0;
int gWave = 0;
int gPh = 0;
int gKills = 0;
int gA = -1;
int gB = -1;
int gC = -1;
int gGold = 0;
int gHN = 0;
int gSayN = 0;
int gSayH = 0;
int gSeen = 0;
int gEcho = -1;
int gEchoT = 0;
int gEchoBad = 0;
int gEchoGo = 0;
```

`gPh` is the phase: 0 waiting for the next wave, 1 fighting, 2 won.

**Small helpers**, good for any map. `say()` puts a chat line into a queue, because several lines in the same second get lost in the game. `prob()` collects what the self-check finds. `dice()` gives the same row of numbers in every match, so that a match can be repeated.

```c
int rnd(float x = 0.0) {
    return (xsCeilToInt(x - 0.5));
}
int imin(int a = 0, int b = 0) {
    if (a < b) {
        return (a);
    }
    return (b);
}
vector at(float x = 0.0, float y = 0.0) {
    return (xsVectorSet(x, y, 0.0));
}
int dice(int n = 2) {
    if (n < 2) {
        return (0);
    }
    gSeed = ((gSeed * 3877) + 29573) % 139968;
    float r = 0.0 + gSeed;
    r = (r * n) / 139968.0;
    int k = rnd(floor(r));
    return (imin(n - 1, k));
}
float dist2(float ax = 0.0, float ay = 0.0, float bx = 0.0, float by = 0.0) {
    return (((ax - bx) * (ax - bx)) + ((ay - by) * (ay - by)));
}
bool lives(int u = -1) {
    if (u < 0) {
        return (false);
    }
    if (xsDoesUnitExist(u) == false) {
        return (false);
    }
    return (xsGetUnitHitpoints(u) > 0.0);
}
float ux(int u = -1) {
    return (xsVectorGetX(xsGetUnitPosition(u)));
}
float uy(int u = -1) {
    return (xsVectorGetY(xsGetUnitPosition(u)));
}
void say(string m = "") {
    if (gSayN >= 24) {
        gSayH = (gSayH + 1) % 24;
        gSayN = gSayN - 1;
    }
    xsArraySetString(sayT, (gSayH + gSayN) % 24, m);
    gSayN = gSayN + 1;
}
void sayTick() {
    if (gSayN < 1) {
        return;
    }
    xsChatData(xsArrayGetString(sayT, gSayH));
    gSayH = (gSayH + 1) % 24;
    gSayN = gSayN - 1;
}
void top(string m = "", int secs = 20) {
    xsDisplayInstructions(m, secs, 1, -1, 0);
}
void look(float x = 0.0, float y = 0.0) {
    xsSetViewPosition(1, at(x, y));
}
void varTo(int x = 0, int v = 0) {
    if (xsArrayGetInt(tvV, x) != v) {
        xsArraySetInt(tvV, x, v);
        xsSetTriggerVariable(x, v);
    }
}
void prob(string m = "") {
    gProblems = gProblems + 1;
    if (gProblems <= 6) {
        if (gProblems > 1) {
            xsArraySetString(gS, 1, xsArrayGetString(gS, 1) + "; ");
        }
        xsArraySetString(gS, 1, xsArrayGetString(gS, 1) + m);
    }
}
```

**The record.** Five numbers for every event go into a file in the player's profile folder, `<name of the scenario>.xsdat`: a marker, the time in thousandths of a second, a code and two values. The codes are 0 start (version), 1 start-up done (problems), 10 a wave begins (number, enemies), 11 a wave ends, 12 the hero has fallen, 13 won, 20 something was bought (which, price).

```c
void logw(int code = 0, int a = 0, int b = 0) {
    bool add = true;
    if (gLogNew == 1) {
        add = false;
    }
    if (xsCreateFile(add) == false) {
        return;
    }
    if (gLogNew == 1) {
        gLogNew = 0;
        xsWriteInt(777000777);
        xsWriteInt(xsGetWorldTime());
        xsWriteInt(0);
        xsWriteInt(10);
        xsWriteInt(0);
    }
    xsWriteInt(777000777);
    xsWriteInt(xsGetWorldTime());
    xsWriteInt(code);
    xsWriteInt(a);
    xsWriteInt(b);
    xsCloseFile();
}
```

**Taking things off the map, and orders.** A unit older than a second cannot simply be removed. It goes to the hidden corner, where a trigger takes it away. What still stands there after three seconds is killed.

```c
void killU(int u = -1) {
    xsSetUnitHitpoints(u, 0.0);
    xsArraySetInt(one, 0, u);
    xsTaskUnits(one, 8);
}
void binU(int u = -1) {
    if (u < 0) {
        return;
    }
    if (xsDoesUnitExist(u) == false) {
        return;
    }
    xsSetUnitPosition(u, at(5.5, 74.5), false);
    if (gBnN < 400) {
        xsArraySetInt(bnU, gBnN, u);
        xsArraySetInt(bnT, gBnN, gNow + 3);
        gBnN = gBnN + 1;
    }
}
void binTick() {
    int i = 0;
    int keep = 0;
    i = 0;
    while (i < gBnN) {
        if (xsDoesUnitExist(xsArrayGetInt(bnU, i))) {
            if (gNow >= xsArrayGetInt(bnT, i)) {
                killU(xsArrayGetInt(bnU, i));
            }
            else {
                xsArraySetInt(bnU, keep, xsArrayGetInt(bnU, i));
                xsArraySetInt(bnT, keep, xsArrayGetInt(bnT, i));
                keep = keep + 1;
            }
        }
        i = i + 1;
    }
    gBnN = keep;
}
void attackTo(int u = -1, float x = 0.0, float y = 0.0) {
    xsArraySetInt(one, 0, u);
    xsTaskUnits(one, 17, at(x, y), -1);
}
void orderAt(int u = -1, int target = -1) {
    xsArraySetInt(one, 0, u);
    xsTaskUnits(one, 0, xsGetUnitPosition(target), target);
}
```

**Buttons.** The game draws the panel of a building when the building is selected and when something is ordered there, at no other time. So after every change the script orders one button unit itself (`echo()`). Every place has two units that take turns, so a click always tells which content it was meant for. In `btn()` the number `sig` stands for the content: another number means that the button has changed, -1 means that the place is empty.

```c
void btnReady() {
    int b = 0;
    int id = 0;
    b = 0;
    while (b < 30) {
        id = xsArrayGetInt(tok, b);
        xsEffectAmount(0, id, 42, 0.0 + 1665, 1);
        xsEffectAmount(0, id, 43, 1.0 + (b % 15), 1);
        xsEffectAmount(0, id, 58, 0.0 + xsArrayGetInt(hkey, b % 15), 1);
        xsEffectAmount(0, id, 50, 0.0 + 10020, 1);
        xsEffectAmount(0, id, 101, 0.0, 1);
        xsEffectAmount(0, id, 96, 0.0 - 1.0, 1);
        xsEffectAmount(0, id, 97, 0.0, 1);
        xsEffectAmount(0, id, 110, 0.0, 1);
        xsEffectAmount(0, id, 103, 0.0, 1);
        xsEffectAmount(0, id, 104, 0.0, 1);
        xsEffectAmount(0, id, 105, 0.0, 1);
        xsEffectAmount(0, id, 106, 0.0, 1);
        xsEffectAmount(2, id, 0, 0.0, 1);
        b = b + 1;
    }
}
void btn(int b = 0, int sig = -1, int pic = -1, string text = "") {
    int id = 0;
    float ic = 0.0;
    if ((xsArrayGetInt(bOn, b) == 1) && (xsArrayGetInt(bSig, b) == sig)) {
        return;
    }
    if ((xsArrayGetInt(bOn, b) == 0) && (sig < 0)) {
        return;
    }
    if (xsArrayGetInt(bOn, b) == 1) {
        xsEffectAmount(2, xsArrayGetInt(tok, b + xsArrayGetInt(bBk, b)), 0, 0.0, 1);
        xsArraySetInt(bOn, b, 0);
    }
    gEchoGo = 1;
    if (sig < 0) {
        return;
    }
    xsArraySetInt(bBk, b, 15 - xsArrayGetInt(bBk, b));
    id = xsArrayGetInt(tok, b + xsArrayGetInt(bBk, b));
    ic = xsGetObjectAttribute(1, pic, 25);
    if (ic >= 0.0) {
        xsEffectAmount(0, id, 25, ic, 1);
    }
    xsSetObjectDescription(1, id, text);
    xsEffectAmount(2, id, 1, 0.0, 1);
    xsArraySetInt(bOn, b, 1);
    xsArraySetInt(bSig, b, sig);
}
void echo() {
    if ((gEcho >= 0) && (xsGetWorldTime() > gEchoT)) {
        gEcho = -1;
        gEchoBad = gEchoBad + 1;
        gEchoGo = 1;
        if (gEchoBad == 5) {
            top("<YELLOW>The buttons have changed. Click the shop again to see them.", 6);
        }
    }
    if ((gEchoGo == 0) || (gEcho >= 0) || (gEchoBad > 4)) {
        return;
    }
    if (xsArrayGetInt(bOn, 14) == 0) {
        return;
    }
    if (xsTrainObject(16, xsArrayGetInt(tok, 14 + xsArrayGetInt(bBk, 14)), 1)) {
        gEchoGo = 0;
        gEcho = xsArrayGetInt(tok, 14 + xsArrayGetInt(bBk, 14));
        gEchoT = xsGetWorldTime() + 3000;
    }
}
int clicks() {
    int c = 0;
    int m = 0;
    int b = 0;
    int a = -1;
    int u = -1;
    int id = -1;
    int hit = -1;
    int was = gSeen;
    c = 0;
    while (c < 7) {
        a = xsGetPlayerUnitIds(1, xsArrayGetInt(tokC, c), buf);
        m = 0;
        while (m < xsArrayGetSize(a)) {
            u = xsArrayGetInt(a, m);
            if (u > was) {
                id = xsGetUnitObjectId(u);
                b = 0;
                while (b < 30) {
                    if (xsArrayGetInt(tok, b) == id) {
                        if (u > gSeen) {
                            gSeen = u;
                        }
                        binU(u);
                        if (id == gEcho) {
                            gEcho = -1;
                            gEchoBad = 0;
                        }
                        else if ((xsArrayGetInt(bOn, b % 15) == 1) && (xsArrayGetInt(bBk, b % 15) == (b - (b % 15)))) {
                            hit = b % 15;
                        }
                    }
                    b = b + 1;
                }
            }
            m = m + 1;
        }
        c = c + 1;
    }
    return (hit);
}
```

**The game itself.** This is the part to replace with your own. `play()` runs once a second. An attack-move alone is not enough, so whoever has nothing to do gets a new order.

```c
void newHero() {
    gHero = xsCreateUnit(629, 1, at(40.5, 40.5), false, false, false);
    if (gHero >= 0) {
        xsSetUnitCaption(gHero, "You");
    }
}
void gold(int n = 0) {
    gGold = gGold + n;
    xsSetPlayerAttribute(1, 3, 0.0 + gGold);
}
void strong() {
    xsEffectAmount(0, 629, 9, (256.0 * 4) + 12 + (4 * xsArrayGetInt(gdN, 0)), 1);
    xsEffectAmount(0, 629, 8, (256.0 * 4) + 2 + (2 * xsArrayGetInt(gdN, 1)), 1);
}
int price(int g = 0) {
    return (xsArrayGetInt(gdCost, g) + (xsArrayGetInt(gdMore, g) * xsArrayGetInt(gdN, g)));
}
void menu() {
    int g = 0;
    int b = 0;
    bool on = false;
    g = 0;
    while (g < 4) {
        b = xsArrayGetInt(gdAt, g);
        on = (xsArrayGetInt(gdN, g) < xsArrayGetInt(gdMax, g)) && (gPh != 2);
        if (on) {
            btn(b, (price(g) * 10) + g, xsArrayGetInt(gdPic, g), xsArrayGetString(gdA, g) + price(g) + xsArrayGetString(gdB, g));
        }
        else {
            btn(b);
        }
        g = g + 1;
    }
    if (gPh == 0) {
        btn(14, 1000 + gWave, 448, "Next wave: starts at once.");
    }
    else {
        btn(14, 2000 + gWave, 448, "Wave " + gWave + " of 3. Blade " + xsArrayGetInt(gdN, 0) + ", armor " + xsArrayGetInt(gdN, 1) + ".");
    }
}
void buy(int g = 0) {
    int k = 0;
    int p = price(g);
    if ((xsArrayGetInt(gdN, g) >= xsArrayGetInt(gdMax, g)) || (gPh == 2)) {
        return;
    }
    if (gGold < p) {
        top("<RED>That costs " + p + " gold. You have " + gGold + ".", 4);
        return;
    }
    gold(0 - p);
    xsArraySetInt(gdN, g, xsArrayGetInt(gdN, g) + 1);
    strong();
    logw(20, g, p);
    if (g == 2) {
        if (lives(gHero)) {
            xsSetUnitHitpoints(gHero, 0.0 + 800);
        }
        k = 0;
        while (k < gHN) {
            if (lives(xsArrayGetInt(hpU, k))) {
                xsSetUnitHitpoints(xsArrayGetInt(hpU, k), xsGetObjectAttribute(1, 75, 0));
            }
            k = k + 1;
        }
    }
    if ((g == 3) && (gHN < 60)) {
        xsArraySetInt(hpU, gHN, xsCreateUnit(75, 1, at(40.5 + 1.5, (40.5 + (1.0 * (gHN % 7))) - 3.0), false, false, false));
        if (xsArrayGetInt(hpU, gHN) >= 0) {
            gHN = gHN + 1;
        }
    }
}
void press(int b = 0) {
    int g = 0;
    if (b == 14) {
        if (gPh == 0) {
            gT0 = gNow;
        }
        return;
    }
    g = 0;
    while (g < 4) {
        if (xsArrayGetInt(gdAt, g) == b) {
            buy(g);
        }
        g = g + 1;
    }
}
void shop() {
    int b = clicks();
    if ((b >= 0) && (gBoot == 0)) {
        press(b);
    }
    if (gBoot == 0) {
        menu();
        echo();
    }
}
void wave() {
    int k = 0;
    int g = 0;
    int q = 0;
    int u = -1;
    gEN = 0;
    g = dice(4);
    k = 0;
    while (k < xsArrayGetInt(waveN, gWave)) {
        q = (g + (k / 49)) % 4;
        u = xsCreateUnit(74, 2, at(xsArrayGetFloat(gateX, q) + (0.9 * ((k % 7) - 3)), xsArrayGetFloat(gateY, q) + (0.9 * (((k / 7) % 7) - 3))), false, false, false);
        if (u >= 0) {
            xsArraySetInt(eU, gEN, u);
            gEN = gEN + 1;
            attackTo(u, 40.5, 40.5);
        }
        k = k + 1;
    }
    gWave = gWave + 1;
    gPh = 1;
    varTo(1, gWave);
    logw(10, gWave, gEN);
    top("<YELLOW>Wave " + gWave + " of 3: " + gEN + " enemies.", 8);
}
void restart() {
    int k = 0;
    k = 0;
    while (k < gEN) {
        if (lives(xsArrayGetInt(eU, k))) {
            binU(xsArrayGetInt(eU, k));
        }
        xsArraySetInt(eU, k, -1);
        k = k + 1;
    }
    gEN = 0;
    gWave = 0;
    gKills = 0;
    gPh = 0;
    gT0 = gNow + 6;
    varTo(3, 0);
    if (lives(gHero)) {
        binU(gHero);
    }
    k = 0;
    while (k < gHN) {
        if (lives(xsArrayGetInt(hpU, k))) {
            binU(xsArrayGetInt(hpU, k));
        }
        k = k + 1;
    }
    gHN = 0;
    k = 0;
    while (k < 4) {
        xsArraySetInt(gdN, k, 0);
        k = k + 1;
    }
    gold(0 - gGold);
    strong();
    newHero();
}
void play() {
    int k = 0;
    int left = 0;
    if (gPh == 0) {
        if (gNow >= gT0) {
            wave();
        }
        return;
    }
    if (gPh == 2) {
        return;
    }
    k = 0;
    while (k < gEN) {
        if (xsArrayGetInt(eU, k) >= 0) {
            if (lives(xsArrayGetInt(eU, k))) {
                left = left + 1;
                if ((xsGetUnitTargetUnitId(xsArrayGetInt(eU, k)) < 0) && lives(gHero)) {
                    orderAt(xsArrayGetInt(eU, k), gHero);
                }
            }
            else {
                xsArraySetInt(eU, k, -1);
                gKills = gKills + 1;
                gold(10);
            }
        }
        k = k + 1;
    }
    varTo(2, left);
    varTo(3, gKills);
    if (lives(gHero) == false) {
        logw(12, gWave, gKills);
        top("<RED>You fell in wave " + gWave + ". It starts over in a moment.", 6);
        restart();
        return;
    }
    if (left > 0) {
        return;
    }
    logw(11, gWave, gKills);
    xsSetUnitHitpoints(gHero, 0.0 + 800);
    if (gWave < 3) {
        gPh = 0;
        gT0 = gNow + 25;
        top("<GREEN>Wave " + gWave + " beaten. Click the Donjon to spend your gold. The next wave comes in 25 seconds.", 25);
        return;
    }
    gPh = 2;
    logw(13, gKills, gRate);
    top("<GREEN>All waves beaten. " + gKills + " enemies fell.", 60);
}
```

**Start-up and loop.** One step a second, with a self-check that says in the first chat line what does not work on this PC.

```c
void boot() {
    if (gStep == 0) {
        xsSetTriggerVariable(19, 1);
        initTables();
        xsArraySetString(gS, 1, "");
        look(40.5, 40.5);
        btnReady();
        xsEffectAmount(0, 629, 0, 0.0 + 800, 1);
        strong();
        xsEffectAmount(0, 75, 110, 0.0, 1);
        xsEffectAmount(0, 1665, 12, 0.0, 1);
        xsEffectAmount(0, 1665, 9, 256.0 * 3, 1);
        gC = xsCreateUnit(xsArrayGetInt(tok, 0), 1, at(5.5, 74.5), false, false, false);
        gA = xsCreateUnit(74, 2, at(40.5 - 6.0, 40.5), false, false, false);
        gB = xsCreateUnit(448, 1, at(40.5, 40.5 + 6.0), false, false, false);
        gStep = 1;
        gT0 = gNow + 1;
        return;
    }
    varTo(19, 1 + gStep);
    if (gStep == 1) {
        if (gNow < gT0) {
            return;
        }
        if ((lives(gA) == false) || (lives(gB) == false)) {
            prob("creating units");
        }
        if (xsDoesUnitExist(16) == false) {
            prob("the shop has another number");
        }
        if (rnd(xsGetObjectAttribute(1, xsArrayGetInt(tok, 1), 42)) != 1665) {
            prob("buttons");
        }
        attackTo(gB, 40.5 + 8.0, 40.5 + 6.0);
        xsSetUnitOwner(gA, 1, false);
        if (lives(11) == false) {
            prob("the scout has another number");
        }
        gStep = 2;
        gT0 = gNow + 3;
        return;
    }
    if (gNow < gT0) {
        return;
    }
    if (ux(gB) < (40.5 + 1.0)) {
        prob("walking orders");
    }
    if (xsGetUnitOwner(gA) != 1) {
        prob("changing owner");
    }
    binU(gA);
    binU(gB);
    gSeen = gB;
    if (gC > gSeen) {
        gSeen = gC;
    }
    gBoot = 0;
    varTo(19, 99);
    logw(1, gProblems, gRate);
    if (gProblems == 0) {
        say("Example v0.1.0 is ready. Script rate " + gRate + ".");
    }
    else {
        say("<RED>Example self-check: " + gProblems + " problems. Please screenshot. " + xsArrayGetString(gS, 1));
    }
    newHero();
    gT0 = gNow + 5;
    top("Fight off 3 waves. Every enemy brings gold for the shop, the Donjon beside your hero.", 10);
}
void tick() {
    gNow = xsGetGameTime();
    gRate = gFastN;
    gFastN = 0;
    sayTick();
    if (gBoot == 1) {
        boot();
        return;
    }
    binTick();
    play();
}
rule fastRule
    active
    highFrequency
{
    gFastN = gFastN + 1;
    if ((gBoot == 0) && ((gFastN % 6) == 0)) {
        shop();
    }
}
```

## 3. The program that writes the map

It needs Python and the package AoE2ScenarioParser (https://pypi.org/project/AoE2ScenarioParser/ says how to get it). Save it as `build_map.py` beside `script.xs` in the folder of the mod.

```python
import math
import random

from AoE2ScenarioParser.datasets.object_support import Civilization, StartingAge
from AoE2ScenarioParser.datasets.players import ColorId
from AoE2ScenarioParser.datasets.terrains import TerrainId
from AoE2ScenarioParser.datasets.trigger_lists import Comparison, PanelLocation, VictoryCondition
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

NAME, VERSION = 'Example', 'v0.1.0'
MAP = 80  # tiles, one side. Tiny is 120
CAMP, CAMP_RADIUS = (40, 40), 14.0  # open ground around the middle
GATES = [(40, 14), (66, 40), (40, 66), (14, 40)]  # the enemies start here, a path leads to the camp
BIN = (5, 74)  # the hidden corner
SHOP_AT = (44, 36)
RUNNER, TC1, TC2, SW1, SW2, SHOP = 11, 12, 13, 14, 15, 16  # units with fixed numbers, the script knows them
TOWNS = {TC1: (1, 109, 70, 8), TC2: (2, 109, 72, 72), SW1: (1, 49, 60, 8), SW2: (2, 49, 62, 72)}  # player, unit, place
VARIABLES = {1: 'Wave', 2: 'Enemies left', 3: 'Fallen', 19: 'Startup'}
# what the Donjon could train or research by itself
NO_UNITS = [35, 93, 279, 280, 542, 550, 588, 1105, 1263, 1709, 1744, 1746, 1904, 1907, 1923, 1942, 1962, 1980, 2431, 2444]
NO_UNITS += [358, 359, 1658, 1659, 1660, 1661, 1786, 1787, 1788]
NO_TECHS = [96, 239, 255, 257, 320, 787, 838, 980, 197, 429, 753, 22]


def clear(x, y):
    """how many tiles away the next open ground is; 0 or less is open ground"""
    d = [math.hypot(x - CAMP[0] - 0.5, y - CAMP[1] - 0.5) - CAMP_RADIUS, math.hypot(x - BIN[0] - 0.5, y - BIN[1] - 0.5) - 4.5]
    d += [math.hypot(x - a, y - b) - 3.6 for _, _, a, b in TOWNS.values()]
    for gx, gy in GATES:
        d.append(math.hypot(x - gx - 0.5, y - gy - 0.5) - 4.5)
        dx, dy = CAMP[0] - gx, CAMP[1] - gy
        t = max(0, min(1, ((x - 0.5 - gx) * dx + (y - 0.5 - gy) * dy) / (dx * dx + dy * dy)))
        d.append(math.hypot(x - 0.5 - gx - t * dx, y - 0.5 - gy - t * dy) - 2.5)  # a path five tiles wide
    return min(d)


R = random.Random(5)
s = AoE2DEScenario.from_default()
land, units, triggers, players = s.map_manager, s.unit_manager, s.trigger_manager, s.player_manager

# ground and woods. Flat on purpose: hills of an odd shape freeze the game
land.map_size = MAP
for x in range(MAP):
    for y in range(MAP):
        tile = land.get_tile(x, y)
        tile.elevation = 0
        grass = [TerrainId.GRASS_1, TerrainId.GRASS_2, TerrainId.GRASS_2]
        tile.terrain_id = int(R.choice(grass) if clear(x + 0.5, y + 0.5) <= 0 else TerrainId.FOREST_OAK)
numbers = iter(range(3000, 100000))


def add(player, unit, x, y, number=None):
    units.add_unit(player, unit, x, y, reference_id=number or next(numbers))


add(1, 448, 62, 4, RUNNER)
for number, (player, unit, x, y) in TOWNS.items():
    add(player, unit, x, y, number)
add(1, 1665, SHOP_AT[0] + 0.5, SHOP_AT[1] + 0.5, SHOP)  # a Donjon
for player in (1, 2):
    for dx, dy in ((0, 0), (-12, 0), (12, 0), (0, -12), (0, 12)):
        add(player, 1775, CAMP[0] + dx + 0.5, CAMP[1] + dy + 0.5)  # these show the map
trees = 0
for x in range(1, MAP - 1):
    for y in range(1, MAP - 1):
        if clear(x + 0.5, y + 0.5) > 0:
            add(0, R.choice([411, 349, 350]), x + 0.5, y + 0.5)
            trees += 1

# players
players.active_players = 2
for i, (name, color) in enumerate([('You', ColorId.BLUE), ('Enemies', ColorId.RED)], 1):
    p = players.players[i]
    p.civilization = Civilization.BYZANTINES
    p.lock_civ = True
    p.starting_age = StartingAge.DARK_AGE  # whoever starts later has the improvements of all ages before
    p.color = color
    p.tribe_name = name
    p.food = p.wood = p.gold = p.stone = 0
    p.population_cap = 500
    p.human = i == 1
    p.disabled_units = NO_UNITS
    p.disabled_techs = NO_TECHS
    p.initial_player_view_x = p.initial_camera_x = CAMP[0]
    p.initial_player_view_y = p.initial_camera_y = CAMP[1]
players.players[2].set_none_ai()
players.players[2].lock_personality = True
s.option_manager.victory_condition = VictoryCondition.CUSTOM
s.option_manager.lock_teams = True

# the script and the triggers
for number, name in VARIABLES.items():
    triggers.add_variable(name, number)
s.xs_manager.initialise_xs_trigger(insert_index=0)
s.xs_manager.xs_trigger.effects[0].message = open('script.xs', encoding='utf-8').read()
t = triggers.add_trigger('Tick', looping=True, enabled=True)
t.new_effect.script_call(message='tick();')
for player in (0, 1, 2):
    t = triggers.add_trigger(f'Bin {player}', looping=True, enabled=True)
    t.new_effect.remove_object(source_player=player, area_x1=BIN[0] - 3, area_y1=BIN[1] - 3, area_x2=BIN[0] + 3, area_y2=BIN[1] + 3)


def alarm(name, seconds, conditions, text):
    """says on the screen that something is wrong with the script"""
    t = triggers.add_trigger(name)
    t.new_condition.timer(timer=seconds)
    for comparison, quantity in conditions:
        t.new_condition.variable_value(quantity=quantity, variable=19, comparison=comparison)
    t.new_effect.display_instructions(
        object_list_unit_id=448,
        source_player=1,
        display_time=600,
        instruction_panel_position=PanelLocation.BOTTOM,
        message=f'{NAME.upper()} {VERSION}: {text} Please screenshot this screen, including any error text.',
    )


alarm('Script did not load', 8, [(Comparison.EQUAL, 0)], 'the script did not load.')
alarm('Script stopped', 30, [(Comparison.LARGER, 0), (Comparison.LESS, 99)], 'start-up stopped at step <Startup>.')
t = triggers.add_trigger('Protect')
t.new_effect.disable_object_deletion(selected_object_ids=[RUNNER, TC1, SW1, SHOP], source_player=1)
t.new_effect.change_object_name(selected_object_ids=[SHOP], source_player=1, message='Shop')
for number, player in ((TC1, 1), (TC2, 2), (SW1, 1), (SW2, 2), (SHOP, 1)):
    t.new_effect.disable_unit_attackable(selected_object_ids=[number], source_player=player)
    t.new_effect.disable_unit_targeting(selected_object_ids=[number], source_player=player)
t = triggers.add_trigger(
    'Status',
    display_on_screen=True,
    display_as_objective=True,
    mute_objectives=True,
    description_order=99,
    short_description='Wave <Wave>\nEnemies left <Enemies left>\nFallen <Fallen>',
    description='Fight off all waves.',
)
t.new_condition.player_defeated(source_player=0)
s.message_manager.instructions = (
    f'{NAME.upper()} {VERSION}\n\nFight off 3 waves with your hero. Every enemy brings 10 gold. Click the Donjon to spend it.'
)
units.reference_id_generator = iter(range(next(numbers), 10**6))  # what triggers and scripts make needs numbers above everything on the map
s.write_to_file(NAME + '.aoe2scenario')
print(NAME, VERSION, trees, 'trees', len(triggers.triggers), 'triggers')
```

The result is `Example.aoe2scenario` with about 4794 trees and 9 triggers. It belongs into `resources/_common/scenario` of the mod folder, see testing-and-publishing.md.

What is easy to get wrong here:

- Player 2 has no AI and a locked personality. Without the lock the Skirmish screen puts a computer player there, who walks off with the units.
- Both players own a Town Center and a Siege Workshop in the woods. Without them they are defeated in the first second.
- The map is flat. Hills of a shape that the editor never makes freeze the game. ref/shapes.json holds the ones that are safe.
- Units that must not be trained in the shop are listed under `disabled_units`. Never list a button unit there, it would not come back.
- The last line before writing sets the number from which new units count. It has to lie above everything on the map.

## 4. Checks

The package brings a checker for scripts, xs-check. This program runs it and reads the finished map back. Save it as `check_map.py` in the same folder.

```python
import os
import re
import subprocess

import AoE2ScenarioParser
from AoE2ScenarioParser.scenarios.aoe2_de_scenario import AoE2DEScenario

checker = os.path.join(os.path.dirname(AoE2ScenarioParser.__file__), 'dependencies', 'xs-check', 'xs-check' + ('.exe' if os.name == 'nt' else ''))
if os.name != 'nt':
    os.chmod(checker, 0o755)
said = subprocess.run([checker, 'script.xs'], capture_output=True, text=True, encoding='utf-8').stdout
said = re.sub(r'\x1b\[[0-9;]*m', '', said)
problems = [] if 'Finished analysing' in said else ['the checker did not run']
problems += re.findall(r'\[\d+\] Error: .*', said)

script = open('script.xs', encoding='utf-8').read()
texts = re.findall(r'"([^"]*)"', script)
problems += [f'longer than 250 letters: {t[:60]}' for t in texts if len(t) > 250]
problems += [f'percent sign in a text: {t[:60]}' for t in texts if '%' in t]

s = AoE2DEScenario.from_file('Example.aoe2scenario')
everything = [(player, u) for player in range(9) for u in s.unit_manager.units[player]]
if len({u.reference_id for _, u in everything}) != len(everything):
    problems.append('two units have the same number')
for number, player, unit in ((11, 1, 448), (12, 1, 109), (13, 2, 109), (14, 1, 49), (15, 2, 49), (16, 1, 1665)):
    if not [1 for p, u in everything if (u.reference_id, p, u.unit_const) == (number, player, unit)]:
        problems.append(f'unit {number} is not there')
if any(tile.elevation for tile in s.map_manager.terrain):
    problems.append('hills: allow only the shapes in ref/shapes.json')
if s.trigger_manager.triggers[0].effects[0].message.strip() != script.strip():
    problems.append('the map holds another script')
print('all checks passed' if not problems else 'PROBLEMS\n' + '\n'.join(problems))
```

The checker may warn. A warning about SwappedParams or about turning a decimal into a whole number (NumDownCast) is harmless here, an error is not: the game then loads nothing at all.

A check finds mistakes in the script, not in the game. What nobody has seen in a match yet belongs into a trigger of its own, so that an error there cannot stop the rest.

## 5. Making it into something else

- **Other waves, prices, texts:** the lines of the tables. A longer table needs a larger size where it is created, and the loops that run over it (`g < 4` for the goods, `gWave < 3` for the waves) need the new number.
- **Another map:** CAMP, GATES and `clear()` in build_map.py. Keep the hidden corner out of reach on foot.
- **A second page in the shop:** a number for the page, one button that changes it, and another `sig` for every button.
- **Levels, powers, places to hold, a cart, computer players, auras and poison:** script-parts.md.
- **Texts:** keep the rules in Objectives and Hints, what to do now in the panel at the top.

After every change: check, build, check again, raise the version. The version stands in the first chat line, so the person can see which build is running.
