// Kleine Helfer, die überall gebraucht werden.
#pragma once
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

using Bytes = std::vector<uint8_t>;
namespace fs = std::filesystem;

inline double now_s() { using namespace std::chrono; return duration<double>(steady_clock::now().time_since_epoch()).count(); }
// Macht aus beliebigen Bytes gültiges UTF-8. Was keins ist, gilt als einzelnes Latin-1-Zeichen: so finden sich auch alte Dateinamen
inline std::string utf8(const std::string& s)
{
    std::string o;
    for (size_t i = 0; i < s.size();) {
        const uint8_t c = (uint8_t)s[i];
        const int n = c < 0x80 ? 1 : c >= 0xC2 && c < 0xE0 ? 2 : c >= 0xE0 && c < 0xF0 ? 3 : c >= 0xF0 && c < 0xF5 ? 4 : 0;
        bool ok = n && i + n <= s.size();
        for (int k = 1; ok && k < n; k++) ok = ((uint8_t)s[i + k] & 0xC0) == 0x80;
        if (ok && n > 2) {                      // zu lang geschrieben, halbes Ersatzzeichen oder jenseits von Unicode
            const uint8_t d = (uint8_t)s[i + 1];
            ok = !(c == 0xE0 && d < 0xA0) && !(c == 0xED && d >= 0xA0) && !(c == 0xF0 && d < 0x90) && !(c == 0xF4 && d >= 0x90);
        }
        if (ok) { o.append(s, i, n); i += n; }
        else { o += (char)(0xC0 | c >> 6); o += (char)(0x80 | (c & 63)); i++; }
    }
    return o;
}
inline fs::path upath(const std::string& s) { return fs::u8path(utf8(s)); }       // u8path wirft bei ungültigen Zeichen
inline Bytes slurp(const fs::path& p)
{
    std::ifstream f(p, std::ios::binary | std::ios::ate);
    if (!f) return {};
    auto n = f.tellg();
    if (n <= 0) return {};
    Bytes b((size_t)n);
    f.seekg(0);
    f.read((char*)b.data(), n);
    b.resize((size_t)f.gcount());
    return b;
}
template <class T> T clampv(T x, T a, T b) { return x < a ? a : x > b ? b : x; }
