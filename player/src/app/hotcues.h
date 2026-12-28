// Selbst gesetzte und gelöschte Hot Cues, die noch nicht auf dem Stick stehen. Sie warten in einer Datei auf dem Rechner.
// Sie gehören immer zu genau einem Stick: Auf dem eines anderen DJs liegt oft dieselbe Datei am selben Ort.
#pragma once
#include <map>
#include <vector>
#include "../util.h"

class HotCues {
public:
    struct Cue {                                        // in < 0: keiner bzw. gelöscht, out > in: Loop
        double in = -1, out = -1;
        bool same(const Cue& o) const;                  // auf die ms genau, wie rekordbox speichert
    };
    struct Entry { Cue cue, was; };                     // was: so stand das Pad auf dem Stick, als es geändert wurde
    explicit HotCues(const std::string& file);
    void set(const std::string& stick, const std::string& track, int pad, Cue c, Cue was);     // track = Pfad der Datei auf dem Stick
    // sure = false: der Stick war nicht richtig zu lesen, dann wird nichts verworfen.
    // Was gilt, wenn das hier auf dem Stick steht? Wurde dort inzwischen etwas geändert, gilt der Stick, und das Eigene ist erledigt (lost).
    std::map<int, Cue> on_load(const std::string& stick, const std::string& track, const Cue now[8], std::vector<int>* lost = nullptr, bool sure = true);
    const std::map<int, Entry>* of(const std::string& stick, const std::string& track) const { auto i = m_.find({stick, track}); return i == m_.end() ? nullptr : &i->second; }
    void done(const std::string& stick, const std::string& track, int pad, Cue c);             // erledigt; wurde das Pad inzwischen geändert, bleibt es
    bool waiting(const std::string& stick) const { auto i = m_.lower_bound({stick, ""}); return i != m_.end() && i->first.first == stick; }
private:
    void save();
    std::string file_;
    std::map<std::pair<std::string, std::string>, std::map<int, Entry>> m_;
    std::map<std::string, std::map<int, Cue>> old_;     // aus Versionen, die den Stick nicht vermerkt haben: füllen nur leere Pads
};
