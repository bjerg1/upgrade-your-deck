#include "hotcues.h"
#include <cmath>
#include <sstream>

static double sec(double ms) { return ms < 0 ? -1 : ms / 1000; }
static double ms(double s) { return s < 0 ? -1 : s * 1000; }

bool HotCues::Cue::same(const Cue& o) const
{
    if (in < 0 || o.in < 0) return in < 0 && o.in < 0;
    const bool a = out > in, b = o.out > o.in;
    return fabs(in - o.in) < 0.0015 && a == b && (!a || fabs(out - o.out) < 0.0015);
}

// Eine Zeile je Hot Cue: Pad, Anfang und Ende in ms (-1 = keins), Tab, @Stick, Tab, Anfang und Ende vorher auf dem Stick, Tab, Pfad.
// Ältere Versionen schrieben hinter dem ersten Tab gleich den Pfad.
HotCues::HotCues(const std::string& file) : file_(file)
{
    std::ifstream f(upath(file_), std::ios::binary);
    for (std::string l; std::getline(f, l);) {
        while (!l.empty() && l.back() == '\r') l.pop_back();
        std::istringstream s(l);
        int pad;
        double in, out, win, wout;
        std::string rest, track;
        if (!(s >> pad >> in >> out) || s.get() != '\t' || !std::getline(s, rest) || pad < 1 || pad > 8 || rest.empty()) continue;
        const Cue c{sec(in), sec(out)};
        if (rest[0] != '@') { old_[rest][pad - 1] = c; continue; }
        const size_t t = rest.find('\t');
        if (t == std::string::npos) continue;
        std::istringstream w(rest.substr(t + 1));
        if (w >> win >> wout && w.get() == '\t' && std::getline(w, track) && !track.empty()) m_[{rest.substr(1, t - 1), track}][pad - 1] = {c, {sec(win), sec(wout)}};
    }
}
void HotCues::set(const std::string& stick, const std::string& track, int pad, Cue c, Cue was)
{
    m_[{stick, track}][pad] = {c, was};
    if (auto o = old_.find(track); o != old_.end()) { o->second.erase(pad); if (o->second.empty()) old_.erase(o); }
    save();
}
std::map<int, HotCues::Cue> HotCues::on_load(const std::string& stick, const std::string& track, const Cue now[8], std::vector<int>* lost, bool sure)
{
    std::map<int, Cue> o;
    if (auto i = old_.find(track); i != old_.end()) for (auto& [p, c] : i->second) if (c.in >= 0 && now[p].in < 0) o[p] = c;
    auto i = m_.find({stick, track});
    if (i == m_.end()) return o;
    bool gone = false;
    for (auto e = i->second.begin(); e != i->second.end();) {
        const int p = e->first;
        o.erase(p);
        if (!sure || (!e->second.cue.same(now[p]) && e->second.was.same(now[p]))) { o[p] = e->second.cue; ++e; continue; }
        if (!e->second.cue.same(now[p]) && lost) lost->push_back(p);
        e = i->second.erase(e);
        gone = true;
    }
    if (i->second.empty()) m_.erase(i);
    if (gone) save();
    return o;
}
void HotCues::done(const std::string& stick, const std::string& track, int pad, Cue c)
{
    auto t = m_.find({stick, track});
    if (t == m_.end()) return;
    auto p = t->second.find(pad);
    if (p == t->second.end() || p->second.cue.in != c.in || p->second.cue.out != c.out) return;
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
        char b[80];
        for (auto& [t, pads] : old_) for (auto& [p, q] : pads) {
            snprintf(b, sizeof b, "%d %.1f %.1f\t", p + 1, ms(q.in), ms(q.out));
            f << b << t << '\n';
        }
        for (auto& [k, pads] : m_) for (auto& [p, e] : pads) {
            snprintf(b, sizeof b, "%d %.1f %.1f\t@", p + 1, ms(e.cue.in), ms(e.cue.out));
            f << b << k.first;
            snprintf(b, sizeof b, "\t%.1f %.1f\t", ms(e.was.in), ms(e.was.out));
            f << b << k.second << '\n';
        }
        if (!f.flush()) return;
    }
    std::error_code e;
    fs::rename(upath(neu), upath(file_), e);
}
