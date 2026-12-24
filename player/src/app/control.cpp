#include "control.h"
#include "../ddj/leds.h"

float Control::wide(int ch, int cc, int val)
{
    cc_[ch][cc] = (uint8_t)val;
    int b = cc & 0x1F;
    if (cc < 0x20) return -1;                           // auf den unteren Teil warten: so gibt es keine Sprünge
    int v = cc_[ch][b] << 7 | cc_[ch][b | 0x20];
    return v >= 8192 ? 0.5f + (v - 8192) / 16382.f : v / 16384.f;           // Mitte liegt genau bei 8192
}

void Control::midi(uint8_t st, uint8_t n, uint8_t v)
{
    const int type = st & 0xF0, ch = st & 15;
    const bool on = type == 0x90 && v > 0;
    MixParams& m = p_.mix.par;
    if (type == 0xB0 && ch < DECKS) {
        int b = n & 0x5F;                               // ohne das Bit für den unteren Teil
        if (n < 0x40 && (b == 0x00 || b == 0x04 || b == 0x07 || b == 0x0B || b == 0x0F || b == 0x13)) {
            float x = wide(ch, n, v);
            if (x < 0) return;
            switch (b) {
            case 0x00: p_.set_tempo(ch, x); break;
            case 0x04: m.ch[ch].trim = x; break;
            case 0x07: m.ch[ch].hi = x; break;
            case 0x0B: m.ch[ch].mid = x; break;
            case 0x0F: m.ch[ch].low = x; break;
            case 0x13: m.fader[ch] = x; break;
            }
        }
        return;
    }
    if (type == 0xB0 && ch == 4) {
        if ((n & 0x5F) == 0x02 && n < 0x40) { float x = wide(ch, n, v); if (x >= 0) p_.fx.level(x); }
        return;
    }
    if (type == 0xB0 && ch == 6) {
        if (n == 0x40 || n == 0x64) {
            int d = v >= 64 ? v - 128 : v;
            if (n == 0x64) p_.zoom_step(d); else p_.browse_key(Browse::TURN, d);
            return;
        }
        int b = n & 0x5F;
        if (n >= 0x40) return;
        if ((b >= 0x17 && b <= 0x1A) || b == 0x1F || b == 0x08 || b == 0x0C || b == 0x0D) {
            float x = wide(ch, n, v);
            if (x < 0) return;
            if (b >= 0x17 && b <= 0x1A) m.ch[b - 0x17].color = x;
            else if (b == 0x1F) m.xfader = x;
            else if (b == 0x08) m.master = x;
            else if (b == 0x0C) m.hp_mix = x;
            else m.hp_level = x;
        }
        return;
    }
    if (type != 0x90 && type != 0x80) return;
    if (ch < DECKS) {
        Deck& d = *p_.deck[ch];
        switch (n) {
        case 0x0B: if (on) d.send(Deck::PLAY); break;
        case 0x0C: d.send(on ? Deck::CUE_DOWN : Deck::CUE_UP); break;
        case 0x48: if (on) { d.send(Deck::STOP); d.send(Deck::SEEK, 0); } break;       // SHIFT+CUE: an den Anfang
        case 0x5E: case 0x5F: if (on) p_.track_search(ch, n == 0x5E ? -1 : 1); break;
        case 0x70: case 0x71: p_.fast_search(ch, on ? (n == 0x70 ? -1 : 1) : 0); break;
        case 0x58: if (on) p_.sync(ch); break;
        case 0x5C: if (on) p_.make_master(ch); break;
        case 0x10: if (on) d.send(Deck::LOOP_IN); break;
        case 0x11: if (on) d.send(Deck::LOOP_OUT); break;
        case 0x12: if (on) d.send(Deck::LOOP_HALF); break;             // kommt statt LOOP IN/OUT, solange ein Loop läuft
        case 0x13: if (on) d.send(Deck::LOOP_DOUBLE); break;
        case 0x14: if (on) { if (d.loop_on) d.send(Deck::LOOP_EXIT); else d.send(Deck::LOOP_BEATS, 4); } break;
        case 0x4D: case 0x50: if (on) d.send(Deck::RELOOP); break;
        case 0x35: if (on) d.send(Deck::QUANTIZE); break;
        case 0x40: if (on) d.send(Deck::SLIP); break;
        case 0x17: if (on) d.send(Deck::VINYL); break;
        case 0x15: d.send(Deck::SLIP_REVERSE, on); break;               // wirkt, solange die Taste gedrückt ist
        case 0x38: if (on) d.send(Deck::REVERSE); break;
        case 0x54: if (on) m.cue[ch] = !m.cue[ch]; break;
        case 0x1A: if (on) d.send(Deck::MASTER_TEMPO); break;
        case 0x65: if (on) p_.key_sync(ch); break;
        case 0x64: if (on) p_.key_reset(ch); break;
        case 0x60: if (on) p_.next_range(ch); break;
        case 0x1D: if (on) m.xf[ch] = XF_THRU; break;
        case 0x16: if (on) m.xf[ch] = XF_A; break;
        case 0x18: if (on) m.xf[ch] = XF_B; break;
        }
        return;
    }
    if (ch >= 7 && ch < 15) {                           // Pads: 97/99/9B/9D, mit SHIFT 98/9A/9C/9E
        int d = (ch - 7) / 2;
        const int mode = n >> 4, pad = n & 15;          // 0 Hot Cue, 2 Beat Jump, 6 Beat Loop; Pads 8-15 = zweite Seite
        static const int JUMPS[8] = {1, 2, 4, 8, 16, 32, 64, 128};
        if (mode == 0 && pad < HOTS) p_.hot(d, pad, on, (ch - 7) & 1);
        else if (mode == 2 && on) p_.op(d, Deck::BEAT_JUMP, (pad & 1 ? 1 : -1) * JUMPS[pad / 2]);
        else if (mode == 6 && on) p_.op(d, Deck::LOOP_BEATS, LOOP_PAD[pad]);
        return;
    }
    if (ch == 4) {                                      // Beat FX; Wahlrad und Ziel meldet der DDJ als gehaltene Noten
        static const int WHERE[7] = {0, 1, 2, 3, DECKS, -1, -1};
        if (n == 0x46) p_.fx.on(on);
        else if (!on) return;
        else if (n >= 0x10 && n <= 0x16) p_.fx.target(WHERE[n - 0x10]);
        else if (n >= 0x20 && n <= 0x2D) p_.fx.select(n - 0x20);
        else if (n == 0x4A || n == 0x4B) p_.fx.beat(n == 0x4A ? -1 : 1);
        else if (n == 0x6B) p_.fx.tap(now_s());
        else if (n == 0x66) p_.fx.autobpm();
        return;
    }
    if (ch == 6) {
        if (n <= 3) {                                   // Color FX: der DDJ hält selbst fest, welche Taste an ist
            static const int FX[4] = {CFX_DUBECHO, CFX_PITCH, CFX_NOISE, CFX_FILTER};
            cfx_[n] = on;
            int t = -1;
            for (int i = 0; i < 4; i++) if (cfx_[i]) t = FX[i];
            for (auto& c : m.ch) c.cfx_type = t;
        } else if (!on) return;
        else if (n == 0x41) p_.browse_key(Browse::PRESS, p_.layer(0) + 1);
        else if (n >= 0x46 && n <= 0x49) p_.browse_key(Browse::PRESS, n - 0x45);
        else if (n == 0x65 || n == 0x66) p_.browse_key(Browse::BACK, 0);
        else if (n == 0x7A) p_.browse_key(Browse::VIEW, 0);
        else if (n == 0x68) p_.toggle_view();
    }
}

// 1000 Berichte je Sekunde: 1 = 0x20, 2 = Bewegung und Berührung, 4 = gewählte Decks, 5-6 und 7-8 = Teller links/rechts
void Control::hid(const uint8_t* r, int n, double t)
{
    if (n < 9 || r[1] != 0x20) return;                  // vor dem Freischalten kommen nur Nullen
    const int deck[2] = {r[4] & 0x10 ? 2 : 0, r[4] & 0x02 ? 3 : 1};
    const bool touch[2] = {(r[2] & 0x08) != 0, (r[2] & 0x01) != 0};
    for (int s = 0; s < 2; s++) {
        int v = r[5 + s * 2] | r[6 + s * 2] << 8;
        int d = last_[s] < 0 ? 0 : (int16_t)(uint16_t)(v - last_[s]);
        last_[s] = v;
        p_.set_layer(s, deck[s]);
        p_.deck[deck[s]]->platter.push(t, d, touch[s]);
        p_.deck[deck[s] ^ 2]->platter.push(t, 0, false);
    }
}
