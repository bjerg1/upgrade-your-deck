# How it works

Everything here was found by observing one setup: rekordbox 7.2.8 and a DDJ-1000. Treat it as notes, not as a specification.

## Files

| File in `bridge/` | Task |
|---|---|
| `rkbx_live.py` | Main program: reads rekordbox, recognizes tracks, web server |
| `ddj_usb.py` | Decodes the USB traffic of the DDJ-1000 |
| `grid_index.py` | Finds a track by its beatgrid |
| `export_raw.py` | Reads the analysis files (waveforms, cues) |
| `sammlung.py` | Reads titles from a copy of the rekordbox collection |
| `library_view.py` | The library on the screens |
| `loader.py` | Loads a track in rekordbox and checks every step |
| `midi_port.py` | Sends to the virtual MIDI port |
| `zuordnung.py` | Switches the rekordbox mapping on and off, with backup |
| `browse_live.py`, `browse_reader.py`, `ocr_helper.ps1` | Read the rekordbox window with the text recognition of Windows |
| `quellen.py`, `quellen_helper.ps1` | Choose the source (USB, SoundCloud and so on) through Windows UI Automation |
| `anzeige.py` | Settings of the screens |
| `gross.py`, `bereit.py` | Check the size of the rekordbox library and switch to the large view |
| `config.py` | Settings for your own computer |
| `testserver.py` | The screens with simulated decks, without rekordbox. Needs a rekordbox USB stick |
| `web-source/` | Source of the screens. `build.py` turns it into `web/neu.html` |

## USB: rekordbox to DDJ-1000

rekordbox sends 64-byte reports to endpoint `0x06`. They are meant for the displays in the jog wheels. The upper half of byte 0 is the deck (1 to 4), byte 1 is the type.

**Type `0x21`: deck status**

| Byte | Meaning |
|---|---|
| 4, bits 4 to 6 | Tempo range: 1 = ±6, 2 = ±10, 3 = ±16, 4 = WIDE |
| 10 | Not 0 while a loop is running |
| 11, 12, 13–14 | Position: minutes, seconds, milliseconds (little endian) |
| 15, 16, 17–18 | Track length in the same form |
| 21, 22 | BPM: whole number, tenths in the upper half |
| 23–24 | Tempo in percent × 100, signed, little endian |
| 25–27 | Loop in, milliseconds, 24 bit little endian. Highest bit set = no loop |
| 28–30 | Loop out, milliseconds, 24 bit little endian |

**Type `0x2F`: beatgrid.** Sent in parts when a track loads. Bytes 2–3 are the number of this part, bytes 4–5 the total, the data starts at byte 6. Put together it is a 16-bit count followed by 4 bytes per beat: beat in the bar, then the time in milliseconds (24 bit little endian). The same values are in the `PQTZ` section of the analysis file, so the beatgrid works like a fingerprint of the track.

rekordbox only sends reports for the deck that is selected on each side. For the other decks the bridge uses the memory of rekordbox.

## USB: DDJ-1000 to rekordbox

| MIDI | Control |
|---|---|
| `B6 40` | BROWSE turned (1 and up = right, 127 and down = left) |
| `B6 64` | SHIFT + BROWSE turned |
| `96 46` to `96 49` | LOAD deck 1 to 4 |
| `96 65` | BACK |
| `96 7A` | VIEW |

The selected decks are in byte 4 of the status report on endpoint `0x07`, see `layer()` in `ddj_usb.py`.

## Memory of rekordbox

`OFFSETS` and `BLOCK` in `rkbx_live.py` hold chains of pointers, starting at the base address of `rekordbox.exe`. The process is opened with read access only. For each deck there is a block with position (+0x60, ms), tempo as a factor (+0x70), original BPM (+0x74) and length (+0x78, ms).

The four blocks are not always in deck order. The bridge compares the track length in each block with the length that the DDJ-1000 receives for each deck and swaps the blocks if needed, see `zuordnen()`.

For a new version of rekordbox these addresses have to be found again.

## Loading a track safely

The goal is to never load the wrong track.

1. Is the right list open in rekordbox? If not, open it.
2. Read the visible rows and the selected row.
3. Send the missing number of steps through the virtual controller.
4. Read again. Only when the selected row is the wanted track, send LOAD.
5. If the row is empty or does not match, read it again for a moment: rekordbox fills in long streaming lists with a delay. If the list has moved by a few rows, go to the right row. If nothing helps, open the list again and try once more.
6. Wait for the beatgrid to arrive at the DDJ. If it belongs to another track, show a warning.

## HTTP interface

The server listens on port 8766.

| Address | Content |
|---|---|
| `/neu.html?deck=1` or `2` | The two screens |
| `/events` | Live state as server-sent events, about 60 per second |
| `/state` | The same state once, as JSON |
| `/browse` | Current page of the library |
| `/track/<id>` | Waveforms, beatgrid and cues |
| `/cover/<id>`, `/mini/<id>` | Cover, small waveform for lists |
| `POST /lib` | `{"kind": "turn", "val": 1}`, also `load`, `back`, `view` |
| `POST /ui` | Settings, for example `{"theme": "eis"}` |

Part of the state for one deck:

```json
{"time": 86.53, "track": 9000000001, "bar": 53, "beat": 1, "playing": false, "tempo": 1.0, "obpm": 145.0, "dur": 231.86, "title": "Title", "artist": "Artist", "key": "6A"}
```

`time` and `dur` are seconds, `tempo` is a factor, `obpm` is the original BPM. `track` is a number that is only valid until the next start of the bridge.

## Caution

- The bridge must never ask rekordbox or its database in a loop. Lookups are limited on purpose. Please keep that limit.
- Logs and caches contain your own track names. When loading fails, the bridge also saves a picture of the rekordbox window in `bridge/error-pictures/` (only on your computer, the last 20). All of this is listed in `.gitignore`, do not publish it.
