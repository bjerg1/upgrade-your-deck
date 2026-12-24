# Upgrade Your Deck

**Play a DDJ-1000 like a club player: one screen per deck, straight from your USB stick. With rekordbox, or without it.**

Free and open source. Two small monitors, a controller and a computer are all you need.

![Two deck screens with demo tracks](docs/img/preview.gif)

## Choose your way

| | **Without rekordbox** (beta) | **With rekordbox** |
|---|---|---|
| **What it is** | A DJ player of its own. It plays, mixes and runs the controller | Adds the screens, rekordbox does the rest |
| **Music from** | USB stick, exported from rekordbox | USB stick, collection, streaming (experimental) |
| **rekordbox while you play** | Closed | Open, version 7.2.8 |
| **Setup** | Unpack and start | Several tools and settings |
| **Folder** | [**player**](player/README.md) | [**bridge**](bridge/README.md) |

New here? **Start with the player.** It is easier to set up.

**Seen both videos?** It started with rekordbox: the bridge put its decks on two extra screens. The player is the next step and does not need rekordbox to run. You still use rekordbox at home to prepare your USB stick.

## The goal

**A DJ setup that feels like club players, on the controller you already own, free and open for everyone.**

| Step | State |
|---|---|
| 1. Two screens for the DDJ-1000, with rekordbox | Done |
| 2. A player of its own, without rekordbox | **Beta, you are here** |
| 3. Fix what testers find | Next |
| 4. A second controller | Testers and developers wanted |
| 5. Linux and Raspberry Pi, so that the laptop can go | Planned |

There are no dates. It goes faster if you join in.

> [!IMPORTANT]
> **The player is a beta.** It has been tested by one person, on one computer, with one DDJ-1000. Try it at home and do not take it to a gig yet.

## Start the player

You need Windows 10 or 11, a **DDJ-1000 with its driver**, two small monitors (made for 1024 × 600), Google Chrome and a USB stick **exported from rekordbox**.

1. Download the ZIP file from [**Releases**](../../releases) and unpack it.
2. Close rekordbox. Only one program can use the controller at a time.
3. Connect the DDJ-1000, both monitors and the USB stick.
4. Double-click **`Start.cmd`**. To quit, use **`Stop.cmd`**.

Your stick is only read, never changed.

## What works

| | |
|---|---|
| **Works on a real DDJ-1000** | Playlists and loading from the controller, play, cue, scratching, pitch bend, tempo, Beat Sync, EQ and faders, slip reverse, Beat FX, jog displays, both screens with two or four decks |
| **Built, needs more testing** | Loops, beat jump, quantize, hot cues, Master Tempo, Key Sync, Color FX, headphone cue, long sessions |
| **Missing** | AAC files (`.m4a`), memory cues, Pad FX, sampler, recording, saving hot cues, streaming services |

It plays MP3, WAV, AIFF and FLAC. The [full list](player/README.md#what-works) is in the player folder.

## Will it work with my setup?

| | |
|---|---|
| **DDJ-1000 on Windows** | Yes |
| **DDJ-GRV6, DDJ-FLX4, DDJ-SX3 or any other controller** | Not yet. Each model has to be adapted and tested by someone who owns one. [Help add yours](docs/ADD-A-CONTROLLER.md) |
| **Mac** | Not yet. The player is written for Windows. The sound engine could move to a Mac, but the connection to the controller has to be written for it |
| **Linux, Raspberry Pi, mini PC** | A mini PC with Windows should work, but nobody has tested it. Linux and Raspberry Pi are planned |
| **Without extra screens** | Yes. You can open the deck view in a browser window |

## Join in

- **Found a bug?** [Open an issue](../../issues/new/choose) and say what you did and what happened.
- **Own another controller?** [Tell me which one](../../issues/new/choose), or start with [this guide](docs/ADD-A-CONTROLLER.md).
- **You write code?** Look at [how the player is built](player/docs/architecture.md), pick a step from the table above and send a pull request. Help with a Mac or Linux version is welcome too.

This is a hobby project. I read everything, but I cannot promise support.

## Good to know

Independent project, not affiliated with or endorsed by AlphaTheta or Pioneer DJ. rekordbox, DDJ and CDJ are trademarks of their owners. No code or firmware from AlphaTheta or Pioneer DJ is included, and no music. The way the player talks to the DDJ-1000 was worked out from recordings of the USB traffic.

You use it at your own risk. Keep a backup of your music and your rekordbox library.

If it helped you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/fourfourmusic).

## License

[GPL-3.0](LICENSE). You may use, change and share it. If you share a changed version, share its source code under the same license. Other people's work that is included is listed in the README of each folder.
