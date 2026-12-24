#include "dsp.h"

/* delay lengths at 48 kHz, mutually prime, ~24..53 ms */
static const uint32_t fdn_base[FDN_N] = { 1153, 1327, 1559, 1741, 1949, 2111, 2333, 2539 };
static const uint32_t ap_base[4] = { 142, 107, 379, 277 };

void fdn_init(Fdn *f, float fs, float size)
{
    memset(f, 0, sizeof(*f));
    f->fs = fs;
    for (int i = 0; i < FDN_N; i++) {
        f->len[i] = (uint32_t)(fdn_base[i] * size * fs / 48000.f);
        if (f->len[i] < 16) f->len[i] = 16;
        f->buf[i] = calloc(f->len[i], sizeof(float));
    }
    for (int i = 0; i < 4; i++)
        ap_init(&f->ap[i], (uint32_t)(ap_base[i] * fs / 48000.f) + 1, 0.7f);
    bq_design(&f->lc, BQ_HP, fs, 200.0, 0.6);
    bq_design(&f->hc, BQ_LP, fs, 8500.0, 0.6);
    f->pre_n = 0.018f * fs;
    dl_init(&f->pre[0], (uint32_t)(f->pre_n + 8));
    dl_init(&f->pre[1], (uint32_t)(f->pre_n + 8));
    fdn_set(f, 2.f, 0.3f);
}

void fdn_set(Fdn *f, float rt60, float damp)
{
    if (rt60 < 0.05f) rt60 = 0.05f;
    f->rt60 = rt60;
    f->damp = clampf(damp, 0.f, 0.95f);
    for (int i = 0; i < FDN_N; i++)
        f->g[i] = powf(10.f, -3.f * (float)f->len[i] / (f->fs * rt60));
}

void fdn_clear(Fdn *f)
{
    for (int i = 0; i < FDN_N; i++) {
        memset(f->buf[i], 0, f->len[i] * sizeof(float));
        f->lp[i] = 0.f;
    }
    for (int i = 0; i < 4; i++) memset(f->ap[i].buf, 0, f->ap[i].len * sizeof(float));
    dl_clear(&f->pre[0]);
    dl_clear(&f->pre[1]);
    memset(f->lcs, 0, sizeof(f->lcs));
    memset(f->hcs, 0, sizeof(f->hcs));
}
