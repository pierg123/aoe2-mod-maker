// writes .sld sprites (blocks of 4 by 4 pixels, BC1 for pictures, BC4 for shadow and player color) and draws shadows on the ground.
// The layout of the file is described by the openage project: github.com/SFTtech/openage, doc/media/sld-files.md
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cmath>
using namespace std;
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
static u16 to565(const u8 *c) { return ((c[0] * 31 + 127) / 255) << 11 | ((c[1] * 63 + 127) / 255) << 5 | ((c[2] * 31 + 127) / 255); }
static void un(u16 c, int *o) {
    o[0] = (c >> 11) * 255 / 31;
    o[1] = ((c >> 5) & 63) * 255 / 63;
    o[2] = (c & 31) * 255 / 31;
}
static bool bc1(const u8 *p, int st, u8 *out) { // p rgba, stride bytes; alpha 1 bit
    u8 px[16][4];
    bool op[16];
    int no = 0;
    for (int y = 0; y < 4; y++)
        for (int x = 0; x < 4; x++) {
            const u8 *s = p + y * st + x * 4;
            memcpy(px[y * 4 + x], s, 4);
            op[y * 4 + x] = s[3] > 127;
            no += op[y * 4 + x];
        }
    if (!no) return false;
    bool full = no == 16;
    u16 cs[16];
    int n = 0;
    for (int i = 0; i < 16; i++)
        if (op[i]) {
            u16 c = to565(px[i]);
            bool f = false;
            for (int k = 0; k < n; k++) f |= cs[k] == c;
            if (!f) cs[n++] = c;
        }
    long best = 1L << 60;
    u16 b0 = 0, b1 = 0;
    u32 bi = 0;
    for (int a = 0; a < n; a++)
        for (int b = (n == 1 ? a : a + 1); b < n; b++)
            for (int hi = 0; hi < ((full && cs[a] != cs[b]) ? 2 : 1); hi++) {
                u16 c0 = hi ? max(cs[a], cs[b]) : min(cs[a], cs[b]), c1 = hi ? min(cs[a], cs[b]) : max(cs[a], cs[b]);
                int A[3], Z[3], T[4][3];
                un(c0, A);
                un(c1, Z);
                for (int k = 0; k < 3; k++) {
                    T[0][k] = A[k];
                    T[1][k] = Z[k];
                    if (hi) {
                        T[2][k] = (2 * A[k] + Z[k]) / 3;
                        T[3][k] = (A[k] + 2 * Z[k]) / 3;
                    } else {
                        T[2][k] = (A[k] + Z[k]) / 2;
                    }
                }
                int nt = hi ? 4 : 3;
                long er = 0;
                u32 ix = 0;
                for (int i = 0; i < 16 && er < best; i++) {
                    int bk = 3;
                    if (op[i]) {
                        long bd = 1L << 60;
                        for (int t = 0; t < nt; t++) {
                            long d = 0;
                            for (int k = 0; k < 3; k++) {
                                long q = px[i][k] - T[t][k];
                                d += q * q * (k == 1 ? 2 : 1);
                            }
                            if (d < bd) {
                                bd = d;
                                bk = t;
                            }
                        }
                        er += bd;
                    }
                    ix |= (u32)bk << (2 * i);
                }
                if (er < best) {
                    best = er;
                    b0 = c0;
                    b1 = c1;
                    bi = ix;
                }
            }
    memcpy(out, &b0, 2);
    memcpy(out + 2, &b1, 2);
    memcpy(out + 4, &bi, 4);
    return true;
}
static bool bc4(const u8 *p, int st, u8 *out) {
    u8 v[16];
    int hi = 0, lo = 255;
    for (int y = 0; y < 4; y++)
        for (int x = 0; x < 4; x++) {
            v[y * 4 + x] = p[y * st + x];
            hi = max(hi, (int)v[y * 4 + x]);
            lo = min(lo, (int)v[y * 4 + x]);
        }
    if (!hi) return false;
    int T[8];
    T[0] = hi;
    T[1] = lo;
    int nt = 2;
    if (hi > lo) {
        for (int i = 1; i < 7; i++) T[i + 1] = ((7 - i) * hi + i * lo) / 7;
        nt = 8;
    } else
        nt = 1;
    uint64_t ix = 0;
    for (int i = 0; i < 16; i++) {
        int b = 0, bd = 999;
        for (int t = 0; t < nt; t++) {
            int d = abs(T[t] - v[i]);
            if (d < bd) {
                bd = d;
                b = t;
            }
        }
        ix |= (uint64_t)b << (3 * i);
    }
    out[0] = hi;
    out[1] = lo;
    for (int k = 0; k < 6; k++) out[2 + k] = (ix >> (8 * k)) & 255;
    return true;
}
typedef vector<u8> V;
typedef V V8;
static void pu(V &o, const void *p, size_t n) {
    const u8 *q = (const u8 *)p;
    o.insert(o.end(), q, q + n);
}
static void masklayer(V &o, const vector<u8> &has, const vector<u8> &dat, int bw, int bh, bool click) { // which pixels the mouse can hit
    vector<u16> m(bw * bh, 0);
    for (int i = 0; click && i < bw * bh; i++)
        if (has[i]) {
            u16 a, b;
            u32 ix;
            memcpy(&a, &dat[i * 8], 2);
            memcpy(&b, &dat[i * 8 + 2], 2);
            memcpy(&ix, &dat[i * 8 + 4], 4);
            if (a > b)
                m[i] = 0xffff;
            else
                for (int j = 0; j < 16; j++)
                    if (((ix >> (2 * j)) & 3) != 3) m[i] |= 1 << j;
        }
    V rows;
    vector<u16> off;
    for (int r = 0; r < bh; r++) {
        off.push_back((u16)rows.size());
        const u16 *w = &m[r * bw];
        u16 last = 0;
        int x = 0;
        while (x < bw) {
            int n = 0;
            while (x + n < bw && w[x + n] == last && n < 127) n++;
            if (n) {
                rows.push_back(n);
                x += n;
                continue;
            }
            int y = x;
            vector<u16> lit;
            while (y < bw && lit.size() < 127 && w[y] != last) {
                lit.push_back(w[y]);
                last = w[y];
                y++;
            }
            rows.push_back(128 | lit.size());
            for (u16 v : lit) {
                rows.push_back(v & 255);
                rows.push_back(v >> 8);
            }
            x = y;
        }
    }
    u32 len = 4 + 2 + 2 * bh + rows.size();
    pu(o, &len, 4);
    u16 five = 5;
    pu(o, &five, 2);
    pu(o, off.data(), 2 * bh);
    pu(o, rows.data(), rows.size());
    while (o.size() % 4) o.push_back(0);
}
static vector<u8> gHas, gDat;
template <class F> static void layer(V &o, const V &head, int x1, int y1, int x2, int y2, F enc) {
    V cm, bl;
    int nb = ((x2 - x1) / 4) * ((y2 - y1) / 4), bw = (x2 - x1) / 4, i = 0;
    vector<u8> has(nb), dat(nb * 8);
    for (int k = 0; k < nb; k++) has[k] = enc(x1 + (k % bw) * 4, y1 + (k / bw) * 4, &dat[k * 8]);
    if (head.size() == 10 && head[8] == 0 && gHas.empty()) {
        gHas = has;
        gDat = dat;
    }
    u16 nc = 0;
    while (i < nb) {
        int s = 0;
        while (i < nb && !has[i] && s < 255) {
            s++;
            i++;
        }
        int n = 0;
        while (i < nb && has[i] && n < 255) {
            pu(bl, &dat[i * 8], 8);
            n++;
            i++;
        }
        cm.push_back(s);
        cm.push_back(n);
        nc++;
    }
    u32 len = 4 + head.size() + 2 + cm.size() + bl.size();
    pu(o, &len, 4);
    pu(o, head.data(), head.size());
    pu(o, &nc, 2);
    pu(o, cm.data(), cm.size());
    pu(o, bl.data(), bl.size());
    while (o.size() % 4) o.push_back(0);
}
static void box(const u8 *m, int ch, int off, int W, int H, int thr, int *b) {
    int x1 = W, y1 = H, x2 = -1, y2 = -1;
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++)
            if (m[(y * W + x) * ch + off] > thr) {
                x1 = min(x1, x);
                x2 = max(x2, x);
                y1 = min(y1, y);
                y2 = max(y2, y);
            }
    if (x2 < 0) {
        b[0] = W / 2 / 4 * 4;
        b[1] = H / 2 / 4 * 4;
        b[2] = b[0] + 4;
        b[3] = b[1] + 4;
        return;
    }
    b[0] = x1 / 4 * 4;
    b[1] = y1 / 4 * 4;
    b[2] = x2 / 4 * 4 + 4;
    b[3] = y2 / 4 * 4 + 4;
}
static V hd(int *b, int f) {
    V h;
    u16 q[4] = {(u16)b[0], (u16)b[1], (u16)b[2], (u16)b[3]};
    pu(h, q, 8);
    h.push_back(f);
    h.push_back(1);
    return h;
}
extern "C" int encode_sld(const u8 *rgba, const u8 *sh, const u8 *pc, int n, int W, int H, int hx, int hy, int extra, int click, const char *path) {
    V o;
    u16 h0[4] = {4, (u16)(n + (extra ? 1 : 0)), 0, 16};
    u32 q = 255;
    pu(o, "SLDX", 4);
    pu(o, h0, 8);
    pu(o, &q, 4);
    for (int f = 0; f < n + (extra ? 1 : 0); f++) {
        int g = f < n ? f : 0;
        const u8 *m = rgba + (size_t)g * W * H * 4, *s = sh + (size_t)g * W * H, *p = pc ? pc + (size_t)g * W * H : 0;
        u16 c[2] = {(u16)W, (u16)H};
        int16_t c2[2] = {(int16_t)hx, (int16_t)hy};
        pu(o, c, 4);
        pu(o, c2, 4);
        o.push_back(p ? 23 : 7);
        o.push_back(0);
        u16 id = f;
        pu(o, &id, 2);
        gHas.clear();
        int bm[4], bs[4];
        box(m, 4, 3, W, H, 127, bm);
        box(s, 1, 0, W, H, 3, bs);
        layer(o, hd(bm, 0), bm[0], bm[1], bm[2], bm[3], [&](int x, int y, u8 *d) { return bc1(m + (y * W + x) * 4, W * 4, d); });
        layer(o, hd(bs, 1), bs[0], bs[1], bs[2], bs[3], [&](int x, int y, u8 *d) { return bc4(s + y * W + x, W, d); });
        masklayer(o, gHas, gDat, (bm[2] - bm[0]) / 4, (bm[3] - bm[1]) / 4, click != 0);
        if (p) {
            V h2(2, 1);
            layer(o, h2, bm[0], bm[1], bm[2], bm[3], [&](int x, int y, u8 *d) { return bc4(p + y * W + x, W, d); });
        }
    }
    FILE *F = fopen(path, "wb");
    if (!F) return -1;
    fwrite(o.data(), 1, o.size(), F);
    fclose(F);
    return (int)o.size();
}
// The shadow that a figure throws on the ground: turns it, lays it flat, covers the ground with its triangles and softens the edge.
// A fine figure has many more triangles than the shadow has points, so a triangle whose points are all covered already is left out.
extern "C" void ground(const float *V, int nv, const int *T, int nt, float c, float s, float sx, float sy, int W, int H, float hx, float hy, float PX, int ss,
                       float op, u8 *out) {
    int w = W * ss, h = H * ss;
    vector<float> X(nv), Y(nv);
    for (int i = 0; i < nv; i++) {
        float x = V[i * 3] * c - V[i * 3 + 1] * s, y = V[i * 3] * s + V[i * 3 + 1] * c, z = max(V[i * 3 + 2], 0.f);
        X[i] = (hx + PX * (x + z * sx)) * ss;
        Y[i] = (hy - PX * .5f * (y + z * sy)) * ss;
    }
    V8 b(w * h, 0);
    for (int t = 0; t < nt; t++) {
        const int *q = T + t * 3;
        float x0 = X[q[0]], y0 = Y[q[0]], x1 = X[q[1]], y1 = Y[q[1]], x2 = X[q[2]], y2 = Y[q[2]];
        int a = max(0, (int)floorf(min(x0, min(x1, x2)))), e = min(w - 1, (int)ceilf(max(x0, max(x1, x2)))), f = max(0, (int)floorf(min(y0, min(y1, y2)))),
            d = min(h - 1, (int)ceilf(max(y0, max(y1, y2))));
        int open = 0;
        for (int y = f; y <= d; y++)
            for (int x = a; x <= e; x++) open += !b[y * w + x];
        if (!open) continue;
        float ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
        if (fabsf(ar) < 1e-6f) continue;
        if (ar < 0) {
            swap(x1, x2);
            swap(y1, y2);
        }
        for (int y = f; y <= d; y++)
            for (int x = a; x <= e; x++) {
                float px = x + .5f, py = y + .5f;
                if ((x1 - x0) * (py - y0) - (y1 - y0) * (px - x0) >= -.5f && (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1) >= -.5f &&
                    (x0 - x2) * (py - y2) - (y0 - y2) * (px - x2) >= -.5f)
                    b[y * w + x] = 1;
            }
    }
    vector<int> o((W + 2) * (H + 2), 0); // with an empty edge all around
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            int n = 0;
            for (int j = 0; j < ss; j++)
                for (int i = 0; i < ss; i++) n += b[(y * ss + j) * w + x * ss + i];
            o[(y + 1) * (W + 2) + x + 1] = n * 255 / (ss * ss);
        }
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            const int *p = &o[(y + 1) * (W + 2) + x + 1], r = W + 2;
            float v = (p[0] * 4 + (p[-r] + p[r] + p[-1] + p[1]) * 2 + p[-r - 1] + p[r + 1] + p[-r + 1] + p[r - 1]) / 16.f * op / 255;
            out[y * W + x] = v < 4 ? 0 : (u8)v;
        }
}
