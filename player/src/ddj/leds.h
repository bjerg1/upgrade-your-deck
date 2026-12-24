// Lampen des DDJ-1000. Merkt sich, was zuletzt gesendet wurde, und liefert nur Änderungen.
#pragma once
#include <functional>
#include "../util.h"

struct DeckLeds {
    bool loaded = false, playing = false, at_cue = false, hp = false, loop = false, slip = false, slipping = false, quantize = false, vinyl = false, reverse = false, sync = false, master = false, master_tempo = false, key_sync = false;
    double loop_beats = 0;
    float level = 0;
    uint8_t pad[8] = {0};
};
struct FxLeds { bool on = false, autobpm = true; };
class Leds {
public:
    using Send = std::function<void(uint8_t, uint8_t, uint8_t)>;
    explicit Leds(Send s) : send_(std::move(s)) { reset(); }
    void reset() { for (auto& c : last_) for (auto& v : c) v = -1; }
    void update(double now, const DeckLeds d[4], const FxLeds& fx = {});
private:
    void put(uint8_t st, uint8_t num, uint8_t val);
    Send send_;
    int16_t last_[256][128];
};
extern const double LOOP_PAD[16];                // Schläge der Beat-Loop-Pads
uint8_t cue_color(uint8_t code, uint8_t r, uint8_t g, uint8_t b);       // Farbnummer für Pads und Jog-Display
