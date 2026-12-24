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

The decks, the mixer, the effects, the library and the screens do not know which controller is connected. You only need to adapt these parts:

1. **Buttons, knobs and faders:** which MIDI message does what
2. **Jog wheels:** position and touch
3. **Sound output:** master and headphones
4. **Lamps and displays:** optional, you can play without them

[This list](../player/docs/other-controllers.md) names the files and functions for each part.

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
