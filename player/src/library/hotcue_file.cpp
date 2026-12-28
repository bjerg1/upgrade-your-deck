#include "hotcue_file.h"
#include <cstdio>
#ifdef _WIN32
#include <io.h>
#else
#include <unistd.h>
#endif
#include <cstring>

static uint32_t be32(const Bytes& b, size_t o) { return (uint32_t)b[o] << 24 | b[o + 1] << 16 | b[o + 2] << 8 | b[o + 3]; }
static uint32_t be16(const Bytes& b, size_t o) { return (uint32_t)b[o] << 8 | b[o + 1]; }
static void put32(Bytes& b, size_t o, uint32_t v) { for (int i = 0; i < 4; i++) b[o + i] = (uint8_t)(v >> (24 - 8 * i)); }
static void put16(Bytes& b, size_t o, uint32_t v) { b[o] = (uint8_t)(v >> 8); b[o + 1] = (uint8_t)v; }

// PCPT, 56 Bytes: für ältere Geräte, in .DAT die Pads A bis C, in .EXT D bis H
static Bytes pcpt(const FileCue& c)
{
    Bytes e(0x38, 0);
    memcpy(e.data(), "PCPT", 4);
    put32(e, 4, 0x1C); put32(e, 8, 0x38); put32(e, 12, c.pad);
    put32(e, 20, 0x00010000); put32(e, 24, 0xFFFFFFFF);
    const bool loop = c.loop_ms > c.ms;
    put32(e, 28, loop ? 0x020003E8 : 0x010003E8);
    put32(e, 32, c.ms); put32(e, 36, loop ? c.loop_ms : 0xFFFFFFFF);
    return e;
}
// PCP2, 88 Bytes: alle Pads, mit Farbe und Länge des Loops
static Bytes pcp2(const FileCue& c)
{
    Bytes e(0x58, 0);
    memcpy(e.data(), "PCP2", 4);
    put32(e, 4, 0x10); put32(e, 8, 0x58); put32(e, 12, c.pad);
    const bool loop = c.loop_ms > c.ms;
    put32(e, 16, loop ? 0x020003E8 : 0x010003E8);
    put32(e, 20, c.ms); put32(e, 24, loop ? c.loop_ms : 0xFFFFFFFF);
    put32(e, 28, 0x00010000);
    if (loop) { put16(e, 36, c.num); put16(e, 38, c.den); }
    e[45] = c.r; e[46] = c.g; e[47] = c.b;
    return e;
}

Bytes with_hot_cue(const Bytes& raw, bool ext, const FileCue& c)
{
    if (raw.size() < 12 || memcmp(raw.data(), "PMAI", 4) || be32(raw, 8) != raw.size() || c.pad < 1 || c.pad > 8) return {};
    size_t o = be32(raw, 4);
    if (o < 12 || o > raw.size()) return {};
    Bytes out(raw.begin(), raw.begin() + o);
    int lists = 0, lists2 = 0;
    while (o < raw.size()) {
        if (raw.size() - o < 12) return {};
        const size_t lh = be32(raw, o + 4), lt = be32(raw, o + 8);
        if (lh < 12 || lt < lh || lt > raw.size() - o) return {};
        const bool one = !memcmp(&raw[o], "PCOB", 4), two = !memcmp(&raw[o], "PCO2", 4);
        if (!(one || two) || lh < (one ? 24u : 20u) || be32(raw, o + 12) != 1) { out.insert(out.end(), raw.begin() + o, raw.begin() + o + lt); o += lt; continue; }
        const size_t n_at = one ? 18 : 16, start = out.size();
        uint32_t n = 0, seen = 0;
        out.insert(out.end(), raw.begin() + o, raw.begin() + o + lh);
        const bool here = two || (ext ? c.pad > 3 : c.pad <= 3);
        if (here && c.on) { Bytes e = one ? pcpt(c) : pcp2(c); out.insert(out.end(), e.begin(), e.end()); n++; }
        for (size_t e = o + lh; e < o + lt; seen++) {
            if (o + lt - e < 16 || memcmp(&raw[e], one ? "PCPT" : "PCP2", 4)) return {};
            const size_t le = be32(raw, e + 8);
            if (le < 16 || le > o + lt - e) return {};
            if (!here || be32(raw, e + 12) != (uint32_t)c.pad) { out.insert(out.end(), raw.begin() + e, raw.begin() + e + le); n++; }
            e += le;
        }
        if (seen != be16(raw, o + n_at)) return {};
        put16(out, start + n_at, n);
        put32(out, start + 8, (uint32_t)(out.size() - start));
        (one ? lists : lists2)++;
        o += lt;
    }
    if (lists != 1 || lists2 != (ext ? 1 : 0)) return {};
    put32(out, 8, (uint32_t)out.size());
    return out;
}

static bool store(const std::string& file, const Bytes& b)
{
#ifdef _WIN32
    FILE* f = _wfopen(upath(file).c_str(), L"wb");
#else
    FILE* f = fopen(file.c_str(), "wb");
#endif
    if (!f) return false;
    bool ok = fwrite(b.data(), 1, b.size(), f) == b.size() && !fflush(f);
#ifdef _WIN32
    ok = ok && !_commit(_fileno(f));            // bis auf den Stick, nicht nur in den Zwischenspeicher: er kann gleich abgezogen werden
#else
    ok = ok && !fsync(fileno(f));
#endif
    if (fclose(f) || !ok) return false;
    return slurp(upath(file)) == b;             // zurücklesen
}

CueWrite write_hot_cue(const std::string& dat, const std::string& backup, const FileCue& c, std::string& err)
{
    const std::string base = dat.substr(0, dat.rfind('.'));
    const char* EXT[2] = {".EXT", ".DAT"};
    Bytes old[2], neu[2];
    std::error_code e;
    for (int i = 0; i < 2; i++) {               // erst alles prüfen, dann schreiben
        old[i] = slurp(upath(base + EXT[i]));
        if (old[i].empty()) { err = "cannot read the analysis file"; return CueWrite::RETRY; }
        neu[i] = with_hot_cue(old[i], i == 0, c);
        if (neu[i].empty()) { err = "unknown file layout"; return CueWrite::REFUSED; }
    }
    for (int i = 0; i < 2; i++) {
        if (neu[i] == old[i]) continue;
        const std::string file = base + EXT[i], save = backup + EXT[i], tmp = file + ".new";
        if (!fs::exists(upath(save), e)) {
            fs::create_directories(upath(save).parent_path(), e);
            if (!store(save, old[i])) { fs::remove(upath(save), e); err = "cannot save a backup"; return CueWrite::RETRY; }
        }
        // neben das Original schreiben, zurücklesen, dann tauschen
        const bool ok = store(tmp, neu[i]);
        e.clear();
        if (ok) fs::rename(upath(tmp), upath(file), e);
        if (!ok || e) { std::error_code x; fs::remove(upath(tmp), x); err = "cannot write to the stick"; return CueWrite::RETRY; }
    }
    return CueWrite::DONE;
}
