// Mischpult: vier Kanalzüge, Crossfader, Master und Kopfhörer.
#pragma once
#include <atomic>
#include "deck.h"
#include "strip.h"
#include "beatfx.h"

constexpr int DECKS = 4;
enum XfSide { XF_A, XF_THRU, XF_B };

struct MixParams {
    StripParams ch[DECKS];
    std::atomic<float> fader[DECKS];
    std::atomic<int> cue[DECKS], xf[DECKS];
    // Master und Kopfhörer -11 dB: so leise gibt auch rekordbox an den DDJ aus (gemessen), damit passen vier Decks ohne Begrenzer
    std::atomic<float> xfader{0.5f}, master{0.63f}, hp_mix{0.f}, hp_level{0.63f};    // 0..1, Mitte 0.5
    std::atomic<bool> meter_post{true};                 // Kanalpegel hinter dem Fader anzeigen; rekordbox zeigt ihn davor
    std::atomic<int> fader_curve{1}, xf_curve{1};       // 0 weich, 1 normal, 2 hart
    MixParams();
};
struct MixMeters { std::atomic<float> ch[DECKS], master[2]; };      // Spitzen seit dem letzten Lesen

class Mixer {
public:
    explicit Mixer(float rate);
    MixParams par;
    MixMeters met;
    std::atomic<float> bpm{128.f};              // für zeitabhängige Effekte
    FxParams fx{FX_ECHO, 0, 1.f, 0.5f};         // Beat FX
    std::atomic<int> fx_target{DECKS}, fx_deck{0};      // Kanal 0..3, DECKS = Master, -1 = keins; Deck, nach dessen Takt sie laufen
    std::atomic<float> fx_bpm{128.f};
    // out: 4 Kanäle verschachtelt: Master L/R, Kopfhörer L/R
    void process(Deck* const decks[DECKS], float* out, int n, double t0);
private:
    static constexpr int BLK = 256;
    float fs_;
    Strip strip_[DECKS];
    float g_ch_[DECKS] = {0}, g_cue_[DECKS] = {0}, g_m_ = 0, g_hp_ = 0, g_mix_ = 0;
    float buf_[DECKS][BLK * 2], sum_[BLK * 2];
    BeatFx bfx_;
    double beat_ = 0;
};
