# Files for another controller

Only the DDJ-1000 works today, and its messages are written directly into the code.

| What | File | Needed to play |
|---|---|---|
| Buttons, knobs and faders: MIDI message to action | `src/app/control.cpp`, `midi()` | yes |
| Jog wheels: position, touch, selected deck | `src/app/control.cpp`, `hid()` | yes |
| Steps per turn of the jog wheel (12960 on the DDJ-1000) | `src/core/deck.h`, `JOG_TICKS` | yes |
| Finding and opening the device (MIDI name, USB ID) | `src/platform/win/ddj_win.cpp` | yes |
| Name of the audio driver, outputs, 44.1 kHz | `src/app/main.cpp` (call of `asio_open`), `src/platform/win/asio_out.cpp` | yes |
| Unlocking after connecting | `src/ddj/handshake.cpp` | only if the device requires it |
| Lamps and level meters | `src/ddj/leds.cpp` | no |
| Jog displays | `src/ddj/jogscreen.cpp`, `src/app/jogout.cpp` | no |
| Beat FX display | `src/ddj/fxscreen.cpp` | no |
| Checks before the start | `start.ps1` | yes |

Decks, mixer, effects, library and screens do not know the controller and can stay as they are.

A controller without its own ASIO driver needs a second audio output, for example WASAPI. Controllers that send their jog wheels over MIDI use `midi()` for them too. `platter.push` takes the time, the movement and whether the wheel is touched.

## Possible next step

`Control::midi()` compares fixed numbers. The assignment could move into one table per controller: message, action, deck, value. The actions already exist as functions of `Player` and `Deck`, so the audio part would not change. The lamps could use the same table in the other direction. Displays and unlocking would stay in code, because they differ too much between devices.
