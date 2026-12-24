// Bedienung der Beat FX: Wahlrad, BEAT-Tasten, ON/OFF, LEVEL/DEPTH, Ziel. Texte und Startwerte wie im Mitschnitt von rekordbox.
#pragma once
#include <string>
#include "../core/mixer.h"

class FxControl {
public:
    explicit FxControl(Mixer& m);
    void select(int raste);                     // 0..13
    void next(int step) { select((sel_ + step + 14) % 14); }
    void toggle() { on(!on_); }
    void level_step(int s) { level(clampv(mix_.fx.level + s * 0.1f, 0.f, 1.f)); }
    void target(int t);                         // 0..3 Kanal, 4 Master, sonst keins (MIC, Sampler)
    void on(bool v) { on_ = v; apply(); }
    void beat(int step);                        // -1 oder +1
    void level(float x) { mix_.fx.level = x; }
    void tap(double now);
    void autobpm() { manual_ = 0; }
    double manual() const { return manual_; }   // 0 = Tempo vom Deck
    bool is_on() const { return on_; }
    const char* name() const;
    std::string value() const;                  // zum Beispiel "1/2", "+8", "50%"
private:
    void apply();
    Mixer& mix_;
    int sel_ = 1, at_[14];
    bool on_ = false;
    double manual_ = 0, tap_[4] = {0};
    int taps_ = 0;
};
