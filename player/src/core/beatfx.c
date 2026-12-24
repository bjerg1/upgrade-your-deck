#include "beatfx.h"

#define SUB 32
#define PSH_W 0.05f

void beatfx_init(BeatFx *b, float fs)
{
    memset(b, 0, sizeof(*b));
    b->fs = fs;
    for (int c = 0; c < 2; c++) {
        dl_init(&b->dl[c], (uint32_t)(fs * 8.2f));
        dl_init(&b->fl[c], (uint32_t)(fs * 0.12f));
        for (int k = 0; k < 3; k++) ap_init(&b->dif[c][k], (uint32_t)(fs * (0.0067f + 0.0043f * k + 0.0011f * c)), 0.6f);
    }
    reverb_init(&b->rev, fs);
    b->roll_cap = (int)(fs * 8.2f);
    b->roll[0] = (float *)calloc(b->roll_cap, sizeof(float));
    b->roll[1] = (float *)calloc(b->roll_cap, sizeof(float));
    bq_design(&b->lpc, BQ_LP, fs, 7000.0, 0.7);
    bq_design(&b->hpc, BQ_HP, fs, 90.0, 0.7);
    bq_design(&b->lcut, BQ_HP, fs, 450.0, 0.7);
    b->last = -1;
    b->dly = fs * 0.5f;
}

static void reset(BeatFx *b)
{
    for (int c = 0; c < 2; c++) {
        dl_clear(&b->dl[c]);
        dl_clear(&b->fl[c]);
        for (int k = 0; k < 3; k++) memset(b->dif[c][k].buf, 0, b->dif[c][k].len * sizeof(float));
        b->ph_fb[c] = 0.f;
        memset(b->ph_z[c], 0, sizeof(b->ph_z[c]));
    }
    memset(b->lp, 0, sizeof(b->lp)); memset(b->hp, 0, sizeof(b->hp)); memset(b->lc, 0, sizeof(b->lc));
    reverb_clear(&b->rev);
    b->roll_rec = b->roll_pos = 0;
    b->wet = 0.f;
    b->tg = 1.f;
}

static double wrap(double x) { return x - floor(x); }
static float saw_blep(double p, double d)       /* Sägezahn -1..1 mit geglätteter Kante */
{
    float v = (float)(2 * p - 1);
    if (p < d) { double t = p / d; v -= (float)(t + t - t * t - 1); }
    else if (p > 1 - d) { double t = (p - 1) / d; v -= (float)(t * t + t + t + 1); }
    return v;
}

void beatfx_process(BeatFx *b, const FxParams *par, float *buf, int n, float bpm, double beat, double dbeat)
{
    const float sm = 1.f - expf(-1.f / (0.006f * b->fs));
    const int type = par->type, on = par->on;
    const float val = par->val, ton = on ? 1.f : 0.f;
    const float per = 60.f / clampf(bpm, 40.f, 300.f), cyc = fmaxf(fabsf(val), 0.03f);
    const float D = clampf(cyc * per * b->fs, 32.f, dl_max(&b->dl[0]));
    const float dir = val < 0 ? -1.f : 1.f;

    if (type != b->last) { reset(b); b->last = type; b->dly = D; b->lv = clampf(par->level, 0.f, 1.f); }
    if (type == FX_ROLL || type == FX_SLIP_ROLL) {
        int len = (int)clampf(cyc * per * b->fs, 64.f, (float)b->roll_cap);
        if (on && !b->on_last) { b->roll_rec = b->roll_pos = 0; b->roll_len = len; b->roll_val = val; }
        if (val != b->roll_val) {               /* ROLL behält das Aufgenommene, SLIP ROLL nimmt neu auf */
            b->roll_val = val; b->roll_len = len;
            if (type == FX_SLIP_ROLL) b->roll_rec = b->roll_pos = 0;
            else b->roll_pos %= len;
        }
    }
    b->on_last = on;
    if (type == FX_REVERB) {
        float rt = 0.8f * powf(9.f, clampf(val, 0.f, 100.f) * 0.01f);       /* 10 % rund 1 s, 50 % 2,4 s, 100 % 7 s */
        if (fabsf(rt - b->rev.rt60) > 0.01f) reverb_set(&b->rev, rt);
    }

    for (int s0 = 0; s0 < n; s0 += SUB) {
        const int m = n - s0 < SUB ? n - s0 : SUB;
        float *x = buf + s0 * 2;
        const double ph = (beat + s0 * dbeat) / cyc, dph = dbeat / cyc;
        const float lfo = 0.5f - 0.5f * cosf(2.f * (float)M_PI * (float)wrap(ph));
        float pa = b->pa, pstep = 0.f, amp[FX_MOB];
        double inc[FX_MOB];

        if (type == FX_PHASER) {
            float t = tanf((float)M_PI * 150.f * powf(3200.f / 150.f, lfo) / b->fs);
            pstep = ((t - 1.f) / (t + 1.f) - pa) / m;
        } else if (type == FX_MOBIUS_SAW || type == FX_MOBIUS_TRI) {
            /* Shepard-Töne: neun Oktaven laufen im Kreis, außen leise, so steigt oder fällt es endlos */
            for (int k = 0; k < FX_MOB; k++) {
                double o = fmod(k + dir * wrap(ph) + FX_MOB, FX_MOB), z = (o - 4.2) / 1.5;
                inc[k] = 27.5 * pow(2.0, o) / b->fs;
                amp[k] = (float)exp(-0.5 * z * z) * (type == FX_MOBIUS_SAW ? 0.11f : 0.2f);
            }
        }
        for (int i = 0; i < m; i++) {
            float *L = &x[i * 2], *R = &x[i * 2 + 1];
            b->wet += (ton - b->wet) * sm;
            b->lv += (clampf(par->level, 0.f, 1.f) - b->lv) * sm;       /* gleitet, sonst knistert es beim Drehen */
            const float lvl = b->lv, r1 = 1.f - lvl, q = 1.f - r1 * r1;
            const float dry = 1.f - b->wet * (type == FX_SPIRAL ? 0.3f : 0.7f) * fmaxf(0.f, 2.f * lvl - 1.f);   /* REVERB und SPIRAL: über der Mitte tritt das Original zurück */
            switch (type) {
            case FX_LOWCUT_ECHO:
            case FX_ECHO:
            case FX_SPIRAL:
                /* nach dem Ausschalten klingt das Echo aus */
                b->dly += (D - b->dly) * (type == FX_SPIRAL ? 0.00012f : 0.0004f);
                for (int c = 0; c < 2; c++) {
                    float in = x[i * 2 + c], e = dl_read(&b->dl[c], b->dly), f = e, s = in * b->wet;
                    if (type == FX_LOWCUT_ECHO) s = bq_run(&b->lcut, &b->lc[c], s);
                    if (type == FX_SPIRAL) for (int k = 0; k < 3; k++) f = ap_run(&b->dif[c][k], f);
                    f = bq_run(&b->hpc, &b->hp[c], type == FX_SPIRAL ? f : bq_run(&b->lpc, &b->lp[c], f));
                    dl_push(&b->dl[c], s + f * (type != FX_SPIRAL ? 0.45f + 0.15f * lvl : on ? 0.7f + 0.12f * lvl : 0.5f));
                    x[i * 2 + c] = in * (type == FX_SPIRAL ? dry : 1.f) + e * q * (type == FX_LOWCUT_ECHO ? 1.f : type == FX_ECHO ? 0.75f : 0.6f);
                }
                break;
            case FX_MT_DELAY:                   /* vier Abgriffe im Viertel der Zeit, abwechselnd links und rechts betont */
                b->dly += (D - b->dly) * 0.0004f;
                for (int c = 0; c < 2; c++) {
                    float in = x[i * 2 + c], e = 0.f;
                    for (int k = 1; k <= 4; k++) e += dl_read(&b->dl[c], fmaxf(1.f, b->dly * k * 0.25f)) * (0.75f - 0.12f * k) * ((k & 1) == c ? 1.f : 0.45f);
                    dl_push(&b->dl[c], in * b->wet);
                    x[i * 2 + c] = in + e * q;
                }
                break;
            case FX_REVERB: {
                float rl, rr;
                reverb_run(&b->rev, *L * b->wet, *R * b->wet, &rl, &rr);
                *L = *L * dry + rl * q * 1.45f;
                *R = *R * dry + rr * q * 1.45f;
                break;
            }
            case FX_TRANS: {
                float t = 1.f + ((wrap(ph + i * dph) < 0.5 ? 1.f : r1 * r1) - 1.f) * b->wet;
                b->tg += (t - b->tg) * 0.015f;
                *L *= b->tg;
                *R *= b->tg;
                break;
            }
            case FX_ENIGMA: {                   /* drei Kammfilter laufen versetzt in dieselbe Richtung und werden überblendet */
                float mix = b->wet * q, e[2] = {0.f, 0.f};
                for (int k = 0; k < 3; k++) {
                    double p = wrap(dir * (ph + i * dph) + k / 3.0);
                    float g = sinf((float)(M_PI * p)), d = 0.0075f * powf(0.045f, (float)p) * b->fs;
                    for (int c = 0; c < 2; c++) e[c] += dl_read(&b->fl[c], d + 1.f) * g * g;
                }
                for (int c = 0; c < 2; c++) {
                    float in = x[i * 2 + c];
                    dl_push(&b->fl[c], in + e[c] * 0.42f * mix);
                    x[i * 2 + c] = in * (1.f - 0.35f * mix) + e[c] * 0.55f * mix;
                }
                break;
            }
            case FX_FLANGER: {
                float mix = b->wet * q, fb = 0.65f + 0.2f * lvl;
                for (int c = 0; c < 2; c++) {
                    float l = 0.5f - 0.5f * cosf(2.f * (float)M_PI * (float)wrap(ph + i * dph + 0.08 * c));
                    float in = x[i * 2 + c], e = dl_read(&b->fl[c], (0.3f + 4.5f * l) * 0.001f * b->fs);
                    dl_push(&b->fl[c], in + e * fb * b->wet);
                    x[i * 2 + c] = in * (1.f - 0.5f * mix) + e * 0.5f * mix;
                }
                break;
            }
            case FX_PHASER: {
                float mix = b->wet * q;
                pa += pstep;
                for (int c = 0; c < 2; c++) {
                    float in = x[i * 2 + c], v = in + 0.55f * b->ph_fb[c];
                    for (int k = 0; k < 6; k++) {
                        float y = pa * v + b->ph_z[c][k];
                        b->ph_z[c][k] = v - pa * y;
                        v = y;
                    }
                    b->ph_fb[c] = v;
                    x[i * 2 + c] = in * (1.f - 0.5f * mix) + v * 0.5f * mix;
                }
                break;
            }
            case FX_PITCH: {
                float W = PSH_W * b->fs, r = 1.f + clampf(val, -50.f, 100.f) * 0.01f, g = b->wet * q, p0, p1, g0, g1;
                b->psh = wrap(b->psh + (1.f - r) / W);
                p0 = (float)b->psh; p1 = (float)wrap(b->psh + 0.5);
                g0 = sinf((float)M_PI * p0); g1 = sinf((float)M_PI * p1);
                for (int c = 0; c < 2; c++) {
                    float in = x[i * 2 + c], v = dl_read(&b->fl[c], 2.f + p0 * W) * g0 * g0 + dl_read(&b->fl[c], 2.f + p1 * W) * g1 * g1;
                    dl_push(&b->fl[c], in);
                    x[i * 2 + c] = in + (v - in) * g;
                }
                break;
            }
            case FX_SLIP_ROLL:
            case FX_ROLL: {
                /* solange der Abschnitt noch nicht voll ist, läuft der Track normal weiter */
                float g = b->wet * q;
                if (b->roll_len <= 0) break;
                if (on && b->roll_rec < b->roll_cap) { b->roll[0][b->roll_rec] = *L; b->roll[1][b->roll_rec] = *R; b->roll_rec++; }
                if (b->roll_rec >= b->roll_len) {
                    int p = b->roll_pos, e = b->roll_len - p;
                    float k = p < 48 ? p / 48.f : e < 48 ? e / 48.f : 1.f;
                    if (++b->roll_pos >= b->roll_len) b->roll_pos = 0;
                    *L += (b->roll[0][p] * k - *L) * g;
                    *R += (b->roll[1][p] * k - *R) * g;
                }
                break;
            }
            case FX_MOBIUS_SAW:
            case FX_MOBIUS_TRI: {
                float v = 0.f;
                if (b->wet < 1e-4f) break;
                for (int k = 0; k < FX_MOB; k++) {
                    double p = b->mob[k] = wrap(b->mob[k] + inc[k]);
                    v += amp[k] * (type == FX_MOBIUS_SAW ? saw_blep(p, inc[k]) : (float)(4 * fabs(p - 0.5) - 1));
                }
                v *= b->wet * q;
                *L += v;
                *R += v;
                break;
            }
            }
        }
        b->pa = pa;
    }
}
