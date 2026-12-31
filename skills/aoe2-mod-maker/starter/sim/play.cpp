// Plays the starter mod in the stand-in game. ./play [seed] [weak|wild]
// weak: the hero never has more than 60 health and buys nothing, so he falls and the waves start over. wild: somebody who clicks everything in the shop at random, all the time
#include "game.hpp"
#include "game.inc"
#include "map.inc"
int main(int argc, char **argv) {
    int seed = argc > 1 ? atoi(argv[1]) : 1;
    string how = argc > 2 ? argv[2] : "";
    bool weak = how == "weak", wild = how == "wild";
    rng.seed(seed);
    gSeed = 7 + seed;
    HIT[629] = 12;
    HP0[1665] = 2000;
    STILL.insert(1665);
    SPEED0[75] = .9;
    HP0[75] = 45;
    HIT[75] = 6;
    EFFECTS = FXPROPS;
    begin_world(UNITS, MAPSIZE, BINAT[0], BINAT[1], fastRule);
    for (int i = 0; i < 12; i++) second();
    if (gBoot) err("the start-up never ends");
    if (!said("is ready")) err("the self-check found a problem");
    int all = 0;
    for (int k : AR[waveN].i) all += k;
    int most = 400 + 25 * all; // seconds; one hero needs about nine for each enemy
    int n = 0, fell = 0, paid = 0;
    openPanel(N::SHOP);
    if (SHOWN.empty()) err("the shop has no buttons");
    for (; n < most && gPh != 2; n++) {
        int h = gHero, g = gGold;
        second([&] {
            if (wild)
                for (int k = 0; k < 4; k++) click(rng() % 15);
            else if (!weak && gPh == 0) {
                static const int WANT[] = {1, 0, 3, 2}; // goods by their place in GOODS: armor, blade, helper, rest
                bool any = false;
                for (int g : WANT)
                    if (gGold >= price(g) && click(AR[gdAt].i[g])) {
                        any = true;
                        break;
                    }
                if (!any && n % 9 == 0) click(N::LAST);
            } // buys while there is money, then calls the next wave
            if (!W.count(gHero)) return;
            if (weak) W[gHero].hp = min(W[gHero].hp, 60.0);
            if (W[gHero].tgt < 0 && W[gHero].act < 0)
                for (auto &w : W)
                    if (w.second.own == 2 && w.second.obj == 74 && w.second.hp > 0) {
                        order(gHero, 0, w.second.x, w.second.y, w.first);
                        break;
                    }
        });
        if (gHero != h) fell++;
        if (gGold < 0) err("gold below zero");
        if (gGold != (int)xsPlayerAttribute(1, 3)) err("the resource bar shows another sum than the script counts");
        if (gGold < g && gHero == h) paid++;
    }
    if (!weak && gPh != 2) {
        if (fell)
            printf("not won in this time: too hard for this simple player\n");
        else
            err("the waves never end");
    }
    if (weak && !fell) err("the hero never falls");
    if (!weak && !paid) err("nothing could be bought");
    for (int i = 0; i < 8; i++) second();
    for (auto &w : W)
        if (count(EFFECTS.begin(), EFFECTS.end(), w.second.obj)) {
            err("an effect is still on the map");
            break;
        }
    int left = 0;
    for (auto &w : W)
        if (count(AR[tok].i.begin(), AR[tok].i.end(), w.second.obj)) left++;
    if (left > 1) err(to_string(left) + " button units are still on the map");
    left = 0;
    for (auto &w : W)
        if (w.second.own == 2 && w.second.obj == 74 && w.second.hp > 0) left++;
    if (gPh == 2 && left) err(to_string(left) + " enemies are still there after the last wave");
    printf("%d seconds, fell %d times, %d enemies beaten, %d clicks, bought %d, last words: %s\n", n, fell, gKills, CLICKS, paid,
           SAID.back().c_str());
    return finish();
}
