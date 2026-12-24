#include "mixer.h"
#include <cmath>
#include <cstring>

MixParams::MixParams()
{
    for (int c = 0; c < DECKS; c++) {
        ch[c].trim = ch[c].hi = ch[c].mid = ch[c].low = ch[c].color = ch[c].cfx_param = 0.5f;
        ch[c].cfx_type = CFX_FILTER;
        fader[c] = 0; cue[c] = 0; xf[c] = XF_THRU;
    }
}

Mixer::Mixer(float rate) : fs_(rate)
{
    for (auto& s : strip_) strip_init(&s, rate);
    beatfx_init(&bfx_, rate);
    for (auto& m : met.ch) m = 0;
    for (auto& m : met.master) m = 0;
}

static float fader_gain(float f, int curve)
{
    if (f <= 0.002f) return 0.f;
    if (curve == 0) return f * f * f;
    if (curve == 2) { float g = clampf(f * 4.f, 0.f, 1.f); return g * g; }
    return f * f;
}
static float xf_gain(float x, int side, int curve)
{
    if (side == XF_THRU) return 1.f;
    float t = side == XF_A ? x : 1.f - x;       // 0 = ganz auf dieser Seite
    if (curve == 0) return cosf(t * (float)M_PI * 0.5f);
    if (curve == 2) return t < 0.96f ? 1.f : (1.f - t) / 0.04f;
    return t < 0.5f ? 1.f : cosf((t - 0.5f) * (float)M_PI);
}
static float level_gain(float k) { return k < 0.005f ? 0.f : db2lin(-40.f + 46.f * k); }      // 0 dB bei 0.87
static float limit(float x)
{
    float a = fabsf(x);
    return a > 0.8f ? (x > 0 ? 1.f : -1.f) * (0.8f + 0.2f * softclip((a - 0.8f) / 0.2f)) : x;
}
static void peak(std::atomic<float>& m, float v) { if (v > m.load(std::memory_order_relaxed)) m.store(v, std::memory_order_relaxed); }

void Mixer::process(Deck* const decks[DECKS], float* out, int total, double t0)
{
    const float sm = 1.f - expf(-1.f / (0.004f * fs_));
    for (int off = 0; off < total; off += BLK) {
        const int n = total - off < BLK ? total - off : BLK;
        float* o = out + off * 4;
        float tg[DECKS], tm = level_gain(par.master), th = level_gain(par.hp_level), mx = par.hp_mix, pm[2] = {0, 0};
        const int ft = fx_target;
        const float fb = fx_bpm;
        const double here = decks[clampv(fx_deck.load(), 0, DECKS - 1)]->beat_now(), db = fb / 60.0 / fs_;
        if (here >= 0) beat_ = here;                // im Takt des Decks; steht es, läuft der Takt frei weiter
        for (int c = 0; c < DECKS; c++) {
            float pk = 0;
            decks[c]->render(buf_[c], n, t0 + off / (double)fs_);
            strip_process(&strip_[c], &par.ch[c], buf_[c], n, bpm, &pk);
            tg[c] = fader_gain(par.fader[c], par.fader_curve) * xf_gain(par.xfader, par.xf[c], par.xf_curve);
            peak(met.ch[c], par.meter_post ? pk * tg[c] : pk);
        }
        float cue[BLK * 2] = {0};                   // Vorhören vor dem Fader und ohne Beat FX
        for (int c = 0; c < DECKS; c++) for (int i = 0; i < n; i++) {
            g_ch_[c] += (tg[c] - g_ch_[c]) * sm;
            g_cue_[c] += ((par.cue[c] ? 1.f : 0.f) - g_cue_[c]) * sm;
            for (int s = 0; s < 2; s++) { float& x = buf_[c][i * 2 + s]; cue[i * 2 + s] += x * g_cue_[c]; x *= g_ch_[c]; }
        }
        // auf einem Kanal liegen die Beat FX hinter dem Fader: Fader zu, und das Echo klingt weiter
        if (ft >= 0 && ft < DECKS) beatfx_process(&bfx_, &fx, buf_[ft], n, fb, beat_, db);
        for (int i = 0; i < n * 2; i++) sum_[i] = buf_[0][i] + buf_[1][i] + buf_[2][i] + buf_[3][i];
        if (ft == DECKS) beatfx_process(&bfx_, &fx, sum_, n, fb, beat_, db);
        beat_ += n * db;
        for (int i = 0; i < n; i++) {
            const float *m = &sum_[i * 2], *q = &cue[i * 2];
            g_m_ += (tm - g_m_) * sm; g_hp_ += (th - g_hp_) * sm; g_mix_ += (mx - g_mix_) * sm;
            for (int s = 0; s < 2; s++) {
                float x = m[s] * g_m_;
                if (fabsf(x) > pm[s]) pm[s] = fabsf(x);
                o[i * 4 + s] = limit(x);
                o[i * 4 + 2 + s] = limit((q[s] * (1.f - g_mix_) + m[s] * g_mix_) * g_hp_);
            }
        }
        peak(met.master[0], pm[0]); peak(met.master[1], pm[1]);
    }
}
