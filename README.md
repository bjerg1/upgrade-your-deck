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

<!-- STATUS -->

## Which controllers

| Controller | State |
|---|---|
| Pioneer DJ DDJ-1000 | Works |
| Everything else | Not supported yet. **[Help add yours](docs/ADD-A-CONTROLLER.md)** |

The audio engine, the library and the screens do not depend on the controller. The buttons, lamps, jog wheels and sound output do, and they have to be adapted and tested for each model. That needs people who own one.

## What comes next

- More testing, fewer bugs
- A second controller
- Linux and Raspberry Pi, so that the laptop can go. The code is prepared for it, but nothing has been tested there yet

## Join in

- **Found a bug?** [Open an issue](../../issues/new/choose) and say what you did and what happened.
- **Own another controller?** [Tell me which one](../../issues/new/choose), or start with [this guide](docs/ADD-A-CONTROLLER.md).
- **You write code?** Look at [how the player is built](player/docs), pick something from the list above and send a pull request.

This is a hobby project. I read everything, but I cannot promise support.

## Good to know

Independent project, not affiliated with or endorsed by AlphaTheta or Pioneer DJ. rekordbox, DDJ and CDJ are trademarks of their owners. No code, firmware or music from other companies is included. The way the player talks to the DDJ-1000 was worked out from recordings of the USB traffic.

You use it at your own risk. Keep a backup of your music and your rekordbox library.

If it helped you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/fourfourmusic).

## License

[GPL-3.0](LICENSE). You may use, change and share it. If you share a changed version, share its source code under the same license. Other people's work that is included is listed in the README of each folder.
