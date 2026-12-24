// Schaltet den DDJ-1000 in den Modus, in dem er seine Jog-Displays und alle Tasten freigibt.
#pragma once
#include <atomic>
#include <functional>
#include "../util.h"

class Handshake {
public:
    using Send = std::function<void(const uint8_t*, int)>;
    explicit Handshake(Send s) : send_(std::move(s)) {}
    void sysex(const uint8_t* m, int n);        // jede SysEx-Nachricht vom DDJ
    void tick(double now);                      // alle 50 bis 200 ms aufrufen
    bool unlocked() const { return unlocked_; }
    void reset() { unlocked_ = false; start_ = last_ = 0; }
private:
    void enable();
    Send send_;
    std::atomic<bool> unlocked_{false};
    double start_ = 0, last_ = 0;
};
