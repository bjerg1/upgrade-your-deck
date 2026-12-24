# DDJ-1000 player

A DJ player for the Pioneer DDJ-1000 that works without rekordbox running. It reads a USB stick exported from rekordbox, plays through the sound card of the DDJ-1000 and draws on the displays in the jog wheels. Two small monitors (1024 × 600) show the decks and the library.

**This is a beta.** One person has used it on one DDJ-1000 and one Windows 11 computer. Please do not rely on it at a gig yet. No other controller works so far.

## Start

You need:

- Windows 10 or 11 (64-bit) and a DDJ-1000 with its audio driver (ASIO)
- Google Chrome, which shows the deck screens
- a USB stick with playlists exported from rekordbox
- two extra monitors. You can also open the screens in a browser.

1. Unpack the whole ZIP.
2. Close rekordbox. Only one program can use the DDJ-1000 at a time.
3. Connect the DDJ-1000 and the stick, then double-click `Start.cmd`. It checks everything first and tells you what is missing.
4. To quit, double-click `Stop.cmd`.

`player.exe` is not signed, so Windows may warn you on the first start. If you prefer, build it yourself (see below).

Decks on the wrong monitors? Run `Start.cmd -Swap` once. Without extra monitors, open `http://127.0.0.1:8790/?deck=1` and `?deck=2` in a browser. Messages and audio dropouts are written to `data\player.log`.

The player never writes to your stick. Hot cues you set are gone when you quit.

## What works

**Used on a real DDJ-1000**

- Browsing playlists and loading tracks from the controller
- Play, cue, tempo, scratching, nudging and backspins
- Trim, EQ and channel faders
- Beat Sync, tempo range and Master Tempo
- Slip Reverse
- Beat FX. How they sound and which steps they offer is estimated, not compared with rekordbox.
- Pictures on the jog displays
- Deck screens on two monitors, including layouts for two and four decks

**Built, but only checked by automatic tests or not confirmed on the controller yet**

- Loops, beat loops, beat jump, quantize, slip and reverse
- Hot cues, track search, crossfader and headphone cue
- Key Sync and Key Reset
- 4 Color FX. How they sound is estimated, not compared with rekordbox.
- The curve of the EQ knobs between the two ends
- The blinking of the loop and slip lamps
- Level meters after the fader. rekordbox shows them before the fader, you can switch this in the settings.
- Playing for several hours without a break

**Missing**

- AAC files (`.m4a`), memory cues, auto gain
- Pad FX, Key Shift on the pads, sampler, recording, microphone effects
- Saving hot cues to the stick
- Analysing new tracks. They have to come from a rekordbox export.
- macOS, Linux and any other controller

Supported files: MP3, WAV, AIFF and FLAC.

## Build it yourself

You need Visual Studio with "Desktop development with C++" and CMake. Run `build.ps1`, then `Start.cmd`. `package.ps1` creates the ZIP.

Tests that need no controller (their output is in German):

```
build\Release\pruefen.exe kern                 decks, timing, tempo and sound
build\Release\pruefen.exe stick D:             decodes every track on the stick and compares it with its waveform
node tests\oberflaeche.mjs D: WORKFOLDER       the whole player with an invisible Chrome
```

## More

- [How it is built](docs/architecture.md)
- [What the DDJ-1000 sends and expects over USB](docs/ddj-1000.md)
- [Which files another controller would need](docs/other-controllers.md)

## License

GPL-3. Includes [miniaudio](https://miniaud.io) (public domain or MIT-0), [Signalsmith Stretch and Linear](https://github.com/Signalsmith-Audio) (MIT, for Master Tempo) and parts of the Steinberg ASIO SDK (used here under the GPL-3). ASIO is a trademark of Steinberg Media Technologies GmbH. This project is not connected to Pioneer DJ or AlphaTheta.
