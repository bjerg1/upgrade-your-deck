# Upgrade Your Deck

**Two small screens for the Pioneer DJ DDJ-1000 that you use like the screens of a club player.**

rekordbox keeps doing what it does best: audio, mixing and the controller. This project adds what the DDJ-1000 is missing: a real display per deck, with a library that you browse and load from with the knobs and buttons of the controller.

![Two deck screens, demo data](docs/img/preview.gif)

> [!IMPORTANT]
> This is a working personal setup, published so that others can build on it. It is **not** a finished product. It was built for exactly one combination: **Windows, rekordbox 7.2.8 and a DDJ-1000**. If you use something else, expect to change code.

> [!CAUTION]
> **rekordbox must stay open, and its library must be open.** This is the most important rule. The bridge finds your tracks by looking at the rekordbox window. If that window is minimized, too small or showing something else, browsing and loading fail. **SoundCloud and other streaming sources are especially sensitive and often do not work.** Please read [Before you play](#before-you-play).

## What it does

- **Deck view:** scrolling waveform, overview, cues, loops, key, BPM, tempo, remaining time and phase meter
- **Library on the screens:** turn BROWSE, open playlists, press LOAD. The track loads in rekordbox, on the deck you chose
- **Sources:** USB stick, rekordbox collection and playlists. SoundCloud and other streaming services inside rekordbox work too, but are **experimental**
- **Four decks:** the screens follow the DECK buttons of the controller, or show two or four decks at once
- **Settings on the screen:** two designs, seven color themes, three waveform styles, several layouts

| Library | Four decks |
|---|---|
| ![Library](docs/img/library.png) | ![Four decks](docs/img/four-decks.png) |
| **Loading a track** | **Settings** |
| ![Loading](docs/img/loading.png) | ![Settings](docs/img/settings.png) |

*All pictures show made-up demo tracks.*

## How it works

```mermaid
flowchart LR
  DDJ[DDJ-1000] <-->|USB| RB[rekordbox 7.2.8]
  DDJ -. "USBPcap, listening only" .-> B[Bridge<br/>Python]
  RB -. "process memory, reading only" .-> B
  F[Analysis files<br/>waveforms, beatgrids, cues] --> B
  B -->|"virtual MIDI: browse, load"| RB
  B -->|"HTTP, port 8766"| S1[Screen 1]
  B -->|"HTTP, port 8766"| S2[Screen 2]
```

1. **What is playing?** When a track loads, rekordbox sends its beatgrid to the jog wheel displays of the DDJ-1000. The bridge listens to that USB traffic and looks for the analysis file with the same beatgrid.
2. **Where is it?** Position and tempo are read from the memory of rekordbox about 60 times per second. Nothing is written to it.
3. **Browsing:** the bridge sees BROWSE, BACK, VIEW and LOAD on the USB line and moves its own library on the screens.
4. **Loading:** the bridge is a second MIDI controller for rekordbox. It moves the selection to the track, reads the rekordbox window to check that the right row is selected, and only then sends LOAD.

The details, including the decoded USB reports, are in **[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)**.

## What you need

**Hardware**
- Pioneer DJ DDJ-1000
- Two small monitors. The layout is made for 1024 × 600 (7 inch), other sizes scale
- A Windows laptop, or a PC with its own monitor. A mini PC with only the two small monitors should work too, see [below](#without-a-laptop-screen)

**Software**
- Windows 10 or 11, rekordbox **7.2.8** in the default folder, Google Chrome
- [Python 3](https://www.python.org/downloads/) (tick "Add to PATH"). Developed with a current 64-bit version
- [USBPcap](https://desowin.org/usbpcap/), to listen to the controller
- [loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html), for the virtual MIDI port

## Setup

1. Download this project (**Code → Download ZIP**) and unpack it.
2. Open a terminal in the folder and run `pip install -r requirements.txt`
3. In loopMIDI, create a port with exactly this name: `CDJ Bridge`
4. If your rekordbox is not in German, open [`bridge/config.py`](bridge/config.py) and enter the name that rekordbox shows for "Playlists" below your USB stick.
5. Connect the DDJ-1000 and both monitors, close rekordbox and double-click **`Start.cmd`**. Windows asks for permission once: that is the USB capture.

If the two screens are swapped, run this once:

```powershell
powershell -ExecutionPolicy Bypass -File bridge\start-cdj-display.ps1 -Swap
```

To quit, double-click **`Stop.cmd`**.

### Without a laptop screen

rekordbox can run behind the deck windows, so a mini PC with only the two small monitors should be enough. If Windows finds no more than two monitors and all of them are small (up to 1280 × 800), `Start.cmd` uses all of them for the decks and places rekordbox behind them, across both.

**Set the scaling of both monitors to 100 % in Windows.** rekordbox cannot be made smaller than 768 pixels in height at 100 %. With a higher scaling the library does not fit on a 600 pixel screen, and the bridge can only read what is on the screen.

If your monitors report a higher resolution, start it like this:

```powershell
.\Start.cmd -AllScreens
```

You still need a mouse and keyboard, or remote access, to confirm the Windows prompt and to open your sources in rekordbox.

> [!NOTE]
> This mode is new and has not been tested on a real mini PC yet. A first test with 150 % scaling failed because the library did not fit. 100 % is not tested yet. If you try it, please open an issue and tell me how it went.

> [!WARNING]
> **`Start.cmd` changes your personal DDJ-1000 mapping in rekordbox.** BROWSE, BACK, VIEW and LOAD are switched off there, because the bridge takes them over. Without the bridge these buttons do nothing.
>
> A backup is made first. To get everything back, close rekordbox and run:
> ```powershell
> python bridge\zuordnung.py off
> ```

## Controls

| On the DDJ-1000 | On the screens |
|---|---|
| Turn BROWSE | Open the library, move the selection |
| LOAD 1 to 4 | Open the folder or playlist, load the track on that deck |
| BACK | One level up, finally to the list of sources and the settings |
| VIEW | Open and close the library |
| SHIFT + turn BROWSE | Zoom the waveform |

## Before you play

The decks and waveforms run on their own. **The library and loading depend on the rekordbox window.** Check this every time:

1. **Leave rekordbox open.** Other windows may cover it, but do not minimize it and do not put a rekordbox dialog in front.
2. **Use the large library view.** Click into rekordbox and press SPACE if the library is small.
3. **Open the source once by hand in rekordbox.** For the USB stick, open its playlists. For SoundCloud, log in and open one of your playlists there.
4. **Sort the track list by #.** With another sorting the bridge cannot find the row.
5. **Then leave the mouse alone.** If you click around in rekordbox while the bridge is working, it loses its place.
6. **Test one track from every source** before you play for real.

**If something does not load,** the bridge tries a second time where that is safe. If it still fails, the reason is shown on the deck. It is built to stop rather than load a wrong track.

| Message | What helps |
|---|---|
| Source in rekordbox is not available | Open the source by hand in rekordbox, then try again |
| Track list in rekordbox is not active | Press BACK and open the playlist again |
| The list is no longer open in rekordbox | Press BACK and open the playlist again |
| Track not found in the list | Press LOAD again. The bridge reads the list again in the meantime |
| Is the deck playing? Also check the audio settings | Stop the deck. If it is stopped, look for an audio error at the bottom of the rekordbox window and check the audio device in the settings |
| Please open "Playlists" of the USB stick | Open the playlists of the stick by hand in rekordbox |
| rekordbox library is too small | Hide the sampler or press SPACE in rekordbox |

If nothing helps, load the track with the mouse in rekordbox. The screens still show it. Have that ready as your plan B, and use a USB stick instead of streaming when it matters.

## Known limits

- **Only rekordbox 7.2.8.** The memory addresses change with every version. With any other version the bridge stops with a message.
- **Only the DDJ-1000.** Other controllers send different USB data.
- **Tested on one computer**, with a German rekordbox.
- **Library and loading are not fully reliable.** The USB stick works best. SoundCloud has improved a lot but can still fail, especially in long lists. The other streaming services use the same code and are hardly tested.
- **The loopMIDI connection is new in this public version** and has not been tested with rekordbox yet. My own setup creates the port differently.
- Code comments and some log messages are in German. The screens and the start messages are in English.

Try it at home before you take it to a gig.

## Build on it

| You want to | Look at |
|---|---|
| Change the look | [`bridge/web-source`](bridge/web-source), then run `python bridge/web-source/build.py` |
| Use the data for something else | `http://localhost:8766/events`, see [the interface](docs/HOW-IT-WORKS.md#http-interface) |
| Support another rekordbox version | `OFFSETS` and `BLOCK` in [`bridge/rkbx_live.py`](bridge/rkbx_live.py) |
| Support another controller | [`bridge/ddj_usb.py`](bridge/ddj_usb.py) and [`bridge/zuordnung.py`](bridge/zuordnung.py) |
| Improve library and loading | [`bridge/library_view.py`](bridge/library_view.py) and [`bridge/loader.py`](bridge/loader.py) |

Forks, fixes and support for other gear are welcome.

## Good to know

This is an independent hobby project. It is not affiliated with or endorsed by AlphaTheta or Pioneer DJ. rekordbox, DDJ and CDJ are trademarks of their owners.

It contains no code, firmware or keys from rekordbox. It reads the memory of the running program and, through pyrekordbox, copies of its database. The license terms of rekordbox may not allow that, so please decide for yourself. Use it at your own risk and keep a backup of your library.

## Support

The project is free and stays free. If it helped you, you can [buy me a coffee on Ko-fi](https://ko-fi.com/fourfourmusic).

## Credits

- [rkbx_link](https://github.com/grufkork/rkbx_link) and its fork [rkbx_os2l](https://github.com/fjel/rkbx_os2l): memory addresses of rekordbox
- [Deep Symmetry](https://djl-analysis.deepsymmetry.org/): documentation of the analysis files
- [pyrekordbox](https://github.com/dylanljones/pyrekordbox): access to the rekordbox databases

## License

[GPL-3.0](LICENSE). You may use, change and share it. If you share a changed version, share its source code under the same license.
