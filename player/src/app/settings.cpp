#include "settings.h"
#include <algorithm>

namespace {
struct Set { const char* key; std::vector<std::string> val; };
const std::vector<Set> SETS = {{"look", {"1", "2"}}, {"theme", {"nacht", "eis", "glut", "neon", "wald", "mono", "tag"}}, {"farbe", {"dezent", "kraeftig"}},
    {"wave", {"theme", "std", "rgb"}}, {"phase", {"spur", "punkt", "block", "aus"}}, {"phase2", {"an", "aus"}}, {"ms", {"an", "aus"}}, {"view", {"solo", "dual", "duo", "quad"}}, {"pegel", {"nach", "vor"}}};
constexpr double ZU = 60;       // Sekunden ohne Eingabe, danach schließt das Fenster
int index(const Set& s, const std::string& v) { auto i = std::find(s.val.begin(), s.val.end(), v); return i == s.val.end() ? -1 : (int)(i - s.val.begin()); }
}

Settings::Settings(const std::string& file) : file_(file)
{
    for (auto& s : SETS) w_[s.key] = s.val[0];
    put("look", "2");
    std::ifstream f(upath(file_));
    for (std::string l; std::getline(f, l);) {
        auto e = l.find('=');
        if (e == std::string::npos) continue;
        for (auto& s : SETS) if (l.substr(0, e) == s.key && index(s, l.substr(e + 1)) >= 0) w_[s.key] = l.substr(e + 1);
    }
}
void Settings::save() { std::ofstream f(upath(file_)); for (auto& s : SETS) f << s.key << '=' << w_[s.key] << '\n'; }
void Settings::put(const std::string& k, const std::string& v)
{
    for (auto& s : SETS) if (k == s.key && index(s, v) >= 0) {
        w_[k] = v;
        if (k == "look") { w_["phase"] = v == "1" ? "punkt" : "spur"; w_["ms"] = v == "1" ? "aus" : "an"; }     // jedes Design bringt sein Phasemeter mit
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
    else if (press) { auto& s = SETS[si_]; put(s.key, s.val[(index(s, w_[s.key]) + 1) % s.val.size()]); save(); }
    else if (back) until_ = 0;
    return true;
}
void Settings::toggle_view()
{
    std::lock_guard<std::mutex> l(m_);
    std::string v = w_["view"];
    put("view", v == "solo" ? "dual" : v == "dual" ? "solo" : v == "duo" ? "quad" : "duo");
    save();
}
std::string Settings::json()
{
    std::lock_guard<std::mutex> l(m_);
    std::string o = "{";
    for (auto& s : SETS) o += std::string("\"") + s.key + "\":" + (std::string(s.key) == "look" ? w_[s.key] : "\"" + w_[s.key] + "\"") + ",";
    return o + "\"open\":" + (now_s() < until_ ? "true" : "false") + ",\"si\":" + std::to_string(si_) + "}";
}
