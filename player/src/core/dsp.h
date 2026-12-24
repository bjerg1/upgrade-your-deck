/* Small DSP building blocks: biquads, state-variable filter, delay lines,
 * a feedback-delay-network reverb. All original code; the biquad formulas are
 * the textbook bilinear-transform designs (RBJ cookbook), the SVF is the
 * trapezoidal-integrator form. */
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float db2lin(float db) { return powf(10.f, db * 0.05f); }
static inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
/* tanh-like soft clip, exact enough for |x| < 3, hard limit beyond */
static inline float softclip(float x)
{
    if (x > 3.f) return 1.f;
    if (x < -3.f) return -1.f;
    return x * (27.f + x * x) / (27.f + 9.f * x * x);
}

/* ---- biquad (transposed direct form II) ---- */
typedef struct { float b0, b1, b2, a1, a2; } BqCoef;
typedef struct { float z1, z2; } BqState;
enum { BQ_LP, BQ_HP, BQ_AP, BQ_BP };

static inline float bq_run(const BqCoef *c, BqState *s, float x)
{
    float y = c->b0 * x + s->z1;
    s->z1 = c->b1 * x - c->a1 * y + s->z2;
    s->z2 = c->b2 * x - c->a2 * y;
    return y;
}

static inline void bq_design(BqCoef *c, int type, double fs, double f, double q)
{
    double w0 = 2 * M_PI * f / fs, cw = cos(w0), sw = sin(w0), al = sw / (2 * q);
    double a0 = 1 + al, a1 = -2 * cw, a2 = 1 - al, b0, b1, b2;
    switch (type) {
    case BQ_LP: b0 = (1 - cw) / 2; b1 = 1 - cw; b2 = b0; break;
    case BQ_HP: b0 = (1 + cw) / 2; b1 = -(1 + cw); b2 = b0; break;
    case BQ_AP: b0 = 1 - al; b1 = -2 * cw; b2 = 1 + al; break;
    default:    b0 = al; b1 = 0; b2 = -al; break;
    }
    c->b0 = (float)(b0 / a0); c->b1 = (float)(b1 / a0); c->b2 = (float)(b2 / a0);
    c->a1 = (float)(a1 / a0); c->a2 = (float)(a2 / a0);
}

/* ---- state-variable filter, trapezoidal integration (stable under fast sweeps) ---- */
typedef struct { float g, k, a1, a2, a3; } SvfCoef;
typedef struct { float ic1, ic2; } Svf;

static inline void svf_coef(SvfCoef *c, float fs, float fc, float q)
{
    fc = clampf(fc, 10.f, fs * 0.45f);
    c->g = tanf((float)M_PI * fc / fs);
    c->k = 1.f / q;
    c->a1 = 1.f / (1.f + c->g * (c->g + c->k));
    c->a2 = c->g * c->a1;
    c->a3 = c->g * c->a2;
}

static inline void svf_run(const SvfCoef *c, Svf *s, float x, float *lp, float *bp, float *hp)
{
    float v3 = x - s->ic2;
    float v1 = c->a1 * s->ic1 + c->a2 * v3;
    float v2 = s->ic2 + c->a2 * s->ic1 + c->a3 * v3;
    s->ic1 = 2.f * v1 - s->ic1;
    s->ic2 = 2.f * v2 - s->ic2;
    *lp = v2; *bp = v1; *hp = x - c->k * v1 - v2;
}

/* ---- mono delay line, power-of-two buffer ---- */
typedef struct { float *buf; uint32_t mask, w; } Delay;

static inline void dl_init(Delay *d, uint32_t min_len)
{
    uint32_t n = 1;
    while (n < min_len + 4) n <<= 1;
    d->buf = (float *)calloc(n, sizeof(float));
    d->mask = n - 1;
    d->w = 0;
}
static inline void dl_clear(Delay *d) { memset(d->buf, 0, (d->mask + 1) * sizeof(float)); }
static inline void dl_push(Delay *d, float x) { d->buf[d->w & d->mask] = x; d->w++; }
/* x[n - D] when called before pushing x[n]; D >= 1, fractional, linear interp */
static inline float dl_read(const Delay *d, float D)
{
    uint32_t i = (uint32_t)D;
    float f = D - (float)i;
    float a = d->buf[(d->w - i) & d->mask];
    float b = d->buf[(d->w - i - 1) & d->mask];
    return a + (b - a) * f;
}
static inline float dl_max(const Delay *d) { return (float)(d->mask - 2); }

/* ---- Schroeder allpass for diffusion ---- */
typedef struct { float *buf; uint32_t len, pos; float g; } Allpass;

static inline void ap_init(Allpass *a, uint32_t len, float g)
{
    a->buf = (float *)calloc(len, sizeof(float));
    a->len = len; a->pos = 0; a->g = g;
}
static inline float ap_run(Allpass *a, float x)
{
    float d = a->buf[a->pos];
    float w = x + a->g * d;
    a->buf[a->pos] = w;
    if (++a->pos == a->len) a->pos = 0;
    return d - a->g * w;
}

/* ---- 8-line feedback delay network reverb, Householder mixing ---- */
#define FDN_N 8
typedef struct {
    float *buf[FDN_N];
    uint32_t len[FDN_N], pos[FDN_N];
    float g[FDN_N], lp[FDN_N];
    float damp, fs, rt60;
    Allpass ap[4];
    BqCoef lc, hc;              /* send low-cut / high-cut: no bass mud, no fizz */
    BqState lcs[2], hcs[2];
    Delay pre[2];               /* pre-delay keeps the dry transient clear */
    float pre_n;
} Fdn;

void fdn_init(Fdn *f, float fs, float size);
void fdn_set(Fdn *f, float rt60, float damp);
void fdn_clear(Fdn *f);
/* stereo in, stereo out (wet only) */
static inline void fdn_run(Fdn *f, float inl, float inr, float *outl, float *outr)
{
    float y[FDN_N], s = 0.f, m, n;
    inl = bq_run(&f->hc, &f->hcs[0], bq_run(&f->lc, &f->lcs[0], inl));
    inr = bq_run(&f->hc, &f->hcs[1], bq_run(&f->lc, &f->lcs[1], inr));
    m = dl_read(&f->pre[0], f->pre_n); dl_push(&f->pre[0], inl);
    n = dl_read(&f->pre[1], f->pre_n); dl_push(&f->pre[1], inr);
    m = ap_run(&f->ap[1], ap_run(&f->ap[0], m));
    n = ap_run(&f->ap[3], ap_run(&f->ap[2], n));
    for (int i = 0; i < FDN_N; i++) { y[i] = f->buf[i][f->pos[i]]; s += y[i]; }
    s *= 2.f / FDN_N;
    for (int i = 0; i < FDN_N; i++) {
        float v = y[i] - s;
        f->lp[i] += (v - f->lp[i]) * (1.f - f->damp);
        f->buf[i][f->pos[i]] = ((i & 1) ? n : m) + f->lp[i] * f->g[i];
        if (++f->pos[i] == f->len[i]) f->pos[i] = 0;
    }
    *outl = (y[0] - y[2] + y[4] - y[6]) * 0.5f;
    *outr = (y[1] - y[3] + y[5] - y[7]) * 0.5f;
}

/* xorshift noise, -1..1 */
static inline float noise_next(uint32_t *s)
{
    uint32_t x = *s;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    *s = x;
    return (float)(int32_t)x * (1.f / 2147483648.f);
}
