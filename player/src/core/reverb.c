#include "reverb.h"

#define EXC 14.f                                        /* Schwankung in Samples bei 29761 Hz */

void reverb_init(Reverb *r, float fs)
{
    static const int IN[4] = {142, 107, 379, 277}, MOD[2] = {672, 908}, D1[2] = {4453, 4217}, A2[2] = {1800, 2656}, D2[2] = {3720, 3163};
    const float k = fs / 29761.f;                       /* Längen aus dem Aufsatz gelten bei 29761 Hz */
    memset(r, 0, sizeof(*r));
    r->fs = fs; r->k = k;
    dl_init(&r->pre, (uint32_t)(0.02f * fs));
    for (int i = 0; i < 4; i++) ap_init(&r->in[i], (uint32_t)(IN[i] * k), i < 2 ? 0.75f : 0.625f);
    for (int h = 0; h < 2; h++) {
        dl_init(&r->mod[h], (uint32_t)((MOD[h] + 2 * EXC) * k) + 4);
        dl_init(&r->d1[h], (uint32_t)(D1[h] * k) + 4);
        dl_init(&r->a2[h], (uint32_t)(A2[h] * k) + 4);
        dl_init(&r->d2[h], (uint32_t)(D2[h] * k) + 4);
    }
    bq_design(&r->lc, BQ_HP, fs, 220.0, 0.7);           /* Bass bleibt trocken, sonst matscht die Kick */
    bq_design(&r->hc, BQ_LP, fs, 11000.0, 0.6);
    r->damp = 1.f - expf(-2.f * (float)M_PI * 6500.f / fs);
    reverb_set(r, 2.4f);
    r->dec = r->dec_t;
}

void reverb_set(Reverb *r, float rt60)
{
    r->rt60 = rt60;                                     /* jede Hälfte dauert rund 0,36 s und wird zweimal gedämpft */
    r->dec_t = clampf(powf(10.f, -3.f * 0.179f / rt60), 0.f, 0.93f);
}

void reverb_clear(Reverb *r)
{
    for (int i = 0; i < 4; i++) memset(r->in[i].buf, 0, r->in[i].len * sizeof(float));
    for (int h = 0; h < 2; h++) { dl_clear(&r->mod[h]); dl_clear(&r->d1[h]); dl_clear(&r->a2[h]); dl_clear(&r->d2[h]); r->lp[h] = r->fb[h] = 0.f; }
    dl_clear(&r->pre);
    memset(&r->lcs, 0, sizeof(r->lcs)); memset(&r->hcs, 0, sizeof(r->hcs));
}

static inline float tap(const Delay *d, float n) { return d->buf[(d->w - (uint32_t)n) & d->mask]; }

void reverb_run(Reverb *r, float inl, float inr, float *outl, float *outr)
{
    static const int MOD[2] = {672, 908}, D1[2] = {4453, 4217}, A2[2] = {1800, 2656}, D2[2] = {3720, 3163};
    const float k = r->k;
    float x = bq_run(&r->hc, &r->hcs, bq_run(&r->lc, &r->lcs, (inl + inr) * 0.5f)), nf[2];
    float p = dl_read(&r->pre, 0.012f * r->fs);
    dl_push(&r->pre, x);
    for (int i = 0; i < 4; i++) p = ap_run(&r->in[i], p);
    r->dec += (r->dec_t - r->dec) * 0.0005f;
    r->lfo += 0.9f / r->fs;
    if (r->lfo >= 1.f) r->lfo -= 1.f;
    for (int h = 0; h < 2; h++) {
        const float g1 = -0.7f, g2 = clampf(r->dec + 0.15f, 0.25f, 0.5f);
        float ph = r->lfo + 0.25f * h, tri, d, w, v;
        if (ph >= 1.f) ph -= 1.f;
        tri = 4.f * fabsf(ph - 0.5f) - 1.f;
        tri *= 1.5f - 0.5f * tri * tri;                 /* fast ein Sinus */
        v = p + r->fb[h ^ 1] * r->dec;
        d = dl_read(&r->mod[h], (MOD[h] + EXC * tri) * k);
        w = v + g1 * d;
        dl_push(&r->mod[h], w);
        v = d - g1 * w;
        d = tap(&r->d1[h], D1[h] * k);
        dl_push(&r->d1[h], v);
        r->lp[h] += (d - r->lp[h]) * r->damp;
        v = r->lp[h] * r->dec;
        d = tap(&r->a2[h], A2[h] * k);
        w = v + g2 * d;
        dl_push(&r->a2[h], w);
        v = d - g2 * w;
        nf[h] = tap(&r->d2[h], D2[h] * k);
        dl_push(&r->d2[h], v);
    }
    r->fb[0] = nf[0]; r->fb[1] = nf[1];
    /* je sieben Abgriffe, links vor allem aus der rechten Hälfte und umgekehrt */
    *outl = 0.6f * (tap(&r->d1[1], 266 * k) + tap(&r->d1[1], 2974 * k) - tap(&r->a2[1], 1913 * k) + tap(&r->d2[1], 1996 * k) - tap(&r->d1[0], 1990 * k) - tap(&r->a2[0], 187 * k) - tap(&r->d2[0], 1066 * k));
    *outr = 0.6f * (tap(&r->d1[0], 353 * k) + tap(&r->d1[0], 3627 * k) - tap(&r->a2[0], 1228 * k) + tap(&r->d2[0], 2673 * k) - tap(&r->d1[1], 2111 * k) - tap(&r->a2[1], 335 * k) - tap(&r->d2[1], 121 * k));
}
