#include "hotcues.h"
#include <sstream>

// Eine Zeile je Hot Cue: Pad, Anfang und Ende in ms (-1 = keins), Pfad
HotCues::HotCues(const std::string& file) : file_(file)
{
    std::ifstream f(upath(file_));
    for (std::string l; std::getline(f, l);) {
        std::istringstream s(l);
        int pad;
        double in, out;
        std::string track;
        if (s >> pad >> in >> out && s.get() == '\t' && std::getline(s, track) && pad >= 1 && pad <= 8 && !track.empty()) m_[track][pad - 1] = {in < 0 ? -1 : in / 1000, out < 0 ? -1 : out / 1000};
    }
}
void HotCues::set(const std::string& track, int pad, Cue c)
{
    m_[track][pad] = c;
    save();
}
void HotCues::done(const std::string& track, int pad, Cue c)
{
    auto t = m_.find(track);
    if (t == m_.end()) return;
    auto p = t->second.find(pad);
    if (p == t->second.end() || p->second.in != c.in || p->second.out != c.out) return;
    t->second.erase(p);
    if (t->second.empty()) m_.erase(t);
    save();
}
void HotCues::save()
{
    // erst daneben schreiben, dann tauschen: so bleibt die Datei auch bei einem Absturz heil
    const std::string neu = file_ + ".new";
    {
        std::ofstream f(upath(neu), std::ios::binary);
        for (auto& [t, pads] : m_) for (auto& [p, q] : pads) {
            char b[80];
            snprintf(b, sizeof b, "%d %.1f %.1f\t", p + 1, q.in < 0 ? -1 : q.in * 1000, q.out < 0 ? -1 : q.out * 1000);
            f << b << t << '\n';
        }
        if (!f.flush()) return;
    }
    std::error_code e;
    fs::rename(upath(neu), upath(file_), e);
}
