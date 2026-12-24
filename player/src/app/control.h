// Übersetzt Tasten, Regler und Jogteller des DDJ-1000 in Bedienung des Players.
#pragma once
#include "player.h"

class Control {
public:
    explicit Control(Player& p) : p_(p) {}
    void midi(uint8_t st, uint8_t d1, uint8_t d2);
    void hid(const uint8_t* r, int n, double t);        // 64 Byte ohne Berichtsnummer
private:
    float wide(int ch, int cc, int val);                // 14-Bit-Regler aus zwei Nachrichten, 0..1
    Player& p_;
    uint8_t cc_[16][128] = {{0}};
    bool cfx_[4] = {false};
    int last_[2] = {-1, -1};
};
