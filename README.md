<div align="center">

# Upgrade Your Deck

**Your DDJ-1000 with a screen on every deck. Plug in a USB stick and play, no rekordbox running.**

[![Download](https://img.shields.io/badge/Download-Player_beta-2ea44f?style=for-the-badge)](https://github.com/fourfourdev/upgrade-your-deck/releases/latest)
[![Ko-fi](https://img.shields.io/badge/Support-Ko--fi-ff5e5b?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/fourfourmusic)
[![License](https://img.shields.io/badge/Free_and_open-GPL--3.0-1f6feb?style=for-the-badge)](LICENSE)

![Two deck screens with demo tracks](docs/img/preview.gif)

</div>

- **Screens like in the club:** RGB waveforms, phase meter, library and up to four decks
- **Hands on the controller:** browse, load, mix and scratch without touching the laptop
- **Its own sound engine:** Beat Sync, Master Tempo, EQ and effects
- **Free and open source,** forever

## Choose your way

| | **Without rekordbox** (beta) | **With rekordbox** |
|---|---|---|
| **What it is** | A DJ player of its own. It plays, mixes and runs the controller | Adds the screens, rekordbox does the rest |
| **Music from** | USB stick, exported from rekordbox | USB stick, collection, streaming (experimental) |
| **rekordbox while you play** | Closed | Open, version 7.2.8 |
| **Setup** | Unpack and start | Several tools and settings |
| **Get it** | [**Open the player**](player/README.md) | [**Open the bridge**](bridge/README.md) |

New here? **Start with the player.** It is easier to set up.

**Seen both videos?** It started with rekordbox: the bridge put its decks on two extra screens. The player is the next step and does not need rekordbox to run. You still use rekordbox at home to prepare your USB stick.

> [!IMPORTANT]
> **The player is a beta.** It has been tested by one person, on one computer, with one DDJ-1000. Try it at home and do not take it to a gig yet.

## Start the player

You need Windows 10 or 11, a **DDJ-1000 with its driver**, a screen for the decks, Google Chrome and a USB stick **exported from rekordbox**.

1. Download **`UpgradeYourDeck-Setup.exe`** from [**Releases**](../../releases) and run it. Windows may show a warning, [this is why](docs/WINDOWS-WARNING.md).
2. Close rekordbox. Only one program can use the controller at a time.
3. Connect the DDJ-1000, your screens and the USB stick.
4. Open **Upgrade Your Deck** on your desktop and click **Start**. On the first start you choose which screen shows what.

Two small monitors with 1024 × 600 fit best. One extra monitor or just your main screen works too.

If you do not want to install anything, take the ZIP file instead and start it with `Start.cmd`.

Your stick is only read. Hot cues you set are kept on your computer, unless you [choose to save them to the stick](player/README.md).

## What you see

| Four decks on two screens | Library |
|---|---|
| ![Four decks on two screens](docs/img/dual.png) | ![Library with playlists, waveforms and keys](docs/img/library.png) |

![The whole setup: DDJ-1000 with two small monitors](docs/img/setup.jpg)

## What works

| | |
|---|---|
| ✅ **Works on a real DDJ-1000** | Playlists and loading from the controller, play, cue, scratching, pitch bend, tempo, Beat Sync, Master Tempo, EQ and faders, hot cues, slip reverse, Beat FX, jog displays, screens with two or four decks |
| 🟡 **Built, needs more testing** | Loops, beat jump, quantize, saving hot cues to the stick, Key Sync, Color FX, headphone cue, long sessions |
| ⬜ **Missing** | AAC files (`.m4a`), memory cues, Pad FX, sampler, recording, streaming services |

It plays MP3, WAV, AIFF and FLAC. The [full list](player/README.md#what-works) is in the player folder.

## Will it work with my setup?

| | |
|---|---|
| **DDJ-1000 on Windows** | ✅ Yes |
| **DDJ-GRV6, DDJ-FLX4, DDJ-SX3 or any other controller** | ❌ Not yet. Each model needs a small text file and someone who owns it to test it. You do not have to write code. [Help add yours](docs/ADD-A-CONTROLLER.md) |
| **Mac** | ❌ Not yet. The player is written for Windows. The sound engine could move to a Mac, but the connection to the controller has to be written for it |
| **Linux, Raspberry Pi, mini PC** | 🟡 A mini PC with Windows should work, but nobody has tested it. Linux and Raspberry Pi are planned |
| **Without extra screens** | ✅ Yes. The decks open in a window on your main screen |

## The goal

**A DJ setup that feels like club players, on the controller you already own, free and open for everyone.**

| Step | State |
|---|---|
| 1. Two screens for the DDJ-1000, with rekordbox | ✅ Done |
| 2. A player of its own, without rekordbox | 🟡 **Beta, you are here** |
| 3. Fix what testers find | ⬜ Next |
| 4. A second controller | ⬜ Testers and developers wanted |
| 5. Linux and Raspberry Pi, so that the laptop can go | ⬜ Planned |

There are no dates. It goes faster if you join in.

## Join in

- **Found a bug?** [Open an issue](../../issues/new/choose) and say what you did and what happened.
- **Own another controller?** [Tell me which one](../../issues/new/choose), or start with [this guide](docs/ADD-A-CONTROLLER.md).
- **You write code?** Look at [how the player is built](player/docs/architecture.md), pick a step from the table above and send a pull request. Help with a Mac or Linux version is welcome too.

This is a hobby project. I read everything, but I cannot promise support.

## Support the project

The project is free and stays free. If you like it, you can [buy me a coffee on Ko-fi](https://ko-fi.com/fourfourmusic). A star, a bug report or a share helps just as much.

## Credits

Made by [FOURFOUR](https://github.com/fourfourdev). It builds on the work of others, thank you:

- [Deep Symmetry](https://djl-analysis.deepsymmetry.org/): documentation of the rekordbox USB export and its analysis files
- [Signalsmith Audio](https://github.com/Signalsmith-Audio/signalsmith-stretch): time stretching for Master Tempo
- [miniaudio](https://miniaud.io): reading audio files
- [Steinberg ASIO SDK](https://www.steinberg.net/developers/): sound output
- [rkbx_link](https://github.com/grufkork/rkbx_link), [rkbx_os2l](https://github.com/fjel/rkbx_os2l) and [pyrekordbox](https://github.com/dylanljones/pyrekordbox): the bridge to rekordbox

## Good to know

Independent project, not affiliated with or endorsed by AlphaTheta or Pioneer DJ. rekordbox, DDJ and CDJ are trademarks of their owners. No code or firmware from AlphaTheta or Pioneer DJ is included, and no music. The way the player talks to the DDJ-1000 was worked out from recordings of the USB traffic.

You use it at your own risk. Keep a backup of your music and your rekordbox library.

## Code signing

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org). **This is planned and not active yet.** [Policy, roles and privacy](docs/CODE-SIGNING.md)

## License

[GPL-3.0](LICENSE). You may use, change and share it. If you share a changed version, share its source code under the same license. Other people's work that is included is listed in the README of each folder.
