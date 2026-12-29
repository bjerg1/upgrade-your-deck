# Add your controller

The DDJ-1000 works today, the DDJ-FLX10 is an early test. The buttons, knobs and lamps of a controller are now described in a simple text file, so you can add your own model **without writing code**.

> **New and untested.** Besides the DDJ-1000, only the DDJ-FLX10 has been tried so far. It is not part of beta 2, it comes with 0.3.0. Until then you have to [build the player yourself](../player/README.md).

## Can my controller work?

It needs:

- **MIDI:** its buttons, knobs and jog wheels send MIDI messages. Most DJ controllers do.
- **An ASIO driver on Windows** with at least four outputs that runs at 44.1 kHz. Sound without ASIO is still missing. If your controller has no such driver, it has to wait for that.

The brand does not matter. Two or four decks are both fine.

## What do I get?

| | |
|---|---|
| **Deck screens and library** | The same as on the DDJ-1000. They run on your monitors and do not depend on the controller |
| **Beat FX, Color FX, EQ, Master Tempo** | The player calculates them. No effects section? Put them on pads or other buttons |
| **Button lights and level meters** | Yes, if they react to MIDI. Colors differ between models |
| **Displays in the jog wheels** | No. Each model needs its own code for that |

Only the basics are required: play, cue, tempo, a fader and a way to load tracks. Everything else can follow later.

## Make a file for your controller

1. Close all other DJ programs. Open a terminal in the player folder and run:

   ```
   .\player.exe --midi-monitor
   ```

   Press a button or turn a knob, and you see what your controller sends. The monitor only listens and sends nothing to the controller.

2. Copy `controllers\_template.txt` and give it the name of your controller, without the `_`. Write one line for each button or knob:

   ```
   # message  number  action  deck
   90         0B      play    1
   ```

3. Check the file. Mistakes are shown with line number and reason:

   ```
   .\player.exe --check-controllers
   ```

4. Start the player with `Start.cmd` and try it at home. Keep the volume low at first.

All actions and lamps are explained in the [full guide](../player/docs/other-controllers.md). The [file for the DDJ-1000](../player/controllers/ddj-1000.txt) is a complete example.

**A good order:** play, cue, tempo and fader on one deck, then loading, the jog wheels and the second deck. Lamps come last.

## Share it

Send your file as a pull request, or [open an issue](../../../issues/new/choose), choose **Controller** and paste it there. An unfinished file helps too. Please write what works and what does not.

Please only send what you found out yourself. Do not include firmware, drivers or code from manufacturers, and do not copy mappings from other projects unless their license allows it.

## No time for a file?

[Open an issue](../../../issues/new/choose) and tell me your model. It also helps to know if you would test early versions at home.

## You write code?

These parts are still open and would help many controllers at once:

- **Sound without ASIO** (WASAPI)
- Jog wheels that use pitch bend messages or send their position
- Displays in the jog wheels of other models

The [full list](../player/docs/other-controllers.md#still-open) is in the player folder. Please open an issue before you start with something bigger.
