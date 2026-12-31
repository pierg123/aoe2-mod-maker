// A stand-in for the game: enough of Age of Empires II to run the real script of a mod without the game. It moves units, lets them fight, blocks them with trees, and complains about
// everything that is known to go wrong in the real game (CHECK lines; ERR counts them). It is a sieve for mistakes, not a balance tool: speeds, health and damage are rough. For real combat numbers take tools/battle.py.
// Used by play.cpp:  #include "game.hpp", "game.inc" (the script, made by conv.py) and "map.inc" (the units of the scenario, made by mkmap.py).
// Switches (environment): VERB=1 prints every message. TURNS=36 fewer script turns a second (72 is normal). FEW=60 no more than so many units can be made. NOMOVE=1 the plain walking order does nothing.
// NOTGT=1 the game does not tell whom a villager works on. NOTREE=1 the script cannot remove trees. JAM=1 every fifth unit gets stuck between trees. LOG=file writes the record of the match, for readlog.py
#pragma once
#include <bits/stdc++.h>
using namespace std;
struct Str {
    string s;
    Str() {}
    Str(const char *c) : s(c) {}
    Str(const string &c) : s(c) {}
};
static string F_(double v) {
    char b[40];
    snprintf(b, 40, "%.6f", v);
    return b;
}
static Str operator+(const Str &a, const Str &b) { return Str(a.s + b.s); }
static Str operator+(const Str &a, int b) { return Str(a.s + to_string(b)); }
static Str operator+(const Str &a, double b) { return Str(a.s + F_(b)); }
#define S(x) Str(x)
struct vec {
    double x, y, z;
    vec(double a, double b, double c) : x(a), y(b), z(c) {}
};
static bool env(const char *n) {
    const char *e = getenv(n);
    return e && atoi(e) != 0;
}
static int envi(const char *n, int d) {
    const char *e = getenv(n);
    return e ? atoi(e) : d;
}
static const bool NOTGT = env("NOTGT"), NOMOVE = env("NOMOVE"), JAM = env("JAM"), NOTREE = env("NOTREE"), VERB = env("VERB");
static const int FEW = envi("FEW", 99999), TURNS = envi("TURNS", 72);
static int ERR = 0, GT = 0, SUB = 0, MAXU = 0;
static long CALLS = 0, CMAX = 0;
static mt19937 rng(1); // GT is the game time in seconds
static void err(const string &m) {
    static map<string, int> n;
    if (n[m.substr(0, 40)]++ < 3) printf("CHECK [%d] %s\n", GT, m.c_str());
    ERR++;
}
// ===== the world
struct U {
    int obj, own;
    double x, y, hp;
    int stance = 0, born = 0;
    bool sel = true, atk = true, targ = true;
    int act = -1;
    double gx = 0, gy = 0;
    int tgt = -1, ord = -1;
    double rl = 0;
    int gone = 0;
    bool named = false;
    string cap;
};
static map<int, U> W;
static int NID = 20000;
static map<tuple<int, int, int>, double> AT;
static map<int, int> TV;
static double RS[9][600];
static int MAPN = 120, PLAYERS = 2;
static set<int> TREES = {411, 349, 350, 351, 348, 1248, 2028, 1144, 1052, 413, 414},
                STILL = {109, 71, 141, 142, 49, 150, 66, 59, 102, 1774, 1775, 600, 601, 602, 603, 604},
                PEACEFUL = {83, 293, 204}; // add the numbers your mod uses
static map<int, double> SPEED0 = {{448, 1.55}, {38, 1.35}, {40, 1.35}, {629, 1.35}, {546, 1.5}, {204, 1.0}, {751, 1.1}},
                        HP0 = {{74, 40}, {38, 100}, {40, 110}, {77, 60}, {546, 60}, {109, 2400}, {142, 2400}, {49, 1500}}, REACH = {{4, 4}, {24, 5}},
                        HIT = {{74, 2}};
static double attr(int p, int o, int a, double d) {
    auto it = AT.find({p, o, a});
    return it == AT.end() ? d : it->second;
}
static double look0(const map<int, double> &m, int o, double d) {
    auto it = m.find(o);
    return it == m.end() ? d : it->second;
}
static vector<int>
    EFFECTS; // props with a picture of your own: k-th kind, cleared through the trigger variables 20 + 2k (owner 2) and 21 + 2k (owner 1)
static bool still(int o) { return STILL.count(o) || TREES.count(o) || count(EFFECTS.begin(), EFFECTS.end(), o); }
static double radius(const U &u) { return attr(u.own, u.obj, 3, SPEED0.count(u.obj) && u.obj != 751 ? .35 : .2); }
static bool wall[512][512];
static map<pair<int, int>, vector<int>> WAYS;
static void walls() {
    memset(wall, 0, sizeof wall);
    for (auto &w : W)
        if (TREES.count(w.second.obj)) wall[(int)w.second.x][(int)w.second.y] = true;
    WAYS.clear();
}
static vector<int> &way(int gx, int gy) { // steps to a tile from everywhere, breadth first
    auto k = make_pair(gx, gy);
    auto it = WAYS.find(k);
    if (it != WAYS.end()) return it->second;
    vector<int> d(MAPN * MAPN, -1);
    deque<int> q;
    d[gx * MAPN + gy] = 0;
    q.push_back(gx * MAPN + gy);
    static const int D[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
    while (!q.empty()) {
        int c = q.front();
        q.pop_front();
        for (auto &e : D) {
            int x = c / MAPN + e[0], y = c % MAPN + e[1];
            if (x < 1 || y < 1 || x >= MAPN - 1 || y >= MAPN - 1 || d[x * MAPN + y] >= 0 || wall[x][y]) continue;
            d[x * MAPN + y] = d[c] + 1;
            q.push_back(x * MAPN + y);
        }
    }
    return WAYS[k] = d;
}
static bool straight(double x, double y, double a, double b) {
    double d = hypot(a - x, b - y);
    int n = (int)(d * 3) + 1;
    for (int i = 1; i <= n; i++)
        if (wall[(int)(x + (a - x) * i / n)][(int)(y + (b - y) * i / n)]) return false;
    return true;
}
// ===== the functions of the script language
struct Arr {
    int t;
    vector<int> i;
    vector<double> f;
    vector<Str> s;
    string n;
};
static vector<Arr> AR;
static set<string> AN;
static int mk(int t, string n) {
    Arr a;
    a.t = t;
    a.n = n;
    if (!AN.insert(n).second) err("two arrays are called " + n);
    AR.push_back(a);
    return AR.size() - 1;
}
int xsArrayCreateInt(int n, int d, Str m) {
    int a = mk(0, m.s);
    AR[a].i.assign(n, d);
    return a;
}
int xsArrayCreateFloat(int n, double d, Str m) {
    int a = mk(1, m.s);
    AR[a].f.assign(n, d);
    return a;
}
int xsArrayCreateString(int n, Str d, Str m) {
    int a = mk(2, m.s);
    AR[a].s.assign(n, d);
    return a;
}
template <class T> static bool chk(vector<T> &v, int a, int i, int t) {
    CALLS++;
    if (AR[a].t != t) {
        err("wrong array type " + AR[a].n);
        return false;
    }
    if (i < 0 || i >= (int)v.size()) {
        err("out of range " + AR[a].n + "[" + to_string(i) + "], size " + to_string(v.size()));
        return false;
    }
    return true;
}
static bool real(int a) {
    if (a >= 0 && a < (int)AR.size()) return true;
    err("an array is used before it is made");
    return false;
}
int xsArrayGetSize(int a) { return real(a) ? AR[a].t == 0 ? AR[a].i.size() : AR[a].t == 1 ? AR[a].f.size() : AR[a].s.size() : 0; }
int xsArrayGetInt(int a, int i) { return real(a) && chk(AR[a].i, a, i, 0) ? AR[a].i[i] : -1; }
double xsArrayGetFloat(int a, int i) { return real(a) && chk(AR[a].f, a, i, 1) ? AR[a].f[i] : -1; }
Str xsArrayGetString(int a, int i) { return real(a) && chk(AR[a].s, a, i, 2) ? AR[a].s[i] : Str(""); }
bool xsArraySetInt(int a, int i, int v) {
    if (!real(a) || !chk(AR[a].i, a, i, 0)) return false;
    AR[a].i[i] = v;
    return true;
}
bool xsArraySetFloat(int a, int i, double v) {
    if (!real(a) || !chk(AR[a].f, a, i, 1)) return false;
    if (!(v == v)) err("not a number into " + AR[a].n);
    AR[a].f[i] = v;
    return true;
}
bool xsArraySetString(int a, int i, Str v) {
    if (!real(a) || !chk(AR[a].s, a, i, 2)) return false;
    AR[a].s[i] = v;
    return true;
}
int xsCeilToInt(double v) { return (int)ceil(v); }
vec xsVectorSet(double x, double y, double z) { return {x, y, z}; }
double xsVectorGetX(vec v) { return v.x; }
double xsVectorGetY(vec v) { return v.y; }
static void lim(const string &t, int most, const char *what) {
    if (t.find('%') != string::npos) err("percent sign: " + t);
    if ((int)t.size() > most) err(string(what) + " of " + to_string(t.size()) + " letters: " + t.substr(0, 80));
}
static void tag1(const string &t) {
    static const char *T[] = {"BLUE", "RED", "GREEN", "YELLOW", "AQUA", "PURPLE", "GREY", "ORANGE", "WHITE"};
    for (size_t i = t.find('<'); i != string::npos; i = t.find('<', i + 1)) {
        bool ok = false;
        for (const char *c : T)
            if (i == 0 && t.compare(1, strlen(c) + 1, string(c) + ">") == 0) ok = true;
        if (!ok) err("color tag in the middle, or unknown: " + t.substr(0, 90));
    }
}
static vector<string> SAID;
static int CHATT = -1, CHATN = 0;
static bool said(const string &p) {
    for (auto &s : SAID)
        if (s.find(p) != string::npos) return true;
    return false;
}
void xsChatData(Str m) {
    tag1(m.s);
    lim(m.s, 250, "chat line");
    if (!m.s.empty() && (m.s[0] == '0' || m.s[0] == '1')) err("a chat line must not begin with 0 or 1: " + m.s);
    if (CHATT != GT) {
        CHATT = GT;
        CHATN = 0;
    }
    if (++CHATN == 2) err("two chat lines in one second, the game loses some of them: send them through say()");
    SAID.push_back(m.s);
    if (VERB) printf("   [%d] %s\n", GT, m.s.c_str());
}
bool xsDisplayInstructions(Str m, int, int p, int, int pos) {
    tag1(m.s);
    lim(m.s, 330, "panel");
    if (m.s.empty()) err("empty panel");
    if (p < 1 || p > PLAYERS) err("panel for player " + to_string(p));
    SAID.push_back(m.s);
    if (VERB) printf("   [%d] <<%s>>%s\n", GT, m.s.c_str(), pos == 2 ? " (bottom)" : "");
    return true;
}
bool xsClearInstructions(int, int) { return true; }
bool xsDisplayTimer(int id, Str m, int t, int, bool, int) {
    if (t <= 0) err("timer without time");
    if (id < 0 || id > 9) err("timer number " + to_string(id));
    tag1(m.s);
    lim(m.s, 100, "timer line");
    return true;
}
bool xsClearTimer(int, int) { return true; }
bool xsSetPlayerName(int p, Str s) { // a row of the score box, a way to keep text on the screen
    lim(s.s, 105, "name of a player");
    if (p < 0 || p > 8) err("name for player " + to_string(p));
    return true;
}
#define G_(u, d)                                                                                                                                     \
    CALLS++;                                                                                                                                         \
    auto it = W.find(u);                                                                                                                             \
    if (it == W.end()) return d;
int xsCreateUnit(int o, int p, vec v, bool, bool, bool) {
    int n = 0;
    for (auto &w : W)
        if (!still(w.second.obj)) n++;
    if (n >= FEW) return -1;
    if (v.x < 0 || v.y < 0 || v.x > MAPN || v.y > MAPN) {
        err("created off the map: " + to_string(o));
        return -1;
    }
    if (p < 0 || p > PLAYERS) err("created for player " + to_string(p));
    if (wall[(int)v.x][(int)v.y]) err("created inside a tree: " + to_string(o));
    U u{o, p, v.x, v.y, attr(p, o, 0, look0(HP0, o, 45))};
    u.born = GT;
    W[++NID] = u;
    return NID;
}
bool xsRemoveUnit(int u) {
    G_(u, false) if (it->second.own == 0) {
        if (NOTREE) return false;
        W.erase(it);
        return true;
    }
    if (it->second.born < GT) return true;
    W.erase(it);
    return true;
} // the real game does not remove a unit that is older than a second
bool xsDoesUnitExist(int u) {
    CALLS++;
    return W.count(u) > 0;
}
double xsGetUnitHitpoints(int u) { G_(u, -1.0) return it->second.hp; }
bool xsSetUnitHitpoints(int u, double h) {
    G_(u, false) it->second.hp = h;
    return true;
}
vec xsGetUnitPosition(int u) {
    vec q = {-1, -1, -1};
    G_(u, q) return {it->second.x, it->second.y, 0};
}
bool xsSetUnitPosition(int u, vec v, bool) {
    G_(u, false) if (it->second.own == 0 && NOTREE) return false;
    if (v.x < 0 || v.y < 0 || v.x > MAPN || v.y > MAPN) {
        err("moved off the map");
        return false;
    }
    it->second.x = v.x;
    it->second.y = v.y;
    return true;
}
int xsGetUnitOwner(int u) { G_(u, -1) return it->second.own; }
bool xsSetUnitOwner(int u, int p, bool) {
    G_(u, false) it->second.own = p;
    it->second.tgt = -1;
    return true;
}
int xsGetUnitTargetUnitId(int u) {
    G_(u, -1) const U &a = it->second;
    if (PEACEFUL.count(a.obj) && NOTGT) return -1;
    return a.tgt >= 0 && W.count(a.tgt) ? a.tgt : -1;
}
double xsGetUnitProperty(int u, int) { G_(u, -1.0) return 1; }
bool xsSetUnitProperty(int u, int p, double v) {
    G_(u, false) if (p == 11) it->second.stance = (int)v;
    else if (p == 10) it->second.sel = v > .5;
    else if (p == 9) it->second.atk = v > .5;
    else if (p == 8) it->second.targ = v > .5;
    else err("property " + to_string(p) + " is not known here");
    return true;
}
bool xsSetUnitName(int u, Str s) {
    lim(s.s, 60, "name");
    G_(u, false) it->second.named = true; // in the game it now keeps its values for good, see xsEffectAmount
    return true;
}
bool xsSetUnitCaption(int u, Str s) {
    lim(s.s, 20, "caption");
    G_(u, false) it->second.cap = s.s;
    return true;
}
bool xsStopUnit(int u) {
    G_(u, false) it->second.act = -1;
    it->second.tgt = it->second.ord = -1;
    return true;
}
bool xsFlashUnit(int u, int) {
    if (!W.count(u)) err("flash of a missing unit");
    return true;
}
bool xsTaskUnits(int a, int act) {
    for (int u : AR[a].i) {
        auto it = W.find(u);
        if (it == W.end()) continue;
        if (act == 8)
            it->second.hp = 0;
        else
            err("order " + to_string(act) + " without a place");
    }
    return true;
}
bool xsTaskUnits(int a, int act, vec v, int t) {
    for (int u : AR[a].i) {
        auto it = W.find(u);
        if (it == W.end()) {
            err("order for a missing unit");
            continue;
        }
        if (act != 0 && act != 1 && act != 17) err("order type " + to_string(act) + " is not known here");
        if (act == 1 && NOMOVE) continue;
        U &q = it->second;
        if (v.x < -.5) err("order to nowhere");
        q.act = act;
        q.gx = min(MAPN - 1.01, max(1.0, v.x));
        q.gy = min(MAPN - 1.01, max(1.0, v.y));
        q.ord = q.tgt = t;
        if (t >= 0 && !W.count(t)) err("order at a missing target");
    }
    return true;
}
// buttons: units that the script or the person orders in a building. The game draws the panel of a building only when somebody selects it or orders something there, so SHOWN is what the person really sees
static set<pair<int, int>> EN;
static map<int, int> SHOWN;
static int PANEL = -1, LATE = 0, CLICKS = 0;
struct Due {
    int p, o, b, t;
};
static vector<Due> DUE;
static map<int, int> CLASSES = {
    {11, 936},   {1007, 936}, {873, 936},  {879, 906},  {882, 906},  {1010, 936}, {36, 913},   {1370, 912}, {41, 906},   {73, 900},
    {275, 912},  {493, 900},  {771, 923},  {827, 936},  {866, 900},  {869, 912},  {1013, 906}, {1234, 912}, {1374, 906}, {1570, 912},
    {1655, 912}, {1701, 906}, {1735, 906}, {1751, 912}, {1800, 900}, {1817, 912}, {361, 906},  {894, 906},  {1258, 913}, {440, 935},
    {74, 906},   {75, 906},   {93, 906},   {4, 900},    {38, 912},   {448, 947}}; // class of a unit in the game's data plus 900. Add those your script asks for
static map<int, int> buttons() {
    map<int, int> m;
    int own = W.count(PANEL) ? W[PANEL].own : 0, obj = W.count(PANEL) ? W[PANEL].obj : -1;
    for (auto &e : EN)
        if (e.first == own && (int)attr(own, e.second, 42, -1) == obj) {
            int k = (int)attr(own, e.second, 43, 0) - 1;
            if (m.count(k)) err("two buttons share place " + to_string(k));
            m[k] = e.second;
        }
    return m;
}
static void openPanel(int b) {
    PANEL = b;
    SHOWN = buttons();
    LATE = 0;
} // the person selects a building
static bool click(int place) {
    auto it = SHOWN.find(place);
    if (it == SHOWN.end() || !W.count(PANEL)) return false;
    CLICKS++;
    int p = W[PANEL].own;
    if (!EN.count({p, it->second})) return false;
    DUE.push_back({p, it->second, PANEL, GT * 1000 + SUB + 60});
    SHOWN = buttons();
    return true;
} // a click on a button as it was drawn. One that the script has switched off since then does nothing
bool xsTrainObject(int b, int o, int n) {
    auto it = W.find(b);
    if (it == W.end()) {
        err("an order in a missing building");
        return false;
    }
    int p = it->second.own;
    if (!EN.count({p, o})) {
        err("the script orders a button that is switched off: " + to_string(o));
        return false;
    }
    for (int k = 0; k < n; k++) DUE.push_back({p, o, b, GT * 1000 + SUB + 60});
    if (b == PANEL) SHOWN = buttons();
    return true;
}
static void arrivals() {
    for (size_t k = 0; k < DUE.size();)
        if (DUE[k].t <= GT * 1000 + SUB) {
            Due d = DUE[k];
            DUE.erase(DUE.begin() + k);
            if (!W.count(d.b)) continue;
            U u{d.o, d.p, W[d.b].x + 2.5, W[d.b].y + 2.5, 45};
            u.born = GT;
            W[++NID] = u;
        } else
            k++;
}
static void lateness() {
    if (PANEL < 0) return;
    LATE = buttons() == SHOWN ? 0 : LATE + 1;
    if (LATE == 4)
        err("for four seconds the person has seen buttons that are no longer true: the script has to order something there after every change");
}
int xsGetPlayerUnitIds(int p, int c, int a) {
    if (c < 900) {
        err("xsGetPlayerUnitIds wants a class (900 and more), not one kind of unit: " + to_string(c));
        return a;
    }
    if (!real(a)) return a;
    AR[a].i.clear();
    for (auto &w : W)
        if (w.second.own == p && w.second.hp > 0) {
            auto it = CLASSES.find(w.second.obj);
            if (it != CLASSES.end() && it->second == c) AR[a].i.push_back(w.first);
        }
    return a;
}
int xsGetUnitObjectId(int u) { G_(u, -1) return it->second.obj; }
double xsGetObjectAttribute(int p, int o, int a) { return a == 25 ? o % 500 : attr(p, o, a, a == 0 ? look0(HP0, o, 45) : 0); }
bool xsSetObjectDescription(int, int, Str s) {
    lim(s.s, 250, "button text");
    if (s.s.empty()) err("a button without text");
    return true;
}
// abilities given by the script: only accepted here, the simulator does not play them
void xsResetTaskAmount() {}
void xsTaskAmount(int f, double) {
    if (f < 0 || f > 30) err("task field " + to_string(f) + " does not exist");
}
void xsTask(int, int kind, int, int p) {
    if (p < 1 || p > PLAYERS) err("task for player " + to_string(p));
    if (kind < 1 || kind > 164) err("task of kind " + to_string(kind) + " does not exist");
}
bool xsObjectTaskAmount(int, int, int) { return true; }
bool xsModifyObjectTasks(int, int, int, bool) { return true; }
void xsEffectAmount(int e, int o, int a, double v, int p) {
    if (e == 2) {
        if (a == 1)
            EN.insert({p, o});
        else
            EN.erase({p, o});
        return;
    }
    if (e == 0 && (a == 0 || a == 5 || a == 8 || a == 9))
        for (auto &w : W)
            if (w.second.named && w.second.own == p && w.second.obj == o)
                err("unit " + to_string(w.first) + " was given a name of its own (xsSetUnitName) and does not get the new values of its type " + to_string(o));
    if (e == 0 && (a == 8 || a == 9)) {
        int c = (int)(v / 256);
        AT[{p, o, a * 1000 + c}] = v - 256 * c;
        return;
    }
    if (e != 0) err("effect type " + to_string(e) + " is not known here");
    if (o >= 900 && o < 962) err("numbers 900 to 961 mean a class of units, not one unit: " + to_string(o));
    if (p < 1 || p > PLAYERS) err("effect for player " + to_string(p));
    double old = attr(p, o, a, look0(HP0, o, 45));
    AT[{p, o, a}] = v;
    if (a == 0)
        for (auto &w : W)
            if (w.second.own == p && w.second.obj == o) w.second.hp += v - old;
}
double xsPlayerAttribute(int p, int r) { return RS[p][r]; }
void xsSetPlayerAttribute(int p, int r, double v) { RS[p][r] = v; }
void xsSetTriggerVariable(int i, int v) {
    if (i < 0 || i > 255) err("variable " + to_string(i));
    TV[i] = v;
}
int xsTriggerVariable(int i) { return TV[i]; }
int xsGetGameTime() { return GT; }
int xsGetWorldTime() { return GT * 1000 + SUB; }
static double VX = 0, VY = 0;
bool xsSetViewPosition(int, vec v) {
    VX = v.x;
    VY = v.y;
    return true;
}
static int LOGO = 0;
static vector<int> LOGV;
bool xsCreateFile(bool add) {
    if (LOGO) err("the record is opened twice");
    LOGO = 1;
    if (!add && !LOGV.empty()) err("the record starts anew");
    return true;
}
bool xsWriteInt(int v) {
    if (!LOGO) err("written into a closed record");
    LOGV.push_back(v);
    if (LOGV.size() == 262144) err("the record is over 1 MiB, the game stops writing there");
    return true;
}
bool xsCloseFile() {
    LOGO = 0;
    return true;
}
// ===== a piece of a second for everybody
static function<bool(int, double)> EXTRA; // your own rule for a unit; true means it is done for this step
static void step(double dt) {
    vector<int> id;
    for (auto &w : W)
        if (!still(w.second.obj) && w.second.hp > 0) id.push_back(w.first);
    map<pair<int, int>, vector<int>> grid;
    for (int i : id) grid[{(int)W[i].x, (int)W[i].y}].push_back(i);
    for (int i : id) {
        auto me = W.find(i);
        if (me == W.end() || me->second.hp <= 0) continue;
        U &u = me->second;
        if (EXTRA && EXTRA(i, dt)) continue;
        double sp = attr(u.own, u.obj, 5, look0(SPEED0, u.obj, .95));
        bool civ = PEACEFUL.count(u.obj);
        double reach = look0(REACH, u.obj, .75);
        auto foe = [&](int t) {
            auto it = W.find(t);
            return it != W.end() && it->second.hp > 0 && it->second.own != u.own && it->second.own != 0 && it->second.targ &&
                   !TREES.count(it->second.obj);
        };
        if (u.tgt >= 0 && (!W.count(u.tgt) || W[u.tgt].hp <= 0 || (!civ && !foe(u.tgt)))) {
            u.tgt = -1;
            if (u.ord >= 0) {
                u.act = -1;
                u.ord = -1;
            }
        }
        if (!civ && u.stance < 3 && u.act != 1 && u.tgt < 0) {
            double r = u.stance == 1 ? 5 : attr(u.own, u.obj, 1, 6), bd = r * r;
            for (int a = (int)(u.x - r); a <= (int)(u.x + r); a++)
                for (int b = (int)(u.y - r); b <= (int)(u.y + r); b++) {
                    auto g = grid.find({a, b});
                    if (g == grid.end()) continue;
                    for (int j : g->second)
                        if (foe(j)) {
                            double d = pow(W[j].x - u.x, 2) + pow(W[j].y - u.y, 2);
                            if (d < bd) {
                                bd = d;
                                u.tgt = j;
                            }
                        }
                }
        }
        double tx = u.x, ty = u.y;
        bool go = false;
        if (u.tgt >= 0) {
            tx = W[u.tgt].x;
            ty = W[u.tgt].y;
            if (hypot(tx - u.x, ty - u.y) > (civ ? 1.3 : reach))
                go = true;
            else if (!civ) {
                u.rl -= dt;
                if (u.rl <= 0 && u.act != 1) {
                    U &t = W[u.tgt];
                    t.hp = max(0.0, t.hp - max(1.0, attr(u.own, u.obj, 9004, look0(HIT, u.obj, 6)) - attr(t.own, t.obj, 8004, 0)));
                    u.rl = 2;
                }
            }
        } else if (u.act >= 0) {
            tx = u.gx;
            ty = u.gy;
            if (hypot(tx - u.x, ty - u.y) > .4)
                go = true;
            else
                u.act = -1;
        }
        if (!go) continue;
        bool wood = !straight(u.x, u.y, tx, ty);
        if (wood && JAM && i % 5 == 0) continue;
        if (wood && !(civ && u.tgt >= 0 && hypot(tx - u.x, ty - u.y) < 2.2)) {
            int gx = tx, gy = ty;
            if (wall[gx][gy]) {
                int bx = -1, by = -1;
                double bd = 9e9;
                for (int a = -1; a <= 1; a++)
                    for (int b = -1; b <= 1; b++)
                        if (gx + a > 0 && gy + b > 0 && gx + a < MAPN - 1 && gy + b < MAPN - 1 && !wall[gx + a][gy + b]) {
                            double d = hypot(gx + a + .5 - u.x, gy + b + .5 - u.y);
                            if (d < bd) {
                                bd = d;
                                bx = gx + a;
                                by = gy + b;
                            }
                        }
                if (bx < 0) continue;
                gx = bx;
                gy = by;
            }
            auto &d = way(gx, gy);
            int cx = u.x, cy = u.y, best = d[cx * MAPN + cy], nx = cx, ny = cy;
            if (best < 0) continue;
            static const int D[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
            for (auto &e : D) {
                int v = d[(cx + e[0]) * MAPN + cy + e[1]];
                if (v >= 0 && v < best) {
                    best = v;
                    nx = cx + e[0];
                    ny = cy + e[1];
                }
            }
            if (nx != cx || ny != cy) {
                tx = nx + .3 + (i % 5) * .1;
                ty = ny + .3 + (i % 5) * .1;
            }
        }
        double dx = tx - u.x, dy = ty - u.y, d = hypot(dx, dy) + 1e-9, m = min(d, sp * dt), nx = u.x + dx / d * m, ny = u.y + dy / d * m,
               r = radius(u), push = 0;
        bool hit = false;
        for (int a = (int)nx - 1; a <= (int)nx + 1 && !hit; a++)
            for (int b = (int)ny - 1; b <= (int)ny + 1 && !hit; b++) {
                auto g = grid.find({a, b});
                if (g == grid.end()) continue;
                for (int j : g->second) {
                    if (j == i) continue;
                    auto it = W.find(j);
                    if (it == W.end() || it->second.hp <= 0 || (wood && PEACEFUL.count(it->second.obj))) continue;
                    double q = r + radius(it->second), e = hypot(it->second.x - nx, it->second.y - ny);
                    if (e < q && e < hypot(it->second.x - u.x, it->second.y - u.y)) {
                        hit = true;
                        push = it->second.y > ny ? -1 : 1;
                        break;
                    }
                }
            }
        auto bar = [&](double x, double y) {
            return x < 1 || y < 1 || x > MAPN - 1 || y > MAPN - 1 || (wall[(int)x][(int)y] && !wall[(int)u.x][(int)u.y]);
        };
        if (hit) {
            double fx = nx, fy = ny;
            if ((GT / 2 + i) % 2) push = -push;
            nx = u.x - dy / d * m * push * .7;
            ny = u.y + dx / d * m * push * .7;
            if (bar(nx, ny)) {
                nx = u.x + (fx - u.x) * .3;
                ny = u.y + (fy - u.y) * .3;
            }
        } // around whoever is in the way, two seconds on one side, two on the other; where there is no room, slowly through
        if (bar(nx, ny)) continue;
        u.x = nx;
        u.y = ny;
    }
}
// ===== a second of the game: triggers, the script, the person at the mouse, movement
static double BINX_ = -99, BINY_ = -99;
static function<void()> TRIGGERS; // your own triggers, run before the script
void tick();
static void (*FAST)() = nullptr;
static void triggers() {
    if (TRIGGERS) TRIGGERS();
    for (size_t k = 0; k < EFFECTS.size(); k++)
        for (int j = 0; j < 2; j++)
            if (TV[20 + 2 * k + j] == 1)
                for (auto it = W.begin(); it != W.end();) {
                    if (it->second.obj == EFFECTS[k] && it->second.own == 2 - j)
                        it = W.erase(it);
                    else
                        ++it;
                }
    for (auto it = W.begin(); it != W.end();) {
        U &u = it->second;
        bool bin = fabs(u.x - BINX_) < 4 && fabs(u.y - BINY_) < 4 && (it->first > 20000 || u.own == 0) && it->first < 3000 + 97000;
        if (bin && it->first < 20000 && it->first >= 3000) bin = false;
        bool rot = u.hp <= 0 && !still(u.obj) && ++u.gone > 2;
        if (bin || rot)
            it = W.erase(it);
        else
            ++it;
    }
    walls();
    int n = 0;
    for (auto &w : W)
        if (!still(w.second.obj) && w.second.hp > 0) n++;
    MAXU = max(MAXU, n);
}
static void second(function<void()> human = [] {}) {
    GT++;
    SUB = 0;
    triggers();
    {
        long c = CALLS;
        tick();
        CMAX = max(CMAX, CALLS - c);
    }
    human();
    lateness();
    for (int f = 0; f < TURNS; f++) {
        SUB = f * 1000 / TURNS;
        arrivals();
        long c = CALLS;
        if (FAST) FAST();
        CMAX = max(CMAX, CALLS - c);
        if (f % 9 == 0) step(9.0 / TURNS);
    }
}
static void order(int u, int act, double x, double y, int t = -1) {
    auto it = W.find(u);
    if (it == W.end()) return;
    it->second.act = act;
    it->second.gx = x;
    it->second.gy = y;
    it->second.tgt = it->second.ord = t;
} // what the person does: 1 walk, 17 attack-move, 0 right click on unit t
template <class M> static void begin_world(const M &m, int size, double bx, double by, void (*fast)()) {
    MAPN = size;
    BINX_ = bx + .5;
    BINY_ = by + .5;
    FAST = fast;
    for (auto &r : m) W[r.id] = U{r.obj, r.own, r.x, r.y, look0(HP0, r.obj, 45)};
    walls();
}
static int finish() {
    if (LOGV.size() % 5) err("the record is not in groups of five");
    if (const char *f = getenv("LOG")) {
        FILE *o = fopen(f, "wb");
        fwrite(LOGV.data(), 4, LOGV.size(), o);
        fclose(o);
    }
    printf("errs %d, most units %d, most reads and writes at once %ld, record %zu entries\n", ERR, MAXU, CMAX, LOGV.size() / 5);
    return ERR > 0;
}
