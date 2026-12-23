"""Sends to the virtual MIDI port "CDJ Bridge". rekordbox sees that port like a second controller.
The port itself comes from a virtual MIDI cable such as loopMIDI: create a port with exactly this name there.
The matching mapping, MidiMappings/CDJ Bridge.midi.csv, is written by zuordnung.py."""
import ctypes, ctypes.wintypes as wt, threading, time
NAME = "CDJ Bridge"
STEP, PAGE_UP, PAGE_DOWN, FORWARD, LOAD = 0x40, 0x10, 0x11, 0x12, 0x20      # numbers on channel 1 (CC or notes)

class CAPS(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("mid", wt.WORD), ("pid", wt.WORD), ("version", wt.DWORD), ("name", ctypes.c_wchar * 32), ("technology", wt.WORD),
                ("voices", wt.WORD), ("notes", wt.WORD), ("channels", wt.WORD), ("support", wt.DWORD)]
W = ctypes.WinDLL("winmm")
W.midiOutGetDevCapsW.argtypes = [ctypes.c_size_t, ctypes.POINTER(CAPS), wt.UINT]
W.midiOutOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), wt.UINT, ctypes.c_size_t, ctypes.c_size_t, wt.DWORD]
W.midiOutShortMsg.argtypes = [ctypes.c_void_p, wt.DWORD]; W.midiOutClose.argtypes = [ctypes.c_void_p]

def outputs():
    """names of all MIDI outputs, the index is the device number"""
    out = []
    for i in range(W.midiOutGetNumDevs()):
        c = CAPS(); out.append(c.name if W.midiOutGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0 else "")
    return out

class Port:
    def __init__(self, name=NAME): self.name = name; self.h = None; self.lock = threading.Lock()
    def open(self):
        names = outputs()
        if self.name not in names: raise OSError(f'MIDI port "{self.name}" not found. Create it in loopMIDI. Available: {", ".join(names) or "none"}')
        h = ctypes.c_void_p(); e = W.midiOutOpen(ctypes.byref(h), names.index(self.name), 0, 0, 0)
        if e: raise OSError(f'MIDI port "{self.name}" cannot be opened (winmm error {e})')
        self.h = h; return self
    def close(self):
        with self.lock:
            if self.h: W.midiOutClose(self.h); self.h = None
    def send(self, *b):
        with self.lock:
            if not self.h: raise OSError("MIDI port is not open")
            e = W.midiOutShortMsg(self.h, b[0] | b[1] << 8 | b[2] << 16)
            if e: raise OSError(f"MIDI send failed (winmm error {e})")
    def note(self, n): self.send(0x90, n, 127); time.sleep(0.03); self.send(0x90, n, 0)
    def steps(self, n, pause=0.002):
        """n rows further (negative = back), one message per row like turning the knob slowly"""
        for _ in range(abs(n)): self.send(0xB0, STEP, 1 if n > 0 else 127); time.sleep(pause)
    def forward(self): self.note(FORWARD)
    def load(self, deck): self.note(LOAD + deck - 1)

if __name__ == "__main__": print("MIDI outputs:", outputs())
