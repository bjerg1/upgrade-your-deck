#include "browse.h"
#include <algorithm>

std::string jstr(const std::string& s)
{
    std::string o = "\"";
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { o += '\\'; o += (char)c; }
        else if (c < 32) { char b[8]; snprintf(b, sizeof b, "\\u%04x", c); o += b; }
        else o += (char)c;
    }
    return o + "\"";
}

void Browse::reset() { path_ = {{0, 0}}; list_ = nullptr; sel_ = top_ = 0; menu_ = false; seq_++; }
void Browse::say(const std::string& t, const char* k, double now, double s) { msg_ = t; kind_ = k; msg_end_ = now + s; seq_++; }
void Browse::tick(double now) { if (msg_end_ && now > msg_end_) { msg_end_ = 0; msg_.clear(); seq_++; } }

void Browse::key(Key k, int v, double now)
{
    if (now < quiet_) return;
    seq_++;
    if (!open(now)) {
        if (k == BACK) return;
        until_ = now + OPEN_S;
        w0_ = w1_ = k == TURN ? now : 0;
        return;
    }
    if (k == VIEW) { until_ = 0; return; }
    if (k == TURN && now - w1_ < 0.25 && now - w0_ < 0.7) { w1_ = now; return; }       // Rest der Drehung, die nur öffnen sollte
    until_ = now + OPEN_S; w1_ = 0;
    if (menu_) {
        if (k == TURN) msel_ = clampv(msel_ + v, 0, 1);
        else if (k == BACK) { menu_ = false; until_ = 0; }
        else { menu_ = false; if (msel_ == 1) { until_ = 0; if (on_settings) on_settings(); } }
        return;
    }
    if (k == TURN) {
        if (list_) {
            int n = (int)list_->tracks.size();
            sel_ = clampv(sel_ + v, 0, std::max(0, n - 1));
            top_ = sel_ >= top_ + ROWS ? sel_ - ROWS + 1 : std::min(top_, sel_);
        } else path_.back().sel = clampv(path_.back().sel + v, 0, std::max(0, (int)kids().size() - 1));
    } else if (k == BACK) {
        if (list_) list_ = nullptr;
        else if (path_.size() > 1) path_.pop_back();
        else { menu_ = true; msel_ = 0; }
    } else if (list_) {
        if (list_->tracks.empty()) return;
        quiet_ = now + 0.6; until_ = 0; msg_.clear();
        if (on_load) on_load(v, list_->tracks[sel_]);
    } else {
        auto c = kids();
        if (c.empty()) return;
        const Node* n = c[std::min<size_t>(path_.back().sel, c.size() - 1)];
        if (n->folder) path_.push_back({n->id, 0});
        else { list_ = n; sel_ = top_ = 0; }
    }
}

void Browse::tap(int no, uint32_t id, double now)
{
    if (now < quiet_ || !open(now) || no < 0) return;
    if (menu_) msel_ = std::min(no, 1);
    else if (list_) {
        if (no >= (int)list_->tracks.size() || (id && list_->tracks[no] != id)) return;     // inzwischen eine andere Liste
        sel_ = no;
        if (sel_ < top_ || sel_ >= top_ + ROWS) top_ = std::max(0, sel_ - ROWS / 2);
    } else if (no < (int)kids().size()) path_.back().sel = no;
    until_ = now + OPEN_S; w0_ = w1_ = 0;
    seq_++;
}
void Browse::load(uint32_t id, int deck, double now)
{
    if (now < quiet_ || !open(now) || menu_ || !list_) return;
    auto i = std::find(list_->tracks.begin(), list_->tracks.end(), id);
    if (i == list_->tracks.end()) return;
    if (list_->tracks[clampv(sel_, 0, (int)list_->tracks.size() - 1)] != id) sel_ = (int)(i - list_->tracks.begin());
    quiet_ = now + 0.6; until_ = 0; msg_.clear(); seq_++;
    if (on_load) on_load(deck, id);
}

std::string Browse::row(uint32_t id, int no, const std::set<uint32_t>& on) const
{
    const TrackInfo* t = lib_.track(id);
    if (!t) return "{}";
    char b[32];
    snprintf(b, sizeof b, "%.1f", t->bpm);
    return "{\"id\":" + std::to_string(id) + ",\"title\":" + jstr(t->title) + ",\"artist\":" + jstr(t->artist) + ",\"bpm\":" + b +
           ",\"key\":" + jstr(t->key) + ",\"loaded\":" + (on.count(id) ? "true" : "false") + ",\"no\":" + std::to_string(no) + "}";
}

std::string Browse::json(const std::set<uint32_t>& on) const
{
    std::string msg = msg_.empty() ? "null" : "{\"text\":" + jstr(msg_) + ",\"kind\":" + jstr(kind_) + "}";
    std::string o = "{\"lib\":true,\"msg\":" + msg;
    auto rows = [&](const Node* n, int top) {
        std::string r = "[";
        for (int i = top; i < (int)n->tracks.size() && i < top + ROWS; i++) r += (i > top ? "," : "") + row(n->tracks[i], i + 1, on);
        return r + "]";
    };
    if (menu_)
        return o + ",\"focus\":\"tree\",\"title\":\"SOURCE\",\"count\":null,\"sel\":null,\"tree\":[{\"name\":\"USB1\",\"level\":0,\"pl\":false,\"n\":\"\"},"
                   "{\"name\":\"Settings\",\"level\":0,\"pl\":false,\"n\":\"\"}],\"tree_sel\":" + std::to_string(msel_) + ",\"rows\":[]}";
    if (list_)
        return o + ",\"focus\":\"list\",\"title\":" + jstr(list_->name) + ",\"count\":" + std::to_string(list_->tracks.size()) +
               ",\"sel\":" + (list_->tracks.empty() ? "null" : std::to_string(sel_ - top_)) + ",\"rows\":" + rows(list_, top_) + "}";
    auto c = kids();
    int s = path_.back().sel;
    const Node* cur = lib_.node(path_.back().id);
    o += ",\"focus\":\"tree\",\"title\":" + jstr(cur ? cur->name : "PLAYLIST") + ",\"count\":null,\"sel\":null,\"tree\":[";
    for (size_t i = 0; i < c.size(); i++)
        o += (i ? "," : "") + std::string("{\"name\":") + jstr(c[i]->name) + ",\"level\":0,\"pl\":" + (c[i]->folder ? "false" : "true") + ",\"n\":" + std::to_string(c[i]->tracks.size()) + "}";
    return o + "],\"tree_sel\":" + (c.empty() ? "null" : std::to_string(s)) + ",\"rows\":" + (s < (int)c.size() ? rows(c[s], 0) : "[]") + "}";
}
