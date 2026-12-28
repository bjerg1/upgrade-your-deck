// Blättern in Ordnern und Playlists, wie es die Monitore zeigen. Kein Bezug zu Tasten oder Netz.
#pragma once
#include <functional>
#include <set>
#include "library.h"

class Browse {
public:
    enum Key { TURN, PRESS, BACK, VIEW };
    explicit Browse(const Library& l) : lib_(l) {}
    void reset();                                           // nach Stickwechsel
    void key(Key k, int val, double now);                   // val: Schritte bzw. Deck 1..4
    // Maus und Touch: genau die angetippte Zeile, gezählt ab 0. Die Liste bleibt dabei stehen. id: Track, der dort zu sehen war, 0 = egal
    void tap(int no, uint32_t id, double now);
    void load(uint32_t id, int deck, double now);           // dieser Track aus der offenen Playlist, wo die Markierung auch steht
    void close() { if (until_) { until_ = 0; menu_ = false; seq_++; } }
    void tick(double now);                                  // Zeitablauf und Meldungen
    bool open(double now) const { return now < until_; }
    const Node* list() const { return list_; }              // offene Playlist
    int seq() const { return seq_; }
    std::string json(const std::set<uint32_t>& loaded) const;
    void say(const std::string& text, const char* kind, double now, double secs);
    std::function<void(int deck, uint32_t id)> on_load;
    std::function<void()> on_settings;
    void touch() { seq_++; }
private:
    static constexpr int ROWS = 12;
    static constexpr double OPEN_S = 30;
    struct Lvl { uint32_t id; int sel; };
    std::vector<const Node*> kids() const { return lib_.children(path_.back().id); }
    std::string row(uint32_t id, int no, const std::set<uint32_t>& on) const;
    const Library& lib_;
    std::vector<Lvl> path_{{0, 0}};
    const Node* list_ = nullptr;
    int sel_ = 0, top_ = 0, msel_ = 0, seq_ = 0;
    bool menu_ = false;
    double until_ = 0, quiet_ = 0, w0_ = 0, w1_ = 0, msg_end_ = 0;
    std::string msg_, kind_;
};
std::string jstr(const std::string& s);                     // Text als JSON
