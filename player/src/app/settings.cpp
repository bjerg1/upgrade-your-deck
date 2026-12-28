#include "settings.h"
#include <algorithm>

namespace {
struct Set { const char* key; std::vector<std::string> val; };
const std::vector<Set> SETS = {{"look", {"1", "2"}}, {"theme", {"nacht", "eis", "glut", "neon", "wald", "mono", "tag"}}, {"farbe", {"dezent", "kraeftig"}},
    {"wave", {"theme", "std", "rgb"}}, {"phase", {"spur", "punkt", "block", "aus"}}, {"phase2", {"an", "aus"}}, {"ms", {"an", "aus"}}, {"view", {"solo", "dual", "duo", "quad"}}, {"pegel", {"nach", "vor"}}};
// Merkt sich der Player auch, stehen aber nicht im Fenster
const std::vector<Set> MORE = {{"zoom", {"0", "1", "2", "3", "4", "5", "6"}}, {"zeit", {"rest", "lauf"}}};
constexpr double ZU = 60;       // Sekunden ohne Eingabe, danach schließt das Fenster
int index(const Set& s, const std::string& v) { auto i = std::find(s.val.begin(), s.val.end(), v); return i == s.val.end() ? -1 : (int)(i - s.val.begin()); }
}

Settings::Settings(const std::string& file) : file_(file)
{
    for (auto& s : SETS) w_[s.key] = s.val[0];
    for (auto& s : MORE) w_[s.key] = s.val[0];
    w_["zoom"] = "3";
    put("look", "2");
    std::ifstream f(upath(file_));
    for (std::string l; std::getline(f, l);) {
        auto e = l.find('=');
        if (e == std::string::npos) continue;
        for (auto* all : {&SETS, &MORE}) for (auto& s : *all) if (l.substr(0, e) == s.key && index(s, l.substr(e + 1)) >= 0) w_[s.key] = l.substr(e + 1);
    }
}
std::vector<std::string> Settings::keys() { std::vector<std::string> k; for (auto* all : {&SETS, &MORE}) for (auto& s : *all) k.push_back(s.key); return k; }
void Settings::tick(double now)
{
    std::lock_guard<std::mutex> l(m_);
    if (!dirty_ || now - dirty_ < 0.3) return;
    dirty_ = 0;
    const std::string neu = file_ + ".new";     // erst daneben, dann tauschen: bei voller Platte bleibt die alte Datei
    {
        std::ofstream f(upath(neu), std::ios::binary);
        for (auto* all : {&SETS, &MORE}) for (auto& s : *all) f << s.key << '=' << w_[s.key] << '\n';
        if (!f.flush()) return;
    }
    std::error_code e;
    fs::rename(upath(neu), upath(file_), e);
}
void Settings::put(const std::string& k, const std::string& v)
{
    for (auto* all : {&SETS, &MORE}) for (auto& s : *all) if (k == s.key && index(s, v) >= 0) {
        const bool other = w_[k] != v;
        w_[k] = v;
        if (k == "look" && other) { w_["phase"] = v == "1" ? "punkt" : "spur"; w_["ms"] = v == "1" ? "aus" : "an"; }     // jedes Design bringt sein Phasemeter mit
    }
}
void Settings::set(const std::string& k, const std::string& v, double now)
{
    std::lock_guard<std::mutex> l(m_);
    put(k, v);
    for (size_t i = 0; i < SETS.size(); i++) if (k == SETS[i].key) si_ = (int)i;
    if (now < until_) until_ = now + ZU;
    save();
}
void Settings::show(bool on, double now) { std::lock_guard<std::mutex> l(m_); until_ = on ? now + ZU : 0; }
bool Settings::knob(int turn, bool press, bool back, double now)
{
    std::lock_guard<std::mutex> l(m_);
    if (now >= until_) return false;
    until_ = now + ZU;
    if (turn) si_ = clampv(si_ + turn, 0, (int)SETS.size() - 1);
    else if (press) { auto& s = SETS[si_]; put(s.key, std::string(s.key) == "view" ? next_view(w_["view"], true) : s.val[(index(s, w_[s.key]) + 1) % s.val.size()]); save(); }
    else if (back) until_ = 0;
    return true;
}
// deep: alle Layouts der Reihe nach, sonst nur zwischen einem und zwei Decks je Seite
std::string Settings::next_view(const std::string& v, bool deep) const
{
    if (both_ && !one_) return v == "quad" || v == "dual" ? "duo" : "quad";
    if (deep) return v == "solo" ? "dual" : v == "dual" ? "duo" : v == "duo" ? "quad" : "solo";
    return v == "solo" ? "dual" : v == "dual" ? "solo" : v == "duo" ? "quad" : "duo";
}
void Settings::zoom_step(int n)
{
    std::lock_guard<std::mutex> l(m_);
    const std::string z = std::to_string(clampv(atoi(w_["zoom"].c_str()) + n, 0, 6));
    if (z != w_["zoom"]) { w_["zoom"] = z; save(); }
}
void Settings::toggle_view()
{
    std::lock_guard<std::mutex> l(m_);
    put("view", next_view(w_["view"], false));
    save();
}
std::string Settings::json()
{
    std::lock_guard<std::mutex> l(m_);
    std::string o = "{";
    for (auto& s : SETS) o += std::string("\"") + s.key + "\":" + (std::string(s.key) == "look" ? w_[s.key] : "\"" + w_[s.key] + "\"") + ",";
    return o + "\"open\":" + (now_s() < until_ ? "true" : "false") + ",\"si\":" + std::to_string(si_) + "}";
}
