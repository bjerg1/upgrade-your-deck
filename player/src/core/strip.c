/* Channel strip: trim, 3-band EQ, colour FX. Fader and crossfader
 * gains are applied by the engine. */
#include "strip.h"

#define SUB 32
#define PSH_W 0.05f     /* pitch shifter grain, s */

static void eq_design(BqCoef *c, int band, double fs, double db);

void strip_init(Strip *s, float fs)
{
    memset(s, 0, sizeof(*s));
    s->fs = fs;
    for (int b = 0; b < 3; b++) eq_design(&s->eq[b], b, fs, 0);
    s->g_trim = 1.f;
    s->cfx_last = -2;
    dl_init(&s->dub[0], (uint32_t)(fs * 2.1f));
    dl_init(&s->dub[1], (uint32_t)(fs * 2.1f));
    s->dub_t = fs * 0.25f;
    fdn_init(&s->space, fs, 1.3f);
    dl_init(&s->psh[0], (uint32_t)(fs * PSH_W) + 8);
    dl_init(&s->psh[1], (uint32_t)(fs * PSH_W) + 8);
    s->seed = 0xC0FFEEu;
    svf_coef(&s->svc, fs, 1000.f, 0.7f);
    svf_coef(&s->space_c, fs, 1000.f, 0.7f);
}

static float trim_gain(float k)
{
    if (k <= 0.001f) return 0.f;
    return k < 0.5f ? db2lin(-24.f + 48.f * k) : db2lin((k - 0.5f) * 18.f); /* -24..0..+9 dB */
}

/* EQ wie bei Pioneer angegeben: LOW -26..+6 dB bei 20 Hz, MID bei 1 kHz, HI bei 20 kHz, sanfte Kuhschwänze und Glocke.
 * Reglerweg nach links gleichmäßig in der Amplitude: halb zurück sind knapp 6 dB, erst am Ende geht es steil auf -26. */
static float eq_db(float k)
{
    k = clampf(k, 0.f, 1.f);
    if (k >= 0.5f) return (k - 0.5f) * 12.f;
    return 20.f * log10f(0.0501f + 0.9499f * 2.f * k);
}
static void eq_design(BqCoef *c, int band, double fs, double db)
{
    static const double F[3] = {130, 1000, 4500}, Q[3] = {0.65, 0.5, 0.6};
    double A = pow(10, db / 40), w = 2 * M_PI * F[band] / fs, cw = cos(w), al = sin(w) / (2 * Q[band]), sq = 2 * sqrt(A) * al;
    double b0, b1, b2, a0, a1, a2, s = band == 0 ? 1 : -1;
    if (band == 1) {
        b0 = 1 + al * A; b1 = -2 * cw; b2 = 1 - al * A;
        a0 = 1 + al / A; a1 = -2 * cw; a2 = 1 - al / A;
    } else {
        b0 = A * ((A + 1) - s * (A - 1) * cw + sq); b1 = 2 * s * A * ((A - 1) - s * (A + 1) * cw); b2 = A * ((A + 1) - s * (A - 1) * cw - sq);
        a0 = (A + 1) + s * (A - 1) * cw + sq; a1 = -2 * s * ((A - 1) + s * (A + 1) * cw); a2 = (A + 1) + s * (A - 1) * cw - sq;
    }
    c->b0 = (float)(b0 / a0); c->b1 = (float)(b1 / a0); c->b2 = (float)(b2 / a0);
    c->a1 = (float)(a1 / a0); c->a2 = (float)(a2 / a0);
}

static inline float expmap(float a, float from, float to) { return from * powf(to / from, a); }

static void cfx_reset(Strip *s)
{
    memset(s->svf, 0, sizeof(s->svf));
    memset(s->svf2, 0, sizeof(s->svf2));
    memset(s->space_f, 0, sizeof(s->space_f));
    memset(s->dub_hp, 0, sizeof(s->dub_hp));
    memset(s->dub_lp, 0, sizeof(s->dub_lp));
    dl_clear(&s->dub[0]);
    dl_clear(&s->dub[1]);
    fdn_clear(&s->space);
    dl_clear(&s->psh[0]);
    dl_clear(&s->psh[1]);
    s->wet = 0.f;
}

void strip_process(Strip *s, const StripParams *par, float *buf, int n, float bpm, float *peak)
{
    const float sm = 1.f - expf(-1.f / (0.01f * s->fs));  /* 10 ms smoothing */
    float t_trim = trim_gain(par->trim);
    const float t_eq[3] = {eq_db(par->low), eq_db(par->mid), eq_db(par->hi)};
    int type = par->cfx_type;
    float k = par->color, p = par->cfx_param;
    float ka_t = (k - 0.5f) * 2.f, pk = 0.f;

    if (type != s->cfx_last) {
        cfx_reset(s);
        s->cfx_last = type;
    }
    /* trim + EQ */
    const float esm = 1.f - expf(-(float)SUB / (0.01f * s->fs));
    for (int b = 0; b < n; b += SUB) {
        const int m = n - b < SUB ? n - b : SUB;
        for (int k = 0; k < 3; k++) {
            float d = t_eq[k] - s->eq_db[k];
            if (d == 0.f) continue;
            s->eq_db[k] = fabsf(d) < 0.01f ? t_eq[k] : s->eq_db[k] + d * esm;
            eq_design(&s->eq[k], k, s->fs, s->eq_db[k]);
        }
        for (int i = b; i < b + m; i++) {
            s->g_trim += (t_trim - s->g_trim) * sm;
            for (int c = 0; c < 2; c++) {
                float x = buf[i * 2 + c] * s->g_trim;
                for (int k = 0; k < 3; k++) x = bq_run(&s->eq[k], &s->st[c][k], x);
                buf[i * 2 + c] = x;
            }
        }
    }
    /* colour FX, coefficients per sub-block. The knob is smoothed (~20 ms),
     * so a fast turn sweeps instead of stepping. */
    if (type >= 0) {
        const float ksm = 1.f - expf(-(float)SUB / (0.02f * s->fs));
        for (int b = 0; b < n; b += SUB) {
            int m = n - b < SUB ? n - b : SUB;
            float *x = buf + b * 2;
            float a, amt;
            s->ka += (ka_t - s->ka) * ksm;
            a = s->ka;
            amt = (fabsf(a) - 0.03f) / 0.97f;
            if (amt < 0.f) amt = 0.f;
            switch (type) {
            case CFX_FILTER: {
                /* 24 dB/oct low-pass (left) or high-pass (right): a fixed
                 * first stage and a second stage whose Q the PARAMETER knob
                 * sets, from soft (no peak, 0) through a light bump (default)
                 * to a sharp resonant whistle (max). The level is trimmed a
                 * little as the resonance rises. */
                float wt = amt > 0.05f ? 1.f : amt / 0.05f;
                float fc = a < 0 ? expmap(amt, 20000.f, 55.f) : expmap(amt, 18.f, 11000.f);
                float q2 = 0.6f * powf(16.f, p);
                float comp = 1.f / sqrtf(1.f + 0.1f * (q2 - 0.6f));
                svf_coef(&s->svc, s->fs, fc, 0.54f);
                svf_coef(&s->svc2, s->fs, fc, q2);
                for (int i = 0; i < m; i++) {
                    s->wet += (wt - s->wet) * sm;
                    for (int c = 0; c < 2; c++) {
                        float in = x[i * 2 + c], lp, bp, hp, v;
                        svf_run(&s->svc, &s->svf[c], in, &lp, &bp, &hp);
                        v = a < 0 ? lp : hp;
                        svf_run(&s->svc2, &s->svf2[c], v, &lp, &bp, &hp);
                        v = (a < 0 ? lp : hp) * comp;
                        x[i * 2 + c] = in + (v - in) * s->wet;
                    }
                }
                break;
            }
            case CFX_NOISE:
            case CFX_CRUSH: {
                float wt = amt > 0.05f ? 1.f : amt / 0.05f, fc, q;
                if (type == CFX_NOISE) {
                    fc = a < 0 ? expmap(amt, 16000.f, 300.f) : expmap(amt, 30.f, 6000.f);
                    q = 0.7f + p * 3.f;
                } else {
                    fc = a < 0 ? expmap(amt, 18000.f, 1500.f) : expmap(amt, 20.f, 1500.f);
                    q = 0.8f;
                }
                svf_coef(&s->svc, s->fs, fc, q);
                for (int i = 0; i < m; i++) {
                    s->wet += (wt - s->wet) * sm;
                    if (type == CFX_CRUSH) {
                        float dec = 1.f + amt * (1.f + p * 15.f);
                        float qs = powf(2.f, -(15.f - 11.f * amt));
                        s->crush_cnt += 1.f;
                        if (s->crush_cnt >= dec) {
                            s->crush_cnt -= dec;
                            s->crush_hold[0] = floorf(x[i * 2] / qs + 0.5f) * qs;
                            s->crush_hold[1] = floorf(x[i * 2 + 1] / qs + 0.5f) * qs;
                        }
                    }
                    float nz = type == CFX_NOISE ? noise_next(&s->seed) * 0.3f * amt : 0.f;
                    for (int c = 0; c < 2; c++) {
                        float in = x[i * 2 + c], lp, bp, hp, v;
                        v = type == CFX_CRUSH ? s->crush_hold[c] : in + nz;
                        svf_run(&s->svc, &s->svf[c], v, &lp, &bp, &hp);
                        v = a < 0 ? lp : hp;
                        x[i * 2 + c] = in + (v - in) * s->wet;
                    }
                }
                break;
            }
            case CFX_DUBECHO: {
                float beats = p < 0.34f ? 0.5f : (p < 0.67f ? 0.75f : 1.f);
                float D = clampf(beats * 60.f / bpm * s->fs, 64.f, dl_max(&s->dub[0]));
                float fb = 0.5f + 0.35f * amt;
                BqCoef fc;
                if (a < 0) bq_design(&fc, BQ_LP, s->fs, expmap(amt, 3000.f, 500.f), 0.8);
                else bq_design(&fc, BQ_HP, s->fs, expmap(amt, 120.f, 1500.f), 0.8);
                for (int i = 0; i < m; i++) {
                    s->wet += (amt - s->wet) * sm;
                    s->dub_t += (D - s->dub_t) * 0.0005f;      /* tape-like glide */
                    for (int c = 0; c < 2; c++) {
                        float in = x[i * 2 + c];
                        float e = dl_read(&s->dub[c], s->dub_t);
                        float f = bq_run(&fc, a < 0 ? &s->dub_lp[c] : &s->dub_hp[c], e);
                        dl_push(&s->dub[c], in * s->wet + softclip(f * fb));
                        x[i * 2 + c] = in + e * 0.8f;
                    }
                }
                break;
            }
            case CFX_PITCH: {
                /* Pitch shift, left down / right up to one octave: two read
                 * taps sweep through a 50 ms window half a window apart, each
                 * faded in and out (sin^2), so their sum keeps the level. */
                float W = PSH_W * s->fs, wt = amt > 0.05f ? 1.f : amt / 0.05f;
                float r = powf(2.f, (a < 0 ? -amt : amt)), dph = (1.f - r) / W;
                for (int i = 0; i < m; i++) {
                    float g0, g1, p0, p1;
                    s->wet += (wt - s->wet) * sm;
                    s->psh_ph += dph;
                    s->psh_ph -= floorf(s->psh_ph);
                    p0 = s->psh_ph;
                    p1 = p0 + 0.5f;
                    if (p1 >= 1.f) p1 -= 1.f;
                    g0 = sinf((float)M_PI * p0); g0 *= g0;
                    g1 = sinf((float)M_PI * p1); g1 *= g1;
                    for (int c = 0; c < 2; c++) {
                        float in = x[i * 2 + c];
                        float v = dl_read(&s->psh[c], 2.f + p0 * W) * g0 + dl_read(&s->psh[c], 2.f + p1 * W) * g1;
                        dl_push(&s->psh[c], in);
                        x[i * 2 + c] = in + (v - in) * s->wet;
                    }
                }
                break;
            }
            case CFX_SPACE: {
                float rt = 1.2f + 5.f * p;
                if (fabsf(rt - s->space.rt60) > 0.01f) fdn_set(&s->space, rt, 0.35f);
                svf_coef(&s->space_c, s->fs,
                         a < 0 ? expmap(amt, 8000.f, 500.f) : expmap(amt, 100.f, 2500.f), 0.7f);
                for (int i = 0; i < m; i++) {
                    float rl, rr, lp, bp, hp;
                    s->wet += (amt - s->wet) * sm;
                    fdn_run(&s->space, x[i * 2] * s->wet, x[i * 2 + 1] * s->wet, &rl, &rr);
                    svf_run(&s->space_c, &s->space_f[0], rl, &lp, &bp, &hp);
                    x[i * 2] += (a < 0 ? lp : hp) * 0.9f;
                    svf_run(&s->space_c, &s->space_f[1], rr, &lp, &bp, &hp);
                    x[i * 2 + 1] += (a < 0 ? lp : hp) * 0.9f;
                }
                break;
            }
            }
        }
    }
    for (int i = 0; i < n * 2; i++) {
        float v = fabsf(buf[i]);
        if (v > pk) pk = v;
    }
    *peak = pk;
}
