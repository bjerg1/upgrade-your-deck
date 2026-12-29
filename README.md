<div align="center">

# Upgrade Your Deck

**Two screens for your DDJ-1000. Plug in a USB stick and play, no rekordbox running.**

[![Download 0.3.1 beta, experimental](https://img.shields.io/badge/Download_0.3.1_beta-experimental-FF4F00?style=for-the-badge)](https://github.com/fourfourdev/upgrade-your-deck/releases/download/v0.3.1-beta/UpgradeYourDeck-Setup.exe)
[![Download beta 2, the older version](https://img.shields.io/badge/Beta_2-older-555555?style=for-the-badge)](https://github.com/fourfourdev/upgrade-your-deck/releases/tag/v0.2.0-beta)
[![Buy me a coffee on Ko-fi](https://img.shields.io/badge/Buy_me_a_coffee-Ko--fi-ff5e5b?style=for-the-badge&logo=kofi&logoColor=white)](https://ko-fi.com/fourfourmusic)

![A DDJ-1000 with a screen above each deck, both waveforms are running](docs/img/setup.gif)

<sub>3D rendering. The mount for the screens is still a prototype and not part of this download.</sub>

Free and open source. Windows. DDJ-FLX10: early test.

</div>

- **See your tracks where you play.** Waveforms, phase, time left and your library, right at your decks
- **Keep your hands on the controller.** Browse, load, mix and scratch without touching the laptop
- **Start with what you have.** No extra screens yet? Click **Play without screens** and the decks open in a window on your laptop. All you need is the controller and a stick

> [!IMPORTANT]
> **0.3.1 is experimental.** Version 0.3 brings an installer, a new start window and a first test for the DDJ-FLX10. This exact version has only been checked on computers, not on a real controller yet. Parts of it have run on my DDJ-1000. Play it at home, not at a gig.
>
> Rather have the version I've played with? Take [beta 2](https://github.com/fourfourdev/upgrade-your-deck/releases/tag/v0.2.0-beta). It's a ZIP file, only for the DDJ-1000: unpack it and start `Start.cmd`.

## Does it work with my controller?

| | |
|---|---|
| **DDJ-1000** | Yes, as a beta |
| **DDJ-FLX10** | Early test. Stems, stretch and the second hot cue page are missing. Beat FX isn't fully tested yet |
| **Any other** | Not yet. [Help add yours](docs/ADD-A-CONTROLLER.md), you don't have to write code |
| **Mac or Linux** | Not yet, Windows only |

## Get it running

You need Windows 10 or 11, the audio driver (ASIO) of your controller, Google Chrome to show the decks, and a USB stick **exported from rekordbox**.

1. **Download** [`UpgradeYourDeck-Setup.exe`](https://github.com/fourfourdev/upgrade-your-deck/releases/download/v0.3.1-beta/UpgradeYourDeck-Setup.exe) and run it. Windows warns you because the program is new and not signed yet: click **More info**, then **Run anyway**. [Why?](docs/WINDOWS-WARNING.md)
2. **Close rekordbox.** Only one program can use the controller at a time.
3. **Plug in** your controller, the stick and your screens, if you have them.
4. **Open Upgrade Your Deck** on your desktop. It shows you what is still missing. Then click **Play**.

Your stick is only read. Hot cues you set stay on your computer, unless you [choose to save them to the stick](player/README.md#hot-cues-and-your-stick).

## Connect two screens

The screens don't plug into your controller. They plug into a hub, and the hub plugs into your laptop.

![1. Hub into your laptop. 2. Screens into the hub with HDMI. 3. Power for the screens with Micro-USB. 4. Controller and stick into your laptop](docs/img/connect.jpg)

**Check your laptop before you order anything:**

- **USB-C that can send video, for the hub.** Look for a lightning bolt or a "D" next to the port. No sign? Search for your laptop model plus "USB-C DisplayPort Alt Mode". Without video on USB-C the hub will not work.
- **A USB port for your controller.** Does its cable end in USB-C? Then you need a second USB-C port, or a cable with a normal USB end.
- **A USB port for your stick.**
- **One more port for the charger,** if your laptop charges over USB-C.

I use two 7-inch screens with 1024 × 600 and a hub with two HDMI ports. The hub has to support Windows MST, otherwise both screens show the same picture. I haven't tested charging, the controller or the stick through a hub.

## What you see

![Two screens, one for each deck: waveform, phase, time left and BPM](docs/img/preview.gif)

| Library | Four decks, two on each screen |
|---|---|
| ![Library with covers, waveforms, tempo and key](docs/img/library.png) | ![Two screens with two decks each](docs/img/dual.png) |

One screen is enough too, it can show all four decks. The tracks in these pictures are made up.

## What works

| | |
|---|---|
| **Works on a real DDJ-1000** | Playlists and loading from the controller, play, cue, scratching, tempo, Beat Sync, Master Tempo, EQ and faders, hot cues, slip reverse, Beat FX, jog displays, two or four decks |
| **Built, needs more testing** | Loops, beat jump, quantize, Key Sync, Color FX, headphone cue, pulling a cable while playing, closing the laptop, long sessions |
| **Missing** | AAC files (`.m4a`), memory cues, Pad FX, sampler, recording, streaming |

It plays MP3, WAV, AIFF and FLAC. Here is the [full list](player/README.md#what-works).

## Something's wrong?

<details>
<summary><b>A screen stays black</b></summary>

It gets no power or not enough. Check the Micro-USB plug, try the second Micro-USB port on the screen, or plug that cable straight into the laptop.
</details>

<details>
<summary><b>The screen is on but says "No signal"</b></summary>

Your USB-C port may not send video. Try another one. If none of them does, a USB-C hub will not work on this laptop.
</details>

<details>
<summary><b>Only one of the two screens comes on</b></summary>

Some laptops can only run two or three screens in total, and the built-in one counts. In the Windows power options, set "When I close the lid" to "Do nothing", then close the laptop and see if the second screen comes on. If not, one screen can show both decks.
</details>

<details>
<summary><b>Both screens show the same picture</b></summary>

Set both to "Extend desktop to this display" in the Windows display settings. If Windows only finds one extra screen, the hub can't show two pictures.
</details>

<details>
<summary><b>Left and right are swapped, or a screen is upside down</b></summary>

Click **Change screens** in the start window, then **Swap L and R**. Upside down? Click that screen in the picture and it turns.
</details>

<details>
<summary><b>No tracks show up</b></summary>

The stick needs a rekordbox export, not just copied music folders. In rekordbox, right-click a playlist and choose **Export Playlist**.
</details>

Something else? [Tell me what happened](https://github.com/fourfourdev/upgrade-your-deck/issues/new?template=bug.yml). I read everything, but this is a hobby project and I can't promise a fix.

## Build on it

- **You have another controller?** [Tell me which one](https://github.com/fourfourdev/upgrade-your-deck/issues/new?template=controller.yml), or start with [this guide](docs/ADD-A-CONTROLLER.md).
- **You write code?** See [how it's built](player/docs/architecture.md) and [how to build it yourself](player/README.md#build-it-yourself), then send a pull request. A Mac or Linux version would be a big one.
- **You want to keep using rekordbox?** That's how this started: the [bridge](bridge/README.md) puts the rekordbox decks on your screens. It only works with version 7.2.8 and takes more setup.

## Buy me a coffee

The software is free and stays free. If you want to say thanks, [buy me a coffee](https://ko-fi.com/fourfourmusic). You don't have to. A star or a good bug report helps just as much.

## Credits

Made by Kaup Audio, [@fourfour.wav](https://www.instagram.com/fourfour.wav/) on Instagram. It builds on the work of others, thank you:

- [Deep Symmetry](https://djl-analysis.deepsymmetry.org/): documentation of the rekordbox USB export
- [Signalsmith Audio](https://github.com/Signalsmith-Audio/signalsmith-stretch): time stretching for Master Tempo
- [miniaudio](https://miniaud.io): reading audio files
- [Steinberg ASIO SDK](https://www.steinberg.net/developers/): sound output
- [three.js](https://threejs.org), [Mona Sans](https://github.com/github/mona-sans) and [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/): the start window
- [Inno Setup](https://jrsoftware.org/isinfo.php): the installer
- [rkbx_link](https://github.com/grufkork/rkbx_link), [rkbx_os2l](https://github.com/fjel/rkbx_os2l) and [pyrekordbox](https://github.com/dylanljones/pyrekordbox): the bridge to rekordbox

## Good to know

Independent project. Not made, endorsed or supported by AlphaTheta or Pioneer DJ. Controller names are only used to describe compatibility, all names belong to their owners. No firmware and no music is included.

You use it at your own risk. Keep a backup of your music and your rekordbox library.

A free signature for the Windows program through [SignPath](https://signpath.org) is planned and not active yet. [Policy, roles and privacy](docs/CODE-SIGNING.md)

## License

[GPL-3.0](LICENSE). You may use, change and share it. If you share a changed version, share its source code under the same license.
