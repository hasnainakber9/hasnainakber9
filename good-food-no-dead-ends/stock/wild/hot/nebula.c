// Volumetric nebula ray marcher. The cloud lives in a cube of space that repeats in every direction, so flying along
// a whole-number vector of that cube returns the camera to an identical view: the loop has no join.
// gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC nebula.c -o nebula.so -lm
#include <math.h>
#include <stddef.h>
#define C 4
typedef const float* restrict V;
static inline void tap(V v, int n, float x, float y, float z, float* o) {          // trilinear, wrapping; n is a power of two; x,y,z in cells of the cube
    x = (x - floorf(x)) * n; y = (y - floorf(y)) * n; z = (z - floorf(z)) * n;
    int m = n - 1, i = (int)x, j = (int)y, k = (int)z; float a = x - i, b = y - j, c = z - k; i &= m; j &= m; k &= m;
    int i1 = (i + 1) & m, j1 = (j + 1) & m, k1 = (k + 1) & m;
    #define AT(p, q, r) (v + (((size_t)(p) * n + (q)) * n + (r)) * C)
    const float *p000 = AT(i,j,k), *p001 = AT(i,j,k1), *p010 = AT(i,j1,k), *p011 = AT(i,j1,k1), *p100 = AT(i1,j,k), *p101 = AT(i1,j,k1), *p110 = AT(i1,j1,k), *p111 = AT(i1,j1,k1);
    float w000=(1-a)*(1-b)*(1-c), w001=(1-a)*(1-b)*c, w010=(1-a)*b*(1-c), w011=(1-a)*b*c, w100=a*(1-b)*(1-c), w101=a*(1-b)*c, w110=a*b*(1-c), w111=a*b*c;
    for (int q = 0; q < C; q++) o[q] = p000[q]*w000 + p001[q]*w001 + p010[q]*w010 + p011[q]*w011 + p100[q]*w100 + p101[q]*w101 + p110[q]*w110 + p111[q]*w111;
}
static inline float tap1(V v, int n, float x, float y, float z) {                    // the same for the small single-channel detail cube
    x = (x - floorf(x)) * n; y = (y - floorf(y)) * n; z = (z - floorf(z)) * n;
    int m = n - 1, i = (int)x, j = (int)y, k = (int)z; float a = x - i, b = y - j, c = z - k; i &= m; j &= m; k &= m;
    int i1 = (i + 1) & m, j1 = (j + 1) & m, k1 = (k + 1) & m;
    #define A1(p, q, r) v[((size_t)(p) * n + (q)) * n + (r)]
    float p = (A1(i,j,k)*(1-c) + A1(i,j,k1)*c)*(1-b) + (A1(i,j1,k)*(1-c) + A1(i,j1,k1)*c)*b, q = (A1(i1,j,k)*(1-c) + A1(i1,j,k1)*c)*(1-b) + (A1(i1,j1,k)*(1-c) + A1(i1,j1,k1)*c)*b;
    return p * (1 - a) + q * a;
}
static inline float sst(float a, float b, float x) { x = (x - a) / (b - a); x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }

// vol: n^3 x 4 = structure, (free), colour, starlight. dv: dn^3 fine detail, used at two scales. pal: 5 colours x 3. pos: camera, in cubes. M: right, up, forward (rows).
void render(const float* vol, int n, const float* dv, int dn, int W, int H, const double* pos, const float* M, float tanh_, const float* pal, const float* prm, int frame, float* out) {
    float thr = prm[0], dens = prm[1], gain = prm[2], far_ = prm[3], glowk = prm[4], detail = prm[5];
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float u = ((x + 0.5f) / W * 2 - 1) * tanh_ * W / H, v = (1 - (y + 0.5f) / H * 2) * tanh_;
        float dx = M[0]*u + M[3]*v + M[6], dy = M[1]*u + M[4]*v + M[7], dz = M[2]*u + M[5]*v + M[8], l = 1 / sqrtf(dx*dx + dy*dy + dz*dz); dx *= l; dy *= l; dz *= l;
        float ign = 52.9829189f * (float)fmod(0.06711056 * (x + 5.588238 * (frame % 64)) + 0.00583715 * (y + 5.588238 * (frame % 64)), 1.0); ign -= floorf(ign);
        float T = 1, r = 0, g = 0, b = 0, s = 0.03f; float ds = 0.010f; s += ds * ign;
        while (s < far_ && T > 0.015f) {
            ds = 0.006f + 0.012f * s;
            float X = (float)(pos[0]) + dx * s, Y = (float)(pos[1]) + dy * s, Z = (float)(pos[2]) + dz * s, q[4];
            tap(vol, n, X, Y, Z, q);
            float near_ = sst(0.03f, 0.42f, s), fade = near_ * (1 - sst(far_ * 0.55f, far_, s));
            float d = q[0] - thr, glow = q[3]; if (d < -detail - 0.07f) ds *= 1.8f;      // stride through clear space
            if (d > -detail && fade > 0) {
                float det = tap1(dv, dn, X * 4 + 0.31f, Y * 4 + 0.17f, Z * 4 + 0.73f) * (1 - 0.55f * sst(0.5f, 1.5f, s));
                if (s < 0.8f) det += 0.45f * tap1(dv, dn, X * 13 + 0.11f, Y * 13 + 0.57f, Z * 13 + 0.29f) * (1 - sst(0.35f, 0.8f, s));
                d += detail * det; d = d > 0 ? d : 0; d = d / (d + 0.35f) * 1.35f;
                float sig = d * dens * fade, a = 1 - expf(-sig * ds);
                float c = q[2] * 4; c = c < 0 ? 0 : c > 3.999f ? 3.999f : c; int k = (int)c; float f = c - k; const float *p = pal + 3 * k;
                float lit = gain * (0.030f + 1.5f * glow * glow) * (0.35f + 0.65f * (1 - sst(0.35f, 1.1f, d)));      // dense cores turn to dust and darken
                r += T * a * lit * (p[0] * (1 - f) + p[3] * f); g += T * a * lit * (p[1] * (1 - f) + p[4] * f); b += T * a * lit * (p[2] * (1 - f) + p[5] * f);
                T *= 1 - a;
            }
            float gl = glowk * glow * glow * ds * fade * T;                                                   // thin light around the young stars
            r += gl * pal[12]; g += gl * pal[13]; b += gl * pal[14];
            s += ds;
        }
        float* o = out + ((size_t)y * W + x) * 4; o[0] = r; o[1] = g; o[2] = b; o[3] = T;
    }
}
