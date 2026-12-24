// Selbst gesetzte und gelöschte Hot Cues, die noch nicht auf dem Stick stehen. Sie warten in einer Datei auf dem Rechner.
#pragma once
#include <map>
#include "../util.h"

class HotCues {
public:
    struct Cue { double in = -1, out = -1; };           // in < 0: gelöscht, out > in: Loop
    explicit HotCues(const std::string& file);
    void set(const std::string& track, int pad, Cue c); // track = Pfad der Datei auf dem Stick
    const std::map<int, Cue>* of(const std::string& track) const { auto i = m_.find(track); return i == m_.end() ? nullptr : &i->second; }
    void done(const std::string& track, int pad, Cue c);        // steht auf dem Stick; wurde das Pad inzwischen geändert, bleibt es
    const std::map<std::string, std::map<int, Cue>>& all() const { return m_; }
private:
    void save();
    std::string file_;
    std::map<std::string, std::map<int, Cue>> m_;
};
