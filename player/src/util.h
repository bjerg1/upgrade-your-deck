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
inline fs::path upath(const std::string& utf8) { return fs::u8path(utf8); }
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
