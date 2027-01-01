// A stand-in for AoE2 combat: real stats, attack and armor classes, reload, wind-up, arrows in flight, misses, bolts that go through, soft bodies, hills, and the special traits of the Unique Units.
#pragma once
#include <bits/stdc++.h>
using namespace std;
using CL = vector<pair<int, double>>;
struct Spec {
    int id = 0;
    const char *name = "";
    int line = 0, lv = 0;
    double hp = 1, sp = 1, rng = 0, rl = 2, rad = .2, los = 5, mn = 0, dly = 0, ps = 0;
    int acc = 100, smart = 0;
    double pop = 1;
    double blast = 0, share = 0;
    CL atk, pas, arm;
    int shots = 1;
    CL atk2;
    double spread = 0;         // several shots at once: how many, what every one after the first does (empty: the same), how far apart they land
    double friendly = 1;       // share of area damage that hits the own side
    int ignore = 0, strip = 0; // its hits ignore armor; its hits take away armor
    double bleed = 0, bleedT = 0, slow = 0, slowT = 0;   // a wounded enemy loses health for a while; a hit enemy walks slower
    double dodge = 0, dodgeR = 0, block = 0, blockR = 0; // shots it can dodge, melee blows it can block, and how many come back in a second
    double charge = 0, chargeR = 0, chargeBlast = 0;     // extra damage of the first blow, how fast it comes back, how far it reaches
    int vol = 0;
    CL vol1, vol2;
    double volR = 0, volRng = 0;
    int volSlow = 0; // a volley before the melee or instead of a normal shot: shots, first shot, others, seconds until the next, range
    double ramp = 0, wound = 0;
    int killHp = 0, killAtk = 0;
    double regen = 0; // attacks faster with every blow; more damage to the wounded; stronger with every kill (four at most); heals
    double line2 = 0, lineS = 0;
    int cone = 0;                        // hits those behind the target (or everyone in front of it) as well
    int aura = 0, sword = 0, knight = 0; // 1, 2: Centurion and Elite Centurion help swordsmen; 3: Monaspa and knights strengthen each other
    int cover = 0, medic = 0;
    const Spec *next = nullptr;
    double nextAt =
        0; // shields those behind it; heals its like when it falls; what it turns into when it falls (nextAt 0) or has lost so much health
};
struct Fighter {
    int id = 0;
    int side = 0;
    const Spec *s = nullptr;
    double x = 0, y = 0, hp = 1;
    double gx = 0, gy = 0;
    bool go = true, hunt = false;
    int tgt = -1;
    double rel = 0, wind = -1, look = 0, stuck = 0;
    double px = 0, py = 0, vx = 0, vy = 0;
    int sq = 0;
    double tx = 0, ty = 0;
    bool forced = false;
    int kills = 0;
    double dealt = 0;
    bool dead = false;
    double hold = 0;
    double less = 0, bleedD = 0, bleedU = 0, slowU = -1, slowF = 1, dod = -1, blo = -1, chg = -1, volAt = 0, healU = -1;
    int slain = 0, nf = 0;
    double fast[8];
    bool born = false;
    double fastF = 1, spF = 1;
    int plus = 0;
};
struct Shot {
    double t;
    int tgt, by;
    const Spec *s;
    int side;
    double x, y, sx, sy;
    bool hit;
    int kind = 0;
    double add = 0;
}; // kind 0: the first shot, 1: another one of the same volley, 2: first of a special volley, 3: another one of it
// shortest distance between the ways P-Q and A-B
static double ptSeg(double x, double y, double ax, double ay, double bx, double by) {
    double ex = bx - ax, ey = by - ay, t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey + 1e-12)));
    return hypot(x - ax - t * ex, y - ay - t * ey);
}
static double segDist(double px, double py, double qx, double qy, double ax, double ay, double bx, double by) {
    auto cr = [](double a, double b, double c, double d) { return a * d - b * c; };
    double d1 = cr(bx - ax, by - ay, px - ax, py - ay), d2 = cr(bx - ax, by - ay, qx - ax, qy - ay), d3 = cr(qx - px, qy - py, ax - px, ay - py),
           d4 = cr(qx - px, qy - py, bx - px, by - py);
    if (d1 * d2 < 0 && d3 * d4 < 0) return 0;
    return min(min(ptSeg(px, py, ax, ay, bx, by), ptSeg(qx, qy, ax, ay, bx, by)), min(ptSeg(ax, ay, px, py, qx, qy), ptSeg(bx, by, px, py, qx, qy)));
}
// what the real game does to these rules, fitted to 879 small battles that were fought there. PAR="0.5,..." tries other values
static double PAR[16] = {1, .35, 4, .65, 0, .4, 0, 0, .5, .2, 0, 0, .7, .8, .5, 0};
static bool parRead = [] {
    if (const char *e = getenv("PAR")) {
        stringstream q(e);
        string t;
        int i = 0;
        while (getline(q, t, ',') && i < 16) {
            if (!t.empty()) PAR[i] = atof(t.c_str());
            i++;
        }
    }
    return true;
}();
struct Battle {
    vector<Fighter> u;
    vector<Shot> shots;
    double T = 0;
    mt19937 rng{1};
    function<double(double, double)> hgt = [](double, double) { return 0.0; };
    double dmgMul[2] = {1, 1};
    long idle = 0, act = 0;
    double first = -1;
    double dealt[2] = {0, 0};
    int blockedMoves = 0;
    double bx0 = -1e9, bx1 = 1e9, by0 = -1e9, by1 = 1e9;
    vector<array<double, 5>> walls;
    double nextAura = 0;
    bool auras = false;
    function<void(int, const Spec *)> onForm; // a fallen unit goes on as another one: the owner of this battle may want to know
    // who stands near whom: a grid over the field, made anew in every step
    static constexpr double CELLW = 1.6;
    vector<int> head, nxt, rank_;
    double gx0 = 0, gy0 = 0;
    int gw = 0, gh = 0;
    void grid(const vector<int> &o) {
        double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        for (int i : o) {
            x0 = min(x0, u[i].x);
            x1 = max(x1, u[i].x);
            y0 = min(y0, u[i].y);
            y1 = max(y1, u[i].y);
        }
        gx0 = x0 - 2;
        gy0 = y0 - 2;
        gw = min(400, (int)((x1 - x0 + 4) / CELLW) + 1);
        gh = min(400, (int)((y1 - y0 + 4) / CELLW) + 1);
        head.assign(gw * gh, -1);
        nxt.assign(u.size(), -1);
        rank_.assign(u.size(), -1);
        for (int k = (int)o.size() - 1; k >= 0; k--) {
            int i = o[k], c = cellOf(u[i].x, u[i].y);
            nxt[i] = head[c];
            head[c] = i;
            rank_[i] = k;
        }
    }
    int cellOf(double x, double y) const {
        int a = min(gw - 1, max(0, (int)((x - gx0) / CELLW))), b = min(gh - 1, max(0, (int)((y - gy0) / CELLW)));
        return b * gw + a;
    }
    template <class F> void around(double x, double y, F f) {
        int a = min(gw - 1, max(0, (int)((x - gx0) / CELLW))), b = min(gh - 1, max(0, (int)((y - gy0) / CELLW)));
        for (int q = max(0, b - 1); q <= min(gh - 1, b + 1); q++)
            for (int p = max(0, a - 1); p <= min(gw - 1, a + 1); p++)
                for (int i = head[q * gw + p]; i >= 0; i = nxt[i]) f(i);
    }
    double rnd() { return (rng() % 100000) / 100000.0; }
    // what one hit does. less: armor already torn off. The class of the unit's own attack (melee 4, pierce 3) meets the armor, the others are bonus damage
    static double dmg(const CL &a, const Spec &t, double less = 0, int ignore = 0) {
        double s = 0;
        for (auto &p : a)
            for (auto &q : t.arm)
                if (q.first == p.first) {
                    bool own = p.first == 3 || p.first == 4;
                    double r = own ? (ignore ? min(0.0, q.second) : max(min(0.0, q.second), q.second - less)) : q.second;
                    s += max(0.0, p.second - r);
                }
        return max(1.0, s);
    }
    static double plain(const Spec &s) {
        for (auto &p : s.atk)
            if (p.first == (s.ps > 0 && s.rng > 1.5 ? 3 : 4)) return p.second;
        return 0;
    }
    double el(double ax, double ay, double bx, double by) {
        double d = hgt(ax, ay) - hgt(bx, by);
        return d > 0.5 ? 1.25 : d < -0.5 ? 0.75 : 1;
    }
    void hurt(int i, double d, int by) {
        Fighter &t = u[i];
        if (t.dead || t.hp <= 0) return;
        double b = min(d, t.hp);
        t.hp -= d;
        if (by >= 0) {
            Fighter &q = u[by];
            q.dealt += b;
            dealt[q.side] += b;
            if (t.hp <= 0) {
                q.kills++;
                if (q.slain < 4 && (q.s->killHp || q.s->killAtk)) {
                    q.slain++;
                    q.hp += q.s->killHp;
                }
            }
            if (t.tgt < 0 && !t.forced && t.hp > 0 && hypot(q.x - t.x, q.y - t.y) < 13) t.tgt = by;
        }
        if (t.s->next && !t.born && ((t.s->nextAt <= 0 && t.hp <= 0) || (t.s->nextAt > 0 && t.hp > 0 && t.hp <= t.s->hp - t.s->nextAt))) {
            bool fell = t.hp <= 0;
            const Spec *n = t.s->next;
            if (fell) t.hp = n->hp;
            t.s = n;
            t.born = true;
            t.wind = -1;
            if (fell) t.rel = max(t.rel, 1.0);
            if (onForm) onForm(i, n);
        }
        if (t.hp <= 0) {
            t.dead = true;
            if (t.s->medic)
                for (auto &f : u)
                    if (!f.dead && f.side == t.side && f.s->medic && hypot(f.x - t.x, f.y - t.y) < 6) f.healU = max(f.healU, T + 8);
        }
    }
    // one hit with everything that comes with it
    void strike(int i, double d, int by, const Spec *s, bool melee, bool slow) {
        Fighter &t = u[i];
        if (t.dead) return;
        if (melee && t.s->block > 0) {
            if (t.blo < 0) t.blo = t.s->block;
            if (t.blo >= 1) {
                t.blo -= 1;
                return;
            }
        }
        if (!melee && t.s->dodge > 0) {
            if (t.dod < 0) t.dod = t.s->dodge;
            if (t.dod >= 1) {
                t.dod -= 1;
                return;
            }
        }
        if (s && s->wound > 0) d += floor((1 - max(0.0, t.hp) / t.s->hp) / .15 + 1e-9) * s->wound;
        hurt(i, d, by);
        if (t.dead || !s) return;
        if (s->strip) t.less += s->strip;
        if (s->bleed > 0) {
            t.bleedD = s->bleed;
            t.bleedU = T + s->bleedT;
        }
        if (slow) {
            t.slowF = 1 - s->slow;
            t.slowU = T + s->slowT;
        }
    }
    int nearest(const Fighter &a, double r) {
        int b = -1;
        double bd = r;
        for (size_t j = 0; j < u.size(); j++) {
            const Fighter &q = u[j];
            if (q.dead || q.side == a.side) continue;
            double d = hypot(q.x - a.x, q.y - a.y) - q.s->rad;
            if (d < bd && d + q.s->rad >= a.s->mn) {
                bd = d;
                b = j;
            }
        }
        return b;
    }
    double covered(int i, double sx, double sy) {
        const Fighter &t = u[i];
        for (auto &f : u)
            if (!f.dead && f.side == t.side && f.s->cover && &f != &t) {
                double dx = sx - t.x, dy = sy - t.y, L = hypot(dx, dy) + 1e-9, bx = f.x - t.x, by = f.y - t.y, al = (bx * dx + by * dy) / L,
                       pe = fabs(bx * dy - by * dx) / L;
                if (al > 0 && al < 3 && pe < 1) return .5;
            }
        return 1;
    }
    void land(const Shot &h) {
        double x = h.x, y = h.y;
        int main = -1;
        const Spec &s = *h.s;
        const CL &at = h.kind == 0   ? s.atk
                       : h.kind == 1 ? (s.atk2.empty() ? s.atk : s.atk2)
                       : h.kind == 2 ? s.vol1
                                     : (s.vol2.empty() ? s.vol1 : s.vol2);
        if (s.blast > 0 && h.kind < 2) {
            for (size_t j = 0; j < u.size(); j++) {
                Fighter &v = u[j];
                if (v.dead) continue;
                double d = hypot(v.x - x, v.y - y) - v.s->rad, wide = s.blast * (s.shots == 1 && s.mn > 0 ? PAR[3] : 1);
                if (d < wide)
                    hurt(j,
                         dmgMul[h.side] * (v.side == h.side ? s.friendly : 1) * s.share * (1 - .5 * max(0.0, d) / wide) * el(h.sx, h.sy, v.x, v.y) *
                             dmg(at, *v.s, v.less),
                         v.side == h.side ? -1 : h.by);
            }
            return;
        } // a stone: full damage in the middle, half at the edge, for friend and foe alike (seen in the real game)
        if (h.hit && h.tgt >= 0 && !u[h.tgt].dead)
            main = h.tgt;
        else {
            double bd = PAR[1];
            for (size_t j = 0; j < u.size(); j++)
                if (!u[j].dead && u[j].side != h.side) {
                    double d = hypot(u[j].x - x, u[j].y - y);
                    if (d < bd) {
                        bd = d;
                        main = j;
                    }
                }
        }
        if (main >= 0)
            strike(main,
                   dmgMul[h.side] * covered(main, h.sx, h.sy) * el(h.sx, h.sy, u[main].x, u[main].y) *
                       (dmg(at, *u[main].s, u[main].less, s.ignore) + h.add),
                   h.by, &s, false, h.kind >= 2 ? s.volSlow : s.slow > 0 && !s.volSlow);
        if (!s.pas.empty()) {
            double ax = x - h.sx, ay = y - h.sy, L = hypot(ax, ay);
            if (L > .1) {
                ax /= L;
                ay /= L;
                double reach = s.rng + 1.5;
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == h.side || (int)j == main) continue;
                    double bx = v.x - h.sx, by = v.y - h.sy, al = bx * ax + by * ay, pe = fabs(bx * ay - by * ax);
                    if (al > 0 && al < reach && pe < v.s->rad + .15)
                        hurt(j,
                             dmgMul[h.side] *
                                 (s.pas[0].first == 4 || s.pas[0].first == 1 && s.pas.size() > 1 && s.pas[1].first == 4 ? PAR[2]
                                  : s.shots > 1                                                                         ? PAR[14]
                                                                                                                        : 1) *
                                 el(h.sx, h.sy, v.x, v.y) * dmg(s.pas, *v.s, v.less),
                             h.by);
                }
            }
        }
    }
    void send(int i, int kind, double add = 0) {
        Fighter &a = u[i];
        const Spec &s = *a.s;
        Fighter &t = u[a.tgt];
        double d = hypot(t.x - a.x, t.y - a.y), v = kind >= 2 ? 7 : s.ps, fl = d / v;
        bool ok = rnd() * 100 < (kind >= 2 ? 95 : kind == 1 ? s.acc * PAR[7] : s.acc);
        double x = t.x, y = t.y;
        double sp = hypot(t.vx, t.vy);
        if (s.smart) {
            x += t.vx * fl;
            y += t.vy * fl;
        } else if (sp > .2 && sp * fl > .35) {
            double side = fabs(t.vx * (t.y - a.y) - t.vy * (t.x - a.x)) / (d + 1e-9) * fl;
            if (side > .35 || rnd() >= PAR[0]) ok = false;
        }
        if (!ok) {
            double e = PAR[4] + rnd() * (kind == 1 ? PAR[13] : PAR[5]), q = rnd() * 6.2832;
            if (s.spread > 0) e = rnd() * s.spread * 2 * PAR[6];
            x += e * cos(q);
            y += e * sin(q);
        }
        shots.push_back({T + fl, a.tgt, i, a.s, a.side, x, y, a.x, a.y, ok, kind, add});
    }
    void fire(int i) {
        Fighter &a = u[i];
        const Spec &s = *a.s;
        Fighter &t = u[a.tgt];
        double add = a.plus + a.slain * s.killAtk;
        if (s.vol > 0 && T >= a.volAt && hypot(t.x - a.x, t.y - a.y) - t.s->rad - s.rad > (s.ps > 0 ? -9 : 1.0)) {
            a.volAt = T + s.volR;
            for (int k = 0; k < s.vol; k++) send(i, k ? 3 : 2);
            return;
        }
        if (s.ps <= 0) {
            double gap = hypot(t.x - a.x, t.y - a.y) - t.s->rad - s.rad;
            if (t.dead || gap >= max(1.0, s.rng + .6)) return;
            double extra = 0;
            if (s.charge > 0) {
                if (a.chg < 0) a.chg = s.charge;
                if (a.chg >= s.charge - 1e-6) {
                    extra = s.charge;
                    a.chg = 0;
                }
            }
            double d = dmgMul[a.side] * el(a.x, a.y, t.x, t.y) * (dmg(s.atk, *t.s, t.less, s.ignore) + add + extra);
            int tg = a.tgt;
            double tx = t.x, ty = t.y;
            strike(tg, d, i, &s, true, s.slow > 0);
            if (s.ramp > 0 && a.nf < 8) a.fast[a.nf++] = T + 5;
            if (extra > 0 && s.chargeBlast > 0)
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == a.side || (int)j == tg) continue;
                    if (hypot(v.x - a.x, v.y - a.y) - v.s->rad - s.rad < s.chargeBlast)
                        hurt(j, dmgMul[a.side] * .5 * (dmg(s.atk, *v.s, v.less) + extra), i);
                }
            if (s.line2 > 0) {
                double dx = tx - a.x, dy = ty - a.y, L = hypot(dx, dy) + 1e-9;
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == a.side || (int)j == tg) continue;
                    double bx = v.x - a.x, by = v.y - a.y, al = (bx * dx + by * dy) / L, pe = fabs(bx * dy - by * dx) / L;
                    if (al > 0 &&
                        (s.cone ? hypot(bx, by) - v.s->rad - s.rad < s.line2 && al > pe * .7 : al < L + v.s->rad + s.line2 && pe < v.s->rad + .15))
                        hurt(j, dmgMul[a.side] * s.lineS * (s.cone ? PAR[9] : 1) * dmg(s.atk, *v.s, v.less), i);
                }
            }
            if (s.blast > 0)
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == a.side || (int)j == tg) continue;
                    if (hypot(v.x - a.x, v.y - a.y) - v.s->rad - s.rad < s.blast * PAR[8])
                        hurt(j, dmgMul[a.side] * s.share * dmg(s.atk, *v.s, v.less), i);
                } // trampling
            return;
        }
        for (int k = 0; k < max(1, s.shots); k++) send(i, k ? 1 : 0, k ? 0 : add);
    }
    void lookAround() { // once a second: who stands near whom
        for (auto &f : u) {
            f.fastF = f.spF = 1;
            f.plus = 0;
        }
        for (auto &f : u) {
            if (f.dead || !f.s->aura) continue;
            if (f.s->aura == 3) {
                int n = 0;
                for (auto &q : u)
                    if (!q.dead && q.side == f.side && (q.s->aura == 3 || q.s->knight) && hypot(q.x - f.x, q.y - f.y) < 15) n++;
                f.plus = min(4, 4 * n / 28);
            } else {
                double r = f.s->aura == 1 ? 10 : 12;
                for (auto &q : u)
                    if (!q.dead && q.side == f.side && q.s->sword && hypot(q.x - f.x, q.y - f.y) < r) {
                        q.fastF = 1 / 1.167;
                        q.spF = max(q.spF, f.s->aura == 1 ? 1.1 : 1.15);
                    }
            }
        }
    }
    void step(double dt) {
        T += dt;
        if (auras && T >= nextAura) {
            nextAura = T + 1;
            lookAround();
        }
        {
            vector<Shot> keep, now;
            for (auto &h : shots) (h.t <= T ? now : keep).push_back(h);
            shots.swap(keep);
            for (auto &h : now) land(h);
        }
        vector<int> o;
        o.reserve(u.size());
        for (size_t i = 0; i < u.size(); i++)
            if (!u[i].dead) o.push_back(i);
        shuffle(o.begin(), o.end(), rng);
        if (o.empty()) return;
        grid(o);
        for (int i : o) {
            Fighter &a = u[i];
            if (a.dead) continue;
            if (a.bleedU > T) {
                hurt(i, a.bleedD * dt, -1);
                if (a.dead) continue;
            }
            const Spec &s = *a.s;
            if (a.healU > T) a.hp = min(s.hp, a.hp + 1.67 * dt);
            if (s.regen > 0) a.hp = min(s.hp, a.hp + s.regen * dt);
            if (s.dodge > 0 && a.dod >= 0) a.dod = min(s.dodge, a.dod + s.dodgeR * dt);
            if (s.block > 0 && a.blo >= 0) a.blo = min(s.block, a.blo + s.blockR * dt);
            if (s.charge > 0 && a.chg >= 0) a.chg = min(s.charge, a.chg + s.chargeR * dt);
            a.vx = a.vy = 0;
            a.rel -= dt;
            a.look -= dt;
            if (a.hold > 0) {
                a.hold -= dt;
                continue;
            }
            if (a.wind >= 0) {
                a.wind -= dt;
                if (a.wind < 0) {
                    if (a.tgt >= 0) fire(i);
                    a.wind = -1;
                }
                act++;
                continue;
            }
            if (a.tgt >= 0 && u[a.tgt].dead) {
                a.tgt = -1;
                a.forced = false;
                a.look = 0;
            }
            if (a.look <= 0 && !a.forced) {
                a.look = .5;
                double r = max(s.los, s.rng + 1);
                int b = nearest(a, r);
                if (a.tgt < 0)
                    a.tgt = b;
                else if (b >= 0 && b != a.tgt) {
                    double d0 = hypot(u[a.tgt].x - a.x, u[a.tgt].y - a.y), d1 = hypot(u[b].x - a.x, u[b].y - a.y);
                    if (d0 - s.rad - u[a.tgt].s->rad > s.rng + .2 && d1 < d0 - .4) a.tgt = b;
                }
            }
            double tx, ty, stop;
            double reach = s.rng;
            if (s.vol > 0 && s.ps <= 0 && T >= a.volAt) reach = max(reach, s.volRng);
            if (a.tgt >= 0) {
                Fighter &t = u[a.tgt];
                double d = hypot(t.x - a.x, t.y - a.y), gap = d - t.s->rad - s.rad;
                if (gap <= max(.12, reach) && (s.mn <= 0 || d >= s.mn)) {
                    act++;
                    if (first < 0) first = T;
                    if (a.rel <= 0) {
                        {
                            int k = 0;
                            for (int e = 0; e < a.nf; e++)
                                if (a.fast[e] > T) a.fast[k++] = a.fast[e];
                            a.nf = k;
                        }
                        a.rel = max(.5, s.rl * a.fastF - s.ramp * a.nf);
                        a.wind = s.ps <= 0 && s.dly < .05 ? PAR[10] : s.dly * (s.ps > 0 ? PAR[12] : PAR[11]);
                        if (a.wind <= 0) {
                            a.wind = -1;
                            fire(i);
                        }
                    }
                    continue;
                }
                if (s.mn > 0 && d < s.mn) {
                    int b = -1;
                    double bd = 1e9;
                    for (size_t j = 0; j < u.size(); j++)
                        if (!u[j].dead && u[j].side != a.side) {
                            double e = hypot(u[j].x - a.x, u[j].y - a.y);
                            if (e >= s.mn && e < bd) {
                                bd = e;
                                b = j;
                            }
                        }
                    if (b >= 0 && bd < s.rng) {
                        a.tgt = b;
                    } else {
                        act++;
                    }
                    continue;
                }
                tx = t.x;
                ty = t.y;
                stop = max(.1, reach) + t.s->rad + s.rad - .03;
                act++;
            } else if (a.go) {
                tx = a.gx;
                ty = a.gy;
                stop = .3;
                if (hypot(tx - a.x, ty - a.y) < .6) { a.go = false; }
                act++;
            } else {
                idle++;
                continue;
            }
            double sp = s.sp * a.spF * (a.slowU > T ? a.slowF : 1), dx = tx - a.x, dy = ty - a.y, L = hypot(dx, dy) + 1e-9,
                   m = min(sp * dt, max(0.0, L - stop));
            dx /= L;
            dy /= L;
            // walk around a friend that stands in the way
            double ox = 0, oy = 0;
            around(a.x, a.y, [&](int j) {
                if (j == i) return;
                Fighter &q = u[j];
                if (q.dead) return;
                double bx = q.x - a.x, by = q.y - a.y, r = q.s->rad + s.rad + .12;
                if (fabs(bx) >= r + .25 || fabs(by) >= r + .25) return;
                double D = hypot(bx, by);
                if (D < r + .25 && D > 1e-6) {
                    double f = bx * dx + by * dy;
                    if (f > 0 && j != a.tgt) {
                        double side = (bx * dy - by * dx) > 0 ? 1 : -1;
                        if (hypot(q.vx, q.vy) < .3 * s.sp) {
                            ox += side * dy * 1.3;
                            oy -= side * dx * 1.3;
                        }
                    }
                }
            });
            dx += ox;
            dy += oy;
            double K = hypot(dx, dy);
            if (K > 1e-6) {
                dx /= K;
                dy /= K;
            }
            for (auto &k : walls) { // a ruin in the way: along the tangent on the side that is nearer to the goal, and once chosen, stay on that side
                double R = k[4] + s.rad + .08;
                if (segDist(a.x, a.y, tx, ty, k[0], k[1], k[2], k[3]) >= R) continue;
                double c0 = atan2((k[1] + k[3]) / 2 - a.y, (k[0] + k[2]) / 2 - a.x), lo = 9, hi = -9;
                auto rel = [&](double t) {
                    t -= c0;
                    while (t > M_PI) t -= 2 * M_PI;
                    while (t < -M_PI) t += 2 * M_PI;
                    return t;
                };
                for (int e = 0; e < 2; e++) {
                    double bx = k[2 * e] - a.x, by = k[2 * e + 1] - a.y, D = hypot(bx, by) + 1e-9, t = rel(atan2(by, bx)), al = asin(min(1.0, R / D));
                    lo = min(lo, t - al);
                    hi = max(hi, t + al);
                }
                double g = rel(atan2(ty - a.y, tx - a.x)), v = hypot(a.vx, a.vy) > .1 ? rel(atan2(a.vy, a.vx)) : g,
                       cl = fabs(g - lo) + .6 * fabs(v - lo), ch = fabs(hi - g) + .6 * fabs(hi - v), t = c0 + (cl < ch ? lo - .03 : hi + .03);
                dx = cos(t);
                dy = sin(t);
            }
            double nx = min(bx1, max(bx0, a.x + dx * m)), ny = min(by1, max(by0, a.y + dy * m));
            a.vx = (nx - a.x) / dt;
            a.vy = (ny - a.y) / dt;
            a.x = nx;
            a.y = ny;
        }
        for (size_t k = 0; k < o.size(); k++) {
            Fighter &p = u[o[k]];
            around(p.x, p.y, [&](int j) {
                if (rank_[j] <= (int)k) return;
                Fighter &q = u[j];
                double r = p.s->rad + q.s->rad;
                double dx = q.x - p.x, dy = q.y - p.y;
                if (fabs(dx) >= r || fabs(dy) >= r) return;
                double d = hypot(dx, dy);
                if (d >= r) return;
                if (d < 1e-4) {
                    dx = rnd() - .5;
                    dy = rnd() - .5;
                    d = hypot(dx, dy) + 1e-9;
                }
                double m = (r - d) * .5;
                double wp = q.s->rad / r, wq = p.s->rad / r;
                p.x -= dx / d * m * 2 * wp;
                p.y -= dy / d * m * 2 * wp;
                q.x += dx / d * m * 2 * wq;
                q.y += dy / d * m * 2 * wq;
            });
        }
        for (int i : o)
            for (auto &k : walls) {
                Fighter &a = u[i];
                double ex = k[2] - k[0], ey = k[3] - k[1], t = max(0.0, min(1.0, ((a.x - k[0]) * ex + (a.y - k[1]) * ey) / (ex * ex + ey * ey))),
                       cx = k[0] + t * ex, cy = k[1] + t * ey, bx = a.x - cx, by = a.y - cy, D = hypot(bx, by) + 1e-9, R = k[4] + a.s->rad;
                if (D < R) {
                    a.x = cx + bx / D * R;
                    a.y = cy + by / D * R;
                }
            }
    }
    int count(int side) const {
        int n = 0;
        for (auto &f : u)
            if (!f.dead && f.side == side) n++;
        return n;
    }
    double pop(int side) const {
        double n = 0;
        for (auto &f : u)
            if (!f.dead && f.side == side) n += f.s->pop;
        return n;
    }
    double hpShare(int side) const {
        double a = 0, b = 0;
        for (auto &f : u)
            if (f.side == side) {
                a += f.dead ? 0 : f.hp;
                b += f.s->hp;
            }
        return b > 0 ? a / b : 0;
    }
};
