// Zeitstreckung ohne Änderung der Tonhöhe, für MASTER TEMPO und KEY SYNC. Hülle um Signalsmith Stretch, damit nur stretch.cpp die Bibliothek kennt.
#pragma once
#include <memory>

constexpr double BLOCK_S = 0.12, HOP_S = 0.03;     // Blocklänge und Schrittweite in Sekunden

class Stretch {
public:
    explicit Stretch(double rate);
    ~Stretch();
    int lat_in() const, lat_out() const;        // so weit muss die Eingabe der Ausgabe voraus sein: lat_in + lat_out * Tempo
    int block() const, history() const;         // Blocklänge; so viel Eingabe braucht start()
    void start(const float* in, int n, double rate);        // neu ansetzen, in ist die Vorgeschichte; die ersten block() Frames danach sind noch nicht brauchbar
    void run(const float* in, int n, float* out, int m);        // Stereo, verschachtelt
private:
    struct Impl;
    std::unique_ptr<Impl> d_;
};
