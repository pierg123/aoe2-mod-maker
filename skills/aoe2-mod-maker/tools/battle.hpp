// A stand-in for AoE2 combat: real stats, attack and armor classes, reload, wind-up, arrows in flight, misses, bolts that go through, soft bodies, hills.
#pragma once
#include <bits/stdc++.h>
using namespace std;
using CL = vector<pair<int, double>>;
struct Spec {
    int id;
    const char *name;
    int line, lv;
    double hp, sp, rng, rl, rad, los, mn, dly, ps;
    int acc, smart, pop;
    double blast, share;
    CL atk, pas, arm;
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
};
struct Shot {
    double t;
    int tgt, by;
    const Spec *s;
    int side;
    double x, y, sx, sy;
    bool hit;
};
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
    double rnd() { return (rng() % 100000) / 100000.0; }
    static double dmg(const CL &a, const Spec &t) {
        double s = 0;
        for (auto &p : a)
            for (auto &q : t.arm)
                if (q.first == p.first) s += max(0.0, p.second - q.second);
        return max(1.0, s);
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
            u[by].dealt += b;
            dealt[u[by].side] += b;
            if (t.hp <= 0) u[by].kills++;
            if (t.tgt < 0 && !t.forced && t.hp > 0 && hypot(u[by].x - t.x, u[by].y - t.y) < 13) t.tgt = by;
        }
        if (t.hp <= 0) t.dead = true;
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
    void land(const Shot &h) {
        double x = h.x, y = h.y;
        int main = -1;
        if (h.s->blast > 0) {
            for (size_t j = 0; j < u.size(); j++) {
                Fighter &v = u[j];
                if (v.dead) continue;
                double d = hypot(v.x - x, v.y - y) - v.s->rad;
                if (d < h.s->blast)
                    hurt(j, dmgMul[h.side] * h.s->share * (1 - .5 * max(0.0, d) / h.s->blast) * el(h.sx, h.sy, v.x, v.y) * dmg(h.s->atk, *v.s),
                         v.side == h.side ? -1 : h.by);
            }
            return;
        } // a stone: full damage in the middle, half at the edge, for friend and foe alike (seen in the real game)
        if (h.hit && h.tgt >= 0 && !u[h.tgt].dead)
            main = h.tgt;
        else {
            double bd = .45;
            for (size_t j = 0; j < u.size(); j++)
                if (!u[j].dead && u[j].side != h.side) {
                    double d = hypot(u[j].x - x, u[j].y - y);
                    if (d < bd) {
                        bd = d;
                        main = j;
                    }
                }
        }
        if (main >= 0) hurt(main, dmgMul[h.side] * el(h.sx, h.sy, u[main].x, u[main].y) * dmg(h.s->atk, *u[main].s), h.by);
        if (!h.s->pas.empty()) {
            double ax = x - h.sx, ay = y - h.sy, L = hypot(ax, ay);
            if (L > .1) {
                ax /= L;
                ay /= L;
                double reach = h.s->rng + 1.5;
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == h.side || (int)j == main) continue;
                    double bx = v.x - h.sx, by = v.y - h.sy, al = bx * ax + by * ay, pe = fabs(bx * ay - by * ax);
                    if (al > 0 && al < reach && pe < v.s->rad + .15) hurt(j, dmgMul[h.side] * el(h.sx, h.sy, v.x, v.y) * dmg(h.s->pas, *v.s), h.by);
                }
            }
        }
    }
    void fire(int i) {
        Fighter &a = u[i];
        const Spec &s = *a.s;
        Fighter &t = u[a.tgt];
        if (s.ps <= 0) {
            if (!t.dead && hypot(t.x - a.x, t.y - a.y) - t.s->rad - s.rad < 1.0)
                hurt(a.tgt, dmgMul[a.side] * el(a.x, a.y, t.x, t.y) * dmg(s.atk, *t.s), i);
            if (s.blast > 0)
                for (size_t j = 0; j < u.size(); j++) {
                    Fighter &v = u[j];
                    if (v.dead || v.side == a.side || (int)j == a.tgt) continue;
                    if (hypot(v.x - a.x, v.y - a.y) - v.s->rad - s.rad < s.blast) hurt(j, dmgMul[a.side] * s.share * dmg(s.atk, *v.s), i);
                }
            return;
        } // trampling
        double d = hypot(t.x - a.x, t.y - a.y), fl = d / s.ps;
        bool ok = rnd() * 100 < s.acc;
        double x = t.x, y = t.y;
        double sp = hypot(t.vx, t.vy);
        if (s.smart) {
            x += t.vx * fl;
            y += t.vy * fl;
        } else if (sp > .2 && sp * fl > .35)
            ok = false;
        if (!ok) {
            double e = .25 + rnd() * .7, q = rnd() * 6.2832;
            x += e * cos(q);
            y += e * sin(q);
        }
        shots.push_back({T + fl, a.tgt, i, a.s, a.side, x, y, a.x, a.y, ok});
    }
    void step(double dt) {
        T += dt;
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
        for (int i : o) {
            Fighter &a = u[i];
            if (a.dead) continue;
            const Spec &s = *a.s;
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
            if (a.tgt >= 0) {
                Fighter &t = u[a.tgt];
                double d = hypot(t.x - a.x, t.y - a.y), gap = d - t.s->rad - s.rad;
                if (gap <= max(.12, s.rng) && (s.mn <= 0 || d >= s.mn)) {
                    act++;
                    if (first < 0) first = T;
                    if (a.rel <= 0) {
                        a.rel = s.rl;
                        a.wind = s.dly;
                        if (a.wind <= 0) fire(i);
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
                stop = max(.1, s.rng) + t.s->rad + s.rad - .03;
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
            double dx = tx - a.x, dy = ty - a.y, L = hypot(dx, dy) + 1e-9, m = min(s.sp * dt, max(0.0, L - stop));
            dx /= L;
            dy /= L;
            // walk around a friend that stands in the way
            double ox = 0, oy = 0;
            for (int j : o) {
                if (j == i) continue;
                Fighter &q = u[j];
                if (q.dead) continue;
                double bx = q.x - a.x, by = q.y - a.y, D = hypot(bx, by), r = q.s->rad + s.rad + .12;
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
            }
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
        for (size_t k = 0; k < o.size(); k++)
            for (size_t l = k + 1; l < o.size(); l++) {
                Fighter &p = u[o[k]], &q = u[o[l]];
                double r = p.s->rad + q.s->rad;
                double dx = q.x - p.x, dy = q.y - p.y;
                if (fabs(dx) >= r || fabs(dy) >= r) continue;
                double d = hypot(dx, dy);
                if (d >= r) continue;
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
