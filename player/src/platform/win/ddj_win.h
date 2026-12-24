// DDJ-1000 unter Windows: MIDI über winmm, Jog-Displays und Teller über HID.
#pragma once
#include <functional>
#include <string>
#include <vector>
#include "../../util.h"

struct DdjHooks {
    std::function<void(uint8_t, uint8_t, uint8_t)> midi;
    std::function<void(const uint8_t*, int)> sysex;
    std::function<void(const uint8_t*, int, double)> hid;       // 64 Byte, Zeit in s
};
bool ddj_open(DdjHooks h, std::string& err);
void ddj_midi(uint8_t st, uint8_t d1, uint8_t d2);
void ddj_sysex(const uint8_t* m, int n);
bool ddj_report(const uint8_t r[64]);           // blockiert, bis der Bericht unterwegs ist
void ddj_close();
void boost_thread(const char* task);            // „Pro Audio“ für zeitkritische Fäden
