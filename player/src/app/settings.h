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
private:
    void put(const std::string& k, const std::string& v);
    void save();
    std::mutex m_;
    std::string file_;
    std::map<std::string, std::string> w_;
    int si_ = 0;
    double until_ = 0;
};
