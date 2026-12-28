// Hält die Verbindung zu Controller und Ton: merkt, wenn etwas abgezogen wird oder stehen bleibt, sagt es und verbindet neu.
// Kennt weder Windows noch den Treiber, deshalb ohne Gerät prüfbar.
#pragma once
#include <atomic>
#include <functional>
#include <mutex>
#include <string>

struct LinkIo {
    std::function<bool()> lost;                         // das Gerät hat sich beim Lesen oder Schreiben als weg gemeldet
    std::function<bool()> present;                      // steht der verbundene Controller noch in der Geräteliste?
    std::function<bool(std::string& err)> connect;      // Controller suchen und öffnen
    std::function<void()> disconnect;
    std::function<bool(std::string& err)> sound_on;
    std::function<void()> sound_off;
    std::function<long()> blocks;                       // zählt, solange der Treiber Ton abholt
    std::function<bool()> reset;                        // wahr: der Treiber möchte neu geöffnet werden (nur einmal je Bitte)
    std::function<void(const std::string&)> say;        // Protokoll
};

class Link {
public:
    explicit Link(LinkIo io) : io_(std::move(io)) {}
    void tick(double now);                              // oft aufrufen, darf dauern: eigener Faden
    void close();
    bool linked() const { return linked_; }
    bool sound() const { return sound_; }
    bool ok() const { return linked_ && sound_; }
    std::string message(double now) const;              // für die Screens, leer = alles in Ordnung
private:
    void drop(const char* why);
    void text(const std::string& t) { std::lock_guard<std::mutex> l(m_); text_ = t; }
    LinkIo io_;
    mutable std::mutex m_;
    std::string text_, told_;
    std::atomic<bool> linked_{false}, sound_{false};
    std::atomic<double> busy_{0};                       // seit wann ein Aufruf läuft; hängt der Treiber, merkt es message()
    bool was_ = false;                                  // war schon einmal verbunden
    int missing_ = 0;
    long seen_ = 0;
    double seen_t_ = 0, look_ = 0, try_ = 0, up_ = 0, open_ = 0;
};
