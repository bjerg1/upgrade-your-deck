# Add your controller

The player supports the DDJ-1000 only. You can help with another one in two ways: by testing, or by writing the code.

## You own the controller, but you do not write code

[Open an issue](../../../issues/new/choose) and choose **Controller**. These answers help the most:

1. Which model is it?
2. Does it need its own driver on Windows, or does it work as soon as you plug it in?
3. Has the manufacturer published a list of its MIDI messages? A link is enough.
4. Does it have displays in the jog wheels?
5. Would you test early versions at home?

## You write code

A controller consists of four parts. The first three are needed to play.

| Part | What it does | Where the DDJ-1000 version is |
|---|---|---|
| Buttons, knobs, faders | Turns MIDI messages into actions such as "play deck 1" | [`player/src/app/control.cpp`](../player/src/app/control.cpp) |
| Jog wheels | Position and touch. The DDJ-1000 sends them over HID, many others over MIDI | [`player/src/platform/win/ddj_win.cpp`](../player/src/platform/win/ddj_win.cpp) |
| Sound output | Master on channels 1 and 2, headphones on 3 and 4, over ASIO | [`player/src/platform/win/asio_out.cpp`](../player/src/platform/win/asio_out.cpp) |
| Lamps and displays | Optional. You can play without them | [`player/src/ddj`](../player/src/ddj) |

You do not need to touch the decks, the mixer, the library or the screens.

### A good order

1. Get sound on the master and headphone outputs.
2. Play, cue, tempo and faders on one deck.
3. Jog wheels, then the second deck.
4. Library and loading.
5. Lamps, and displays if there are any.

A pull request with only the first two steps is already useful.

### Find out what the controller sends

Many manufacturers publish a list of MIDI messages. If there is none, a MIDI monitor shows the messages while you press the buttons. The [Mixxx mappings](https://github.com/mixxxdj/mixxx/tree/main/res/controllers) are a good source to compare with. Please respect their license if you want to use code from there.

Do not include firmware, drivers or code from manufacturers in a pull request.

## State of the code

The DDJ-1000 is still written directly into the code. There is no mapping file yet that you can simply exchange. The first person who adds a second controller will help to shape how that works, so please open an issue before you start.
