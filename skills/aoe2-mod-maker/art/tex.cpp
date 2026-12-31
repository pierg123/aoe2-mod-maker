#include <cmath>
#include <cstdint>
#include <algorithm>
using namespace std;
typedef float F;
static inline F cl(F x, F a, F b) { return x < a ? a : x > b ? b : x; }
// tapered strokes, wrapping at the sheet's edge: x,y,angle,length,width,bend,r,g,b,alpha
extern "C" void strokes(F *im, int N, const F *P, int n) {
    for (int i = 0; i < n; i++) {
        const F *p = P + i * 10;
        F ca = cosf(p[2]), sa = sinf(p[2]);
        int st = (int)(p[3] * 1.4f) + 2;
        for (int k = 0; k < st; k++) {
            F u = (F)k / st;
            F bx = p[0] + ca * p[3] * u - sa * p[5] * u * u, by = p[1] + sa * p[3] * u + ca * p[5] * u * u;
            F w = p[4] * (1 - u * u * .9f) * .5f;
            int R = (int)ceilf(w + 1);
            for (int dy = -R; dy <= R; dy++)
                for (int dx = -R; dx <= R; dx++) {
                    F X = floorf(bx) + dx + .5f - bx, Y = floorf(by) + dy + .5f - by;
                    F d = sqrtf(X * X + Y * Y);
                    F a = cl(w + .5f - d, 0, 1) * p[9] * .62f;
                    if (a <= 0) continue;
                    int x = ((int)floorf(bx) + dx) % N, y = ((int)floorf(by) + dy) % N;
                    if (x < 0) x += N;
                    if (y < 0) y += N;
                    F *q = im + (y * N + x) * 3;
                    F sh = .72f + .42f * u;
                    for (int c = 0; c < 3; c++) q[c] += (p[6 + c] * sh - q[c]) * a;
                }
        }
    }
}
// flowers / rosettes: x,y,radius,petals,phase,depth,r,g,b,cr,cg,cb,core
extern "C" void petals(F *im, int N, const F *P, int n) {
    for (int i = 0; i < n; i++) {
        const F *p = P + i * 13;
        int R = (int)ceilf(p[2]) + 2;
        for (int dy = -R; dy <= R; dy++)
            for (int dx = -R; dx <= R; dx++) {
                F X = dx - (p[0] - floorf(p[0])), Y = dy - (p[1] - floorf(p[1]));
                F d = sqrtf(X * X + Y * Y), t = atan2f(Y, X) * p[3] + p[4];
                F r = p[2] * (1 - p[5] + p[5] * fabsf(cosf(t * .5f)));
                int x = ((int)floorf(p[0]) + dx) % N, y = ((int)floorf(p[1]) + dy) % N;
                if (x < 0) x += N;
                if (y < 0) y += N;
                F *q = im + (y * N + x) * 3;
                F s = cl(p[2] + 1.5f - sqrtf((X - 2) * (X - 2) + (Y - 2) * (Y - 2)), 0, 1) * .30f;
                for (int c = 0; c < 3; c++) q[c] *= 1 - s;
                F a = cl(r + .5f - d, 0, 1);
                if (a > 0) {
                    F l = (.70f + .42f * cl(d / p[2], 0, 1)) * (.90f + .22f * cl((-X - Y) / p[2] * .7f + .3f, 0, 1));
                    for (int c = 0; c < 3; c++) q[c] += (p[6 + c] * l - q[c]) * a;
                }
                a = cl(p[12] + .5f - d, 0, 1);
                if (a > 0)
                    for (int c = 0; c < 3; c++) q[c] += (p[9 + c] - q[c]) * a;
            }
    }
}
static uint16_t q565(const F *c) {
    int r = (int)(cl(c[0], 0, 255) * 31 / 255 + .5f), g = (int)(cl(c[1], 0, 255) * 63 / 255 + .5f), b = (int)(cl(c[2], 0, 255) * 31 / 255 + .5f);
    return r << 11 | g << 5 | b;
}
static void u565(uint16_t v, F *c) {
    c[0] = (v >> 11) * 255.f / 31;
    c[1] = ((v >> 5) & 63) * 255.f / 63;
    c[2] = (v & 31) * 255.f / 31;
}
static void blk(const F (*c)[3], uint8_t *o) {
    F m[3] = {0, 0, 0};
    for (int i = 0; i < 16; i++)
        for (int k = 0; k < 3; k++) m[k] += c[i][k] / 16;
    F C[6] = {0};
    for (int i = 0; i < 16; i++) {
        F d[3] = {c[i][0] - m[0], c[i][1] - m[1], c[i][2] - m[2]};
        C[0] += d[0] * d[0];
        C[1] += d[0] * d[1];
        C[2] += d[0] * d[2];
        C[3] += d[1] * d[1];
        C[4] += d[1] * d[2];
        C[5] += d[2] * d[2];
    }
    F v[3] = {.6f, .7f, .4f};
    for (int it = 0; it < 6; it++) {
        F a = C[0] * v[0] + C[1] * v[1] + C[2] * v[2], b = C[1] * v[0] + C[3] * v[1] + C[4] * v[2], d = C[2] * v[0] + C[4] * v[1] + C[5] * v[2];
        F l = sqrtf(a * a + b * b + d * d) + 1e-9f;
        v[0] = a / l;
        v[1] = b / l;
        v[2] = d / l;
    }
    F lo = 1e9, hi = -1e9;
    for (int i = 0; i < 16; i++) {
        F t = (c[i][0] - m[0]) * v[0] + (c[i][1] - m[1]) * v[1] + (c[i][2] - m[2]) * v[2];
        lo = min(lo, t);
        hi = max(hi, t);
    }
    F in = (hi - lo) / 16;
    lo += in;
    hi -= in;
    F e0[3], e1[3];
    for (int k = 0; k < 3; k++) {
        e0[k] = m[k] + v[k] * hi;
        e1[k] = m[k] + v[k] * lo;
    }
    uint16_t a = q565(e0), b = q565(e1);
    if (a < b) swap(a, b);
    uint32_t ix = 0;
    if (a != b) {
        F p[4][3];
        u565(a, p[0]);
        u565(b, p[1]);
        for (int k = 0; k < 3; k++) {
            p[2][k] = (2 * p[0][k] + p[1][k]) / 3;
            p[3][k] = (p[0][k] + 2 * p[1][k]) / 3;
        }
        for (int i = 0; i < 16; i++) {
            int bj = 0;
            F bd = 1e9;
            for (int j = 0; j < 4; j++) {
                F d = 0;
                for (int k = 0; k < 3; k++) {
                    F q = c[i][k] - p[j][k];
                    d += q * q;
                }
                if (d < bd) {
                    bd = d;
                    bj = j;
                }
            }
            ix |= (uint32_t)bj << (2 * i);
        }
    }
    o[0] = a & 255;
    o[1] = a >> 8;
    o[2] = b & 255;
    o[3] = b >> 8;
    o[4] = ix;
    o[5] = ix >> 8;
    o[6] = ix >> 16;
    o[7] = ix >> 24;
}
extern "C" void bc1(const F *im, int W, int H, uint8_t *o) {
    for (int y = 0; y < H; y += 4)
        for (int x = 0; x < W; x += 4) {
            F c[16][3];
            for (int j = 0; j < 4; j++)
                for (int i = 0; i < 4; i++)
                    for (int k = 0; k < 3; k++) c[j * 4 + i][k] = im[((y + j) * W + x + i) * 3 + k];
            blk(c, o);
            o += 8;
        }
}
extern "C" void bc3(const F *im, const F *al, int W, int H, uint8_t *o) {
    for (int y = 0; y < H; y += 4)
        for (int x = 0; x < W; x += 4) {
            F lo = 255, hi = 0, A[16];
            F c[16][3];
            F mm[3] = {0, 0, 0};
            F mw = 0;
            for (int j = 0; j < 4; j++)
                for (int i = 0; i < 4; i++) {
                    A[j * 4 + i] = al[(y + j) * W + x + i];
                    lo = min(lo, A[j * 4 + i]);
                    hi = max(hi, A[j * 4 + i]);
                    for (int k = 0; k < 3; k++) c[j * 4 + i][k] = im[((y + j) * W + x + i) * 3 + k];
                }
            uint8_t a0 = (uint8_t)(hi + .5f), a1 = (uint8_t)(lo + .5f);
            o[0] = a0;
            o[1] = a1;
            uint64_t ix = 0;
            if (a0 > a1)
                for (int i = 0; i < 16; i++) {
                    int bj = 0;
                    F bd = 1e9;
                    for (int j = 0; j < 8; j++) {
                        F v = j == 0 ? a0 : j == 1 ? a1 : ((8 - j) * a0 + (j - 1) * a1) / 7.f;
                        F d = fabsf(v - A[i]);
                        if (d < bd) {
                            bd = d;
                            bj = j;
                        }
                    }
                    ix |= (uint64_t)bj << (3 * i);
                }
            for (int k = 0; k < 6; k++) o[2 + k] = ix >> (8 * k);
            blk(c, o + 8);
            o += 16;
        }
}
