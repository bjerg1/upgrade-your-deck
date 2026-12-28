// Einstellungen der Oberfläche. Reihenfolge und Werte wie SETS in web/kern.js.
#pragma once
#include <map>
#include <mutex>
#include "../util.h"

class Settings {
public:
    explicit Settings(const std::string& file);
    std::string json();
    bool open(double now) { std::lock_guard<std::mutex> l(m_); return now < until_; }
    void show(bool on, double now);
    void set(const std::string& key, const std::string& val, double now);   // Wert als Text, look als "1"/"2"
    bool knob(int turn, bool press, bool back, double now);                 // wahr: gehörte den Einstellungen
    std::string get(const std::string& key) { std::lock_guard<std::mutex> l(m_); return w_[key]; }
    void toggle_view();
    void screen(const std::string& which) { std::lock_guard<std::mutex> l(m_); (which == "both" ? both_ : one_) = true; }      // ein Fenster hat sich gemeldet: 1, 2 oder both
    int zoom() { return atoi(get("zoom").c_str()); }       // 0 = ganz nah .. 6, für alle Fenster gleich
    void zoom_step(int n);
    void tick(double now);                                  // schreibt Änderungen kurz danach in die Datei
    static std::vector<std::string> keys();
private:
    void put(const std::string& k, const std::string& v);
    void save() { dirty_ = now_s(); }
    std::string next_view(const std::string& v, bool deep) const;
    std::mutex m_;
    std::string file_;
    std::map<std::string, std::string> w_;
    int si_ = 0;
    double until_ = 0, dirty_ = 0;
    bool one_ = false, both_ = false;           // welche Fenster offen sind; ein Bildschirm für beide Seiten zeigt immer beide Decks
};
