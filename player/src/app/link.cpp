#include "link.h"

static const char* GONE = "Controller disconnected. Check the USB cable.";

void Link::drop(const char* why)
{
    io_.say(why);
    linked_ = false;
    io_.disconnect();
    missing_ = 0;
}

void Link::tick(double now)
{
    busy_ = now;
    if (linked_ && now >= look_) {
        look_ = now + 1;
        missing_ = io_.present() ? 0 : missing_ + 1;                // einmal kann sich Windows irren
    }
    if (linked_ && (missing_ > 1 || io_.lost())) { drop("Controller disconnected"); text(GONE); try_ = now + 0.5; }

    if (sound_) {
        const long b = io_.blocks();
        if (b != seen_) { seen_ = b; seen_t_ = now; }
        const bool still = now - seen_t_ > (linked_ ? 2 : 0.3), ask = io_.reset() && now - open_ > 3;       // manche Treiber bitten gleich nach dem Öffnen noch einmal
        if (still || ask) {
            io_.say(ask ? "The audio driver asks for a restart" : "Audio stopped, the driver sends no more blocks");
            sound_ = false;
            io_.sound_off();
            // Steht der Ton, war meist das ganze Gerät kurz weg: dann sind auch Tasten und Teller tot
            if (linked_ && !ask) drop("Opening the controller again");
            { std::lock_guard<std::mutex> l(m_); if (text_.empty()) text_ = "Sound stopped. Starting it again."; }
            try_ = now + 0.5;
        }
    }

    if (now >= try_ && !(linked_ && sound_)) {
        std::string err;
        try_ = now + 1;
        if (!linked_ && io_.connect(err)) {
            linked_ = was_ = true; up_ = now; look_ = now + 1; missing_ = 0;
            if (sound_) { sound_ = false; io_.sound_off(); }        // der Treiber spielt womöglich noch für das alte Gerät
        }
        if (linked_ && !sound_) {
            if (io_.sound_on(err)) { sound_ = true; seen_ = io_.blocks(); seen_t_ = open_ = now; err.clear(); }
            else try_ = now + 3;
        }
        if (!err.empty() && err != told_) io_.say(err);
        told_ = err;
        if (err.empty()) text("");
        else if (!linked_ && was_ && !io_.present()) text(GONE);
        else if (linked_ && now - up_ < 10) text("Controller connected. The sound is starting.");      // gleich nach dem Einstecken ist der Treiber oft noch nicht so weit
        else text(err);
    }
    busy_ = 0;
}

void Link::close()
{
    if (sound_) { sound_ = false; io_.sound_off(); }
    if (linked_) { linked_ = false; io_.disconnect(); }
}

std::string Link::message(double now) const
{
    const double b = busy_;
    if (b && now - b > 8) return "The audio driver does not answer. Quit the player and start it again.";
    std::lock_guard<std::mutex> l(m_);
    return text_;
}
