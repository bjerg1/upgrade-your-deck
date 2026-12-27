#include "joginfo.h"
#include <algorithm>
#include <cmath>

void JogInfo::reset() { for (auto& d : d_) { d.due = 0; for (auto& v : d.v) v = -1; } }
void JogInfo::one(int deck, uint8_t st, uint8_t num, int val)
{
    int& o = d_[deck].v[(st == 0xBF ? 128 : st >= 0xB0 ? 256 : 0) + num];
    if (o == val) return;
    o = val;
    send_(st, num, (uint8_t)val);
}
void JogInfo::two(int deck, uint8_t num, int val)
{
    int& o = d_[deck].v[128 + num];
    if (o == val) return;
    o = val;                                    // immer beide Hälften, sonst springt der Wert kurz
    send_(0xBF, num, (uint8_t)(val >> 7 & 127));
    send_(0xBF, (uint8_t)(num + 0x20), (uint8_t)(val & 127));
}

static int degrees(uint32_t ms) { return (int)(ms % 1800) / 5; }        // 33 1/3 Umdrehungen je Minute: 1,8 s je Runde

void JogInfo::update(double now, int d, const jog::Live& l, bool master_tempo)
{
    if (now < d_[d].due) return;
    d_[d].due = now + 0.015;
    one(d, 0x9F, (uint8_t)(0x5D + d), l.loaded ? 0 : 0x7F);             // 7F = Angaben ausblenden
    one(d, 0xBF, (uint8_t)(0x09 + d), 1);                               // Ring weiß
    if (!l.loaded) return;
    const uint32_t s = l.pos_ms / 1000;
    two(d, (uint8_t)(0x10 + d), degrees(l.pos_ms));
    two(d, (uint8_t)(0x1C + d), degrees(l.cue_ms));
    two(d, (uint8_t)(0x14 + d), std::clamp((int)lround(l.bpm * 10), 0, 9999));
    // Die Liste nennt 0 bis 9999 für -100 bis +100 %. Angenommen: gleichmäßig verteilt, 5000 = 0 %. Am Gerät noch nicht bestätigt.
    two(d, (uint8_t)(0x18 + d), std::clamp((int)lround(5000 + l.pct * 50), 0, 9999));
    one(d, 0x9F, (uint8_t)(0x14 + d), 0);                               // vergangene Zeit
    one(d, 0xBF, (uint8_t)(0x42 + 2 * d), std::min<int>(s / 60, 99));
    one(d, 0xBF, (uint8_t)(0x43 + 2 * d), s % 60);
    // 25 Werte: angenommen 0 = keine und dann die Reihenfolge des DDJ-1000. Die Tabelle steht in der Liste nur als Bild.
    one(d, (uint8_t)(0xB0 + d), 0x49, l.key > 0x80 && l.key <= 0x98 ? l.key - 0x80 : 0);
    one(d, (uint8_t)(0xB0 + d), 0x4A, std::clamp(0x0D + l.shift, 1, 0x19));
    one(d, 0x9F, 0x5B, 0x7F);                                           // Tonart als 8A, 9B
    one(d, 0x9F, (uint8_t)(0x20 + d), master_tempo ? 0x7F : 0);
    one(d, 0x9F, (uint8_t)(0x18 + d), l.master ? 0x7F : 0);
    one(d, 0x9F, (uint8_t)(0x1C + d), l.sync ? 0x7F : 0);
}
