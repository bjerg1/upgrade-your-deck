"""Schaltet die BROWSE-Bedienung des DDJ-1000 zwischen rekordbox und der eigenen Library um.
  python zuordnung.py status | on | off        (an/aus nur bei geschlossenem rekordbox)
an : Sicherung anlegen, BROWSE/BACK/VIEW/LOAD in der persönlichen DDJ-Zuordnung abschalten (NoFunction), Zuordnung für "CDJ Bridge" anlegen
aus: die beim Einschalten gesicherten Dateien unverändert zurücklegen
Die Werksdateien im Programmordner werden nicht angefasst.
  --test <Ordner>   arbeitet nur in <Ordner> (u = Zuordnungen, b = Sicherungen) statt mit den echten Dateien"""
import os, sys, shutil, time, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); TEST = sys.argv[sys.argv.index("--test") + 1] if "--test" in sys.argv else None
USER = os.path.join(TEST, "u") if TEST else os.path.join(os.environ["APPDATA"], "Pioneer", "rekordbox6", "MidiMappings")
SAVE = os.path.join(TEST, "b") if TEST else os.path.join(HERE, "zuordnung-backup")
FLAG = os.path.join(TEST, "flag") if TEST else os.path.join(HERE, "library-an.txt")
FILES = ("DDJ-1000.midi.csv", "CDJ Bridge.midi.csv")
# So schaltet rekordbox selbst einen Knopf ab (19.12. im MIDI-Fenster beobachtet); weggelassene Zeilen ändern nichts, dann gilt die Werksbelegung
AUS = [("Button", "9646", "LOAD Deck 1"), ("Button", "9647", "LOAD Deck 2"), ("Button", "9648", "LOAD Deck 3"), ("Button", "9649", "LOAD Deck 4"),
       ("Button", "9665", "BACK"), ("Button", "9666", "SHIFT+BACK"), ("Button", "9667", "VIEW lang"), ("Button", "9668", "SHIFT+VIEW"), ("Button", "967A", "VIEW"), ("Rotary", "B640", "BROWSE drehen")]
BRIDGE = """@file,1,CDJ Bridge
#name,function,type,input,deck1,deck2,deck3,deck4,output,deck1,deck2,deck3,deck4,option,comment
Browse,Browse,Rotary,B040,,,,,,,,,,,Browse
BrowseJumpUp,BrowseJumpUp,Button,9010,,,,,,,,,,,Page up
BrowseJumpDown,BrowseJumpDown,Button,9011,,,,,,,,,,,Page down
Forward,Forward,Button,9012,,,,,,,,,,,Folder open
Load,Load,Button,,9020,9021,9022,9023,,,,,,,Load to Deck
"""

def running():
    return b"rekordbox.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq rekordbox.exe"], capture_output=True).stdout

def an():
    if os.path.exists(FLAG): return print("already on")
    own = os.path.join(USER, FILES[0]); text = open(own, encoding="utf-8-sig", newline="").read() if os.path.exists(own) else ""
    codes = {c for _, c, _ in AUS}; keep = [l for l in text.splitlines() if l.strip() and not codes & set(l.split(","))]      # eigene andere Zuordnungen bleiben
    if not keep: keep = ["@file,1,DDJ-1000"]
    keep += [f"NoFunction,,{t},{c},,,,,,,,,,,{k}" for t, c, k in AUS]
    b = os.path.join(SAVE, time.strftime("%Y%m%d-%H%M%S")); os.makedirs(b); had = {}
    for f in FILES:
        had[f] = os.path.exists(os.path.join(USER, f))
        if had[f]: shutil.copy2(os.path.join(USER, f), b)
    json.dump(had, open(os.path.join(b, "stand.json"), "w"))
    open(FLAG, "w", encoding="utf-8").write(b)      # zuerst merken, wo die Sicherung liegt
    open(os.path.join(USER, FILES[0]), "w", encoding="utf-8", newline="").write("\r\n".join(keep) + "\r\n")
    open(os.path.join(USER, FILES[1]), "w", encoding="utf-8", newline="").write(BRIDGE.replace("\n", "\r\n"))
    print("on. Backup:", b)

def aus():
    if not os.path.exists(FLAG): return print("already off")
    b = open(FLAG, encoding="utf-8").read().strip(); had = json.load(open(os.path.join(b, "stand.json")))
    for f in FILES:
        p = os.path.join(USER, f)
        if had[f]: shutil.copy2(os.path.join(b, f), p)
        elif os.path.exists(p): os.remove(p)      # gab es vorher nicht, wurde von "an" angelegt
    os.remove(FLAG); print("off. Old mapping restored from", b)

def status():
    print("Library mode:", "on" if os.path.exists(FLAG) else "off", "| rekordbox running:", running())
    for f in FILES:
        p = os.path.join(USER, f); print(" ", f, f"{os.path.getsize(p)} bytes" if os.path.exists(p) else "missing")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); c = sys.argv[1] if len(sys.argv) > 1 else "status"
    c = {"on": "an", "off": "aus"}.get(c, c)
    if c in ("an", "aus") and not TEST and running(): sys.exit("rekordbox is still running. Close it first, otherwise it overwrites the files.")
    {"an": an, "aus": aus, "status": status}[c]()
