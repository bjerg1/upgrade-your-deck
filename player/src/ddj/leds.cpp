#include "leds.h"
#include <algorithm>
#include <cmath>

void Leds::put(uint8_t st, uint8_t num, uint8_t val)
{
    if (last_[st][num] == val) return;
    last_[st][num] = val;
    send_(st, num, val);
}

// Farben der übrigen Pad-Arten, je 16 (zwei Seiten), aus dem Mitschnitt
static const uint8_t JUMP[16] = {0x6a, 0x6a, 0x65, 0x65, 0x65, 0x65, 0x6a, 0x6a, 0x6a, 0x6a, 0x65, 0x65, 0x65, 0x65, 0x6a, 0x6a};
const double LOOP_PAD[16] = {0.25, 0.5, 1, 2, 4, 8, 16, 32, 1 / 32., 1 / 16., 1 / 8., 3, 64, 128, 256, 512};
// Welche Pad-Arten Seiten haben, wie rekordbox es beim Start meldet
static const uint8_t PAGES[8][2] = {{0x21, 0x20}, {0x63, 0x20}, {0x6A, 0x20}, {0x6C, 0x20}, {0x6E, 0}, {0x74, 0x20}, {0x75, 0}, {0x76, 0}};

// Takt wie rekordbox: PLAY blinkt alle 0,53 s, CUE doppelt so schnell
void Leds::update(double now, const DeckLeds d[4], const FxLeds& fx)
{
    put(0x94, 0x46, fx.on ? 0x7F : 0); put(0x94, 0x4D, fx.on ? 0x7F : 0); put(0x94, 0x43, 0);
    put(0x94, 0x66, fx.autobpm ? 0x7F : 0); put(0x94, 0x6B, fx.autobpm ? 0 : 0x7F);
    const bool slow = fmod(now, 1.06) < 0.53, fast = fmod(now, 0.53) < 0.265, loopb = fmod(now, 0.6) < 0.3;
    for (int i = 0; i < 4; i++) {
        const DeckLeds& k = d[i];
        uint8_t n = (uint8_t)(0x90 + i), p = (uint8_t)(0x97 + i * 2);
        bool play = k.loaded && (k.playing || slow), cue = k.loaded && (k.playing || k.at_cue || fast);
        put(n, 0x0B, play ? 0x7F : 0); put(n, 0x47, play ? 0x7F : 0); put(n, 0x0C, cue ? 0x7F : 0);
        auto lamp = [&](uint8_t num, bool on) { put(n, num, on ? 0x7F : 0); };
        for (auto& x : PAGES) put(n, x[0], x[1]);
        put(0x9F, (uint8_t)i, k.loaded ? 0x7F : 0);                     // Track geladen
        put(0x9F, (uint8_t)(4 + i), k.loop ? 0x7F : 0);                 // im Loop: LOOP IN und OUT werden 1/2X und 2X
        put(0x9F, (uint8_t)(0x24 + i), k.slipping ? 0x7F : 0);
        lamp(0x10, k.loop ? loopb : !k.loaded || cue);                 // im Stand blinkt LOOP IN mit CUE
        lamp(0x54, k.hp); lamp(0x11, !k.loop || loopb); lamp(0x12, !k.loop || loopb); lamp(0x13, !k.loop || loopb);
        lamp(0x14, k.loop && fabs(k.loop_beats - 4) < 0.02); lamp(0x4D, k.loop); lamp(0x50, k.loop);
        lamp(0x35, k.quantize); lamp(0x40, k.slip && (!k.slipping || loopb)); lamp(0x17, k.vinyl);
        lamp(0x15, k.reverse); lamp(0x38, k.reverse); lamp(0x58, k.sync); lamp(0x5C, k.master); lamp(0x1A, k.master_tempo); lamp(0x65, k.key_sync);
        for (int h = 0; h < 8; h++) { put(p, (uint8_t)h, k.pad[h]); put((uint8_t)(p + 1), (uint8_t)h, k.pad[h]); }
        for (int h = 0; h < 16; h++) {
            bool on = k.loop && fabs(k.loop_beats / LOOP_PAD[h] - 1) < 0.02;                // der laufende Beat Loop blinkt
            uint8_t c = on && !loopb ? 0 : h < 8 ? 0x64 : 0x66;
            put(p, (uint8_t)(0x20 + h), JUMP[h]); put((uint8_t)(p + 1), (uint8_t)(0x20 + h), JUMP[h]);
            put(p, (uint8_t)(0x60 + h), c); put((uint8_t)(p + 1), (uint8_t)(0x60 + h), c);
        }
        float db = k.level > 1e-4f ? 20 * log10f(k.level) : -80;
        // eine LED sind 7,27 und rund 3 dB, laute Tracks mit Trim in der Mitte kommen auf 94 (aus den Mitschnitten);
        // darüber fortgesetzt: +9 dB sind 116, ab +12 dB die letzte
        put((uint8_t)(0xB0 + i), 0x02, (uint8_t)clampv((int)((13 + floor(db / 3 + 0.5)) * 7.27), 0, 127));
    }
}

uint8_t cue_color(uint8_t code, uint8_t r, uint8_t g, uint8_t b)
{
    if (code) return code;
    float R = r, G = g, B = b, mx = std::max({R, G, B}), mn = std::min({R, G, B}), h = 0;
    if (mx > mn) h = mx == R ? 60 * (G - B) / (mx - mn) : mx == G ? 120 + 60 * (B - R) / (mx - mn) : 240 + 60 * (R - G) / (mx - mn);
    if (h < 0) h += 360;
    int c = (int)lroundf(8 + (193.9f - h) / 5.72f);         // die Farbnummern laufen gleichmäßig um den Farbkreis
    return (uint8_t)(c < 1 ? c + 62 : c > 62 ? c - 62 : c);
}
