// Berichte für die Jog-Displays des DDJ-1000 (HID, 64 Byte). Nur Daten, keine Übertragung.
// Aufbau aus USB-Mitschnitten bestimmt und Byte für Byte dagegen geprüft, siehe docs/ddj-1000.md.
#pragma once
#include <array>
#include "../library/library.h"

using Report = std::array<uint8_t, 64>;
using Reports = std::vector<Report>;

namespace jog {
Reports wave(int deck, const Bytes& pwv4);              // leer: leeres Display
Reports grid(int deck, const std::vector<Beat>& beats);
Reports cover(int deck, const Bytes& jpeg);
struct Hot { bool on = false; uint8_t color = 0; uint32_t ms = 0; };
Reports cues(int deck, uint32_t dur_ms, const Hot hot[8]);
Reports marks(int deck, uint32_t dur_ms);               // Bericht 2D, Bedeutung offen, wie rekordbox

struct Live {
    bool loaded = false, touched = false, on_air = false, master = false, sync = false, paused_off_cue = false, loop_on = false, loop_set = false;
    int range = 1;                                      // 1 = ±6, 2 = ±10, 3 = ±16, 4 = WIDE
    uint32_t pos_ms = 0, dur_ms = 0, cue_ms = 0, in_ms = 0, out_ms = 0;
    double bpm = 0, pct = 0, orig_bpm = 0;
    uint8_t key = 0x80, loop_len = 0;
    int shift = 0;                                      // Halbtöne; key ist schon die verschobene Tonart
};
Report live(int deck, const Live& s);
uint8_t key_code(const std::string& key);               // "9A" oder "Em"; 0x80 = keine
uint8_t key_shift(uint8_t code, int semitones);
std::string key_name(uint8_t code);                     // "9A"; leer = keine
int key_match(uint8_t code, uint8_t master);            // kleinste Verschiebung in Halbtönen, mit der die Tonarten zusammenpassen
}
