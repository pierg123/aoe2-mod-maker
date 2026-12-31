// Sprite painter: orthographic rasteriser tuned for AoE2's camera. Supersampled, no noise, readable forms first.
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdint>
using namespace std;
typedef float F;
struct V3 {
    F x, y, z;
};
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 operator*(V3 a, F k) { return {a.x * k, a.y * k, a.z * k}; }
static inline F dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V3 nrm(V3 a) {
    F l = sqrtf(dot(a, a)) + 1e-9f;
    return a * (1 / l);
}
static inline F cl(F x, F a = 0, F b = 1) { return x < a ? a : x > b ? b : x; }
static inline F ss(F a, F b, F x) {
    F t = cl((x - a) / (b - a));
    return t * t * (3 - 2 * t);
}
static inline F mix(F a, F b, F t) { return a + (b - a) * t; }
static inline uint32_t hsh(int x, int y, int z) {
    uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}
static inline F hf(int x, int y, int z) { return (hsh(x, y, z) & 0xffffff) / 16777215.f; }
static F vn(F x, F y, F z) {
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z);
    F fx = x - X, fy = y - Y, fz = z - Z;
    fx = fx * fx * (3 - 2 * fx);
    fy = fy * fy * (3 - 2 * fy);
    fz = fz * fz * (3 - 2 * fz);
    F r = 0;
    for (int k = 0; k < 8; k++) {
        int a = k & 1, b = k >> 1 & 1, c = k >> 2;
        r += hf(X + a, Y + b, Z + c) * (a ? fx : 1 - fx) * (b ? fy : 1 - fy) * (c ? fz : 1 - fz);
    }
    return r * 2 - 1;
}
static F fbm(F x, F y, F z) { return vn(x, y, z) * .62f + vn(x * 2.1f + 7, y * 2.1f, z * 2.1f) * .38f; }
static void voro(F x, F y, F z, F &d1, F &d2, F &id) {
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z);
    d1 = d2 = 9;
    id = 0;
    for (int k = -1; k < 2; k++)
        for (int j = -1; j < 2; j++)
            for (int i = -1; i < 2; i++) {
                F px = X + i + hf(X + i, Y + j, Z + k), py = Y + j + hf(X + i + 31, Y + j, Z + k), pz = Z + k + hf(X + i, Y + j + 57, Z + k);
                F d = sqrtf((px - x) * (px - x) + (py - y) * (py - y) + (pz - z) * (pz - z));
                if (d < d1) {
                    d2 = d1;
                    d1 = d;
                    id = hf(X + i, Y + j, Z + k + 91);
                } else if (d < d2)
                    d2 = d;
            }
}
enum {
    NM = 24
}; // material floats: 0-2 colour, 3-5 second colour, 6 noise, 7 freq, 8 pattern, 9 scale, 10 param, 11 metal, 12 rough, 13 spec, 14 pc, 15 emit, 16 bump, 17 rim, 18 wrap, 19 stretch
static void pattern(const F *m, V3 r, V3 rn, V3 &c, F &bump) {
    F f = m[7], n = fbm(r.x * f, r.y * f, r.z * f * m[19]);
    c = {m[0], m[1], m[2]};
    V3 c2 = {m[3], m[4], m[5]};
    int p = (int)m[8];
    F s = m[9], q = m[10], t = 0;
    bump = n;
    if (p == 1) {
        F w = sinf((r.z + q * fbm(r.x * 4, r.y * 4, r.z * 4) * .1f) * s * 6.2832f);
        t = ss(.1f, .5f, w);
    } // horizontal bands
    else if (p == 2) {
        F a = atan2f(r.y, r.x);
        F w = sinf(a * s);
        t = ss(-.15f, .15f, w);
    } // vertical panels around z
    else if (p == 3) {
        F a, b, i;
        voro(r.x * s, r.y * s, r.z * s, a, b, i);
        t = 1 - ss(q, q + .10f, a);
    } // spots
    else if (p == 4) {
        F a, b, i;
        voro(r.x * s, r.y * s, r.z * s, a, b, i);
        t = 1 - ss(0, .12f, b - a);
        n += (i - .5f) * .9f;
    } // cracked stone / scales
    else if (p == 5) {
        F w = fbm(r.x * s, r.y * s, r.z * s * .18f);
        t = ss(.0f, .6f, w) * .8f;
        bump = w;
    } // wood grain / hair along z
    else if (p == 6) {
        F w = sinf((r.x * .6f + r.z) * s + 3.2f * fbm(r.x * 5, r.y * 5, r.z * 5) + q);
        t = ss(.35f, .75f, w) * ss(-.9f, -.2f, rn.z + 1.0f);
    } // tiger stripes
    else if (p == 7) {
        F u = (fabsf(rn.x) > fabsf(rn.y) ? r.y : r.x) * s, v = r.z * s * 1.15f;
        int j = (int)floorf(v);
        u += (j & 1) * .5f;
        F du = u - floorf(u) - .5f, dv = v - j - .5f;
        F d = sqrtf(du * du + dv * dv);
        t = ss(.34f, .50f, d);
        bump = -d * 1.6f;
    } // mail / scales
    else if (p == 8) {
        F u = (fabsf(rn.x) > fabsf(rn.y) ? r.y : r.x) * s, v = (fabsf(rn.z) > .8f ? r.y : r.z) * s;
        F du = fabsf(u - floorf(u) - .5f), dv = fabsf(v - floorf(v) - .5f);
        t = ss(.43f, .49f, max(du, dv));
    } // quilting / plates
    else if (p == 9) {
        F w = sinf(r.x * s * 6.2832f);
        t = ss(.0f, .4f, w);
    } // stripes along x
    else if (p >= 11 && p <= 13) {
        bool tp = fabsf(rn.z) > .75f;
        F u = tp ? r.x : (q > 0 ? atan2f(r.y, r.x) * q : (fabsf(rn.x) > fabsf(rn.y) ? r.y : r.x)), v = tp ? r.y : r.z;
        if (p == 12) {
            F a = u * s;
            int j = (int)floorf(a);
            F d = a - j;
            t = (d < .10f || d > .95f) ? 1.f : 0.f;
            n = (hf(j, 3, 7) - .5f) * 1.5f + .55f * fbm(u * s * 3, j * 5.f, v * 1.7f);
            bump = -t * 1.5f;
        } else if (p == 13) {
            F a = v * s;
            int j = (int)floorf(a);
            F d = a - j;
            F b = u * s * .22f + hf(j, 1, 2) * 3;
            int k = (int)floorf(b);
            t = (d < .13f || b - k < .018f) ? 1.f : 0.f;
            n = (hf(j, k, 7) - .5f) * 1.5f + .55f * fbm(u * 1.7f, j * 5.f, v * s * 3);
            bump = -t * 1.5f + d * .6f;
        } else {
            F a = v * s + .16f * fbm(u * 2.3f, v * 2.3f, rn.x * 9.f) + .05f * fbm(u * 11.f, v * 11.f, 2.f);
            int j = (int)floorf(a);
            F d = a - j;
            F b = u * s * (.42f + .20f * hf(j, 2, 8)) + .5f * (j & 1) + .45f * hf(j, 9, 4) + .03f * fbm(u * 13.f, v * 13.f, 7.f);
            int k = (int)floorf(b);
            F e = b - k;
            F dx = min(e, 1 - e) * 2, dy = min(d, 1 - d);
            t = (dx < .085f || dy < .11f) ? 1.f : 0.f;
            n = (hf(j, k, 5) - .5f) * 1.9f + .35f * fbm(u * s * 2, v * s * 2, 3.f);
            bump = -t * 1.4f + min(dy, .3f) * 1.2f;
        }
    } else if (p == 14 || p == 16) {
        bool tp = p == 16 || fabsf(rn.z) > .75f;
        F u = tp ? r.x : (q > 0 ? atan2f(r.y, r.x) * q : (fabsf(rn.x) > fabsf(rn.y) ? r.y : r.x)), v = tp ? r.y : r.z;
        F a, b, i;
        voro(u * s * (tp ? 1.f : .66f) + .12f * fbm(u * 7, v * 7, 1), v * s + .12f * fbm(u * 7, v * 7, 5),
             tp ? .5f : .5f + 7 * (fabsf(rn.x) > fabsf(rn.y)), a, b, i);
        F e = b - a;
        t = e < .10f ? 1.f : 0.f;
        n = (i - .5f) * 1.7f + .45f * fbm(u * s * 3, v * s * 3, 2.f);
        bump = (e < .10f ? -1.3f : 0.f) + min(e, .35f) * 2.2f + .25f * fbm(u * s * 4, v * s * 4, 3.f);
    } else if (p == 15) {
        F u = fabsf(rn.x) > fabsf(rn.y) ? r.y : r.x;
        if (q > 0) u = atan2f(r.y, r.x) * q;
        F l = r.z * s * .16f + .30f * fbm(u * s * .22f, r.z * 2, 1) + .12f * fbm(u * s * .9f, 3, 1);
        F d = l - floorf(l);
        F w = fbm(u * s, r.z * s * .10f, 4.f);
        t = ss(-.05f, .55f, w) * .75f + (d < .16f ? .45f : 0.f);
        t = cl(t);
        n = w * 1.3f + .6f * fbm(u * s * .3f, r.z * 3, 9);
        bump = w * .8f - (d < .16f ? 1.f : 0.f);
    } else if (p == 10) {
        t = ss(q - .08f, q + .08f, r.z);
    } // split at height
    c = {mix(c.x, c2.x, t), mix(c.y, c2.y, t), mix(c.z, c2.z, t)};
    F k = 1 + m[6] * n;
    c = c * max(.15f, k);
}
static V3 envm(V3 r) {
    F u = r.y; /*view up*/
    F d = r.z;
    F h = ss(-.25f, .10f, u) * (1 - ss(.35f, .75f, u));
    V3 lo = {.055f, .05f, .06f}, mid = {1.25f, 1.15f, 1.0f}, hi = {.20f, .26f, .37f};
    F a = ss(-.3f, .25f, u);
    V3 c = {mix(lo.x, hi.x, a), mix(lo.y, hi.y, a), mix(lo.z, hi.z, a)};
    c = c + (mid - c) * (h * .75f * ss(-.6f, .5f, r.x + .25f * d));
    return c;
}
struct Tri {
    F ax, ay, bx, by, cx, cy;
    int a, b, c;
};
extern "C" void vnormals(const F *V, int n, const int *T, int m, F *N) {
    memset(N, 0, n * 12);
    for (int i = 0; i < m; i++) {
        int a = T[i * 3], b = T[i * 3 + 1], c = T[i * 3 + 2];
        V3 A = {V[a * 3], V[a * 3 + 1], V[a * 3 + 2]}, B = {V[b * 3], V[b * 3 + 1], V[b * 3 + 2]}, C = {V[c * 3], V[c * 3 + 1], V[c * 3 + 2]};
        V3 k = cross(B - A, C - A);
        for (int q : {a, b, c}) {
            N[q * 3] += k.x;
            N[q * 3 + 1] += k.y;
            N[q * 3 + 2] += k.z;
        }
    }
    for (int i = 0; i < n; i++) {
        V3 k = nrm({N[i * 3], N[i * 3 + 1], N[i * 3 + 2]});
        N[i * 3] = k.x;
        N[i * 3 + 1] = k.y;
        N[i * 3 + 2] = k.z;
    }
}
// opts: 0 key strength,1 ambient,2 ao,3 cavity,4 rim,5 outline,6 sharpen,7 saturation,8 contrast,9 height for gradient,10 gradient amount,11 debug(1 = silhouette),12 inner line
extern "C" int paint(const F *V, const F *Nr, const F *Rs, const F *Rn, const F *Ti, int nv, const int *T, const int *tm, int nt, const F *M, F ang,
                     int W, int H, F hx, F hy, F PX, int SS, const F *op, uint8_t *rgba, uint8_t *pcm) {
    int w = W * SS, h = H * SS;
    F ca = cosf(ang), sa = sinf(ang);
    const F S3 = .8660254f;
    vector<V3> P(nv), N(nv);
    for (int i = 0; i < nv; i++) {
        F x = V[i * 3] * ca - V[i * 3 + 1] * sa, y = V[i * 3] * sa + V[i * 3 + 1] * ca, z = V[i * 3 + 2];
        P[i] = {x, .5f * y + S3 * z, -S3 * y + .5f * z};
        F a = Nr[i * 3] * ca - Nr[i * 3 + 1] * sa, b = Nr[i * 3] * sa + Nr[i * 3 + 1] * ca, c = Nr[i * 3 + 2];
        N[i] = {a, .5f * b + S3 * c, -S3 * b + .5f * c};
    }
    V3 Lw = nrm({.62f, -.52f, .80f});
    V3 L = {Lw.x, .5f * Lw.y + S3 * Lw.z, -S3 * Lw.y + .5f * Lw.z};
    V3 up = {0, S3, .5f}; /*world up in view*/
    // shadow map
    V3 la = nrm(cross(L, {0, 1, 0})), lb = cross(L, la);
    F sc = PX * 2.2f;
    F u0 = 1e9, v0 = 1e9, u1 = -1e9, v1 = -1e9;
    vector<V3> Q(nv);
    for (int i = 0; i < nv; i++) {
        Q[i] = {dot(P[i], la) * sc, dot(P[i], lb) * sc, dot(P[i], L)};
        u0 = min(u0, Q[i].x);
        u1 = max(u1, Q[i].x);
        v0 = min(v0, Q[i].y);
        v1 = max(v1, Q[i].y);
    }
    int sw = (int)(u1 - u0) + 6, sh = (int)(v1 - v0) + 6;
    vector<F> SM(sw * sh, -1e9f);
    vector<F> SX(nv), SY(nv); // where every corner lies on the picture
    auto ras = [&](int a, int b, int c, int w_, int h_, auto &&fn) {
        // most triangles are smaller than a sample and hold the middle of none: those leave here, before anything costly
        F ax = SX[a], bx = SX[b], cx = SX[c], ux = min(ax, min(bx, cx)), vx = max(ax, max(bx, cx)), mx = (vx - ux) * .001f + .002f;
        int x0 = max(0, (int)ceilf(ux - .5f - mx)), x1 = min(w_ - 1, (int)floorf(vx - .5f + mx));
        if (x0 > x1) return;
        F ay = SY[a], by = SY[b], cy = SY[c], uy = min(ay, min(by, cy)), vy = max(ay, max(by, cy)), my = (vy - uy) * .001f + .002f;
        int y0 = max(0, (int)ceilf(uy - .5f - my)), y1 = min(h_ - 1, (int)floorf(vy - .5f + my));
        if (y0 > y1) return;
        F A = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
        if (fabsf(A) < 1e-7f) return;
        F iA = 1 / A;
        for (int y = y0; y <= y1; y++)
            for (int x = x0; x <= x1; x++) {
                F px = x + .5f, py = y + .5f;
                F l1 = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) * iA, l2 = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) * iA,
                  l0 = 1 - l1 - l2;
                if (l0 < -1e-4f || l1 < -1e-4f || l2 < -1e-4f) continue;
                fn(x, y, l0, l1, l2, A);
            }
    };
    for (int i = 0; i < nv; i++) {
        SX[i] = Q[i].x - u0 + 3;
        SY[i] = Q[i].y - v0 + 3;
    }
    for (int i = 0; i < nt; i++) {
        int a = T[i * 3], b = T[i * 3 + 1], c = T[i * 3 + 2];
        ras(a, b, c, sw, sh, [&](int x, int y, F l0, F l1, F l2, F) {
            F d = Q[a].z * l0 + Q[b].z * l1 + Q[c].z * l2;
            F &q = SM[y * sw + x];
            if (d > q) q = d;
        });
    }
    // visible surface
    vector<F> Z(w * h, -1e9f);
    vector<int> I(w * h, -1);
    vector<F> B1(w * h), B2(w * h);
    vector<uint8_t> Fl(w * h);
    for (int i = 0; i < nv; i++) {
        SX[i] = (hx + PX * P[i].x) * SS;
        SY[i] = (hy - PX * P[i].y) * SS;
    }
    for (int i = 0; i < nt; i++) {
        int a = T[i * 3], b = T[i * 3 + 1], c = T[i * 3 + 2];
        ras(a, b, c, w, h, [&](int x, int y, F l0, F l1, F l2, F A) {
            F d = P[a].z * l0 + P[b].z * l1 + P[c].z * l2;
            int k = y * w + x;
            if (d > Z[k]) {
                Z[k] = d;
                I[k] = i;
                B1[k] = l1;
                B2[k] = l2;
                Fl[k] = A > 0;
            }
        });
    }
    vector<V3> Pn(w * h), Pp(w * h), Al(w * h);
    vector<int> Mi(w * h, -1);
    for (int k = 0; k < w * h; k++) {
        int i = I[k];
        if (i < 0) continue;
        int a = T[i * 3], b = T[i * 3 + 1], c = T[i * 3 + 2];
        F l1 = B1[k], l2 = B2[k], l0 = 1 - l1 - l2;
        V3 n = N[a] * l0 + N[b] * l1 + N[c] * l2;
        if (Fl[k]) n = n * -1;
        n = nrm(n);
        if (n.z < .02f) {
            n.z = .02f;
            n = nrm(n);
        }
        auto g = [&](const F *Aa) {
            return V3{Aa[a * 3] * l0 + Aa[b * 3] * l1 + Aa[c * 3] * l2, Aa[a * 3 + 1] * l0 + Aa[b * 3 + 1] * l1 + Aa[c * 3 + 1] * l2,
                      Aa[a * 3 + 2] * l0 + Aa[b * 3 + 2] * l1 + Aa[c * 3 + 2] * l2};
        };
        V3 r = g(Rs), rn = g(Rn), t = g(Ti);
        const F *m = M + tm[i] * NM;
        V3 col;
        F bp;
        pattern(m, r, rn, col, bp);
        if (m[16] > 0) {
            F e = .35f / m[7];
            V3 c_;
            F bx, by, bz;
            V3 rr = r;
            rr.x += e;
            pattern(m, rr, rn, c_, bx);
            rr = r;
            rr.y += e;
            pattern(m, rr, rn, c_, by);
            rr = r;
            rr.z += e;
            pattern(m, rr, rn, c_, bz);
            V3 gd = {bx - bp, by - bp, bz - bp};
            F x = gd.x * ca - gd.y * sa, y = gd.x * sa + gd.y * ca;
            V3 gv = {x, .5f * y + S3 * gd.z, -S3 * y + .5f * gd.z};
            n = nrm(n - gv * m[16]);
            if (n.z < .02f) {
                n.z = .02f;
                n = nrm(n);
            }
        }
        F age = op[18] * (1 - min(1.f, m[15] * 4)) * (m[13] > 1.2f ? .35f : 1.f);
        if (age > .01f) {
            F qx = (k % w) / (PX * SS) - hx / PX, qy = -(k / w) / (PX * SS) + hy / PX, qz = Z[k];
            F wz = S3 * qy + .5f * qz, wy = .5f * qy - S3 * qz;
            F ny = n.y * S3 + n.z * .5f, vf = cl(1.15f - fabsf(ny) * 1.3f), tf = cl(ny * 1.4f - .4f);
            F a1 = fbm(qx * 2.7f, wy * 2.7f, wz * 2.7f), a2 = fbm(qx * 10.f + 5, wy * 10.f, wz * 1.0f),
              a3 = fbm(qx * 12.f, wy * 12.f, wz * 12.f + 11);
            F kk = (1 + age * (.24f * a1 + .20f * a3)) * (1 - age * .42f * ss(.05f, .50f, a2) * vf * (1 - .5f * m[14]));
            col = col * max(.2f, kk);
            F g0 = 1 - ss(.02f, .40f, wz + .20f * a1 + .06f * a3);
            F mg = age * g0 * .66f * (.30f + .70f * vf) * (1 - .45f * m[14]);
            col = {mix(col.x, .040f + .02f * a3, mg), mix(col.y, .045f + .02f * a3, mg), mix(col.z, .018f, mg)};
            F ms = age * .55f * ss(.22f, .55f, a1 + .45f * a3) * tf * (1 - m[11]) * (1 - .8f * m[14]);
            col = {mix(col.x, .050f, ms), mix(col.y, .075f, ms), mix(col.z, .016f, ms)};
        }
        Pn[k] = n;
        Pp[k] = {(k % w) / (PX * SS), -(k / w) / (PX * SS), Z[k]};
        Al[k] = {col.x * t.x, col.y * t.y, col.z * t.z};
        Mi[k] = tm[i];
    }
    // ambient occlusion pattern
    const int NS = 16;
    F ox[NS], oy[NS];
    for (int i = 0; i < NS; i++) {
        F r = sqrtf((i + .5f) / NS), a = i * 2.39996f;
        ox[i] = r * cosf(a);
        oy[i] = r * sinf(a);
    }
    F R = .105f * op[17], Rp = R * PX * SS;
    int lx[8], ly[8];
    for (int i = 0; i < 8; i++) {
        F a = i * .7854f;
        lx[i] = (int)roundf(cosf(a) * SS * .75f);
        ly[i] = (int)roundf(sinf(a) * SS * .75f);
    }
    vector<V3> C(w * h);
    vector<F> PCm(w * h, 0.f);
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            int k = y * w + x;
            if (Mi[k] < 0) continue;
            const F *m = M + Mi[k] * NM;
            V3 n = Pn[k], p = Pp[k], al = Al[k];
            F th = hf(x, y, 3) * 6.2832f, ct = cosf(th), st = sinf(th), occ = 0;
            for (int i = 0; i < NS; i++) {
                int X = x + (int)((ox[i] * ct - oy[i] * st) * Rp), Y = y + (int)((ox[i] * st + oy[i] * ct) * Rp);
                if (X < 0 || Y < 0 || X >= w || Y >= h) continue;
                int q = Y * w + X;
                if (Mi[q] < 0) continue;
                V3 d = Pp[q] - p;
                F l = sqrtf(dot(d, d)) + 1e-5f;
                if (l > R * 2.4f) continue;
                occ += cl(dot(n, d) / l - .12f) * (1 - ss(R * .9f, R * 2.4f, l));
            }
            F ao = cl(1 - op[2] * occ * (1.9f / NS) * 1.6f, .12f, 1);
            // curvature: ridges catch light, valleys go dark
            F cav = 0;
            for (int s : {SS / 2 > 0 ? SS / 2 : 1, SS + SS / 2}) {
                F cu = 0;
                int cn = 0;
                auto gn = [&](int dx, int dy, V3 &o) {
                    int X = x + dx, Y = y + dy;
                    if (X < 0 || Y < 0 || X >= w || Y >= h) return false;
                    int q = Y * w + X;
                    if (Mi[q] < 0 || fabsf(Z[q] - Z[k]) > .05f) return false;
                    o = Pn[q];
                    return true;
                };
                V3 a, b;
                if (gn(s, 0, a) && gn(-s, 0, b)) {
                    cu += a.x - b.x;
                    cn++;
                }
                if (gn(0, -s, a) && gn(0, s, b)) {
                    cu += a.y - b.y;
                    cn++;
                }
                if (cn) cav += cu / cn * (s < SS ? .55f : .45f);
            }
            // dark seam where something nearer overlaps
            F line = 0;
            for (int q4 = 0; q4 < 8; q4++) {
                int X = x + lx[q4], Y = y + ly[q4];
                if (X < 0 || Y < 0 || X >= w || Y >= h) continue;
                int q = Y * w + X;
                if (Mi[q] >= 0) {
                    F d = Z[q] - Z[k];
                    if (d > .035f) line += ss(.035f, .12f, d) * .25f;
                }
            }
            line = min(line, 1.f);
            F sx = dot({p.x - hx / PX, p.y + hy / PX, p.z}, la) * sc - u0 + 3, sy = dot({p.x - hx / PX, p.y + hy / PX, p.z}, lb) * sc - v0 + 3,
              sd = dot({p.x - hx / PX, p.y + hy / PX, p.z}, L);
            F lit = 0;
            for (int j = -1; j < 2; j++)
                for (int i = -1; i < 2; i++) {
                    int X = (int)(sx + i * .8f), Y = (int)(sy + j * .8f);
                    if (X < 0 || Y < 0 || X >= sw || Y >= sh) {
                        lit += 1;
                        continue;
                    }
                    lit += SM[Y * sw + X] < sd + .022f ? 1 : 0;
                }
            lit /= 9;
            F nl = dot(n, L), wr = m[18];
            F dif = cl((nl + wr) / (1 + wr));
            dif = mix(dif, ss(op[15], op[16], dif), op[14]);
            F skyk = dot(n, up) * .5f + .5f;
            V3 amb = {mix(.40f, .60f, skyk), mix(.34f, .68f, skyk), mix(.32f, .86f, skyk)};
            V3 key = {1.12f, 1.0f, .82f};
            F ks = op[0], as = op[1];
            F met = m[11];
            V3 c;
            F sh_ = lit;
            c = {al.x * (amb.x * as * ao + key.x * ks * dif * sh_), al.y * (amb.y * as * ao + key.y * ks * dif * sh_),
                 al.z * (amb.z * as * ao + key.z * ks * dif * sh_)};
            V3 vw = {0, 0, 1}, hv = nrm(L + vw);
            F ro = m[12], sp = powf(max(0.f, dot(n, hv)), mix(140.f, 7.f, ro)) * mix(1.6f, .35f, ro) * m[13] * sh_;
            V3 rf = n * (2 * n.z) - vw;
            if (met > 0) {
                V3 e = envm(rf);
                F ab = .35f + .65f * ao;
                V3 mc = {al.x * (e.x * 1.15f * ab + dif * dif * sh_ * .44f * ks), al.y * (e.y * 1.15f * ab + dif * dif * sh_ * .40f * ks),
                         al.z * (e.z * 1.15f * ab + dif * dif * sh_ * .33f * ks)};
                c = c * (1 - met) + mc * met;
                c = c + V3{al.x + .25f, al.y + .25f, al.z + .22f} * (sp * 1.6f * met);
            }
            c = c + V3{1.f, .96f, .88f} * (sp * (1 - met) * .55f);
            F rim = powf(1 - n.z, 2.6f) * cl(-n.x * .75f + n.y * .55f + .15f) * op[4] * m[17] * (.4f + .6f * ao);
            c = c + V3{.62f * (al.x + .12f), .80f * (al.y + .12f), 1.05f * (al.z + .12f)} * rim * 1.7f;
            F cv = cav * op[3];
            c = cv > 0 ? c * (1 + min(cv, .9f) * .85f) : c * (1 + max(cv, -.85f) * .95f);
            c = c * (1 - op[12] * line);
            F hz = (p.y + hy / PX);
            F g = ss(0, op[9], hz);
            c = c * mix(1 - op[10], 1 + op[10] * .35f, g);
            if (m[15] > 0) c = c * (1 - min(1.f, m[15])) + al * (m[15] * 1.3f);
            C[k] = c;
            PCm[k] = m[14];
        }
    // downsample, tone, sharpen, outline
    vector<V3> O(W * H, {0, 0, 0});
    vector<F> Av(W * H, 0), Pc(W * H, 0);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            V3 s = {0, 0, 0};
            F a = 0, pc = 0;
            int id[8], nid = 0;
            F ct[8];
            V3 sm[8];
            F dz[8];
            for (int j = 0; j < SS; j++)
                for (int i = 0; i < SS; i++) {
                    int k = (y * SS + j) * w + x * SS + i;
                    if (Mi[k] < 0) continue;
                    V3 c = C[k];
                    c = {cl(c.x, 0, 1.6f), cl(c.y, 0, 1.6f), cl(c.z, 0, 1.6f)};
                    s = s + c;
                    a++;
                    int q = 0;
                    for (; q < nid; q++)
                        if (id[q] == Mi[k] && fabsf(dz[q] - Z[k]) < .05f) break;
                    if (q == nid) {
                        if (nid < 8) {
                            id[q] = Mi[k];
                            ct[q] = 0;
                            sm[q] = {0, 0, 0};
                            dz[q] = Z[k];
                            nid++;
                        } else
                            q = 7;
                    }
                    sm[q] = sm[q] + c;
                    ct[q]++;
                }
            if (a > 0) {
                int b = 0;
                F bw = 0;
                for (int q = 0; q < nid; q++) {
                    F ww = ct[q] * (M[id[q] * NM + 11] > .5f ? 1.25f : 1.f) * (M[id[q] * NM + 15] > .1f ? 1.5f : 1.f);
                    if (ww > bw) {
                        bw = ww;
                        b = q;
                    }
                }
                V3 dm = sm[b] * (1 / ct[b]);
                s = s * (1 / a);
                s = s * (1 - op[13]) + dm * op[13];
                pc = M[id[b] * NM + 14];
                auto tn = [&](F v) {
                    v = v / (1 + .18f * v) * 1.12f;
                    v = cl(v);
                    return v <= .0031308f ? v * 12.92f : 1.055f * powf(v, 1 / 2.4f) - .055f;
                };
                s = {tn(s.x), tn(s.y), tn(s.z)};
                F l = s.x * .3f + s.y * .59f + s.z * .11f;
                s = V3{l, l, l} + (s - V3{l, l, l}) * op[7];
                s = {(s.x - .42f) * op[8] + .42f, (s.y - .42f) * op[8] + .42f, (s.z - .42f) * op[8] + .42f};
            }
            int k = y * W + x;
            O[k] = s;
            Av[k] = a / (SS * SS);
            Pc[k] = pc;
        }
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            int k = y * W + x;
            uint8_t *o = rgba + k * 4;
            if (Av[k] < .5f) {
                o[0] = o[1] = o[2] = o[3] = 0;
                pcm[k] = 0;
                continue;
            }
            V3 b = {0, 0, 0};
            F n = 0;
            bool ed = false;
            for (int j = -1; j < 2; j++)
                for (int i = -1; i < 2; i++) {
                    int X = x + i, Y = y + j;
                    bool in = X >= 0 && Y >= 0 && X < W && Y < H && Av[Y * W + X] >= .5f;
                    if (!in) {
                        if (i == 0 || j == 0) ed = true;
                        continue;
                    }
                    F q = (i ? 1 : 2) * (j ? 1 : 2);
                    b = b + O[Y * W + X] * q;
                    n += q;
                }
            b = b * (1 / n);
            V3 c = O[k] + (O[k] - b) * op[6];
            if (ed) c = c * (1 - op[5]);
            if (op[11] > .5f) c = {.05f, .05f, .05f};
            F p = ss(.35f, .65f, Pc[k]);
            F l = c.x * .3f + c.y * .59f + c.z * .11f;
            c = c * (1 - p) + V3{l, l, l} * p;
            o[0] = (uint8_t)(cl(c.x) * 255 + .5f);
            o[1] = (uint8_t)(cl(c.y) * 255 + .5f);
            o[2] = (uint8_t)(cl(c.z) * 255 + .5f);
            o[3] = 255;
            pcm[k] = (uint8_t)(p * 255);
        }
    return 0;
}
extern "C" void skin(const F *V, const int *wi, const F *ww, int n, const F *M, F *O) {
    for (int i = 0; i < n; i++) {
        F x = V[i * 3], y = V[i * 3 + 1], z = V[i * 3 + 2], o[3] = {0, 0, 0};
        for (int k = 0; k < 4; k++) {
            F w = ww[i * 4 + k];
            if (w == 0) continue;
            const F *m = M + wi[i * 4 + k] * 12;
            for (int r = 0; r < 3; r++) o[r] += w * (m[r * 4] * x + m[r * 4 + 1] * y + m[r * 4 + 2] * z + m[r * 4 + 3]);
        }
        O[i * 3] = o[0];
        O[i * 3 + 1] = o[1];
        O[i * 3 + 2] = o[2];
    }
}
extern "C" void noise3(const F *V, int n, F f, F sz, F seed, F *o) {
    for (int i = 0; i < n; i++) o[i] = fbm(V[i * 3] * f + seed, V[i * 3 + 1] * f + seed * 1.7f, V[i * 3 + 2] * f * sz - seed);
}
// prims: 0 type(0 round cone,1 ellipsoid,2 rounded box) 1 op(0 union,1 subtract) 2 k ; cone: a3 b3 r1 r2 ; others: c3 r3 R9 round
static F prim(const F *p, V3 q) {
    int t = (int)p[0];
    if (t == 3) return p[6] - (p[3] * q.x + p[4] * q.y + p[5] * q.z);
    if (t == 0) {
        V3 a = {p[3], p[4], p[5]}, b = {p[6], p[7], p[8]};
        F r1 = p[9], r2 = p[10];
        V3 ba = b - a, pa = q - a;
        F l2 = dot(ba, ba);
        if (l2 < 1e-10f) return sqrtf(dot(pa, pa)) - r1;
        F h = cl(dot(pa, ba) / l2);
        V3 d = pa - ba * h;
        return sqrtf(dot(d, d)) - mix(r1, r2, h);
    }
    V3 d = q - V3{p[3], p[4], p[5]};
    V3 l = {p[9] * d.x + p[12] * d.y + p[15] * d.z, p[10] * d.x + p[13] * d.y + p[16] * d.z, p[11] * d.x + p[14] * d.y + p[17] * d.z};
    if (t == 1) {
        F k0 = sqrtf((l.x / p[6]) * (l.x / p[6]) + (l.y / p[7]) * (l.y / p[7]) + (l.z / p[8]) * (l.z / p[8]));
        V3 g = {l.x / (p[6] * p[6]), l.y / (p[7] * p[7]), l.z / (p[8] * p[8])};
        F k1 = sqrtf(dot(g, g));
        if (k1 < 1e-6f) return -min(p[6], min(p[7], p[8]));
        return k0 * (k0 - 1) / k1;
    }
    F r = p[18];
    V3 s = {fabsf(l.x) - p[6] + r, fabsf(l.y) - p[7] + r, fabsf(l.z) - p[8] + r};
    V3 m = {max(s.x, 0.f), max(s.y, 0.f), max(s.z, 0.f)};
    return sqrtf(dot(m, m)) + min(max(s.x, max(s.y, s.z)), 0.f) - r;
}
enum { NP = 20 };
static F field(const F *P, int n, V3 q) {
    F d = 1e3f;
    for (int i = 0; i < n; i++) {
        const F *p = P + i * NP;
        F e = prim(p, q), k = p[2];
        if ((int)p[1] == 1) {
            e = -e;
            if (k <= 0) {
                d = max(d, e);
            } else {
                F h = max(k - fabsf(d - e), 0.f) / k;
                d = max(d, e) + h * h * k * .25f;
            }
        } else if (k <= 0)
            d = min(d, e);
        else {
            F h = max(k - fabsf(d - e), 0.f) / k;
            d = min(d, e) - h * h * k * .25f;
        }
    }
    return d;
}
extern "C" void sdfgrid(const F *P, int n, const F *o, F st, int nx, int ny, int nz, F *out) {
    for (int i = 0; i < nx; i++)
        for (int j = 0; j < ny; j++)
            for (int k = 0; k < nz; k++) out[(i * ny + j) * nz + k] = field(P, n, {o[0] + i * st, o[1] + j * st, o[2] + k * st});
}
extern "C" void sdfeach(const F *P, int n, const F *V, int m, F *out) {
    for (int i = 0; i < m; i++)
        for (int j = 0; j < n; j++) out[i * n + j] = prim(P + j * NP, {V[i * 3], V[i * 3 + 1], V[i * 3 + 2]});
}
