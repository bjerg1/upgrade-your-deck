# How it is built

Tracks, beat grids, cues and waveforms come analysed from a rekordbox USB stick. The stick is only read. Hot cues set in the player are kept in `data\hotcues.txt`. Only if the user has switched it on (`Start.cmd -SaveCuesToStick on`, remembered in `data\save-cues-to-stick.txt`, off by default) does `src/library/hotcue_file.cpp` write them into the ANLZ files, after a backup and with a read-back. So far this has only been tested on copies of a stick.

## Parts

| Folder | Task | Depends on |
|---|---|---|
| `src/library` | Reads the stick: `export.pdb`, ANLZ files, folders and playlists, browsing | – |
| `src/decode` | Decodes an audio file into memory (miniaudio: MP3, WAV, AIFF, FLAC) | – |
| `src/core` | Decks (tempo, cue, scratch), channel strips, effects, mix. Pure calculation, no operating system | – |
| `controllers` | One text file per controller: name, messages, lamps ([format](other-controllers.md)) | – |
| `src/ddj` | Lamps, and the language of the DDJ-1000: unlocking, jog displays, Beat FX display | – |
| `src/platform/win` | Windows: ASIO, MIDI, HID | – |
| `src/ui` | Small web server for the monitors, local only | – |
| `src/app` | Connects everything. `mapping.cpp` reads the controller files, `control.cpp` carries out the actions | all |
| `web` | Screens for the monitors (HTML, CSS, JavaScript) | HTTP only |

For Linux, only `src/platform` has to be written a second time. Comments in the code are in German.

## Controller files

At the start the player reads all files in `controllers`, except those beginning with `_`. A file with mistakes is reported with line number and reason and left out. The connected controller is recognised by its MIDI name. Its file becomes a table with one entry per MIDI message, so looking up a message takes no time. The lamps are a list that is gone through about 50 times per second, and only changes are sent. Unlocking, jog wheels over HID and the displays stay in code and are switched on by the file.

## Threads

- **Audio** (driver callback): calculates decks and mix. It never waits for anything. Commands arrive through a queue, values leave through single atomic variables.
- **HID** (1000 reports per second): writes jog wheel positions with a timestamp into a ring.
- **MIDI**: buttons and knobs. Jog wheels that send MIDI go into the same ring.
- **Jog displays**: one report per millisecond. The position goes out every 8 ms, with waveform, grid and cover in between.
- **Loading**: reads and decodes. A track is playable as soon as its first seconds are there.
- **Web server**: sends the state to the monitors about 60 times per second.

## Master Tempo and key

`Stretch` (Signalsmith Stretch) only changes the duration, never the pitch. A shifted key is created while reading the file, with a different step size, and the stretcher then corrects the duration.

- It reads ahead of the deck, follows loops and compensates its own delay, so the sound stays exactly at the deck position.
- It only runs during normal playback. While scratching, stopping or playing at the original tempo without a key shift, the deck reads directly.
- After a jump the old sound fades out briefly. For about 60 ms you hear direct playback, then the stretcher takes over. This spreads the work, so no buffer is late.

Beat Sync to a tempo outside the current range switches to the next larger range, so the fader can reach the tempo again.

## Measuring

`pruefen kern` measures sound and calculation time, also for four decks at once. While running, the player counts dropouts, late buffers and the average and highest load. You find them in `data/player.log` and under `/status`. All audio is calculated in 32-bit floating point without a ceiling. Only the master and headphone outputs are limited.
