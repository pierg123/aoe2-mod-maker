// NAME_OF_THE_MAP: rules that the map brings along. The map names this file with #includeXS, the game sends it to everybody in a lobby.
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
