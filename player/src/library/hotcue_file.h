// Einen Hot Cue in die ANLZ-Dateien des Sticks eintragen, so wie rekordbox es beim Export macht.
#pragma once
#include "../util.h"

struct FileCue {
    int pad = 1;                                // 1..8 = A..H
    bool on = false;                            // false: löschen
    uint32_t ms = 0, loop_ms = 0;               // loop_ms > ms: Loop
    uint16_t num = 0, den = 0;                  // Länge des Loops in Schlägen als Bruch, 0/0 = krumm
    uint8_t r = 0, g = 0, b = 0;
};
// Neuer Inhalt der Datei (.DAT oder .EXT), leer bei unbekanntem Aufbau. Alles andere in der Datei bleibt, wie es ist.
Bytes with_hot_cue(const Bytes& raw, bool ext, const FileCue& c);

enum class CueWrite { DONE, RETRY, REFUSED };   // RETRY: später noch einmal, REFUSED: diese Datei nicht anfassen
// dat: Pfad der .DAT auf dem Stick; backup: Pfad ohne Endung, dorthin kommen die unveränderten Originale
CueWrite write_hot_cue(const std::string& dat, const std::string& backup, const FileCue& c, std::string& err);
