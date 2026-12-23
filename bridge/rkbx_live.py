# SPDX-License-Identifier: GPL-3.0-or-later
"""Live-Brücke rekordbox 7.2.8 -> Deck-Anzeige im Browser.

Liest pro Deck Position, Takt/Beat und Track-ID aus dem rekordbox-Prozess (nur lesen,
Pointer-Ketten aus dem GPL-Projekt fjel/rkbx_os2l), holt die Track-Daten über die lokale
rekordbox-Bibliothek (master.db, nur lesen) und die Waveforms aus den rekordbox-Analysedateien (ANLZ) und stellt alles
per HTTP bereit:
    /events      Server-Sent Events, ~60x pro Sekunde der Zustand beider Decks
    /state       derselbe Zustand als JSON
    /track/<id>  Waveform-/Beatgrid-Daten eines Tracks (Format wie track.js)
    /cover/<id>  Cover-Bild
    /neu.html    neue Oberfläche (aus web-source/build.py), ?deck=1 bzw. 2; nimmt Eingaben über POST /ui und /lib entgegen
Start:  python rkbx_live.py      (Port 8766)
"""
import ctypes, ctypes.wintypes as wt, json, os, struct, sys, threading, time, base64, urllib.request, mimetypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_raw import tags, entries, cues
from config import PLAYLISTS_LABEL

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.join(HERE, "web")
SHARE = os.path.join(os.environ["APPDATA"], "Pioneer", "rekordbox", "share")
PORT = 8766
VERSION = "7.2.8"

# --- Pointer-Ketten (rkbx_os2l, Datei "offsets", Block 7.2.8): alle Werte bis auf den letzten
#     werden als 64-Bit-Zeiger gelesen, der letzte wird nur addiert ---------------------------
OFFSETS = {
    "7.2.8": {
        "bar":    [[0x05B75C38, 0x8, 0x50, 0x1CD8], [0x05B75C38, 0x8, 0x58, 0x1CD8]],
        "beat":   [[0x05B75C38, 0x8, 0x50, 0x1CDC], [0x05B75C38, 0x8, 0x58, 0x1CDC]],
        "bpm":    [0x05BEB280, 0x90, 0x1B0, 0x0, 0xB50],
        "master": [0x05C9FBF0, 0x28, 0x2C0, 0x124],
        "track":  [[0x05D0EDF8, 0x1FC], [0x05D0EDF8, 0x200]],
        "bearer": [0x05CF3760, 0x0],
        "time":   [[0x05AD0988, 0x20, 0x2A8, 0x48, 0x234], [0x05AD0988, 0x20, 0x2A8, 0x50, 0x234]],
    }
}

# --- Windows: Prozess finden und Speicher lesen (nur PROCESS_VM_READ) ------------------------
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
PROCESS_VM_READ, PROCESS_QUERY_LIMITED = 0x10, 0x1000
TH32CS_SNAPPROCESS, TH32CS_SNAPMODULE, TH32CS_SNAPMODULE32 = 0x2, 0x8, 0x10

class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("th32ModuleID", wt.DWORD), ("th32ProcessID", wt.DWORD), ("GlblcntUsage", wt.DWORD),
                ("ProccntUsage", wt.DWORD), ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wt.DWORD), ("hModule", wt.HMODULE),
                ("szModule", ctypes.c_wchar * 256), ("szExePath", ctypes.c_wchar * 260)]

k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.OpenProcess.restype = wt.HANDLE
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

def find_rekordbox():
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    e = PROCESSENTRY32W(); e.dwSize = ctypes.sizeof(e); pid = None
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        if e.szExeFile.lower() == "rekordbox.exe": pid = e.th32ProcessID; break
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    if not pid: return None
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    m = MODULEENTRY32W(); m.dwSize = ctypes.sizeof(m); base = path = None
    ok = k32.Module32FirstW(snap, ctypes.byref(m))
    while ok:
        if m.szModule.lower() == "rekordbox.exe": base, path = m.modBaseAddr, m.szExePath; break
        ok = k32.Module32NextW(snap, ctypes.byref(m))
    k32.CloseHandle(snap)
    if not base: return None
    h = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_LIMITED, False, pid)
    return (pid, h, base, path) if h else None

class Mem:
    def __init__(self, h, base): self.h, self.base = h, base
    def read(self, addr, n):
        buf = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)) or got.value != n: return None
        return buf.raw
    def chain(self, offs):
        a = self.base
        for o in offs[:-1]:
            b = self.read(a + o, 8)
            if b is None: return None
            a = struct.unpack("<Q", b)[0]
            if not a: return None
        return a + offs[-1]
    def val(self, offs, fmt):
        a = self.chain(offs)
        if a is None: return None
        b = self.read(a, struct.calcsize(fmt))
        return None if b is None else struct.unpack(fmt, b)[0]

# --- Zustand ---------------------------------------------------------------------------------
STATE = {"connected": False, "version": None, "error": None, "master": 0, "bpm": 0.0, "decks": [{}, {}, {}, {}], "t": 0,
         "usb": {"ok": False, "error": "aus"}, "decks_usb": [{}, {}, {}, {}],
         "layer": [1, 2], "loading": [None] * 4, "lag_ms": None}      # layer: am DDJ gewählte Decks links/rechts
LOCK = threading.Lock()
STATE["run"] = int(time.time())      # ändert sich bei jedem Start: IDs und Bilder der letzten Sitzung gelten dann nicht mehr
import anzeige
UI = anzeige.Anzeige(STATE, LOCK)
TRACKS = {}          # id -> Info aus der API (Titel, Pfade)

DB = [None]; DB_LOCK = threading.Lock()
DONE = set()         # bereits nachgeschlagene IDs, auch erfolglose -> nie automatisch erneut
LOOKUPS = []         # Zeitpunkte der letzten Nachschläge
MAX_PER_MIN = 20     # Notbremse: mehr Nachschläge pro Minute gibt es nie
def track_info(tid):
    """EINZIGER Weg zur Bibliothek (Leser und HTTP). Jede ID genau einmal, danach nur noch aus dem Speicher."""
    with DB_LOCK:
        if tid in DONE: return TRACKS.get(tid) or None
        now = time.time(); LOOKUPS[:] = [x for x in LOOKUPS if now - x < 60]
        if len(LOOKUPS) >= MAX_PER_MIN: return None
        LOOKUPS.append(now); DONE.add(tid)
        with LOCK: STATE["lookups"] = STATE.get("lookups", 0) + 1
        return _track_info(tid)
def _track_info(tid):
    """Track-Daten direkt aus der rekordbox-Bibliothek (master.db, nur lesen) – keine Anfrage an rekordbox selbst."""
    if TRACKS.get(tid): return TRACKS[tid]
    try:
        if DB[0] is None:
            from pyrekordbox.masterdb import MasterDatabase
            DB[0] = MasterDatabase()
        c = DB[0].get_content(ID=tid)
        if c is None: print("Track", tid, "nicht in der Bibliothek", flush=True); return None
        g = lambda o, a: getattr(o, a, None) if o is not None else None
        j = {"Title": c.Title, "ArtistName": g(c.Artist, "Name"), "KeyName": g(c.Key, "ScaleName"),
             "AnalysisDataPath": c.AnalysisDataPath, "ImagePath": c.ImagePath}
    except Exception as e:
        print("DB-Fehler", tid, e, flush=True); DB[0] = None; return None   # kein automatischer Neuversuch
    print("Track", tid, j["ArtistName"], "-", j["Title"], flush=True)
    TRACKS[tid] = j
    return j

def pick(j, *names):
    for n in names:
        v = j.get(n)
        if isinstance(v, dict): v = v.get("Name") or v.get("ScaleName") or v.get("name")
        if v not in (None, ""): return v
    return None

USBPOS = [None] * 4; LAG = [0.0]      # Position je Deck aus dem Jog-Bericht (Zeit, s); Abstand Speicherwert zu Jog-Bericht in s
def usb_time(i, now):
    """Position laut DDJ, auf jetzt hochgerechnet (höchstens 30 ms)"""
    p = USBPOS[i]; u = STATE["decks_usb"][i]
    if not p or now - u.get("t", 0) > 1.5: return None
    return p[1] + (max(0.0, min(0.03, now - p[0])) * (1 + u["pct"] / 100) if p[2] else 0)
def usb_pos(i, t, pos):
    old = USBPOS[i]; moved = old is not None and pos != old[1]
    USBPOS[i] = (t, pos, moved) if moved or old is None else (old[0], pos, old[2] and t - old[0] < 0.1)
def usb_hold(i, now):
    """Deck am DDJ nicht gewählt: dann kommen keine Berichte. Letzte Position halten bzw. mit dem letzten Tempo weiterrechnen."""
    p = USBPOS[i]; u = STATE["decks_usb"][i]
    if not p: return None
    return min(u.get("dur") or 1e9, p[1] + ((now - p[0]) * (1 + u.get("pct", 0) / 100) if p[2] else 0))
# Datenblock je Deck (19.12. gefunden, gleicher Zeiger wie bar/beat, gilt für alle vier Decks): +60 Position in ms, +70 Tempo als Faktor, +74 Original-BPM, +78 Länge in ms.
# Wichtig, weil der DDJ nur Daten für das gewählte Deck jeder Seite bekommt.
BLOCK = [[0x05B75C38, 0x8, 0x50 + 8 * i, 0x60] for i in range(4)]; BO = [0.0]      # BO: Abstand der beiden Positionsangaben in ms
def deck_block(mem, i):
    a = mem.chain(BLOCK[i]); b = mem.read(a, 0x1C) if a else None
    if not b: return None
    t, tempo, bpm, dur = struct.unpack("<i12xffi", b)
    return (t, tempo, bpm, dur) if 0.3 < tempo < 3 and 20 < bpm < 400 and 0 < dur < 36_000_000 and -1000 <= t <= dur + 5000 else None
# rekordbox legt die vier Blöcke nicht immer in Deck-Reihenfolge ab (Deck 3 und 4 lagen über Kreuz, die Waveform von Deck 4 stand still).
# Welcher Block zu welchem Deck gehört, entscheidet deshalb die Tracklänge, die der DDJ je Deck meldet.
PLATZ = [0, 1, 2, 3]; ZWEIFEL = [0.0] * 4      # Block je Deck; seit wann die Länge nicht passt
def zuordnen(bl, usb, now):
    """bl = gelesene Blöcke in Speicherreihenfolge. Liefert je Deck den passenden Block oder None (dann gilt die Position vom DDJ)."""
    L = [round((u.get("dur") or 0) * 1000) for u in usb]; frisch = [now - u.get("t", 0) < 1.5 for u in usb]
    passt = lambda i, k: bl[k] is not None and L[i] > 0 and abs(bl[k][3] - L[i]) <= 20
    out = []
    for i in range(4):
        if L[i] <= 0 or passt(i, PLATZ[i]) or bl[PLATZ[i]] is None and not frisch[i]: ZWEIFEL[i] = 0.0; continue
        if not ZWEIFEL[i]: ZWEIFEL[i] = now
        if now - ZWEIFEL[i] < 0.3: continue      # direkt nach dem Laden sind Speicher und DDJ kurz verschieden weit
        k = [k for k in range(4) if k != PLATZ[i] and passt(i, k) and not passt(PLATZ.index(k), k)]
        if len(k) == 1:
            j = PLATZ.index(k[0]); PLATZ[i], PLATZ[j] = PLATZ[j], PLATZ[i]; ZWEIFEL[i] = ZWEIFEL[j] = 0.0
            print(f"Deck {i+1} und {j+1}: Speicherplätze getauscht", flush=True)
    for i in range(4):
        zweifel = ZWEIFEL[i] and now - ZWEIFEL[i] >= 0.3 and frisch[i] and L[i] > 0
        out.append(None if zweifel else bl[PLATZ[i]])
    return out
def poller():
    proc = mem = None; last = [None] * 4; hist = [[], [], [], []]; lief = [False] * 4; spur = [None] * 4; vor = 0.0      # lief/spur: lief das Deck beim letzten Blick, welcher Track lag dort
    while True:
        try:
            if mem is None:
                proc = find_rekordbox()
                if not proc:
                    with LOCK: STATE.update(connected=False, error="rekordbox is not running")
                    time.sleep(1); continue
                ver = next((v for v in OFFSETS if ("rekordbox " + v).lower() in proc[3].lower()), None)
                if not ver:
                    with LOCK: STATE.update(connected=False, error=f"wrong version: {proc[3]}, please start rekordbox {VERSION}")
                    time.sleep(2); proc = None; continue
                mem = Mem(proc[1], proc[2]); O = OFFSETS[ver]
                print("verbunden mit", proc[3], "PID", proc[0], flush=True)
                with LOCK: STATE.update(connected=True, version=ver, error=None, pid=proc[0])
            now = time.time()
            decks = []; alt = PLATZ[:]; blk = zuordnen([deck_block(mem, i) for i in range(4)], STATE["decks_usb"], now)
            for i in range(4):
                ux = usb_time(i, now); bk = blk[i]
                if PLATZ[i] != alt[i]: hist[i].clear()
                if i < 2: t_ms = mem.val(O["time"][i], "<i"); tid = mem.val(O["track"][i], "<i")
                elif bk: t_ms = max(0, int(bk[0] + BO[0])); tid = 0
                else: us = ux if ux is not None else usb_hold(i, now); t_ms = None if us is None else max(0, int((us + LAG[0]) * 1000)); tid = 0      # Decks 3/4 aus dem DDJ-Mitschnitt
                if t_ms is None or t_ms < 0: tid = 0       # leeres Deck: Zeit = -1, die Track-ID ist dann Datenmüll
                ut = USBTRACK[i]
                if ut is not None: tid = ut if ut > 0 else 0      # Erkennung über das Beatgrid geht vor
                bar = mem.val(O["bar"][i], "<i") if i < 2 else None; beat = mem.val(O["beat"][i], "<i") if i < 2 else None
                h = hist[i]
                # Beim Laden springt die Position (alt -> leer -> Anfang). Das ist kein Abspielen: sonst blitzt auf dem Monitor kurz der alte Track auf.
                if t_ms is None or t_ms < 0: h.clear()
                elif h and not lief[i] and (tid != spur[i] or t_ms != h[-1][1] and not 0 < t_ms - h[-1][1] <= 40 + 3000 * (now - vor)): h.clear()
                spur[i] = tid
                if t_ms is not None and t_ms >= 0:
                    if not h or h[-1][1] != t_ms: h.append((now, t_ms))
                    while h and now - h[0][0] > 0.6: h.pop(0)
                playing = lief[i] = bool(h) and now - h[-1][0] < 0.25 and len(h) > 1
                rate = 0.0
                if playing and len(h) >= 2 and h[-1][0] - h[0][0] > 0.1:
                    rate = (h[-1][1] - h[0][1]) / 1000 / (h[-1][0] - h[0][0])
                    if not (0 < rate < 3): rate = 0.0
                if i < 2 and playing and ux is not None and USBPOS[i][2] and abs(t_ms / 1000 - ux) < 0.2:      # beide Quellen auf denselben Zeitpunkt bringen
                    LAG[0] += (t_ms / 1000 - ux - LAG[0]) * 0.01; STATE["lag_ms"] = round(LAG[0] * 1000, 1)
                if bk:
                    if i < 2 and playing and abs(t_ms - bk[0]) < 200: BO[0] += (t_ms - bk[0] - BO[0]) * 0.01
                    if playing: rate = bk[1]
                d = {"time": max(0, t_ms or 0) / 1000, "track": tid or 0, "bar": bar, "beat": beat, "playing": playing, "rate": round(rate, 4),
                     "stamp": h[-1][0] if h else now}
                if bk: d["tempo"] = round(bk[1], 6); d["obpm"] = round(bk[2], 3); d["dur"] = bk[3] / 1000
                if tid and tid > 0:
                    info = TRACKS.get(tid)
                    if last[i] is None or last[i][0] != tid: last[i] = (tid, now)
                    if tid not in TRACKS and now - last[i][1] > 0.5:   # ID muss 0,5 s stabil sein, dann genau EINE Abfrage
                        TRACKS[tid] = False
                        threading.Thread(target=track_info, args=(tid,), daemon=True).start()
                    elif info: d["title"] = pick(info, "Title"); d["artist"] = pick(info, "ArtistName", "Artist"); d["key"] = pick(info, "KeyName", "Key")
                decks.append(d)
            m = mem.val(O["master"], "<B"); bpm = mem.val(O["bpm"], "<f")
            with LOCK:
                STATE["decks"] = decks; STATE["t"] = now
                if m is not None and m < 4: STATE["master"] = m
                if bpm and 20 < bpm < 400: STATE["bpm"] = round(bpm, 2)
            if all(d.get("time") == 0 and not d.get("track") for d in decks) and mem.read(mem.base, 2) is None:
                raise OSError("Prozess weg")
            vor = now; time.sleep(0.008)
        except Exception as e:
            print("Leser:", e, flush=True); mem = None
            with LOCK: STATE.update(connected=False, error=str(e))
            time.sleep(1)


# --- Track-Erkennung über das Beatgrid, das rekordbox beim Laden an den DDJ schickt ----------
#     Funktioniert für Stick und PC-Bibliothek. Stick-Tracks brauchen gar keinen Zugriff auf master.db.
import grid_index, shutil, tempfile
IX = grid_index.Index(); ASM = grid_index.GridAssembler()
USBTRACK = [None] * 4      # None = noch nichts gesehen, 0 = Deck leer, -1 = nicht erkannt, sonst Track-ID
IDS = {}; STICKMETA = {}; GRID_Q = __import__("queue").Queue()

def load_stick_meta(drive):
    """Titel/Artist/Key/Cover des Sticks aus einer KOPIE von exportLibrary.db; einmal pro Stick-Stand."""
    src = drive + "/PIONEER/rekordbox/exportLibrary.db"
    try: sig = os.path.getmtime(src)
    except OSError: return
    if STICKMETA.get(drive, (None,))[0] == sig: return
    d = tempfile.mkdtemp(prefix="cdjdisp"); out = {}
    try:
        from pyrekordbox.onelibrary import OneLibrary
        shutil.copyfile(src, d + "/e.db"); db = OneLibrary(d + "/e.db")
        ar = {a.artist_id: a.name for a in db.get_artist()}; ke = {k.key_id: k.name for k in db.get_key()}
        im = {i.image_id: i.path for i in db.get_image()}
        for c in db.get_content():
            if c.analysisDataFilePath: out[os.path.dirname(c.analysisDataFilePath).lower()] = {
                "Title": c.title, "ArtistName": ar.get(c.artist_id_artist), "KeyName": ke.get(c.key_id), "_cover": drive + im[c.image_id] if im.get(c.image_id) else None, "_bpm": (c.bpmx100 or 0) / 100, "_dur": c.length or 0, "_rel": os.path.dirname(c.analysisDataFilePath)}
        load_playlists(db, drive); db.close()
    except Exception as e: print("Stick-Bibliothek:", repr(e), flush=True)
    finally: shutil.rmtree(d, ignore_errors=True)
    STICKMETA[drive] = (sig, out); print("Stick", drive, len(out), "Titel", flush=True)

PLAYLISTS = {}; BV = None
def load_playlists(db, drive):
    """Playlists des Sticks: Name -> Ordner der Titel in Reihenfolge; Ordner = Inhalt der Unterlisten ohne Doppelte"""
    dirs = {c.content_id: drive + os.path.dirname(c.analysisDataFilePath or "") for c in db.get_content()}
    pl = sorted(db.get_playlist(), key=lambda p: p.sequenceNo); items = {}
    for x in sorted(db.get_playlist_content(), key=lambda x: x.sequenceNo): items.setdefault(x.playlist_id, []).append(dirs.get(x.content_id))
    def order(pid): 
        out = list(items.get(pid, []))
        for k in pl:
            if k.playlist_id_parent == pid: out += order(k.playlist_id)
        return list(dict.fromkeys(out))
    for p in pl: PLAYLISTS[p.name] = order(p.playlist_id) if p.attribute else items.get(p.playlist_id, [])
    PLAYLISTS[PLAYLISTS_LABEL] = order(0)
    NODES[:] = [{"id": p.playlist_id, "parent": p.playlist_id_parent, "name": p.name, "folder": bool(p.attribute),
                 "dirs": order(p.playlist_id) if p.attribute else [d for d in items.get(p.playlist_id, []) if d]} for p in pl] + \
               [{"id": -1, "parent": 0, "name": "All tracks", "folder": False, "dirs": order(0)}]
NODES = []                   # Ordner und Playlists des Sticks in der Reihenfolge von rekordbox
EMPTY = {}; GRIDLOG = {}; EXPECT = {}    # zuletzt empfangene Beatgrids je Deck (Zeit, Treffer); erwarteter Track nach eigenem Ladebefehl
LIBMODE = os.path.join(HERE, "library-an.txt"); PORT_MIDI = None
class LibCtx:
    """was Library und Lader von der Brücke brauchen"""
    nodes = staticmethod(lambda: NODES)
    id_for = staticmethod(lambda d: id_for(d))
    loaded = staticmethod(lambda: {t for t in USBTRACK if t and t > 0})
    meta = staticmethod(lambda d: STICKMETA.get(d[:2], (0, {}))[1].get(d[2:].lower(), {}))
    orders = staticmethod(lambda: [(PLAYLISTS_LABEL if n["id"] == -1 else n["name"], [id_for(d) for d in n["dirs"]]) for n in NODES if n["dirs"]])
    stick_lib = staticmethod(lambda: browse_lib())
    dir_of = staticmethod(lambda t: (TRACKS.get(t) or {}).get("_dir") if t else None)
    info = staticmethod(lambda d: SAMMLUNG.get(d) or STICKMETA.get(d[:2], (0, {}))[1].get(d[2:].lower(), {}))
    sammlung_lib = staticmethod(lambda: sammlung_lib())
    @staticmethod
    def expect(deck, d): EXPECT[deck] = (d, time.time())
    @staticmethod
    def loading(deck, title=None, err=None):
        """rote Meldung auf dem Deck: Track wird geladen bzw. Grund, warum nicht"""
        with LOCK: STATE["loading"][deck - 1] = {"title": title or "", "err": err, "t": time.time()} if title or err else None
    settings = staticmethod(lambda: UI.oeffnen() if UI.aktiv else None)
    has_settings = staticmethod(lambda: UI.aktiv)
    emptied = staticmethod(lambda deck, since: EMPTY.get(deck, 0) >= since)
    @staticmethod
    def arrived(deck, since, d):
        g = GRIDLOG.get(deck)
        return None if not g or g[0] < since else d in g[1]
def make_view(mods):
    """Library-Modus (eigene Navigation, Laden über virtuellen Controller) oder bisherige Ansicht der rekordbox-Liste"""
    global PORT_MIDI
    reader = mods["browse_live"].BrowseView(STATE, LOCK, lambda: STATE.get("pid"), browse_lib, id_for, lambda: PLAYLISTS)
    if not os.path.exists(LIBMODE):
        if PORT_MIDI: PORT_MIDI.close(); PORT_MIDI = None
        return reader
    if PORT_MIDI is None:
        import midi_port; PORT_MIDI = midi_port.Port().open(); print("MIDI-Port offen:", midi_port.NAME, flush=True)
    ld = mods["loader"].Loader(LibCtx, PORT_MIDI, reader.look); lib = mods["library_view"].Library(STATE, LOCK, LibCtx, ld)
    lib.reader = reader; threading.Thread(target=reader.warm, daemon=True).start(); print("Library-Modus an", flush=True); return lib
def browse_keeper():
    """startet die Browse-Ansicht und lädt sie nach Änderungen an ihren Dateien neu (ohne Neustart der Brücke, ohne Admin-Abfrage)"""
    global BV
    import importlib, browse_reader, browse_live, library_view, loader
    mods = {m.__name__: m for m in (browse_reader, browse_live, library_view, loader)}
    stamp = lambda: [os.path.getmtime(m.__file__) for m in mods.values()] + [os.path.exists(LIBMODE)]
    last = None
    while True:
        try:
            now = stamp()
            if now != last:
                time.sleep(0.5)
                if last is not None: [importlib.reload(m) for m in mods.values()]; print("Browse-Ansicht neu geladen", flush=True)
                last = now; new = make_view(mods); old, BV = BV, new
                if old: new.seq = old.seq + 1000; old.stop()
                threading.Thread(target=new.run, daemon=True).start()
        except Exception as e: print("Browse-Ansicht:", repr(e), flush=True); last = now
        time.sleep(2)
def browse_lib():
    """alle Stick-Titel für die Browse-Ansicht"""
    return [{"dir": drv + v["_rel"], "title": v["Title"] or "", "artist": v["ArtistName"] or "", "key": v["KeyName"] or "", "bpm": v["_bpm"], "dur": v["_dur"]}
            for drv, (_, m) in STICKMETA.items() for v in m.values()]

SAMMLUNG = {}                # Analyse-Ordner -> Titeldaten der PC-Bibliothek und der Streaming-Tracks
def load_sammlung():
    try:
        import sammlung; SAMMLUNG.update(sammlung.load(SHARE)); print("Sammlung:", len(SAMMLUNG), "Titel", flush=True)
    except Exception as e: print("Sammlung:", repr(e), flush=True)
def sammlung_lib():
    return [{"dir": d, "title": v["Title"], "artist": v["ArtistName"], "key": v["KeyName"], "bpm": v["_bpm"], "dur": v["_dur"]} for d, v in list(SAMMLUNG.items())]

def build_index():
    n, dt = IX.build()
    for drv in grid_index.sticks(): load_stick_meta(drv)
    print(f"Grid-Index: {n} Dateien in {dt:.1f} s", flush=True)

def id_for(d):
    """Ordner der Analyse-Dateien -> eigene Track-ID samt Titeldaten"""
    if d in IDS: return IDS[d]
    info = None
    if d[:2] in STICKMETA: info = STICKMETA[d[:2]][1].get(d[2:].lower())
    elif d.startswith(grid_index.SHARE.replace("\\", "/")):
        info = SAMMLUNG.get(d) or library_info(d[len(grid_index.SHARE):] + "/ANLZ0000.DAT")
    if not info:
        from export_raw import ppth
        try: info = {"Title": os.path.splitext(os.path.basename(ppth(tags(d + "/ANLZ0000.DAT"))))[0]}
        except Exception: info = {"Title": "?"}
    tid = 9_000_000_000 + len(IDS) + 1
    TRACKS[tid] = dict(info, _dir=d); IDS[d] = tid
    return tid

def library_info(path):
    """ein Nachschlag in master.db, gleiche Notbremse wie track_info"""
    with DB_LOCK:
        now = time.time(); LOOKUPS[:] = [x for x in LOOKUPS if now - x < 60]
        if len(LOOKUPS) >= MAX_PER_MIN: return None
        LOOKUPS.append(now)
        with LOCK: STATE["lookups"] = STATE.get("lookups", 0) + 1
        try:
            if DB[0] is None:
                from pyrekordbox.masterdb import MasterDatabase
                DB[0] = MasterDatabase()
            c = DB[0].get_content(AnalysisDataPath=path).first()
            if c is None: return None
            g = lambda o, a: getattr(o, a, None) if o is not None else None
            return {"Title": c.Title, "ArtistName": g(c.Artist, "Name"), "KeyName": g(c.Key, "ScaleName"), "ImagePath": c.ImagePath}
        except Exception as e: print("DB-Fehler", path, e, flush=True); DB[0] = None; return None

def identify(deck, grid):
    try: _identify(deck, grid)
    finally:
        if grid: LibCtx.loading(deck)
        else: EMPTY[deck] = time.time()        # rekordbox leert das Deck sofort, das Beatgrid neuer Streams folgt erst nach der Analyse
def _identify(deck, grid):
    i = deck - 1
    if not grid: USBTRACK[i] = 0; USBPOS[i] = None; return
    hits = IX.find(grid); e = EXPECT.get(deck)
    if not hits and time.time() - IX.last > 30: build_index(); hits = IX.find(grid)
    if hits:      # Stick zuerst (Titel ohne master.db), bei mehreren gleichen Grids der kürzeste Titel
        def rank(d): return (d.startswith(grid_index.SHARE.replace("\\", "/")), len((STICKMETA.get(d[:2], (0, {}))[1].get(d[2:].lower()) or {}).get("Title") or ""), d)
        USBTRACK[i] = id_for(e[0] if e and e[0] in hits and time.time() - e[1] < 15 else min(hits, key=rank))
        print(f"Deck {deck}: {TRACKS[USBTRACK[i]].get('Title')}  [{len(grid)//4} Beats, {len(hits)} Treffer]", flush=True)
    elif e and isinstance(e[0], dict) and time.time() - e[1] < 60:      # aus SoundCloud & Co. geladen: Titel aus der Liste, Beatgrid vom DDJ; Waveform, sobald rekordbox sie gespeichert hat
        r = e[0]["stream"]; tid = 9_500_000_000 + int(time.time()) % 10_000_000
        TRACKS[tid] = {"Title": r.get("title"), "ArtistName": r.get("artist"), "KeyName": r.get("key"), "_grid": grid}; USBTRACK[i] = tid
        print(f"Deck {deck}: {r.get('title')}  [Stream, {len(grid)//4} Beats]", flush=True); threading.Thread(target=stream_wave, args=(i, tid, grid), daemon=True).start()
    elif USBTRACK[i] in (None, 0, -1): USBTRACK[i] = -1; print(f"Deck {deck}: Beatgrid mit {len(grid)//4} Beats nicht gefunden", flush=True)
    # sonst: Grid wurde in rekordbox bearbeitet -> Track bleibt
    GRIDLOG[deck] = (time.time(), hits)

def stream_wave(i, tid, grid):
    """sucht die Waveform eines gestreamten Tracks, die rekordbox erst nach der Analyse speichert"""
    for w in (6, 10, 20, 40):
        time.sleep(w)
        if USBTRACK[i] != tid: return
        IX.build(); hits = IX.find(grid)
        if hits: t = id_for(hits[0]); TRACKS[t].update({k: v for k, v in TRACKS[tid].items() if v and k[0] != "_"}); USBTRACK[i] = t; print("Waveform zum Stream gefunden:", TRACKS[t].get("Title"), flush=True); return

MERKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decks-merker.json")
def save_decks():
    """geladene Tracks merken, damit ein Neustart der Brücke sie ohne erneutes Laden findet"""
    with open(MERKER, "w", encoding="utf-8") as f:
        json.dump({"pid": STATE.get("pid"), "dirs": [TRACKS[t].get("_dir") if t and t > 0 else None for t in USBTRACK]}, f)
def restore_decks():
    """nur bei derselben rekordbox-Sitzung, und nur wenn das BPM am DDJ zum Beatgrid passt"""
    try: m = json.load(open(MERKER, encoding="utf-8"))
    except Exception: return
    for _ in range(300):      # wartet, bis die Werte vom DDJ da sind (Windows-Abfrage)
        if any(u.get("bpm") is not None for u in STATE["decks_usb"]): time.sleep(1); break
        time.sleep(1)
    for i, d in enumerate(m["dirs"]):
        u = STATE["decks_usb"][i]; base = STATE["decks"][i].get("obpm") or (u["bpm"] / (1 + u["pct"] / 100) if u.get("bpm") else None)
        if not d or USBTRACK[i] is not None or m["pid"] != STATE.get("pid") or not base: continue
        j = track_json(id_for(d))
        if j and any(abs(b / 100 - base) < 0.15 for b in set(j["bpm100"])):
            USBTRACK[i] = IDS[d]; print(f"Deck {i+1}: {TRACKS[IDS[d]].get('Title')}  [gemerkt, BPM passt]", flush=True)

def grid_worker():
    load_sammlung(); build_index()
    threading.Thread(target=restore_decks, daemon=True).start()
    while True:
        a = GRID_Q.get()
        try: identify(*a); save_decks()
        except Exception as e: print("Erkennung:", repr(e), flush=True)

# --- DDJ-1000-USB-Mitleser (optional, --usb): exakte BPM, Tempo % und Tempobereich -------------
#     USBPcap hört passiv mit, was rekordbox an die Jog-Displays des DDJ schickt (nur lesen).
USBPCAP = r"C:\Program Files\USBPcap\USBPcapCMD.exe"
PIPE = r"\\.\pipe\cdj_ddj_usb"

def find_ddj():
    import subprocess, re
    for i in range(1, 9):
        try:
            out = subprocess.run([USBPCAP, "--extcap-config", "--extcap-interface", rf"\\.\USBPcap{i}"],
                                 capture_output=True, text=True, timeout=5).stdout
        except Exception: continue
        m = re.search(r"\{value=(\d+)_\d+\}\{display=PIONEER DJ DDJ-1000\}", out)
        if m: return rf"\\.\USBPcap{i}", m.group(1)
    return None

class PipeFile:
    def __init__(self, h): self.h = h
    def read(self, n):
        buf = ctypes.create_string_buffer(n); got = wt.DWORD()
        if not k32.ReadFile(self.h, buf, n, ctypes.byref(got), None) or got.value == 0: return b""
        return buf.raw[:got.value]

def usb_reader():
    import ddj_usb
    k32.CreateNamedPipeW.restype = wt.HANDLE
    while True:
        try:
            hub = find_ddj()
            if not hub:
                with LOCK: STATE["usb"] = {"ok": False, "error": "DDJ-1000 not found"}
                time.sleep(5); continue
            h = k32.CreateNamedPipeW(PIPE, 0x1, 0, 1, 0, 1 << 20, 0, None)   # PIPE_ACCESS_INBOUND, Byte-Modus
            if h in (None, wt.HANDLE(-1).value): raise OSError("Pipe")
            # einmalige Windows-Abfrage (Administrator) für USBPcap; endet von selbst mit der Brücke
            cmd = (f"$p = Start-Process -FilePath '{USBPCAP}' -ArgumentList '-d','{hub[0]}','--devices','{hub[1]}','-s','128','-o','{PIPE}' "
                   f"-PassThru -WindowStyle Hidden; while ((Get-Process -Id {os.getpid()} -ErrorAction SilentlyContinue) -and -not $p.HasExited) "
                   f"{{ Start-Sleep 1 }}; if (-not $p.HasExited) {{ Stop-Process -Id $p.Id -Force }}")
            ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell", f'-NoProfile -WindowStyle Hidden -Command "{cmd}"', None, 0)
            print("USB: warte auf USBPcap (Windows-Abfrage bestätigen) …", hub, flush=True)
            k32.ConnectNamedPipe(h, None)
            print("USB: Mitschnitt läuft", flush=True)
            with LOCK: STATE["usb"] = {"ok": True, "error": None}
            logf = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "usb-reports.log"), "w") if "--usb-log" in sys.argv else None
            seen = {}
            for t, pkt in ddj_usb.pcap_records(PipeFile(h)):
                if logf and len(pkt) >= 27:      # jeden geänderten Jog-Display-Bericht protokollieren (zum Entschlüsseln)
                    hl = struct.unpack_from('<H', pkt, 0)[0]
                    if not pkt[16] & 1 and (pkt[21] & 0x7F) == 6:
                        dd = pkt[hl:]
                        if len(dd) >= 2 and dd[1] not in (0x2B, 0x2C, 0x2F) and seen.get(dd[:2]) != dd:
                            seen[dd[:2]] = dd; logf.write("%.3f %s\n" % (t, dd.hex(" "))); logf.flush()
                hl = struct.unpack_from('<H', pkt, 0)[0] if len(pkt) >= 27 else 0
                if hl and len(pkt) - hl == 64 and pkt[hl + 1] == 0x2F and not pkt[16] & 1 and (pkt[21] & 0x7F) == 6 and 1 <= pkt[hl] >> 4 <= 4:
                    gr = ASM.feed(pkt[hl:])
                    if gr: GRID_Q.put(gr)
                for kind, val in ddj_usb.knob(pkt):
                    if kind == "zoom":
                        with LOCK: STATE["zoom"] = STATE.get("zoom", 0) + val      # fortlaufender Zähler, die Seiten werten die Änderung aus
                    elif kind == "mode": UI.wechseln()
                    elif not UI.knob(kind, val) and BV: BV.event(kind, val)
                ly = ddj_usb.layer(pkt)
                if ly and ly != STATE["layer"]:
                    with LOCK: STATE["layer"] = ly
                    print("DDJ zeigt Deck", ly[0], "und", ly[1], flush=True)
                r = ddj_usb.decode(pkt)
                if r:
                    now = time.time(); usb_pos(r[0] - 1, t if abs(now - t) < 1 else now, r[1]["pos"])
                    with LOCK: STATE["decks_usb"][r[0] - 1] = dict(r[1], t=now)
            k32.CloseHandle(h)
            print("USB: Mitschnitt beendet", flush=True)
        except Exception as e:
            print("USB:", e, flush=True)
        with LOCK: STATE["usb"] = {"ok": False, "error": "USB capture ended"}
        time.sleep(10)   # nicht ständig neu fragen; nach Ende erst wieder beim Neustart der Brücke sinnvoll
        return

# --- Track-Daten aus den ANLZ-Dateien -------------------------------------------------------
CACHE = {}
def anlz_dir(info):
    if info.get("_dir"): return info["_dir"]
    p = pick(info, "AnalysisDataPath", "AnalysisDataFilePath")
    if p:
        p = p.replace("/", os.sep).lstrip(os.sep)
        full = os.path.join(SHARE, p)
        if os.path.exists(full): return os.path.dirname(full)
    return None

def track_json(tid):
    if tid in CACHE: return CACHE[tid]
    info = TRACKS.get(tid)          # löst selbst NIE einen Nachschlag aus, das macht nur der Leser
    if not info: return None
    d = anlz_dir(info)
    if not d and info.get("_grid"):       # Stream ohne gespeicherte Analyse: nur Beatgrid, keine Waveform
        g = info["_grid"]; ms = [int.from_bytes(g[k + 1:k + 4], "little") for k in range(0, len(g), 4)]; dt = [b - a for a, b in zip(ms, ms[1:]) if b > a] or [500]
        bpm = round(60000 / (sum(dt) / len(dt)) * 100); return {"id": tid, "name": info["Title"], "title": info["Title"] or "", "artist": info["ArtistName"] or "", "key": info["KeyName"] or "", "pwv5": "", "pwv4": "", "pwv7": "", "pwv6": "",
            "beats": list(g[0::4]), "bpm100": [bpm] * len(ms), "beat_ms": ms, "cues": [], "cover": False, "duration": (ms[-1] + dt[-1]) / 1000 if ms else 1}
    if not d: print("keine Analysedaten für", tid); return None
    load = lambda e: tags(os.path.join(d, "ANLZ0000." + e)) if os.path.exists(os.path.join(d, "ANLZ0000." + e)) else {}
    dat, ext, ex2 = load("DAT"), load("EXT"), load("2EX")
    beats = []
    if "PQTZ" in dat:
        q = entries(dat["PQTZ"][0]); n = struct.unpack(">I", dat["PQTZ"][0][20:24])[0]
        beats = [struct.unpack(">HHI", q[i*8:i*8+8]) for i in range(n)]
    enc = lambda t, k: base64.b64encode(entries(t[k][0])).decode() if k in t else ""
    title, artist = pick(info, "Title") or "", pick(info, "ArtistName", "Artist") or ""
    name = title if (not artist or title.startswith(artist)) else f"{artist} - {title}"
    data = {"id": tid, "name": name, "title": title, "artist": artist,
            "key": pick(info, "KeyName", "Key") or "", "pwv5": enc(ext, "PWV5"), "pwv4": enc(ext, "PWV4"),
            "pwv7": enc(ex2, "PWV7"), "pwv6": enc(ex2, "PWV6"),
            "beats": [b[0] for b in beats], "bpm100": [b[1] for b in beats], "beat_ms": [b[2] for b in beats],
            "cues": cues(ext), "cover": bool(pick(info, "ImagePath", "_cover"))}
    CACHE[tid] = data
    return data

MINIS = {}
def mini_wave(tid, n=220):
    """Übersicht für eine Listenzeile aus der Detail-Waveform (wie shrink() in web-source/kern.js), auf volle Höhe gebracht"""
    if tid in MINIS: return MINIS[tid]
    import numpy as np
    try:
        w = np.frombuffer(entries(tags(os.path.join((TRACKS.get(tid) or {}).get("_dir") or "?", "ANLZ0000.2EX"))["PWV7"][0]), np.uint8).reshape(-1, 3).astype(float)
        e = np.linspace(0, len(w), n + 1).astype(int); o = np.zeros((n, 3))
        for i in range(n): c = w[e[i]:max(e[i] + 1, e[i + 1])]; o[i] = .55 * c.mean(0) + .45 * np.percentile(c, 92, axis=0)
        o *= 250 / max(1, np.percentile(o[:, :2].max(1), 99)); r = base64.b64encode(np.clip(o, 0, 255).astype(np.uint8).tobytes()).decode()
    except Exception: r = ""
    MINIS[tid] = r; return r

# --- HTTP ------------------------------------------------------------------------------------
class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=PROTO, **k)
    def log_message(self, *a): pass
    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def end_headers(self):      # Seiten nie zwischenspeichern, sonst zeigt Chrome nach Änderungen die alte Fassung
        if not any(b"cache-control" in h.lower() for h in getattr(self, "_headers_buffer", [])): self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def do_POST(self):
        """Eingaben der eigenen Seiten; fremde Webseiten kommen nicht durch (Herkunft und JSON-Typ werden verlangt)"""
        n = int(self.headers.get("Content-Length") or 0); b = self.rfile.read(min(n, 4096))
        if self.headers.get("Origin") not in (None, f"http://{self.headers.get('Host')}") or self.headers.get("Host", "").split(":")[0] not in ("localhost", "127.0.0.1") or "application/json" not in self.headers.get("Content-Type", ""): return self.send_json({"error": "nicht erlaubt"}, 403)
        try:
            o = json.loads(b)
            if self.path == "/ui": UI.post(o); return self.send_json({"ok": 1})
            if self.path == "/lib" and o["kind"] in ("turn", "load", "back", "view"):
                if BV: BV.event(o["kind"], max(1, min(4, int(o["val"]))) if o["kind"] == "load" else max(-50, min(50, int(o["val"]))))
                return self.send_json({"ok": 1})
        except Exception as e: return self.send_json({"error": repr(e)}, 400)
        return self.send_json({"error": "unbekannt"}, 404)
    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/neu.html", "/", "/index.html"): UI.aktiv = p == "/neu.html"
        if p.startswith("/mini/"): return self.send_json({"w": mini_wave(int(p.split("/")[2]))})
        if p == "/state":
            with LOCK: return self.send_json(STATE)
        if p == "/events":
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-store"); self.end_headers()
            try:
                while True:
                    with LOCK: s = json.dumps(STATE)
                    self.wfile.write(f"data: {s}\n\n".encode()); self.wfile.flush(); time.sleep(1 / 60)
            except Exception: return
        if p.startswith("/track/"):
            tid = int(p.split("/")[2].split(".")[0]); d = track_json(tid)
            return self.send_json(d) if d else self.send_json({"error": "nicht gefunden"}, 404)
        if p == "/browse": return self.send_json(BV.data if BV else {})
        if p.startswith("/preview/"):       # kleine Übersichts-Waveform (3-Band) für eine Listenzeile
            info = TRACKS.get(int(p.split("/")[2])) or {}; f = os.path.join(info.get("_dir") or "?", "ANLZ0000.2EX")
            try: b = entries(tags(f)["PWV6"][0])
            except Exception: b = b""
            return self.send_json({"w": base64.b64encode(b).decode()})
        if p.startswith("/grid/"):          # nur Beatgrid (für den Phase Meter des anderen Decks)
            d = track_json(int(p.split("/")[2]))
            return self.send_json({"beats": d["beats"], "beat_ms": d["beat_ms"]}) if d else self.send_json({"error": "nicht gefunden"}, 404)
        if p.startswith("/cover/"):
            tid = int(p.split("/")[2]); info = TRACKS.get(tid) or {}
            ip = pick(info, "ImagePath")
            f = os.path.join(SHARE, ip.replace("/", os.sep).lstrip(os.sep)) if ip else info.get("_cover")
            if f and os.path.exists(f):
                b = open(f, "rb").read(); self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(f)[0] or "image/jpeg"); self.send_header("Content-Length", str(len(b)))
                self.end_headers(); self.wfile.write(b); return
            self.send_response(404); self.end_headers(); return
        return super().do_GET()

if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDPIAware()
    for f in (sys.stdout, sys.stderr): f.reconfigure(encoding="utf-8", errors="replace")      # Titel mit Sonderzeichen dürfen nie zum Abbruch führen
    import builtins; _p = builtins.print; builtins.print = lambda *a, **k: _p(time.strftime("%H:%M:%S"), *a, **k)      # Uhrzeit vor jede Zeile im Protokoll
    threading.Thread(target=poller, daemon=True).start()
    if "--usb" in sys.argv:
        threading.Thread(target=browse_keeper, daemon=True).start()
    if "--usb" in sys.argv: threading.Thread(target=grid_worker, daemon=True).start(); threading.Thread(target=usb_reader, daemon=True).start()
    print(f"Running: http://localhost:{PORT}/neu.html?deck=1  and  ?deck=2")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
