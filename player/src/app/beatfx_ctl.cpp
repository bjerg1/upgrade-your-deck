#include "beatfx_ctl.h"
#include <cmath>
#include <vector>

namespace {
using V = std::vector<float>;
const V TIME{1 / 16.f, 1 / 8.f, 1 / 4.f, 1 / 2.f, 3 / 4.f, 1, 2, 4, 8, 16}, CYCLE{1 / 4.f, 1 / 2.f, 1, 2, 4, 8, 16, 32, 64}, SIGNED{-64, -32, -16, -8, -4, 4, 8, 16, 32, 64},
        ROOM{10, 20, 30, 40, 50, 60, 70, 80, 90, 100}, PITCH{-50, -40, -30, -20, -10, 0, 10, 20, 30, 40, 50, 75, 100};
struct Fx { const char* name; const V& vals; float start; };
const Fx FX[14] = {{"LOW CUT ECHO", TIME, 1}, {"ECHO", TIME, 1}, {"MT DELAY", TIME, 1}, {"SPIRAL", TIME, 1}, {"REVERB", ROOM, 50}, {"TRANS", TIME, 0.5f}, {"ENIGMA JET", SIGNED, 4},
                   {"FLANGER", CYCLE, 4}, {"PHASER", CYCLE, 4}, {"PITCH", PITCH, -50}, {"SLIP ROLL", TIME, 2}, {"ROLL", TIME, 1}, {"MOBIUS SAW", SIGNED, 4}, {"MOBIUS TRI", SIGNED, 4}};
}

FxControl::FxControl(Mixer& m) : mix_(m)
{
    for (int i = 0; i < 14; i++) for (int k = 0; k < (int)FX[i].vals.size(); k++) if (FX[i].vals[k] == FX[i].start) at_[i] = k;
    apply();
}
void FxControl::apply()
{
    mix_.fx.val = FX[sel_].vals[at_[sel_]];
    mix_.fx.type = sel_;
    mix_.fx.on = on_;
}
void FxControl::select(int r) { if (r >= 0 && r < 14) { sel_ = r; apply(); } }
void FxControl::target(int t) { mix_.fx_target = t >= 0 && t <= DECKS ? t : -1; }
void FxControl::beat(int s) { at_[sel_] = clampv(at_[sel_] + s, 0, (int)FX[sel_].vals.size() - 1); apply(); }
void FxControl::tap(double now)
{
    if (taps_ && now - tap_[(taps_ - 1) & 3] > 2) taps_ = 0;
    tap_[taps_++ & 3] = now;
    int n = taps_ < 4 ? taps_ : 4;
    if (n >= 3) manual_ = 60 * (n - 1) / (now - tap_[(taps_ - n) & 3]);
}
const char* FxControl::name() const { return FX[sel_].name; }
std::string FxControl::value() const
{
    float v = FX[sel_].vals[at_[sel_]];
    const V& l = FX[sel_].vals;
    int i = (int)lroundf(v);
    if (&l == &ROOM || &l == &PITCH) return std::to_string(i) + "%";
    if (&l == &SIGNED) return (i > 0 ? "+" : "") + std::to_string(i);
    if (v == 0.75f) return "3/4";
    return v < 1 ? "1/" + std::to_string((int)lroundf(1 / v)) : std::to_string(i);
}
