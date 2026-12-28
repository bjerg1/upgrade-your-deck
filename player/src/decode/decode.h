// Eine Audiodatei vollständig in den Speicher holen. Die Wiedergabe darf beginnen, während noch dekodiert wird.
#pragma once
#include <atomic>
#include <cstdlib>
#include <algorithm>
#include <memory>
#include "../util.h"

struct Audio {
    float* pcm = nullptr;               // Stereo, verschachtelt, in der Rate der Datei
    int64_t cap = 0;                    // Platz in Frames
    double sr = 44100;
    std::atomic<int64_t> ready{0};      // so viele Frames sind fertig
    std::atomic<bool> done{false}, stop{false};
    bool cut = false;                   // vor dem Ende abgebrochen, z. B. Stick gezogen; gilt, sobald done
    ~Audio() { free(pcm); }
};
// Kopf lesen und Platz anlegen; seconds = Länge laut Datenbank (0 = unbekannt). nullptr und err bei Fehler.
struct DecodeJob;
std::shared_ptr<DecodeJob> decode_open(const fs::path& file, double seconds, std::string& err);
std::shared_ptr<Audio> decode_audio(const std::shared_ptr<DecodeJob>& j);
void decode_run(const std::shared_ptr<DecodeJob>& j);      // blockiert bis zum Ende oder bis audio->stop
